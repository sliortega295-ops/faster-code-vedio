from common import *
import argparse,statistics,collections,csv,math
M=read(X/"configs/p5_manifest.json");J=read(X/"configs/render_jobs.json");P={r["id"]:r for r in M["rows"]};R=X/"reports"
def get(p,default=None):
 try:return read(p)
 except (FileNotFoundError,ValueError):return default if default is not None else {}
def mean(xs):
 xs=[x for x in xs if type(x) in (int,float) and math.isfinite(x)]
 return statistics.mean(xs) if xs else None
def med(xs):
 xs=[x for x in xs if type(x) in (int,float) and math.isfinite(x)]
 return statistics.median(xs) if xs else None
def total(xs):return sum(x for x in xs if type(x) in (int,float))
def wilson(k,n):
 if not n:return [None,None]
 z=1.959963984540054;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;a=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return [max(0,c-a),min(1,c+a)]
def iso(s):
 try:return datetime.datetime.fromisoformat(s)
 except Exception:return None
workers={p.stem:read(p) for p in (R/"workers").glob("*.json")}
def h3_bill(rr):
 w=rr.get("worker",{});wid=w.get("worker_id");wr=workers.get(wid,{})
 count=sum(len(x.get("jobs",[])) for x in wr.get("batches",[]))
 overhead=(wr.get("model_load_seconds",0)+wr.get("cleanup_seconds",0))/max(1,count) if wr and count else None
 service=w.get("service_seconds")
 if service is None:service=w.get("to_video_seconds")
 if service is None and w.get("phase_seconds"):service=total(w["phase_seconds"].values())
 return dict(worker_id=wid,h3_service_seconds=service,h3_amortized_overhead_seconds=overhead,h3_seconds=service+(overhead or 0) if service is not None else None,complete_overhead=overhead is not None,peak_mib=w.get("torch_peak",{}).get("allocated_mib"),batch_size=w.get("batch_size"),physical_card=w.get("physical_card"))
def coding_bill(j,gate):
 if j["method"]=="pure" or (j["method"]=="spec" and gate.get("gate_pass")):
  return dict(coding_status="NOT_NEEDED",coding_seconds=0.,input_tokens=0,cached_input_tokens=0,output_tokens=0,reasoning_tokens=0,coding_tokens=0,coding_tokens_known=0,usage_complete=True,calls=0,repairs=0,gate_accepted=None,ir_tokens=None,coding_receipt=None)
 c=get(Path(j["coding_receipt"]));mc=c.get("model_cost",{});tk=mc.get("tokens",{})
 keys=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
 count=mc.get("attempted_model_calls",0);complete=bool(mc) and mc.get("usage_reported_calls")==count and all(type(tk.get(k))==int for k in ("input_tokens","output_tokens"))
 z={k:tk.get(k+"_known_sum",tk.get(k)) for k in keys}
 z.update(coding_status=c.get("status","NOT_RUN"),coding_seconds=c.get("coding_wall_seconds"),coding_tokens=z["input_tokens"]+z["output_tokens"] if complete else None,coding_tokens_known=(z["input_tokens"] or 0)+(z["output_tokens"] or 0) if mc else None,usage_complete=complete,calls=count,repairs=c.get("repair_rounds"),gate_accepted=c.get("accepted"),ir_tokens=c.get("selected_ir_tokens"),coding_receipt=j["coding_receipt"],proxy_seconds=c.get("proxy_render_seconds"),coding_error=c.get("error"))
 return z
def mkrow(j):
 r=get(Path(j["receipt"]));g=get(R/"gates"/(j["pilot"]+".json"));pureid=f"p5__pure__none__{j['pilot']}";pr=get(R/"runs"/(pureid+".json"))
 reused=bool(r.get("reused_pure"));source=pureid if reused else j["id"]
 e=get(R/"evaluation"/(source+".json"));o=get(R/"objective"/(source+".json"))
 valid=r.get("status")=="PASS";video=r.get("worker",{}).get("video") if valid else None
 ez=e.get("result",{}) if e.get("status")=="PASS" and valid else {};oz=o.get("result",{}) if o.get("status")=="PASS" and valid else {}
 vlm=ez.get("score");objective=oz.get("score")
 strict=oz.get("strict_pass") if j["difficulty"]=="Medium" else ez.get("pass")
 bill=h3_bill(r);purebill=h3_bill(pr);cb=coding_bill(j,g)
 # Aliases pay the one initial H3 call in the method counterfactual, not a second H3 call.
 if reused:bill={**bill,"h3_service_seconds":0.,"h3_amortized_overhead_seconds":0.,"h3_seconds":0.,"complete_overhead":True}
 a_first=purebill["h3_seconds"] if j["method"]=="spec" else 0.
 a_gate=g.get("gate_seconds") if j["method"]=="spec" else 0.
 needed=[a_first,a_gate,bill["h3_seconds"],cb["coding_seconds"]]
 # A skipped code-dependent video has no H3 bill, but its actual failed coding bill remains.
 if r.get("status")=="SKIP":needed[2]=0.
 service_sum=sum(needed) if all(type(x) in (int,float) for x in needed) else None
 return dict(**{k:j[k] for k in ("id","pilot","difficulty","benchmark","stratum","method","backbone")},prompt=P[j["pilot"]]["prompt"],generation_status=r.get("status","PENDING"),reused_pure=reused,video=video,vlm_status=e.get("status","NOT_RUN"),objective_status=o.get("status","NOT_RUN") if j["difficulty"]=="Medium" else "N/A",vlm_score=vlm,vlm_pass=ez.get("pass"),objective_score=objective,objective_pass=oz.get("strict_pass"),strict_pass=bool(strict) if strict is not None else None,primary_score=objective if j["difficulty"]=="Medium" else vlm,gate_pass=g.get("gate_pass") if j["method"]=="spec" or j["method"]=="pure" else None,gate_status=g.get("status"),failure_diff=g.get("failure_diff") if j["method"]=="spec" else None,failure_diff_tokens=g.get("failure_diff_tokens") if j["method"]=="spec" else None,first_h3_seconds=a_first,verification_seconds=a_gate,total_service_seconds=service_sum,known_service_seconds=total(needed),**bill,**cb,evaluation_receipt=str(R/"evaluation"/(source+".json")) if e else None,objective_receipt=str(R/"objective"/(source+".json")) if o else None,dimension_scores={k:ez[k] for k in ("content","layout","action_time","visual_coherence","objective","mean_raw_rubric","single","multi","video_naturalness") if k in ez},motion_tracking_valid=(all(x.get("tracking_valid",False) for x in oz["objects"]) if "objects" in oz else None))
def aggregate(rs):
 n=len(rs);k=sum(r["strict_pass"] is True for r in rs);v=[r for r in rs if r["generation_status"]=="PASS"]
 sc=[r["primary_score"] for r in rs if r["primary_score"] is not None]
 costs=[r["total_service_seconds"] for r in rs]
 tokens=[r["coding_tokens_known"] for r in rs]
 return dict(n=n,delivered=len(v),primary_scored=len(sc),strict_passes=k,strict_rate=k/n if n else None,strict_wilson95=wilson(k,n),primary_mean=mean(sc),primary_missing_as_zero=total(sc)/n if n else None,vlm_mean=mean([r["vlm_score"] for r in rs]),vlm_scored=sum(r["vlm_score"] is not None for r in rs),vlm_strict_passes=sum(r["vlm_pass"] is True for r in rs),objective_mean=mean([r["objective_score"] for r in rs]),objective_scored=sum(r["objective_score"] is not None for r in rs),gate_early_stops=sum(r["reused_pure"] for r in rs),gate_passes=sum(r["gate_pass"] is True for r in rs),gate_unknown=sum(r["gate_pass"] is None for r in rs if r["method"] in ("pure","spec")),coding_success=sum(r["coding_status"]=="PASS" for r in rs),coding_attempted=sum(r["coding_status"] not in ("NOT_NEEDED","NOT_RUN") for r in rs),coding_tokens_known_total=total(tokens),coding_tokens_known_mean=total(tokens)/n if n else None,coding_tokens_complete=sum(r["usage_complete"] for r in rs),coding_input_known=total([r["input_tokens"] for r in rs]),coding_cached_known=total([r["cached_input_tokens"] for r in rs]),coding_output_known=total([r["output_tokens"] for r in rs]),coding_reasoning_known=total([r["reasoning_tokens"] for r in rs]),total_known_service_seconds=total([r["known_service_seconds"] for r in rs]),mean_known_service_seconds=total([r["known_service_seconds"] for r in rs])/n if n else None,complete_service_rows=sum(type(x) in (int,float) for x in costs),mean_complete_service_seconds=mean(costs),mean_delivered_service_seconds=mean([r["total_service_seconds"] for r in v]),mean_h3_seconds=mean([r["h3_seconds"] for r in rs]),mean_peak_mib=mean([r["peak_mib"] for r in v if not r["reused_pure"]]),mean_coding_seconds=mean([r["coding_seconds"] for r in rs]),motion_tracking_valid=sum(r["motion_tracking_valid"] is True for r in rs),motion_tracking_evaluated=sum(r["motion_tracking_valid"] is not None for r in rs))
def pair(rs,backbone,difficulty):
 ids=[r["id"] for r in M["rows"] if r["difficulty"]==difficulty];rmap={(r["method"],r["backbone"],r["pilot"]):r for r in rs};out=[]
 for id in ids:
  a,b=rmap[("direct",backbone,id)],rmap[("spec",backbone,id)]
  s=b.get("primary_score");d=a.get("primary_score")
  out.append(dict(pilot=id,backbone=backbone,difficulty=difficulty,early_stop=b["reused_pure"],gate_status=b["gate_status"],gate_pass=b["gate_pass"],failure_diff=b["failure_diff"],failure_diff_tokens=b["failure_diff_tokens"],direct_score=d,spec_score=s,delta_score=s-d if s is not None and d is not None else None,direct_vlm=a["vlm_score"],spec_vlm=b["vlm_score"],direct_pass=a["strict_pass"],spec_pass=b["strict_pass"],direct_coding_tokens=a["coding_tokens_known"],spec_coding_tokens=b["coding_tokens_known"],direct_seconds=a["total_service_seconds"],spec_seconds=b["total_service_seconds"],both_delivered=a["generation_status"]==b["generation_status"]=="PASS",both_usage_complete=a["usage_complete"] and b["usage_complete"]))
 return out
def write_csv(path,rs):
 if not rs:return
 fields=list(dict.fromkeys(k for r in rs for k in r));path.parent.mkdir(exist_ok=True,parents=True)
 with path.open("w",encoding="utf-8",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rs)
def fmt(x,n=3):return "—" if x is None else f"{x:.{n}f}" if isinstance(x,float) else str(x)
def pct(x):return "—" if x is None else f"{100*x:.1f}%"
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--final",action="store_true");ap.add_argument("--figures",action="store_true");a=ap.parse_args()
 rows=[mkrow(j) for j in J];groups=[];subgroups=[];pairs=[]
 for d in ("Easy","Medium","Hard"):
  for m,b in (("pure","none"),("direct","qwen"),("direct","closed"),("spec","qwen"),("spec","closed")):
   rs=[r for r in rows if r["difficulty"]==d and r["method"]==m and r["backbone"]==b];groups.append(dict(difficulty=d,method=m,backbone=b,**aggregate(rs)))
   cats=sorted({r["benchmark"] if d=="Hard" else P[r["pilot"]]["category"] if d=="Medium" else "CVB" for r in rs})
   for c in cats:
    rr=[r for r in rs if (r["benchmark"] if d=="Hard" else P[r["pilot"]]["category"] if d=="Medium" else "CVB")==c]
    subgroups.append(dict(difficulty=d,category=c,method=m,backbone=b,**aggregate(rr)))
  for b in ("qwen","closed"):pairs+=pair(rows,b,d)
 gs={(g["difficulty"],g["method"],g["backbone"]):g for g in groups}
 tradeoffs=[]
 for d in ("Easy","Medium","Hard"):
  for b in ("qwen","closed"):
   v=gs[d,"direct",b];s=gs[d,"spec",b];ps=[p for p in pairs if p["difficulty"]==d and p["backbone"]==b and p["gate_pass"] is False];obs=[p for p in ps if p["gate_status"]=="PASS" and p["failure_diff"]]
   token_save=1-s["coding_tokens_known_total"]/v["coding_tokens_known_total"] if v["coding_tokens_known_total"] else None
   tradeoffs.append(dict(difficulty=d,backbone=b,direct_strict=v["strict_rate"],spec_strict=s["strict_rate"],strict_rate_delta=s["strict_rate"]-v["strict_rate"],primary_mean_delta=None if s["primary_mean"] is None or v["primary_mean"] is None else s["primary_mean"]-v["primary_mean"],token_savings_known=token_save,token_savings_complete=v["coding_tokens_complete"]==v["n"] and s["coding_tokens_complete"]==s["n"],known_service_time_ratio=s["mean_known_service_seconds"]/v["mean_known_service_seconds"] if v["mean_known_service_seconds"] else None,early_stops=s["gate_early_stops"],failed_gate_cases=len(ps),failed_gate_paired_scored=sum(p["delta_score"] is not None for p in ps),failed_gate_mean_delta=mean([p["delta_score"] for p in ps]),failed_gate_direct_pass=sum(p["direct_pass"] is True for p in ps),failed_gate_spec_pass=sum(p["spec_pass"] is True for p in ps),technical_gate_fallbacks=sum(p["gate_status"]!="PASS" for p in ps),observed_diff_pairs=len(obs),observed_diff_paired_scored=sum(p["delta_score"] is not None for p in obs),observed_diff_mean_delta=mean([p["delta_score"] for p in obs])))
 perf={m:get(R/("p5_perf_"+m+".json")) for m in ("pure","ref")}
 unique={r["video"]["sha256"]:r["video"]["path"] for r in rows if r["video"]}
 source_rows=[r for r in rows if not r["reused_pure"]]
 gate_rows=[get(R/"gates"/(p["id"]+".json")) for p in M["rows"]]
 gate_matrix={}
 for d in ("Easy","Medium","Hard"):
  r=[x for x in rows if x["method"]=="pure" and x["difficulty"]==d];gate_matrix[d]={"gate_pass":sum(x["gate_pass"] is True for x in r),"strict_pass":sum(x["strict_pass"] is True for x in r),"false_accept_known":sum(x["gate_pass"] is True and x["strict_pass"] is False for x in r),"false_reject_known":sum(x["gate_pass"] is False and x["gate_status"]=="PASS" and x["strict_pass"] is True for x in r),"technical_gate_failures":sum(x["gate_status"] not in (None,"PASS") for x in r),"gate_unknown":sum(x["gate_pass"] is None for x in r),"strict_unknown":sum(x["strict_pass"] is None for x in r),"n":len(r)}
 counts=collections.Counter(r["generation_status"] for r in rows)
 scored=sum(r["strict_pass"] is not None for r in rows)
 complete=counts.get("PASS",0)==120 and scored==120 and all(r["vlm_score"] is not None for r in rows if r["generation_status"]=="PASS")
 shutdown=get(R/"p5_finalization.json")
 ctrl=get(R/"controller.json")
 ts0=iso(M["frozen_at"]);ts1=iso(shutdown.get("at")) if a.final and shutdown else datetime.datetime.now(datetime.timezone.utc)
 makespan=(ts1-ts0).total_seconds() if ts0 and ts1 else None
 races=[w for w in ctrl.get("history",[]) if w.get("foreign")]
 resource_overhead=dict(foreign_yield_workers=len(races),foreign_yield_jobs=sum(len(w.get("missing",[])) for w in races),foreign_yield_wall_seconds=sum((iso(w["finished_at"])-iso(w["started_at"])).total_seconds() for w in races if iso(w.get("started_at")) and iso(w.get("finished_at"))),campaign_seconds_since_freeze=makespan)

 shadows=[read(p) for p in (R/"gate_shadow_recovery").glob("*.json")]
 holdout=get(R/"p5_holdout_similarity_audit.json")
 prod=[]
 for mode in ("pure","ref"):
  wr=[w for k,w in workers.items() if not k.startswith("perf_") and w.get("mode")==mode]
  br=[b for w in wr for b in w.get("batches",[])]
  rr=[r for r in rows if not r["reused_pure"] and r["generation_status"]=="PASS" and ((r["method"]=="pure")== (mode=="pure"))]
  prod.append(dict(mode=mode,workers=len(wr),batches=len(br),batch_sizes=[len(b["jobs"]) for b in br],model_loads=len(wr),physical_outputs=len(rr),median_amortized_service_seconds=med([r["h3_seconds"] for r in rr]),mean_amortized_service_seconds=mean([r["h3_seconds"] for r in rr]),mean_per_video_device_move_seconds=mean([sum(b["shared_seconds"].values())/len(b["jobs"]) for b in br if b.get("jobs")]),peak_allocated_mib=max([r["peak_mib"] for r in rr if r["peak_mib"] is not None],default=None)))

 overall_cost=[]
 for b in ("qwen","closed"):
  dt=aggregate([r for r in rows if r["method"]=="direct" and r["backbone"]==b]);sp=aggregate([r for r in rows if r["method"]=="spec" and r["backbone"]==b]);overall_cost.append(dict(backbone=b,direct=dt,spec=sp,token_savings_known=1-sp["coding_tokens_known_total"]/dt["coding_tokens_known_total"] if dt["coding_tokens_known_total"] else None,strict_rate_delta=sp["strict_rate"]-dt["strict_rate"]))
 s=dict(stage="P5",status=("PASS" if complete else "PARTIAL") if a.final else "RUNNING",at=now(),manifest=str(X/"configs/p5_manifest.json"),manifest_sha256=sha(X/"configs/p5_manifest.json"),manifest_frozen_at=M["frozen_at"],campaign_makespan_seconds=makespan,resource_overhead=resource_overhead,frozen_selection=M["selection"],source_hashes=M["generation"]["core_source_hashes"],planned_logical=120,logical_status=dict(counts),primary_scored=scored,unique_videos=len(unique),reused_logical=sum(r["reused_pure"] for r in rows),performance=perf,production_residency=prod,gate_shadow_recovery=shadows,holdout_similarity=holdout,groups=groups,subgroups=subgroups,paired_failure_diff=pairs,tradeoffs=tradeoffs,overall_cost=overall_cost,gate_vs_final=gate_matrix,actual_physical_coding_bill=dict(input_tokens_known=total([r["input_tokens"] for r in source_rows]),output_tokens_known=total([r["output_tokens"] for r in source_rows]),reasoning_tokens_known=total([r["reasoning_tokens"] for r in source_rows]),coding_tokens_known=total([r["coding_tokens_known"] for r in source_rows]),coding_calls=total([r["calls"] for r in source_rows])),generation_controller=ctrl,finalization=shutdown,rows=rows,notes=["Final pass: Easy prompt-only VLM; Medium objective; Hard frozen VGIF/PhyGen adapter. Missing scores remain null and not passes.","Medium uses adapted non-VLM detector and sparse tracking, not official leaderboard scores. Gate and final Medium objective are the same tests; use separate VLM evidence for independence.","Known token/time sums include attempted coding and failed routes where receipts exist; incomplete usage is not treated as exact; output includes reasoning, not double-counted.","Stage service wall = base H3 (spec only) + lightweight gate (spec only) + coding including proxy + final H3 with worker model-load / cleanup amortized. Excludes common final scoring and inter-stage queue waits; actual campaign makespan separately from controller. Aliases pay original pure cost in counterfactual, not twice physically.","Difficulty strata are operational task groups, not empirically calibrated difficulty; new Hard IDs do not imply new underlying law/template or pretraining nonexposure."])
 write(R/"p5_summary.json",s)
 write_csv(R/"p5_rows.csv",rows);write_csv(R/"p5_group_table.csv",groups);write_csv(R/"p5_subgroup_table.csv",subgroups);write_csv(R/"p5_failure_diff_pairs.csv",pairs);write_csv(R/"p5_tradeoffs.csv",tradeoffs)
 md=["# Stage P5 — 常驻 H3 / 难易分层 / Video-First / 独立 Holdout",f"- 状态：**{s['status']}**；冻结哈希 `{s['manifest_sha256']}`；逻辑覆盖 {counts.get('PASS',0)}/120 视频，{scored}/120 严格评测，独立物理视频 {len(unique)}，复用 {s['reused_logical']}。",f"- 生成前冻结 {M['frozen_at']}；Easy/Medium/Hard = 4/12/8，新 Hard 8 条与旧20无 ID / 规范化文本重叠。旧法则或模板相似不等于概念分布外；本试验不作大规模泛化结论。","- Medium 采用官方 T2V-CompBench V2 prompt/metadata；4 空间、4 运动、4 数量（官方 object interactions 是 MLLM，故该桶选 numeracy，不伪造非 VLM 官方交互分）。DINO/SAM ViT-B/CoTracker3 是非生成式检测/分割/跟踪适配，非官方排行榜复现。","- Easy 不访问 CVB proxy 或 reference；全部生成输入无参考图。Hard Core v2 字节冻结，Failure-Diff 仅进 coding，最终 H3 回到原 Prompt + 原定颜色图例。","","## H3 常驻速度与同口径核验","| 模式 | 冷启动 wall(s) | 常驻 2条摊销(s/条) | 常驻 steady(s/条) | 提速 | 同口径 |","|---|---:|---:|---:|---:|---|"]
 for m,p in perf.items():
  cold=p.get("cold_guard",{}).get("wall_seconds");sr=p.get("amortized_per_video_seconds");steady=mean(p.get("steady_service_seconds",[]));par=p.get("parity_acceptance",{})
  ps=[x["psnr"] for x in par.get("details",[])]
  detail=p.get("status","NOT_RUN")+"; "+("first exact, repeated PSNR="+str(ps[-1].get("average_db")) if ps else "exact check or incomplete")
  md.append(f"| {m} | {fmt(cold,1)} | {fmt(sr,1)} | {fmt(steady,1)} | {fmt(p.get('raw_wall_speedup'),2)}× | {detail} |")
 md += ["","生产批次实测（非同一 prompt 的冷/热对照，不能据此另算加速比）：","| 模式 | 常驻 worker(加载次数) | 批次数 | 每批条数 | H3服务时间中位数(s/条) | 峰值显存(MiB) |","|---|---:|---:|---|---:|---:|"]
 for q in prod:md.append(f"| {q['mode']} | {q['workers']} | {q['batches']} | {q['batch_sizes']} | {fmt(q['median_amortized_service_seconds'],1)} | {fmt(q['peak_allocated_mib'],0)} |")
 md += ["","## 三组难易分层主表","| 难度 | 方法/Backbone | 成片 | 严格通过 | VLM mean (n) | 非VLM mean (n) | Coding Token/题(已知) | 服务耗时s/题(已知) |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for g in groups:
  label=f"{g['method']}/{g['backbone']}"
  md.append(f"| {g['difficulty']} | {label} | {g['delivered']}/{g['n']} | {g['strict_passes']}/{g['n']} ({pct(g['strict_rate'])}) | {fmt(g['vlm_mean'])} ({g['vlm_scored']}) | {fmt(g['objective_mean'])} ({g['objective_scored']}) | {fmt(g['coding_tokens_known_mean'],1)} | {fmt(g['mean_known_service_seconds'],1)} |")
 md += ["","严格率按冻结分母，缺失不算通过；均分是可评分样本均分，JSON 同时保留零下界和 Wilson 95% 区间。已知 token/耗时为记录覆盖下界，完整性见 JSON。不同难度 VLM/客观量纲不同，不跨基准盲目取均值。","","## Video-First 早停与 Failure-Diff 配对","| 难度 | Gate 通过 | Pure 最终严格通过 | 已知误接受 | 已知误拒绝 | 技术性 fail-closed |","|---|---:|---:|---:|---:|---:|"]
 for d,g in gate_matrix.items():md.append(f"| {d} | {g['gate_pass']}/{g['n']} | {g['strict_pass']}/{g['n']} | {g['false_accept_known']} | {g['false_reject_known']} | {g['technical_gate_failures']} |")
 md += ["","| 难度 | Backbone | 早停 | Token 节省(已知) | Spec/Direct 服务时间比 | 严格率变化 | 未过 Gate 配对分差 | 真正观测 Diff 配对分差 |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for x in tradeoffs:
  md.append(f"| {x['difficulty']} | {x['backbone']} | {x['early_stops']} | {pct(x['token_savings_known'])}{'' if x['token_savings_complete'] else ' (账本不完整)'} | {fmt(x['known_service_time_ratio'],2)} | {pct(x['strict_rate_delta'])} | {fmt(x['failed_gate_mean_delta'])} ({x['failed_gate_paired_scored']}/{x['failed_gate_cases']}) | {fmt(x['observed_diff_mean_delta'])} ({x['observed_diff_paired_scored']}/{x['observed_diff_pairs']}) |")
 md += ["","## 24题成本总账（不跨异质评分取均值）","| Backbone | 方法 | Coding Input | Coding Output(含Reasoning) | Reasoning | 总 Coding Token | 总服务秒 | token 完整题数 |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for v in overall_cost:
  for m in ("direct","spec"):
   z=v[m];md.append(f"| {v['backbone']} | {m} | {z['coding_input_known']} | {z['coding_output_known']} | {z['coding_reasoning_known']} | {z['coding_tokens_known_total']} | {fmt(z['total_known_service_seconds'],1)} | {z['coding_tokens_complete']}/24 |")
  md.append(f"<!-- {v['backbone']} known token savings: {pct(v['token_savings_known'])} -->")
 md += ["","## 分类细表（Medium 客观指标 / Hard 官方协议适配）","| 类别 | 方法/Backbone | 严格通过 | VLM | 客观分 |","|---|---|---:|---:|---:|"]
 for g in subgroups:
  if g["difficulty"]=="Easy":continue
  md.append(f"| {g['category']} | {g['method']}/{g['backbone']} | {g['strict_passes']}/{g['n']} | {fmt(g['vlm_mean'])} | {fmt(g['objective_mean'])} |")
 if shadows:
  md += ["","## 早停媒体打包故障敏感性（不改变主矩阵）"]
  for q in shadows:md.append(f"- {q['pilot']}: as-run fail-closed；修复图片原子写入后同 prompt/seed 的影子 Gate 结果 {q['shadow_gate_pass']}，未改变任何已执行的 coding/生成或主矩阵早停统计。")
  md.append("- 两个技术 fallback 不等价于真正观测到 Failure-Diff，故已从“真正观测 Diff 配对分差”中排除。")
 if holdout:
  md += ["","## 新题冻结与模板相似性审计","| Hard ID | 最相似旧 prompt | 规范化字符相似度 |","|---|---|---:|"]
  for q in holdout["rows"]:md.append(f"| {q['id']} | {q['nearest_old_id']} | {fmt(q['normalized_character_similarity'])} |")
  md.append("四条 PhyGen 新 ID 使用相同物理法则/相似模板；不能把这一结果称为完全概念外推。VGIF 同样只是新 prompt 的小规模留出。")
 md += ["",f"- 生成前冻结以来实际 campaign wall：{fmt(makespan,1)} 秒（含共享 GPU 等待、并行队列与多次隔离旗舰 API）；守护进程因外部 GPU 进程让出 {len(races)} 次。与每题服务耗时不是同一个口径。","","## 解释边界与交付",*["- "+q for q in s["notes"]],"- 逐题完整证据：p5_rows.csv；独立成对结果：p5_failure_diff_pairs.csv；分类表：p5_subgroup_table.csv；结构化汇总 p5_summary.json。"]
 if shutdown:md.append(f"- 封盘审计：{shutdown.get('status')}；检查 GPU 清理、上游 git、视频哈希、核心冻结、矩阵完整性，见 p5_finalization.json。")
 (R/"p5_report.md").write_text("\n".join(md)+"\n",encoding="utf-8")
 if a.figures:
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt
  fig,axs=plt.subplots(3,2,figsize=(13,13),constrained_layout=True)
  colors={"pure":"#334155","direct":"#2563eb","spec":"#e9652c"}
  markers={"none":"o","qwen":"s","closed":"^"}
  for i,d in enumerate(("Easy","Medium","Hard")):
   for col,xkey in enumerate(("mean_known_service_seconds","coding_tokens_known_mean")):
    ax=axs[i,col];gg=[g for g in groups if g["difficulty"]==d]
    for g in gg:
     x=g[xkey];y=g["strict_rate"]*100
     ax.scatter(x,y,c=colors[g["method"]],marker=markers[g["backbone"]],s=85,zorder=3)
     ax.annotate(g["method"]+("" if g["backbone"]=="none" else "–"+g["backbone"]),(x,y),xytext=(4,5),textcoords="offset points",fontsize=8)
    for b in ("qwen","closed"):
     pts=[g for g in gg if g["backbone"] in ("none",b)]
     f=[g for g in pts if not any(h[xkey]<=g[xkey] and h["strict_rate"]>=g["strict_rate"] and (h[xkey]<g[xkey] or h["strict_rate"]>g["strict_rate"]) for h in pts)]
     f.sort(key=lambda z:z[xkey])
     if len(f)>1:ax.plot([g[xkey] for g in f],[g["strict_rate"]*100 for g in f],"--",alpha=.6,label=b+" frontier")
    ax.set_ylim(-6,108);ax.set_title(d+" ("+str(gg[0]["n"])+")")
    ax.set_xlabel("Mean observed service time / prompt (s)" if col==0 else "Known coding input + output tokens / prompt")
    ax.set_ylabel("Strict pass on frozen denominator (%)");ax.grid(alpha=.2)
    if ax.get_legend_handles_labels()[0]:ax.legend(loc="upper right",fontsize=8)
  fig.suptitle("P5 difficulty-stratified latency/token Pareto — fixed seed, no image references",fontsize=15)
  (R/"figures").mkdir(exist_ok=True);fig.savefig(R/"figures/p5_pareto.png",dpi=180);plt.close(fig)
  fig,ax=plt.subplots(figsize=(10,4.8),constrained_layout=True)
  dlist=["Easy","Medium","Hard"];xx=list(range(3));w=.15
  for i,(m,b) in enumerate((("pure","none"),("direct","qwen"),("spec","qwen"),("direct","closed"),("spec","closed"))):
   a0=[gs[d,m,b]["strict_rate"]*100 for d in dlist];ax.bar([x+(i-2)*w for x in xx],a0,width=w,label=m+"/"+b,color=colors[m],alpha=1 if b!="closed" else .65,hatch="//" if b=="closed" else None)
  ax.set_xticks(xx,dlist);ax.set_ylabel("Strict pass (%)");ax.set_ylim(0,100);ax.grid(axis="y",alpha=.2);ax.legend(fontsize=8,ncol=3);fig.savefig(R/"figures/p5_strict_pass.png",dpi=180);plt.close(fig)
 print(s["status"],dict(counts),"scored",scored,"unique",len(unique),flush=True)
if __name__=="__main__":main()
