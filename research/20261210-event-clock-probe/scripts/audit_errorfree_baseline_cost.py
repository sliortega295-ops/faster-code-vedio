#!/usr/bin/env python3
"""Read-only descriptive sensitivity: final CVM coding receipts without model errors.

This is NOT a corrected or randomized CVM baseline. Conditioning on delivery
and final receipt errors is a posthoc subset and can introduce selection bias.
Does not infer what a repaired context-admission policy would deliver.
"""
from pathlib import Path
import argparse,json,hashlib,csv
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=ROOT.parents[1]/"experiments");p.add_argument("--out",type=Path,default=ROOT/"reports/errorfree_baseline_cost.json");a=p.parse_args();base=a.root
 source=base/"20261208-p18-hard8-cvm-and-3seed-holdout/reports/p18_summary.json";r=read(source);assert r["status"]=="PASS"
 rows=[]
 for x in r["master_rows"]:
  s="20261208-p18-hard8-cvm-and-3seed-holdout" if x["difficulty"]=="Hard" else ("20261207-p16-unseen-holdout-beat-cvm" if x["cohort"]!="Dev" else "20261204-p9-cvm-medium12-cost")
  cv,b=x["methods"]["cvm"],x["methods"]["bam"]
  if s.startswith("20261204-p9"):
   f=base/s/"reports/p9_per_call_usage.csv"
   with f.open() as h:cs=[q for q in csv.DictReader(h) if q["pilot"]==x["task"]]
   assert cs
   errors=sum(q["status"]!="PASS" for q in cs);calls=len(cs)
   usage=sum(q["input_tokens"]!="" and q["output_tokens"]!="" for q in cs)
   raw=sum(int(q["input_tokens"] or 0)+int(q["output_tokens"] or 0) for q in cs)
   status=cv["coding_status"];ph=sha(f);basis="P9 exported per-call receipts"
  else:
   paths=list((base/s/"reports/coding").glob(f'*__cvm__qwen__{x["task"]}.json'))
   assert len(paths)==1,(s,x["task"])
   c=read(paths[0]);mc=c["model_cost"];errors=mc["model_error_calls"];calls=mc["attempted_model_calls"];usage=mc["usage_reported_calls"]
   raw=mc["tokens"]["input_tokens_known_sum"]+mc["tokens"]["output_tokens_known_sum"]
   status=c["status"];ph=sha(paths[0]);basis="final coding receipt"
  rows.append(dict(task=x["task"],cohort=x["cohort"],difficulty=x["difficulty"],status=status,final_receipt_errors=errors,final_receipt_calls=calls,final_receipt_usage=usage,cvm_tokens=cv["coding_tokens"],bam_tokens=b["coding_tokens"],
   cvm_service=cv["service_sum_s"],bam_service=b["service_sum_s"],cvm_coding_wall=cv["coding_wall_s"],bam_coding_wall=b["coding_wall_s"],
   cvm_score=cv.get("original_score"),bam_score=b.get("original_score"),cvm_appearance=cv.get("appearance"),bam_appearance=b.get("appearance"),
   cvm_receipt_raw_tokens=raw,source_receipt_sha256=ph,receipt_scope=basis))
 def stats(rr):
  ss=[x for x in rr if x["cvm_service"] is not None and x["bam_service"] is not None]
  oo=[x for x in rr if x["cvm_score"] is not None and x["bam_score"] is not None]
  assert rr
  return dict(n=len(rr),task_ids=[x["task"]for x in rr],cvm_tokens_mean=float(np.mean([x["cvm_tokens"]for x in rr])),bam_tokens_mean=float(np.mean([x["bam_tokens"]for x in rr])),
      token_ratio_of_sums=sum(x["cvm_tokens"]for x in rr)/sum(x["bam_tokens"]for x in rr),
      service_pairs=len(ss),service_sum_ratio=sum(x["cvm_service"]for x in ss)/sum(x["bam_service"]for x in ss) if ss else None,
      score_pairs=len(oo),cvm_objective=float(np.mean([x["cvm_score"]for x in oo])) if oo else None,bam_objective=float(np.mean([x["bam_score"]for x in oo])) if oo else None)
 common=[x for x in rows if x["status"]=="PASS"]
 clean=[x for x in common if x["final_receipt_errors"]==0 and x["final_receipt_usage"]==x["final_receipt_calls"]]
 out={"status":"PASS_READ_ONLY_DESCRIPTIVE","p18_summary_sha256":sha(source),"rows":rows,"groups":{"all32":stats(rows),"common_delivered":stats(common),"zero_error_full_usage_final_receipt":stats(clean),"medium_zero_error_final_receipt":stats([x for x in clean if x["difficulty"]=="Medium"])},
 "limits":["Final CVM receipt may not encompass all prior attempts or ownership retries; filter describes observed final-receipt error counters, not a defect-free baseline.",
           "Posthoc subset conditioned on success; not a causal estimate of repaired baseline performance.",
           "P9 uses all exported per-call attempts; P16/P18 use final receipts. P18 service is additive receipt accounting across phases, not a fresh matched wall-clock benchmark. Missing service/score pairs excluded explicitly.",
           "Token ratio uses known recorded totals including available cache accounting; do not treat unknown calls as zero cost."]}
 a.out.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out["groups"],indent=2))
if __name__=="__main__":main()
