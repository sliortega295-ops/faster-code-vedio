from pathlib import Path
import json,math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
A=Path(__file__).resolve().parents[1];O=A/"artifacts/figures"
def read(p):return json.load(open(p))
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.labelcolor":"#33465b","xtick.color":"#33465b","ytick.color":"#33465b","text.color":"#20334c","figure.facecolor":"white","axes.facecolor":"white","savefig.dpi":160})
cost=read(A/"reports/p9_cost_audit.json")["rows"]
order=["tc_spatial_0006","tc_spatial_0018","tc_spatial_0032","tc_spatial_0103","tc_motion_0113","tc_motion_0163","tc_motion_0007","tc_motion_0194","tc_count_0074","tc_count_0109","tc_count_0190","tc_count_0170"]
r={x["pilot"]:x for x in cost};cs=[r[p] for p in order]
fig,ax=plt.subplots(figsize=(10,6.6));y=np.arange(len(cs));offset=np.zeros(len(cs))
for k,c,label in [("llm_recorded_request_wall_s","#326FAD","LLM request wall"),("cpu_render_wall_s","#35A49C","CPU proxy render"),("other_active_wait_and_overhead_s","#E4A64A","Other active / waiting"),("between_worker_gap_s","#D7DFEA","Gap between workers")]:
    v=np.array([q[k]/60 for q in cs]);ax.barh(y,v,left=offset,label=label,color=c,height=.72);offset+=v
for i,q in enumerate(cs):
    ax.text(offset[i]+.45,i,f"{offset[i]:.1f}"+("  FAIL" if q["coding_status"]=="FAIL" else ""),va="center",fontsize=9,color="#a13e3b" if q["coding_status"]=="FAIL" else "#33465b")
ax.set_yticks(y,order);ax.invert_yaxis();ax.set_xlabel("Minutes from first case-worker launch to terminal exit");ax.set_xlim(0,max(offset)*1.14);ax.grid(axis="x",alpha=.18);ax.set_axisbelow(True)
ax.set_title("CVM: non-overlapping case-process wall time",loc="left",fontweight="bold",pad=16);ax.legend(loc="lower center",bbox_to_anchor=(.5,-.21),ncol=2,frameon=False)
fig.text(.125,.01,"Includes observed shared-server waiting; not GPU kernel time or parallel campaign makespan.",fontsize=9,color="#59697a")
fig.tight_layout(rect=(0,.065,1,1));fig.savefig(O/"p9_corrected_coding_wall.png",bbox_inches="tight");plt.close(fig)
cases={r["pilot"]:r for r in read(A/"reports/four_case_numeric_evidence.json")["cases"]}
m=cases["tc_motion_0113"];s=next(o for o in m["ir_object_records"] if o["id"]=="suitcase");cam=m["ir_camera"]["keyframes"];c=m["proxy_contrast"]["proxy_red_centers"]
fig,ax=plt.subplots(1,3,figsize=(12.5,3.9))
ax[0].plot([k["t_sec"] for k in s["keyframes"]],[k["pos"][0] for k in s["keyframes"]],"o-",color="#D75A4A",label="Suitcase position")
ax[0].plot([k["t_sec"] for k in cam],[k["target"][0] for k in cam],color="#326FAD",ls="--",label="Camera target")
ax[0].set(title="A  Declared world trajectory",xlabel="Time (s)",ylabel="World X",xlim=(0,5.17));ax[0].legend(frameon=False,fontsize=9)
ax[1].plot([p["frame"]/24 for p in c],[p["x_px"] for p in c],"o-",color="#D75A4A")
ax[1].axhline(480,color="#8090a0",ls=":",label="Frame center");ax[1].set(title="B  Actual proxy projection",xlabel="Time (s)",ylabel="Red suitcase center (px)",ylim=(450,520));ax[1].legend(frameon=False,fontsize=9)
vals=[];labels=[]
for n,l in [("pure","Pure"),("v3","v3.1"),("v32_final","v3.2"),("cvm_qwen_medium","CVM")]:
    q=m["metrics"][n]["motion"]["objects"][0];v=q["signed_fraction"] if q["tracking_valid"] else None;vals.append(v);labels.append(l)
for i,v in enumerate(vals):
    if v is not None:ax[2].bar(i,100*v,color="#326FAD" if i==3 else "#99ACBE",width=.65)
    else:ax[2].text(i,5,"NA\ninvalid",ha="center",fontsize=9,color="#A14A40")
    if v is not None:ax[2].text(i,100*v+2 if v>=0 else 2,f"{(0.0 if abs(100*v)<0.05 else 100*v):.1f}%",ha="center",fontsize=9)
ax[2].axhline(3,color="#D75A4A",ls=":",label="3% direction threshold");ax[2].set_xticks(range(4),labels);ax[2].set(title="C  Final-video leftward motion",ylabel="Background-corrected displacement / width (%)",ylim=(-3,105));ax[2].legend(frameon=False,fontsize=8,loc="upper left")
for a in ax:a.grid(alpha=.15);a.set_axisbelow(True)
fig.suptitle("tc_motion_0113: automatic camera following cancels the instructed screen motion",x=.06,ha="left",fontweight="bold",fontsize=13)
fig.tight_layout(rect=(0,0,1,.91));fig.savefig(O/"tc_motion_0113_trajectory_diagnostic.png",bbox_inches="tight");plt.close(fig)
chosen=[("tc_spatial_0032","red","Sheep (0032)"),("tc_motion_0113","red","Suitcase (0113)"),("tc_count_0170","white","Person 1 (0170)"),("tc_count_0170","cyan","Marshmallow 3 (0170)"),("tc_count_0109","cyan","Cyan girl (0109)"),("tc_count_0109","white","White girl (0109)")]
vals=[next(q for q in cases[p]["proxy_contrast"]["summary"] if q["mask"]==k) for p,k,l in chosen]
fig,ax=plt.subplots(figsize=(10,4.4));x=np.arange(len(vals));w=.34
a=[q["old_median_rgb_l2"] for q in vals];b=[q["new_median_rgb_l2"] for q in vals]
ax.bar(x-w/2,a,w,color="#D39C60",label="v3.1");ax.bar(x+w/2,b,w,color="#648CAC",label="v3.2")
for xx,y in zip(x-w/2,a):ax.text(xx,y+4,f"{y:.0f}",ha="center",fontsize=9)
for xx,y in zip(x+w/2,b):ax.text(xx,y+4,f"{y:.0f}",ha="center",fontsize=9)
ax.set_xticks(x,[l for p,k,l in chosen],rotation=18,ha="right");ax.set_ylim(0,max(a+b)*1.22);ax.set_ylabel("Median foreground/background RGB distance");ax.set_title("RGB-only intervention changes color salience selectively",fontweight="bold",loc="left");ax.legend(frameon=False);ax.grid(axis="y",alpha=.18);ax.set_axisbelow(True)
fig.text(.125,.005,"Approximate old-RGB-derived masks at the same pixel coordinates; not Color-ID rasters or learned scores.",fontsize=8.8,color="#59697a")
fig.tight_layout(rect=(0,.05,1,1));fig.savefig(O/"proxy_color_contrast_audit.png",bbox_inches="tight");plt.close(fig)
