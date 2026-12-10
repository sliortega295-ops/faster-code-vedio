"""One owned Qwen server; identical frozen scoring rubrics for previews/new
draft-mosaic outputs. Evaluation overlaps four ref2va generation workers."""
from common import *
from gpu_helpers import admit
from eval_common import eligible,available,unavailable,current
import argparse,sys,signal,socket,secrets,concurrent.futures as cf,urllib.request
def port():
 with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def secure(p,d):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(".tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,"w") as f:json.dump(d,f)
 tmp.replace(p)
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 admit(a.card);pt=port();key=secrets.token_hex(24);env=os.environ.copy();env["VLLM_USE_FLASHINFER_SAMPLER"]="0";rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(a.worker_id.encode()).hexdigest()[:10]);(X/rel).mkdir(parents=True,exist_ok=True);env["VLLM_RPC_BASE_PATH"]=str(rel)
 ep=dict(base_url=f"http://127.0.0.1:{pt}/v1",api_key=key);endpoint=X/"configs/qwen_endpoint.json";marker=X/"configs/qwen_endpoints"/("owned_"+a.worker_id+".json")
 secure(endpoint,ep)
 args=["serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(pt),"--api-key",key,"--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88","--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling","--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2","--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
 log=(X/"logs"/(a.worker_id+"_vllm.log")).open("a");child=subprocess.Popen([sys.executable,str(X/"scripts/qwen_entry.py"),str(a.card),*args],env=env,cwd=X,stdout=log,stderr=subprocess.STDOUT)
 def stop(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop);result={}
 try:
  t=time.perf_counter()
  while time.perf_counter()-t<400:
   if child.poll() is not None:raise RuntimeError("vllm exited "+str(child.returncode))
   try:
    q=urllib.request.Request(ep["base_url"]+"/models",headers={"Authorization":"Bearer "+key})
    with urllib.request.urlopen(q,timeout=2) as f:z=json.load(f)
    if any(x["id"]=="qwen/qwen3.8-27b" for x in z["data"]):break
   except Exception:time.sleep(1)
  else:raise TimeoutError("Qwen ready timeout")
  secure(marker,dict(pid=child.pid,card=a.card,ready_at=now()))
  print(now(),"QWEN READY",time.perf_counter()-t,flush=True)
  # Import only original P6.5/P5 scoring routines, never their campaign mains.
  from p6_vlm_eval import one,style
  todo={}
  for j in eligible("qwen"):
   todo[(j["id"],"style")]=j
   if j["stage"]=="B" or (j["stage"]=="A" and j["difficulty"]=="Hard"):todo[(j["id"],"final")]=j
  def run(k,j):
   r=available(j);assert r
   v=r["worker"]["video"];out=X/"reports"/("style_eval" if k[1]=="style" else "evaluation")/(j["id"]+".json")
   if current(out,v):return "PASS"
   try:
    # Style and final calls are independent, each request blinded to variant.
    (style if k[1]=="style" else one)(j)
   except Exception as e:
    print(err(e)["traceback"],flush=True);write(out,dict(job=j["id"],status="FAIL",video_sha256=v["sha256"],error=err(e)))
   return load(out).get("status","FAIL")
  with cf.ThreadPoolExecutor(max_workers=6) as ex:
   active={}
   while todo or active:
    if child.poll() is not None:raise RuntimeError("owned vllm exited")
    for k,j in list(todo.items()):
     if len(active)>=6:break
     if available(j):
      active[ex.submit(run,k,j)]=k;todo.pop(k)
     elif unavailable(j):
      result["|".join(k)]="GENERATION_MISSING";todo.pop(k)
    if active:
     fs,_=cf.wait(active,timeout=1,return_when=cf.FIRST_COMPLETED)
     for f in fs:
      k=active.pop(f);result["|".join(k)]=f.result();print(now(),"VLM",k,result["|".join(k)],flush=True)
    elif todo:time.sleep(1)
  ok=all(v=="PASS" for v in result.values());write(X/"reports/qwen_done.json",dict(status="PASS" if ok else "PARTIAL",results=result,card=a.card,at=now()))
  return int(not ok)
 finally:
  if child.poll() is None:child.terminate()
  try:child.wait(timeout=15)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  log.close();marker.unlink(missing_ok=True)
  try:
   if load(endpoint)==ep:endpoint.unlink()
  except Exception:pass
if __name__=="__main__":raise SystemExit(main())
