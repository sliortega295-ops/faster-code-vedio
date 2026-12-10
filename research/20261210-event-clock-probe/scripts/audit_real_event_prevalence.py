#!/usr/bin/env python3
"""Read-only discovery on all 32 already-seen v4.2 scenes, no model inference.

Measure the prevalence of short DECLARED events and whether their visible
source motion differs from longer motion events. Event kind is not a human
importance label. RGB finite differences measure temporal change, not a
learned flow estimator. No global negative-correlation claim.
"""
from pathlib import Path
import argparse, hashlib, json, sys, os, subprocess, tempfile, time, math
from fractions import Fraction
os.environ["CUDA_VISIBLE_DEVICES"]=""
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
import numpy as np
from event_clock import Event
from overlap_clock import certify,schedule
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
N=124;FPS=24
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(repo,receipt):
 p=repo/receipt["path"]
 assert sha(p)==receipt["sha256"],p
 return p
def rgb_motion(p):
 # Low resolution only to make the RGB temporal-change diagnostic cheap,
 # deterministic and robust to codec noise. Not a renderer outcome.
 raw=subprocess.check_output(["ffmpeg","-v","error","-threads","2","-i",str(p),"-an","-vf","scale=240:136:flags=area","-pix_fmt","rgb24","-f","rawvideo","-threads","1","pipe:1"],timeout=90)
 v=np.frombuffer(raw,dtype=np.uint8).reshape(-1,136,240,3)
 assert len(v)==N,(p,len(v))
 d=np.mean(np.abs(np.diff(v.astype(np.int16),axis=0)),axis=(1,2,3))/255
 return d
def rgb_metrics(lo,hi,motion):
 # Interior excludes the onset/offset jumps of brief state changes; a
 # visual scheduler has access to those jumps too, so report both.
 interior=motion[lo:hi-1]
 edges=motion[max(0,lo-1):min(N-1,hi)]
 def rank(xs):
  return float(np.mean([np.mean(motion<x)+.5*np.mean(motion==x) for x in xs])) if len(xs) else None
 return {"rgb_mean_absdiff":float(edges.mean()) if len(edges) else None,
         "rgb_frame_rank":rank(edges),
         "rgb_interior_rank":rank(interior),
         "rgb_density_ratio_including_boundaries":float(edges.mean()/motion.mean()) if len(edges) and motion.mean()>1e-12 else None}
def metric_row(e,ev,pframes,trace,motion):
 idx=[f for f in range(N) if f/FPS>=e["start_sec"]-1e-8 and f/FPS<e["end_sec"]-1e-8]
 if not idx:raise ValueError("empty_declared_event")
 lo=idx[0];hi=idx[-1]+1
 if hi<=lo:raise ValueError("empty_declared_event")
 assert hi-lo==ev["declared_frames"],(e,lo,hi,ev)
 rgb=rgb_metrics(lo,hi,motion)
 by={}
 for unit in ev["unit_targets"]:
  seq=[x for x in pframes if x["id"]==unit and lo<=x["f"]<hi]
  valid={x["f"]:x["centroid_px"] for x in seq if x.get("centroid_px") is not None}
  speed=[np.linalg.norm(np.array(valid[f+1])-valid[f])*FPS for f in range(lo,hi-1) if f in valid and f+1 in valid]
  # Projected center motion also measured when mask is partially invisible,
  # but separately; do not treat an invisible motion as visible evidence.
  t=[(z["f"],z["units"].get(unit,{}).get("pix")) for z in trace if lo<=z["f"]<hi]
  proj={f:x for f,x in t if x is not None and all(math.isfinite(y) for y in x)}
  ps=[np.linalg.norm(np.array(proj[f+1])-proj[f])*FPS for f in range(lo,hi-1) if f in proj and f+1 in proj]
  by[unit]={"mask_center_speed_px_s":float(np.mean(speed)) if speed else None,"projected_bbox_center_speed_px_s":float(np.mean(ps)) if ps else None,"mask_pair_fraction":len(speed)/max(1,hi-lo-1)}
 speeds=[x["mask_center_speed_px_s"] for x in by.values() if x["mask_center_speed_px_s"] is not None and x["mask_pair_fraction"]>=.8]
 return dict(id=e["id"],kind=e["type"],window=[lo,hi],declared_frames=hi-lo,source_visible_longest=ev["longest_valid_frames"],source_visible_frames=ev["valid_frames"],
             **rgb,subject_max_visible_centroid_speed_px_s=max(speeds) if speeds else None,subjects=by)
def summ(rows):
 all_e=[dict(task=r["task"],cohort=r["cohort"],**e) for r in rows for e in r["events"]]
 active=[x for x in all_e if x["kind"]!="hold"];short=[x for x in active if x["declared_frames"]<16]
 short8=[x for x in active if x["declared_frames"]<8]
 invisible=[x for x in active if x["source_visible_longest"]<8 and x["declared_frames"]>=8]
 # scene medians, no treating events as independent replicates
 groups={"motion":{"motion"},"state_or_contact":{"state","contact","deform","occlusion","appear","disappear","split","bounce"},"hold":{"hold"}}
 grp={}
 for k,kinds in groups.items():
  es=[x for x in all_e if x["kind"] in kinds];rs=[]
  for r in rows:
   a=[x for x in es if x["task"]==r["task"]]
   if not a:continue
   vs=[x["rgb_frame_rank"] for x in a if x["rgb_frame_rank"] is not None]
   ss=[x["subject_max_visible_centroid_speed_px_s"] for x in a if x["subject_max_visible_centroid_speed_px_s"] is not None]
   rs.append({"task":r["task"],"rank":float(np.median(vs)) if vs else None,"speed":float(np.median(ss)) if ss else None})
  vals=lambda key:[x[key] for x in rs if x[key] is not None]
  grp[k]={"events":len(es),"scenes":len(rs),"scene_median_rgb_rank":float(np.median(vals("rank"))) if vals("rank") else None,"scene_median_visible_centroid_speed_px_s":float(np.median(vals("speed"))) if vals("speed") else None,"per_scene":rs}
 co={}
 for name in sorted(set(r["cohort"] for r in rows)):
  rr=[r for r in rows if r["cohort"]==name];ee=[e for r in rr for e in r["events"] if e["kind"]!="hold"]
  co[name]={"scenes":len(rr),"events":len(ee),"short_event_scenes":sum(any(e["kind"]!="hold" and e["declared_frames"]<16 for e in r["events"]) for r in rr),"short_lt8_event_scenes":sum(any(e["kind"]!="hold" and e["declared_frames"]<8 for e in r["events"]) for r in rr),"budget_feasible_scenes":sum(r["quota16_feasible"] for r in rr)}
 return {"scenes":len(rows),"all_declared_events":len(all_e),"non_hold_events":len(active),"short_lt16_non_hold_events":len(short),"short_lt8_non_hold_events":len(short8),
         "short_lt16_scenes":len(set(e["task"] for e in short)),"short_lt8_scenes":len(set(e["task"] for e in short8)),"short_lt16_events":short,
         "visibility_failed_eight_frames_with_duration_ge8":invisible,
         "quota16_feasible_scenes":sum(r["quota16_feasible"] for r in rows),"groups":grp,"cohorts":co,
         "limits":["Already-seen fitted IRs and self-authored event annotations, NOT prompt-verified importance or independent evaluation.",
                   "No causal inference about renderer event preservation. No global anticorrelation inference from event kind.",
                   "Absolute RGB adjacent-frame change, computed with midrank and including entering/exiting event transitions, is a simple temporal-density signal; a stronger prompt-aware optical-flow/semantic scheduler is a required competitor.",
                   "Quota=16 and local sampling floor=.8 are illustrative; no claim of universally calibrated constraints. Extending an invisible event will not restore missing geometry."]}
def main():
 p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,default=REPO);p.add_argument("--out",type=Path,default=ROOT/"reports/real_event_prevalence.json");a=p.parse_args();repo=a.repo.resolve()
 sys.path.insert(0,str(repo/"scripts"));import cpu_demo as demo
 scenes=read(repo/"examples/frozen_scenes.json")["scenes"];assert len(scenes)==32
 rows=[];at=time.monotonic()
 with tempfile.TemporaryDirectory(prefix="bam-real-event-trace-") as tmp:
  demo.setup_workspace(tmp,None)
  import v42_runner as runner
  from playwright.sync_api import sync_playwright
  demo.use_chrome(runner,"google-chrome");server=runner.V4Server()
  try:
   with sync_playwright() as pw:
    browser,page,errors=runner.browser(pw,server)
    try:
     backend=page.evaluate("()=>{const c=document.createElement('canvas');const g=c.getContext('webgl2');const e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e.UNMASKED_RENDERER_WEBGL)}")
     assert "swiftshader" in backend.lower(),backend
     for s in scenes:
      ip=check(repo,s["final_ir"]);ir=read(ip);vp=check(repo,s["proxy"]);motion=rgb_motion(vp)
      errors.clear();page.reload(wait_until="load",timeout=120000);page.wait_for_function("()=>!!window.BAM4",timeout=120000)
      r=page.evaluate("""ir=>{const co=window.BAM.compile(ir);if(!co.ok)return {co};window.BAM4.initEvents();const p=window.BAM.projection();
        const tr=window.BAM4.trace().map(z=>({f:z.f,units:Object.fromEntries(Object.entries(z.units).map(([id,u])=>[id,{pix:u.pix}]))}));
        return {co,events:p.events,frames:p.frames.map(x=>({f:x.f,id:x.id,centroid_px:x.centroid_px,diam_px:x.diam_px})),trace:tr};
       }""",ir)
      assert r["co"]["ok"] and not errors,(s["task"],errors,r.get("co"))
      evs=[metric_row(e,next(v for v in r["events"] if v["id"]==e["id"]),r["frames"],r["trace"],motion) for e in ir["events"]]
      evt=[Event(e["window"][0],e["window"][1],1 if e["kind"]=="hold" else 16,e["id"]) for e in evs]
      c=certify(N,evt,Fraction(4,5));feasible=c.minimum<=N
      if feasible:schedule(c,evt,N).audit(evt)
      row={"task":s["task"],"cohort":s["cohort"],"ir_sha256":sha(ip),"proxy_sha256":sha(vp),"events":evs,"quota16_minimum":c.minimum,"quota16_feasible":feasible}
      rows.append(row);print(s["task"],len(evs),"min",c.minimum,flush=True)
      a.out.write_text(json.dumps({"status":"RUNNING","rows":rows},indent=2)+"\n")
    finally:browser.close()
  finally:server.close()
 r={"status":"PASS_CPU_DISCOVERY_ONLY","renderer_backend":backend,"gpu_inference":0,"wall_seconds":time.monotonic()-at,"summary":summ(rows),"rows":rows}
 a.out.write_text(json.dumps(r,indent=2)+"\n");print({k:v for k,v in r["summary"].items() if k not in ["groups","short_lt16_events","visibility_failed_eight_frames_with_duration_ge8"]},flush=True)
if __name__=="__main__":main()
