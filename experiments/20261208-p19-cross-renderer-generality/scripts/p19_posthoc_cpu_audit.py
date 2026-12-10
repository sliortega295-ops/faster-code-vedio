"""CPU-only final visual audit and typography improvement.
The automatic seal, all scores, frozen sources and video bytes remain unchanged."""
from common import *
from p19_contract import verify
from p19_report import ARMS,bs,fmt
from p19_visual import fr,NAMES
import numpy as np,collections,shutil
R=X/"reports";F=X/"artifacts/figures"
def redraw(S):
 import matplotlib
 matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 from matplotlib.gridspec import GridSpec,GridSpecFromSubplotSpec
 fig=plt.figure(figsize=(15.2,11.9))
 outer=GridSpec(4,1,height_ratios=[.105,1.0,.10,1.75],hspace=.33,figure=fig)
 fig.suptitle("P19 | Cross-renderer single-factor visual fidelity",fontsize=17,weight="bold",y=.985)
 a_title=fig.add_subplot(outer[0]);a_title.axis("off");a_title.text(0,.25,"A   Paired source fidelity × renderer",fontsize=14,weight="bold",color="#193c55")
 top=GridSpecFromSubplotSpec(1,3,subplot_spec=outer[1],wspace=.30)
 data=S["ablation"]["groups"];rows=S["ablation_rows"];x=np.arange(5);labels=["A0\nLambert","A1\nPBR","A2\nShadow","A3\nFG texture","A5\nLow contrast"];colors={"h3":"#35658f","eden":"#087e71"}
 for k,(metric,title) in enumerate((("objective","Non-VLM objective"),("appearance","Appearance /1"),("cpu","CPU proxy render time (s)"))):
  ax=fig.add_subplot(top[k])
  if metric=="cpu":
   y=[data["h3"][a]["cpu_seconds_mean"] for a in ARMS];ci=[bs([r["methods"]["h3_"+a]["cpu_seconds"] for r in rows]) for a in ARMS]
   ax.errorbar(x,y,yerr=[[v-c[0] for v,c in zip(y,ci)],[c[1]-v for v,c in zip(y,ci)]],fmt="D-",color="#8d6d47",capsize=4,label="Same frozen source",lw=1.8,ms=5)
   ax.set_ylim(0,max(c[1] for c in ci)*1.17);ax.legend(frameon=False,fontsize=9,loc="upper left")
  else:
   for ri,rend in enumerate(("h3","eden")):
    ys=[data[rend][a][metric if metric=="objective" else "appearance_mean"] for a in ARMS];ci=[data[rend][a][metric+"_ci95"] for a in ARMS]
    ax.errorbar(x+(ri-.5)*.075,ys,yerr=[[max(0,v-c[0]) for v,c in zip(ys,ci)],[max(0,c[1]-v) for v,c in zip(ys,ci)]],fmt="o-",color=colors[rend],capsize=4,label="H3" if rend=="h3" else "Eden",lw=1.8,ms=5)
   ax.set_ylim(-.025,1.055)
   if k==0:ax.legend(loc="lower left",frameon=False,fontsize=9)
  ax.set_title(title,fontsize=11,weight="bold");ax.set_xticks(x,labels,fontsize=9);ax.grid(axis="y",alpha=.22);ax.spines[["top","right"]].set_visible(False)
 b_title=fig.add_subplot(outer[2]);b_title.axis("off");b_title.text(0,.1,"B   Actual EdenLive 5B midpoint frames (not source proxies)",fontsize=14,weight="bold",color="#193c55")
 below=GridSpecFromSubplotSpec(3,6,subplot_spec=outer[3],width_ratios=[.9,1,1,1,1,1],wspace=.09,hspace=.28)
 rs=[next(r for r in rows if r["group"]==g) for g in ("Spatial","Motion","Count")]
 for i,r in enumerate(rs):
  la=fig.add_subplot(below[i,0]);la.axis("off");la.text(0,.60,r["group"]+"\n"+r["task"].replace("tc_","").replace("_"," "),ha="left",va="center",fontsize=10,weight="bold",color="#31556c")
  for j,a in enumerate(ARMS):
   ax=fig.add_subplot(below[i,j+1]);z=r["methods"]["eden_"+a];ax.imshow(fr(z["video"])[0]);ax.axis("off")
   if i==0:ax.set_title(NAMES[a],fontsize=9,weight="bold",pad=5)
   ax.text(.5,-.07,f"Task {fmt(z['original_score'])} · App {fmt(z['appearance'])}",transform=ax.transAxes,ha="center",va="top",fontsize=8,color="#254761")
 fig.text(.5,.018,"12 fixed source scenes; 95% task-clustered bootstrap intervals (10,000 resamples). H3 uses Full20 style; Eden conditions on RGB and its own first frame.",ha="center",fontsize=9,color="#40596b")
 fig.subplots_adjust(top=.94,bottom=.055,left=.06,right=.978)
 fig.savefig(F/"p19_eden_insight1_ablation.png",dpi=180,bbox_inches="tight");plt.close(fig)
def main():
 m=verify(gpu=True);sp=R/"p19_summary.json";rp=R/"p19_cross_renderer_report.md";dp=R/"stage_done.json";dd=read(dp)
 assert dd["status"]=="PASS" and dd["summary_sha256"]==sha(sp) and dd["report_sha256"]==sha(rp)
 if dd.get("posthoc_audit_sha256"):return
 S=read(sp);assert S["scientific_complete"] and S["counts"]["new_videos"]==114 and S["counts"]["evaluations_passed"]==456
 previous={"summary_sha256":sha(sp),"report_sha256":sha(rp),"stage_done_sha256":sha(dp),"ablation_figure_sha256":sha(F/"p19_eden_insight1_ablation.png")}
 m19=read(X/"configs/render_jobs.json");assert len(m19)==120
 # Verify actual immutable output identities and native conditioning receipts.
 for j in m19:
  q=read(j["receipt"])
  if q["status"]=="SKIP":assert j["arm"]=="cvm" and j["pilot"] in m["failed_cvm"];continue
  w=q["worker"];assert q["status"]=="PASS" and sha(w["video"]["path"])==w["video"]["sha256"] and w["raw_prompt_sha256"]==j["prompt_sha256"]
  if j["renderer"]=="eden":
   assert w["video"]["sha256"]!=w["condition_proxy_video"]["sha256"]
   assert sha(w["original_p7_worker_receipt"])==w["original_p7_worker_sha256"]
  for k in ("objective","objective_calibrated","evaluation","style_eval"):
   e=read(R/k/(j["id"]+".json"));assert e["status"]=="PASS" and e["video_sha256"]==w["video"]["sha256"]
 ev={}
 for n in ("smoke","wan","eden","eval"):
  p=X/"logs"/(n+"_guard.jsonl");es=[json.loads(t) for t in p.read_text().splitlines() if t];assert all(e["card"] in ALLOWED for e in es if e["event"]=="LEASE")
  ev[n]={"sha256":sha(p),"counts":dict(collections.Counter(e["event"] for e in es)),"leased":sorted({e["card"] for e in es if e["event"]=="LEASE"}),"pre_cuda_yields":sum(e["event"]=="EXIT" and e.get("returncode")==75 for e in es)}
 # Verify no still-live owned process by birth identity; record live inventory
 # but never require external jobs to clear just to claim physical zero.
 from owned_process import ident
 live=[]
 for p in R.glob("*_cleanup.json"):
  q=read(p)
  for z in q.get("own_identities",[]):
   i=ident(z["pid"])
   if i and i.key==(z["pid"],z["start"],z["uid"]):live.append(z)
 assert not live
 cpu=read(R/"cpu_preflight.json")
 cl=S["cleanup"];assert cl["status"]=="PASS" and cl["all_own_processes_gone"] and cl["foreign_processes_never_signaled"]
 audit={"status":"PASS","at":now(),"previous_automatic_seal":previous,"new_video_hashes_verified":114,"all_eval_hashes_verified":456,"no_scores_or_models_changed":True,"visual_audit":{"path":str(R/"p19_visual_audit.md"),"sha256":sha(R/"p19_visual_audit.md"),"reviewed":114,"frames_per_video":3,"human_review_posthoc":True},"guard_events":ev,"no_live_own_pid":True,"cleanup_sha256":sha(R/"cleanup.json"),"physical_zero_at_seal":cl["physical_zero_by_card"],"external_reoccupation_at_seal":cl["foreign_compute_apps_observed"],"depth_rgb_max_mae":cpu["depth_historical_rgb_max_frame_mae"],"depth_hook_rgb_max_mae":cpu["depth_measurement_rgb_max_frame_mae"],"new_figure":"spacing and CPU time confidence bars only"}
 write(R/"p19_final_audit.json",audit)
 rev=F/"revision";rev.mkdir(parents=True,exist_ok=True);shutil.copy2(F/"p19_eden_insight1_ablation.png",rev/"p19_eden_insight1_ablation_auto.png")
 redraw(S)
 lines=["","## Final CPU-only audit and paper-claim interpretation","",
 "- **Open-weight generality:** the same byte-frozen coding outputs transfer to the 1.565B Fun checkpoint without new LLM calls or a new IR. Compared with its own native no-control arm, BAM + depth improves objective by +0.364, paired task CI [+0.173,+0.565] (4/12 → 10/12 strict), although Appearance falls from 0.719 to 0.552. Against CVM, all-12 delivery-adjusted gain +0.248 (CI [+0.013,+0.510]); common-9 gain only +0.019 (CI [-0.103,+0.182]). The latter is not a resolved superiority claim. Compared with frozen H3, native formats/modalities differ; do not rank parameter efficiency from uncontrolled absolute scores.",
 "- **Eden RGB transfer:** all-12 +0.198 (CI [+0.010,+0.408]), 4/12 → 9/12 strict vs CVM. Common-9 +0.153 (CI [-0.033,+0.345]) and strict 4/9 → 8/9 (paired strict-rate CI [+0.111,+0.778]). Crucial negative: common-9 independent VLM task score decreases 0.993 → 0.528, and appearance decreases 0.250 → 0.167 (paired CI [-0.146,-0.021]). RGB carryover (97.0% close pixels for BAM, 88.9% CVM) plus real images establish that the selected Eden checkpoint tends to preserve the RGB draft with limited appearance reconstruction. It is a third independent control-preservation test, not a third successful photorealistic rendering result.",
 "- **Insight 1 replication:** PBR and 2048px shadows increase preexisting measured CPU cost ~2.17x and ~2.01x. On Eden, PBR Δ=-0.016 (CI [-0.047,+0.001]), shadow Δ=+0.020 (CI [-0.047,+0.109]); both retain 7/12 strict. H3 corresponding Δ=+0.042 and +0.024 with CIs crossing zero. Evidence supports lack of *reliable* structural returns at these settings, not zero causal effect or statistical equivalence. A5 is genuinely renderer-dependent: H3 appearance improves +0.156 (CI [+0.005,+0.349]); Eden appearance falls -0.120 (CI [-0.177,-0.068]) while original objective point mean rises. Do not claim low contrast invariably reduces objective scores.",
 "- **Metric disagreement / failure audit:** Wan's 3-panda and 2-motorcycle count successes still have weak identity/action detail; Eden BAM elephant and vending-machine scenes score highly on spatial detector despite schematic identities. Detailed actual-frame notes for all 24 task/cohort rows and all 114 videos: `p19_visual_audit.md`. Do not treat detector scores as broad semantics; retain independent blind review and appearance.",
 "- **Integrity and resource use:** all 21 depth controls passed; max per-frame source RGB MAE against frozen compressed original 1.931/255, max before/after metric hook 0.000. Same P7 view-Z depth shader and [2,85] near-white mapping. All 114 new video hashes and 456 evaluation links reverified. Model checkpoints SHA-verified before and after the run. All stage-owned PID identities gone; leased cards immediately yield to actual external PIDs. At final cleanup only GPU 4 and 7 were physically zero because others had foreign jobs; no external job was signaled. No requirement to wait for someone else's workload to stop. Visual figure corrected only for label spacing and CPU bootstrap bars; original automatic seal retained in revision plus audit hashes.",
 ""]
 rp.write_text(rp.read_text()+"\n".join(lines),encoding="utf-8")
 S["posthoc_audit"]={"path":str(R/"p19_final_audit.json"),"sha256":sha(R/"p19_final_audit.json"),"visual_notes_sha256":sha(R/"p19_visual_audit.md")};write(sp,S)
 verify(gpu=True)
 dd.update(at=now(),summary_sha256=sha(sp),report_sha256=sha(rp),posthoc_audit_sha256=sha(R/"p19_final_audit.json"),visual_audit_sha256=sha(R/"p19_visual_audit.md"),original_auto_seal=previous,figures={str(f.relative_to(X)):sha(f) for f in F.glob("p19_*.png")});write(dp,dd)
 print("P19 final CPU audit PASS",ev,flush=True)
if __name__=="__main__":main()
