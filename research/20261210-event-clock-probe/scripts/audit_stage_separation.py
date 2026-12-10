#!/usr/bin/env python3
"""Descriptive audit of source acceptance vs final delivery, and seed/style variability."""
import hashlib
import json
from pathlib import Path
from collections import Counter
import numpy as np

root = Path(__file__).resolve().parents[1]
p = root.parent.parent/'experiments'
files = {
 "p15":p/"20261207-p15-v42-beat-cvm/reports/p15_summary.json",
 "p16":p/"20261207-p16-unseen-holdout-beat-cvm/reports/p16_summary.json",
 "p18":p/"20261208-p18-hard8-cvm-and-3seed-holdout/reports/p18_summary.json",
}
data={k:json.loads(v.read_text()) for k,v in files.items()}
assert all(d["status"]=="PASS" for d in data.values())
records=[]
for stage in ("p15","p16"):
    d=data[stage]
    phase1={r["task"]:r for r in d["phase1"]["per_case"]} if stage=="p15" else {}
    for r in d["rows"]:
        method=r["methods"]["full" if stage=="p15" else "bam"]
        assert method["generation_status"]=="PASS"
        t=r["task"]
        if stage=="p15":
            a=phase1[t]; proxy=a["blind"]; dual=a["dual"]; gate=a["gate"]
        else:
            proxy=method["blind_proxy"]; dual=method["dual_pass"];gate=method["gate_pass"]
        records.append(dict(task=t,cohort=stage,group=r["group"],proxy_review_score=proxy["score"],
                            proxy_review_strict=bool(proxy["strict_pass"]),dual=bool(dual),gate=bool(gate),
                            original_score=method["original_score"],strict_pass=bool(method["strict_pass"]),
                            final_blind_score=method.get("vlm_score"),final_blind_pass=method.get("vlm_pass"),
                            appearance=method["appearance"]))
def summarize(rows):
    def confusion(k,m):
        c=Counter((int(r[k]),int(r[m])) for r in rows)
        return {f"source{s}_final{f}":c[(s,f)] for s,f in ((0,0),(0,1),(1,0),(1,1))}
    def rho(a,b):
        pairs=[(r[a],r[b]) for r in rows if r[a] is not None and r[b] is not None]
        if not pairs:return None
        x,y=zip(*pairs)
        def ranks(a):
            a=np.asarray(a); return np.array([np.sum(a < t) + 0.5*(np.sum(a==t)-1) for t in a])
        x,y=ranks(x),ranks(y)
        v=float(np.corrcoef(x,y)[0,1]) if np.std(x)>0 and np.std(y)>0 else None
        return dict(n=len(x),rho=v)
    return dict(n=len(rows),source_dual=sum(x["dual"] for x in rows),
                source_gate=sum(x["gate"] for x in rows),
                source_blind_strict=sum(x["proxy_review_strict"] for x in rows),
                source_blind_vs_final_strict=confusion("proxy_review_strict","strict_pass"),
                source_dual_vs_final_strict=confusion("dual","strict_pass"),
                source_gate_vs_final_strict=confusion("gate","strict_pass"),
                source_blind_score_vs_final_objective=rho("proxy_review_score","original_score"),
                source_blind_score_vs_final_blind=rho("proxy_review_score","final_blind_score"))
seedrows=data["p18"]["holdout_seed_rows"]
bytask={}
for r in seedrows:
    bytask.setdefault(r["task"],[]).append(r)
assert len(bytask)==12 and all(len(v)==3 for v in bytask.values())
seedstats={}
for method in ("pure","cvm","bam"):
    scenes=[]
    for t,rs in bytask.items():
        rr=sorted(rs,key=lambda x:x["seed"])
        m=[x["methods"][method] for x in rr]
        ok=[x["generation_status"]=="PASS" for x in m]
        if not any(ok):continue
        assert all(ok)
        scores=np.array([x["original_score"] for x in m])
        strict=[bool(x["strict_pass"]) for x in m]
        scenes.append(dict(task=t,group=rr[0]["group"],scores=scores.tolist(),strict=strict,
                           score_range=float(np.ptp(scores)),score_sd=float(np.std(scores,ddof=1)),
                           verdict_flips=len(set(strict))>1))
    seedstats[method]=dict(n=len(scenes),mean_range=float(np.mean([r["score_range"] for r in scenes])),
                          mean_within_task_sample_sd=float(np.mean([r["score_sd"] for r in scenes])),
                          strict_flip_tasks=sum(r["verdict_flips"] for r in scenes),cases=scenes)
result={
 "status":"PASS_DESCRIPTIVE_CPU_AUDIT",
 "inputs":{str(v.relative_to(p)):hashlib.sha256(v.read_bytes()).hexdigest() for v in files.values()},
 "disclaimers":[
   "No new model calls or renders. Historical outcomes only.",
   "Source blind proxy and final objective/visual review are distinct rubrics. Disagreement/correlation is descriptive, not causal attribution or equivalence.",
   "P18 varies BOTH downstream noise seed and corresponding seed-matched Pure20 mosaic. This is joint seed/style variation, not isolated sampler variance.",
   "Hard strict pass is benchmark-specific; do not pool with Medium objective or interpret as binary physical correctness."
 ],
 "groups":{"Medium24":summarize([r for r in records if r["group"] in ("Spatial","Motion","Count")]),
           "Hard8":summarize([r for r in records if r["group"] in ("VGIF","PhyGen")])},
 "seed_variability":seedstats,"rows":records
}
(root/"reports/stage_separation_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result["groups"],indent=2))
for k,v in seedstats.items():print(k,{x:y for x,y in v.items() if x!="cases"})
