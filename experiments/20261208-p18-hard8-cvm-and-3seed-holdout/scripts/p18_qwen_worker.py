"""One guarded resident Qwen service per evaluation group; all calls fresh
and arm-blind. No shared endpoint race. Parent GPU visibility disabled after
launch; only its vLLM child owns the lease."""
from common import *
from p15_worker_admit import admit
from p18_contract import verify
import argparse,sys,signal,socket,secrets,urllib.request,concurrent.futures as cf,fcntl
def port():
 with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);p.add_argument("--mode",choices=["gate_bam","cvm_service"],required=True);p.add_argument("--service-slot");a=p.parse_args()
 verify(gpu=True);first=admit(a.card);pt=port();key=secrets.token_hex(24);env=os.environ.copy();env["VLLM_USE_FLASHINFER_SAMPLER"]="0"
 rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(a.worker_id.encode()).hexdigest()[:10]);(X/rel).mkdir(parents=True,exist_ok=True);env["VLLM_RPC_BASE_PATH"]=str(rel)
 ep=dict(base_url=f"http://127.0.0.1:{pt}/v1",api_key=key)
 endpoint=X/"artifacts/private_endpoints"/(a.worker_id+".json");endpoint.parent.mkdir(parents=True,exist_ok=True)
 service_endpoint=X/"configs/qwen_endpoints"/(a.worker_id+".json")
 if a.mode=="cvm_service":service_endpoint.parent.mkdir(parents=True,exist_ok=True)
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
  if a.mode=="cvm_service":
   assert a.service_slot
   tmp=service_endpoint.with_suffix(".partial");fd=os.open(tmp,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600)
   with os.fdopen(fd,"w") as f:json.dump({**ep,"model":"qwen/qwen3.8-27b"},f)
   tmp.replace(service_endpoint)
   drain=X/"artifacts/cvm_service_stop"/(a.worker_id+".json")
   while not (X/"reports/cvm_service_shutdown.json").exists() and not drain.exists():
    if (X/"reports/STOP").exists():raise KeyboardInterrupt("stage stop")
    if child.poll() is not None:raise RuntimeError("owned vLLM service exited")
    time.sleep(.5)
   result={"service_drained":True};ok=True
  else:
   # The P13 gate sees only the original prompt and preview; the frozen
   # P15 coding driver sees only its exact prompt-only row, never the gate.
   from p13_gate import run_gate
   from p15_coding import run_case,path
   jobs=read(a.group);gates={q["case"]:q for q in read(X/"configs/gate_inputs.json")}
   def one(q):
    pid=q["id"];gp=X/"reports/online_gate"/pid/"fj_k8_j2.json"
    z=load(gp)
    if z.get("status") not in ("PASS","FAIL"):z=run_gate(gates[pid])
    assert z["status"] in ("PASS","FAIL")
    c=run_case(q,"v4.2");assert c["status"] in ("PASS","FAIL")
    return pid,{"gate_status":z["status"],"coding_status":c["status"],"blind_status":c["blind"]["status"]}
   with cf.ThreadPoolExecutor(max_workers=2) as pool:
    for f in cf.as_completed([pool.submit(one,q) for q in jobs]):
     k,v=f.result();result[k]=v
   ok=len(result)==len(jobs)
 except BaseException as e:err_=err(e);ok=False;print(err_["traceback"],flush=True)
 finally:
  endpoint.unlink(missing_ok=True)
  service_endpoint.unlink(missing_ok=True)
  if child.poll() is None:child.terminate()
  try:child.wait(timeout=15)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  log.close()
  out=X/"reports"/("cvm_service_groups" if a.mode=="cvm_service" else "bam_gate_groups")/((a.service_slot or Path(a.group).stem)+".json")
  write(out,dict(status="PASS" if ok else "FAIL",results=result,worker=a.worker_id,card=a.card,wall_seconds=time.perf_counter()-t,error=err_,at=now()))
 return 0 if ok else 75 if err_ and err_.get("type")=="KeyboardInterrupt" else 1
if __name__=="__main__":raise SystemExit(main())
