from common import *
from gpu_helpers import snapshot,idle,ours,stop_child
from guard import admit
import argparse,signal,socket,secrets,urllib.request,urllib.error,fcntl
def http(url,key,payload=None,timeout=5):
 data=json.dumps(payload).encode() if payload is not None else None
 req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json","Authorization":"Bearer "+key})
 return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=timeout).read())
def main():
 p=argparse.ArgumentParser();p.add_argument("--gpu",type=int,required=True);p.add_argument("--name",required=True);a=p.parse_args();name=a.name;assert name.replace("_","").isalnum()
 lock=(X/"logs"/(name+".lock")).open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 before=admit(a.gpu,"qwen_initial");card=next(c for c in idle(before) if c["index"]==a.gpu)
 record={"status":"STARTING","gpu_id":a.gpu,"uuid":card["uuid"],"started_at":now(),"preflight":before,"peak_vram_mib":0,"foreign_conflicts":[]}
 out=X/"reports/qwen_services"/(name+".json");write(out,record)
 reserve=X/"configs"/("gpu_reservation_"+name+".json");write(reserve,{"active":True,"gpu":a.gpu,"pid":os.getpid(),"at":now()})
 with socket.socket() as sk:sk.bind(("127.0.0.1",0));port=sk.getsockname()[1]
 key=secrets.token_urlsafe(32);url=f"http://127.0.0.1:{port}"
 env={**os.environ,"CUDA_VISIBLE_DEVICES":str(a.gpu),"CUDA_DEVICE_ORDER":"PCI_BUS_ID","VLLM_API_KEY":key,"VLLM_RPC_BASE_PATH":"artifacts/tmp/"+name,"VLLM_USE_FLASHINFER_SAMPLER":"0","VLLM_HOST_IP":"127.0.0.1"}
 recpath=X/"configs/qwen_endpoints"/(name+".json");recpath.parent.mkdir(parents=True,exist_ok=True);(X/"artifacts/tmp"/name).mkdir(parents=True,exist_ok=True)
 command=["bash",str(X/"scripts/p4_env.sh"),"qwen","python",str(X/"scripts/vllm_cli.py"),"serve",str(D/"models/Qwen3.8-27B"),
  "--host","127.0.0.1","--port",str(port),"--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88",
  "--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling",
  "--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2",
  "--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
 proc=None;seen=set();start=time.perf_counter()
 def onsig(sig,frame):raise KeyboardInterrupt(sig)
 signal.signal(signal.SIGTERM,onsig);signal.signal(signal.SIGHUP,onsig)
 def belongs(pid):
  if proc is None:return False
  if ours(pid,proc.pid):return True
  for _ in range(30):
   if pid==proc.pid:return True
   try:pid=int(next(l.split()[1] for l in Path(f"/proc/{pid}/status").read_text().splitlines() if l.startswith("PPid:")))
   except (OSError,StopIteration,ValueError):return False
   if pid<=1:return False
  return False
 try:
  with (X/"logs"/(name+"_vllm.log")).open("w") as lf:proc=subprocess.Popen(command,env=env,cwd=X,stdout=lf,stderr=subprocess.STDOUT,start_new_session=True)
  record.update(port=port,server_pid=proc.pid,command=command);write(out,record)
  with (X/"logs"/(name+"_gpu.jsonl")).open("w") as sm:
   while True:
    s=snapshot();apps=[v for v in s["compute_apps"] if v["uuid"]==card["uuid"]];g=[v for v in s["gpus"] if v["uuid"]==card["uuid"]]
    for v in apps:
     if belongs(v["pid"]):seen.add(v["pid"])
    foreign=[v for v in apps if v["pid"] not in seen]
    if foreign:record["foreign_conflicts"].extend(foreign);raise RuntimeError("Foreign process appeared; stop own Qwen")
    record["peak_vram_mib"]=max(record["peak_vram_mib"],max(x["used_mib"] for x in g))
    sm.write(json.dumps({"at":s["at"],"gpus":g,"apps":apps})+"\n");sm.flush()
    if proc.poll() is not None:raise RuntimeError(f"vLLM exited {proc.returncode}")
    if record["status"]=="STARTING":
     try:
      models=http(url+"/v1/models",key)
      if any(v["id"]=="qwen/qwen3.8-27b" for v in models["data"]):
       fd=os.open(recpath,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
       with os.fdopen(fd,"w") as f:json.dump({"base_url":url+"/v1","api_key":key,"model":"qwen/qwen3.8-27b"},f)
       os.chmod(recpath,0o600)
       record.update(status="READY",ready_at=now(),startup_seconds=time.perf_counter()-start);write(out,record);print(now(),"Qwen ready",a.gpu,port,flush=True)
     except (OSError,ValueError,KeyError):pass
     if record["status"]=="STARTING" and time.perf_counter()-start>900:raise TimeoutError("Qwen startup >900s")
    stop=X/"reports/qwen_shutdown"/(name+".json")
    if stop.exists() and read(stop).get("shutdown"):record["status"]="PASS";break
    time.sleep(2)
 except BaseException as e:record.update(status="FAIL",error=err(e));print(record["error"]["traceback"],flush=True)
 finally:
  if proc:
   stop_child(proc)
   time.sleep(2)
  s=snapshot();remain=[v for v in s["compute_apps"] if v["uuid"]==card["uuid"] and (belongs(v["pid"]) or v["pid"] in seen)]
  if remain:record["status"]="FAIL"
  with socket.socket() as sk:sk.settimeout(1);listening=sk.connect_ex(("127.0.0.1",port))==0
  record.update(finished_at=now(),wall_seconds=time.perf_counter()-start,remaining_own_compute=remain,port_listening=listening,postflight=s)
  write(out,record);write(reserve,{"active":False,"gpu":a.gpu,"at":now()});recpath.unlink(missing_ok=True);print(now(),"Qwen stopped",record["status"],remain,listening,flush=True)
 return int(record["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
