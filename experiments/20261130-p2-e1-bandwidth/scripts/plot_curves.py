from common import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
R=X/"reports";z=read(R/"p2_e1_summary.json")
assert z["status"]=="PASS","Generate research plots only from complete verified results."
plt.rcParams.update({"font.size":10,"axes.titlesize":12,"axes.labelsize":10,"figure.facecolor":"white","axes.spines.top":False,"axes.spines.right":False,"savefig.dpi":180})
colors={"h3":"#1966aa","edenlive":"#df742a"}
names={"h3":"H3 20-step","edenlive":"EdenLive 5B 4-step"}
titles={"product_cinematography_01":"A1. Sports car","scene_world_editing_01_a":"A2. Office layout","physical_grounding_01":"A3. Domino chain","robotics_simulation_01_a":"A4. Robot navigation"}
levels=["L0","L1","L2","L3"]
def save(fig,name):
    fig.savefig(R/(name+".png"),bbox_inches="tight",dpi=200)
    fig.savefig(R/(name+".pdf"),bbox_inches="tight")
    plt.close(fig)
fig,axs=plt.subplots(2,2,figsize=(11,7.2),sharex=True,sharey=True)
curve=z["A"]["quality_curves"]
for ax,(case,title) in zip(axs.ravel(),titles.items()):
    for m in colors:
        rows={r["level"]:r for r in curve if r["case"]==case and r["model"]==m}
        ax.plot(levels,[rows[l]["Structure"] for l in levels],marker="o",lw=2.1,color=colors[m])
        ax.plot(levels,[rows[l]["prompt_anchored_structure"] for l in levels],marker="s",lw=1.6,ls="--",color=colors[m],alpha=.9)
        if m=="h3":
            ax.axhline(rows["pure"]["Structure"],color=colors[m],ls=":",alpha=.65)
            ax.axhline(rows["pure"]["prompt_anchored_structure"],color="#7a7a7a",ls=":",alpha=.65)
    ax.set_title(title,loc="left",fontweight="bold");ax.set_ylim(0,100);ax.set_yticks(np.arange(0,101,20));ax.grid(axis="y",alpha=.2)
for ax in axs[:,0]:ax.set_ylabel("Structure score (0–100)")
for ax in axs[-1,:]:ax.set_xlabel("Proxy degradation")
handles=[Line2D([],[],color=colors[m],marker="o",lw=2,label=names[m]+" official") for m in colors]+[
    Line2D([],[],color=colors[m],marker="s",ls="--",label=names[m]+" prompt-anchored") for m in colors]+[
    Line2D([],[],color=colors["h3"],ls=":",label="H3 keep=0 official"),Line2D([],[],color="#7a7a7a",ls=":",label="H3 keep=0 prompt-anchored")]
fig.legend(handles=handles,loc="lower center",ncol=2,frameon=False,bbox_to_anchor=(.50,-.015))
fig.suptitle("E1-A · Structural fidelity across proxy complexity",fontsize=16,fontweight="bold",y=.985)
fig.tight_layout(rect=[0,.13,1,.94])
save(fig,"a_quality_curves")
rs=z["A"]["render_rows"]
fig,axs=plt.subplots(1,2,figsize=(11,4.5))
palette=["#1966aa","#df742a","#2e8c71","#8761b1"]
for (case,title),cc in zip(titles.items(),palette):
    q={r["level"]:r for r in rs if r["case"]==case}
    axs[0].plot(levels,[q[l]["speedup_vs_l0"] for l in levels],marker="o",color=cc,lw=2,label=title[4:])
    axs[1].plot(levels,[100*q[l]["triangle_fraction"] for l in levels],marker="o",color=cc,lw=2)
axs[0].set_ylabel("Headless wall-time speedup vs L0 (×)");axs[1].set_ylabel("Geometric triangles vs L0 (%)")
axs[0].axhline(1,ls=":",color="#777777");axs[1].set_ylim(0,105)
for ax in axs:ax.set_xlabel("Proxy degradation");ax.grid(axis="y",alpha=.22)
axs[0].legend(frameon=False,loc="best",fontsize=9);fig.suptitle("E1-A · CPU rasterization cost and retained geometry",fontsize=15,fontweight="bold");fig.tight_layout()
save(fig,"a_render_tradeoff")
fig,axs=plt.subplots(2,2,figsize=(11.8,8.1))
sp=z["B"]["spatial_rows"];tp=z["B"]["temporal_rows"]
for m in colors:
    c=colors[m];a=sorted([r for r in sp if r["model"]==m],key=lambda r:r["parameter"]);b=sorted([r for r in tp if r["model"]==m],key=lambda r:r["parameter"])
    sx=[r["parameter"] for r in a];tx=[r["parameter"] for r in b]
    axs[0,0].plot(sx,[r["presence_rate"] for r in a],color=c,marker="o",lw=2,label=names[m]+" color")
    axs[0,0].plot(sx,[r["position_match_rate"] for r in a],color=c,marker="s",ls="--",label=names[m]+" position")
    axs[0,1].plot(sx,[r["median_diameter_ratio"] for r in a],color=c,marker="o",lw=2,label=names[m])
    axs[1,0].plot(tx,[r["event_recall"] for r in b],color=c,marker="o",lw=2,label=names[m]+" recall")
    axs[1,0].plot(tx,[r["event_precision"] for r in b],color=c,marker="s",ls="--",label=names[m]+" precision")
    axs[1,1].plot(tx,[r["event_iou"] for r in b],color=c,marker="o",lw=2,label=names[m]+" event IoU")
    axs[1,1].plot(tx,[r["position_match_rate"] for r in b],color=c,marker="s",ls="--",label=names[m]+" position")
for ax in axs[0,:]:ax.set_xticks([16,32,64,96,160]);ax.set_xlabel("Source target diameter (px)")
for ax in axs[1,:]:ax.set_xticks([2,4,8,16]);ax.set_xlabel("Source event duration (frames at 24 fps)")
axs[0,0].set_title("B1. Target color / position",loc="left",fontweight="bold");axs[0,0].axhline(.8,ls=":",color="#777777");axs[0,0].axhline(.7,ls=":",color="#777777")
axs[0,1].set_title("B1. Recovered diameter / expected",loc="left",fontweight="bold");axs[0,1].axhspan(.5,2.0,color="#98cba6",alpha=.18);axs[0,1].axhline(1,ls=":",color="#777777")
axs[1,0].set_title("B2. Correct cyan-event detection",loc="left",fontweight="bold");axs[1,0].axhline(.5,ls=":",color="#777777")
axs[1,1].set_title("B2. Event overlap / motion tracking",loc="left",fontweight="bold");axs[1,1].axhline(.3,ls=":",color="#777777");axs[1,1].axhline(.7,ls=":",color="#777777")
for ax in (axs[0,0],axs[1,0],axs[1,1]):ax.set_ylim(-.03,1.04);ax.set_ylabel("Fraction")
axs[0,1].set_ylabel("Median diameter ratio")
for ax in axs.ravel():ax.grid(axis="y",alpha=.2);ax.legend(frameon=False,fontsize=8,loc="best")
fig.suptitle("E1-B · Objective spatial and temporal control response",fontsize=16,fontweight="bold");fig.tight_layout(rect=[0,0,1,.94])
save(fig,"b_bandwidth_curves")
print("Saved 3 figures (PNG + PDF).",flush=True)
