"""Frozen P5/P6.5 evaluation, batched per newly delivered video; native FPS labels."""
from common import *
import argparse,concurrent.futures as cf,sys,fcntl
def current_eval(p,v):
    if not p.exists():return False
    r=read(p)
    if r.get("status")=="PASS" and r.get("video_sha256")==v["sha256"]:return True
    if r.get("status")=="PASS":
        dst=X/"reports/stale_adapter_evaluations"/p.parent.name/(p.stem+"_"+str(time.time_ns())+".json");dst.parent.mkdir(parents=True,exist_ok=True);p.rename(dst)
    return False
def objective(q,card):
    from guard import admit
    admit(card,"initial")
    import torch
    admit(card,"before_cuda_init",already_admitted=True);torch.cuda.init();assert torch.cuda.device_count()==1
    from p6_objective_eval import Eval,Calibrated
    ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
    for j in q:
        if not Path(j["receipt"]).exists():continue
        r=read(j["receipt"])
        if r["status"]!="PASS":continue
        v=r["worker"]["video"]
        for key,e in (("objective",ev),("objective_calibrated",cal)):
            p=X/"reports"/key/(j["id"]+".json")
            if current_eval(p,v):continue
            t=time.perf_counter();z={"job":j["id"],"status":"FAIL","video_sha256":v["sha256"],"protocol":"P5 frozen original" if key=="objective" else "P6.5 calibrated: DINO NMS=.5 + exclusive labels + earliest independent detection; abstain invalid tracks"}
            try:z.update(status="PASS",result=e.run(j,v))
            except Exception as exc:z["error"]=err(exc);print(z["error"]["traceback"],flush=True)
            z["wall_seconds"]=time.perf_counter()-t;write(p,z);print(now(),key,j["id"],z["status"],z.get("result",{}).get("score"),flush=True)
    del ev,cal;torch.cuda.empty_cache()
def vlm(q):
    from p6_vlm_eval import one,style
    def work(j,kind):
        lock_dir=X/"logs/eval_locks";lock_dir.mkdir(parents=True,exist_ok=True)
        with (lock_dir/(j["id"]+"_"+kind+".lock")).open("a") as lf:
            fcntl.flock(lf,fcntl.LOCK_EX)
            return locked_work(j,kind)
    def locked_work(j,kind):
        out=X/"reports"/("evaluation" if kind=="final" else "style_eval")/(j["id"]+".json")
        if not Path(j["receipt"]).exists():return
        run=read(j["receipt"])
        if run["status"]!="PASS":return
        if current_eval(out,run["worker"]["video"]):return
        try:(one if kind=="final" else style)(j)
        except Exception as e:
            write(out,{"job":j["id"],"status":"FAIL","error":err(e)});print(j["id"],kind,err(e)["traceback"],flush=True)
        print(now(),"VLM",kind,j["id"],read(out).get("status") if out.exists() else "MISSING",flush=True)
    with cf.ThreadPoolExecutor(max_workers=12) as e:
        for p in cf.as_completed([e.submit(work,j,k) for j in q for k in ("final","style")]):p.result()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["objective","vlm"],required=True);p.add_argument("--queue",required=True,type=Path);p.add_argument("--card",type=int);a=p.parse_args()
    (objective(read(a.queue),a.card) if a.kind=="objective" else vlm(read(a.queue)))
