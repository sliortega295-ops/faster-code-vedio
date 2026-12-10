"""P3-only loopback dispatch between identical local Qwen checkpoints; no external service or account auth."""
from common import *
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import urllib.request,urllib.error,threading,secrets,hmac,signal
def main():
 p=X/"configs/qwen_endpoint.json";coding=X/"configs/qwen_coding_endpoint.json";receipt=X/"reports/qwen_dispatch.json";stop=X/"reports/shutdown_qwen_dispatch.json"
 t=time.monotonic()
 while not coding.exists():
  if time.monotonic()-t>900:raise TimeoutError("coding replica not ready")
  status=X/"reports/qwen_coding_service.json"
  if status.exists() and read(status).get("status")=="FAIL":raise RuntimeError("coding replica failed to start")
  time.sleep(2)
 primary=read(p);secondary=read(coding)
 assert all(e["base_url"].startswith("http://127.0.0.1:") and e["model"]=="qwen/qwen3.8-27b" for e in (primary,secondary))
 key=secrets.token_urlsafe(32);counts={"evaluation":0,"coding":0,"failed":0,"coding_fallback":0};lock=threading.Lock()
 rec={"status":"RUNNING","started_at":now(),"eval_base_url":primary["base_url"],"coding_base_url":secondary["base_url"],"routing":"temperature=0.2 coding uses replica; otherwise original evaluation model; all other payload fields forwarded verbatim"}
 class H(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_POST(self):
   if self.path!="/v1/chat/completions" or not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+key):self.send_error(403);return
   n=int(self.headers.get("Content-Length",0))
   if not 0<n<=64*1024*1024:self.send_error(413);return
   blob=self.rfile.read(n)
   try:body=json.loads(blob)
   except ValueError:self.send_error(400);return
   if body.get("model")!="qwen/qwen3.8-27b" or body.get("stream"):self.send_error(400);return
   kind="coding" if body.get("temperature")==0.2 else "evaluation";ep=secondary if kind=="coding" else primary
   with lock:counts[kind]+=1
   def get(e):
    req=urllib.request.Request(e["base_url"]+"/chat/completions",data=blob,headers={"Authorization":"Bearer "+e["api_key"],"Content-Type":"application/json"})
    try:
     with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=1900) as f:return f.status,f.read()
    except urllib.error.HTTPError as x:return x.code,x.read()
   try:
    try:code,data=get(ep)
    except (OSError,urllib.error.URLError):
     if kind!="coding":raise
     with lock:counts["coding_fallback"]+=1
     code,data=get(primary)
   except Exception as e:
    code=502;data=json.dumps({"error":{"message":str(e)}}).encode()
   with lock:
    if code!=200:counts["failed"]+=1
   try:self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
   except (OSError,BrokenPipeError):pass
 srv=ThreadingHTTPServer(("127.0.0.1",0),H);srv.timeout=.5;port=srv.server_port;rec.update(port=port);write(receipt,rec)
 def private(target,obj):
  tmp=target.with_suffix(".private-tmp")
  fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
  with os.fdopen(fd,"w") as f:json.dump(obj,f)
  tmp.replace(target)
 # Preserve the original endpoint only in private process state and restore it during shutdown.
 private(p,{"base_url":f"http://127.0.0.1:{port}/v1","api_key":key,"model":"qwen/qwen3.8-27b"})
 print(now(),"local Qwen routing ready",port,flush=True)
 def quit(sig,frame):raise KeyboardInterrupt
 signal.signal(signal.SIGTERM,quit);signal.signal(signal.SIGHUP,quit)
 try:
  last=0
  while not (stop.exists() and read(stop).get("shutdown")):
   srv.handle_request()
   if time.monotonic()-last>30:
    with lock:rec["counts"]=dict(counts)
    write(receipt,rec);last=time.monotonic()
 except KeyboardInterrupt:pass
 finally:
  private(p,primary);srv.server_close();rec.update(status="PASS",finished_at=now(),counts=counts);write(receipt,rec)
if __name__=="__main__":main()
