"""Resident frozen DINO/SAM/CoTracker3; original preview and draft scores,
plus exact P6.5 calibrated draft evaluation. No historical files rewritten."""
from common import *
from p14_worker_admit import admit
import argparse,sys
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 first=admit(a.card)
 import torch
 admit(a.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
 from p6_objective_eval import Eval,Calibrated
 js=read(a.group);result={};t=time.perf_counter();ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
 for j in js:
  r=read(j["receipt"]);assert r["status"]=="PASS";v=r["worker"]["video"];assert sha(v["path"])==v["sha256"]
  required=[("objective",ev)]+([("objective_calibrated",cal)] if j["method"].startswith("v4") else [])
  for k,engine in required:
   dest=X/"reports"/k/(j["id"]+".json");z=load(dest)
   if z.get("status")=="PASS":
    assert z["video_sha256"]==v["sha256"];result[k+":"+j["id"]]="PASS";continue
   if dest.exists():
    backup=X/"reports/eval_attempts"/k/(j["id"]+"_"+str(time.time_ns())+".json");backup.parent.mkdir(parents=True,exist_ok=True);dest.rename(backup)
   tt=time.perf_counter();z=dict(job=j["id"],status="FAIL",video_sha256=v["sha256"],protocol="frozen original P5" if k=="objective" else "frozen P6.5 NMS=.5 / exclusive identities / late detection")
   try:z.update(status="PASS",result=engine.run(j,v))
   except Exception as e:z["error"]=err(e);print(z["error"]["traceback"],flush=True)
   z["wall_seconds"]=time.perf_counter()-tt;write(dest,z);result[k+":"+j["id"]]=z["status"];print(now(),k,j["id"],z["status"],z.get("result",{}).get("score"),flush=True)
 ok=all(x=="PASS" for x in result.values());write(X/"reports/objective_groups"/(Path(a.group).stem+".json"),dict(status="PASS" if ok else "FAIL",results=result,worker=a.worker_id,card=a.card,wall_seconds=time.perf_counter()-t,at=now()))
 del ev,cal;torch.cuda.empty_cache();return int(not ok)
if __name__=="__main__":raise SystemExit(main())
