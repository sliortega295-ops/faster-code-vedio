import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument("--in",dest="source",type=Path,default=ROOT/"reports/real_event_prevalence.json")
p.add_argument("--out",type=Path,default=ROOT/"artifacts/figures/real_event_prevalence.png")
a=p.parse_args()
r=json.loads(a.source.read_text());s=r["summary"]
ev=[dict(task=x["task"],**e) for x in r["rows"] for e in x["events"] if e["kind"]!="hold"]
fig,axs=plt.subplots(1,2,figsize=(12.4,4.6),gridspec_kw={"width_ratios":[1,1.6]},layout="constrained")
fig.patch.set_facecolor("white")
ax=axs[0];vals=[32,s["short_lt16_scenes"],s["short_lt8_scenes"],len(set(e["task"] for e in ev if e["declared_frames"]<16 and e["source_visible_longest"]>=8))]
labels=["All frozen scenes","Any event <16 frames","Any event <8 frames","<16f & ≥8f evidence"]
bars=ax.barh(np.arange(4),vals,color=["#91b6ce","#3a7091","#215174","#de934e"],height=.62)
ax.set_yticks(np.arange(4),labels);ax.invert_yaxis();ax.set_xlim(0,35);ax.set_xlabel("Scene count (32 total)")
for bar,v in zip(bars,vals):ax.text(v+.7,bar.get_y()+bar.get_height()/2,str(v),va="center",fontweight="bold")
ax.set_title("A. Event-clock opportunities are rare",loc="left",fontweight="bold",fontsize=11)
ax=axs[1]
xs=[e["declared_frames"] for e in ev];ys=[e["rgb_frame_rank"] for e in ev]
for label,select,marker,color in [("Motion",lambda e:e["kind"]=="motion","o","#2a789b"),("State/contact/deform",lambda e:e["kind"]!="motion","D","#e1934e")]:
 data=[e for e in ev if select(e) and e["rgb_frame_rank"] is not None]
 ok=[e for e in data if e["source_visible_longest"]>=8];bad=[e for e in data if e["source_visible_longest"]<8]
 ax.scatter([e["declared_frames"] for e in ok],[e["rgb_frame_rank"] for e in ok],s=36,alpha=.7,marker=marker,color=color,label=label)
 ax.scatter([e["declared_frames"] for e in bad],[e["rgb_frame_rank"] for e in bad],s=60,facecolors="none",edgecolors=color,marker=marker,linewidths=1.5)
ax.axvspan(0,16,color="#eacdad",alpha=.18);ax.axvline(16,color="#8b765c",ls="--",lw=1)
ax.axhline(.5,color="#8b9299",ls=":",lw=1)
ax.set_xlim(0,128);ax.set_ylim(-.035,1.035);ax.set_xlabel("Declared event duration (source frames)");ax.set_ylabel("Within-scene RGB temporal-change rank")
ax.set_title("B. Event type ≠ motion importance",loc="left",fontweight="bold",fontsize=11)
ax.legend(loc="upper right",frameon=False,fontsize=8)
for e in ev:
 if e["declared_frames"]<16 and e["source_visible_longest"]>=8 and e["rgb_frame_rank"]<.5:
  ax.annotate(e["id"],(e["declared_frames"],e["rgb_frame_rank"]),xytext=(24,5),textcoords="offset points",fontsize=8,arrowprops={"arrowstyle":"-","color":"#555"})
ax.text(.99,.02,"Open markers: <8 contiguous visible-evidence frames",ha="right",va="bottom",transform=ax.transAxes,fontsize=8,color="#555")
for ax in axs:
 ax.spines[["top","right"]].set_visible(False)
fig.suptitle("Frozen v4.2 source audit — 32 scenes, 64 non-hold declared events (CPU only)",fontsize=13,fontweight="bold")
a.out.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.out,dpi=190);plt.close(fig)
