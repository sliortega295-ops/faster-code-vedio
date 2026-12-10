"""Resident exact P8 ref engine, group queue preserves completed receipts on yield."""
from common import *
import argparse,sys
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 assert a.card in ALLOWED and os.environ["CUDA_VISIBLE_DEVICES"]==str(a.card)
 assert read(X/"reports/phase2_admission.json")["status"]=="PASS"
 jobs=read(a.group)
 def valid(j):
  z=load(j["receipt"])
  if z.get("status")!="PASS":return False
  w=z["worker"];assert w["video"]["path"]==j["output"] and sha(w["video"]["path"])==w["video"]["sha256"]
  assert [s["proxy_rows"] for s in w["step_trace"]]==[18870]*5+[0]*15
  assert all(s["style_active"] for s in w["step_trace"]) and w["reference_policy"]=={"base":["image"],"full":["image","video"]}
  return True
 todo=[j for j in jobs if not valid(j)];ret=0
 if todo:
  q=X/"artifacts/ref_queues"/a.worker_id;q.mkdir(parents=True,exist_ok=False);write(q/"batch_000001.json",todo);(q/"STOP").write_text(now())
  ret=subprocess.run([sys.executable,str(X/"scripts/p15_ref_engine.py"),"--mode","ref","--card",str(a.card),"--queue",str(q),"--worker-id",a.worker_id]).returncode
 ok=[j["id"] for j in jobs if valid(j)];z={"status":"PASS" if len(ok)==len(jobs) else "FAIL","group":str(a.group),"passed":ok,"card":a.card,"worker":a.worker_id,"child_rc":ret,"at":now()};write(X/"reports/ref_groups"/(Path(a.group).stem+".json"),z)
 return 0 if len(ok)==len(jobs) else 75 if ret==75 else 1
if __name__=="__main__":raise SystemExit(main())
