#!/usr/bin/env python3
from pathlib import Path
import csv, json, hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
p=root.parent.parent/"experiments/20261206-p10-bandwidth-science/reports/p10_e1_objective.csv"
with p.open() as f:rows=[r for r in csv.DictReader(f) if r["keep"]=="5"]
blocks=sorted(set(r["block"] for r in rows))
out={}
for task,m,levels in [('spatial','position_match_rate',[16,32,48,96]),('temporal','event_iou',[2,4,8,16])]:
 z=np.array([[[float(next(r[m] for r in rows if r["block"]==b and r["task"]==task and int(r["level"])==l and int(r["seed"])==s)) for l in levels] for s in (42,2027)] for b in blocks])
 per=z.mean(axis=1);best=per.max(1);largest=per[:,-1]
 rank_match=[bool(set(np.flatnonzero(x[0]>=max(x[0])-1e-10))&set(np.flatnonzero(x[1]>=max(x[1])-1e-10))) for x in z]
 out[task]={"levels":levels,"means":per.mean(0).tolist(),"always_largest_mean":float(largest.mean()),"posthoc_oracle_mean":float(best.mean()),
            "largest_is_argmax_or_tied_blocks":int((largest>=best-1e-10).sum()),"strictly_monotone_non_decreasing_blocks":int((np.diff(per,axis=1)>=-1e-10).all(axis=1).sum()),
            "two_seed_argmax_sets_overlap_blocks":int(sum(rank_match)),"blocks":[{"id":b,"mean_scores":v.tolist(),"seed42":u[0].tolist(),"seed2027":u[1].tolist()} for b,v,u in zip(blocks,per,z)]}
r={"status":"PASS_DESCRIPTIVE_ONLY","source_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"no_new_model_calls":True,
   "scope":"P10 known development cohorts; no new holdout. Existing score per size/duration is not an isolated latent transfer bound.","tasks":out}
(root/"reports/p10_level_predictability.json").write_text(json.dumps(r,indent=2)+"\n")
