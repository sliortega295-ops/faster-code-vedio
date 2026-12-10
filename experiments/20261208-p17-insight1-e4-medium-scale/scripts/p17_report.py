"""CPU-only report: paired scene units, original frozen objective retained,
P10 protocol kept separate. No outcome-driven sample/arm selection."""
from common import *
from p17_contract import verify
from p17_independent import independent
from p17_prepare_gpu import font
import csv,statistics as st,math,itertools,textwrap
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=X/"reports";F=X/"artifacts/figures"
ARMS=("A0_base","A1_pbr","A2_shadow2048","A3_tex_fg","A4_tex_full","A5_low_contrast","A6_heavy_keep20")
SHORT=("Base","PBR","Shadow\n2048","FG\ntexture","Full\ntexture","Low\ncontrast","Heavy\nkeep20")
METRICS=("original_score","calibrated_score","independent_box_score","strict_pass","vlm_score","appearance","naturalness","cpu_seconds")
def num(v):return type(v) in (int,float) and math.isfinite(v)
def fmt(v,d=3):return f"{v:.{d}f}" if num(v) else "NA"
def mean(xs):
 a=[x for x in xs if num(x)];return st.mean(a) if a else None
def ci(xs):
 xs=np.asarray(xs,dtype=float)
 if len(xs)==0:return None
 rng=np.random.default_rng(20261208);b=xs[rng.integers(len(xs),size=(10000,len(xs)))].mean(1)
 return [float(v) for v in np.percentile(b,[2.5,97.5])]
def stat(xs):
 x=[v for v in xs if num(v)];return {"n":len(x),"mean":mean(x),"ci95":ci(x)}
def pull(j,k,v):
 p=R/k/(j["id"]+".json");z=load(p)
 if z.get("status")!="PASS":return None
 assert z["video_sha256"]==v["sha256"]
 return z["result"]
def assemble(m):
 jobs={(j["pilot"],j["method"]):j for j in read(X/"configs/render_jobs.json")};rows=[];a=read(R/"cpu_manipulation_audit.json");audit={x["id"]:x for x in a["rows"]}
 for c in m["rows"]:
  vals={}
  for arm in ARMS:
   j=jobs[c["id"],arm];rr=read(j["receipt"]);w=rr.get("worker",{});v=w.get("video") if rr["status"]=="PASS" else None
   if v:assert sha(v["path"])==v["sha256"]
   o=pull(j,"objective",v) if v else None;cal=pull(j,"objective_calibrated",v) if v else None;vlm=pull(j,"evaluation",v) if v else None;ap=pull(j,"style_eval",v) if v else None
   ind=independent(o,read(c["entry_path"])) if o else {}
   cpu=audit[c["id"]]["receipts"][arm];cr=read(cpu["path"])
   z={"job_id":j["id"],"keep":j["keep"],"generation_status":rr["status"],"video":v,"proxy":cr["video"],"original_score":o.get("score") if o else None,"strict_pass":(float(o["strict_pass"]) if o and type(o.get("strict_pass")) is bool else None),"calibrated_score":cal.get("score") if cal else None,"calibrated_pass":cal.get("strict_pass") if cal else None,"independent_box_score":ind.get("score"),"independent_box_pass":ind.get("strict_pass"),"vlm_score":vlm.get("score") if vlm else None,"vlm_pass":vlm.get("pass") if vlm else None,"appearance":ap.get("score") if ap else None,"naturalness":ap.get("naturalness") if ap else None,"final_review_reason":vlm.get("reason") if vlm else None,"appearance_reason":ap.get("reason") if ap else None,"objective_evidence":{k:o[k] for k in ("failure_diff","detected_frames","strict_frame_fraction","background_tracks","objects","direction_correct_fraction") if o and k in o},"calibrated_tracking_valid":cal.get("tracking_valid") if cal else None,"cpu_seconds":cpu["cpu_seconds"],"cpu_setup_warm_seconds":cpu["setup_warm_seconds"],"cpu_id_audit_seconds":cr["id_audit_seconds"],"h3_service_seconds":w.get("service_seconds"),"h3_generation_seconds":w.get("generation_seconds"),"h3_peak_vram_mib":w.get("torch_peak",{}).get("allocated_mib"),"actual_dit_nfe":len(w["step_trace"]) if v else None,"cpu_pixel_stats":audit[c["id"]]["pixel_stats"][arm],"proxy_receipt_sha256":cpu["sha256"],"reference_sha256":j["style_ref"]["sha256"],"render_prompt_sha256":c["render_prompt"]["sha256"],"fitted_ir_sha256":c["fitted_ir"]["sha256"]}
   vals[arm]=z
  for z in vals.values():z["cpu_ratio_vs_A0"]=z["cpu_seconds"]/vals["A0_base"]["cpu_seconds"]
  assert len({z["fitted_ir_sha256"] for z in vals.values()})==len({z["reference_sha256"] for z in vals.values()})==len({z["render_prompt_sha256"] for z in vals.values()})==1
  rows.append({"task":c["id"],"cohort":c["cohort"],"group":{"spatial_relationships":"Spatial","motion_binding":"Motion","generative_numeracy":"Count"}[c["category"]],"prompt":c["prompt"],"arms":vals,"cpu_source_gate":audit[c["id"]]})
 return rows
def aggregate(rows,arm):
 q=[r["arms"][arm] for r in rows];n=len(q);z={"planned":n,"delivered":sum(v["generation_status"]=="PASS" for v in q),"strict_pass_count":sum(v["strict_pass"]==1 for v in q)}
 for k in (*METRICS,"cpu_ratio_vs_A0","h3_service_seconds","h3_generation_seconds","h3_peak_vram_mib","cpu_setup_warm_seconds"):z[k]=stat([v[k] for v in q])
 z["delivery_adjusted_objective"]=stat([v["original_score"] if num(v["original_score"]) else 0 for v in q])
 z["calibrated_invalid_or_missing_zero_sensitivity"]=stat([v["calibrated_score"] if num(v["calibrated_score"]) else 0 for v in q])
 return z
def pair(rows,base,new,k):
 a,b=[],[]
 for r in rows:
  x=r["arms"][base];y=r["arms"][new]
  if k=="delivery_adjusted_objective":u,v=x["original_score"] or 0.,y["original_score"] or 0.
  elif k=="strict_delivery":u,v=float(x["strict_pass"]==1),float(y["strict_pass"]==1)
  else:u,v=x.get(k),y.get(k)
  if num(u) and num(v):a.append(u);b.append(v)
 if not a:return {"n":0,"base":None,"new":None,"delta":None,"ci95":None,"W":0,"T":0,"L":0}
 d=np.array(b)-np.array(a)
 z={"n":len(d),"base":mean(a),"new":mean(b),"delta":float(d.mean()),"ci95":ci(d),"W":int((d>1e-9).sum()),"T":int((np.abs(d)<=1e-9).sum()),"L":int((d<-1e-9).sum()),"sign":"positive = new minus base; CPU positive means slower"}
 if k=="cpu_seconds":
  rat=np.asarray(b)/np.asarray(a);z["paired_ratio"]={"mean":float(rat.mean()),"ci95":ci(rat)}
 return z
def cross_study(m,groups,paired):
 p=Path(m["p10_comparison_source"]);assert sha(p)==m["history_files"][str(p)]["sha256"]
 s=read(p);x={"p10":{"planned":s["planned"],"generated":s["generated"],"scope":"E1 8 blocks, E2 8 (separate 4 identity), E3 3, E4 6 CVB families; two seeds; separate no/with independent style reference","gate":s["gate"],"E1":s["E1"],"E2":s["E2"],"E3":s["E3"],"E3_blind":s["E3_blind"],"E4":s["E4"],"identity":s["identity"]},"p17":{"scope":"12 frozen benchmark IRs (6 Dev, 6 Holdout), 1 seed, identical task-specific Full20 mosaic; objective at task level; A6 compound intervention","arms":groups["All"]},"factor_table":[],"never_pooled":True}
 for old,new in (("F_pbr","A1_pbr"),("F_shadow2048","A2_shadow2048"),("F_tex","A3_tex_fg")):
  for ref in (False,True):
   a=next(r for r in s["E4"] if r["reference"]==ref and r["factor"]=="B0");b=next(r for r in s["E4"] if r["reference"]==ref and r["factor"]==old)
   p10={k:{"base":a["blind"][k]["mean"],"new":b["blind"][k]["mean"],"delta":b["blind"][k]["mean"]-a["blind"][k]["mean"]} for k in ("appearance","structure","naturalness")}
   p10["cpu_ratio"]=b["cpu"]["ratio"]["mean"];p10["registration_coverage"]=b["metrics"]["condition_amplitude_ratio"]["valid_blocks"]
   p17={k:paired[f"All|A0_base|{new}|{k}"] for k in ("original_score","appearance","naturalness","cpu_seconds")}
   x["factor_table"].append({"factor":old,"p10_ref":ref,"p10":p10,"p17_arm":new,"p17":p17})
 return x
def csv_table(rows):
 out=[]
 for r in rows:
  for a,z in r["arms"].items():out.append({"task":r["task"],"cohort":r["cohort"],"group":r["group"],"prompt":r["prompt"],"arm":a,**{k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in z.items()}})
 cols=list(dict.fromkeys(k for r in out for k in r))
 with (R/"p17_per_scene.csv").open("w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(out)
def grid_frames(rows,path,representative=False):
 rr=([rows[i] for i in (0,2,4,6,8,10)] if representative else rows)
 lw,cw,rh,hh=280,245,168,80;im=Image.new("RGB",(lw+7*cw+12,hh+len(rr)*rh+28),"#f6f8fa");d=ImageDraw.Draw(im)
 d.text((12,8),"P17 | Real H3 frame 62 — matched scene, prompt, seed and style",font=font(24,True),fill="#193d56")
 for k,a in enumerate(ARMS):d.text((lw+k*cw+5,54),a,font=font(14,True),fill="#31596e")
 for i,r in enumerate(rr):
  y=hh+i*rh;d.rounded_rectangle((5,y,lw-5,y+rh-5),5,fill="white")
  d.text((12,y+6),r["task"]+" • "+r["cohort"],font=font(14,True),fill="#213d52")
  for k,line in enumerate(textwrap.wrap(r["prompt"],34)[:6]):d.text((12,y+28+k*15),line,font=font(12),fill="#4a6375")
  for j,a in enumerate(ARMS):
   z=r["arms"][a];x=lw+j*cw+3;d.rounded_rectangle((x,y,x+cw-5,y+rh-5),5,fill="white");v=z["video"]
   if v:
    assert sha(v["path"])==v["sha256"];q=Image.fromarray(frames(v["path"],[62])[0]);q.thumbnail((cw-12,130));im.paste(q,(x+3,y+4))
   else:d.text((x+8,y+65),"NO VIDEO",font=font(15,True),fill="#943e49")
   d.text((x+5,y+134),f"Obj {fmt(z['original_score'])} | App {fmt(z['appearance'])}",font=font(12,True),fill="#234b62")
   d.text((x+5,y+149),f"Nat {fmt(z['naturalness'],1)}/4 | "+("PASS" if z["strict_pass"]==1 else "NO PASS"),font=font(11),fill="#296c5c")
 d.text((12,im.height-22),"Frame 62 only; all task scores are the frozen full-video evaluation receipts. A6 changes fidelity AND keep.",font=font(12),fill="#48677c")
 im.save(path);return im
def figure(rows,groups):
 import matplotlib
 matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 from matplotlib.ticker import MaxNLocator
 plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
 g=groups["All"];fig,ax=plt.subplots(1,3,figsize=(15.8,3.9),constrained_layout=True)
 xx=np.arange(7);colors=["#2B647F","#E09337","#388F7E","#A66C95"]
 def line(axis,metric,label,col,scale=1.,shift=0):
  vv=[g[a][metric] for a in ARMS];ys=np.array([(z["mean"]/scale if z["mean"] is not None else np.nan) for z in vv])
  lo=np.array([(z["ci95"][0]/scale if z["ci95"] else np.nan) for z in vv]);hi=np.array([(z["ci95"][1]/scale if z["ci95"] else np.nan) for z in vv])
  axis.errorbar(xx+shift,ys,yerr=[np.maximum(0,ys-lo),np.maximum(0,hi-ys)],marker="o",markersize=5,linewidth=1.6,capsize=3,color=col,label=label)
 line(ax[0],"delivery_adjusted_objective","Objective",colors[0],shift=-.08);line(ax[0],"strict_pass","Strict pass fraction",colors[2],shift=.08)
 ax[0].set_title("Structure (non-VLM)",loc="left",weight="bold");ax[0].set_ylim(-.02,1.04);ax[0].set_ylabel("Score / fraction")
 line(ax[1],"appearance","Appearance /1",colors[1],shift=-.08);line(ax[1],"naturalness","Naturalness /4 (normalized)",colors[3],scale=4.,shift=.08)
 ax[1].set_title("Appearance and naturalness",loc="left",weight="bold");ax[1].set_ylim(-.02,1.04)
 line(ax[2],"cpu_seconds","Render + capture + encode",colors[0]);ax[2].set_title("CPU proxy cost",loc="left",weight="bold");ax[2].set_ylabel("Seconds")
 for a in ax:
  a.set_xticks(xx,SHORT,fontsize=8);a.grid(axis="y",alpha=.20);a.legend(frameon=False,loc="best",fontsize=9);a.yaxis.set_major_locator(MaxNLocator(6))
 fig.suptitle("A   Controlled rendering fidelity on 12 independent scenes · paired cohort, scene-bootstrap 95% CI",weight="bold",fontsize=13)
 p=F/"p17_panel_a.png";fig.savefig(p,dpi=150,bbox_inches="tight",facecolor="white");plt.close(fig)
 b=grid_frames(rows,F/"p17_h3_real_frame62_grid.png",False)
 b2=grid_frames(rows,F/"p17_panel_b.png",True)
 a=Image.open(p).convert("RGB");w=max(a.width,b2.width);size=lambda im:im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS) if im.width!=w else im
 a=size(a);b2=size(b2);out=Image.new("RGB",(w,a.height+b2.height+38),"white");out.paste(a,(0,0));d=ImageDraw.Draw(out);d.text((14,a.height+7),"B   Real H3 outputs (six preselected representative scenes)",font=font(24,True),fill="#173754");out.paste(b2,(0,a.height+38));out.save(F/"p17_insight1_summary.png")
def report(s):
 g=s["groups"];p=s["paired"];x=s["cross_study"];rows=s["rows"]
 fmt_ci=lambda z:fmt(z["mean"])+(" ["+", ".join(fmt(v) for v in z["ci95"])+"]" if z["ci95"] else "")+f" (n={z['n']})"
 lines=["# P17 · Insight 1: controlled visual rendering fidelity, 12 real benchmark scenes",
 f"**{s['status']}**. Frozen IR/camera/trajectory and identical per-scene Full20-Mosaic. Twelve pre-registered scenes (6 P15 Dev, 6 P16 Holdout; 4 each Spatial/Motion/Count). Seven fresh CPU proxies per scene, no new Coding (zero calls). Seed=42, H3 20-step ref2va; A0–A5 keep=5, A6 keep=20.",
 "All seven arms share the exact fitted geometry, camera, events and original frozen render prompt (including semantic-color legend). The original finite neutral RGB floor geometry is retained when present, but panel/seam texture is removed from A0. A3 texture is exact frozen foreground motif; A4 adds only floor/backdrop texture. A1 includes PBR/environment reflections under matched key/hemi/fill. A5 is foreground monochrome and deterministic contrast compression; its unchanged text legend may conflict with actual colors. A6 is a combined intervention, not a separately identified causal effect of keep or heavy CG.",
 "",
 "## 1. Frozen cohort and CPU manipulation gate",
 f"- Input hashes verified: {s['input_integrity']['history_files']} historical files, {s['input_integrity']['local_copy_files']} exact copies. CPU {s['cpu_gate']['verified_proxies']}/84, {s['cpu_gate']['exact_framewise_pose_and_id_checks']} frame pose/ID hash comparisons; all 12×7 exact geometry, camera, ID-buffer invariant. H3 outputs / original / calibrated / VLM / appearance counts: {s['counts']}.",
 "- The pixel test uses actual uncompressed RGB samples and exact shared ID buffers. PBR luminance delta, darkened shadow pixels, foreground-vs-background texture isolation, and low-contrast edge drop measured independently. IDs use half-resolution direct raster, no material or light dependence. Source runtime = original frozen v4.2 plus isolated P17 visual-only extension. All 124 RGB renders plus PNG transport/encode timed; mask audit and model/browser warmup separate.",
 "| Scene | Split | A1 FG abs luma Δ | A2 shadow dark pixels (>4 luma) | A3 FG Δ | A3 BG Δ | A4 BG Δ vs A3 | A4 FG Δ vs A3 | A5 edge ratio |",
 "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
 for r in rows:
  a=r["cpu_source_gate"];q=a["pixel_stats"];lines.append(f"| {r['task']} | {r['cohort']} | {fmt(q['A1_pbr']['fg_mean_abs_luma_delta'])} | {q['A2_shadow2048']['shadow_darkened_pixels_4luma']} | {fmt(q['A3_tex_fg']['fg_mean_abs_rgb_delta'])} | {fmt(q['A3_tex_fg']['bg_mean_abs_rgb_delta'])} | {fmt(q['A4_tex_full']['bg_abs_rgb_delta_vs_A3'])} | {fmt(q['A4_tex_full']['fg_abs_rgb_delta_vs_A3'])} | {fmt(a['silhouette_contrast_ratio_A5_A0'])} |")
 lines+=["","## 2. Primary 12×7 controlled results (mean [95% CI], independent scenes)","| Arm | Delivered | Original all-planned objective | Calibrated valid | Independent box | Strict | Blind VLM | Appearance /1 | Naturalness /4 |","|---|---:|---|---|---|---:|---|---|---|"]
 for k in ARMS:
  z=g["All"][k];lines.append(f"| {k} | {z['delivered']}/12 | {fmt_ci(z['delivery_adjusted_objective'])} | {fmt_ci(z['calibrated_score'])} | {fmt_ci(z['independent_box_score'])} | {z['strict_pass_count']}/12 | {fmt_ci(z['vlm_score'])} | {fmt_ci(z['appearance'])} | {fmt_ci(z['naturalness'])} |")
 lines+=["","Calibrated invalid tracking is NA, not silently zero. See JSON for explicit invalid/missing-zero sensitivity and valid coverage; original scorer remains primary.","","| Group | Arm | Objective | Calibrated valid (n) | Strict | App | Nat |","|---|---|---:|---:|---:|---:|---:|"]
 for gr in ("Spatial","Motion","Count"):
  for k in ARMS:
   z=g[gr][k];lines.append(f"| {gr} | {k} | {fmt(z['delivery_adjusted_objective']['mean'])} | {fmt(z['calibrated_score']['mean'])} ({z['calibrated_score']['n']}) | {z['strict_pass_count']}/4 | {fmt(z['appearance']['mean'])} | {fmt(z['naturalness']['mean'])} |")
 lines+=["","## 3. CPU render overhead / H3 service (not total shared scheduling wall)","| Arm | CPU seconds [CI] | Paired CPU ratio vs A0 [CI] | Setup/warm s | H3 resident service s |","|---|---|---|---:|---:|"]
 for a in ARMS:
  z=g["All"][a];lines.append(f"| {a} | {fmt_ci(z['cpu_seconds'])} | {fmt_ci(z['cpu_ratio_vs_A0'])} | {fmt(z['cpu_setup_warm_seconds']['mean'])} | {fmt(z['h3_service_seconds']['mean'])} |")
 lines+=["","## 4. Paired differences (10,000 scene bootstrap draws; all pairs and subgroups)","No significance is inferred from failure to reject zero. No equivalence margin was pre-registered, so a CI crossing zero cannot prove that visual fidelity is redundant. Positive deltas are new-minus-base (CPU positive = slower). W/T/L counts use >1e-9, = within 1e-9, <−1e-9.","| Group | Base | New | Metric | n | Delta | 95% CI | W/T/L |","|---|---|---|---|---:|---:|---|---:|"]
 for k,z in p.items():
  if not z["n"]:continue
  gr,base,new,f=k.split("|");lines.append(f"| {gr} | {base} | {new} | {f} | {z['n']} | {fmt(z['delta'])} | [{', '.join(fmt(v) for v in z['ci95'])}] | {z['W']}/{z['T']}/{z['L']} |")
 lines+=["","## 5. P10–P17 cross-study synthesis (separate cohorts, separate protocols)",
 "P10 sealed 512/512 (E1/E2/E3/E4 + separate identity examples), E4 n=6 official CVB scene families and 2 seeds, reference absent/present as independent abstract style. P17 84 fresh outputs, n=12 T2V-CompBench frozen fitted IRs and one seed, exact task-specific Full20 style. No numerical pooling: P10 E4 blind appearance/structure are /4; P17 objective is non-VLM /1 and appearance composite /1. Comparison is directional, not same estimand.",
 "| Probe | P10 evidence | P17 contribution and boundary |","|---|---|---|",
 "| E1 scale | keep5 position match 0.028 → 0.457 (16→96 px); event IoU 0.024→0.298 (2→16f). Complex scenes fail to establish universal 32px/8f threshold. | A5 manipulates actual contrast at fixed geometry and poses. It does not directly estimate a spatial/temporal threshold. |",
 "| E2 frequency | 8/16/32/64px valid registered pairs 0/0/1/0 of 16; cannot identify keep5 transfer law. | Procedural texture and PBR/shadow task-score comparisons test outcome sensitivity, not frequency-domain transfer. |",
 "| E3 keep | keep20 signed gain 0.617 at 8px and 0.957 at 64px; keep5 insufficient registration for those comparisons. | A6 compound high-fidelity + keep20; not a standalone keep effect, nor frequency transfer. |",
 "| Identity | P10 detailed/simplified variants both 1.000 identity presence across 4 blocks in that rubric. | P17 geometry fixed, cannot test removal of identity-defining silhouette details. |",
 "| E4 | Six real CVB scenes, single visual factors; source manipulation valid, output registration insufficient; task-style blind scores + CPU cost available. | Twelve independent real benchmark scenes, same frozen layout, non-VLM task metrics. |",
 "",
 "| Factor | P10 ref | P10 App /4 Δ | P10 Struct /4 Δ | P10 CPU ratio | P17 Obj Δ [CI] | P17 App /1 Δ [CI] | P17 CPU ratio |","|---|---|---:|---:|---:|---|---|---:|"]
 for z in x["factor_table"]:
  a=z["p10"];b=z["p17"];o=b["original_score"];ap=b["appearance"];c=b["cpu_seconds"]
  lines.append(f"| {z['factor']} → {z['p17_arm']} | {'with' if z['p10_ref'] else 'no'} | {fmt(a['appearance']['delta'])} | {fmt(a['structure']['delta'])} | {fmt(a['cpu_ratio'])} | {fmt(o['delta'])} {o['ci95']} | {fmt(ap['delta'])} {ap['ci95']} | {fmt(c.get('paired_ratio',{}).get('mean'))} |")
 lines+=["","P10 Part1 remained HOLD_PART2 (E1/E2 direction/coverage gate), and no Part2 is implied by this result. Scientific scope: renderer-effective visual conditioning, not a universal linear low-pass law. Source proxies, effect levels, and evaluation mechanisms differ between stages.",
 "","## 6. Per-scene original evidence (no replacement)"]
 for r in rows:
  lines+=[f"### {r['task']} · {r['cohort']} · {r['group']}",r["prompt"],"| Arm | Objective | Calibrated | Strict | App | Nat | CPU s |","|---|---:|---:|---:|---:|---:|---:|"]
  for a,z in r["arms"].items():lines.append(f"| {a} | {fmt(z['original_score'])} | {fmt(z['calibrated_score'])} | {'PASS' if z['strict_pass']==1 else 'NO PASS'} | {fmt(z['appearance'])} | {fmt(z['naturalness'])} | {fmt(z['cpu_seconds'],2)} |")
  for a,z in r["arms"].items():lines.append(f"- {a}: objective diagnostic {json.dumps(z['objective_evidence'],ensure_ascii=False)}. Blind task: {z['final_review_reason']}. Appearance: {z['appearance_reason']}.")
 lines+=["","## 7. Limitations and safeguards","Single seed, 12 paired scenes stratified from already established cohorts, not a new prompt-generalization study. These are interventions on RGB fidelity at fixed compiled geometry, not changes to the quality of the coding model/IR itself. A6 is a compound arm. A5 changes color relative to unchanged legend. For motion, loss of static background features can reduce tracker validity; distinguish metrics from semantic or raw-motion failures. High-quality source labels or shadows do not guarantee any identity, layout or photorealistic outcome. All failed, non-monotonic and adverse results retained.","",
 f"Cleanup: {s['cleanup']['status']}; all own processes gone: {s['cleanup']['all_own_processes_gone']}; foreign never signaled: {s['cleanup']['foreign_processes_never_signaled']}; leased {s['cleanup']['leased_cards']}, permanent exclusions GPU 0/6. Input integrity {s['input_integrity']['status']}."]
 if s.get("visual_audit"):lines+=["","## 8. Score-grounded visual audit",Path(s["visual_audit"]["path"]).read_text()]
 (R/"p17_insight1_report.md").write_text("\n".join(lines)+"\n")
def main():
 m=verify(gpu=True);rows=assemble(m);groups={};pairs={}
 for gr in ("All","Spatial","Motion","Count"):
  rr=rows if gr=="All" else [r for r in rows if r["group"]==gr]
  groups[gr]={a:aggregate(rr,a) for a in ARMS}
  for base,new in [(ARMS[0],a) for a in ARMS[1:]]+[("A4_tex_full","A3_tex_fg")]:
   for k in (*METRICS,"delivery_adjusted_objective","strict_delivery"):
    pairs[f"{gr}|{base}|{new}|{k}"]=pair(rr,base,new,k)
 c=read(R/"cleanup.json");a=read(R/"cpu_manipulation_audit.json");em=read(R/"eval_matrix.json")
 counts={"planned":84,"generated":sum(z["generation_status"]=="PASS" for r in rows for z in r["arms"].values())}
 for k in ("objective","objective_calibrated","evaluation","style_eval"):
  counts[k]=sum(load(p).get("status")=="PASS" for p in (R/k).glob("*.json"))
 comp=counts["generated"]==84 and all(counts[a]==84 for a in ("objective","objective_calibrated","evaluation","style_eval"))
 integ={"status":"PASS","at":now(),"history_files":len(m["history_files"]),"local_copy_files":len(m["stage_input_copies_sha256"]),"manifest_sha256":sha(X/"configs/p17_scenes_manifest.json"),"no_history_modification":True}
 write(R/"input_integrity_final.json",integ)
 s={"stage":"P17","status":"PASS" if comp and c["status"]=="PASS" else "PARTIAL","at":now(),"scientific_complete":comp,"counts":counts,"rows":rows,"groups":groups,"paired":pairs,"cross_study":cross_study(m,groups,pairs),"cpu_gate":{k:v for k,v in a.items() if k!="rows"},"cleanup":c,"input_integrity":integ,"bootstrap":{"draws":10000,"seed":20261208,"unit":"paired independent scene; no frame-level pseudoreplication"},"no_new_coding":True}
 va=R/"posthoc_visual_diagnosis.md"
 if va.exists():s["visual_audit"]={"path":str(va),"sha256":sha(va)}
 write(R/"p17_summary.json",s);csv_table(rows);figure(rows,groups);report(s)
 write(R/"stage_done.json",{"stage":"P17","status":s["status"],"at":now(),"scientific_complete":comp,"counts":counts,"input_integrity":integ["status"],"cleanup":c["status"],"summary_sha256":sha(R/"p17_summary.json"),"report_sha256":sha(R/"p17_insight1_report.md"),"figure_sha256":sha(F/"p17_insight1_summary.png"),"visual_audit_included":bool(s.get("visual_audit"))})
 print("P17 SEALED",s["status"],counts,flush=True)
if __name__=="__main__":main()
