"""One local Qwen3.8-27B endpoint with blinded single-video assessment.
No proxy, factor names, keep, seed, scores, paths or answer keys sent to judge."""
from common import *
from gpu_helpers import admit
import argparse,signal,sys,socket,secrets,urllib.request,concurrent.futures as cf,io,base64,random
from qwen_api import api,payload,response_json,usage
from PIL import Image
SAMPLE=[0,24,49,74,99,123]
def free_port():
 with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def qargs(port,key):
 return ["serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(port),"--api-key",key,
 "--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88","--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling","--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2","--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
def image_part(i):
 img=Image.fromarray(i);buf=io.BytesIO();img.save(buf,format="JPEG",quality=94,subsampling=0)
 return {"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()}}
RUBRIC="""Assess the ordered six frames of ONE video. You do not know its generation method.
The user's content request is below. Judge only visible evidence. Do not assume the requested subject actually appears.
For identity, describe the actual visible entity for the requested target. If it is clearly a different object category, label replacement; if not enough evidence, unresolved.
For appearance, score realistic and coherent materials, lighting, textures, shape and photographic plausibility. A sterile color-block cartoon is low on this axis even if it obeys layout.
For naturalness, score believable motion/physical continuity across frames, not identity or beauty. For artifact_freedom, score absence of severe distortions, broken objects, random flicker or geometry artifacts. For structure, score layout, composition, interactions and requested motion relative to text only.
Use integer 0 very poor, 1 poor, 2 mixed, 3 good, 4 excellent. Do not reward a beautiful video for missing requested subjects or motions.
Return only strict JSON: {"identity":"present|replacement|unresolved","visible_identity":"short noun phrase","appearance":0,"naturalness":0,"artifact_freedom":0,"structure":0,"evidence":"brief concrete visible observations"}."""
def one(j):
 t=time.perf_counter();v=read(j["receipt"])["video"];assert sha(v["path"])==v["sha256"];ar=frames(v["path"],SAMPLE);assert len(ar)==len(SAMPLE)
 noun=j["block_spec"]["target_label"]
 user=[{"type":"text","text":"Content request: "+j["prompt"]+"\nTarget for identity check: "+noun+"\n"+RUBRIC},*[image_part(a) for a in ar]]
 response=None;failures=[]
 for n in range(2):
  try:
   response=api(payload(user,temperature=0,max_tokens=1200,chat_template_kwargs={"enable_thinking":False}),timeout=600)
   out=response_json(response);assert out["identity"] in ("present","replacement","unresolved")
   for k in ("appearance","naturalness","artifact_freedom","structure"):assert type(out[k])==int and 0<=out[k]<=4
   assert isinstance(out["visible_identity"],str) and isinstance(out["evidence"],str)
   return dict(status="PASS",job_id=j["id"],video_sha256=v["sha256"],target=noun,sample_indices=SAMPLE,blind_policy="text + six ordered frames only, one video per request, no source/variant/keep",result=out,usage=usage(response["body"]),raw=response,service_seconds=time.perf_counter()-t,failures=failures,finished_at=now())
  except Exception as exc:failures.append(dict(error=err(exc),raw=response))
 return dict(status="FAIL",job_id=j["id"],video_sha256=v["sha256"],failures=failures,service_seconds=time.perf_counter()-t,finished_at=now())
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--queue",type=Path,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 admit(a.card)
 port=free_port();key=secrets.token_hex(24);env=os.environ.copy();env["VLLM_USE_FLASHINFER_SAMPLER"]="0"
 rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(a.worker_id.encode()).hexdigest()[:10]);(X/rel).mkdir(parents=True,exist_ok=True);env["VLLM_RPC_BASE_PATH"]=str(rel)
 path=X/"configs/qwen_endpoint.json"
 ep=dict(base_url=f"http://127.0.0.1:{port}/v1",api_key=key)
 tmp=path.with_suffix(".tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,"w") as f:json.dump(ep,f)
 tmp.replace(path)
 log=(X/"logs"/(a.worker_id+"_vllm.log")).open("a")
 child=subprocess.Popen([sys.executable,str(X/"scripts/qwen_entry.py"),str(a.card),*qargs(port,key)],env=env,stdout=log,stderr=subprocess.STDOUT,cwd=X)
 def stop(*_):raise KeyboardInterrupt("owned device yield")
 signal.signal(signal.SIGTERM,stop)
 try:
  t=time.perf_counter()
  while time.perf_counter()-t<400:
   if child.poll() is not None:raise RuntimeError("vLLM exited "+str(child.returncode))
   try:
    rq=urllib.request.Request(ep["base_url"]+"/models",headers={"Authorization":"Bearer "+key})
    with urllib.request.urlopen(rq,timeout=2) as resp:
     z=json.load(resp)
    if any(x["id"]=="qwen/qwen3.8-27b" for x in z["data"]):break
   except Exception:time.sleep(1)
  else:raise TimeoutError("vLLM model ready timeout")
  write(X/"reports/workers"/(a.worker_id+"_qwen_ready.json"),dict(status="READY",at=now(),card=a.card,load_seconds=time.perf_counter()-t))
  print(now(),"QWEN_READY",flush=True)
  while True:
   if child.poll() is not None:raise RuntimeError("vLLM exited unexpectedly")
   files=sorted(a.queue.glob("batch_*.json"))
   if not files:
    if (a.queue/"STOP").exists():break
    time.sleep(.3);continue
   f=files[0];r=f.with_suffix(".running");f.replace(r)
   jobs=[j for j in read(r) if load(j["blind_receipt"]).get("status")!="PASS"]
   # Fixed random order independent of labels/outputs. Requests share no context.
   random.Random(20261206+len(jobs)).shuffle(jobs)
   with cf.ThreadPoolExecutor(max_workers=4) as ex:
    ff={ex.submit(one,j):j for j in jobs}
    for fut in cf.as_completed(ff):
     j=ff[fut]
     try:out=fut.result()
     except Exception as exc:out=dict(status="FAIL",job_id=j["id"],error=err(exc))
     write(j["blind_receipt"],out);print(now(),"BLIND",j["id"],out["status"],flush=True)
   r.replace(f.with_suffix(".done"))
 finally:
  if child.poll() is None:
   child.terminate()
   try:child.wait(timeout=15)
   except subprocess.TimeoutExpired:child.kill();child.wait()
  log.close()
  try:
   if read(path)==ep:path.unlink()
  except Exception:pass
 return 0
if __name__=="__main__":raise SystemExit(main())
