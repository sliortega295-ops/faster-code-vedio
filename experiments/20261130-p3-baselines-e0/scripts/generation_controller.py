from common import *
from gpu_helpers import snapshot,idle,ours,stop_child
import argparse,signal,fcntl
def main():
 lock=(X/"logs/generation.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 jobs=read(X/"configs/render_jobs.json");pdir=X/"reports/runs";pdir.mkdir(parents=True,exist_ok=True)
 def path(j):return pdir/(j["id"]+".json")
 def current(j):return read(path(j)) if path(j).exists() else {"status":"NOT_RUN"}
 def ready(j):
  if j["type"]=="pure":return True
  c=Path(j["coding_receipt"])
  if not c.is_file():return False
  r=read(c)
  return r["status"]=="PASS" and Path(r["proxy"]["path"]).is_file() and (X/"configs/ref_policy.json").is_file() and (X/"scripts/ref_worker.py").is_file()
 def rejected(j):
  if j["type"]=="pure":return False
  c=Path(j["coding_receipt"]);return c.is_file() and read(c)["status"] in ("FAIL","BLOCKED","NOT_RUN_FINAL")
 pending=[j for j in jobs if current(j)["status"]!="PASS" and not (current(j)["status"]=="SKIP" and rejected(j))];running={};failed=[];record={"status":"RUNNING","started_at":now(),"events":[],"preflight":snapshot()};out=X/"reports/generation_controller.json";start=time.perf_counter()
 def event(kind,**k):
  e={"at":now(),"event":kind,**k};record["events"].append(e);write(out,record);print(e,flush=True)
 def launch(j,g,pre):
  idx=g["index"];prev=[int(f.name.split(".attempt")[1].split(".")[0]) for f in pdir.glob(j["id"]+".attempt*.json")];n=max(prev+[0])+1;stem=j["id"]+f".attempt{n}"
  dest=Path(j["output"]);dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists():dest=dest.with_name(f"candidate-attempt{n}.mp4")
  worker=pdir/(stem+".worker.json");log=X/"logs"/(stem+".log");sample=X/"logs"/(stem+".gpu.jsonl");sub=pdir/(stem+".json")
  prog="pure_worker.py" if j["type"]=="pure" else "ref_worker.py"
  cmd=["bash",str(X/"scripts/p3_env.sh"),"cvm","python",str(X/"scripts"/prog),"--job",str(X/"configs/render_jobs"/(j["id"]+".json")),"--output",str(dest),"--receipt",str(worker)]
  env={**os.environ,"CUDA_VISIBLE_DEVICES":str(idx),"CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
  for k in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_ADDR","MASTER_PORT"):env.pop(k,None)
  r={**j,"attempt":n,"status":"RUNNING","gpu_id":idx,"gpu_uuid":g["uuid"],"preflight":pre,"started_at":now(),"command":cmd,"log":str(log),"gpu_samples":str(sample)}
  with log.open("w") as lf:p=subprocess.Popen(cmd,cwd=X,env=env,stdout=lf,stderr=subprocess.STDOUT,start_new_session=True)
  r["pid"]=p.pid;write(sub,r);write(path(j),r)
  running[idx]={"j":j,"r":r,"proc":p,"worker":worker,"sub":sub,"sample":sample.open("w"),"peak":0,"start":time.perf_counter(),"conflicts":[]}
  event("launch",job=j["id"],gpu=idx,pid=p.pid,attempt=n)
 def reap(idx,e):
  p=e["proc"];r=e["r"];r.update(returncode=p.wait(),finished_at=now(),process_wall_sec=time.perf_counter()-e["start"],peak_vram_mib=e["peak"],foreign_conflicts=e["conflicts"])
  e["sample"].close()
  if e["worker"].exists():r["worker"]=read(e["worker"])
  s=snapshot();remain=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"] and ours(v["pid"],p.pid)]
  if remain:
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   time.sleep(2);s=snapshot();remain=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"] and ours(v["pid"],p.pid)]
  r["own_remaining"]=remain;r["status"]="PASS" if r["returncode"]==0 and r.get("worker",{}).get("status")=="PASS" and not remain and not e["conflicts"] else "FAIL"
  write(e["sub"],r);write(path(e["j"]),r);del running[idx]
  event("finish",job=e["j"]["id"],gpu=idx,status=r["status"],wall=r["process_wall_sec"],peak_mib=r["peak_vram_mib"],error=r.get("worker",{}).get("error",{}).get("message"))
  if r["status"]!="PASS":
   if e["conflicts"] and not remain:pending.insert(0,e["j"])
   else:failed.append(e["j"]["id"])
 def on_signal(sig,frame):raise KeyboardInterrupt(sig)
 signal.signal(signal.SIGTERM,on_signal);signal.signal(signal.SIGHUP,on_signal)
 try:
  event("start",pending=len(pending),pure=sum(j["type"]=="pure" for j in pending))
  last=0
  while pending or running:
   pre=snapshot()
   for i,e in list(running.items()):
    apps=[a for a in pre["compute_apps"] if a["uuid"]==e["r"]["gpu_uuid"]];g=[g for g in pre["gpus"] if g["uuid"]==e["r"]["gpu_uuid"]]
    e["peak"]=max(e["peak"],max(v["used_mib"] for v in g));e["sample"].write(json.dumps({"at":pre["at"],"gpus":g,"apps":apps})+"\n");e["sample"].flush()
    if e["proc"].poll() is None:
     foreign=[a for a in apps if not ours(a["pid"],e["proc"].pid)]
     if foreign:e["conflicts"]=foreign;event("foreign_stop_own",job=e["j"]["id"],gpu=i,foreign=foreign);stop_child(e["proc"])
    if e["proc"].poll() is not None:reap(i,e)
   # A saved coding session may recover after an earlier technical SKIP; never lose its frozen job.
   known={j["id"] for j in pending}|{v["j"]["id"] for v in running.values()}
   for j in jobs:
    if j["id"] not in known and current(j)["status"]=="SKIP" and not rejected(j):pending.append(j)
   for j in list(pending):
    if rejected(j):
     pending.remove(j);write(path(j),{**j,"status":"SKIP","reason":"Coding baseline unavailable, no proxy to render","at":now()});event("skip",job=j["id"])
   while pending:
    j=next((j for j in pending if ready(j)),None)
    if j is None:break
    pre=snapshot();reserve=X/"configs/qwen_reservation.json";r=read(reserve) if reserve.exists() else {"active":False}
    blocked={r["gpu"]} if r.get("active") else set()
    # External CPU/Blender workers may reserve GPU through the same experiment ledger.
    for f in (X/"configs").glob("gpu_reservation_*.json"):
     q=read(f)
     if q.get("active"):blocked.add(q["gpu"])
    slots=[g for g in idle(pre) if g["index"] not in running and g["index"] not in blocked]
    if not slots:break
    pending.remove(j);launch(j,slots[0],pre);time.sleep(.3)
   if time.perf_counter()-last>60:
    print(now(),"progress pending",len(pending),"ready",sum(ready(j) for j in pending),"active",len(running),"pure_pass",sum(current(j)["status"]=="PASS" for j in jobs if j["type"]=="pure"),"ref_pass",sum(current(j)["status"]=="PASS" for j in jobs if j["type"]=="ref"),"failed",failed,flush=True);last=time.perf_counter()
   time.sleep(1.2)
  record["status"]="PASS" if all(current(j)["status"]=="PASS" for j in jobs) else "PARTIAL"
 except BaseException as e:record.update(status="FAIL",error=err(e));print(record["error"]["traceback"],flush=True)
 finally:
  for i,e in list(running.items()):stop_child(e["proc"]);reap(i,e)
  record.update(finished_at=now(),wall_seconds=time.perf_counter()-start,final_snapshot=snapshot(),status_by_job={j["id"]:current(j)["status"] for j in jobs})
  write(out,record);write(X/"reports/generation_done.json",{"done":True,"status":record["status"],"at":now()});print("generation controller",record["status"],flush=True)
 return int(record["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
