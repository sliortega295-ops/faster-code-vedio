"""Paired within-renderer analysis, native-format visual grids, and exact
P17 H3 vs Eden factor comparison. CPU only; never modifies any arm."""
from common import *
from p19_contract import verify
from p18_frozen_metrics import num,mean,fmt,score_job,category
from p19_visual import grid,sample,fr,NAMES
import numpy as np
import csv,math,statistics as st,collections
R=X/"reports";F=X/"artifacts/figures"
RENDERERS=("h3","wan","eden");IDARMS=("pure","cvm","bam");ARMS=("A0_base","A1_pbr","A2_shadow2048","A3_tex_fg","A5_low_contrast")
RENDER_NAMES={"h3":"MiniMax-H3 (33.12B)","wan":"Wan2.1-Fun-Control (1.565B)","eden":"EdenLive 5B RGB (5.012B)"}
ARM_NAMES={"pure":"Pure / native no control","cvm":"CVM-Qwen","bam":"Frozen BAM v4.2"}
def deliver(z):return z.get("generation_status")=="PASS"
def score0(z):return z.get("original_score") if num(z.get("original_score")) else 0.
def strict(z):return z.get("strict_pass") in (True,1.,1) and deliver(z)
def code(z):return {k:z[k] for k in ("coding_tokens","coding_wall_s","token_input","token_cached","token_output","token_reasoning","unknown_core_usage_calls","token_calls","coding_status","proxy_cpu_wall_s","proxy","coding_receipt") if k in z}
def score_new(c,j,old=None):
 z=score_job(c,j);r=read(j["receipt"]);w=r.get("worker",{});v=z.get("video")
 if deliver(z):
  assert all(num(z.get(f)) for f in ("original_score","vlm_score","appearance","naturalness")),j["id"]
  assert type(z["strict_pass"]) is bool
 else:assert r["status"]=="SKIP"
 z.update(renderer=j["renderer"],cohort=j["cohort"],arm=j["arm"],new_coding_calls=0,seed=42,proxy=j.get("proxy"),source_coding=j.get("source_coding"),renderer_inference_s=w.get("inference_seconds"),renderer_service_s=w.get("service_seconds"),model_load_s=w.get("model_load_seconds"),actual_steps=w.get("actual_steps"),peak_allocated_mib=w.get("torch_peak_memory",{}).get("allocated_mib"),peak_reserved_mib=w.get("torch_peak_memory",{}).get("reserved_mib"),nvml_peak_mib=w.get("max_vram_mib"),native_width=v.get("width") if v else None,native_height=v.get("height") if v else None,native_frames=v.get("frames") if v else None,native_fps=v.get("fps") if v else None,reference_policy="none" if j["renderer"]=="wan" else "own frame0 from same RGB proxy")
 if old is not None:z.update(code(old));z["proxy"]=j.get("proxy")
 if j["renderer"]=="wan" and j["arm"]!="pure" and v:
  dr=read(X/"artifacts/depth"/j["arm"]/c["id"]/"receipt.json");assert dr["status"]=="PASS" and dr["depth"]["sha256"]==j["depth"]["sha256"];z.update(depth_cpu_s=dr["wall_seconds"],depth_sha256=j["depth"]["sha256"])
 if j["cohort"]=="ablation":z.update(cpu_seconds=j["p17_cpu_seconds"],cpu_ratio_vs_A0=j["p17_cpu_ratio"])
 if v and j.get("proxy"):
  # Same descriptive normalized-time RGB carryover diagnostic as P7.
  a=sample(j["proxy"],n=8,size=(320,184));b=sample(v,n=8,size=(320,184));d=np.abs(a.astype(np.float32)-b.astype(np.float32));mse=float(np.mean(d*d))
  z["copy_diagnostic"]={"rgb_proxy_mae_0_255":float(d.mean()),"fraction_pixels_all_channels_within_10":float((d.max(axis=-1)<=10).mean()),"rgb_psnr_db":10*math.log10(255**2/mse) if mse>0 else None,"not_a_quality_metric":True}
 return z
def read_rows(m):
 j={(q["renderer"],q["cohort"],q["pilot"],q["arm"]):q for q in read(X/"configs/render_jobs.json")};p16={x["task"]:x for x in read(m["p16_summary"]["path"])["rows"]};p17={x["task"]:x for x in read(m["p17_summary"]["path"])["rows"]}
 hs=[];ab=[]
 for c in m["holdout"]:
  pid=c["id"];old=p16[pid]["methods"];rr={}
  for a in IDARMS:
   z=dict(old[a]);z.update(renderer="h3",cohort="holdout",arm=a,new_coding_calls=0,seed=42,renderer_inference_s=z.get("h3_denoise_s"),renderer_service_s=z.get("h3_service_s"),peak_allocated_mib=z.get("h3_peak_vram_mib"),historical=True)
   rr["h3_"+a]=z
   rr["wan_"+a]=score_new(c,j["wan","holdout",pid,a],old[a])
   if a!="pure":rr["eden_"+a]=score_new(c,j["eden","holdout",pid,a],old[a])
  hs.append({"task":pid,"group":category(c),"prompt":c["prompt"],"methods":rr})
 for c in m["ablation"]:
  pid=c["id"];rr={}
  for a in ARMS:
   z=dict(p17[pid]["arms"][a]);z.update(renderer="h3",cohort="ablation",arm=a,seed=42,new_coding_calls=0,renderer_service_s=z.get("h3_service_seconds"),renderer_inference_s=z.get("h3_generation_seconds"),peak_allocated_mib=z.get("h3_peak_vram_mib"),historical=True)
   rr["h3_"+a]=z;rr["eden_"+a]=score_new(c,j["eden","ablation",pid,a])
   assert rr["eden_"+a]["cpu_seconds"]==rr["h3_"+a]["cpu_seconds"] and rr["eden_"+a]["proxy"]["sha256"]==rr["h3_"+a]["proxy"]["sha256"]
  ab.append({"task":pid,"group":category(c),"cohort":c["cohort"],"prompt":c["prompt"],"methods":rr})
 return hs,ab
FIELDS=("calibrated_score","independent_box_score","vlm_score","appearance","naturalness","coding_tokens","coding_wall_s","token_input","token_cached","token_output","token_reasoning","renderer_inference_s","renderer_service_s","model_load_s","peak_allocated_mib","peak_reserved_mib","nvml_peak_mib","depth_cpu_s","cpu_seconds","cpu_ratio_vs_A0")
def agg(rows,k):
 q=[r["methods"][k] for r in rows];valid=[z["original_score"] for z in q if num(z.get("original_score"))];n=len(q)
 o={"n":n,"delivered":sum(deliver(z) for z in q),"objective":sum(valid)/n,"valid_n":len(valid),"valid_mean":mean(valid),"strict":sum(strict(z) for z in q),"strict_rate":sum(strict(z) for z in q)/n}
 for f in FIELDS:
  vs=[z[f] for z in q if num(z.get(f))];o[f+"_mean"]=mean(vs);o[f+"_n"]=len(vs)
  if f.startswith(("peak","nvml")):o[f+"_max"]=max(vs) if vs else None
 o["known_token_sum"]=sum(z.get("coding_tokens",0) or 0 for z in q)
 o["unknown_core_usage_calls_reported"]=sum(z.get("unknown_core_usage_calls",0) or 0 for z in q)
 d=[z["copy_diagnostic"] for z in q if z.get("copy_diagnostic")]
 o["pixel_copy_diagnostic"]={k:mean([v[k] for v in d]) for k in ("rgb_proxy_mae_0_255","fraction_pixels_all_channels_within_10","rgb_psnr_db")} if d else None
 return o
def bs(vals):
 v=np.asarray(vals,float);rng=np.random.default_rng(42);q=v[rng.integers(len(v),size=(10000,len(v)))].mean(axis=1);return [float(x) for x in np.quantile(q,[.025,.975])]
def get(z,f):
 if f=="objective":return score0(z)
 if f=="strict_rate":return float(strict(z))
 return z.get(f)
def pair(rows,b,a,f):
 xy=[(get(r["methods"][b],f),get(r["methods"][a],f)) for r in rows];xy=[(x,y) for x,y in xy if num(x) and num(y)]
 if not xy:return {"n":0,"delta":None,"ci95":None}
 q=np.asarray([y-x for x,y in xy]);return {"n":len(q),"base":mean([x for x,y in xy]),"new":mean([y for x,y in xy]),"delta":float(q.mean()),"ci95":bs(q),"wins":int((q>1e-9).sum()),"ties":int((abs(q)<=1e-9).sum()),"losses":int((q< -1e-9).sum())}
def hold_tables(rows,m):
 c9={c["id"] for c in m["holdout"] if c["coding"]["cvm"]["status"]=="PASS"};assert len(c9)==9
 res={}
 for scope,data in (("all12",rows),("common9",[r for r in rows if r["task"] in c9]))+tuple((g,[r for r in rows if r["group"]==g]) for g in ("Spatial","Motion","Count")):
  t={};p={}
  for rend in RENDERERS:
   arms=("cvm","bam") if rend=="eden" else IDARMS
   t[rend]={a:agg(data,rend+"_"+a) for a in arms};p[rend]={}
   for b,a in (("cvm","bam"),("pure","bam"),("pure","cvm")):
    if b not in arms:continue
    p[rend][b+"_to_"+a]={f:pair(data,rend+"_"+b,rend+"_"+a,f) for f in ("objective","strict_rate","appearance","naturalness","calibrated_score","independent_box_score","vlm_score")}
  res[scope]={"n":len(data),"groups":t,"paired":p}
 return res
def ablation_tables(rows):
 o={};p={}
 for rend in ("h3","eden"):
  o[rend]={a:agg(rows,rend+"_"+a) for a in ARMS};p[rend]={a:{f:pair(rows,rend+"_A0_base",rend+"_"+a,f) for f in ("objective","appearance","naturalness","strict_rate","vlm_score","cpu_seconds")} for a in ARMS[1:]}
  for a in ARMS:
   for f in ("objective","appearance","naturalness","strict_rate"):
    v=[get(r["methods"][rend+"_"+a],f) for r in rows];assert all(num(x) for x in v);o[rend][a][f+"_ci95"]=bs(v)
 return {"groups":o,"paired":p}
def abfigure(rows,z):
 import matplotlib
 matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 from matplotlib.gridspec import GridSpec,GridSpecFromSubplotSpec
 fig=plt.figure(figsize=(15,10.2));gs=GridSpec(2,1,height_ratios=[1,1.7],hspace=.28,figure=fig);a=GridSpecFromSubplotSpec(1,3,subplot_spec=gs[0],wspace=.27)
 labels=["A0\nLambert","A1\nPBR","A2\nShadow","A3\nFG tex","A5\nLow ctr"];x=np.arange(5);c={"h3":"#35658f","eden":"#087e71"};d=z["groups"]
 for n,(f,title) in enumerate((("objective","Non-VLM objective"),("appearance","Appearance /1"),("cpu_seconds_mean","CPU proxy render seconds"))):
  ax=fig.add_subplot(a[n])
  for r0 in ("h3","eden"):
   y=[d[r0][b][f] if f=="objective" or f=="cpu_seconds_mean" else d[r0][b]["appearance_mean"] for b in ARMS]
   if f=="cpu_seconds_mean":
    if r0=="h3":ax.plot(x,y,"D-",color="#8d6d47",label="Same frozen proxies",lw=2,ms=5)
    continue
   ci=[d[r0][b][f+"_ci95"] for b in ARMS];ax.errorbar(x+(-.045 if r0=="h3" else .045),y,yerr=[[max(0,yy-q[0]) for yy,q in zip(y,ci)],[max(0,q[1]-yy) for yy,q in zip(y,ci)]],fmt="o-",capsize=3,color=c[r0],lw=1.7,ms=5,label="H3" if r0=="h3" else "Eden")
  ax.set_title(title,weight="bold",fontsize=12);ax.set_xticks(x,labels,fontsize=9);ax.grid(axis="y",alpha=.2);ax.spines[["top","right"]].set_visible(False)
  if f!="cpu_seconds_mean":ax.set_ylim(-.03,1.08)
  if n==0:ax.legend(frameon=False,loc="lower left",fontsize=9)
  if f=="cpu_seconds_mean":ax.legend(frameon=False,fontsize=9)
 fig.text(.045,.94,"A  Paired source fidelity × renderer",fontsize=15,weight="bold",color="#193c55")
 b=GridSpecFromSubplotSpec(3,5,subplot_spec=gs[1],wspace=.036,hspace=.26)
 rs=[next(r for r in rows if r["group"]==g) for g in ("Spatial","Motion","Count")]
 for i,r in enumerate(rs):
  for j,arm in enumerate(ARMS):
   ax=fig.add_subplot(b[i,j]);z0=r["methods"]["eden_"+arm];ax.imshow(fr(z0["video"])[0]);ax.axis("off")
   ax.set_title((NAMES[arm]+"\n" if i==0 else "")+f"Task {fmt(z0['original_score'])} · App {fmt(z0['appearance'])}",fontsize=8)
   if j==0:ax.text(0,-.11,r["task"]+" / "+r["group"],transform=ax.transAxes,fontsize=8,color="#31556c")
 fig.text(.045,.573,"B  Actual EdenLive 5B native midpoint frames",fontsize=14,weight="bold",color="#193c55")
 fig.suptitle("P19 | Cross-renderer single-factor visual fidelity",fontsize=17,weight="bold",y=.993)
 fig.text(.5,.015,"12 fixed P17 scenes; 10,000 paired-scene resamples for 95% CIs. Same proxy bytes and CPU costs; H3 style-reference vs Eden RGB+own first frame.",ha="center",fontsize=9,color="#40596b")
 fig.subplots_adjust(top=.89,bottom=.055,left=.055,right=.975);fig.savefig(F/"p19_eden_insight1_ablation.png",dpi=190,bbox_inches="tight");plt.close(fig)
def pm(z):
 return f"{z['delta']:+.3f} [{z['ci95'][0]:+.3f}, {z['ci95'][1]:+.3f}]; {z['wins']}/{z['ties']}/{z['losses']} (n={z['n']})" if z.get("ci95") else "NA"
def gib(x):return fmt(x/1024 if num(x) else None,1)
def table(t):
 L=["| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for rend,arms in t.items():
  for a,z in arms.items():
   co=z["coding_tokens_mean"];L.append(f"| {RENDER_NAMES[rend]} | {ARM_NAMES[a]} | {z['delivered']}/{z['n']} | {fmt(z['objective'])} | {fmt(z['valid_mean'])} ({z['valid_n']}) | {z['strict']}/{z['n']} | {fmt(z['calibrated_score_mean'])} ({z['calibrated_score_n']}) | {fmt(z['independent_box_score_mean'])} | {fmt(z['vlm_score_mean'])} | {fmt(z['appearance_mean'])} ({z['appearance_n']}) | {fmt(z['naturalness_mean'],2)} | {fmt(z['renderer_inference_s_mean'],1)} | {fmt(z['renderer_service_s_mean'],1)} | {gib(z['peak_allocated_mib_max'])}/{gib(z['peak_reserved_mib_max'])} | {fmt(co/1000 if num(co) else None,1)} |")
 return L
def markdown(S):
 L=["# P19 — Cross-renderer generality (frozen proxies, zero new coding)","",
 "## Scientific contract",
 "- 12 exact P16 unseen tasks, source CVM proxies 9/12, BAM proxies 12/12. Three historical CVM non-deliveries are retained as zero in delivery-adjusted objective and strict pass; valid-only scores and appearance never impute missing videos.",
 "- Wan official P7 Fun 1.565B checkpoint, 832×480, 81 frames at 16fps, native 50-step FlowMatchEuler shift=5, guidance 6, seed42. Pure uses the same checkpoint with the native None control/reference/CLIP path (verified initial latent hash identical across all 33 arms). No separately trained T2V baseline or black-image pseudo-control.",
 "- Both coding arms use actual metric depth from the exact frozen executable scene (not a monocular depth estimator). P7 near-white/far-black percentile mapping retained. Five sampled actual RGB source frames per scene are checked against frozen encoded proxies; measurement hook does not alter the visible RGB render.",
 "- Eden official P7 5.012B RGB 4-step, 1280×704, 121 frames at 24fps, same original RGB proxy and its actual first decoded frame. Native official checkpoint's Proxy-DINO requires video_context, and use_image_condition=true; no validated unconditional pure arm. No fake zero-tensor arm. All NEW renderer prompts are identical raw user prompts, no BAM color legend or external style mosaic. Historical H3 P16 uses matched Full20 mosaic and its frozen prompt protocol; between-renderer absolute scores are descriptive, not an identical-conditioning comparison.",
 "- All 12 P17 scenes and their 5 source arms reused byte-for-byte (geometry/camera/ID masks and source manipulation verification from P17). Eden's own first-frame condition also changes when the RGB factor changes, so this is a single source-visual-factor intervention, not a decomposition of its two conditioning inputs. No proxy rerender or new coding. Paired bootstrap 10,000 resamples of task/scene IDs, seed42 percentile 95% intervals; no multiple-comparison adjustment.","",
 "## A / B1. 3 independent renderers, Unseen Holdout-12"]
 for k in ("all12","common9","Spatial","Motion","Count"):
  q=S["holdout"][k];L+=["",f"### {k} (n={q['n']} tasks)",*table(q["groups"])]
 L+=["","### Paired differences within each renderer (BAM minus comparator)","| Scope | Renderer | Comparator | Objective Δ [95% CI]; W/T/L | Strict rate Δ | Appearance Δ | Nature Δ |","|---|---|---|---|---|---|---|"]
 for scope in ("all12","common9"):
  for rend,q in S["holdout"][scope]["paired"].items():
   for k in ("cvm_to_bam","pure_to_bam"):
    if k not in q:continue
    z=q[k];L.append(f"| {scope} | {rend} | {k.split('_')[0]} | {pm(z['objective'])} | {pm(z['strict_rate'])} | {pm(z['appearance'])} | {pm(z['naturalness'])} |")
 L+=["","### Renderer cost and conditioning diagnostics","| Renderer | Arm | mean inference s | mean service s | mean model load s | max torch reserved GiB | max NVML GiB | Depth CPU s (incl QA/encode) | RGB MAE | pixels within10 |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for r,t in S["holdout"]["all12"]["groups"].items():
  for a,z in t.items():
   d=z.get("pixel_copy_diagnostic") or {};L.append(f"| {r} | {a} | {fmt(z['renderer_inference_s_mean'],1)} | {fmt(z['renderer_service_s_mean'],1)} | {fmt(z['model_load_s_mean'],1)} | {gib(z['peak_reserved_mib_max'])} | {gib(z['nvml_peak_mib_max'])} | {fmt(z['depth_cpu_s_mean'],1)} | {fmt(d.get('rgb_proxy_mae_0_255'),2)} | {fmt(d.get('fraction_pixels_all_channels_within_10'),3)} |")
 L+=["",f"- Frozen Holdout known coding compression = {S['known_token_compression']:.2f}× (same coding costs across all backbones, no duplicate billed calls). Known input+output sum, cached/reasoning subsets remain inherited from P16. New coding calls/tokens = 0. CVM includes all three real coding failures; historical unknown-usage attempts remain unknown.",
 "- Native inference timing differs by adapter: Wan 50-step pipeline incl decode; Eden engine.generate; H3 historical generation phase. Service not queue wait; Eden excludes measured model loading, Wan resident weights. Max VRAM is measured per-worker torch peak; NVML sampled physical card memory separately, historical unavailable fields NA. Depth CPU timings include replay+RGB QA and lossless encode; Eden first-frame extraction is CPU preprocessing not timed separately.",
 "- RGB MAE / close-pixel diagnostic repeats P7 normalized-time samples (8 frames at 320×184) against the original proxy. Low MAE/high close-pixel fraction indicates proxy appearance carryover, not evidence of realistic video synthesis or physical correctness. This is especially important when interpreting Eden's strong structural scores.","",
 "## B2. P17 controlled source-fidelity ablation on EdenLive vs H3",
 "| Arm | CPU seconds (same bytes) | ratio vs A0 | Eden objective | Eden strict | Eden App | Eden Nat | H3 objective | H3 strict | H3 App | H3 Nat |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 a=S["ablation"]["groups"]
 for arm in ARMS:
  e=a["eden"][arm];h=a["h3"][arm];L.append(f"| {arm} | {fmt(e['cpu_seconds_mean'],2)} | {fmt(e['cpu_ratio_vs_A0_mean'],2)}× | {fmt(e['objective'])} | {e['strict']}/12 | {fmt(e['appearance_mean'])} | {fmt(e['naturalness_mean'],2)} | {fmt(h['objective'])} | {h['strict']}/12 | {fmt(h['appearance_mean'])} | {fmt(h['naturalness_mean'],2)} |")
 L+=["","### Paired scene bootstrap vs A0","| Renderer | Factor | Objective Δ [95% CI]; W/T/L | Appearance Δ | Naturalness Δ | Strict rate Δ | CPU s Δ |","|---|---|---|---|---|---|---|"]
 for rend,t in S["ablation"]["paired"].items():
  for arm,z in t.items():L.append(f"| {rend} | {arm} | {pm(z['objective'])} | {pm(z['appearance'])} | {pm(z['naturalness'])} | {pm(z['strict_rate'])} | {pm(z['cpu_seconds'])} |")
 L+=["","### Insight 1 falsification check"]
 for rend,t in S["ablation"]["paired"].items():
  for arm in ("A1_pbr","A2_shadow2048"):
   z=t[arm]["objective"];ci=z["ci95"];conclusion="positive interval: counterevidence to universal redundancy" if ci[0]>0 else "negative interval: harm supported in this cohort" if ci[1]<0 else "interval crosses zero: no reliable gain; not an equivalence proof"
   L.append(f"- {rend} {arm}: {pm(z)} — {conclusion}.")
 L+=["","### Appearance carryover: Eden vs source RGB, every factor","| Arm | RGB MAE /255 | close-pixel fraction |","|---|---:|---:|"]
 for arm in ARMS:
  d=a["eden"][arm]["pixel_copy_diagnostic"];L.append(f"| {arm} | {fmt(d['rgb_proxy_mae_0_255'],2)} | {fmt(d['fraction_pixels_all_channels_within_10'],3)} |")
 L+=["","## Boundaries and visual audit",
 "- Native renderers have different checkpoints, control modalities, temporal/spatial resolutions, VAE and scheduling. This validates reuse of procedural state and testing the source-input fidelity tradeoff, not identical latent low-pass laws or guaranteed structural/appearance improvement for every backbone.",
 "- P7 metric depth encodes the visible nearest geometric surfaces using double-sided mesh rasterization, not RGB shading/identity colors. It cannot transmit textual/material identity by itself; occlusion and fine temporal changes can be lost. Actual source replay was checked; perfect RGB parity is not proof of renderer conditioning effectiveness.",
 "- Eden uses a mandatory first frame from each input proxy; visual copy/CG retention must be disclosed, and no independent Eden text-only baseline is available under the frozen checkpoint. Do not count low-appearance proxy-like outputs as photorealism evidence.",
 "- Medium detector scores can favor simple or visibly colored proxies; report blind VLM task/Appearance and naturalness alongside objective. Single seed on these new renderer arms, n=12 per cohort; multiple seeds were tested only for H3 in P18. P17 12 scenes overlap six of P16 Holdout: these two experiments must not be pooled as independent tasks.",
 "- Real decoded frame figures and prescore temporal review sheets accompanying the report. No valid sample selected or rerendered by score. Any technical recovery explicitly preserved in receipts.",
 "", "## Completion and artifacts",
 f"- 114/114 new videos, {S['counts']['evaluations_passed']}/456 frozen evaluations. 5 smoke video samples are reused in the 114. Zero new Coding. Source and exact active weight SHA verified: {S['freeze']['historical_files']} historical files, {S['freeze']['model_files']} model/config files.",
 f"- GPU cleanup {S['cleanup']['status']}; all owned process identities gone {S['cleanup']['all_own_processes_gone']}; no foreign process signaled {S['cleanup']['foreign_processes_never_signaled']}. Release physical zero by card: {S['cleanup']['physical_zero_by_card']}.",
 "- Figures: `p19_cross_renderer_holdout_grid.png`, `p19_eden_insight1_ablation.png`.",
 "- Full per-task records in `p19_per_task.csv` and `p19_summary.json`.",""]
 return "\n".join(L)
def main():
 m=verify(gpu=True);cl=read(R/"cleanup.json");assert cl["status"]=="PASS" and cl["all_own_processes_gone"] and cl["foreign_processes_never_signaled"]
 q=read(X/"configs/eval_queue.json");n=sum(load(r["result"]).get("status")=="PASS" for r in q);assert n==len(q)==456
 hs,ab=read_rows(m);hh=hold_tables(hs,m);aa=ablation_tables(ab)
 t=hh["all12"]["groups"]["wan"];ratio=t["cvm"]["known_token_sum"]/t["bam"]["known_token_sum"]
 S={"stage":"P19","status":"PASS","at":now(),"scientific_complete":True,"freeze":read(R/"p19_freeze_verification.json"),"smoke":read(R/"p19_smoke_test.json"),"holdout":hh,"ablation":aa,"holdout_rows":hs,"ablation_rows":ab,"cleanup":cl,"known_token_compression":ratio,"zero_new_coding_calls":True,"counts":{"wan":33,"eden_holdout":21,"eden_ablation":60,"new_videos":114,"evaluations_passed":n,"logical_non_delivery":6},"bootstrap":{"samples":10000,"unit":"independent task or scene; all paired arms in each resample","seed":42},"renderer_parameters":m["model_parameters"],"eden_pure_arm":"unsupported frozen checkpoint","pixel_copy_diagnostic_basis":"P7 exact normalized 8-frame RGB MAE; descriptive not semantic quality"}
 rows=[]
 for cohort,rs in (("holdout",hs),("ablation",ab)):
  for r in rs:
   for key,z in r["methods"].items():
    row={"task":r["task"],"group":r["group"],"experiment":cohort,"prompt":r["prompt"],"arm_key":key}
    for k,v in z.items():
     if isinstance(v,(str,int,float,bool)) or v is None:row[k]=v
    row.update(objective_delivery_adjusted=score0(z),video_path=(z.get("video") or {}).get("path"),video_sha256=(z.get("video") or {}).get("sha256"),proxy_sha256=(z.get("proxy") or {}).get("sha256"))
    row.update(z.get("copy_diagnostic") or {});rows.append(row)
 assert len(rows)==216
 cols=["task","group","experiment","renderer","arm_key","arm","seed","prompt","generation_status","objective_delivery_adjusted","original_score","strict_pass","appearance","naturalness"]+sorted(set().union(*(x.keys() for x in rows))-{"task","group","experiment","renderer","arm_key","arm","seed","prompt","generation_status","objective_delivery_adjusted","original_score","strict_pass","appearance","naturalness"})
 with (R/"p19_per_task.csv").open("w",newline="") as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
 keys=[r+"_"+a for r in RENDERERS for a in ("cvm","bam")];labels=["H3 CVM","H3 BAM","Wan CVM","Wan BAM","Eden CVM","Eden BAM"]
 grid(hs,keys,labels,F/"p19_cross_renderer_holdout_grid.png","P19 | Unseen Holdout-12 | fixed-code cross-renderer comparison",cw=239)
 abfigure(ab,aa)
 write(R/"p19_summary.json",S);(R/"p19_cross_renderer_report.md").write_text(markdown(S),encoding="utf-8")
 # Full final checkpoint hashes (same active source weights) after GPU release.
 verify(gpu=True,full_models=True)
 write(R/"input_integrity.json",{"status":"PASS","at":now(),"history_files_verified":len(m["history_files"]),"model_files_byte_verified":len(m["model_files"]),"frozen_source_copies_sha256_verified":len(m["source_copies_sha256"]),"history_unchanged":True,"zero_new_coding":True})
 write(R/"stage_done.json",{"status":"PASS","stage":"P19","at":now(),"scientific_complete":True,"cleanup":"PASS","input_integrity":"PASS","counts":S["counts"],"summary_sha256":sha(R/"p19_summary.json"),"report_sha256":sha(R/"p19_cross_renderer_report.md"),"csv_sha256":sha(R/"p19_per_task.csv"),"figures":{str(f.relative_to(X)):sha(f) for f in F.glob("p19_*.png")}})
 print("P19 STAGE DONE",S["counts"],flush=True)
if __name__=="__main__":main()
