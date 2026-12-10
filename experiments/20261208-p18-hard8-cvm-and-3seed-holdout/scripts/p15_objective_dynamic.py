"""One admitted resident frozen non-VLM detector/tracker. Every original and
calibrated receipt gets its own SHA-bound terminal output."""
from common import *
from p15_worker_admit import admit
import argparse
def main():
    a=argparse.ArgumentParser();a.add_argument("--group",required=True);a.add_argument("--card",type=int,required=True);a.add_argument("--worker-id",required=True);q=a.parse_args()
    first=admit(q.card)
    import torch
    admit(q.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
    from p6_objective_eval import Eval,Calibrated
    jobs=read(q.group);ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
    res={}
    for a in jobs:
        j=a["job"];v=read(j["receipt"])["worker"]["video"];assert sha(v["path"])==v["sha256"]
        dest=Path(a["result"]);z=load(dest)
        if z.get("status")=="PASS":assert z["video_sha256"]==v["sha256"];res[a["id"]]="PASS";continue
        if dest.exists():
            backup=X/"reports/eval_attempts"/a["kind"]/(j["id"]+"_"+str(time.time_ns())+".json");backup.parent.mkdir(parents=True,exist_ok=True);dest.rename(backup)
        t=time.perf_counter();z=dict(job=j["id"],status="FAIL",video_sha256=v["sha256"],protocol="frozen original P5" if a["kind"]=="objective" else "frozen P6.5 NMS=.5 / exclusive identities / late detection")
        try:z.update(status="PASS",result=(ev if a["kind"]=="objective" else cal).run(j,v))
        except Exception as e:z["error"]=err(e);print(z["error"]["traceback"],flush=True)
        z["wall_seconds"]=time.perf_counter()-t;write(dest,z);res[a["id"]]=z["status"];print(now(),a["kind"],j["id"],z["status"],z.get("result",{}).get("score"),flush=True)
    ok=all(v=="PASS" for v in res.values());write(X/"reports/objective_groups/objective_slot_0.json",dict(status="PASS" if ok else "FAIL",results=res,card=q.card,worker=q.worker_id,at=now()))
    del ev,cal;torch.cuda.empty_cache();return int(not ok)
if __name__=="__main__":raise SystemExit(main())
