"""P5 outer policy only. Import frozen BAM-4D v2 without editing its source."""
import coding_driver as cd
import coding_model as cm
from pathlib import Path
import argparse,concurrent.futures,subprocess,time,json,os,fcntl,traceback
ROOT=cd.ROOT
REMOTE="experiments/20261201-p5-video-first-holdout"
cd.REMOTE=cm.REMOTE=REMOTE
def gates():
 if not cd.LOCAL:
  return {p.stem:cd.load(p) for p in (ROOT/"reports/gates").glob("*.json")}
 code='import json,pathlib;d=pathlib.Path("reports/gates");print(json.dumps({p.stem:json.load(p.open()) for p in d.glob("*.json")}))'
 try:
  z=cd.ssh("cd "+cd.q(REMOTE)+" && python3 -c "+cd.q(code),stdout=subprocess.PIPE,text=True,timeout=20)
  return json.loads(z.stdout)
 except Exception as e:print("gate transport",str(e)[:200],flush=True);return {}
def run(j,gate):
 j=dict(j);original=j["prompt"]
 if gate:
  assert j["method"]=="spec" and not gate.get("gate_pass",False)
  diff=gate.get("failure_diff","") or "The preliminary attempt could not be verified; independently model the original task accurately."
  assert len(diff.encode())<=650,"Unbounded diff";assert gate.get("failure_diff_tokens",0)<200
  j["prompt"]=original+"\n\nObserved failures in the preliminary video (diagnosis, not a new task): "+diff
  j["failure_diff"]=diff;j["failure_diff_tokens"]=gate.get("failure_diff_tokens")
  j["gate_receipt_sha256"]=gate.get("self_digest");j["gate_status"]=gate.get("status")
 out=Path("reports/coding")/(j["id"]+".json")
 try:
  r=cd.coding(j)
  if r["status"]=="PASS":
   # Never pass Failure-Diff into H3's own text. Only the original prompt and identical color legend.
   fr=Path("artifacts/coding")/j["id"]/"final/ir.json";p=ROOT/fr
   if not p.exists():p=cd.fetch(fr)
   ir=cd.load(p);rel=Path("artifacts/coding")/j["id"]/"p5_render_prompt.txt"
   rp=cd.publish(rel,original.strip()+cd.color_suffix(ir))
   r["render_prompt"]={"path":cd.remote(rel) if cd.LOCAL else str(rp),"sha256":cd.h(rp.read_bytes())}
   r["p5_wrapper_status"]="PASS";r["failure_diff_prompt_only"]=bool(gate)
   r["coding_prompt_sha256"]=cd.h(j["prompt"].encode())
   cd.publish(out,r)
  return r
 except Exception as e:
  print(j["id"],traceback.format_exc(),flush=True)
  try:r=cd.load(ROOT/out)
  except Exception:r={k:v for k,v in j.items() if k!="prompt"}
  r.update(status="FAIL",p5_wrapper_error=str(e),finished_at=cd.now())
  cd.publish(out,r);return r
def main():
 p=argparse.ArgumentParser();p.add_argument("--backbone",required=True,choices=("closed","qwen"));p.add_argument("--workers",type=int,default=8);p.add_argument("--direct-only",action="store_true");a=p.parse_args();assert cd.LOCAL==(a.backbone=="closed")
 (ROOT/"logs").mkdir(exist_ok=True);lock=(ROOT/"logs"/("p5_coding_"+a.backbone+".lock")).open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 jobs=[j for j in cd.load(ROOT/"configs/coding_jobs.json") if j["backbone"]==a.backbone and (not a.direct_only or j["method"]=="direct")]
 active={};done=set();last=0;g={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
  while len(done)<len(jobs):
   if time.monotonic()-last>10:
    g=gates();last=time.monotonic()
   for j in jobs:
    jid=j["id"]
    if jid in done or jid in active:continue
    if j["method"]=="spec":
     gi=g.get(j["pilot"])
     if gi is None:continue
     if gi.get("gate_pass"):done.add(jid);continue
    else:gi=None
    out=ROOT/"reports/coding"/(jid+".json")
    if out.exists():
     try:
      prev=cd.load(out)
      if (prev.get("status")=="PASS" and "render_prompt" in prev) or prev.get("status")=="FAIL":done.add(jid);continue
     except Exception:pass
    if len(active)<a.workers:active[jid]=pool.submit(run,j,gi)
   for jid,f in list(active.items()):
    if f.done():
     try:f.result()
     except Exception as e:print(jid,type(e).__name__,str(e)[:150],flush=True)
     active.pop(jid);done.add(jid)
   if len(done)<len(jobs):time.sleep(2)
 r=dict(status="PASS",backbone=a.backbone,terminal=len(done),planned=len(jobs),at=cd.now())
 cd.publish(Path("reports")/("p5_coding_done_"+a.backbone+".json"),r);print(r,flush=True)
if __name__=="__main__":main()
