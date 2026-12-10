from pathlib import Path
import subprocess,time,json,datetime,hashlib,fcntl
L=Path(__file__).resolve().parents[1];R="experiments/20261206-p11-fork-jump-pilot/"
def pull():
 for d in ("configs","reports","artifacts/figures"):
  subprocess.run(["rsync","-a","--exclude=qwen_endpoint.json","--exclude=qwen_endpoints/","--exclude=*.tmp","--exclude=*.partial","h200:"+R+d+"/",str(L/d)+"/"],check=True,timeout=180)
 for n in ("part_a_controller.log","part_a_guard.jsonl","after_a.log","part_b_eval_guard.jsonl"):
  subprocess.run(["rsync","-a","--ignore-missing-args","h200:"+R+"logs/"+n,str(L/"logs")+"/"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
def main():
 f=(L/"logs/sync.lock").open("w");fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 while True:
  try:
   pull();p=L/"reports/stage_done.json"
   if p.exists():
    time.sleep(1);pull();z=json.loads(p.read_text());q=L/"reports/p11_fork_jump_report.md";h=hashlib.sha256(q.read_bytes()).hexdigest()
    out=dict(status="PASS" if h==z["report_sha256"] else "FAIL",at=datetime.datetime.now(datetime.timezone.utc).isoformat(),remote=z,local_sha256=h)
    (L/"reports/local_sync.json").write_text(json.dumps(out,indent=2));print("P11 SYNC TERMINAL",out,flush=True);break
   print("P11 SYNC",datetime.datetime.now(datetime.timezone.utc).isoformat(),flush=True)
  except Exception as e:print("SYNC RETRY",repr(e),flush=True)
  time.sleep(60)
if __name__=="__main__":main()
