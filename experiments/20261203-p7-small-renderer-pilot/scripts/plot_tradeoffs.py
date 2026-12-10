"""Derived paired pilot chart. Render locally; scores are from sealed P7 receipts."""
from pathlib import Path
import json,math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
X=Path(__file__).resolve().parents[1];s=json.loads((X/"reports/p7_summary.json").read_text())
G=s["aggregates"]
arms=["h3_pure","h3_bam","h3_style","fun_depth","vace_depth","vace_style","sdedit","edenlive"]
labels=["Pure H3","H3 + BAM","H3 + style","Fun depth","VACE depth","VACE + style","SDEdit","EdenLive"]
colors=["#8b98a8","#1a426a","#6495bd","#1b956f","#c37c1a","#e0a544","#8659a3","#d65d55"]
plt.rcParams.update({"font.size":10,"axes.labelcolor":"#253849","axes.titlecolor":"#152d42","axes.spines.top":False,"axes.spines.right":False})
fig,ax=plt.subplots(1,3,figsize=(14.5,4.9),gridspec_kw={"width_ratios":[1,1,1.05]})
for n,(level,title) in enumerate((("Medium","Medium · objective score"),("Hard","Hard · official-adapter score"))):
 a=ax[n]
 for i,(k,l,c) in enumerate(zip(arms,labels,colors)):
  r=G[k]["metrics"][level];x,y=r["service_seconds"]["mean"],r["original_score"]["mean"]
  if x is None or y is None:continue
  a.scatter(x,y,s=80+26*math.log10((G[k]["parameters"] or 1)/1e9+1),color=c,edgecolor="white",linewidth=.9,zorder=3)
  label=f"{l}" if r["original_score"]["n"]==4 else f"{l} (n={r['original_score']['n']})"
  off=(4,5 if i%2==0 else -11);ha="left";arrow=None
  if level=="Hard" and k in ("h3_bam","vace_depth","vace_style"):
   off={"h3_bam":(9,20),"vace_depth":(-4,-50),"vace_style":(8,-25)}[k]
   ha="center" if k=="vace_depth" else "left";arrow={"arrowstyle":"-","color":c,"lw":.65}
  a.annotate(label,(x,y),xytext=off,textcoords="offset points",ha=ha,fontsize=8,color=c,arrowprops=arrow)
 a.set_title(title,loc="left",fontweight="bold");a.set_xlabel("Native renderer service time (s) ↓");a.set_ylabel("Score ↑" if n==0 else "");a.set_xlim(10,325);a.set_ylim(-.05,1.05);a.grid(alpha=.22)
a=ax[2];ys=np.arange(len(arms));vals=[G[k]["metrics"]["all"]["appearance_score"]["mean"] for k in arms]
for y,k,c,v in zip(ys,arms,colors,vals):
 if v is not None:
  a.barh(y,v,color=c,height=.62);a.text(v+.015,y,f"{v:.3f} (n={G[k]['metrics']['all']['appearance_score']['n']})",va="center",fontsize=8)
a.set_yticks(ys,labels);a.invert_yaxis();a.set_xlim(0,1.25);a.set_xlabel("Blind appearance score ↑");a.set_title("All 8 · appearance",loc="left",fontweight="bold");a.grid(axis="x",alpha=.22)
fig.suptitle("P7 | Small renderer paired pilot",x=.04,y=.99,ha="left",fontsize=18,fontweight="bold",color="#153449")
fig.text(.04,.01,"Different native resolutions and denoising schedules; time is a measured deployment metric, not an equal-FLOP speedup. Missing scores are excluded, n shown.",fontsize=9,color="#53677b")
fig.tight_layout(rect=(.025,.05,.995,.93));p=X/"artifacts/figures/p7_tradeoffs.png";p.parent.mkdir(parents=True,exist_ok=True);fig.savefig(p,dpi=180,bbox_inches="tight");print(p)
