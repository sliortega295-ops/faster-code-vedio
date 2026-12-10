"""Terminal P5 coordinator: evaluate remaining valid videos, shut down ONLY P5 services, seal evidence."""
from common import *
from gpu_helpers import snapshot,idle,ours,stop_child
import argparse,collections,signal
J=read(X/"configs/render_jobs.json");R=X/"reports"
def read_if(p):
 try:return read(p)
 except (OSError,ValueError):return {}
def valid_physical_pending(kind):
 out=[]
 for j in J:
  if kind=="objective" and j["difficulty"]!="Medium":continue
  z=read_if(Path(j["receipt"]))
  if z.get("status")!="PASS" or z.get("reused_pure"):continue
  p=R/("objective" if kind=="objective" else "evaluation")/(j["id"]+".json")
  if read_if(p).get("status")!="PASS":out.append(j["id"])
 return out
def alive(pidfile):
 try:
  p=int(Path(pidfile).read_text());return Path(f"/proc/{p}/stat").read_text().split(") ",1)[1][0]!="Z"
 except Exception:return False
def main():
 while not (R/"generation_done.json").exists():time.sleep(20)
 print(now(),"generation terminal; remaining eval",len(valid_physical_pending("vlm")),flush=True)
 # Allow the existing objective worker to finish; keep its reserved card out of extra Qwen startup.
 deadline=time.monotonic()+600
 while alive(X/"logs/objective_supervisor.pid") and time.monotonic()<deadline:time.sleep(5)
 if not alive(X/"logs/objective_supervisor.pid"):
  write(X/"configs/gpu_reservation_objective.json",dict(active=False,gpu=2,at=now()))
 pending_o=valid_physical_pending("objective")
 # Objective reruns only technical failures. It must not change the gate decision already consumed.
 if pending_o:
  print(now(),"objective missing",pending_o,flush=True)
  # Parent work handles any compatibility correction, rather than silently substituting scores.
 pending=valid_physical_pending("vlm");extras=[]
 if len(pending)>=4:
  cards=[g["index"] for g in idle(snapshot()) if g["index"]!=2 or not pending_o]
  for c in cards[:min(4,len(pending)//3+1)]:
   n=f"qwen_p5_extra_{c}"
   cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/qwen_service.py","--gpu",str(c),"--name",n]
   with (X/"logs"/(n+".supervisor.log")).open("w") as f:p=subprocess.Popen(cmd,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
   (X/"logs"/(n+".pid")).write_text(str(p.pid));extras.append(n)
   print(now(),"extra evaluator",c,flush=True)
  time.sleep(30)
 # With all previous Qwen replicas drained for generation, reacquire only a genuinely idle GPU.
 while valid_physical_pending("vlm") and not list((X/"configs/qwen_endpoints").glob("*.json")):
  active_res=[read_if(p) for p in (X/"configs").glob("gpu_reservation_qwen_*.json") if read_if(p).get("active")]
  if active_res:
   time.sleep(10);continue
  ores=read_if(X/"configs/gpu_reservation_objective.json")
  cards=[g["index"] for g in idle(snapshot()) if not (ores.get("active") and ores.get("gpu")==g["index"])]
  if cards:
   c=cards[0];n=f"qwen_p5_resume_{c}_{int(time.time())}"
   cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/qwen_service.py","--gpu",str(c),"--name",n]
   with (X/"logs"/(n+".supervisor.log")).open("w") as f:p=subprocess.Popen(cmd,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
   (X/"logs"/(n+".pid")).write_text(str(p.pid));extras.append(n);print(now(),"resume evaluator on idle GPU",c,flush=True)
  time.sleep(10)
 while not (R/"vlm_done.json").exists():
  if not alive(X/"logs/vlm_follow.pid"):
   print("VLM follower exited before terminal marker; recovery will reuse existing valid scores",flush=True);break
  time.sleep(10)
 for passno in (1,2,3):
  pending=valid_physical_pending("vlm")
  if not pending:break
  print(now(),"evaluation recovery pass",passno,len(pending),flush=True)
  with (X/"logs"/f"eval_recovery_{passno}.log").open("w") as f:subprocess.run(["bash","scripts/p4_env.sh","cvm","python","scripts/recover_p5_eval.py"],cwd=X,stdout=f,stderr=subprocess.STDOUT,check=False)
 # Do not leave GPUs resident after the experiment's terminal evaluations.
 for p in (X/"configs").glob("gpu_reservation_qwen_*.json"):
  v=read_if(p)
  if v.get("active"):
   n=p.stem[len("gpu_reservation_"):]
   write(R/"qwen_shutdown"/(n+".json"),dict(shutdown=True,at=now()))
 deadline=time.monotonic()+240
 while any(read_if(p).get("active") for p in (X/"configs").glob("gpu_reservation_qwen_*.json")) and time.monotonic()<deadline:time.sleep(3)
 write(R/"qwen_router_shutdown.json",dict(shutdown=True,at=now()))
 for _ in range(30):
  if not (X/"configs/qwen_endpoint.json").exists():break
  time.sleep(2)
 # Once Qwen is stopped, give the detector/tracker pending jobs priority on any newly idle card.
 while valid_physical_pending("objective") and not (R/"objective_watch_done.json").exists():
  time.sleep(10)
 subprocess.run(["python3","scripts/finalize_p5.py"],cwd=X,check=False)
 subprocess.run(["python3","scripts/build_p5_report.py","--final","--figures"],cwd=X,check=False)
 write(R/"finish_supervisor.json",dict(status="PASS" if not valid_physical_pending("vlm") and not valid_physical_pending("objective") else "PARTIAL",at=now(),missing_vlm=valid_physical_pending("vlm"),missing_objective=valid_physical_pending("objective"),extra_replicas=extras))
if __name__=="__main__":main()
