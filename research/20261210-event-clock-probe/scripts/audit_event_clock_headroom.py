#!/usr/bin/env python3
"""Retrospective headroom for event-clock warping, NOT a new warp-render experiment.

Reuse P10's per-frame event predictions on independently rendered longer-event
variants. Map predictions back to the short-event clock by fixed piecewise
linear frame-center sampling. This cannot establish new method efficacy: in P10
other object/background motions were not time-warped jointly; classifier outputs
are reused rather than rerunning tracking on actual resampled pixels. It can
falsify the optimism that merely extending observable event duration is enough.
"""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
src=ROOT.parent.parent/'experiments'/"20261206-p10-bandwidth-science/reports/p10_e1_objective.csv"
N=124
SEED=20261210
with src.open() as f:
 rows=[r for r in csv.DictReader(f) if r["task"]=="temporal" and r["keep"]=="5"]
assert len(rows)==64
idx={(r["block"],int(r["seed"]),int(r["level"])):r for r in rows}
assert len(idx)==len(rows)
results=[]
def score(pred,true):
 p,t=set(pred),set(true)
 return dict(iou=len(p&t)/len(p|t) if p|t else 1.,recall=len(p&t)/len(t),precision=len(p&t)/len(p) if p else 0.,
             onset=(min(p)-min(t)) if p and t else None)
def trace(r,key):return [int(v) for v in json.loads(r[key])]
# D=16 chosen in advance, no arm shopping; baseline 2,4,8 separately.
for (block,seed,d),r in sorted(idx.items()):
 if d==16:continue
 ref=idx[block,seed,16]
 t=trace(r,"truth_event_indices");long_t=trace(ref,"truth_event_indices")
 s=t[0]
 assert t==list(range(s,s+d)) and long_t==list(range(s,s+16))
 tmap=np.interp(np.arange(N)+.5,[0,s,s+d,N],[0,s,s+16,N])
 k=np.floor(tmap).astype(int).clip(0,N-1)
 # For P10 the event flag is a discrete observed condition, not physical motion.
 lp=set(trace(ref,"predicted_event_indices"))
 pred=[int(i) for i,j in enumerate(k) if j in lp]
 direct=score(trace(r,"predicted_event_indices"),t)
 mapped=score(pred,t)
 results.append(dict(block=block,seed=seed,event_type=r["event_type"],
                     short_duration=d,long_duration=16,onset=s,
                     baseline=direct,long_prediction_mapped=mapped,
                     source_clock_verified=(np.isin(k,long_t).nonzero()[0].tolist()==t),
                     short_indices=t,remapped_prediction_indices=pred))
assert len(results)==48 and all(r["source_clock_verified"] for r in results)
rng=np.random.default_rng(SEED)
summ={}
for d in (2,4,8):
 rs=[r for r in results if r["short_duration"]==d];groups=sorted(set(r["block"] for r in rs))
 block_pairs=np.array([[np.mean([r["baseline"]["iou"] for r in rs if r["block"]==g]),np.mean([r["long_prediction_mapped"]["iou"] for r in rs if r["block"]==g])] for g in groups])
 ix=rng.integers(0,len(groups),(10000,len(groups)));delta=block_pairs[:,1]-block_pairs[:,0]
 summ[str(d)]=dict(independent_blocks=len(groups),pairs=len(rs),baseline_iou=float(block_pairs[:,0].mean()),
                retimed_long_prediction_iou=float(block_pairs[:,1].mean()),paired_delta=float(delta.mean()),
                descriptive_ci95=np.quantile(delta[ix].mean(1),[.025,.975]).tolist(),
                wins=int((delta>1e-8).sum()),ties=int((abs(delta)<=1e-8).sum()),losses=int((delta< -1e-8).sum()))
out=dict(status="PASS_RETROSPECTIVE_HEADROOM_ONLY",source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
         model_calls=0,video_renders=0,native_frames=N,reference_duration=16,
         limitations=["Not a new method or fresh time-warped render.",
          "P10 extends local event state without globally retiming trajectories/camera/background.",
          "Existing per-frame detector decisions are remapped, not new detections on decoded warped video.",
          "No assessment of motion naturalness, audio or non-event invariants.",
          "P10 is discovery data; not a holdout."],summary=summ,rows=results)
(ROOT/"reports/event_clock_headroom.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(summ,indent=2))
