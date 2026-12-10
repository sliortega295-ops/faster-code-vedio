"""P5 resource arbitration. A foreign GPU user always wins; resume only the pending metrics
on a subsequently verified idle card. No routine resampling of successful metric outputs."""
from common import *
from gpu_helpers import snapshot,idle
import collections,shutil
J=read(X/"configs/render_jobs.json");R=X/"reports";CONFIG=X/"configs/gpu_reservation_objective.json";pidfile=X/"logs/objective_supervisor.pid"
def read_if(p):
 try:return read(p)
 except Exception:return {}
def alive(p):
 try:
  pid=int(Path(p).read_text());return Path(f"/proc/{pid}/stat").read_text().split(") ",1)[1][0]!="Z"
 except Exception:return False
def pending():
 out=[]
 for j in J:
  if j["difficulty"]!="Medium":continue
  r=read_if(Path(j["receipt"]))
  if r.get("status")!="PASS" or r.get("reused_pure"):continue
  o=read_if(R/"objective"/(j["id"]+".json"))
  if o.get("status")!="PASS":out.append(j["id"])
 return out
def ref_ready():
 out=[]
 for j in J:
  if j["type"]!="ref" or Path(j["receipt"]).exists():continue
  c=read_if(Path(j["coding_receipt"]))
  if c.get("status")=="PASS" and c.get("render_prompt"):out.append(j["id"])
 return out
def available():
 used={w["card"] for w in read_if(R/"controller.json").get("workers",[])}
 for p in (X/"configs").glob("gpu_reservation_qwen_*.json"):
  z=read_if(p)
  if z.get("active"):used.add(z["gpu"])
 return [g["index"] for g in idle(snapshot()) if g["index"] not in used]
def log(event,**kw):
 r=dict(at=now(),event=event,**kw)
 with (X/"logs/objective_resource_watch.jsonl").open("a") as f:f.write(json.dumps(r)+"\n");f.flush()
 print(r,flush=True)
def main():
 count=collections.Counter()
 while True:
  p=pending();gen_done=(R/"generation_done.json").exists();running=alive(pidfile)
  if running:
   if not p and ref_ready() and not available() and not gen_done:
    if not (R/"objective_idle_release.json").exists():
     write(R/"objective_idle_release.json",dict(release=True,at=now()));log("drain_idle_objective_for_h3")
  else:
   write(CONFIG,dict(active=False,at=now(),gpu=read_if(CONFIG).get("gpu",2)))
   if gen_done and not p:break
   # Retry actual failed metrics no more than two additional service attempts.
   recoverable=[j for j in p if read_if(R/"objective"/(j+".json")).get("status")!="FAIL" or count[j]<2]
   if gen_done and p and not recoverable:break
   cards=available()
   if recoverable and cards:
    card=cards[0];write(CONFIG,dict(active=True,gpu=card,at=now(),purpose="pending non-VLM evaluation"))
    time.sleep(2)
    if card not in available():
     write(CONFIG,dict(active=False,gpu=card,at=now()));time.sleep(3);continue
    for j in recoverable:
     if read_if(R/"objective"/(j+".json")).get("status")=="FAIL":count[j]+=1
    stamp=str(time.time_ns())
    for pth in (X/"logs/objective_supervisor.log",X/"logs/objective_worker.log",R/"objective_guard.json"):
     if pth.exists():shutil.copyfile(pth,pth.with_name(pth.stem+"_"+stamp+pth.suffix))
    (R/"objective_idle_release.json").unlink(missing_ok=True)
    cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/objective_guard.py","--card",str(card)]
    with (X/"logs/objective_supervisor.log").open("w") as f:child=subprocess.Popen(cmd,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
    pidfile.write_text(str(child.pid));log("objective_resume",card=card,pending=len(recoverable),pid=child.pid)
  time.sleep(5)
 write(R/"objective_watch_done.json",dict(status="PASS" if not pending() else "PARTIAL",pending=pending(),at=now()))
if __name__=="__main__":main()
