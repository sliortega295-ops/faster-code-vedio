"""Local pull mirror. Only P10 configs (no endpoint secrets), reports, figures
and small operational logs. Never transfers model files or raw videos."""
import pathlib,subprocess,json,time,datetime,fcntl,os
L=pathlib.Path(__file__).resolve().parents[1]
R="experiments/20261206-p10-bandwidth-science/"
def run(*args):subprocess.run(list(args),check=True,timeout=180)
def pull():
 run("rsync","-a","--exclude=qwen_endpoint.json","--exclude=*.tmp","--exclude=*.partial","h200:"+R+"configs/",str(L/"configs")+"/")
 run("rsync","-a","--exclude=*.partial","h200:"+R+"reports/",str(L/"reports")+"/")
 run("rsync","-a","--exclude=*.partial","h200:"+R+"artifacts/figures/",str(L/"artifacts/figures")+"/")
 for n in ("phase_a_render.log","cpu_manipulation_audit.log","e1_tracker_source_sanity_v2.log","part1_controller.log","guard_events.jsonl","objective_cpu.log","report.log"):
  subprocess.run(["rsync","-a","--ignore-missing-args","h200:"+R+"logs/"+n,str(L/"logs")+"/"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
def main():
 lock=(L/"logs/pull_sync.lock").open("w");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 while True:
  try:
   pull();done=L/"reports/stage_done.json"
   if done.exists():
    # Pull twice after the terminal receipt, then validate final report bytes.
    time.sleep(2);pull();z=json.loads(done.read_text());p=L/"reports/p10_part1_report.md"
    import hashlib
    h=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
    receipt=dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),status="PASS" if h and h==z.get("report_sha256") else "PARTIAL",remote_done=z,local_report_sha256=h,part2_queued=False)
    q=L/"reports/local_sync.json";tmp=q.with_suffix(".partial");tmp.write_text(json.dumps(receipt,indent=2));tmp.replace(q)
    print("P10_LOCAL_SYNC_TERMINAL",receipt,flush=True);break
   print(datetime.datetime.now(datetime.timezone.utc).isoformat(),"P10_SYNC",flush=True)
  except Exception as e:print("SYNC_RETRY",repr(e),flush=True)
  time.sleep(120)
if __name__=="__main__":main()
