"""Close only this experiment's local model services after all frozen jobs and scoring are terminal."""
from common import *
import signal,socket
jobs=read(X/"configs/render_jobs.json")
for j in jobs:
 r=read(X/"reports/runs"/(j["id"]+".json"));assert r["status"] in ("PASS","FAIL","SKIP"),(j["id"],r["status"])
 if j["type"]=="ref":
  c=read(j["coding_receipt"]);assert c["status"] in ("PASS","FAIL","BLOCKED","NOT_RUN_FINAL"),(j["id"],c["status"])
 if r["status"]=="PASS":
  e=read(X/"reports/evaluation"/(j["id"]+".json"));assert e["status"] in ("PASS","FAIL"),(j["id"],e["status"])
assert read(X/"reports/generation_done.json").get("done")
record={"at":now(),"events":[]}
def port_closed(port):
 if not port:return True
 with socket.socket() as s:s.settimeout(1);return s.connect_ex(("127.0.0.1",int(port)))!=0
def wait_service(name,marker):
 f=X/"reports"/(name+".json")
 if not f.exists():return
 write(X/"reports"/marker,{"shutdown":True,"at":now()})
 t=time.monotonic()
 while True:
  q=read(f)
  if q.get("status") in ("PASS","FAIL") and port_closed(q.get("port")):
   record["events"].append({"service":name,"status":q["status"],"port":q.get("port"),"closed":True,"seconds":time.monotonic()-t,"at":now()});write(X/"reports/p3_shutdown.json",record);print(name,"closed",flush=True);return
  if time.monotonic()-t>120:raise RuntimeError(f"{name} did not stop")
  time.sleep(1)
write(X/"reports/stop_coda_evidence_watcher.json",{"shutdown":True,"at":now()})
# Each router atomically restores its predecessor's private endpoint on shutdown.
for suffix in ("_v5","_v4","_v3","_v2",""):
 wait_service("qwen_coding_policy"+suffix,"shutdown_qwen_coding_policy"+suffix+".json")
wait_service("qwen_dispatch","shutdown_qwen_dispatch.json")
for name in ("qwen_coding2","qwen_coding","qwen"):
 write(X/"reports"/("shutdown_"+name+".json"),{"shutdown":True,"at":now()})
for name in ("qwen_coding2","qwen_coding","qwen"):wait_service(name+"_service","shutdown_"+name+".json")
for f in (X/"configs").glob("gpu_reservation_*.json"):
 q=read(f)
 if not q.get("active"):continue
 pid=q.get("pid")
 if pid and Path(f"/proc/{pid}/stat").exists() and Path(f"/proc/{pid}/stat").read_text().split()[2]!="Z":
  raise RuntimeError(f"Active experiment reservation still has live owner {f} pid={pid}")
 q.update(active=False,released_at=now(),release_reason="verified own model shutdown; no live reservation owner");write(f,q)
record.update(status="PASS",finished_at=now());write(X/"reports/p3_shutdown.json",record)
print("All local model services stopped",flush=True)
