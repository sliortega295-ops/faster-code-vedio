from common import *
from eval_local import AXES,evaluate_axis
from qwen_stage import available_runs
import threading,concurrent.futures,argparse
p=argparse.ArgumentParser();p.add_argument("--workers",type=int,default=3)
a=p.parse_args()
server=read(X/"reports/qwen_server.json")
assert server["status"]=="RUNNING" and server.get("ready_at")
pid=server["server_pid"];proc=Path(f"/proc/{pid}")
cmd=proc.joinpath("cmdline").read_bytes().split(b"\0")
assert str(X/"scripts/vllm_cli.py").encode() in cmd and b"serve" in cmd
assert proc.joinpath("cwd").resolve()==X
key=next(p.split(b"=",1)[1].decode() for p in proc.joinpath("environ").read_bytes().split(b"\0") if p.startswith(b"VLLM_API_KEY="))
url=f"http://127.0.0.1:{server['port']}"
done=X/"reports/generation_complete_for_recovery.json"
report=X/"reports/qwen_recovery_follow.json"
receipt={"server_attempt":server["attempt"],"server_pid":pid,"started_at":now(),
         "mode":"Retry completed FAIL axes against same live service with corrected local video loader/presampled processor handling; old primary controller handles first requests and style",
         "results":[],"status":"RUNNING"}
write(report,receipt)
attempted=set();pending={}
manual=("h3__product_cinematography_01__keep0","prompt_anchored_structure")
def manual_done():
    log=X/"logs/qwen_video_recovery_once.log"
    return log.exists() and "eval result" in log.read_text(errors="replace")
try:
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        while True:
            if not proc.exists(): raise RuntimeError("Verified original local API process exited during recovery")
            runs=available_runs()
            states={}
            for r in runs:
                for axis in AXES:
                    k=(r["id"],axis);f=X/"artifacts/evaluation"/r["id"]/f"{axis}.judgment.json"
                    state=read(f)["status"] if f.exists() else "NOT_RUN"
                    states[k]=state
                    if state!="FAIL" or k in attempted or (k==manual and not manual_done()):continue
                    if len(pending)>=a.workers:continue
                    attempted.add(k)
                    pending[pool.submit(evaluate_axis,r,axis,url,key)]=k
            if pending:
                fs,_=concurrent.futures.wait(pending,timeout=3,return_when=concurrent.futures.FIRST_COMPLETED)
                for f in fs:
                    k=pending.pop(f);res=f.result();receipt["results"].append({"job":k[0],"axis":k[1],"status":res["status"],"score":res.get("score"),"error":res.get("error",{}).get("message")})
                    write(report,receipt)
            else:
                if done.exists() and states and all(v!="NOT_RUN" for v in states.values()) and (states.get(manual)!="FAIL" or manual_done()):
                    failed=[{"job":k[0],"axis":k[1]} for k,v in states.items() if v!="PASS"]
                    if not failed:
                        receipt["status"]="PASS"
                        write(X/"reports/generation_stage_done.json",{"at":now(),"all_existing_generated_candidates_scored":True,"evaluation_axes_passed":len(states),"generation_marker":str(done)})
                        break
                    if all((v["job"],v["axis"]) in attempted for v in failed):
                        receipt["status"]="PARTIAL";receipt["unresolved"]=failed;break
                time.sleep(5)
except BaseException as e:
    receipt["status"]="FAIL";receipt["error"]=record_error(e);print(receipt["error"]["traceback"],flush=True)
finally:
    receipt["finished_at"]=now();write(report,receipt)
    print(now(),"recovery follower ended",receipt["status"],len(receipt["results"]),flush=True)
raise SystemExit(receipt["status"]!="PASS")

