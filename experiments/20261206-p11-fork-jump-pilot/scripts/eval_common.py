from common import *
def eligible(stage):
 m=read(X/"configs/render_jobs.json")
 # If Part B stopped at exact parity, only score existing A. The decision is
 # explicit; missing B never silently omitted from final report.
 return [j for j in m if j["stage"]!="B" or (X/"configs/part_b_jobs.json").exists()]
def available(j):
 r=load(j["receipt"])
 if r.get("status")=="PASS":
  v=r["worker"]["video"];assert sha(v["path"])==v["sha256"];return r
 return None
def unavailable(j):
 if j["stage"]!="B":return not Path(j["receipt"]).exists() and (X/"reports/part_a_done.json").exists()
 q=load(X/"reports/part_b_eval_status.json");return q.get("finished",{}).get(j["pilot"],{}).get("status")=="FAIL"
def current(path,v):
 r=load(path)
 if r.get("status")=="PASS":
  assert r.get("video_sha256")==v["sha256"],(path,r.get("video_sha256"),v["sha256"]);return True
 if Path(path).exists():
  p=Path(path);dest=X/"reports/eval_attempts"/p.parent.name/(p.stem+"_"+str(time.time_ns())+".json");dest.parent.mkdir(parents=True,exist_ok=True);p.rename(dest)
 return False
