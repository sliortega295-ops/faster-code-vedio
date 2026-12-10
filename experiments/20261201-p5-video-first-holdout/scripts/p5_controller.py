"""Single-card resident generation scheduler. Only zero-use cards after a fresh nvidia-smi.
Queues and receipts are isolated to this run. Never terminates foreign processes."""
from common import *
from gpu_helpers import *
import argparse,math,fcntl,signal,collections
JOBS=read(X/"configs/render_jobs.json")
byid={j["id"]:j for j in JOBS}
by_pure={j["pilot"]:j for j in JOBS if j["method"]=="pure"}
def rp(j):return Path(j["receipt"])
def term(j):return rp(j).exists() and read(rp(j)).get("status") in ("PASS","FAIL","SKIP")
def read_if(p):
 try:return read(p)
 except (OSError,ValueError):return {}
def gate(j):return read_if(X/"reports/gates"/(j["pilot"]+".json"))
def own_process_running(p):
 try:
  pid=int(Path(p).read_text());return Path(f"/proc/{pid}/stat").exists() and Path(f"/proc/{pid}/stat").read_text().split(") ",1)[1][0]!="Z"
 except Exception:return False
def preflight(mode):return read_if(X/"reports"/("p5_perf_"+mode+".json")).get("status")=="PASS"
def alias_and_skips():
 for j in JOBS:
  if term(j):continue
  if j["method"]=="pure":continue
  if j["method"]=="spec":
   g=gate(j)
   if not g:continue
   if g.get("gate_pass"):
    pure=read_if(rp(by_pure[j["pilot"]]))
    assert pure.get("status")=="PASS" and pure["worker"]["video"]["sha256"]==g["source_video_sha256"]
    write(rp(j),dict(id=j["id"],pilot=j["pilot"],type=j["type"],method=j["method"],backbone=j["backbone"],difficulty=j["difficulty"],status="PASS",reused_pure=True,reused_job=by_pure[j["pilot"]]["id"],gate_digest=g["self_digest"],worker=pure["worker"],at=now()))
    continue
  c=read_if(Path(j["coding_receipt"]))
  if c.get("status")=="FAIL":write(rp(j),dict(id=j["id"],status="SKIP",reason="coding terminal failure",coding_receipt=j["coding_receipt"],at=now()))
def ready(j):
 if term(j) or not preflight(j["type"]):return False
 if j["type"]=="pure":return True
 if j["method"]=="spec" and not gate(j):return False
 c=read_if(Path(j["coding_receipt"]))
 return c.get("status")=="PASS" and bool(c.get("render_prompt"))
def reserve():
 pset=set()
 for p in (X/"configs").glob("gpu_reservation_*.json"):
  z=read_if(p)
  if z.get("active"):pset.add(z["gpu"])
 if own_process_running(X/"logs/perf_supervisor.pid"):
  for k,c in (("pure",0),("ref",1)):
   if not preflight(k):pset.add(c)
 if own_process_running(X/"logs/objective_supervisor.pid"):
  z=read_if(X/"reports/objective_service.json");pset.add(z.get("card",2))
 return pset
def main():
 lock=(X/"logs/p5_controller.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 workers={};history=read_if(X/"reports/controller.json").get("history",[]);attempts=collections.Counter();seq=0;t0=time.monotonic()
 events=X/"logs/p5_controller_events.jsonl"
 control=X/"reports/controller.json"
 def event(msg,**kw):
  r=dict(at=now(),event=msg,**kw)
  with events.open("a") as f:f.write(json.dumps(r,ensure_ascii=False)+"\n")
  print(r,flush=True)
 def assign(w,js):
  num=w["batch_counter"]+1;w["batch_counter"]=num
  jobids=[j["id"] for j in js];w["assigned"].update(jobids);w["was_busy"]=True
  for j in js:attempts[j["id"]]+=1
  write(w["queue"]/f"batch_{num:04d}.json",js);w["last_active"]=time.monotonic()
  event("assign",worker=w["id"],card=w["card"],mode=w["mode"],jobs=jobids)
 def start(card,mode,js):
  nonlocal seq
  s=snapshot();v=next((g for g in idle(s) if g["index"]==card),None)
  if v is None:return False
  time.sleep(1);s=snapshot();v=next((g for g in idle(s) if g["index"]==card),None)
  if v is None:return False
  seq+=1;wid=f"resident_{mode}_gpu{card}_{int(time.time())}_{seq:03d}"
  q=X/"artifacts/resident_queues"/wid;q.mkdir(parents=True)
  env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card),"CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
  cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/resident_h3.py","--mode",mode,"--card",str(card),"--queue",str(q),"--worker-id",wid]
  with (X/"logs"/(wid+".log")).open("w") as f:proc=subprocess.Popen(cmd,cwd=X,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  w=dict(id=wid,card=card,uuid=v["uuid"],mode=mode,proc=proc,queue=q,assigned=set(),batch_counter=0,last_active=time.monotonic(),peak_mib=0,before=s,started_at=now(),stopping=False,foreign=[])
  workers[card]=w;assign(w,js);event("started",worker=wid,card=card,pid=proc.pid)
  return True
 def completed(w,aborted=False):
  p=w["proc"];rc=p.poll()
  missing=[jid for jid in w["assigned"] if not term(byid[jid])]
  for jid in missing:
   if aborted and w["foreign"]:
    attempts[jid]=max(0,attempts[jid]-1) # resource conflict is not a generated sample; yield and wait
    continue
   if attempts[jid]>=2:
    write(rp(byid[jid]),dict(id=jid,status="FAIL",reason="resident worker failed before receipt on two attempts",worker_id=w["id"],at=now()))
  rec={k:v for k,v in w.items() if k not in ("proc","queue","assigned","last_active")}
  rec.update(assigned=sorted(w["assigned"]),returncode=rc,finished_at=now(),missing=missing,post=snapshot(),aborted=aborted)
  history.append(rec);event("worker_exit",worker=w["id"],card=w["card"],returncode=rc,missing=missing,peak=w["peak_mib"])
  workers.pop(w["card"],None)
 try:
  while True:
   alias_and_skips()
   sn=snapshot()
   for c,w in list(workers.items()):
    apps=[a for a in sn["compute_apps"] if a["uuid"]==w["uuid"]]
    foreign=[a for a in apps if not ours(a["pid"],w["proc"].pid)]
    w["peak_mib"]=max(w["peak_mib"],next(v["used_mib"] for v in sn["gpus"] if v["uuid"]==w["uuid"]))
    if foreign:
     w["foreign"].extend(foreign);event("foreign_conflict_yield",worker=w["id"],foreign=foreign);stop_child(w["proc"]);completed(w,True);continue
    if w["proc"].poll() is not None:completed(w);continue
   assigned={j for w in workers.values() for j in w["assigned"] if not term(byid[j])}
   avail=[j for j in JOBS if j["id"] not in assigned and ready(j)]
   queues={m:[j for j in avail if j["type"]==m] for m in ("pure","ref")}
   # Keep the same worker model and mode across batches; never reload per item.
   for c,w in list(workers.items()):
    busy=any(not term(byid[j]) for j in w["assigned"])
    if busy or w["stopping"]:continue
    if w.get("was_busy"):
     w["last_active"]=time.monotonic();w["was_busy"]=False
    pool=queues[w["mode"]]
    if pool:
     n=min(6,max(1,math.ceil(len(pool)/max(1,sum(z["mode"]==w["mode"] and not z["stopping"] for z in workers.values())))))
     js=pool[:n];del pool[:n];assign(w,js)
    elif time.monotonic()-w["last_active"]>120 or not any(x["type"]==w["mode"] and not term(x) for x in JOBS):
     (w["queue"]/"STOP").touch();w["stopping"]=True;event("draining",worker=w["id"])
   # Start all useful idle single-card workers. Avoid cards reserved by Qwen, objective or perf.
   cards=[z["index"] for z in idle(snapshot()) if z["index"] not in workers and z["index"] not in reserve()]
   for i,c in enumerate(cards):
    mode="pure" if queues["pure"] else "ref" if queues["ref"] else None
    if not mode:break
    pool=queues[mode];n=min(6,max(1,math.ceil(len(pool)/max(1,len(cards)-i))))
    js=pool[:n]
    if start(c,mode,js):del pool[:n]
   counts=collections.Counter(read_if(rp(j)).get("status","PENDING") for j in JOBS)
   state=dict(at=now(),status="RUNNING",counts=dict(counts),workers=[dict(id=w["id"],card=c,mode=w["mode"],assigned=sorted(w["assigned"]),pid=w["proc"].pid,peak_mib=w["peak_mib"],stopping=w["stopping"]) for c,w in workers.items()],preflight={m:preflight(m) for m in ("pure","ref")},history=history,elapsed=time.monotonic()-t0)
   write(control,state)
   if all(term(j) for j in JOBS):
    for w in workers.values():
     if not w["stopping"]:(w["queue"]/"STOP").touch();w["stopping"]=True
    if not workers:break
   time.sleep(3)
 except BaseException as e:
  event("controller_exception",error=err(e))
  for w in list(workers.values()):stop_child(w["proc"]);completed(w,True)
  raise
 write(control,{**state,"status":"PASS","at":now(),"history":history,"workers":[]})
 write(X/"reports/generation_done.json",dict(done=True,at=now(),counts=dict(counts),elapsed=time.monotonic()-t0))
if __name__=="__main__":main()
