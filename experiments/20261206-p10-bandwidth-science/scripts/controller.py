"""Phase B Part 1 only. Fail-closed admission, dynamic owned worker leasing,
immediate external-PID yield, persistent receipts, bounded failures, cleanup."""
from common import *
from gpu_helpers import snapshot,readable,idle,smi_card,admissible_while_running,release_verified
from owned_process import Owned,table,conflict,classify_guard,ident
import argparse,signal,sys,fcntl,threading,random,shutil,collections,uuid
MAN=X/"configs/p10_manifest.json"
def gate(manifest):
 ep=X/"configs/execution_contract_effective.json";ec=read(ep if ep.exists() else X/"configs/execution_contract.json")
 assert ec["status"]=="FROZEN_BEFORE_GPU" and ec["manifest_sha256"]==sha(manifest)
 assert all(sha(p)==h for p,h in ec["implementation_hashes"].items())
 assert sha(X/"configs/analysis_plan.json")==ec["analysis_plan_sha256"]
 assert all(sha(p)==h for p,h in ec["cpu_preflight_hashes"].items())
 a=read(X/"reports/cpu_manipulation_audit.json");m=read(manifest)
 assert a["status"]=="PASS" and a["part"]==1 and a["cpu_only"] and a["manifest_sha256"]==sha(manifest)
 assert a["validated_source_count"]==a["planned_sources"]==172 and len(a["rows"])==82
 v=read(X/"reports/cpu_visual_qa.json")
 assert v["status"]=="PASS" and v["manifest_sha256"]==sha(manifest) and v["audit_sha256"]==sha(X/"reports/cpu_manipulation_audit.json")
 for f in v["figures"]:assert sha(f["path"])==f["sha256"]
 assert not a["failed_units"] and not a["pending"] and not a["failed_sources"]
 assert all(sha(p)==h for p,h in m["official_source_hashes"].items())
 assert all(sha(p)==h for p,h in m["source_implementation_hashes"].items())
 jobs=[j for j in m["jobs"] if j["part"]==1]
 assert collections.Counter(j["probe"] for j in jobs)==dict(E1=160,E2=144,E3=48,E4=144,ID=16)
 assert len(jobs)==512 and len({j["id"] for j in jobs})==512
 bmap={b["id"]:b for b in m["blocks"]};r=m["reference"];assert sha(r["path"])==r["sha256"]
 for s in [s for s in m["sources"] if s["part"]==1]:
  d=X/"artifacts/sources"/s["id"];rec=a["source_records"][s["id"]]
  assert sha(d/"proxy.mp4")==rec["video_sha256"] and sha(d/"frames.json")==rec["frames_sha256"] and sha(d/"target_masks.npz")==rec["mask_sha256"] and sha(d/"render.json")==rec["render_receipt_sha256"]
 for j in jobs:
  sid=j["source_id"];j.update(model=m["protocol"]["model"],shape=m["protocol"]["shape"],steps=20,block_spec={k:v for k,v in bmap[j["block"]].items() if k!="selection"},proxy_path=str(X/"artifacts/sources"/sid/"proxy.mp4"),proxy_sha256=a["source_records"][sid]["video_sha256"],
   style_ref=r if j["reference"] else None,output=str(X/"artifacts/videos"/(j["id"]+".mp4")),receipt=str(X/"reports/generation"/(j["id"]+".json")),detect_receipt=str(X/"reports/detection"/(j["id"]+".json")),blind_receipt=str(X/"reports/blind"/(j["id"]+".json")))
  assert j["model"].endswith("/MiniMax-H3-ref2va") and (j["keep"]>0 or not j["style_ref"])
 p=X/"configs/part1_jobs.json"
 if p.exists():assert read(p)==jobs,"job contract changed"
 else:write(p,jobs)
 return jobs
def receipt(mode,j):return Path(j[{"h3":"receipt","detect":"detect_receipt","blind":"blind_receipt"}[mode]])
def applicable(mode,j):return mode=="h3" or (mode=="detect" and j["probe"]!="E4") or (mode=="blind" and j["probe"]!="E1")
def audit_pass(mode,j):
 p=receipt(mode,j);r=load(p)
 if r.get("status")!="PASS":return False
 if mode=="h3":
  v=r["video"];assert r["workflow"]=="ref2va" and r["transformer"]=="transformer_ref"
  assert r["job"]["id"]==j["id"] and r["job"]["keep"]==j["keep"] and r["job"]["seed"]==j["seed"] and r["job"]["proxy_sha256"]==j["proxy_sha256"]
  check_shape(v);assert Path(v["path"])==Path(j["output"]) and sha(v["path"])==v["sha256"]
  trace=r["step_trace"];assert len(trace)==20 and [x["proxy_rows"] for x in trace]==[18870 if i<j["keep"] else 0 for i in range(20)]
  assert all(x["style_active"]==bool(j["style_ref"]) for x in trace)
 elif mode=="detect":
  assert r["video_sha256"]==read(j["receipt"])["video"]["sha256"] and sha(r["mask_path"])==r["mask_sha256"]
 else:assert r["video_sha256"]==read(j["receipt"])["video"]["sha256"]
 return True
class Supervisor:
 def __init__(self,jobs,manifest):
  self.jobs=jobs;self.manifest=manifest;self.active={};self.leased=set();self.owners={};self.streak={};self.stop=False;self.stage="h3";self.started=now();self.serial=0
  self.failures=collections.Counter();self.fingerprints=set();self.dead=collections.Counter();self.block_until={};self.reason=None;self.last_status=0;self.monitor_data={};self.last_smi={};self.good={m:set() for m in ("h3","detect","blind")}
  self.lock=threading.Lock();self.log=X/"logs/guard_events.jsonl";self.bad=X/"reports/attempts"
  (X/"reports/leases").mkdir(parents=True,exist_ok=True)
  for k in ("h3","detect","blind"):
   for j in jobs:
    for p in (self.bad/k/j["id"]).glob("*.json"):
     self.failures[(k,j["id"])]+=1;self.fingerprints.add(sha(p))
    if applicable(k,j) and audit_pass(k,j):self.good[k].add(j["id"])
  # Prevent a new controller from mistaking an earlier live stage lease for foreign.
  for p in (X/"reports/leases").glob("*.json"):
   z=read(p)
   for x in z.get("members",[]):
    q=ident(x["pid"])
    if q and (q.pid,q.start,q.uid)==(x["pid"],x["start"],x["uid"]):raise RuntimeError("Earlier live P10 lease requires owned cleanup: "+str(p))
  random.Random(20261206).shuffle(self.jobs)
 def event(self,event,**data):
  row=dict(at=now(),event=event,**data)
  with self.log.open("a") as f:f.write(json.dumps(row,ensure_ascii=False)+"\n");f.flush()
  print(row["at"],event,{k:v for k,v in data.items() if k not in ("snapshot","proof")},flush=True)
 def terminal(self,m,j):
  if not applicable(m,j):return True
  if m!="h3" and j["id"] not in self.good["h3"]:return True
  return j["id"] in self.good[m] or self.failures[(m,j["id"])]>=2
 def pending(self,m):
  reserved={j["id"] for v in self.active.values() if v["mode"]==m for j in v["assigned"]}
  return [j for j in self.jobs if not self.terminal(m,j) and j["id"] not in reserved]
 def observe_receipt(self,m,j):
  p=receipt(m,j);r=load(p);jid=j["id"]
  if r.get("status")=="PASS":
   if jid not in self.good[m]:assert audit_pass(m,j);self.good[m].add(jid);self.dead[m]=0
  elif r.get("status")=="FAIL":
   h=sha(p)
   if h not in self.fingerprints:
    dest=self.bad/m/jid/(h+".json");dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    self.fingerprints.add(h);self.failures[(m,jid)]+=1
    self.event("JOB_FAIL",mode=m,job=jid,attempt=self.failures[(m,jid)],detail=str(r.get("error",r.get("failures","")))[:700])
 def launch(self,card,mode,proof):
  assert card in ALLOWED and card not in self.active
  self.serial+=1;k=f"{mode}_gpu{card}_{time.strftime('%m%d_%H%M%S',time.gmtime())}_{self.serial:03d}";q=X/"artifacts/queues"/k;q.mkdir(parents=True,exist_ok=False)
  env=os.environ.copy();env["CUDA_VISIBLE_DEVICES"]=str(card)
  kind="cvm" if mode=="h3" else "qwen"
  script=dict(h3="resident_h3.py",detect="detect_worker.py",blind="blind_eval.py")[mode]
  log=(X/"logs"/(k+".log")).open("a")
  proc=subprocess.Popen([str(X/"scripts/env.sh"),kind,"python","-B",str(X/"scripts"/script),"--card",str(card),"--queue",str(q),"--worker-id",k],env=env,cwd=X,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  owner=Owned(proc);self.leased.add(card);self.owners[k]=owner
  w=dict(id=k,card=card,mode=mode,q=q,assigned=[],batch=0,owner=owner,proc=proc,log=log,uuid=proof["uuid"],stopping=False,natural=False,streak=0,unreadable_since=None,complete_at_start=len(self.good[mode]),launched_at=now())
  self.active[card]=w
  with self.lock:self.monitor_data.pop(card,None)
  self.last_smi.pop(card,None);self.record(w,"RUNNING")
  self.event("LEASE",card=card,mode=mode,worker=k,proof=proof,root=owner.descriptions()[0])
  self.assign(w)
 def record(self,w,status):
  w["owner"].members()
  write(X/"reports/leases"/(w["id"]+".json"),dict(id=w["id"],mode=w["mode"],card=w["card"],status=status,launched_at=w["launched_at"],at=now(),members=w["owner"].descriptions(),reason=w.get("stop_reason"),root_returncode=w["proc"].poll()))
 def assign(self,w):
  if w["stopping"] or w["natural"] or w["assigned"]:return
  m=w["mode"];todo=self.pending(m)
  if todo:
   take=4 if m=="h3" else 12 if m=="detect" else 16
   jobs=todo[:take];w["assigned"]=jobs;w["batch"]+=1
   # Clear only failed current receipts after archiving. PASS is immutable.
   for j in jobs:
    p=receipt(m,j)
    if p.exists() and load(p).get("status")=="FAIL":
     self.observe_receipt(m,j)
     if self.failures[(m,j["id"])]>=2:raise AssertionError("terminal failure was queued")
     p.unlink()
   write(w["q"]/f"batch_{w['batch']:06d}.json",jobs)
  else:
   # If all remaining jobs are in other workers, this worker is done.
   (w["q"]/"STOP").write_text(now());w["natural"]=True
 def stop_owned(self,w,reason,detail=None):
  if w["stopping"]:return
  w["stopping"]=True;w["stop_reason"]=reason
  self.event(reason,card=w["card"],worker=w["id"],detail=detail)
  def work():
   w["owner"].stop(grace=1.5)
  thread=threading.Thread(target=work,name="owned-yield-"+w["id"],daemon=True);w["stop_thread"]=thread;thread.start()
 def sample_smi_async(self,card,lease_id):
  def work():
   try:z=smi_card(card)
   except Exception as e:z=dict(error=str(e))
   with self.lock:self.monitor_data[card]=(time.monotonic(),lease_id,z)
  threading.Thread(target=work,name=f"smi-observe-{card}",daemon=True).start()
 def poll(self):
  nowm=time.monotonic()
  try:s=snapshot()
  except Exception as e:s=dict(gpus=[],compute_apps=[],unreadable_cards=list(ALLOWED),error=str(e))
  ps=table()
  with self.lock:smis=dict(self.monitor_data)
  for card,w in list(self.active.items()):
   rc_now=w["proc"].poll()
   members=w["owner"].members(None if rc_now is not None else ps)
   # Final receipts are atomic, and completed video results survive a yield.
   for j in w["assigned"]:self.observe_receipt(w["mode"],j)
   if rc_now is not None or w["proc"].poll() is not None:
    members=w["owner"].members()
    if members:
     if not w["stopping"]:self.stop_owned(w,"OWNED_DESCENDANT_CLEANUP")
     continue
    m=w["mode"];rc=w["proc"].returncode
    self.record(w,"RELEASED");w["log"].close();del self.active[card];self.block_until[card]=nowm+1.5
    self.event("WORKER_EXIT",card=card,worker=w["id"],mode=m,returncode=rc,reason=w.get("stop_reason"))
    if rc not in (0,75) and w.get("stop_reason") in (None,"OWNED_DESCENDANT_CLEANUP") and len(self.good[m])==w["complete_at_start"]:
     self.dead[m]+=1
     if self.dead[m]>=3:
      self.reason=f"Three non-yield {m} worker crashes without any additional success";self.stop=True
    continue
   if self.stop:self.stop_owned(w,"SUPERVISOR_STOP");continue
   if w["stopping"]:continue
   if nowm-self.last_smi.get(card,-1e9)>20:
    self.last_smi[card]=nowm;self.sample_smi_async(card,w["id"])
   if not readable(s,card):
    if w["unreadable_since"] is None:w["unreadable_since"]=nowm
    if nowm-w["unreadable_since"]>3:self.stop_owned(w,"STALE_INVENTORY_YIELD")
    continue
   w["unreadable_since"]=None
   c=conflict(s,card,members)
   g=next(g for g in s["gpus"] if g["index"]==card)
   if g["uuid"]!=w["uuid"]:c=dict(gpu=g,device_identity_changed=True)
   st,w["streak"]=classify_guard(c,w["streak"])
   ss=smis.get(card)
   if ss and ss[1]==w["id"] and nowm-ss[0]<15 and "gpus" in ss[2]:
    cc=conflict(ss[2],card,members)
    # Only explicit PID from this independent, fresh nvidia-smi sample
    # is an immediate supplemental yield reason. NVML handles jitter.
    if cc and (cc["foreign_apps"] or cc["wrong_device_own"]):st="YIELD_FOREIGN_SMI";c=cc
   if st.startswith("YIELD"):
    self.stop_owned(w,"FOREIGN_OCCUPANCY_YIELD" if st.startswith("YIELD_FOREIGN") else "UNATTRIBUTED_OCCUPANCY_YIELD",c);continue
   # Do not wait for a final queue rename to observe each receipt, but do
   # wait for worker's completed batch before assigning more.
   if w["assigned"] and (w["q"]/f"batch_{w['batch']:06d}.done").exists():w["assigned"]=[]
   if not w["assigned"]:self.assign(w)
  if nowm-self.last_status>20:
   self.last_status=nowm;self.status(s)
 def status(self,s=None):
  stage=self.stage
  counts={}
  for m in ("h3","detect","blind"):
   allj=[j for j in self.jobs if applicable(m,j)]
   counts[m]=dict(planned=len(allj),pass_count=len(self.good[m]),terminal_fail=sum(self.failures[(m,j["id"])]>=2 and j["id"] not in self.good[m] for j in allj),missing_generation=sum(j["id"] not in self.good["h3"] for j in allj) if m!="h3" else None)
  write(X/"reports/phase_b_status.json",dict(stage="P10_PART1",phase=stage,status="STOPPING" if self.stop else "RUNNING",at=now(),started_at=self.started,counts=counts,leased=sorted(self.leased),active={str(i):dict(worker=w["id"],mode=w["mode"],assigned=[j["id"] for j in w["assigned"]],stopping=w["stopping"]) for i,w in self.active.items()},gpu_snapshot=s,reason=self.reason,manifest_sha256=sha(self.manifest)))
 def all_terminal(self,m):return all(self.terminal(m,j) for j in self.jobs)
 def loop(self):
  while not self.stop:
   self.poll()
   if self.stop:break
   if self.stage=="h3" and self.all_terminal("h3") and not self.active:
    write(X/"reports/generation_done.json",dict(status="PASS" if len(self.good["h3"])==512 else "PARTIAL",passed=len(self.good["h3"]),planned=512,at=now()));self.stage="evaluate";self.event("GENERATION_FINISHED",passed=len(self.good["h3"]))
   if self.stage=="evaluate" and self.all_terminal("detect") and self.all_terminal("blind") and not self.active:break
   try:ready={g["index"] for g in idle(snapshot())}
   except Exception:ready=set()
   for c in sorted(ready):
    if self.stop or c in self.active or time.monotonic()<self.block_until.get(c,0):continue
    if self.stage=="h3":m="h3" if self.pending("h3") else None
    else:
     active_modes=[w["mode"] for w in self.active.values()]
     if "blind" not in active_modes and self.pending("blind"):m="blind"
     elif self.pending("detect"):m="detect"
     else:m=None
    if m is None:continue
    proof=admissible_while_running(c,self.poll)
    if proof and not self.stop and c not in self.active and self.pending(m):self.launch(c,m,proof)
   time.sleep(.40 if self.active else 4)
 def cleanup(self):
  self.stage="cleanup";self.stop=True
  for w in list(self.active.values()):self.stop_owned(w,"SUPERVISOR_CLEANUP")
  # Child-specific termination only, never GPU reset or broad process patterns.
  until=time.monotonic()+35
  while self.active and time.monotonic()<until:
   try:self.poll()
   except Exception as e:self.event("CLEANUP_POLL_ERROR",detail=str(e))
   time.sleep(.3)
  for k,o in self.owners.items():o.stop(grace=.5)
  known={}
  for o in self.owners.values():
   o.members();known.update(o.known)
  def lives():
   return [dict(pid=z.pid,start=z.start,uid=z.uid) for z in known.values() if (q:=ident(z.pid)) and q.key==z.key]
  final=None;smifinal={};ok=False;deadline=time.monotonic()+75
  while time.monotonic()<deadline:
   try:
    final=snapshot();live=lives();smi={}
    for i in self.leased:smi[i]=smi_card(i)
    smifinal=smi
    own_gpu_pids={z.pid for z in known.values() if (q:=ident(z.pid)) is None or q.key==z.key}
    ok=not live and release_verified(final,self.leased,own_gpu_pids) and all(release_verified(s,{i},own_gpu_pids) for i,s in smi.items())
    if ok:break
   except Exception as e:self.event("CLEANUP_SAMPLE_ERROR",detail=str(e))
   time.sleep(2)
  exterior=[]
  if final:
   by={g["uuid"]:g for g in final["gpus"]}
   for a in final["compute_apps"]:
    if by.get(a["uuid"],{}).get("index") in self.leased:exterior.append(dict(card=by[a["uuid"]]["index"],**a))
  r=dict(status="PASS" if ok else "FAIL",at=now(),meaning="No surviving P10 process identity; no P10 CUDA context; each leased card without external compute PID exactly 0 MiB and 0% in NVML and nvidia-smi. External occupancy is never killed or considered P10 memory.",leased=sorted(self.leased),own_identities=len(known),live_owned=lives(),foreign_occupancy=exterior,final_nvml=final,final_smi={str(k):v for k,v in smifinal.items()},reason=self.reason)
  write(X/"reports/cleanup.json",r);self.event("CLEANUP",status=r["status"],leased=r["leased"],foreign_count=len(exterior));return ok
def main():
 p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,default=MAN);a=p.parse_args()
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";lock=(X/"logs/controller.lock").open("w")
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 jobs=gate(a.manifest);sup=Supervisor(jobs,a.manifest)
 def stop(*_):sup.reason="Operator requested controlled stop";sup.stop=True
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 write(X/"reports/phase_b_admission.json",dict(status="PASS",at=now(),manifest_sha256=sha(a.manifest),phase_a_audit_sha256=sha(X/"reports/cpu_manipulation_audit.json"),jobs_sha256=sha(X/"configs/part1_jobs.json"),planned=512,part=1,allowed_cards=list(ALLOWED),full_manifest_counts=read(a.manifest)["counts"]))
 rc=0
 try:sup.loop()
 except BaseException as exc:
  rc=1;sup.reason=repr(exc);sup.event("FATAL",error=err(exc))
 finally:
  cleanup=sup.cleanup()
  terminal=dict(status="PASS" if not rc and not sup.reason and cleanup and len(sup.good["h3"])==512 and len(sup.good["detect"])==368 and len(sup.good["blind"])==352 else "PARTIAL",at=now(),part=1,planned=512,generation_passed=len(sup.good["h3"]),detector_passed=len(sup.good["detect"]),blind_passed=len(sup.good["blind"]),reason=sup.reason,cleanup_pass=cleanup,part2_queued=False)
  write(X/"reports/phase_b_terminal.json",terminal)
  sup.status()
  write(X/"reports/phase_b_status.json",{**read(X/"reports/phase_b_status.json"),"status":terminal["status"],"phase":"PART1_GPU_STOPPED"})
  print("PART1_GPU_STOPPED",terminal,flush=True)
 return rc or int(not cleanup)
if __name__=="__main__":raise SystemExit(main())
