#!/usr/bin/env python3
"""Frozen P19 cross-stack evaluator disagreement; not a ground-truth error rate."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--source",type=Path,default=ROOT.parents[1]/"experiments/20261208-p19-cross-renderer-generality/reports/p19_summary.json")
 p.add_argument("--out",type=Path,default=ROOT/"reports/renderer_evaluator_disagreement.json")
 a=p.parse_args();raw=a.source.read_bytes();r=json.loads(raw);assert r["status"]=="PASS"
 rows=r["holdout_rows"];assert len(rows)==12
 arms=list(rows[0]["methods"])
 common=[x for x in rows if all(x["methods"][k]["generation_status"]=="PASS" for k in ("h3_cvm","wan_cvm","eden_cvm"))];assert len(common)==9
 def stats(rr,arm):
  xs=[x["methods"][arm] for x in rr if x["methods"][arm]["generation_status"]=="PASS"]
  assert all(x.get("strict_pass") is not None and x.get("vlm_pass") is not None for x in xs)
  cross={f"objective_{int(i)}_blind_{int(j)}":sum(bool(x["strict_pass"])==i and bool(x["vlm_pass"])==j for x in xs)for i in (False,True)for j in (False,True)}
  primary=sum(x["strict_pass"] for x in xs)
  return dict(n_requested=len(rr),n_delivered=len(xs),objective_delivery_adjusted=sum(x["original_score"] for x in xs)/len(rr),objective_valid_mean=float(np.mean([x["original_score"]for x in xs])),blind_mean=float(np.mean([x["vlm_score"]for x in xs])),
     objective_strict=primary,blind_strict=sum(x["vlm_pass"] for x in xs),confusion=cross,
     objective_strict_blind_fail_n=cross["objective_1_blind_0"],objective_strict_blind_fail_denominator=primary,
     appearance=float(np.mean([x["appearance"]for x in xs])),naturalness=float(np.mean([x["naturalness"]for x in xs])))
 out={"status":"PASS_READ_ONLY_DISAGREEMENT_NOT_ERROR_RATE","source_sha256":hashlib.sha256(raw).hexdigest(),
      "common9_tasks":[x["task"]for x in common],"all12":{k:stats(rows,k)for k in arms},"common9":{k:stats(common,k)for k in arms},
      "limits":["Objective detector and blind Qwen use distinct rubrics. Their disagreement is not an adjudicated detector error or identity failure rate.",
                "All12 includes CVM non-delivery; compare common9 separately. Appearance/naturalness exclude non-delivery.",
                "Different renderer stacks use different conditioning modality, prompt legend, appearance references and native output shape; this is not a controlled architecture-only intervention.",
                "EdenLive near-copy diagnostic limits interpretation of high structural score as realistic generation."]}
 a.out.write_text(json.dumps(out,indent=2)+"\n")
 for k in ("h3_bam","wan_bam","eden_bam"):
  q=out["all12"][k];print(k,q["objective_strict"],q["blind_strict"],q["objective_strict_blind_fail_n"],q["objective_strict_blind_fail_denominator"])
if __name__=="__main__":main()
