"""Both unmodified frozen P5 and P6.5 objective engines, using new output files."""
from common import *
from gpu_helpers import admit
from eval_common import eligible,available,unavailable,current
import argparse
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 first=admit(a.card);import torch;admit(a.card,allow_own=True,initial_proof=first)
 from p6_objective_eval import Eval,Calibrated
 ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
 jobs=[j for j in eligible("objective") if j["difficulty"]=="Medium" and j["stage"] in ("A","B")];todo={j["id"]:j for j in jobs};results={}
 while todo:
  for jid,j in list(todo.items()):
   r=available(j)
   if not r:
    if unavailable(j):results[jid]="GENERATION_MISSING";todo.pop(jid)
    continue
   v=r["worker"]["video"];axis=[]
   for k,eng in [("objective",ev),("objective_calibrated",cal)]:
    out=X/"reports"/k/(jid+".json")
    if current(out,v):axis.append("PASS");continue
    t=time.perf_counter();z=dict(job=jid,status="FAIL",video_sha256=v["sha256"],protocol="frozen original P5" if k=="objective" else "frozen P6.5 NMS .5 / calibrated identity and motion")
    try:z.update(status="PASS",result=eng.run(j,v))
    except Exception as e:z["error"]=err(e);print(z["error"]["traceback"],flush=True)
    z["wall_seconds"]=time.perf_counter()-t;write(out,z);axis.append(z["status"]);print(now(),k,jid,z["status"],flush=True)
   results[jid]="PASS" if all(k=="PASS" for k in axis) else "FAIL";todo.pop(jid)
  if todo:time.sleep(1)
 write(X/"reports/objective_done.json",dict(status="PASS" if all(v=="PASS" for v in results.values()) else "PARTIAL",processed=results,at=now(),card=a.card))
 return int(any(v!="PASS" for v in results.values()))
if __name__=="__main__":raise SystemExit(main())
