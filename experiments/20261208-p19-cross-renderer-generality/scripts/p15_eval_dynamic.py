"""One guarded resident Qwen service per evaluation group; all calls fresh
and arm-blind. No shared endpoint race. Parent GPU visibility disabled after
launch; only its vLLM child owns the lease."""
from common import *
from p15_worker_admit import admit
import argparse,sys,signal,socket,secrets,urllib.request,concurrent.futures as cf,fcntl
def port():
 with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);p.add_argument("--mode",choices=["evaluation"],default="evaluation");p.add_argument("--version",default="v4.2");a=p.parse_args()
 first=admit(a.card);pt=port();key=secrets.token_hex(24);env=os.environ.copy();env["VLLM_USE_FLASHINFER_SAMPLER"]="0"
 rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(a.worker_id.encode()).hexdigest()[:10]);(X/rel).mkdir(parents=True,exist_ok=True);env["VLLM_RPC_BASE_PATH"]=str(rel)
 ep=dict(base_url=f"http://127.0.0.1:{pt}/v1",api_key=key)
 endpoint=X/"artifacts/private_endpoints"/(a.worker_id+".json");endpoint.parent.mkdir(parents=True,exist_ok=True)
 args=["serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(pt),"--api-key",key,"--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88","--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling","--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2","--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
 log=(X/"logs"/(a.worker_id+"_vllm.log")).open("a");child=subprocess.Popen([sys.executable,str(X/"scripts/p15_qwen_entry.py"),str(a.card),*args],env=env,cwd=X,stdout=log,stderr=subprocess.STDOUT)
 def stop(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop);result={};t=time.perf_counter();err_=None
 try:
  while time.perf_counter()-t<420:
   if child.poll() is not None:raise RuntimeError("vLLM exited "+str(child.returncode))
   try:
    req=urllib.request.Request(ep["base_url"]+"/models",headers={"Authorization":"Bearer "+key})
    with urllib.request.urlopen(req,timeout=2) as f:z=json.load(f)
    if any(r["id"]=="qwen/qwen3.8-27b" for r in z["data"]):break
   except Exception:time.sleep(1)
  else:raise TimeoutError("Qwen ready timeout")
  fd=os.open(endpoint,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
  with os.fdopen(fd,"w") as f:json.dump(ep,f)
  os.environ.update(P15_QWEN_ENDPOINT=str(endpoint),P15_QWEN_PID=str(child.pid),P15_PHYSICAL_GPU=str(a.card),CUDA_VISIBLE_DEVICES="")
  ready_seconds=time.perf_counter()-t;print(now(),"QWEN_READY",a.worker_id,round(ready_seconds,1),flush=True)
  jobs=read(a.group)
  from p6_vlm_eval import one,style
  claims=X/"logs/evaluation_claims";claims.mkdir(parents=True,exist_ok=True)
  def done(q):return load(q["result"]).get("status") in ("PASS","FAIL_FINAL")
  def loop():
    out={}
    while True:
      if (X/"reports/STOP").exists():raise RuntimeError("stage stop")
      pending=[q for q in jobs if not done(q)]
      if not pending:return out
      claimed=False
      for q in pending:
        with (claims/(q["id"].replace(":","_")+".lock")).open("a") as lock:
          try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
          except BlockingIOError:continue
          if done(q):continue
          claimed=True;j=q["job"];rr=read(j["receipt"]);assert rr["status"]=="PASS"
          v=rr["worker"]["video"];assert sha(v["path"])==v["sha256"]
          dest=Path(q["result"]);old=load(dest)
          if dest.exists():
            bk=X/"reports/eval_attempts"/q["kind"]/j["id"];bk.mkdir(parents=True,exist_ok=True);dest.rename(bk/(str(time.time_ns())+".json"))
            if len(list(bk.glob("*.json")))>=3:
              write(dest,{**old,"status":"FAIL_FINAL","reason":"three bounded execution attempts; same frozen rubric; no valid judgment replaced"})
              out[q["id"]]="FAIL_FINAL";break
          try:(style if q["kind"]=="style" else one)(j)
          except Exception as e:write(dest,dict(status="FAIL",job=j["id"],video_sha256=v["sha256"],error=err(e)))
          z=load(dest);out[q["id"]]=z.get("status","FAIL");print(now(),"EVALUATION",q["id"],out[q["id"]],flush=True)
          break
      if not claimed:return out
  with cf.ThreadPoolExecutor(max_workers=6) as pool:
    fs=[pool.submit(loop) for _ in range(6)]
    for f in cf.as_completed(fs):result.update(f.result())
  # Other live replicas can own remaining jobs; free this replica.
  ok=all(v in ("PASS","FAIL_FINAL") for v in result.values()) or all(done(q) for q in jobs)
 except BaseException as e:err_=err(e);ok=False;print(err_["traceback"],flush=True)
 finally:
  endpoint.unlink(missing_ok=True)
  if child.poll() is None:child.terminate()
  try:child.wait(timeout=15)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  log.close()
  write(X/"reports"/("coding_groups_"+a.version if a.mode=="coding" else "qwen_groups")/(Path(a.group).stem+".json"),dict(status="PASS" if ok else "FAIL",results=result,worker=a.worker_id,card=a.card,wall_seconds=time.perf_counter()-t,error=err_,at=now()))
 return 0 if ok else 75 if err_ and err_.get("type")=="KeyboardInterrupt" else 1
if __name__=="__main__":raise SystemExit(main())
