from common import *
import argparse,statistics,math,collections,csv
from scipy.stats import kendalltau,spearmanr
P3=D/"experiments/20261130-p3-baselines-e0";R=X/"reports";F=read(X/"configs/p4_5_protocol.json");M=read(X/"configs/pilot_20_manifest.json")
J=read(X/"configs/render_jobs.json");C=read(X/"configs/coding_jobs.json");P={x["id"]:x for x in M["rows"]}
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
assert sha(X/"configs/pilot_20_manifest.json")==F["pilot_manifest_sha256"]
assert sha(X/"configs/coding_jobs.json")==F["jobs_sha256"] and sha(X/"configs/render_jobs.json")==F["render_jobs_sha256"]
assert sha(P3/"reports/p3_pass_rate_20.json")==F["p3_baselines"]["pure_sha256"]
assert sha(P3/"reports/p3_e0_cost_accounting.json")==F["p3_baselines"]["e0_sha256"]
def opt(p):return read(p) if Path(p).is_file() else {}
def avg(v):
 x=[a for a in v if isinstance(a,(int,float)) and not isinstance(a,bool) and math.isfinite(a)]
 return statistics.mean(x) if x else None
def safe(a,b):return a/b if a is not None and b is not None and b>0 else None
def fmt(x,n=3):
 if x is None:return "—"
 if isinstance(x,bool):return "是" if x else "否"
 if isinstance(x,int):return str(x)
 if isinstance(x,float):return f"{x:.{n}f}" if math.isfinite(x) else "—"
 return str(x).replace("|","\\|").replace("\n"," ")
def secs(a,b):
 try:return (datetime.datetime.fromisoformat(b)-datetime.datetime.fromisoformat(a)).total_seconds()
 except (ValueError,TypeError):return None
def ci(k,n):
 if not n:return None
 z=1.959963984540054;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return [max(0,c-h),min(1,c+h)]
def eval_cost(base,id):
 folder=base/"artifacts/evaluation"/id/"requests"
 files=list(folder.glob("*.attempt*.json"));total=collections.Counter();known=collections.Counter();calls=0;recovered=0;client_seconds=0.;backend_seconds_known=0.
 lookup={}
 if base==X:
  for f in (X/"reports/evaluation_failures").glob("*.backend_completion.json"):
   q=opt(f);lookup[str((X/q["attempt_path"]).resolve())]=q
 for f in files:
  a=opt(f);calls+=1;client_seconds+=float(a.get("wall_seconds") or 0)
  body=(a.get("response") or {}).get("body") or {};u=body.get("usage") if isinstance(body,dict) else None
  if not u:
   side=lookup.get(str(f.resolve()))
   if side and side.get("backend",{}).get("usage"):
    u=side["backend"]["usage"];recovered+=1;backend_seconds_known+=float(side["backend"].get("wall_seconds") or 0)
  if not u:continue
  pd=u.get("prompt_tokens_details") or {};cd=u.get("completion_tokens_details") or {}
  tok={"input_tokens":u.get("prompt_tokens"),"cached_input_tokens":pd.get("cached_tokens"),"output_tokens":u.get("completion_tokens"),"reasoning_tokens":cd.get("reasoning_tokens")}
  for k,v in tok.items():
   if isinstance(v,int):total[k]+=v;known[k]+=1
 return {"calls":calls,"known_sums":{k:total[k] if known[k] else None for k in FIELDS},"known_calls":{k:known[k] for k in FIELDS},
  "client_request_wall_seconds_sum":client_seconds,"backend_timeout_usage_recovered_calls":recovered,"recovered_backend_seconds":backend_seconds_known}
def dims(r):
 z={}
 if r["benchmark"]=="VGIF":
  z.update(objective=r.get("objective"),subjective=r.get("subjective_code"),causal_correct=r.get("causal_correct"),causal_count=r.get("causal_count"))
  rub=(r.get("vgif_rubric") or {}).get("scores",{})
  z.update({k:(rub.get(k) or {}).get("score") for k in ("Cin","Pur","Mot","Phy")})
 else:z.update(single=r.get("phy_single"),multi=r.get("phy_multi"),video_naturalness=r.get("phy_video"),raw_mean=r.get("phy_raw_mean"))
 return z
def baseline(r,method,backbone):
 a={"pilot":r["pilot"],"benchmark":r["benchmark"],"method":method,"backbone":backbone,"variant":"baseline","renderer":"h3","id":r["id"],"coding_status":r.get("coding_status","NO_CODING"),"generation_status":r["generation_status"],"evaluation_status":r["evaluation_status"],
  "score":r["score"],"pass":r["pass"],"dimensions":dims(r),"video":r["video"],"gpu_peak_mib":r.get("peak_vram_mib"),"renderer_seconds":r.get("process_wall_seconds"),"coding_seconds":r.get("coding_wall_seconds"),
  "proxy_ops_seconds":r.get("remote_render_seconds_sum"),"proxy_final_render_seconds":None,"eval_seconds":r.get("evaluation_wall_seconds"),"model_calls":r.get("model_calls"),"model_errors":r.get("model_error_calls"),
  "token_known":{k:r.get("token_known_sums",{}).get(k,r.get(k)) for k in FIELDS},"token_coverage":r.get("token_receipt_coverage"),"eval_tokens":eval_cost(P3,r["id"]),"source_receipt":r.get("generation_receipt"),"p3_source":True}
 if a["eval_seconds"] is None:
  e=opt(P3/"reports/evaluation"/(r["id"]+".json"));a["eval_seconds"]=secs(e.get("started_at"),e.get("finished_at"))
 a["pipeline_seconds"]=(a["coding_seconds"] or 0)+a["renderer_seconds"] if a["renderer_seconds"] is not None else None
 return a
pure=[baseline(r,"pure","none") for r in read(P3/"reports/p3_pass_rate_20.json")["rows"]]
old=[baseline(r,r["method"],r["backbone"]) for r in read(P3/"reports/p3_e0_cost_accounting.json")["rows"]]
pu={r["pilot"]:r for r in pure};oldmap={(r["pilot"],r["method"],r["backbone"]):r for r in old}
def row(j):
 c=opt(Path(j["coding_receipt"]));g=opt(R/"runs"/(j["id"]+".json"));e=opt(R/"evaluation"/(j["id"]+".json"));w=g.get("worker") or {};v=w.get("video");z=e.get("result") if e.get("status")=="PASS" else None
 video_ok=bool(v and Path(v["path"]).is_file() and sha(v["path"])==v["sha256"]) if g.get("status")=="PASS" else False
 eval_ok=bool(video_ok and e.get("status")=="PASS" and e.get("video_sha256")==v["sha256"] and e.get("protocol_sha256")==F["evaluation_adapter_sha256"])
 coding_ok=False
 if c.get("status")=="PASS":
  coding_ok=all(c.get(k) and Path(c[k]["path"]).is_file() and sha(c[k]["path"])==c[k]["sha256"] for k in ("proxy","cover","final_ir","augmented_prompt"))
 if video_ok and j["renderer"]=="h3":
  video_ok=(v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(WIDTH,HEIGHT,FRAMES,FPS,1) and len(w["step_trace"])==20 and [s["proxy_active"] for s in w["step_trace"]]==[True]*5+[False]*15 and w["reference_policy"]=={"base":[],"full":["video"]}
 elif video_ok and j["renderer"]=="edenlive":
  video_ok=v["fps"]==FPS and v["audio_streams"]==0 and w.get("gpu_count")==1
 eval_ok=eval_ok and video_ok and coding_ok
 cost=c.get("model_cost",{});tokens=cost.get("tokens",{});dual=c.get("dual_ruler",{})
 # All validator/offscreen invocations and final proxy build/render, excluding posthoc ablation-only validation.
 base=X/"artifacts/coding"/j["coding_id"];vr=[opt(p) for p in sorted(base.glob("validation_*/validation.json")) if p.parent.name!="validation_posthoc"]
 final=opt(base/"final/render.json");ops=sum(a.get("wall_seconds",0) for a in vr)+(final.get("wall_seconds",0) if final else 0)
 rr={"id":j["id"],"pilot":j["pilot"],"benchmark":j["benchmark"],"method":"ours","variant":j["variant"],"backbone":j["backbone"],"renderer":j["renderer"],"coding_id":j["coding_id"],"e0":j["e0"],
  "generation_status":g.get("status","NOT_RUN"),"evaluation_status":e.get("status","NOT_RUN"),"coding_status":c.get("status","NOT_RUN"),"coding_verified":coding_ok,"video_verified":video_ok,"evaluation_verified":eval_ok,
  "score":z["score"] if eval_ok else None,"pass":z["pass"] if eval_ok else None,"video":v,"proxy":c.get("proxy"),"gpu_peak_mib":g.get("peak_vram_mib"),"gpu":g.get("gpu_id"),"renderer_seconds":g.get("process_wall_sec"),
  "h3_phase_seconds":w.get("phase_seconds"),"eval_seconds":secs(e.get("started_at"),e.get("finished_at")),"coding_seconds":c.get("coding_wall_seconds"),"coding_actual_wall_seconds":c.get("actual_wall_seconds"),
  "proxy_ops_seconds":ops if vr or final else None,"proxy_final_render_seconds":c.get("proxy_render_seconds"),"world_seconds_all":sum(x.get("world",{}).get("wall_seconds",0) for x in vr),
  "projection_seconds_all":sum(x.get("projection",{}).get("wall_seconds",0) for x in vr),"max_world_seconds":max([x["world"]["wall_seconds"] for x in vr if x.get("world") is not None],default=None),
  "posthoc_seconds":c.get("posthoc_seconds"),"ir_tokens":c.get("selected_ir_tokens"),"repair_rounds":c.get("repair_rounds"),"visual_checks":c.get("visual_checks"),"gate_pass":c.get("gate_pass"),"accepted":c.get("accepted"),
  "delivery_status":c.get("delivery_status"),"dual_ruler":dual,"world_pass":dual.get("world_pass"),"projection_pass":dual.get("projection_pass"),"both_pass":dual.get("both_pass"),
  "world_score":dual.get("world_score"),"projection_margin":dual.get("projection_safe_margin"),"joint_margin":dual.get("joint_margin"),
  "token_known":{k:tokens.get(k+"_known_sum") if tokens.get(k+"_known_turns",0)>0 else None for k in FIELDS},
  "token_coverage":{k:tokens.get(k+"_known_turns",0) for k in FIELDS},"model_calls":cost.get("attempted_model_calls"),"model_calls_with_usage":cost.get("usage_reported_calls"),
  "model_errors":cost.get("model_error_calls"),"model_seconds_sum":cost.get("model_seconds_sum"),"initial_source":c.get("initial_source"),"initial_reused_wall_seconds":c.get("initial_reused_wall_seconds"),
  "eval_tokens":eval_cost(X,j["id"]),"coding_receipt":str(Path(j["coding_receipt"])),"generation_receipt":str(R/"runs"/(j["id"]+".json")),"evaluation_receipt":str(R/"evaluation"/(j["id"]+".json")),
  "coding_error":c.get("error"),"generation_error":g.get("reason") or w.get("error") or g.get("error"),"evaluation_error":e.get("error"),"attempts":c.get("attempts",[])}
 if z and eval_ok:
  rr["dimensions"]=dims({"benchmark":j["benchmark"],"objective":z.get("objective"),"subjective_code":z.get("subjective_code"),"causal_correct":z.get("causal_correct"),"causal_count":z.get("causal_count"),"vgif_rubric":z.get("rubric"),"phy_single":z.get("single"),"phy_multi":z.get("multi"),"phy_video":z.get("video_naturalness"),"phy_raw_mean":z.get("raw_mean_0_3")})
 else:rr["dimensions"]={}
 rr["pipeline_seconds"]=(rr["coding_seconds"] or 0)+rr["renderer_seconds"] if rr["renderer_seconds"] is not None and rr["coding_seconds"] is not None else None
 rr["observed_end_to_end_wall_seconds"]=secs(c.get("started_at"),e.get("finished_at"))
 rr["delta_vs_pure"]=rr["score"]-pu[j["pilot"]]["score"] if rr["score"] is not None else None
 return rr
def stats(rows):
 n=len(rows);valid=[r for r in rows if r["score"] is not None];k=sum(r["pass"] is True for r in valid);ds=collections.defaultdict(list)
 for r in valid:
  for key,v in r["dimensions"].items():ds[key].append(v)
 d={k:avg(v) for k,v in ds.items() if k not in ("causal_correct","causal_count")}
 if ds.get("causal_count"):
  count=sum(v or 0 for v in ds["causal_count"]);correct=sum(v or 0 for v in ds["causal_correct"]);d["causal_accuracy"]=safe(correct,count);d["causal_correct"]=correct;d["causal_count"]=count
 return {"planned":n,"valid":len(valid),"passed":k,"pass_rate":k/n if n else None,"wilson95":ci(k,n),"mean_score":avg([r["score"] for r in valid]),"dimensions":d,
  "coding_delivery":sum(r["coding_status"]=="PASS" for r in rows),"generation_success":sum(r["generation_status"]=="PASS" for r in rows),"gate_accepted":sum(r.get("accepted") is True for r in rows),
  "dual_pass":sum(r.get("both_pass") is True for r in rows),"mean_coding_seconds":avg([r["coding_seconds"] for r in rows]),"mean_proxy_ops_seconds":avg([r["proxy_ops_seconds"] for r in rows]),
  "mean_final_proxy_seconds":avg([r.get("proxy_final_render_seconds") for r in rows]),"mean_renderer_seconds":avg([r["renderer_seconds"] for r in rows]),"mean_eval_seconds":avg([r["eval_seconds"] for r in rows]),
  "mean_pipeline_seconds":avg([r["pipeline_seconds"] for r in rows]),"mean_gpu_peak_mib":avg([r["gpu_peak_mib"] for r in rows]),"mean_ir_tokens":avg([r.get("ir_tokens") for r in rows]),
  "mean_repairs":avg([r.get("repair_rounds") for r in rows]),"mean_joint_margin":avg([r.get("joint_margin") for r in rows]),"mean_known_coding_tokens":{k:avg([r["token_known"].get(k) for r in rows]) for k in FIELDS},
  "known_method_calls":sum(r.get("model_calls") or 0 for r in rows),"known_model_errors":sum(r.get("model_errors") or 0 for r in rows),
  "mean_known_judge_tokens":{k:avg([r["eval_tokens"]["known_sums"].get(k) for r in rows]) for k in FIELDS},
  "judge_calls":sum(r["eval_tokens"]["calls"] for r in rows),"judge_token_coverage":{k:sum(r["eval_tokens"]["known_calls"].get(k,0) for r in rows) for k in FIELDS},
  "score_delta_vs_matched_pure":avg([r["score"]-pu[r["pilot"]]["score"] for r in valid])}
def corr(rows,key):
 z=[(r[key],r["score"],r["id"]) for r in rows if isinstance(r.get(key),(bool,int,float)) and r["score"] is not None]
 x=[float(a) for a,b,_ in z];y=[b for a,b,_ in z]
 if len(z)<3 or len(set(x))<2 or len(set(y))<2:return {"n":len(z),"kendall_tau_b":None,"spearman_rho":None,"reason":"fewer than 3 or constant predictor/outcome","ids":[c for a,b,c in z]}
 a=kendalltau(x,y,variant="b");b=spearmanr(x,y)
 return {"n":len(z),"kendall_tau_b":float(a.statistic),"kendall_p":float(a.pvalue),"spearman_rho":float(b.statistic),"spearman_p":float(b.pvalue),"ids":[c for a,b,c in z]}
def flatten(r):
 a={k:v for k,v in r.items() if not isinstance(v,(dict,list))}
 for k,v in r.get("dimensions",{}).items():a["dim_"+k]=v
 for k,v in r.get("token_known",{}).items():a[k]=v
 for k,v in r.get("eval_tokens",{}).get("known_sums",{}).items():a["judge_"+k]=v
 a["judge_all_request_wall_seconds"]=r.get("eval_tokens",{}).get("client_request_wall_seconds_sum")
 a["judge_backend_timeout_usage_recovered"]=r.get("eval_tokens",{}).get("backend_timeout_usage_recovered_calls")
 if r.get("video"):a.update(video_path=r["video"]["path"],video_width=r["video"]["width"],video_height=r["video"]["height"],video_frames=r["video"]["frames"],video_fps=r["video"]["fps"])
 if r.get("proxy"):a["proxy_path"]=r["proxy"]["path"]
 return a
def writecsv(name,rows):
 a=[flatten(r) for r in rows];cols=list(dict.fromkeys(k for r in a for k in r));path=R/name
 with path.open("w",newline="",encoding="utf-8-sig") as f:
  w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(a)
def draw(s):
 import matplotlib
 matplotlib.use("Agg")
 import matplotlib.pyplot as plt
 import numpy as np
 base=R/"figures";base.mkdir(exist_ok=True)
 colors=["#7c8794","#2d80bb","#e69f00"]
 def savefig(name):
  plt.tight_layout();plt.savefig(base/(name+".png"),dpi=180,bbox_inches="tight");plt.savefig(base/(name+".pdf"),bbox_inches="tight");plt.close()
 labels=["Pure H3","BAM v2 Qwen","BAM v2 flagship"];groups=["pure","qwen","closed"]
 fig,axes=plt.subplots(1,2,figsize=(9,3.8))
 for ax,metric,title in zip(axes,("mean_score","pass_rate"),("Mean benchmark score","Strict pass rate")):
  for i,g in enumerate(groups):
   y=[s["main"][g][b][metric] for b in ("VGIF","PhyGen")]
   vals=[v if v is not None else float("nan") for v in y]
   bars=ax.bar(np.arange(2)+(i-1)*.24,vals,width=.23,label=labels[i],color=colors[i])
   for j,(bar,v) in enumerate(zip(bars,y)):
    if v is not None:ax.text(bar.get_x()+bar.get_width()/2,v+.02,f"{v:.2f}" if metric=="mean_score" else f"{v:.0%}",ha="center",fontsize=8)
  ax.set_xticks([0,1],["VGIF","PhyGen"]);ax.set_ylim(0,1.1);ax.set_title(title);ax.grid(axis="y",alpha=.2)
 axes[0].legend(fontsize=8,loc="upper left");savefig("p4_5_main_20")
 fig,ax=plt.subplots(figsize=(7,4.2))
 marks={"cvm":"s","coda":"^","ours":"o"}
 for key,g in s["e0_groups"].items():
  if key=="pure":continue
  method,backbone=key.split(":");x=g["mean_known_coding_tokens"]["input_tokens"];y=g["mean_score"]
  if x and y is not None:ax.scatter(x,y,label=key,marker=marks[method],s=88,edgecolors="black",linewidths=.4)
 ax.set_xscale("log");ax.set_xlabel("Mean coding input tokens (log; known billed usage)");ax.set_ylabel("Mean score on available cases");ax.grid(alpha=.25);ax.legend(fontsize=8,ncol=2);savefig("p4_5_e0_cost_score")
 fig,axes=plt.subplots(1,2,figsize=(9,3.6));ks=["full","no_ruler2","history","cvm"]
 for ax,metric,title in zip(axes,("mean_score","mean_coding_seconds"),("E0 Qwen ablation score","Coding wall (seconds)")):
  ys=[s["ablations"][k][metric] for k in ks];ax.bar(range(4),[v if v is not None else float("nan") for v in ys],color=["#2d80bb","#94bdcf","#e69f00","#7c8794"])
  ax.set_xticks(range(4),["Full","No ruler 2","History","CVM ref"],rotation=18,ha="right");ax.set_title(title);ax.grid(axis="y",alpha=.2)
 savefig("p4_5_ablations")
 fig,ax=plt.subplots(figsize=(6.4,4.2))
 for b,marker in (("VGIF","o"),("PhyGen","s")):
  for model,color in (("qwen","#2d80bb"),("closed","#e69f00")):
   a=[r for r in s["rows"] if r["variant"]=="full" and r["renderer"]=="h3" and r["benchmark"]==b and r["backbone"]==model and r["score"] is not None and r["joint_margin"] is not None]
   if a:ax.scatter([r["joint_margin"] for r in a],[r["score"] for r in a],label=b+" "+model,color=color,marker=marker,alpha=.78)
 ax.set_xlabel("Dual-ruler joint margin");ax.set_ylabel("Final H3 benchmark score");ax.set_xlim(0,1.03);ax.set_ylim(-.03,1.03);ax.grid(alpha=.2)
 if ax.has_data():ax.legend(fontsize=8)
 savefig("p4_5_dual_ruler_calibration")
def main():
 a=argparse.ArgumentParser();a.add_argument("--final",action="store_true");a.add_argument("--figures",action="store_true");args=a.parse_args()
 rows=[row(j) for j in J];h3=[r for r in rows if r["renderer"]=="h3"];full=[r for r in h3 if r["variant"]=="full"];eden=[r for r in rows if r["renderer"]=="edenlive"]
 main={}
 for name,arr in (("pure",pure),("qwen",[r for r in full if r["backbone"]=="qwen"]),("closed",[r for r in full if r["backbone"]=="closed"])):
  main[name]={k:stats([r for r in arr if k=="all" or r["benchmark"]==k]) for k in ("VGIF","PhyGen","all")}
 e0=[r for r in pure if r["pilot"] in F["experiment_matrix"]["e0_ids"]]+old+[r for r in full if r["e0"]]
 emap={(r["pilot"],r["backbone"]):r for r in eden}
 for r in e0:
  if r["method"]=="ours":
   r["eden_score"]=emap[(r["pilot"],r["backbone"])]["score"];r["eden_pass"]=emap[(r["pilot"],r["backbone"])]["pass"]
   r["eden_status"]=emap[(r["pilot"],r["backbone"])]["evaluation_status"]
   r["compression_vs"]={}
   for method in ("cvm","coda"):
    b=oldmap[(r["pilot"],method,r["backbone"])]
    r["compression_vs"][method]={**{k:safe(b["token_known"].get(k),r["token_known"].get(k)) for k in ("input_tokens","output_tokens","reasoning_tokens")},
      "coding_speedup":safe(b["coding_seconds"],r["coding_seconds"]),"proxy_ops_speedup":safe(b["proxy_ops_seconds"],r["proxy_ops_seconds"]),"renderer_speedup":safe(b["renderer_seconds"],r["renderer_seconds"]),
      "baseline_delivery":b["coding_status"],"matched_score_delta":r["score"]-b["score"] if r["score"] is not None and b["score"] is not None else None}
 groups={}
 for method in ("pure","cvm","coda","ours"):
  for b in (["none"] if method=="pure" else ["qwen","closed"]):
   arr=[r for r in e0 if r["method"]==method and r["backbone"]==b]
   groups[method if method=="pure" else method+":"+b]=stats(arr)
 abrows=[r for r in h3 if r["e0"] and r["backbone"]=="qwen"]+[r for r in old if r["method"]=="cvm" and r["backbone"]=="qwen"]
 ab={k:stats([r for r in abrows if (r["variant"]==k if k!="cvm" else r["method"]=="cvm")]) for k in ("full","no_ruler2","history","cvm")}
 cal={}
 for label,arr in (("all",full),("qwen",[r for r in full if r["backbone"]=="qwen"]),("closed",[r for r in full if r["backbone"]=="closed"]),("VGIF",[r for r in full if r["benchmark"]=="VGIF"]),("PhyGen",[r for r in full if r["benchmark"]=="PhyGen"]),("ablations_exploratory",h3)):
  cal[label]={k:corr(arr,k) for k in ("both_pass","world_score","projection_margin","joint_margin")}
 # Pair by the same frozen prompt rather than subtracting means with different missing cells.
 paired_deltas={}
 for backbone in ("qwen","closed"):
  paired_deltas[backbone]={}
  for bench in ("VGIF","PhyGen"):
   a=[r for r in full if r["backbone"]==backbone and r["benchmark"]==bench and r["score"] is not None]
   keys=("objective","subjective","Cin","Pur","Mot","Phy") if bench=="VGIF" else ("single","multi","video_naturalness","raw_mean")
   d={k:avg([r["dimensions"][k]-pu[r["pilot"]]["dimensions"][k] for r in a if isinstance(r["dimensions"].get(k),(int,float)) and isinstance(pu[r["pilot"]]["dimensions"].get(k),(int,float))]) for k in keys}
   if bench=="VGIF":
    rr=sum((r["dimensions"].get("causal_correct") or 0) for r in a);rc=sum((r["dimensions"].get("causal_count") or 0) for r in a)
    br=sum((pu[r["pilot"]]["dimensions"].get("causal_correct") or 0) for r in a);bc=sum((pu[r["pilot"]]["dimensions"].get("causal_count") or 0) for r in a)
    d["causal_accuracy"]=(rr/rc-br/bc) if rc and bc else None
   paired_deltas[backbone][bench]={"n":len(a),"score_delta":avg([r["score"]-pu[r["pilot"]]["score"] for r in a]),"deltas":d}
 pairs_cost={}
 for backbone in ("qwen","closed"):
  for method in ("cvm","coda"):
   a=[r for r in e0 if r["method"]=="ours" and r["backbone"]==backbone]
   pairs=[(r,oldmap[(r["pilot"],method,backbone)]) for r in a if r["coding_status"] in ("PASS","FAIL") and r["coding_seconds"] is not None]
   both=[(r,b) for r,b in pairs if r["score"] is not None and b["score"] is not None]
   d={"paired_attempts":len(pairs),"paired_scored":len(both),"matched_score_delta":avg([r["score"]-b["score"] for r,b in both]),"cost_ratio_of_paired_sums":{}}
   for key in ("input_tokens","output_tokens","reasoning_tokens","coding_seconds","proxy_ops_seconds","renderer_seconds"):
    def val(r):return r["token_known"].get(key) if key in FIELDS else r.get(key)
    obs=[(val(r),val(b)) for r,b in pairs if isinstance(val(r),(float,int)) and isinstance(val(b),(float,int))]
    d["cost_ratio_of_paired_sums"][key]={"n":len(obs),"ratio":safe(sum(b for a,b in obs),sum(a for a,b in obs)) if obs else None}
   pairs_cost[method+":"+backbone]=d
 # Count actual model calls once even where a shared initial response is included in the ablation standalone bill.
 physical=collections.Counter();known=collections.Counter();attempted=0
 for p in (X/"artifacts/coding").glob("*/turns"):
  for f in p.rglob("model_receipt.json"):
   a=opt(f)
   if a.get("reused_from"):continue
   attempted+=1
   for k in FIELDS:
    v=(a.get("usage") or {}).get(k)
    if isinstance(v,int):physical[k]+=v;known[k]+=1
 physical_cost={"requests":attempted,"known_sums":{k:physical[k] if known[k] else None for k in FIELDS},"known_receipts":{k:known[k] for k in FIELDS}}
 final=opt(R/"p4_5_finalization.json");complete=sum(r["coding_verified"] and r["video_verified"] and r["evaluation_verified"] for r in rows)
 result={"stage":"P4.5","status":"PASS" if args.final and complete==56 and final.get("status")=="PASS" else "PARTIAL" if args.final else "RUNNING","created_at":now(),"protocol":F,"protocol_sha256":sha(X/"configs/p4_5_protocol.json"),"planned":56,"complete":complete,"coding_planned":48,"coding_delivered":sum(r["coding_verified"] for r in h3),
 "main":main,"paired_dimension_deltas":paired_deltas,"e0":e0,"e0_groups":groups,"e0_paired_cost_ratios":pairs_cost,"actual_physical_coding_bill":physical_cost,"ablations":ab,"ablation_rows":abrows,"edenlive_groups":{b:stats([r for r in eden if r["backbone"]==b]) for b in ("qwen","closed")},"correlations":cal,"rows":rows,"pure_rows":pure,"cleanup":final,
 "engineering":{"world_under_0_5s":sum(r["max_world_seconds"] is not None and r["max_world_seconds"]<.5 for r in h3),"world_measured_cells":sum(r["max_world_seconds"] is not None for r in h3),"max_world_seconds":max([r["max_world_seconds"] for r in h3 if r["max_world_seconds"] is not None],default=None),
 "ir_target_800_2000_count":sum(r["ir_tokens"] is not None and 800<=r["ir_tokens"]<=2000 for r in full),"full_ir_measured":sum(r["ir_tokens"] is not None for r in full),
 "full_gate_accepted":sum(r["accepted"] is True for r in full),"full_both_pass":sum(r["both_pass"] is True for r in full),"full_fallback":sum(r["delivery_status"]=="BUDGET_EXHAUSTED_EXECUTABLE_PROXY" for r in full)},
 "amendments":{p.name:read(p) for p in (X/"configs").glob("*amendment*.json")}}
 write(R/"p4_5_summary.json",result)
 writecsv("p4_5_all_jobs.csv",rows);writecsv("p4_5_main_20.csv",pure+full);writecsv("p4_5_e0_comparison.csv",e0);writecsv("p4_5_ablation.csv",abrows);writecsv("p4_5_calibration.csv",full)
 ratio_rows=[]
 for r in e0:
  for method,qv in r.get("compression_vs",{}).items():ratio_rows.append({"pilot":r["pilot"],"backbone":r["backbone"],"baseline":method,**qv})
 writecsv("p4_5_e0_compression.csv",ratio_rows)
 md=["# P4.5 — BAM-4D v2 冻结评测",f"**状态：{result['status']}；计划 48 个 Coding / 56 成片，当前完整闭环 {complete}/56；可编译代理 {result['coding_delivered']}/48。**",
 "严格复用 P3 冻结的 20 题 / 4 E0、原评测脚本和 adapter；基线直接复用其实际结果，不重抽。H3 20-step keep=5 seed42 video-only，无参考图，无 unconditional Video-First；BAM 仅追加确定性的颜色-主体图例。EdenLive 4-step 两个 backbone 共 8 条，图像条件为同一 proxy 的解码首帧，不用外部参考。",
 f"P3 manifest SHA256: {F['pilot_manifest_sha256']}；P4 protocol SHA256: {sha(X/'configs/p4_5_protocol.json')}。",
 "P2 的测试最小通过档 32 px / 8 frames 被写进投影门槛（不是连续极限的证明），48 px / 12 frames 仅建议值、不触发修补，64 px / 16f 平滑饱和；L1/L3 四题 Quality 均值分别 +1.75/+4.75。IR 用通用几何与秒制轨迹，实际 Color-ID 半分辨率光栅按源像素面积×4，16×16/4f 网格；尺2仅 hero 或 group_id 的并集硬门槛，prop尺寸/遮挡豁免，非声明遮挡>90%才触发；尺1确定性贴地/移动支撑与接触/prop/liquid 豁免，非接触刚体最小边长25%深度近似碰撞；世界尺是有限状态与事件断言，不是完整物理求解器。校验失败到预算上限则保留最后可编译代理并标为未验收，不能冒充 gate PASS。评测原问题不会进入 Coding。",
 "## 20-Pilot 主结果","","| Method | Benchmark | 有效/计划 | 严格通过 | Mean | Coding s | H3 s | Judge s | Input K | Output K | Reasoning K | Avg IR tokens |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k in ("pure","qwen","closed"):
  for b in ("VGIF","PhyGen","all"):
   g=main[k][b];tok=g["mean_known_coding_tokens"];md.append("| "+" | ".join(str(x) for x in [k,b,f"{g['valid']}/{g['planned']}",f"{g['passed']}/{g['planned']}",fmt(g["mean_score"]),fmt(g["mean_coding_seconds"],1),fmt(g["mean_renderer_seconds"],1),fmt(g["mean_eval_seconds"],1),*[fmt(tok[x]/1000,1) if tok[x] is not None else "—" for x in ("input_tokens","output_tokens","reasoning_tokens")],fmt(g["mean_ir_tokens"],1)])+" |")
 md += ["","分数均值基于有效视频；严格通过率分母为预冻结题数，缺失单列。输入/输出/推理是已知 Coding 回执均值；Judge s 为最终评测回执耗时（重启场景不代表累计成本）；每个请求的全尝试累计客户端秒数、可核验后端超时账单与 token 覆盖另存 JSON/CSV。跨 benchmark 总均值仅描述性。","",
 "### 分维度结果（原评测口径）","","| Method | VGIF Obj | VGIF Sub | Causal accuracy | Cin | Pur | Mot | Phy | Phy single | Phy multi | Phy naturalness |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k in ("pure","qwen","closed"):
  x=main[k]["VGIF"]["dimensions"];y=main[k]["PhyGen"]["dimensions"];md.append("| "+" | ".join([k]+[fmt(x.get(i)) for i in ("objective","subjective","causal_accuracy","Cin","Pur","Mot","Phy")]+[fmt(y.get(i)) for i in ("single","multi","video_naturalness")])+" |")
 md += ["","### 同题分维度增量（BAM − Pure，配对有效题）","","| Backbone | Benchmark | n | Score Δ | 分维度 Δ |","|---|---|---:|---:|---|"]
 for k,ds in paired_deltas.items():
  for b,d in ds.items():md.append(f"| {k} | {b} | {d['n']} | {fmt(d['score_delta'])} | "+", ".join(x+":"+fmt(y) for x,y in d['deltas'].items())+" |")
 md += ["","### 共同评测与总方法代价（每题平均）","","| Method | Coding+renderer s | Judge s | Judge input K | Judge output K | Judge reasoning K | Gate accepted /20 |","|---|---:|---:|---:|---:|---:|---:|"]
 for k in ("pure","qwen","closed"):
  g=main[k]["all"];t=g["mean_known_judge_tokens"]
  md.append("| "+" | ".join([k,fmt(g["mean_pipeline_seconds"],1),fmt(g["mean_eval_seconds"],1)]+[fmt(t[x]/1000,1) if t[x] is not None else "—" for x in ("input_tokens","output_tokens","reasoning_tokens")]+[f"{g['gate_accepted']}/20" if k!="pure" else "—"])+" |")
 md += ["","### 20题逐项","","| Pilot | Pure score / pass | BAM v2 Qwen score / pass | BAM v2 flagship score / pass |","|---|---|---|---|"]
 fullmap={(r["pilot"],r["backbone"]):r for r in full}
 for p in M["rows"]:
  id=p["id"];a=[pu[id],fullmap[(id,"qwen")],fullmap[(id,"closed")]];md.append("| "+" | ".join([id]+[fmt(r["score"])+"/"+fmt(r["pass"]) for r in a])+" |")
 md += ["","## 4-E0 正面对比：逐项实际成本与分数","","| Case | 方法 | Backbone | Coding | Input K | Cached K | Output K | Reason K | Coding s | Proxy ops s | H3 s | Score | Strict pass | Eden score |","|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
 for id in F["experiment_matrix"]["e0_ids"]:
  for r in e0:
   if r["pilot"]!=id:continue
   tok=r["token_known"]
   md.append("| "+" | ".join([id,r["method"],r["backbone"],r["coding_status"]]+[fmt(tok[k]/1000,1) if tok[k] is not None else "—" for k in FIELDS]+[fmt(r["coding_seconds"],1),fmt(r["proxy_ops_seconds"],1),fmt(r["renderer_seconds"],1),fmt(r["score"]),fmt(r["pass"]),fmt(r.get("eden_score"))])+" |")
 md += ["","Proxy ops：P3 为所有实际远机 renderer 子进程总秒数，BAM 为所有编译/校验（含离屏投影、预览）和最终代理渲染的执行窗口，更保守，非严格同一单次 raster 延迟；最终 proxy 编码耗时另列 JSON。Coding 秒包含全部模型和工具开销。已知 token 不将 missing usage 视为 0。","",
 "### 同题同 backbone 压缩/加速（P3 baseline / BAM）","","| Case | Backbone | Baseline | Input× | Output× | Reasoning× | Coding× | Proxy ops× | H3× | Score Δ |","|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
 for r in ratio_rows:md.append("| "+" | ".join([r["pilot"],r["backbone"],r["baseline"]]+[fmt(r.get(k),2) for k in ("input_tokens","output_tokens","reasoning_tokens","coding_speedup","proxy_ops_speedup","renderer_speedup")]+[fmt(r.get("matched_score_delta"))])+" |")
 md += ["","### 成对总成本压缩（同题之和；基线失败开销保留）","","| Baseline/Backbone | 有效成本配对 | 评分配对 | Input× | Output× | Reasoning× | Coding× | Proxy ops× | Score Δ |","|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k,d in pairs_cost.items():
  a=d["cost_ratio_of_paired_sums"];md.append("| "+" | ".join([k,str(d["paired_attempts"]),str(d["paired_scored"])]+[fmt(a[x]["ratio"],2) for x in ("input_tokens","output_tokens","reasoning_tokens","coding_seconds","proxy_ops_seconds")]+[fmt(d["matched_score_delta"])])+" |")
 md += ["","### E0 分组结果","","| Method | 有效 / 4 | Strict pass | Mean score | Mean coding s | Mean IR tokens |","|---|---:|---:|---:|---:|---:|"]
 for k,g in groups.items():md.append(f"| {k} | {g['valid']}/4 | {g['passed']}/4 | {fmt(g['mean_score'])} | {fmt(g['mean_coding_seconds'],1)} | {fmt(g['mean_ir_tokens'],1)} |")
 md += ["","## EdenLive 跨渲染器","","| Backbone | 有效 / 4 | Mean score | Strict pass | Mean Eden s |","|---|---:|---:|---:|---:|"]
 for k,g in result["edenlive_groups"].items():md.append(f"| {k} | {g['valid']}/4 | {fmt(g['mean_score'])} | {g['passed']}/4 | {fmt(g['mean_renderer_seconds'],1)} |")
 md += ["","## 4-E0 Qwen 消融","","| Variant | 有效 /4 | Mean score | Strict pass | Symbolic both-pass /4 | Coding s | Input K | Output K | Reason K | Repairs |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k,g in ab.items():
  t=g["mean_known_coding_tokens"];md.append("| "+" | ".join([k,f"{g['valid']}/4",fmt(g["mean_score"]),f"{g['passed']}/4",f"{g['dual_pass']}/4" if k!="cvm" else "—",fmt(g["mean_coding_seconds"],1)]+[fmt(t[x]/1000,1) if t[x] is not None else "—" for x in ("input_tokens","output_tokens","reasoning_tokens")]+[fmt(g["mean_repairs"],1)])+" |")
 md += ["","| Case | Variant | Score | Coding s | Input K | Both-pass | Repair calls |","|---|---|---:|---:|---:|---|---:|"]
 for id in F["experiment_matrix"]["e0_ids"]:
  for r in abrows:
   if r["pilot"]!=id:continue
   k="cvm" if r["method"]=="cvm" else r["variant"];tok=r["token_known"].get("input_tokens")
   md.append(f"| {id} | {k} | {fmt(r['score'])} | {fmt(r['coding_seconds'],1)} | {fmt(tok/1000,1) if tok is not None else '—'} | {fmt(r.get('both_pass'))} | {fmt(r.get('repair_rounds'))} |")
 md += ["","no_ruler2 / history 与 Full 复用同一个初始 IR，组间仅改变修补上下文或校验门控，后验投影不计入 no_ruler2 成本。独立运行等价账单包含同一初始请求一次，实际物理调用不重复。CVM-Qwen 是 P3 不使用 IR 的外部参考，并非纯净的单因素移除。",
 "## 双尺校准（最终有效 H3；Kendall tau-b / Spearman rho）","","| 范围 | Predictor | n | Kendall τ-b | Spearman ρ |","|---|---|---:|---:|---:|"]
 for k,a in cal.items():
  for key,z in a.items():md.append(f"| {k} | {key} | {z['n']} | {fmt(z['kendall_tau_b'])} | {fmt(z['spearman_rho'])} |")
 eng=result["engineering"]
 md += ["",f"Full 双尺通过 {eng['full_both_pass']}/40，门槛接受 {eng['full_gate_accepted']}/40；预算耗尽但可编译代理 {eng['full_fallback']}。尺1 <0.5s 的已测单元 {eng['world_under_0_5s']}/{eng['world_measured_cells']}（所有轮次最大值），总最大 {fmt(eng['max_world_seconds'])}s。Full IR 在800–2000 token范围 {eng['ir_target_800_2000_count']}/{eng['full_ir_measured']}。常数或样本不足的相关系数标—，不捏造；相关性仅 Pilot 描述，不是因果证明。",
 "## 证据状态与未完成单元",f"清理状态：{final.get('status','RUNNING')}。无效/缺失视频与真实零分明确区分。",""]
 for r in rows:
  if not (r["coding_verified"] and r["video_verified"] and r["evaluation_verified"]):
   md.append(f"- {r['id']}：Coding {r['coding_status']} / render {r['generation_status']} / eval {r['evaluation_status']}；{fmt(r.get('coding_error') or r.get('generation_error') or r.get('evaluation_error') or '尚未完整验证')}")
 md += ["","全部 56 个单元的绝对路径、元数据、哈希验证、工具诊断、逐维指标、token覆盖和原始收据索引保存在 summary JSON；CSV 供论文复算。官方 VGIF/PhyGen 问题与 P3 本地 Qwen 适配保持一致，非原始官方排行榜横比。结论需保留单 seed / 20 题的小样本限制。"]
 (R/"p4_5_report.md").write_text("\n".join(md)+"\n")
 if args.figures:draw(result)
 print(result["status"],complete,"coding",result["coding_delivered"],"Full gates",eng["full_gate_accepted"],flush=True)
if __name__=="__main__":main()
