"""Single-card resident H3 pool. Claim a small batch atomically, preserve
completed video receipts, dynamically add cards through the strict guard."""
from common import *
from p15_worker_admit import admit
import argparse,fcntl,sys
def valid(j):
    r=load(j["receipt"])
    if r.get("status")!="PASS":return False
    w=r["worker"];assert w["video"]["path"]==j["output"] and sha(w["video"]["path"])==w["video"]["sha256"]
    assert w["seed"]==j["seed"] and w["steps"]==20 and len(w["step_trace"])==20 and w.get("initial_noise")
    if j["type"]=="ref":
        assert [s["proxy_rows"] for s in w["step_trace"]]==[18870]*5+[0]*15 and all(s["style_active"] for s in w["step_trace"])
        assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"] and w["proxy"]["sha256"]==read(j["coding_receipt"])["proxy"]["sha256"]
    return True
def terminal(j):return valid(j) or load(j["receipt"]).get("status") in ("SKIP","FAIL_FINAL")
def main():
    a=argparse.ArgumentParser();a.add_argument("--group",required=True);a.add_argument("--card",type=int,required=True);a.add_argument("--worker-id",required=True);a.add_argument("--mode",choices=("pure","ref"),required=True);q=a.parse_args()
    first=admit(q.card)
    from p18_contract import verify
    verify(gpu=True)
    import torch
    from p18_h3_engine import Resident
    admit(q.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
    jobs=read(q.group);claims=X/"logs/render_claims";claims.mkdir(parents=True,exist_ok=True)
    # Stable mixed-arm order, independent of outcome/scores.
    jobs.sort(key=lambda j:hashlib.sha256(("p18-render-fixed:"+j["id"]).encode()).hexdigest())
    rec={"status":"RUNNING","worker":q.worker_id,"card":q.card,"started_at":now(),"batches":[],"pre_gpu_snapshot":first}
    path=X/"reports/workers"/(q.worker_id+".json");write(path,rec);r=None;owned=[]
    try:
        while True:
            if (X/"reports/STOP").exists():raise KeyboardInterrupt("stage stop")
            batch=[];locks=[];remaining=[j for j in jobs if not terminal(j)]
            if not remaining:break
            for j in remaining:
                f=(claims/(j["id"]+".lock")).open("a")
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:f.close();continue
                if terminal(j):f.close();continue
                p=Path(j["receipt"]);z=load(p)
                if z.get("status")=="FAIL":
                    ad=X/"reports/render_attempts"/j["id"];ad.mkdir(parents=True,exist_ok=True)
                    p.rename(ad/(str(time.time_ns())+".json"))
                    if len(list(ad.glob("*.json")))>=2:
                        write(p,{**z,"status":"FAIL_FINAL","reason":"two technical attempts; no new seed or valid result replaced"});f.close();continue
                locks.append(f);batch.append(j)
                if len(batch)>=(4 if q.mode=="pure" else 2):break
            if not batch:
                # All remaining jobs are currently owned by another worker.
                # Release this replica rather than idle with model memory.
                break
            try:
                if r is None:r=Resident(q.mode);rec["model_load_seconds"]=r.load_seconds;write(path,rec)
                n=len(rec["batches"]);b=r.batch(batch,f"batch_{n:04d}",q.worker_id,q.card);rec["batches"].append(b);write(path,rec)
                owned.extend(j["id"] for j in batch if valid(j))
            finally:
                for f in locks:f.close()
        rec["status"]="PASS"
    except BaseException as e:rec["status"]="FAIL";rec["error"]=err(e);print(rec["error"]["traceback"],flush=True)
    finally:
        if r is not None:r.close()
        rec["finished_at"]=now();write(path,rec)
        write(X/"reports"/("native_groups" if q.mode=="pure" else "ref_groups")/(Path(q.group).stem+".json"),{"status":rec["status"],"worker":q.worker_id,"card":q.card,"passed":owned,"at":now(),"error":rec.get("error")})
    return int(rec["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
