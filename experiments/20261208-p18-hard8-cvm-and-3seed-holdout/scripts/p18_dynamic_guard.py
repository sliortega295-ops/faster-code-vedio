"""P11 finite lease batch. Strict admission, continuous per-device monitoring,
only owned process identities signaled; supports per-case preferred device."""
from common import *
from gpu_helpers import snapshot,idle,readable,smi_card,admissible_while_running,release_verified
from owned_process import Owned,table,conflict,classify_guard,ident
import argparse,signal,threading,collections,sys,fcntl
from p18_contract import verify
def cvm_remaining():
 return [q for q in read(X/"configs/coding_jobs.json") if load(X/"reports/coding"/(q["id"]+".json")).get("status") not in ("PASS","FAIL")]
def cvm_endpoint(worker):return X/"configs/qwen_endpoints"/(worker+".json")
def cvm_drain(worker):return X/"artifacts/cvm_service_stop"/(worker+".json")
def conflict_owned(s,card,owner,mem):
 # Exactly verified birth-owned live processes, plus exited known PID in stale sample.
 # Never treat a live reused PID as ours or signal based only on GPU inventory.
 known={z.pid for z in owner.known.values()}
 def mine(pid):
  if pid in mem:return True
  i=ident(pid)
  if i is None:return pid in known
  return pid in owner.members()
 g=next(r for r in s["gpus"] if r["index"]==card);apps=[q for q in s["compute_apps"] if q["uuid"]==g["uuid"]]
 foreign=[q for q in apps if not mine(q["pid"])]
 wrong=[q for q in s["compute_apps"] if q["uuid"]!=g["uuid"] and q["pid"] in mem]
 unexplained=not apps and (g["used_mib"]!=0 or g["util_pct"]!=0)
 return dict(gpu=g,foreign_apps=foreign,wrong_device_own=wrong,unexplained_nonzero=bool(unexplained)) if foreign or wrong or unexplained else None
class Batch:
 def __init__(self,name,tasks):
  self.name=name;self.tasks={j["id"]:j for j in tasks};assert len(self.tasks)==len(tasks)
  self.pending=list(self.tasks);self.active={};self.owners={};self.leased=set();self.finished={};self.failures=collections.Counter();self.stop=False;self.reason=None;self.serial=0;self.last_status=0;self.samples={};self.last_smi={};self.cool={};self.yields=collections.Counter();self.lock=threading.Lock()
  self.log=X/"logs"/(name+"_guard.jsonl")
 def event(self,k,**z):
  r=dict(at=now(),event=k,**z)
  with self.log.open("a") as f:f.write(json.dumps(r,ensure_ascii=False)+"\n")
  print(r["at"],k,{a:b for a,b in z.items() if a!="proof"},flush=True)
 def launch(self,c,tid,proof):
  assert c in ALLOWED and c not in self.active and tid in self.pending
  t=self.tasks[tid];self.pending.remove(tid);self.serial+=1;name=f"{self.name}_{tid}_gpu{c}_{int(time.time())}_{self.serial}"
  env=os.environ.copy();env["CUDA_VISIBLE_DEVICES"]=str(c);cmd=[str(x).replace("@CARD@",str(c)).replace("@WORKER@",name) for x in t["command"]]
  log=(X/"logs"/(name+".log")).open("a");p=subprocess.Popen(cmd,cwd=X,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);o=Owned(p);self.owners[name]=o;self.leased.add(c)
  w=dict(id=name,tid=tid,card=c,uuid=proof["uuid"],owner=o,proc=p,log=log,stop_reason=None,stopping=False,streak=0,unreadable=None,started=time.monotonic())
  self.active[c]=w
  with self.lock:self.samples.pop(c,None)
  self.last_smi.pop(c,None)
  self.event("LEASE",task=tid,card=c,worker=name,root=o.descriptions()[0],proof=proof)
 def yield_owned(self,w,reason,detail=None):
  if w["stopping"]:return
  if self.name=="cvm_coding":cvm_endpoint(w["id"]).unlink(missing_ok=True)
  w["stopping"]=True;w["stop_reason"]=reason;self.event(reason,worker=w["id"],task=w["tid"],card=w["card"],detail=detail)
  threading.Thread(target=w["owner"].stop,kwargs={"grace":1.5},daemon=True).start()
 def smi_async(self,c,lease):
  def fn():
   try:s=smi_card(c)
   except Exception as e:s={"error":str(e)}
   with self.lock:self.samples[c]=(time.monotonic(),lease,s)
  threading.Thread(target=fn,daemon=True).start()
 def poll(self):
  t=time.monotonic()
  try:s=snapshot()
  except Exception as e:s=dict(gpus=[],compute_apps=[],unreadable_cards=list(ALLOWED),error=str(e))
  ps=table()
  with self.lock:sm=dict(self.samples)
  for card,w in list(self.active.items()):
   p=w["proc"];rc=p.poll();mem=w["owner"].members(None if rc is not None else ps)
   if rc is not None:
    if mem:self.yield_owned(w,"OWNED_DESCENDANT_CLEANUP");continue
    w["log"].close();del self.active[card]
    if self.name=="cvm_coding":cvm_endpoint(w["id"]).unlink(missing_ok=True)
    if w["stop_reason"] in ("FOREIGN_OCCUPANCY_YIELD","UNATTRIBUTED_OCCUPANCY_YIELD","STALE_INVENTORY_YIELD"):
     self.yields[card]+=1;self.cool[card]=t+min(300,60*self.yields[card])
    else:self.cool[card]=t+5
    tid=w["tid"];task=self.tasks[tid];result=load(task["result"]) if task.get("result") else {}
    ok=(result.get("status") in task.get("success_status",["PASS"])) if task.get("result") else rc==0
    self.event("EXIT",worker=w["id"],task=tid,card=card,returncode=rc,pass_result=ok,reason=w["stop_reason"])
    if ok:self.finished[tid]=dict(status="PASS",card=card,worker=w["id"])
    else:
     if rc!=75 and w["stop_reason"] not in ("FOREIGN_OCCUPANCY_YIELD","UNATTRIBUTED_OCCUPANCY_YIELD","STALE_INVENTORY_YIELD","OPERATOR_STOP"):
      self.failures[tid]+=1
     if self.failures[tid]>=2:self.finished[tid]=dict(status="FAIL",worker=w["id"],error=result.get("error"),returncode=rc)
     else:self.pending.append(tid)
    continue
   if self.stop:self.yield_owned(w,"OPERATOR_STOP");continue
   if w["stopping"]:continue
   if t-self.last_smi.get(card,-1e9)>18:self.last_smi[card]=t;self.smi_async(card,w["id"])
   if not readable(s,card):
    if w["unreadable"] is None:w["unreadable"]=t
    if t-w["unreadable"]>3:self.yield_owned(w,"STALE_INVENTORY_YIELD")
    continue
   w["unreadable"]=None;c=conflict_owned(s,card,w["owner"],mem);g=next(r for r in s["gpus"] if r["index"]==card)
   if g["uuid"]!=w["uuid"]:c=dict(gpu=g,device_identity_changed=True)
   if c and not c.get("foreign_apps") and not c.get("wrong_device_own") and not c.get("device_identity_changed") and c["gpu"]["used_mib"]<=64 and c["gpu"]["util_pct"]==0 and t-w["started"]<35:
    kind,w["streak"]="DRIVER_INIT_JITTER",0
   else:kind,w["streak"]=classify_guard(c,w["streak"])
   q=sm.get(card)
   if q and q[1]==w["id"] and t-q[0]<15 and "gpus" in q[2]:
    cl=conflict_owned(q[2],card,w["owner"],mem)
    if cl and (cl["foreign_apps"] or cl["wrong_device_own"]):kind="YIELD_FOREIGN";c=cl
   if kind.startswith("YIELD"):self.yield_owned(w,"FOREIGN_OCCUPANCY_YIELD" if kind=="YIELD_FOREIGN" else "UNATTRIBUTED_OCCUPANCY_YIELD",c)
  if t-self.last_status>=10:self.last_status=t;self.status(s)
 def status(self,s=None):
  write(X/"reports"/(self.name+"_status.json"),dict(at=now(),status="STOPPING" if self.stop else "RUNNING",stage=self.name,pending=self.pending,finished=self.finished,active={str(c):dict(task=w["tid"],worker=w["id"],stopping=w["stopping"]) for c,w in self.active.items()},snapshot=s))
 def loop(self):
  # On a restart, do not repeat jobs already completed against the same contract.
  for tid,q in self.tasks.items():
   if q.get("result") and load(q["result"]).get("status") in q.get("success_status",["PASS"]):
    self.pending.remove(tid);self.finished[tid]=dict(status="PASS",reused_receipt=True)
  while (self.pending or self.active) and not self.stop:
   if (X/"reports/STOP").exists():self.stop=True;break
   self.poll()
   # Global queue may finish on fewer cards than the allowed maximum.
   # Pending replica slots need not load a model just to find no work.
   # Global queue slots share a fixed work list; avoid loading a surplus
   # replica when all jobs already have terminal receipts.
   if self.name=="cvm_coding":
    remaining=cvm_remaining();complete=not remaining
    if complete:
     write(X/"reports/cvm_service_shutdown.json",{"status":"DONE","at":now()})
    else:self.cvm_scale_down(min(len(ALLOWED),max(1,len(remaining))))
   elif self.name in ("native_seed","phase2_render"):
    complete=all(load(q["receipt"]).get("status") in ("PASS","SKIP","FAIL_FINAL") for q in read(X/"configs"/("native_jobs.json" if self.name=="native_seed" else "new_ref_jobs.json")))
   elif self.name=="eval":
    q=read(X/"configs/eval_queue.json")
    complete=all(load(x["result"]).get("status") in ("PASS","FAIL_FINAL") for x in q)
   else:complete=False
   if complete:
    while self.pending:
     tid=self.pending.pop(0);self.finished[tid]={"status":"PASS","global_queue_complete":True,"no_model_loaded":True}
   try:available=sorted(r["index"] for r in idle(snapshot()) if r["index"] not in self.active and time.monotonic()>=self.cool.get(r["index"],0))
   except Exception:available=[]
   for c in available:
    if self.stop or not self.pending:break
    if self.name=="cvm_coding":
     if len(self.active)>=min(len(ALLOWED),max(1,len(cvm_remaining()))):break
     # Same host-memory safety condition as the original P9 supervisor.
     mem=next(int(l.split()[1])*1024 for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:"))
     if mem<100*2**30:break
    preferred=next((i for i in self.pending if self.tasks[i].get("preferred_card")==c),None)
    # Keep distinct preferred cases assigned to their own cards where possible.
    tid=("objective_slot_0" if self.name=="eval" and "objective_slot_0" in self.pending else preferred or next(iter(self.pending),None))
    if tid is None:continue
    proof=admissible_while_running(c,self.poll)
    if proof and not self.stop and c not in self.active and tid in self.pending:self.launch(c,tid,proof)
   time.sleep(.35 if self.active else 3)
 def cvm_scale_down(self,target):
  # Retire only our own drained replicas, without interrupting an in-flight
  # request. P9's exact router remains the sole dispatcher for CVM.
  p=X/"reports/qwen_router.json";z=load(p);mtime=p.stat().st_mtime if p.exists() else 0.
  counts=z.get("active",{})
  for c,w in list(self.active.items()):
   at=w.get("draining_at")
   if at and mtime>at and counts.get(w["id"],0)==0:
    if not cvm_drain(w["id"]).exists():write(cvm_drain(w["id"]),{"status":"DRAINED","at":now()})
  excess=max(0,sum(not w.get("draining_at") for w in self.active.values())-target)
  if not excess:return
  for c,w in list(self.active.items()):
   if not excess:break
   if w.get("draining_at") or w["stopping"]:continue
   ep=cvm_endpoint(w["id"])
   if not ep.exists():continue
   if not mtime or counts.get(w["id"],0)!=0:continue
   ep.unlink(missing_ok=True);w["draining_at"]=time.time();excess-=1
   self.event("DRAIN_IDLE_OWN_REPLICA",worker=w["id"],card=c)
 def cleanup(self):
  self.stop=True
  for w in list(self.active.values()):self.yield_owned(w,"OPERATOR_STOP")
  end=time.monotonic()+30
  while self.active and time.monotonic()<end:
   self.poll();time.sleep(.2)
  known={}
  for owner in self.owners.values():owner.stop(grace=.5);owner.members();known.update(owner.known)
  until=time.monotonic()+75;ok=False;final=None;sm={}
  def live():return [dict(pid=z.pid,start=z.start,uid=z.uid) for z in known.values() if (q:=ident(z.pid)) and q.key==z.key]
  while time.monotonic()<until:
   try:
    final=snapshot();sm={i:smi_card(i) for i in self.leased}
    pids={z.pid for z in known.values() if (q:=ident(z.pid)) is None or q.key==z.key}
    ok=not live() and release_verified(final,self.leased,pids) and all(release_verified(x,{i},pids) for i,x in sm.items())
    if ok:break
   except Exception:pass
   time.sleep(1)
  z=dict(status="PASS" if ok else "FAIL",at=now(),stage=self.name,leased=sorted(self.leased),live_owned=live(),own_identities=[dict(pid=o.pid,start=o.start,uid=o.uid) for o in known.values()],final_nvml=final,final_smi={str(i):v for i,v in sm.items()},all_own_processes_gone=not live(),foreign_processes_never_signaled=True,note="Cleanup requires zero P18 process identities; exact 0MiB/0% on cards with no external PID. Foreign reoccupation is reported, never signaled.")
  write(X/"reports"/(self.name+"_cleanup.json"),z);return ok
def main():
 p=argparse.ArgumentParser();p.add_argument("--name",required=True);p.add_argument("--tasks",required=True);a=p.parse_args();assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 verify(gpu=True)
 lock=(X/"logs/guarded_batch.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 b=Batch(a.name,read(a.tasks));signal.signal(signal.SIGTERM,lambda *_:setattr(b,"stop",True));signal.signal(signal.SIGINT,lambda *_:setattr(b,"stop",True))
 try:b.loop()
 except BaseException as e:b.reason=err(e);print(b.reason["traceback"],flush=True)
 finally:
  ok=b.cleanup()
  r=dict(status="PASS" if ok and len(b.finished)==len(b.tasks) and all(v["status"]=="PASS" for v in b.finished.values()) and not b.reason else "PARTIAL",at=now(),stage=a.name,finished=b.finished,pending=b.pending,cleanup_pass=ok,error=b.reason)
  write(X/"reports"/(a.name+"_done.json"),r);print("BATCH_DONE",a.name,r["status"],flush=True)
 return int(r["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
