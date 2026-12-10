"""Loopback-only dispatcher for identical locally hosted Qwen replicas. No payload changes."""
from common import *
import threading,hmac,secrets,socket,urllib.request,urllib.error,signal
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
def main():
 key=secrets.token_urlsafe(32);lock=threading.Condition();active={};counts={};out=X/"reports/qwen_router.json"
 stop=X/"reports/qwen_router_shutdown.json";ep=X/"configs/qwen_endpoint.json";audit=X/"logs/qwen_router.jsonl"
 def available():
  z={}
  for p in (X/"configs/qwen_endpoints").glob("*.json"):
   try:
    v=read(p)
    if v["base_url"].startswith("http://127.0.0.1:") and v["model"]=="qwen/qwen3.8-27b":z[p.stem]=v
   except (OSError,ValueError,KeyError):pass
  return z
 class H(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   if self.path!="/v1/chat/completions" or not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+key):self.send_error(403);return
   n=int(self.headers.get("Content-Length",0))
   if not 0<n<=96*1024**2:self.send_error(413);return
   raw=self.rfile.read(n);start=time.monotonic();name=None
   r={"at":now(),"payload_sha256":hashlib.sha256(raw).hexdigest()}
   try:
    body=json.loads(raw);assert body.get("model")=="qwen/qwen3.8-27b" and not body.get("stream"),"only local frozen model, nonstream transport"
    with lock:
     while True:
      eps=available();choices=[k for k in eps if active.get(k,0)<12]
      if choices:
       name=min(choices,key=lambda s:(active.get(s,0),counts.get(s,0),s));target=eps[name];active[name]=active.get(name,0)+1;counts[name]=counts.get(name,0)+1;break
      if time.monotonic()-start>300:raise TimeoutError("no local Qwen replica available")
      lock.wait(1)
    req=urllib.request.Request(target["base_url"]+"/chat/completions",data=raw,headers={"Content-Type":"application/json","Authorization":"Bearer "+target["api_key"]})
    try:
     with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=1900) as p:code=p.status;data=p.read()
    except urllib.error.HTTPError as e:code=e.code;data=e.read()
   except Exception as e:code=502;data=json.dumps({"error":{"message":str(e)}}).encode()
   try:
    b=json.loads(data)
    r.update(replica=name,status=code,finish_reason=(b.get("choices") or [{}])[0].get("finish_reason"),usage=b.get("usage"),wall_seconds=time.monotonic()-start)
   except ValueError:r.update(replica=name,status=code,wall_seconds=time.monotonic()-start)
   with lock:
    if name:active[name]-=1
    with audit.open("a") as f:f.write(json.dumps(r,ensure_ascii=False)+"\n")
    lock.notify_all()
   try:
    self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
   except OSError:pass
 srv=ThreadingHTTPServer(("127.0.0.1",0),H);srv.timeout=.5
 port=srv.server_port
 tmp=ep.with_suffix(".tmp");fd=os.open(tmp,os.O_CREAT|os.O_WRONLY|os.O_TRUNC,0o600)
 with os.fdopen(fd,"w") as f:json.dump({"base_url":f"http://127.0.0.1:{port}/v1","api_key":key,"model":"qwen/qwen3.8-27b"},f)
 tmp.replace(ep)
 r={"status":"READY","port":port,"started_at":now(),"unchanged_payload":True};write(out,r)
 def sig(s,f):raise KeyboardInterrupt
 signal.signal(signal.SIGTERM,sig);signal.signal(signal.SIGHUP,sig)
 last=0
 try:
  while not stop.exists():
   srv.handle_request()
   if time.monotonic()-last>15:
    with lock:r.update(active=dict(active),counts=dict(counts),ready_replicas=sorted(available()))
    write(out,r);last=time.monotonic()
 except KeyboardInterrupt:pass
 finally:
  ep.unlink(missing_ok=True);srv.server_close();r.update(status="PASS",finished_at=now(),active=dict(active),counts=dict(counts));write(out,r)
if __name__=="__main__":main()
