"""P3 transport correction for local Qwen coding only; evaluation payloads pass unchanged."""
from common import *
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import urllib.request,urllib.error,threading,secrets,hmac,signal
def main():
 p=X/"configs/qwen_endpoint.json";old=read(p);coding=read(X/"configs/qwen_coding_endpoint.json")
 start=time.monotonic();second=X/"configs/qwen_coding2_endpoint.json"
 while not second.exists():
  if time.monotonic()-start>900:raise TimeoutError("extra coding replica startup")
  f=X/"reports/qwen_coding2_service.json"
  if f.exists() and read(f).get("status")=="FAIL":raise RuntimeError("second coding replica failed")
  time.sleep(2)
 coding2=read(second)
 assert old["base_url"].startswith("http://127.0.0.1:") and coding["base_url"].startswith("http://127.0.0.1:")
 stop=X/"reports/shutdown_qwen_coding_policy_v5.json";out=X/"reports/qwen_coding_policy_v5.json";audit=X/"logs/qwen_coding_policy_v5.jsonl"
 key=secrets.token_urlsafe(32);lock=threading.Lock();counts={"eval":0,"coding":0,"failed":0,"coding_primary":0,"coding_replica":0,"coding_replica2":0};active={"primary":0,"replica":0,"replica2":0}
 failed_length=set()
 for log in (X/"logs").glob("qwen_coding_policy*.jsonl"):
  for ln in log.open():
   try:
    v=json.loads(ln)
    if v.get("finish_reason")=="length":failed_length.add(v.get("input_sha256"))
   except ValueError:pass
 policy={"reasoning_effort":"medium","temperature":1.0,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}
 note={"status":"RUNNING","started_at":now(),"reason":"observed multiple 20000-token length-truncated xhigh/temperature0.2 coding requests with zero tool content; local model README recommends thinking-mode temperature1.0/top_p0.95/top_k20 and medium effort for balanced speed; change future coding requests only for both methods; additionally observed malformed JSON in generated code tool calls, so request native JSON-object syntax for the released prompt-tool protocol (not plain-text compaction summaries)","effective_qwen_coding":policy,"evaluation_unchanged":True,"exact_request_length_fallback":"low reasoning only for identical previously truncated coding request; no valid responses resampled","routing":"two identical coding replicas; opportunistic primary scoring replica for at most three coding requests only when no scoring work waits; no evaluator policy change","model_readme_sha256":sha(D/"models/Qwen3.8-27B/README.md")}
 class H(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_POST(self):
   if self.path!="/v1/chat/completions" or not hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+key):self.send_error(403);return
   n=int(self.headers.get("Content-Length",0))
   if not 0<n<=64*1024*1024:self.send_error(413);return
   raw=self.rfile.read(n);body=json.loads(raw)
   if body.get("model")!="qwen/qwen3.8-27b" or body.get("stream"):self.send_error(400);return
   kind="coding" if body.get("temperature")==0.2 else "eval";ep=coding if kind=="coding" else old
   r={"at":now(),"kind":kind,"input_sha256":hashlib.sha256(raw).hexdigest()}
   if kind=="coding":
    effective=dict(policy)
    # Do not resample any valid answer. Only an exact previously truncated request may use the model's supported low reasoning fallback.
    if r["input_sha256"] in failed_length:
     effective["reasoning_effort"]="low";r["fallback_reason"]="same request had no complete response at prior max_tokens"
    system_text=" ".join(str(m.get("content","")) for m in body.get("messages",[]) if m.get("role")=="system")
    if "Every assistant response must be one JSON object" in system_text or "Respond with exactly one JSON object" in system_text:
     effective["response_format"]={"type":"json_object"}
    body.update(effective);raw=json.dumps(body,ensure_ascii=False).encode()
    r["effective_sha256"]=hashlib.sha256(raw).hexdigest();r["effective_policy"]=effective
   route=None
   with lock:
    counts[kind]+=1
    if kind=="coding":
     # The primary server is already resident on its own checked GPU. Never start another model/neither change the judge nor interrupt a request.
     waiting=False
     for f in (X/"reports/runs").glob("*.json"):
      if ".attempt" in f.name:continue
      try:
       run=read(f)
       if run.get("status")=="PASS":
        e=X/"reports/evaluation"/f.name
        if not e.exists() or read(e).get("status")!="PASS":waiting=True;break
      except (OSError,ValueError):waiting=True;break
     options=["replica","replica2"]
     if not waiting and active["primary"]<3:options.append("primary")
     route=min(options,key=lambda k:(active[k],k))
     active[route]+=1;counts["coding_"+route]+=1;r["target"]=route
     if route=="primary":ep=old
     elif route=="replica2":ep=coding2
   try:
    req=urllib.request.Request(ep["base_url"]+"/chat/completions",data=raw,headers={"Authorization":"Bearer "+ep["api_key"],"Content-Type":"application/json"})
    try:
     with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=1900) as f:code=f.status;data=f.read()
    except urllib.error.HTTPError as e:code=e.code;data=e.read()
   except Exception as e:code=502;data=json.dumps({"error":{"message":str(e)}}).encode()
   if kind=="coding":
    try:
     q=json.loads(data);r.update(response_id=q.get("id"),http_status=code,usage=q.get("usage"),finish_reason=(q.get("choices") or [{}])[0].get("finish_reason"))
    except Exception:r.update(http_status=code)
    with lock:
     with audit.open("a") as f:f.write(json.dumps(r,ensure_ascii=False)+"\n")
     if r.get("finish_reason")=="length":failed_length.add(r["input_sha256"])
   with lock:
    if route:active[route]-=1
    if code!=200:counts["failed"]+=1
   try:self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
   except OSError:pass
 def private(q):
  t=p.with_suffix(".private-tmp");fd=os.open(t,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
  with os.fdopen(fd,"w") as f:json.dump(q,f)
  t.replace(p)
 srv=ThreadingHTTPServer(("127.0.0.1",0),H);srv.timeout=.5;n=srv.server_port;note["port"]=n;write(out,note)
 private({"base_url":f"http://127.0.0.1:{n}/v1","api_key":key,"model":"qwen/qwen3.8-27b"})
 def quit(sig,frame):raise KeyboardInterrupt
 signal.signal(signal.SIGTERM,quit);signal.signal(signal.SIGHUP,quit)
 print(now(),"coding policy active",n,policy,flush=True)
 try:
  last=0
  while not (stop.exists() and read(stop).get("shutdown")):
   srv.handle_request()
   if time.monotonic()-last>30:
    with lock:note["counts"]=dict(counts);note["active"]=dict(active)
    write(out,note);last=time.monotonic()
 except KeyboardInterrupt:pass
 finally:
  private(old);srv.server_close();note.update(status="PASS",finished_at=now(),counts=counts);write(out,note)
if __name__=="__main__":main()
