from common import *
from eval_local import evaluate_axis,AXES
from qwen_stage import available_runs
from pathlib import Path
# Fill the fourth engine sequence after the initial Style jobs have finished.
# Pick the opposite end of the unclaimed queue; mark the in-progress judgment
# truthfully so the already-running recovery follower skips it.
server=read(X/"reports/qwen_server.json")
assert server["status"]=="RUNNING" and server.get("ready_at")
pid=server["server_pid"];proc=Path(f"/proc/{pid}")
cmd=proc.joinpath("cmdline").read_bytes().split(b"\0")
assert str(X/"scripts/vllm_cli.py").encode() in cmd and b"serve" in cmd and proc.joinpath("cwd").resolve()==X
key=next(p.split(b"=",1)[1].decode() for p in proc.joinpath("environ").read_bytes().split(b"\0") if p.startswith(b"VLLM_API_KEY="))
url=f"http://127.0.0.1:{server['port']}"
receipt=X/"reports/qwen_extra_worker.json"
r={"status":"RUNNING","started_at":now(),"results":[],"mode":"one extra sequence for the existing single-GPU server; opposite queue end and truthful RUNNING claim"}
write(receipt,r)
claimed=None
try:
    while proc.exists() and not (X/"reports/generation_stage_done.json").exists():
        options=[]
        for case in available_runs():
            out=X/"artifacts/evaluation"/case["id"]
            for axis in AXES:
                jf=out/f"{axis}.judgment.json"
                if jf.exists() and read(jf).get("status")=="FAIL":
                    # Only original HTTP-400 failures not yet taken by the follower.
                    if not (out/f"{axis}.attempt2.request.json").exists():
                        options.append((case,axis,jf))
        if len(options)<2: break
        case,axis,jf=options[-1]
        previous=read(jf)
        if previous.get("status")!="FAIL" or (jf.parent/f"{axis}.attempt2.request.json").exists():
            continue
        write(jf.parent/f"{axis}.attempt1.judgment.json",previous)
        write(jf,{"job":case["id"],"case":case["case"],"axis":axis,"status":"RUNNING","owner":"extra_worker","started_at":now(),"prior_failed_judgment":str(jf.parent/f"{axis}.attempt1.judgment.json")})
        claimed=(jf,previous)
        v=evaluate_axis(case,axis,url,key)
        claimed=None
        r["results"].append({"job":case["id"],"axis":axis,"status":v["status"],"score":v.get("score"),"error":v.get("error",{}).get("message")})
        write(receipt,r)
    r["status"]="PASS"
except BaseException as e:
    if claimed:
        jf,prev=claimed
        if read(jf).get("status")=="RUNNING":write(jf,prev)
    r["status"]="FAIL";r["error"]=record_error(e);print(r["error"]["traceback"],flush=True)
finally:
    r["finished_at"]=now();write(receipt,r)
    print(now(),"extra recovery worker ended",r["status"],len(r["results"]),flush=True)
raise SystemExit(r["status"]!="PASS")

