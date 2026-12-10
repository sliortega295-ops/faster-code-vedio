"""Transport-only parallel recovery of one terminally failed evaluation.
Use the original P3 evaluator function and saved successful per-request cache.
Hold our render-complete controller (not GPU workers/services) to avoid duplicate
evaluation follower starts until the targeted attempt has finished.
"""
from common import *
import evaluate_p3 as ev
import signal
R=X/"reports";jid="p45__full__qwen__phy_028";pid=int((X/"logs/controller.pid").read_text())
out=R/"evaluation_failures"/"tail_recovery.json"
def verify_controller():
 assert Path(f"/proc/{pid}/cwd").resolve()==X.resolve()
 cmd=Path(f"/proc/{pid}/cmdline").read_bytes()
 assert b"scripts/controller.py" in cmd
def onterm(s,f):raise KeyboardInterrupt("signal "+str(s))
signal.signal(signal.SIGTERM,onterm);signal.signal(signal.SIGHUP,onterm)
rec={"status":"STARTING","job":jid,"started_at":now(),"controller_pid":pid,"method":"unaltered evaluate_p3.eval_run, same cached per-question payloads; controller temporarily held only after all renders terminal; no duplicate follower"}
paused=False
try:
 verify_controller();assert read(R/"generation_done.json")["done"] is True
 assert read(R/"evaluation"/(jid+".json"))["status"]=="FAIL"
 assert ("evaluation "+jid+" FAIL") in (X/"logs/evaluation_1.log").read_text()
 os.kill(pid,signal.SIGSTOP);paused=True
 time.sleep(.5)
 assert not (X/"logs/evaluation_2.log").exists()
 assert read(R/"evaluation"/(jid+".json"))["status"]=="FAIL"
 rec["status"]="RUNNING";write(out,rec)
 j=next(j for j in read(X/"configs/render_jobs.json") if j["id"]==jid)
 run=read(R/"runs"/(jid+".json"));assert run["status"]=="PASS"
 receipt=ev.eval_run(j,run)
 rec["status"]=receipt["status"];rec["score"]=(receipt.get("result") or {}).get("score")
except BaseException as e:rec.update(status="FAIL",error=err(e))
finally:
 if paused:
  try:verify_controller();os.kill(pid,signal.SIGCONT);rec["controller_resumed"]=True
  except (OSError,AssertionError):rec["controller_resumed"]=False
 rec["finished_at"]=now();write(out,rec)
 print(json.dumps(rec,ensure_ascii=False,indent=2),flush=True)
