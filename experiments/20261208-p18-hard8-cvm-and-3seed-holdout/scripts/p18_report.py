"""P18 CPU-only report. Historical seed42 and proxy coding stay frozen.
Task-cluster bootstrap samples 12 task identities, not 36 dependent slots."""
from common import *
from p18_contract import verify
from p18_frozen_metrics import *
from p18_visual import grid,NAMES
import copy,csv,statistics as st
import numpy as np
R=X/"reports";A=("pure","cvm","bam");MAIN=A+("full_system",)
SEEDS=(42,1024,2027)
def score0(z):return z["original_score"] if num(z.get("original_score")) else 0.
def delivered(z):return z.get("generation_status")=="PASS"
def complete_eval(j,z):
 if not delivered(z):return
 assert num(z["original_score"]) and type(z["strict_pass"]) is bool and num(z["appearance"]) and num(z["naturalness"]) and num(z["vlm_score"]),j["id"]
def fill_service(z,first,style):
 # Missing historical preprocessing time is never fabricated or mistaken
 # for a known zero. Report service on their historical recorded basis.
 vals=[first,z.get("coding_wall_s")]
 if num(style):vals.append(style)
 if delivered(z):vals.append(z["h3_service_s"])
 serv=addall(vals);z.update(first_round_s=first,style_preprocess_s=style,service_sum_s=serv if delivered(z) else None,incurred_service_s=serv,service_excludes_unknown_style_time=not num(style),total_dit_nfe=20+20*delivered(z))
 return z
def code_from(z):
 # Fixed coded proxy/token accounting (deployment cost). New coding work
 # is exactly zero for both new seeds; these columns are inherited, not billed.
 fields=("coding_status","coding_tokens","token_input","token_cached","token_output","token_reasoning","token_calls","unknown_core_usage_calls","complete_usage","token_coverage","coding_wall_s","coding_llm_s","coding_cpu_union_s","coding_llm_cpu_overlap_s","coding_other_s","proxy_cpu_wall_s","proxy","fitted_ir","coding_receipt","interaction_rounds","code_edit_turns","non_edit_turns","coding_error","cost_basis")
 return {k:z[k] for k in fields if k in z}
def all_rows(m):
 old15=read(m["P15_summary"]["path"])["rows"];old16=read(m["P16_summary"]["path"])["rows"];hh={c["id"]:c for c in m["hard"]};hold={c["id"]:c for c in m["holdout"]}
 jobs={(j["pilot"],j["method"],j["seed"]):j for j in read(X/"configs/render_jobs.json")}
 master=[];seedrows={};hard=[];pure=r=None
 for r in old15:
  p=r["task"];z=r["methods"]
  if p in hh:
   c=hh[p];j=jobs[p,"cvm_hard",42];cv=score_job(c,j);cv.update(cvm_cost(j));complete_eval(j,cv)
   # P15 records its own matched Full20 first-round timing; same reference
   # bytes here. If style CPU duration isn't recorded, disclose lower bound.
   fill_service(cv,z["pure"]["h3_service_s"],z["full"].get("style_preprocess_s"))
   cv["mosaic_sha256"]=j["style_ref"]["sha256"];cv["timing_basis"]="P18 measured coding + H3 resident service + P15 frozen source Pure20 service; separate known style CPU time if recorded"
   if delivered(cv):
    e=rr(R/"evaluation"/(j["id"]+".json"),cv["video"])
    cv["evaluation_evidence"]={k:e[k] for k in ("failure_tags","objective","raw_correct","dependency_correct","question_count","raw_mean_0_3","single","multi","video_choice") if k in e}
   row={"task":p,"group":r["group"],"cohort":"Hard","difficulty":"Hard","benchmark":c["benchmark"],"prompt":r["prompt"],"seed":42,"methods":{"pure":z["pure"],"cvm":cv,"bam":z["full"],"full_system":z["integrated"]}}
   hard.append(row)
  else:
   assert r["difficulty"]=="Medium" and z["cvm"] is not None
   row={"task":p,"group":r["group"],"cohort":"Dev","difficulty":"Medium","prompt":r["prompt"],"seed":42,"methods":{"pure":z["pure"],"cvm":z["cvm"],"bam":z["full"],"full_system":z["integrated"]}}
  master.append(row)
 for r in old16:
  p=r["task"];z=r["methods"];c=hold[p]
  row={"task":p,"group":r["group"],"cohort":"Holdout","difficulty":"Medium","prompt":r["prompt"],"seed":42,"methods":{"pure":z["pure"],"cvm":z["cvm"],"bam":z["bam"],"full_system":z["route_draft"]}}
  master.append(row);seedrows[42,p]={**row,"methods":{a:z[a] for a in A},"historical":True,"new_coding_calls":0}
  for s in m["new_seeds"]:
   znew={}
   jp=jobs[p,"pure",s];q=score_job(c,jp);complete_eval(jp,q);q.update(zero_cost(),total_dit_nfe=20,service_sum_s=q["h3_service_s"],incurred_service_s=q["h3_service_s"],new_coding_calls=0);znew["pure"]=q
   for a in ("cvm","bam"):
    j=jobs[p,a,s];q=score_job(c,j);complete_eval(j,q);q.update(code_from(z[a]))
    q.update(new_coding_calls=0,reused_proxy=True,fixed_coding_cost_from_seed42=True)
    fill_service(q,znew["pure"]["h3_service_s"],j["style_ref"]["cpu_seconds"])
    if a=="cvm" and c["frozen_coding"]["cvm"]["status"]=="FAIL":assert q["generation_status"]=="SKIP" and q["coding_status"]=="FAIL" and not q["video"]
    znew[a]=q
   seedrows[s,p]={"task":p,"group":r["group"],"cohort":"Holdout","difficulty":"Medium","prompt":c["prompt"],"seed":s,"historical":False,"new_coding_calls":0,"methods":znew}
 assert len(master)==32 and len(hard)==8 and len(seedrows)==36 and len({r["task"] for r in master})==32
 return master,hard,[seedrows[s,c["id"]] for s in SEEDS for c in m["holdout"]]
METRICS=("calibrated_score","independent_box_score","vlm_score","appearance","naturalness","coding_tokens","token_input","token_cached","token_output","token_reasoning","coding_wall_s","coding_llm_s","proxy_cpu_wall_s","coding_other_s","h3_service_s","service_sum_s","incurred_service_s","total_dit_nfe","unknown_core_usage_calls","interaction_rounds","code_edit_turns","non_edit_turns")
def agg(rows,a):
 q=[r["methods"][a] for r in rows];n=len(q);assert n
 score=[z["original_score"] for z in q if num(z.get("original_score"))]
 r={"n":n,"delivered":sum(delivered(z) for z in q),"valid_score_n":len(score),"valid_score_mean":mean(score),"delivery_adjusted_score":sum(score)/n,"strict_pass":sum(z.get("strict_pass") is True for z in q),"strict_rate":sum(z.get("strict_pass") is True for z in q)/n,"unscored_delivered":sum(delivered(z) and not num(z.get("original_score")) for z in q)}
 for f in METRICS:
  vals=[z.get(f) for z in q if num(z.get(f))];r[f+"_mean"]=mean(vals);r[f+"_n"]=len(vals)
 r["known_coding_tokens_sum"]=sum(z["coding_tokens"] for z in q if num(z.get("coding_tokens")))
 r["unknown_usage_calls_reported_sum"]=sum(z.get("unknown_core_usage_calls") or 0 for z in q)
 r["usage_coverage_case_n"]=sum("unknown_core_usage_calls" in z for z in q)
 return r
def boot(a,seed=42):
 a=np.asarray(a,dtype=float);assert a.ndim==1 and len(a)>0
 rng=np.random.default_rng(seed);vals=a[rng.integers(len(a),size=(10000,len(a)))].mean(axis=1)
 return [float(x) for x in np.quantile(vals,[.025,.975])]
def get(z,metric):
 if metric=="objective":return score0(z)
 if metric=="strict":return float(z.get("strict_pass") is True)
 return z.get(metric)
def cluster_values(rows,a,metric,seeds=SEEDS):
 d={}
 for r in rows:
  x=get(r["methods"][a],metric);d.setdefault(r["task"],{})[r["seed"]]=x
 # For appearance/other valid-only means, require the full chosen
 # seed cluster. Report n for valid clusters instead of inventing zeros.
 return {pid:float(np.mean([v[s] for s in seeds])) for pid,v in d.items() if all(s in v and num(v[s]) for s in seeds)}
def pair(rows,base,new,metric,seeds):
 a=cluster_values(rows,base,metric,seeds);b=cluster_values(rows,new,metric,seeds);ids=sorted(a.keys()&b.keys())
 if not ids:return {"n_tasks":0,"delta":None,"ci95":None}
 v=np.asarray([b[i]-a[i] for i in ids]);return {"n_tasks":len(ids),"cluster_seeds":list(seeds),"base":mean([a[i] for i in ids]),"new":mean([b[i] for i in ids]),"delta":float(v.mean()),"ci95":boot(v),"wins":int((v>1e-9).sum()),"ties":int((abs(v)<=1e-9).sum()),"losses":int((v< -1e-9).sum()),"ids":ids}
def robustness(rows,m):
 common={c["id"] for c in m["holdout"] if c["frozen_coding"]["cvm"]["status"]=="PASS"};assert len(common)==9
 out={}
 for name,data in (("all12",rows),("common9",[r for r in rows if r["task"] in common])):
  ns=len(data)//3
  assert {r["seed"] for r in data}==set(SEEDS) and all(sum(r["seed"]==s for r in data)==ns for s in SEEDS)
  per={str(s):{a:agg([r for r in data if r["seed"]==s],a) for a in A} for s in SEEDS}
  pooled={};pairs={};metrics=("objective","strict","appearance","naturalness","calibrated_score","independent_box_score","vlm_score")
  for arm in A:
   q=agg(data,arm);q["task_seed_slots"]=len(data);q["independent_tasks"]=ns;q["seed_statistics"]={}
   for f in metrics:
    k={"objective":"delivery_adjusted_score","strict":"strict_rate"}.get(f,f+"_mean")
    vals=[per[str(s)][arm][k] for s in SEEDS];clus=cluster_values(data,arm,f)
    q["seed_statistics"][f]={"per_seed":vals,"mean":mean(vals),"sample_std":st.stdev(vals) if all(num(v) for v in vals) else None,"task_cluster_mean":mean(list(clus.values())),"task_cluster_ci95":boot(list(clus.values())) if clus else None,"cluster_n":len(clus)}
   pooled[arm]=q
  for base in ("cvm","pure"):
   pairs[base+"_to_bam"]={f:pair(data,base,"bam",f,SEEDS) for f in metrics}
   pairs[base+"_to_bam"]["per_seed"]={str(s):{f:pair([r for r in data if r["seed"]==s],base,"bam",f,(s,)) for f in metrics} for s in SEEDS}
   pairs[base+"_to_bam"]["bam_beats_every_seed"]=all(per[str(s)]["bam"]["delivery_adjusted_score"]>per[str(s)][base]["delivery_adjusted_score"] for s in SEEDS)
  out[name]={"tasks":ns,"per_seed":per,"pooled":pooled,"paired":pairs}
 return out
def master_tables(rows):
 groups={"Dev12":[r for r in rows if r["cohort"]=="Dev"],"Holdout12":[r for r in rows if r["cohort"]=="Holdout"],"Medium24":[r for r in rows if r["difficulty"]=="Medium"],"Hard8":[r for r in rows if r["difficulty"]=="Hard"],"Dev20":[r for r in rows if r["cohort"]!="Holdout"],"Full32":rows}
 groups.update({g:[r for r in rows if r["group"]==g] for g in ("Spatial","Motion","Count","VGIF","PhyGen")})
 stats={};pairs={}
 for k,v in groups.items():
  stats[k]={a:agg(v,a) for a in MAIN};pairs[k]={}
  for base in ("cvm","pure"):
   for a in ("bam","full_system"):
    p={f:pair(v,base,a,f,(42,)) for f in ("objective","strict","appearance","naturalness")}
    valid=[r for r in v if num(r["methods"][base].get("original_score")) and num(r["methods"][a].get("original_score"))]
    p["common_valid_objective"]=pair(valid,base,a,"objective",(42,)) if valid else {"n_tasks":0}
    pairs[k][base+"_to_"+a]=p
 return stats,pairs
def chart(z):
 import matplotlib
 matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 from matplotlib.lines import Line2D
 # Main 12-task delivery-adjusted robustness; appearance valid-only.
 fig,ax=plt.subplots(1,3,figsize=(13.4,4.65));colors={"pure":"#627d98","cvm":"#b66c48","bam":"#087f73"};r=z["all12"]
 for i,(metric,title) in enumerate((("objective","Task objective (all 12)"),("strict","Strict pass (all 12)"),("appearance","Appearance (valid only)"))):
  a=ax[i]
  for j,k in enumerate(A):
   v=r["pooled"][k]["seed_statistics"][metric];xs=np.arange(3)+(j-1)*.065;c=colors[k];a.plot(xs,v["per_seed"],"o-",color=c,lw=1.5,ms=6,alpha=.92)
   x=3.25+(j-1)*.19;y=v["task_cluster_mean"];lo,hi=v["task_cluster_ci95"]
   a.errorbar(x,y,yerr=[[max(0,y-lo)],[max(0,hi-y)]],fmt="D",color=c,capsize=4,ms=6,lw=1.9)
   a.text(x, min(1.035,hi+.032+(j-1)*.018),f"{y:.2f}",fontsize=8,color=c,ha="center")
  a.set_title(title,weight="bold",fontsize=11);a.set_xticks([0,1,2,3.25],["42","1024","2027","3-seed\ncluster CI"]);a.set_ylim(-.035,1.10);a.set_xlim(-.35,3.75);a.grid(axis="y",alpha=.2);a.spines[["top","right"]].set_visible(False);a.set_ylabel("Score / rate" if i==0 else "")
 handles=[Line2D([0],[0],color=colors[k],marker="o",label=NAMES[k],lw=1.8) for k in A]
 fig.legend(handles=handles,loc="upper center",bbox_to_anchor=(.5,.92),ncol=3,frameon=False,fontsize=10)
 fig.suptitle("Unseen Holdout-12 | downstream seed robustness",x=.5,y=.995,fontsize=15,weight="bold")
 fig.text(.5,.02,"Frozen coding once; CVM missing 3 tasks = 0 for objective/pass; appearance uses 9 CVM / 12 others. Diamonds: 10,000 task-cluster bootstrap 95% CI.",ha="center",fontsize=9,color="#405060")
 fig.tight_layout(rect=(0,.075,1,.855));fig.savefig(X/"artifacts/figures/p18_holdout_3seed_robustness.png",dpi=200,bbox_inches="tight");plt.close(fig)
def table(a,keys=MAIN):
 # Keep actual valid-only denominator visible; no appearance imputation.
 lines=["| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k in keys:
  z=a[k];t=z["coding_tokens_mean"];lines.append(f"| {NAMES[k]} | {z['delivered']}/{z['n']} | {fmt(z['delivery_adjusted_score'])} | {fmt(z['valid_score_mean'])} ({z['valid_score_n']}) | {z['strict_pass']}/{z['n']} | {fmt(z['appearance_mean'])} ({z['appearance_n']}) | {fmt(z['naturalness_mean'],2)} | {fmt(t/1000 if num(t) else None,1)} | {fmt(z['coding_wall_s_mean'],1)} | {fmt(z['service_sum_s_mean'],1)} ({z['service_sum_s_n']}) | {fmt(z['total_dit_nfe_mean'],1)} |")
 return lines
def pm(z):
 ci=z.get("ci95")
 return f"{fmt(z.get('delta'))} [{fmt(ci[0])}, {fmt(ci[1])}]; {z['wins']}/{z['ties']}/{z['losses']} (n={z['n_tasks']})" if ci else "NA"
def markdown(S):
 lines=["# P18 — Hard-8 CVM parity & 3-seed unseen downstream robustness","",
 "## Scope and immutable contract",
 "- Exactly 8 new Hard coding attempts with byte-identical P9 36-file harness, 60-turn budget, Qwen3.8-27B; no Hard CVM benchmark answers in coding input. Legacy Medium admission tag is metadata only; Hard evaluation uses true VGIF/PhyGen labels.",
 "- Exactly 12 frozen Holdout tasks, coding once in P16. Two additional independent downstream seeds (1024, 2027) reuse all 21 delivered P16 proxies and the three explicit failed CVM Count cases. Seed 42 is reused, not regenerated. Each new seed regenerates native Pure20 and uses the corresponding same-seed Full20 mosaic for both coding arms. Fixed 20-step/keep=5; style all 20 steps. All failure slots retained.",
 "- Cost columns count known provider input + output (cached/reasoning subsets, not double-counted). Failed coding incurs real cost. Unknown usage / rejected calls disclosed; no imputation. Deployment coding cost repeated across seed slots for comparison, but P18 actual Holdout coding expenditure is zero. Service combines measured component intervals, not queue wait. Historic timing scope and missing style CPU time stay visible; no throughput claim from different shared-card configurations.",
 "- Original Medium detector score remains the primary non-VLM endpoint; Hard uses the frozen Qwen VGIF/ST-DAG or adapted PhyGen three-stage protocol. Mixed-task aggregate is descriptive only. Bootstrap unit is task, keeping all seeds within the same task cluster. 10,000 unstratified paired resamples, percentile 95% CI, fixed RNG 42. Strict fail/missing coding = 0; appearance and naturalness conditional on delivery/valid judgment.","",
 "## A. Hard-8 and complete seed-42 paper benchmark"]
 for g in ("Hard8","VGIF","PhyGen","Dev20","Dev12","Holdout12","Medium24","Full32","Spatial","Motion","Count"):
  lines+=["",f"### {g}",*table(S["master"][g])]
 lines+=["","### Hard-8 per-task results","| Task | Pure task | CVM task / coding | v4.2 task | Full system task | CVM known tokens | CVM active s | CVM turns / edits / other | Unknown core usage |","|---|---:|---|---:|---:|---:|---:|---:|---:|"]
 for r in S["hard_rows"]:
  z=r["methods"];c=z["cvm"];lines.append(f"| {r['task']} | {fmt(z['pure']['original_score'])} | {fmt(c['original_score'])} / {c['coding_status']} | {fmt(z['bam']['original_score'])} | {fmt(z['full_system']['original_score'])} | {c['coding_tokens']:,} | {fmt(c['coding_wall_s'],1)} | {c['interaction_rounds']}/{c['code_edit_turns']}/{c['non_edit_turns']} | {c['unknown_core_usage_calls']} |")
 lines+=["","### Paired primary task-score deltas at seed 42 (new − baseline; CI; W/T/L)","| Scope | BAM−CVM all | BAM−CVM common valid | BAM−Pure | Full system−CVM | Full system−Pure |","|---|---|---|---|---|---|"]
 for g in ("Hard8","VGIF","PhyGen","Dev20","Medium24","Full32"):
  q=S["master_pairs"][g];lines.append(f"| {g} | {pm(q['cvm_to_bam']['objective'])} | {pm(q['cvm_to_bam']['common_valid_objective'])} | {pm(q['pure_to_bam']['objective'])} | {pm(q['cvm_to_full_system']['objective'])} | {pm(q['pure_to_full_system']['objective'])} |")
 lines+=["","### Coding cost & latency receipts (Hard-8)","| Task | Input | Cached input | Output | Reasoning | Calls | LLM union s | CPU render union s | Other s | Failure / note |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
 for r in S["hard_rows"]:
  c=r["methods"]["cvm"];e=c.get("coding_error");msg=(str(e.get("message",e)) if isinstance(e,dict) else str(e or "Delivered"))[:180].replace("|","/").replace("\n"," ");lines.append(f"| {r['task']} | {c['token_input']} | {c['token_cached']} | {c['token_output']} | {c['token_reasoning']} | {c['token_calls']} | {fmt(c['coding_llm_s'],1)} | {fmt(c['coding_cpu_union_s'],1)} | {fmt(c['coding_other_s'],1)} | {msg} |")
 lines+=["","## B. Unseen Holdout-12 — 3-seed downstream robustness"]
 for scope in ("all12","common9"):
  q=S["robustness"][scope];lines+=["",f"### {scope} — {q['tasks']} frozen task identities"]
  for s in SEEDS:lines+=["",f"#### Seed {s}"+(" (P16 frozen)" if s==42 else " (new P18)"),*table(q["per_seed"][str(s)],A)]
  lines+=["","#### Pooled 3 seeds",*table(q["pooled"],A),"","| Method | Objective mean ± sample SD | Cluster 95% CI | Strict rate mean ± SD | Strict CI | Appearance mean ± SD | Appearance CI (task n) |","|---|---:|---:|---:|---:|---:|---:|"]
  def sd(z):
   return f"{fmt(z['mean'])} ± {fmt(z['sample_std'])}"
  def ci(z):return "["+", ".join(fmt(a) for a in z["task_cluster_ci95"])+"]" if z["task_cluster_ci95"] else "NA"
  for a in A:
   z=q["pooled"][a]["seed_statistics"];o,s,p=z["objective"],z["strict"],z["appearance"];lines.append(f"| {NAMES[a]} | {sd(o)} | {ci(o)} | {sd(s)} | {ci(s)} | {sd(p)} | {ci(p)} ({p['cluster_n']}) |")
  lines+=["","| Comparator | Seed42 Δ | Seed1024 Δ | Seed2027 Δ | Cluster-pooled paired Δ objective | Pooled strict Δ | Pooled appearance Δ | Beats every seed? |","|---|---:|---:|---:|---|---|---|---|"]
  for b in ("cvm","pure"):
   z=q["paired"][b+"_to_bam"];lines.append(f"| BAM − {NAMES[b]} | "+ " | ".join(fmt(z["per_seed"][str(s)]["objective"]["delta"]) for s in SEEDS)+f" | {pm(z['objective'])} | {pm(z['strict'])} | {pm(z['appearance'])} | {z['bam_beats_every_seed']} |")
  lines+=["","#### Frozen secondary evaluation means (valid records, not replacing original)","| Method | Calibrated (n) | Independent-box (n) | Blind VLM (n) | Naturalness (n) |","|---|---:|---:|---:|---:|"]
  for a in A:
   z=q["pooled"][a];lines.append("| "+NAMES[a]+" | "+" | ".join(f"{fmt(z[f+'_mean'])} ({z[f+'_n']})" for f in ("calibrated_score","independent_box_score","vlm_score","naturalness"))+" |")
 lines+=["","### Interpretation and limitations",
 "- A positive point difference at three fixed diffusion seeds is not proof of immunity to stochastic variability; coding itself, prompts, and evaluator models remain fixed. Dev data were used for design, and common-valid-9 is a selected delivery subset. Report all-12 and paired common-valid-9 separately.",
 "- Seed 1024/2027 change both candidate diffusion noise and the associated Pure-derived mosaic. This is robustness of the *full downstream protocol with fixed code*, not a decomposition of conditioning seed vs denoising seed.",
 "- Appearance is a blind VLM score rather than human perceptual ground truth. Hard evaluations are normalized adapted protocols, not original ensemble metrics. Cross-benchmark master averages are descriptive and must be accompanied by disaggregated results.",
 "- No extra runs to rescue scores, no holdout coding retries, no altered rubric. Non-delivery and technical failures are explicit. Per-task, per-seed detailed outcomes and diagnostic records are in CSV and JSON.",
 "", "### Provenance and cleanup",
 f"- Exact frozen P9 sources: {S['freeze']['p9_source_count']}; verified historical files: {S['freeze']['history_files']}.",
 f"- H200 owned process cleanup: {S['cleanup']['status']}; leased cards: {S['cleanup']['leased_cards']}; all own gone: {S['cleanup']['all_own_processes_gone']}; foreign PIDs never signaled: {S['cleanup']['foreign_processes_never_signaled']}.",
 f"- New delivered Holdout output count: {S['counts']['holdout_new_delivered']}/66; new Hard CVM output count: {S['counts']['hard_cvm_delivered']}/8; actual new score receipts: {S['counts']['passed_evaluations']}/{S['counts']['planned_evaluations']}.",
 "- Visual audit: actual decoded frame 62 in Hard figure; prescore frame strips for Hard and both new Holdout seeds. See separate human-visible failure notes if attached.",
 "", "## Figures", "- `artifacts/figures/p18_hard8_cvm_vs_v42.png`","- `artifacts/figures/p18_holdout_3seed_robustness.png`",""]
 return "\n".join(lines)
def main():
 m=verify(gpu=True);cl=read(R/"cleanup.json");assert cl["status"]=="PASS" and cl["all_own_processes_gone"] and cl["foreign_processes_never_signaled"]
 master,hard,seedrows=all_rows(m);g,p=master_tables(master);rb=robustness(seedrows,m)
 eq=read(X/"configs/eval_queue.json");ep=sum(load(q["result"]).get("status")=="PASS" for q in eq)
 assert ep==len(eq),"Missing delivered video evaluations: cannot seal complete evidence"
 nh=sum(delivered(z) for r in seedrows if r["seed"]!=42 for z in r["methods"].values());hd=sum(delivered(r["methods"]["cvm"]) for r in hard)
 hardfail=[r["task"] for r in hard if not delivered(r["methods"]["cvm"])]
 S={"stage":"P18","status":"PASS","at":now(),"scientific_complete":nh==66 and all(read(q["result"])["status"]=="PASS" for q in eq),"freeze":read(R/"p18_freeze_verification.json"),"cleanup":cl,"master":g,"master_pairs":p,"master_rows":master,"hard_rows":hard,"holdout_seed_rows":seedrows,"robustness":rb,"counts":{"hard_cvm_delivered":hd,"hard_cvm_non_delivery":hardfail,"holdout_new_delivered":nh,"holdout_new_expected":66,"holdout_seed42_reused":33,"holdout_new_coding_calls":0,"passed_evaluations":ep,"planned_evaluations":len(eq)},"normalization":"Medium original non-VLM; Hard frozen normalized VGIF/PhyGen scores; mixed summaries descriptive","bootstrap":{"samples":10000,"seed":42,"unit":"task identity, all three seeds within cluster","ci":"percentile 95%","sample_std_basis":"standard deviation of three seed-specific mean scores (ddof=1)"}}
 # Actual new hard coding bill only, separate from repeated deployment cost.
 cc=[r["methods"]["cvm"] for r in hard];S["new_hard_coding"]={k:sum(z[k] for z in cc if num(z.get(k))) for k in ("coding_tokens","token_input","token_cached","token_output","token_reasoning","token_calls","unknown_core_usage_calls","coding_wall_s")}
 S["known_token_compression_full32"]=g["Full32"]["cvm"]["known_coding_tokens_sum"]/g["Full32"]["bam"]["known_coding_tokens_sum"]
 S["known_token_compression_hard8"]=g["Hard8"]["cvm"]["known_coding_tokens_sum"]/g["Hard8"]["bam"]["known_coding_tokens_sum"]
 # Complete 32×seed42 + 24 new task-seed slots: 128 + 72 rows.
 rows=[]
 for r in master+[r for r in seedrows if r["seed"]!=42]:
  for a,z in r["methods"].items():
   rec={k:r[k] for k in ("task","group","cohort","difficulty","seed","prompt")};rec["arm"]=a
   for k,v in z.items():
    if isinstance(v,(int,float,str,bool)) or v is None:rec[k]=v
   rec.update(delivery_adjusted_score=score0(z),new_holdout_coding_calls=0 if r["cohort"]=="Holdout" else None,video_path=(z.get("video") or {}).get("path"),video_sha256=(z.get("video") or {}).get("sha256"));rows.append(rec)
 cols=["task","group","cohort","difficulty","seed","arm","prompt","generation_status","coding_status","delivery_adjusted_score","original_score","strict_pass","appearance","naturalness"]+sorted(set().union(*(r.keys() for r in rows))-{"task","group","cohort","difficulty","seed","arm","prompt","generation_status","coding_status","delivery_adjusted_score","original_score","strict_pass","appearance","naturalness"})
 with (R/"p18_per_task_seed.csv").open("w",newline="") as f:w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
 grid(hard,MAIN,"p18_hard8_cvm_vs_v42.png",title="P18 | Hard-8: complete paired seed-42 comparison",width=344)
 chart(rb)
 for s in (1024,2027):
  grid([r for r in seedrows if r["seed"]==s],A,f"p18_holdout_s{s}_grid.png",title=f"P18 | New Holdout seed {s}: actual outputs",width=280)
 write(R/"p18_summary.json",S);(R/"p18_report.md").write_text(markdown(S),encoding="utf-8")
 # Never seal a technical partial as scientific complete.
 assert S["scientific_complete"]
 verify(gpu=True)
 write(R/"input_integrity.json",{"status":"PASS","at":now(),"history_files_verified":len(m["history_files"]),"p9_sources_verified":len(m["p9_sources"]),"fixed_holdout_coding":True})
 write(R/"stage_done.json",{"status":"PASS","scientific_complete":True,"at":now(),"cleanup":"PASS","input_integrity":"PASS","summary_sha256":sha(R/"p18_summary.json"),"report_sha256":sha(R/"p18_report.md"),"csv_sha256":sha(R/"p18_per_task_seed.csv"),"counts":S["counts"],"figures":{str(f.relative_to(X)):sha(f) for f in (X/"artifacts/figures").glob("p18_*.png")}})
 print("P18 STAGE DONE",S["counts"],flush=True)
if __name__=="__main__":main()
