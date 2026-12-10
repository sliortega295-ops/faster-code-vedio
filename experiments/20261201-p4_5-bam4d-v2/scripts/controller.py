"""All P4 GPU launches are single-card, checked idle; dynamically fill free slots."""
from common import *
from gpu_helpers import snapshot,idle,ours,stop_child
import signal,fcntl,math
J=read(X/"configs/render_jobs.json");C=read(X/"configs/coding_jobs.json")
R=X/"reports";runs=R/"runs";runs.mkdir(parents=True,exist_ok=True)
def receipt(j):return runs/(j["id"]+".json")
def state(j):return read(receipt(j)) if receipt(j).exists() else {"status":"NOT_RUN"}
def cstate(c):
 p=R/"coding"/(c["id"]+".json");return read(p) if p.exists() else {"status":"NOT_RUN"}
def evstate(j):
 p=R/"evaluation"/(j["id"]+".json");return read(p) if p.exists() else {"status":"NOT_RUN"}
def job_cstate(j):
 p=Path(j["coding_receipt"]);return read(p) if p.exists() else {"status":"NOT_RUN"}
def main():
 lock=(X/"logs/controller.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 record={"status":"RUNNING","started_at":now(),"events":[],"preflight":snapshot()}
 out=R/"controller.json";services={};running={};evalproc=None;router=None;eval_restarts=0;service_id=0
 pending=[j for j in J if state(j)["status"] not in ("PASS","FAIL","SKIP")]
 failed=[];last=0;gdone=False;start=time.perf_counter()
 def event(kind,**kw):
  q={"at":now(),"event":kind,**kw};record["events"].append(q);write(out,record);print(q,flush=True)
 def spawn(cmd,log,env=None):
  with (X/"logs"/log).open("w") as f:return subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=X,env=env,start_new_session=True)
 def start_service(g):
  nonlocal service_id
  service_id+=1;name=f"qwen_{service_id:02d}"
  p=spawn(["python3",str(X/"scripts/qwen_service.py"),"--gpu",str(g["index"]),"--name",name],name+".supervisor.log")
  services[g["index"]]={"name":name,"p":p,"uuid":g["uuid"]}
  event("qwen_launch",name=name,gpu=g["index"],pid=p.pid)
 def start_eval():
  nonlocal evalproc,eval_restarts
  eval_restarts+=1
  evalproc=spawn(["bash",str(X/"scripts/p4_env.sh"),"qwen","python",str(X/"scripts/evaluate_p3.py"),"--follow","--workers","20"],f"evaluation_{eval_restarts}.log")
  event("evaluator_launch",attempt=eval_restarts,pid=evalproc.pid)
 def launch(j,g,pre):
  n=max([int(f.name.split(".attempt")[1].split(".")[0]) for f in runs.glob(j["id"]+".attempt*.json")]+[0])+1
  stem=j["id"]+f".attempt{n}";dest=Path(j["output"]);dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():dest=dest.with_name(f"candidate-attempt{n}.mp4")
  wr=runs/(stem+".worker.json");sub=runs/(stem+".json")
  prog="ref_worker.py" if j["type"]=="ref" else "eden_worker.py";envname="cvm" if j["type"]=="ref" else "edenlive"
  cmd=["bash",str(X/"scripts/p4_env.sh"),envname,"python",str(X/"scripts"/prog),"--job",str(X/"configs/render_jobs"/(j["id"]+".json")),"--output",str(dest),"--receipt",str(wr)]
  env={**os.environ,"CUDA_VISIBLE_DEVICES":str(g["index"]),"CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
  for k in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_ADDR","MASTER_PORT"):env.pop(k,None)
  p=spawn(cmd,stem+".log",env)
  q={**j,"status":"RUNNING","attempt":n,"gpu_id":g["index"],"gpu_uuid":g["uuid"],"preflight":pre,"started_at":now(),"pid":p.pid,"command":cmd}
  write(sub,q);write(receipt(j),q)
  running[g["index"]]={"p":p,"j":j,"r":q,"worker":wr,"sub":sub,"start":time.perf_counter(),"peak":0,"foreign":[],"sample":(X/"logs"/(stem+".gpu.jsonl")).open("w")}
  event("render_launch",id=j["id"],gpu=g["index"],pid=p.pid)
 def reap(g,a):
  p=a["p"];r=a["r"];r.update(returncode=p.wait(),finished_at=now(),process_wall_sec=time.perf_counter()-a["start"],peak_vram_mib=a["peak"],foreign_conflicts=a["foreign"])
  a["sample"].close()
  if a["worker"].exists():r["worker"]=read(a["worker"])
  snap=snapshot();remain=[x for x in snap["compute_apps"] if x["uuid"]==r["gpu_uuid"] and ours(x["pid"],p.pid)]
  if remain:
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   time.sleep(2);snap=snapshot();remain=[x for x in snap["compute_apps"] if x["uuid"]==r["gpu_uuid"] and ours(x["pid"],p.pid)]
  r["own_remaining"]=remain;r["status"]="PASS" if r["returncode"]==0 and r.get("worker",{}).get("status")=="PASS" and not remain and not a["foreign"] else "FAIL"
  write(a["sub"],r);write(receipt(a["j"]),r);del running[g]
  event("render_finish",id=a["j"]["id"],status=r["status"],gpu=g,wall=r["process_wall_sec"],peak=a["peak"],error=(r.get("worker",{}).get("error") or {}).get("message"))
  if r["status"]!="PASS":
   if a["foreign"] and not remain:pending.insert(0,a["j"])
   else:failed.append(a["j"]["id"])
 def shut_services():
  for a in services.values():write(R/"qwen_shutdown"/(a["name"]+".json"),{"shutdown":True,"at":now()})
  deadline=time.monotonic()+120
  while services and time.monotonic()<deadline:
   for g,a in list(services.items()):
    if a["p"].poll() is not None:del services[g]
   if services:time.sleep(1)
  for g,a in list(services.items()):stop_child(a["p"]);del services[g]
 def sig(s,f):raise KeyboardInterrupt(s)
 signal.signal(signal.SIGTERM,sig);signal.signal(signal.SIGHUP,sig)
 try:
  router=spawn(["python3",str(X/"scripts/qwen_router.py")],"qwen_router.log")
  event("router_launch",pid=router.pid)
  while not (X/"configs/qwen_endpoint.json").exists():
   assert router.poll() is None;time.sleep(.2)
  start_eval()
  while True:
   if router.poll() is not None:raise RuntimeError("Qwen router exited")
   pre=snapshot()
   for i,a in list(running.items()):
    apps=[x for x in pre["compute_apps"] if x["uuid"]==a["r"]["gpu_uuid"]]
    g=next(x for x in pre["gpus"] if x["index"]==i);a["peak"]=max(a["peak"],g["used_mib"])
    a["sample"].write(json.dumps({"at":pre["at"],"gpu":g,"apps":apps})+"\n");a["sample"].flush()
    if a["p"].poll() is None:
     foreign=[x for x in apps if not ours(x["pid"],a["p"].pid)]
     if foreign:a["foreign"]=foreign;event("foreign_stop_own",id=a["j"]["id"],gpu=i);stop_child(a["p"])
    if a["p"].poll() is not None:reap(i,a)
   for i,a in list(services.items()):
    if a["p"].poll() is not None:
     event("qwen_exit",name=a["name"],gpu=i,returncode=a["p"].returncode);del services[i]
   for j in list(pending):
    c=job_cstate(j)
    if c["status"] in ("FAIL","BLOCKED"):
     pending.remove(j);write(receipt(j),{**j,"status":"SKIP","at":now(),"reason":"No executable IR/proxy delivered","coding_status":c["status"]});event("render_skip",id=j["id"])
   coding_done=all(cstate(c)["status"] in ("PASS","FAIL","BLOCKED") for c in C)
   # Base replicas serve concurrent coding and evaluation. Render every remaining idle card when ready.
   available=lambda s:[g for g in idle(s) if g["index"] not in running and g["index"] not in services]
   ev_backlog=sum(state(j)["status"]=="PASS" and evstate(j)["status"]!="PASS" for j in J)
   goal=3
   # After all future render jobs have been assigned, unused GPU slots are useful to the same frozen evaluator.
   if coding_done and not pending:goal=max(3,min(7,math.ceil((ev_backlog+len(running))/2)))
   # Reserve three local Qwen replicas initially, but only start on genuinely idle cards.
   while len(services)<goal:
    slots=available(snapshot())
    if not slots:break
    start_service(slots[0]);time.sleep(.25)
   while True:
    j=next((j for j in pending if job_cstate(j)["status"]=="PASS"),None)
    if j is None:break
    nowpre=snapshot();slots=available(nowpre)
    if not slots:break
    pending.remove(j);launch(j,slots[0],nowpre);time.sleep(.25)
   if coding_done and not pending and not running and not gdone:
    gdone=True;write(R/"generation_done.json",{"done":True,"status":"PASS" if all(state(j)["status"]=="PASS" for j in J) else "PARTIAL","at":now()});event("generation_done")
   if evalproc.poll() is not None:
    missing=[j for j in J if state(j)["status"]=="PASS" and evstate(j)["status"]!="PASS"]
    if gdone and not missing:break
    if eval_restarts<3:
     event("evaluator_recovery",missing=len(missing),returncode=evalproc.returncode);start_eval()
    elif gdone:break
    else:raise RuntimeError("Evaluator stopped unexpectedly before generation terminal")
   if time.perf_counter()-last>45:
    summary={"coding":{s:sum(cstate(c)["status"]==s for c in C) for s in ("PASS","FAIL","RUNNING","NOT_RUN")},
      "render":{s:sum(state(j)["status"]==s for j in J) for s in ("PASS","FAIL","SKIP","RUNNING","NOT_RUN")},
      "evaluation_pass":sum(evstate(j)["status"]=="PASS" for j in J),"qwen":{i:a["name"] for i,a in services.items()}}
    record["progress"]=summary;write(out,record);print(now(),summary,flush=True);last=time.perf_counter()
   time.sleep(1.5)
  record["status"]="PASS" if all(state(j)["status"]=="PASS" and evstate(j)["status"]=="PASS" for j in J) else "PARTIAL"
 except BaseException as e:record.update(status="FAIL",error=err(e));print(record["error"]["traceback"],flush=True)
 finally:
  for g,a in list(running.items()):stop_child(a["p"]);reap(g,a)
  if evalproc and evalproc.poll() is None:stop_child(evalproc)
  # Stop only owned model processes after coding/render/evaluation have ended, or on controller failure.
  if router:
   write(R/"qwen_router_shutdown.json",{"shutdown":True,"at":now()})
   try:router.wait(timeout=20)
   except subprocess.TimeoutExpired:stop_child(router)
  shut_services()
  record.update(finished_at=now(),wall_seconds=time.perf_counter()-start,final_snapshot=snapshot(),eval_attempts=eval_restarts)
  write(out,record);print("controller terminal",record["status"],flush=True)
 return int(record["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
