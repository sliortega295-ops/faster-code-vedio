from common import *
from p14_transport import interrupted_result
import shutil,collections
def main():
 a=read(X/"reports/phase1_v41_cleanup.json");assert a["status"]=="PASS" and a["all_own_processes_gone"]
 assert interrupted_result({"error":"ModelError: model finish=abort empty=False"}) and not interrupted_result({"error":"model finish=length"})
 old=X/"artifacts/coding/v4.1";arc=X/"artifacts/coding/v4.1_transport_recovery";rows=[]
 for case in sorted(old.iterdir()):
  if not case.is_dir():continue
  affected=[]
  for f in sorted((case/"candidates").glob("sample_*/candidate.json")):
   z=read(f)
   abort=interrupted_result(z) or any(interrupted_result(read(Path(q["source"])/"result.json")) for q in z.get("reused_initial_requests",[]) if (Path(q["source"])/"result.json").exists())
   if abort:
    dst=arc/case.name/"candidates"/f.parent.name;dst.mkdir(parents=True,exist_ok=True);f.rename(dst/f.name)
    for p in f.parent.glob("*_reused.json"):
     q=read(p)
     if interrupted_result(read(Path(q["source"])/"result.json")):p.rename(dst/p.name)
    affected.append(f.parent.name)
  if affected:
   base=arc/case.name;base.mkdir(parents=True,exist_ok=True)
   for name in ("symbolic","semantic","coding_complete.json","blind","final_render","final_inventory.json","final_plan.json","render_prompt.txt"):
    p=case/name
    if p.exists():p.rename(base/name)
   cp=X/"reports/coding/v4.1"/(case.name+".json")
   if cp.exists():cp.rename(base/"aborted_case_receipt.json")
   rows.append({"task":case.name,"interrupted_candidates":affected})
 z={"status":"PASS","at":now(),"affected_cases":rows,"interrupted_candidates":sum(len(r["interrupted_candidates"]) for r in rows),"valid_committed_candidates_retained":len(list(old.rglob("candidate.json"))),"reason":"vLLM HTTP 200 finish_reason=abort is a transport interruption, not a completed sample. Exact unchanged request is resumed. Retain all abort receipts and all successful candidates. No model prompt/seed/rank/quality change.","abort_receipts_v40":sum(interrupted_result(read(p)) for p in (X/"artifacts/coding/v4.0").rglob("model_receipt.json")),"previous_cleanup":"PASS"}
 rd=X/"reports/transport_recovery";rd.mkdir(exist_ok=True);write(rd/"audit.json",z);(X/"reports/STOP").rename(rd/"STOP")
 print("TRANSPORT RESUME",z["interrupted_candidates"],"valid retained",z["valid_committed_candidates_retained"],flush=True)
if __name__=="__main__":main()
