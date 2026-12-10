"""Run a two-video exact resident ref2va batch; preserve any completed output
on shared-GPU yield. Canonical receipts adapt P10 engine to frozen P6.5 evaluator."""
from common import *
import argparse,sys
def main():
 p=argparse.ArgumentParser();p.add_argument("--case",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 assert a.card in ALLOWED and os.environ["CUDA_VISIBLE_DEVICES"]==str(a.card)
 assert read(X/"reports/parity_acceptance.json")["status"]=="PASS"
 zz=read(X/"configs/part_b_cases"/(a.case+".json"))
 def adapt(q):
  j=q["job"];raw=load(q["raw_job"]["receipt"])
  if raw.get("status")!="PASS":return False
  v=raw["video"];assert v["path"]==j["output"] and sha(v["path"])==v["sha256"] and raw["workflow"]=="ref2va"
  assert [x["proxy_rows"] for x in raw["step_trace"]]==[18870]*5+[0]*15 and all(x["style_active"] for x in raw["step_trace"])
  if not Path(j["receipt"]).exists():write(j["receipt"],dict(id=j["id"],pilot=a.case,status="PASS",worker=raw))
  return True
 todo=[q for q in zz if not adapt(q)]
 if todo:
  folder=X/"artifacts/ref_queues"/a.worker_id;folder.mkdir(parents=True,exist_ok=False)
  write(folder/"batch_000001.json",[q["raw_job"] for q in todo]);(folder/"STOP").write_text(now())
  cp=subprocess.run([sys.executable,str(X/"scripts/resident_h3.py"),"--card",str(a.card),"--queue",str(folder),"--worker-id",a.worker_id])
  rc=cp.returncode
 else:rc=0
 ok=[q["job"]["id"] for q in zz if adapt(q)]
 z=dict(status="PASS" if len(ok)==2 else "FAIL",case=a.case,card=a.card,passed=ok,worker=a.worker_id,rc=rc,at=now());write(X/"reports/part_b"/(a.case+".json"),z)
 return 0 if len(ok)==2 else (75 if rc==75 else 1)
if __name__=="__main__":raise SystemExit(main())
