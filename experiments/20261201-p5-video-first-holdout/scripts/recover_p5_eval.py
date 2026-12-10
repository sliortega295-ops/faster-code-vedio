"""Retry only terminal evaluator transport/format failures; valid old results are never replaced."""
from p5_eval_common import *
import concurrent.futures,shutil
from vlm_follow import final
def main():
 jobs=[]
 for j in JOBS:
  if not terminal(j):continue
  r=read(run_path(j))
  if r.get("status")!="PASS" or r.get("reused_pure"):continue
  p=X/"reports/evaluation"/(j["id"]+".json")
  if p.exists() and read(p)["status"]=="PASS":continue
  jobs.append((j,r))
 print(now(),"recovery candidates",len(jobs),flush=True)
 def run(j,r):
  p=X/"reports/evaluation"/(j["id"]+".json")
  if p.exists():
   f=X/"reports/evaluation_failures"/(j["id"]+"_"+str(time.time_ns())+".json");f.parent.mkdir(exist_ok=True);p.replace(f)
  if j["difficulty"]!="Hard":
   a=X/"artifacts/p5_vlm/final"/j["id"]
   if a.exists():
    f=X/"artifacts/p5_vlm_failed_attempts"/(j["id"]+"_"+str(time.time_ns()));f.parent.mkdir(exist_ok=True);a.replace(f)
  try:return final(j,r)
  except Exception as e:
   z=dict(job=j["id"],status="FAIL",error=err(e),finished_at=now());write(p,z);return z
 with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
  fs=[ex.submit(run,j,r) for j,r in jobs]
  for f in concurrent.futures.as_completed(fs):
   z=f.result();print("RECOVERY",z["job"],z["status"],flush=True)
if __name__=="__main__":main()
