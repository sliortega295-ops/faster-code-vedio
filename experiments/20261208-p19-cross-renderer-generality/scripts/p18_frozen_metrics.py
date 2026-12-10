from common import *
import math,statistics as st
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(xs):
 z=[x for x in xs if num(x)];return st.mean(z) if z else None
def fmt(x,d=3):return f"{x:.{d}f}" if num(x) else "NA"
def value(q):return q.get("strict_pass",q.get("pass"))
def addall(xs):return sum(xs) if all(num(x) for x in xs) else None
def rr(p,v):
 z=load(p)
 if z.get("status")!="PASS":return None
 assert z.get("video_sha256")==v["sha256"],p
 return z["result"]
def category(c):return {"spatial_relationships":"Spatial","motion_binding":"Motion","generative_numeracy":"Count"}[c["category"]]

def iou(a,b):
    area=lambda q:max(0,q[2]-q[0])*max(0,q[3]-q[1])
    ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]);return ov/max(1e-18,area(a)+area(b)-ov)

def independent(z,e):
    """Exactly P13's frozen spatial independent-box sensitivity, not primary score."""
    if not z:return {"score":None,"strict_pass":None}
    if e.get("spatial") is None:return {"score":z["score"],"strict_pass":z["strict_pass"],"applicable":False}
    a,b=e["object_1"],e["object_2"];h,w=z["shape"][1:3];fs=[]
    for x in z["frames"]:
        aa,bb=x["boxes"][a],x["boxes"][b];cand=[]
        for u in aa:
            au=u["box"]
            for v in bb:
                bv=v["box"];ov=iou(au,bv);dx=((au[0]+au[2])-(bv[0]+bv[2]))/(2*w);dy=((au[1]+au[3])-(bv[1]+bv[3]))/(2*h)
                rel=("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
                if rel==e["spatial"] and ov<.5:cand.append((.5*(1-ov)+.25*(u["confidence"]+v["confidence"]),ov))
        best=max(cand) if cand else None;fs.append((bool(best),.4+.6*(1-best[1]) if best else .4 if aa and bb else .2 if aa or bb else 0.))
    return {"score":mean([v for _,v in fs]),"strict_pass":sum(x for x,_ in fs)>=12,"independent_frames":sum(x for x,_ in fs),"applicable":True,"threshold":"IoU<0.5; frozen original relation formula"}
def interval_union(xs):
 q=[]
 for a,b in sorted(xs):
  if b<a:continue
  if q and a<=q[-1][1]:q[-1][1]=max(q[-1][1],b)
  else:q.append([a,b])
 return sum(b-a for a,b in q)
def interval(a,b):
 if not a or not b:return None
 try:return (datetime.datetime.fromisoformat(a).timestamp(),datetime.datetime.fromisoformat(b).timestamp())
 except ValueError:return None
def cvm_cost(j):
 p=Path(j["coding_receipt"]);c=read(p);raw=Path(c["original_coding_receipt"]);assert sha(raw)==c["original_coding_receipt_sha256"]
 root=X/"artifacts/coding"/j["id"]/"turns";calls=[];llm=[];cpu=[]
 for f in sorted(root.rglob("model_receipt.json")):
  q=read(f);u=q.get("usage") or {};iv=interval(q.get("started_at"),q.get("finished_at"))
  if iv:llm.append(iv)
  calls.append({"path":str(f),"sha256":sha(f),"status":q.get("status"),"finish_reason":q.get("finish_reason"),"wall_seconds":q.get("wall_seconds"),"usage":{k:u.get(k) for k in FIELDS},"reasoning_count_basis":u.get("reasoning_count_basis"),"logical_turn":next((x for x in f.parts if x.startswith("turn_")),None)})
 cov={k:sum(type(q["usage"].get(k)) is int for q in calls) for k in FIELDS}
 totals={k:sum(q["usage"][k] for q in calls if type(q["usage"].get(k)) is int) for k in FIELDS}
 expected=c.get("model_cost",{});old=expected.get("tokens",{})
 for k in FIELDS:
  if old.get(k+"_known_sum") is not None:assert old[k+"_known_sum"]==totals[k],(j["id"],k)
 if expected.get("attempted_model_calls") is not None:assert len(calls)==expected["attempted_model_calls"]
 unreceipted=[str(p) for p in root.glob("turn_*/attempt_*") if p.is_dir() and not (p/"model_receipt.json").exists()]
 unknown=sum(not(type(q["usage"].get("input_tokens")) is int and type(q["usage"].get("output_tokens")) is int) for q in calls)+len(unreceipted)
 for q in c.get("render_records",[]):
  iv=interval(q.get("started_at"),q.get("finished_at"))
  if iv:cpu.append(iv)
 L=interval_union(llm);C=interval_union(cpu);both=interval_union(llm+cpu);recorded=c.get("wall_seconds");wall=max(recorded,both) if num(recorded) else both
 tools=c.get("tool_records",[]);edits={q["turn"] for q in tools if q.get("status")=="PASS" and q.get("name") in ("write_file","replace_text") and str(q.get("result",{}).get("path","")).startswith("case/")}
 turns=c.get("interaction_rounds",len(list(root.glob("turn_*"))))
 failed_edits=sum(q.get("status")!="PASS" and q.get("name") in ("write_file","replace_text") for q in tools)
 z={"coding_status":c["status"],"coding_tokens":totals["input_tokens"]+totals["output_tokens"],"token_input":totals["input_tokens"],"token_cached":totals["cached_input_tokens"],"token_output":totals["output_tokens"],"token_reasoning":totals["reasoning_tokens"],"token_coverage":cov,"token_calls":len(calls),"unknown_core_usage_calls":unknown,"complete_usage":unknown==0,"coding_wall_s":wall,"coding_recorded_active_wall_s":recorded,"coding_llm_s":L,"coding_cpu_union_s":C,"coding_llm_cpu_overlap_s":max(0,L+C-both),"coding_other_s":max(0,wall-both),"proxy_cpu_wall_s":C,"coding_receipt":str(raw),"proxy":c.get("proxy"),"interaction_rounds":turns,"code_edit_turns":len(edits),"non_edit_turns":max(0,turns-len(edits)),"failed_edit_tools":failed_edits,"tool_errors":c.get("tool_errors",sum(q.get("status")!="PASS" for q in tools)),"render_calls":len(c.get("render_records",[])),"render_errors":sum(q.get("status")!="PASS" for q in c.get("render_records",[])),"coding_error":c.get("error"),"token_ledger":calls,"unreceipted_attempts":unreceipted,"cost_basis":"P9 actual provider receipt sums; union of stamped calls/renders, conservative max of active case wall and union; no negative residual"}
 return z

import collections
def nms_count(boxes,across=True):
 # Separate posthoc sensitivity, never replace original or calibrated.
 a=sorted([(l,b) for l,bs in boxes.items() for b in bs],key=lambda q:(-float(q[1]["confidence"]),q[0],tuple(q[1]["box"])))
 keep=[];removed=[]
 for l,b in a:
  ov=[(x,c,iou(b["box"],c["box"])) for x,c in keep if (across or x==l) and iou(b["box"],c["box"])>=.5]
  if ov:
   x,c,v=max(ov,key=lambda q:q[2]);removed.append({"suppressed":l,"retained":x,"iou":v})
  else:keep.append((l,b))
 return collections.Counter(l for l,b in keep),removed
def count_sensitivity(o,e):
 if not o:return {}
 labs=[x.strip() for x in e["objects"].split(",")];nums=[int(x.strip()) for x in e["numbers"].split(",")];out=[]
 for f in o["frames"]:
  counts,removed=nms_count(f["boxes"]);n=sum(counts.get(k,0)==g for k,g in zip(labs,nums))/len(nums)
  out.append({"frame":f["frame"],"exclusive_count":dict(counts),"score":n,"cross_removed":[v for v in removed if v["suppressed"]!=v["retained"]]})
 return {"score":mean([q["score"] for q in out]),"strict":sum(q["score"]==1 for q in out)>=12,"cross_conflict_frames":sum(bool(q["cross_removed"]) for q in out),"frames":out,"basis":"posthoc class-agnostic confidence-greedy IoU>=.5 sensitivity; not ground truth"}
def zero_cost():return {**{k:0 for k in ("coding_tokens","token_input","token_cached","token_output","token_reasoning","token_calls","unknown_core_usage_calls","coding_wall_s","coding_llm_s","coding_cpu_union_s","coding_other_s","proxy_cpu_wall_s")},"coding_status":"NOT_REQUIRED","complete_usage":True}
def score_job(c,j):
 r=load(j["receipt"]);w=r.get("worker",{});v=w.get("video") if r.get("status")=="PASS" else None
 if v:assert sha(v["path"])==v["sha256"]
 o=rr(R/"objective"/(j["id"]+".json"),v) if v and c["difficulty"]=="Medium" else None
 ca=rr(R/"objective_calibrated"/(j["id"]+".json"),v) if v and c["difficulty"]=="Medium" else None
 ev=rr(R/"evaluation"/(j["id"]+".json"),v) if v else None
 ap=rr(R/"style_eval"/(j["id"]+".json"),v) if v else None
 e=read(c["entry_path"]);ind=independent(o,e) if o else {}
 sens=count_sensitivity(o,e) if o and c["category"]=="generative_numeracy" else {}
 score=o if c["difficulty"]=="Medium" else ev
 return {"job_id":j["id"],"generation_status":r.get("status","MISSING"),"video":v,"original_score":score.get("score") if score else None,"strict_pass":value(score) if score else None,"calibrated_score":ca.get("score") if ca else None,"calibrated_pass":value(ca) if ca else None,"independent_box_score":ind.get("score"),"independent_box_pass":ind.get("strict_pass"),"count_cross_label_sensitivity":sens,"vlm_score":ev.get("score") if ev else None,"vlm_pass":value(ev) if ev else None,"appearance":ap.get("score") if ap else None,"naturalness":ap.get("naturalness") if ap else None,"final_review_reason":ev.get("reason") if ev else None,"appearance_reason":ap.get("reason") if ap else None,"h3_service_s":w.get("service_seconds"),"h3_denoise_s":w.get("generation_seconds",w.get("denoise_s")),"h3_peak_vram_mib":w.get("peak_allocated_mib",w.get("torch_peak",{}).get("allocated_mib")),"evaluation_evidence":{k:o[k] for k in ("failure_diff","detected_frames","strict_frame_fraction","background_tracks","objects","direction_correct_fraction") if o and k in o},"calibrated_tracking_valid":ca.get("tracking_valid") if ca else None,"reference_sha256":j.get("style_ref",{}).get("sha256") if j.get("style_ref") else None,"receipt":j["receipt"]}

R=X/"reports"
