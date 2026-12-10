"""SHA-bound frozen source/input admission; all large model bytes are
verified in the initial and final CPU phases, stat-checked on each lease."""
from common import *
def verify(gpu=False,history=True,full_models=False):
 p=X/"configs/p19_manifest.json";m=read(p);z=read(X/"reports/p19_freeze_verification.json")
 assert m["status"]=="FROZEN" and z["status"]=="PASS" and z["manifest_sha256"]==sha(p)
 assert m["zero_new_coding"] and m["seed"]==42 and len(m["holdout"])==len(m["ablation"])==12 and m["planned"]["total"]==114
 for n,h in m["source_copies_sha256"].items():assert sha(X/n)==h,n
 for n,q in m["model_files"].items():
  f=Path(n);s=f.stat();assert s.st_size==q["bytes"] and s.st_mtime_ns==q["mtime_ns"],n
  if full_models:assert sha(f)==q["sha256"],n
 if history:
  for n,q in m["history_files"].items():
   f=Path(n);assert f.stat().st_size==q["bytes"] and sha(f)==q["sha256"],n
 if gpu:
  e=read(X/"reports/p19_execution_contract.json");a=read(X/"reports/cpu_preflight.json")
  assert e["status"]==a["status"]=="PASS" and e["manifest_sha256"]==sha(p) and e["cpu_preflight_sha256"]==sha(X/"reports/cpu_preflight.json")
  for n,h in e["sha256"].items():assert sha(X/n)==h,n
  for n in ("smoke","eval"):
   q=X/"reports"/("p19_smoke_test.json" if n=="smoke" else "eval_matrix.json")
   if q.exists():
    a1=read(q);assert a1["status"]=="PASS"
    for f,h in a1.get("sha256",{}).items():assert sha(X/f)==h,f
 return m
if __name__=="__main__":
 import sys
 m=verify(gpu="--gpu" in sys.argv,full_models="--full-models" in sys.argv);print("P19 CONTRACT PASS",len(m["history_files"]),len(m["model_files"]),flush=True)
