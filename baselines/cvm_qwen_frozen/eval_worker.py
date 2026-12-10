"""Only new-arm evaluation; scoring implementations are exact copies of P6.5.
Do not call old P6.5 main() (it also revisits the earlier Pure style rows).
"""
from common import *
import argparse,concurrent.futures as cf,sys
METHOD=read(X/"configs/stage_spec.json")["method"]
def validate_jobs(q):
    allowed={j["id"]:j for j in read(X/"configs/render_jobs.json")}
    assert q and len({j["id"] for j in q})==len(q)
    for j in q:assert allowed[j["id"]]==j and j["method"]==METHOD
def status(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def current(p,v):
    r=status(p)
    if r.get("status")=="PASS":
        assert r.get("video_sha256")==v["sha256"],"never rescore a different hash over a valid result"
        return True
    if p.exists():
        # Preserve failed attempts; only missing/technical failures are retried.
        dst=X/"reports/eval_attempts"/p.parent.name/(p.stem+"_"+str(time.time_ns())+".json");dst.parent.mkdir(parents=True,exist_ok=True);p.rename(dst)
    return False
def delivered(j):
    r=read(j["receipt"]);assert r["status"]=="PASS";v=r["worker"]["video"]
    assert v["path"]==j["output"] and sha(v["path"])==v["sha256"]
    return v
def objective(q,card):
    from gpu_helpers import admit
    admit(card)
    import torch
    admit(card,allow_own=True);torch.cuda.init();assert torch.cuda.device_count()==1
    from p6_objective_eval import Eval,Calibrated
    assert all(j["difficulty"]=="Medium" for j in q)
    ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
    for j in q:
        v=delivered(j)
        for k,engine in (("objective",ev),("objective_calibrated",cal)):
            p=X/"reports"/k/(j["id"]+".json")
            if current(p,v):continue
            t=time.perf_counter();z={"job":j["id"],"status":"FAIL","video_sha256":v["sha256"],"protocol":"P5 frozen original" if k=="objective" else "P6.5 calibrated: DINO NMS=.5 + exclusive labels + earliest independent detection; abstain invalid tracks"}
            try:z.update(status="PASS",result=engine.run(j,v))
            except Exception as e:z["error"]=err(e);print(z["error"]["traceback"],flush=True)
            z["wall_seconds"]=time.perf_counter()-t;write(p,z);print(now(),k,j["id"],z["status"],z.get("result",{}).get("score"),flush=True)
    del ev,cal;torch.cuda.empty_cache()
def vlm(q):
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    from p6_vlm_eval import one,style
    def run(j,k):
        v=delivered(j);p=X/"reports"/("evaluation" if k=="final" else "style_eval")/(j["id"]+".json")
        if current(p,v):return
        try:(one if k=="final" else style)(j)
        except Exception as e:write(p,{"status":"FAIL","job":j["id"],"video_sha256":v["sha256"],"error":err(e)});print(err(e)["traceback"],flush=True)
        print(now(),k,j["id"],status(p).get("status"),flush=True)
    # Same frozen rubrics and request payloads; independent final/appearance
    # axes need not wait at a global barrier. Exactly one future per new
    # (job, axis), and valid PASS receipts remain immutable.
    axes=[(j,k) for k in ("final","style") for j in q]
    assert len({(j["id"],k) for j,k in axes})==len(axes)
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for f in cf.as_completed([ex.submit(run,j,k) for j,k in axes]):f.result()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["objective","vlm"],required=True);p.add_argument("--queue",type=Path,required=True);p.add_argument("--card",type=int);a=p.parse_args();q=read(a.queue);validate_jobs(q)
    (objective(q,a.card) if a.kind=="objective" else vlm(q))
