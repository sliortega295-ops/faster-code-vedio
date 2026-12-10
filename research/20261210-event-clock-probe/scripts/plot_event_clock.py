#!/usr/bin/env python3
import json
from pathlib import Path
from event_clock import allocate,Event
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parents[1]
d=json.loads((root/"reports/event_clock_headroom.json").read_text())
event=Event(60,62,16,"short state transition")
clock=allocate(124,124,[event])
fig,(a,b)=plt.subplots(1,2,figsize=(11,4.6),gridspec_kw={"width_ratios":[1,1.05]})
a.plot([0,124],[0,124],color="#a1a7ae",ls="--",lw=1.6,label="Uniform clock")
a.plot(clock.source_edges,clock.render_edges,color="#176f82",lw=2.6,label="Event-aware clock")
a.axvspan(60,62,color="#d99a4a",alpha=.3)
t1,t2=clock.event_render_windows[0][1:]
a.axhspan(t1,t2,color="#176f82",alpha=.13)
a.annotate(f"2 source frames → 16 render frames",xy=(61,(t1+t2)/2),xytext=(7,103),arrowprops={"arrowstyle":"->","color":"#34495e"},fontsize=10)
a.set(xlabel="Original scene clock (frame bins)",ylabel="Computational scene clock",xlim=(0,124),ylim=(0,124),title="A  Fixed-budget monotone time map")
a.legend(frameon=False,loc="lower right")
x=np.arange(3);dur=[2,4,8];summary=d["summary"]
p=[summary[str(v)]["baseline_iou"] for v in dur];q=[summary[str(v)]["retimed_long_prediction_iou"] for v in dur]
b.bar(x-.19,p,.37,color="#a1a7ae",label="Original short event")
b.bar(x+.19,q,.37,color="#176f82",label="Mapped 16-frame predictions")
for i,(u,v) in enumerate(zip(p,q)):
 b.text(i-.19,u+.007,f"{u:.3f}",ha="center",fontsize=9)
 b.text(i+.19,v+.007,f"{v:.3f}",ha="center",fontsize=9)
b.set(xticks=x,xticklabels=[f"{v} frames" for v in dur],ylabel="Event IoU (8 scene blocks)",ylim=(0,.36),title="B  P10 retrospective headroom")
b.legend(frameon=False,loc="upper left",fontsize=9)
fig.suptitle("Event-clock compilation — CPU contract and discovery-only diagnostic",fontsize=14,fontweight="bold")
fig.subplots_adjust(left=.075,right=.98,top=.82,bottom=.18,wspace=.26)
fig.text(.51,.035,"Panel B reindexes existing detector traces; no new warped input, model run, pixel evaluation, or motion-quality claim.",ha="center",fontsize=9,color="#7b3c2c")
(root/"artifacts/figures").mkdir(parents=True,exist_ok=True)
fig.savefig(root/"artifacts/figures/event_clock_headroom.png",dpi=180)
print("wrote figure")
