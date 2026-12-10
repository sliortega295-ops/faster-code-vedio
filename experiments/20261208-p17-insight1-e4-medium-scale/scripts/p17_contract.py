"""Read-only P17 admission; fail closed if any frozen input/CPU audit changes."""
from common import *
def verify(gpu=False,history=True):
 mfile=X/"configs/p17_scenes_manifest.json";m=read(mfile);q=read(X/"reports/input_freeze.json")
 assert m["status"]=="FROZEN" and len(m["rows"])==12 and m["planned"]==84 and q["status"]=="PASS" and sha(mfile)==q["manifest_sha256"]
 assert sha(X/"configs/p17_sampling_contract.json")==m["sampling_contract_sha256"]
 assert [x["id"] for x in m["rows"]]==q["selected_ids"]
 for n,h in m["stage_input_copies_sha256"].items():assert sha(X/n)==h,n
 for z in m["model_stats"]:
  p=Path(z["path"]); assert p.stat().st_size==z["size"] and p.stat().st_mtime_ns==z["mtime_ns"],p
 if history:
  for n,z in m["history_files"].items():assert sha(n)==z["sha256"] and Path(n).stat().st_size==z["bytes"],n
 if gpu:
  a=read(X/"reports/cpu_manipulation_audit.json");r=read(X/"reports/p17_execution_contract.json")
  assert a["status"]==r["status"]=="PASS" and a["planned_proxies"]==a["verified_proxies"]==84 and a["all_7_per_scene_pose_id_geometry_equal"]
  assert r["scenes_manifest_sha256"]==sha(mfile) and r["cpu_audit_sha256"]==sha(X/"reports/cpu_manipulation_audit.json")
  for n,h in r["source_sha256"].items():assert sha(X/n)==h,n
  for n,h in r["config_sha256"].items():assert sha(X/n)==h,n
  for n,h in r["proxy_receipts_sha256"].items():assert sha(X/n)==h,n
  assert sha(X/"reports/p17_cpu_preflight.json")==r["cpu_preflight_sha256"] and sha(X/"reports/cpu_visual_qa.json")==r["cpu_visual_qa_sha256"]
  for x in a["rows"]:
   for n,v in x["receipts"].items():assert sha(v["path"])==v["sha256"];z=read(v["path"]);assert sha(z["video"]["path"])==z["video"]["sha256"]
  if (X/"reports/eval_matrix.json").exists():
   e=read(X/"reports/eval_matrix.json");assert sha(X/"configs/eval_queue.json")==e["eval_queue_sha256"]
   for n,h in e["eval_config_sha256"].items():assert sha(X/n)==h,n
 return m
if __name__=="__main__":
 import sys
 m=verify(gpu="--gpu" in sys.argv);print("P17 contract PASS",len(m["rows"]),m["planned"])
