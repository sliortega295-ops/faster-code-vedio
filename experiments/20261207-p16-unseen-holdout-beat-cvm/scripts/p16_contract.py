"""Immutable source, cohort, model and evaluation admission (CPU only)."""
from common import *
P15=X.parent/"20261207-p15-v42-beat-cvm";P9=X.parent/"20261204-p9-cvm-medium12-cost";P13=X.parent/"20261207-p13-insight3-medium-scale";P5=X.parent/"20261201-p5-video-first-holdout"
def verify(gpu=False,history=False):
 a=read(X/"reports/v42_freeze_verification.json");assert a["status"]=="PASS" and a["before_any_holdout_pool_read"]
 s=read(X/"reports/holdout12_sampling_receipt.json");assert s["status"]=="PASS" and s["parseability_pass"]==12 and not any(s["overlap"].values())
 assert sha(X/"configs/holdout12_manifest.json")==s["manifest_sha256"]
 assert sha(X/"reports/holdout12_exclusion_index.json")==s["historical_inventory_sha256"]
 m=read(X/"configs/holdout12_manifest.json");assert m["source_freeze_sha256"]==sha(X/"reports/v42_freeze_verification.json")
 assert m["sampling_contract_sha256"]==sha(X/"configs/holdout_sampling_contract.json") and m["prior_exclusion_sha256"]==s["historical_inventory_sha256"]
 assert len(m["rows"])==12 and [r["id"] for r in m["rows"]]==s["selected_ids"]
 for r in m["rows"]:
  assert sha(r["prompt_path"])==r["prompt_sha256"] and sha(r["entry_path"])==r["entry_sha256"]
 for k,z in a["v42_sources"].items():assert sha(z["copy"])==z["sha256"],k
 for k,z in a["p9_sources"].items():assert sha(z["copy"])==z["sha256"],k
 for k in ("restricted_exec.py","cvm_render_guard.py","p3_env.sh","p4_env.sh"):assert sha(X/"scripts"/k)==a["p9_sources"][k]["sha256"],k
 p=read(X/"reports/p16_protocol_sources.json");assert p["status"]=="PASS" and all(p["p13_helper_ast_comparisons"].values())
 for z in list(p["sources"].values())+list(p["reference_sources"].values()):assert sha(z["path"])==z["sha256"],z["path"]
 # Historical P15 records pin exactly the current Qwen/H3 weight file stats.
 mod=read(P15/"configs/p15_manifest.json")
 changed=[z["path"] for z in mod["model_stats"] if not Path(z["path"]).exists() or Path(z["path"]).stat().st_size!=z["size"] or Path(z["path"]).stat().st_mtime_ns!=z["mtime_ns"]]
 assert not changed,changed[:5]
 if gpu:
  q=read(X/"reports/cpu_preflight.json");assert q["status"]=="PASS"
  assert q["manifest_sha256"]==s["manifest_sha256"] and q["source_freeze_sha256"]==sha(X/"reports/v42_freeze_verification.json")
  assert sha(X/"reports/p16_execution_contract.json")==q["exec_contract_sha256"]
  q=read(X/"reports/p16_execution_contract.json");assert q["status"]=="PASS"
  for n,h in q["adapter_sha256"].items():assert sha(X/n)==h,n
  for n,h in q["immutable_queue_sha256"].items():assert sha(X/n)==h,n
 if history:
  h=read(X/"reports/holdout12_exclusion_index.json")["source_files"]
  bad=[p for p,z in h.items() if not Path(p).exists() or sha(p)!=z["sha256"]];assert not bad,bad[:8]
  src=[z for x in (a["v42_sources"],a["p9_sources"]) for z in x.values()]
  src += list(p["sources"].values())+list(p["reference_sources"].values())
  bad=[z["source"] for z in src if sha(z["source"])!=z["sha256"]];assert not bad,bad[:8]
  for q,h_ in a["p9_upstream_source_hashes_verified"].items():assert sha(q)==h_,q
  for r in m["rows"]:assert sha(r["source_file"])==r["source_sha256"] and sha(r["metadata_file"])==r["metadata_sha256"]
  return {"status":"PASS","historical_input_files":len(h),"frozen_source_copies":len(src),"holdout_manifest_sha256":s["manifest_sha256"],"history_unchanged":True}
 return m
if __name__=="__main__":print("P16 contracts verified",len(verify()["rows"]),flush=True)
