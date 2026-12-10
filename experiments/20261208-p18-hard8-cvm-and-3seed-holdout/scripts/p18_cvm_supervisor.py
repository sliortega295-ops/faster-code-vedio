"""P18 outer scheduling only. P9 code, policy, router, tools and 60-turn
budget execute byte-exact in isolated workspaces; GPU ownership is P15 strict."""
from common import *
from p18_contract import verify
from owned_process import Owned,ident,table
from gpu_helpers import snapshot
import signal,fcntl
R=X/"reports"
def path(j):return R/"coding"/(j["id"]+".json")
def terminal(j):
 p=path(j);z=load(p)
 if z.get("status") in ("PASS","FAIL"):
  if z["status"]=="PASS":assert sha(z["proxy"]["path"])==z["proxy"]["sha256"]
  return True
 p0=X/"artifacts/coding"/j["id"]/"finished.json"
 if p0.exists():
  z=read(p0);assert z["status"] in ("PASS","FAIL")
  if z["status"]=="PASS":assert sha(z["proxy"]["path"])==z["proxy"]["sha256"]
  write(p,z);return True
 return False
def spawn(cmd,log,*,tag):
 o=Path(log).open("a");p=subprocess.Popen([str(x) for x in cmd],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1"},stdout=o,stderr=subprocess.STDOUT,start_new_session=True)
 return {"proc":p,"owner":Owned(p),"log":o,"tag":tag,"started":now()}
def stop(q,grace=3):
 if q["proc"].poll() is None or q["owner"].members():q["owner"].stop(grace=grace)
 q["log"].close()
def aggregate_failed(j):
 # Only technical process exits without a frozen P9 terminal receipt enter.
 # Use the unchanged P9 provider aggregation function on the actual ledger.
 root=X/"artifacts/coding"/j["id"];code="import sys,json;sys.path.insert(0,sys.argv[1]);from coding_model import aggregate;print(json.dumps(aggregate(sys.argv[2])))"
 a=json.loads(subprocess.check_output([str(D/"envs/cvm/bin/python"),"-B","-c",code,str(X/"cvm_p9"),str(root/"turns")],text=True))
 ck=load(root/"checkpoint.json")
 return {**j,"status":"FAIL","error":{"type":"TechnicalWorkerFailure","message":"two process failures without a scientific terminal receipt; no successful draw regenerated"},"model_cost":a,"wall_seconds":ck.get("active_wall_seconds"),"interaction_rounds":len(list((root/"turns").glob("turn_*"))),"tool_records":ck.get("tools",[]),"render_records":ck.get("renders",[]),"finished_at":now(),"not_scientific_failure":True}
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 verify(gpu=True);jobs=read(X/"configs/coding_jobs.json");assert len(jobs)==8
 lock=(X/"logs/cvm_supervisor.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if load(R/"cvm_supervisor_done.json").get("status")=="PASS" and all(terminal(j) for j in jobs):return 0
 # Fresh local runtime-only endpoint registration, never touch historical
 # services or foreign PIDs. No endpoints are persisted to local sync.
 assert not (R/"STOP").exists()
 for f in (R/"cvm_service_shutdown.json",R/"qwen_router_shutdown.json",X/"configs/qwen_endpoint.json"):f.unlink(missing_ok=True)
 epdir=X/"configs/qwen_endpoints";epdir.mkdir(parents=True,exist_ok=True)
 assert not list(epdir.glob("*.json")),"P18 stale service endpoint: investigate ownership before restart"
 cpu={};owners=[];attempt={};router=None;guard=None;failure=None;stat=0.;start=time.perf_counter();stop_flag=False
 def signal_(*_):
  nonlocal stop_flag
  stop_flag=True
 signal.signal(signal.SIGTERM,signal_);signal.signal(signal.SIGINT,signal_)
 try:
  router=spawn([X/"scripts/env.sh","cvm","python","-B",X/"cvm_p9/qwen_router.py"],X/"logs/cvm_exact_p9_router.log",tag="frozen_p9_router");owners.append(router)
  # The guard manages only permitted 0-MiB cards and private vLLM instances.
  glog=(X/"logs/cvm_gpu_guard.log").open("a")
  guard=subprocess.Popen(["python3","-B",str(X/"scripts/p18_dynamic_guard.py"),"--name","cvm_coding","--tasks",str(X/"configs/cvm_service_tasks.json")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1"},stdout=glog,stderr=subprocess.STDOUT,start_new_session=True)
  guard_id=ident(guard.pid)
  while True:
   if stop_flag or (R/"STOP").exists():raise KeyboardInterrupt("stage stopped")
   if router["proc"].poll() is not None:raise RuntimeError("frozen P9 router exited unexpectedly")
   for jid,q in list(cpu.items()):
    if q["proc"].poll() is None:continue
    stop(q,.5);cpu.pop(jid);j=next(j for j in jobs if j["id"]==jid)
    if not terminal(j) and attempt[jid]>=2:write(path(j),aggregate_failed(j))
   pending=[j for j in jobs if not terminal(j)]
   if not pending:break
   if guard.poll() is not None:raise RuntimeError("CVM GPU guard exited before coding terminal: "+str(guard.returncode))
   # CPU workers never acquire a CUDA context; track identity not Unix user.
   try:
    s=snapshot();ps=table();m={}
    for q in cpu.values():m.update(q["owner"].members(ps))
    wrong=[a for a in s["compute_apps"] if a["pid"] in m]
    if wrong:raise RuntimeError("P9 CPU-only renderer opened CUDA context")
   except RuntimeError as e:
    if "opened CUDA" in str(e):raise
   ready=list(epdir.glob("*.json"));router_ready=(X/"configs/qwen_endpoint.json").exists()
   # Exact P9 CPU admission policy: two active cases per ready replica,
   # cap 12; every logical turn still uses the original router/transport.
   if ready and router_ready:
    cap=min(12,max(2,len(ready)*2))
    for j in pending:
     if len(cpu)>=cap:break
     if j["id"] in cpu:continue
     attempt[j["id"]]=attempt.get(j["id"],0)+1
     q=spawn([X/"scripts/env.sh","cvm","python","-B",X/"cvm_p9/cvm_coding.py",j["id"]],X/"logs"/(j["id"]+f"_attempt{attempt[j['id']]}.log"),tag=j["id"])
     cpu[j["id"]]=q;owners.append(q)
     print(now(),"CVM_CLAIM",j["id"],q["proc"].pid,flush=True)
   if time.monotonic()-stat>10:
    stat=time.monotonic()
    write(R/"cvm_supervisor_status.json",{"status":"RUNNING" if ready else "WAITING_FOR_IDLE","at":now(),"terminal":len(jobs)-len(pending),"pass":sum(load(path(j)).get("status")=="PASS" for j in jobs),"ready_replicas":len(ready),"cpu_active":{k:load(X/"artifacts/coding"/k/"progress.json") for k in cpu},"excluded_gpus":[0,6]})
   time.sleep(1 if cpu or ready else 5)
  write(R/"cvm_service_shutdown.json",{"status":"DONE","at":now()})
  rc=guard.wait(timeout=240);assert rc==0 and read(R/"cvm_coding_cleanup.json")["status"]=="PASS"
 except BaseException as e:
  failure=err(e);print(failure["traceback"],flush=True)
 finally:
  # Let CVM in-flight requests stop only on explicit stage error/stop. Normal
  # foreign GPU yield leaves these CPU processes alive to retry same turns.
  for q in list(cpu.values()):stop(q,2)
  if guard is not None and guard.poll() is None:
   write(R/"cvm_service_shutdown.json",{"status":"STOP","at":now()})
   cur=ident(guard.pid)
   if guard_id and cur and guard_id.key==cur.key:guard.terminate()
   try:guard.wait(timeout=150)
   except subprocess.TimeoutExpired:failure=failure or {"message":"guard still alive; no unsafe foreign kill"}
  if guard is not None:glog.close()
  if router:
   write(R/"qwen_router_shutdown.json",{"shutdown":True,"at":now()})
   try:router["proc"].wait(timeout=8)
   except subprocess.TimeoutExpired:pass
   stop(router,2)
  ids={}
  for q in owners:
   q["owner"].members()
   for i in q["owner"].known.values():ids[i.key]=i
  live=[{"pid":i.pid,"start":i.start,"uid":i.uid} for i in ids.values() if (v:=ident(i.pid)) and v.key==i.key]
  own=[{"pid":i.pid,"start":i.start,"uid":i.uid} for i in ids.values()]
  rec={"status":"PASS" if not live else "FAIL","at":now(),"stage":"cvm_cpu","leased":[],"own_identities":own,"all_own_processes_gone":not live,"live_owned":live,"foreign_processes_never_signaled":True,"final_smi":{},"note":"CPU-only router and P9 coding case processes, no own CUDA lease"}
  write(R/"cvm_cpu_cleanup.json",rec)
  # P9 router and each worker removes its own credentials. Stale private
  # endpoint files are removed only after all stage-owned services are gone.
  if load(R/"cvm_coding_cleanup.json").get("status")=="PASS":
   (X/"configs/qwen_endpoint.json").unlink(missing_ok=True)
   for f in epdir.glob("*.json"):f.unlink()
  n=sum(terminal(j) for j in jobs)
  z={"status":"PASS" if not failure and n==len(jobs) and rec["status"]=="PASS" and load(R/"cvm_coding_cleanup.json").get("status")=="PASS" else "PARTIAL","at":now(),"planned":len(jobs),"terminal":n,"delivered":sum(load(path(j)).get("status")=="PASS" for j in jobs),"error":failure,"wall_seconds":time.perf_counter()-start,"exact_frozen_p9":True}
  write(R/"cvm_supervisor_done.json",z);print("P18 CVM DONE",z["status"],z["terminal"],z["delivered"],flush=True)
 return int(z["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
