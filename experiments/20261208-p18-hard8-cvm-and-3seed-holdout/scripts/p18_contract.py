"""P18 fixed cohort, source bytes, historical evidence and generated queues."""
from common import *
def verify(gpu=False,history=True):
 f=X/"configs/p18_manifest.json";m=read(f);q=read(X/"reports/p18_freeze_verification.json")
 assert q["status"]=="PASS" and q["manifest_sha256"]==sha(f) and m["status"]=="FROZEN"
 assert len(m["hard"])==8 and len(m["holdout"])==12 and m["new_seeds"]==[1024,2027] and m["holdout_new_coding"]==0
 for n,h in m["source_copies_sha256"].items():assert sha(X/n)==h,n
 for z in m["model_stats"]:
  p=Path(z["path"]);assert p.stat().st_size==z["size"] and p.stat().st_mtime_ns==z["mtime_ns"],p
 if history:
  for n,v in m["history_files"].items():assert sha(n)==v["sha256"] and Path(n).stat().st_size==v["bytes"],n
 if gpu:
  a=read(X/"reports/cpu_preflight.json");c=read(X/"reports/p18_execution_contract.json")
  assert a["status"]==c["status"]=="PASS" and c["manifest_sha256"]==sha(f) and c["cpu_preflight_sha256"]==sha(X/"reports/cpu_preflight.json")
  for name,h in {**c["source_sha256"],**c["config_sha256"]}.items():assert sha(X/name)==h,name
  # Scientific decisions are immutable; later queues are hash-bound when
  # their upstream frozen inputs become available, before leasing workers.
  for n in ("render_matrix","eval_matrix"):
   p=X/"reports"/(n+".json")
   if p.exists():
    r=read(p);assert r["status"]=="PASS"
    for k,h in r["sha256"].items():assert sha(X/k)==h,k
  # P18 native and ref rows expected actual seed matched, no coding on holdout.
 return m
if __name__=="__main__":
 import sys
 m=verify(gpu="--gpu" in sys.argv);print("P18 contract PASS",len(m["hard"]),len(m["holdout"]),flush=True)
