from common import *
import math,collections,statistics,argparse
F=X/"configs/pilot_20_manifest.json";M=read(F);J=read(X/"configs/render_jobs.json");P={r["id"]:r for r in M["rows"]};R=X/"reports"
assert len(P)==20 and len(J)==36 and sha(F)=="84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89"
def optional(p):return read(p) if Path(p).exists() else {}
def mean(v):
 v=[x for x in v if isinstance(x,(int,float)) and not isinstance(x,bool)]
 return statistics.mean(v) if v else None
def fmt(v,n=3):
 if v is None:return "—"
 if isinstance(v,bool):return "通过" if v else "未通过"
 if isinstance(v,int):return str(v)
 if isinstance(v,float):return f"{v:.{n}f}"
 return str(v).replace("|","\\|").replace("\n"," ")
def ci(k,n):
 if not n:return None
 z=1.959963984540054;p=k/n;d=1+z*z/n;mid=(p+z*z/(2*n))/d;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return [max(0,mid-half),min(1,mid+half)]
def status(job):
 g=optional(R/"runs"/(job["id"]+".json"));e=optional(R/"evaluation"/(job["id"]+".json"));c=optional(R/"coding"/(job["id"]+".json")) if job["type"]=="ref" else {}
 w=g.get("worker") or {};v=w.get("video");z=e.get("result") if e.get("status")=="PASS" else None
 r={**job,"category":P[job["pilot"]]["category"],"stratum":P[job["pilot"]]["stratum"],"generation_status":g.get("status","NOT_RUN"),
    "evaluation_status":e.get("status","NOT_RUN"),"score":z.get("score") if z else None,"pass":z.get("pass") if z else None,
    "generation_receipt":str(R/"runs"/(job["id"]+".json")),"evaluation_receipt":str(R/"evaluation"/(job["id"]+".json")),
    "generation_error":g.get("reason") or w.get("error") or g.get("error"),"evaluation_error":e.get("error"),"gpu":g.get("gpu_id"),"peak_vram_mib":g.get("peak_vram_mib"),
    "process_wall_seconds":g.get("process_wall_sec"),"h3_phase_seconds":w.get("phase_seconds"),"h3_seconds":w.get("to_video_seconds"),"video":v,
    "steps_executed":len(w.get("step_trace",[])) if w else None,"reference_policy":w.get("reference_policy"),"foreign_conflicts":g.get("foreign_conflicts"),
    "objective":z.get("objective") if z else None,"subjective_code":z.get("subjective_code") if z else None,"vgif_score_paper":z.get("score_paper") if z else None,
    "raw_mean_rubric":z.get("mean_raw_rubric") if z else None,"causal_correct":z.get("causal_correct") if z else None,"causal_count":z.get("causal_count") if z else None,
    "vgif_rubric":z.get("rubric") if z else None,"phy_single":z.get("single") if z else None,"phy_multi":z.get("multi") if z else None,"phy_video":z.get("video_naturalness") if z else None,"phy_raw_mean":z.get("raw_mean_0_3") if z else None,
    "failure_tags":z.get("failure_tags",{}) if z else {},"direct_failure_ids":z.get("direct_failure_ids",[]) if z else [],"blocked_ids":z.get("blocked_ids",[]) if z else []}
 if v and g.get("status")=="PASS":
  path=Path(v["path"]); r["video_verified"]=path.is_file() and sha(path)==v["sha256"] and (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(WIDTH,HEIGHT,FRAMES,FPS,1)
 if z and e.get("status")=="PASS":r["evaluation_verified"]=bool(v and e["video_sha256"]==v["sha256"] and e["protocol_sha256"]==sha(X/"configs/evaluation_adapter.json"))
 if r.get("video_verified") is False or r.get("evaluation_verified") is False:r["pass"]=None;r["score"]=None
 if job["type"]=="ref":
  base=X/"artifacts/coding"/job["id"];mc=optional(R/"token_audit"/(job["id"]+".json")) or c.get("model_cost",{});tokens=mc.get("tokens",{});rr=[]
  for path in base.rglob(".p3_render_receipts/*.json"):
   try:rr.append(read(path))
   except Exception:pass
  rr=list({q.get("started_at","")+q.get("workspace",""):q for q in rr}.values())
  actual=[q for q in rr if q.get("mode")=="cvm" or (q.get("mode")=="coda" and "blender" in str(q.get("command",[None])[0]))]
  r.update(coding_status=c.get("status","NOT_RUN"),coding_error=c.get("error"),coding_receipt=str(R/"coding"/(job["id"]+".json")),
    coding_wall_seconds=c.get("wall_seconds"),coding_timing_basis=c.get("timing_basis","original runner measured wall"),receipt_recovery=c.get("receipt_recovery"),model_seconds_sum=mc.get("model_seconds_sum"),input_tokens=tokens.get("input_tokens"),cached_input_tokens=tokens.get("cached_input_tokens"),
    output_tokens=tokens.get("output_tokens"),reasoning_tokens=tokens.get("reasoning_tokens"),token_receipt_coverage={k:tokens.get(k+"_known_turns") for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")},
    token_known_sums={k:tokens.get(k+"_known_sum") for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")},
    reasoning_count_bases=mc.get("reasoning_count_bases"),policy_phase_breakdown=mc.get("policy_phase_breakdown"),token_usage_complete=mc.get("complete_usage"),model_calls=mc.get("attempted_model_calls"),model_calls_with_usage=mc.get("usage_reported_calls"),model_error_calls=mc.get("model_error_calls"),
    main_interaction_rounds=c.get("interaction_rounds"),tool_calls=c.get("tool_calls"),tool_errors=c.get("tool_errors"),tool_error_rate=(c.get("tool_errors",0)/c["tool_calls"] if c.get("tool_calls") else None),
    render_calls=c.get("render_calls"),render_errors=c.get("render_errors"),render_tool_seconds_sum=c.get("render_seconds_sum"),
    remote_render_calls=len(actual),remote_render_seconds_sum=sum(q.get("wall_seconds",0) for q in actual) if actual else None,
    remote_render_peak_vram_mib=max((q.get("peak_vram_mib",0) for q in actual),default=None),
    team_tasks=len(c.get("team",{}).get("tasks",[])) if c.get("team") else (1 if c else None),team=c.get("team"),
    proxy=c.get("proxy"),native_proxy=c.get("native_proxy"),proxy_normalization=c.get("proxy_normalization"),proxy_normalization_seconds=c.get("proxy_normalization_seconds"))
  if c.get("proxy"):
   p=Path(c["proxy"]["path"]);r["proxy_verified"]=p.is_file() and sha(p)==c["proxy"]["sha256"]
  if job["method"]=="coda":
   ac=base/"episode/scene/.harness/acceptance/0"
   latest=optional(ac/"latest.json");rejected=optional(ac/"rejected_versions.json") if (ac/"rejected_versions.json").exists() else []
   r["coda_acceptance"]={"independent_review_sessions":len(list((ac/"reviews").glob("*/workspace"))),"rejected_versions":len(rejected),"last_verdict":latest.get("verdict"),"remaining_issues":c.get("harness_result",{}).get("remaining_issues",[]),"delegated_coding_children":max(0,len(c.get("team",{}).get("tasks",[]))-1),"technical_evidence_receipts":len(list(ac.glob("reviews/*/workspace/inputs/technical_delivery.json"))),"resumed_after_context_failure":c.get("resumed_after_context_failure",False),"previous_attempt_wall_seconds":c.get("previous_wall_seconds")}
  def delta(a,b):
   try:return (datetime.datetime.fromisoformat(b)-datetime.datetime.fromisoformat(a)).total_seconds()
   except (ValueError,TypeError):return None
  r["evaluation_wall_seconds"]=delta(e.get("started_at"),e.get("finished_at"))
  r["observed_end_to_end_wall_seconds"]=delta(c.get("started_at"),e.get("finished_at")) if c and e else None
 return r
def rate(rows):
 n=len(rows);valid=[r for r in rows if r["pass"] is not None];k=sum(r["pass"] is True for r in valid)
 return {"planned":n,"valid_evaluations":len(valid),"passed":k,"failed_semantic":len(valid)-k,"technical_missing":n-len(valid),"p_pass":k/n if n else None,"p_pass_valid_only":k/len(valid) if valid else None,"wilson95_planned":ci(k,n),"mean_score":mean([r["score"] for r in valid]),"mean_h3_wall_seconds":mean([r["process_wall_seconds"] for r in rows if r["generation_status"]=="PASS"]),"mean_peak_vram_mib":mean([r["peak_vram_mib"] for r in rows if r["generation_status"]=="PASS"])}
def pure_report(rows):
 total=rate(rows);by={b:rate([r for r in rows if r["benchmark"]==b]) for b in ("VGIF","PhyGen")};tag_nodes=collections.Counter();tag_cases=collections.Counter();blocked_tags=collections.Counter();blocked_case_tags=collections.Counter();blocked=0;causal_failed=0
 for r in rows:
  if r["pass"] is None:continue
  tag_nodes.update(r["failure_tags"]);tag_cases.update(r["failure_tags"].keys());blocked+=len(r["blocked_ids"])
  if r["benchmark"]=="VGIF":
   tags=P[r["pilot"]].get("question_diagnostic_tags",{});b=[tags.get(q,"other") for q in r["blocked_ids"]];blocked_tags.update(b);blocked_case_tags.update(set(b))
  causal_failed+=int(r.get("causal_count") is not None and r["causal_correct"]<r["causal_count"])
 relax=[r for r in rows if r["pass"] is not None and ((r["benchmark"]=="VGIF" and r["objective"]>=.8) or (r["benchmark"]=="PhyGen" and r["phy_raw_mean"]>=2))]
 s={"stage":"P3","created_at":now(),"status":"PASS" if total["valid_evaluations"]==20 else "PARTIAL","manifest":str(F),"manifest_sha256":sha(F),"frozen_at":M["frozen_at"],
   "dataset_sources":M["dataset_sources"],"selection":M["selection"],"generation_protocol":M["generation"],"evaluation_protocol":M["evaluation"],
   "evaluation_adapter":str(X/"configs/evaluation_adapter.json"),"evaluation_adapter_sha256":sha(X/"configs/evaluation_adapter.json"),"transport_amendments":optional(X/"configs/evaluation_transport_amendments.json"),
   "total":total,"by_benchmark":by,"diagnostics":{"direct_failure_counts":dict(tag_nodes),"case_failure_counts_overlapping":dict(tag_cases),"dependency_blocked_by_tag":dict(blocked_tags),"dependency_blocked_cases_by_tag":dict(blocked_case_tags),"vgif_dependency_blocked_nodes":blocked,"vgif_cases_with_uncredited_causal_qa":causal_failed},
   "relaxed_sensitivity":{"definition":"VGIF objective>=0.8 only; PhyGen mean of three raw discrete stages>=2; secondary, not used for P4 gate","passed":len(relax),"p_pass":len(relax)/20},
   "p4_recommendation":("Selective verification/correction outer loop recommended; not a population estimate." if total["p_pass"]<.8 else "Direct-first with fallback recommended.") if total["valid_evaluations"]==20 else "Incomplete; do not claim a measured 20-case pass rate until all evaluations verified.",
   "rows":rows,"reference_policy":optional(X/"configs/ref_policy.json")}
 write(R/"p3_pass_rate_20.json",s)
 md=["# P3 — 20-Pilot 纯文生视频一次通过率",f"**状态：{s['status']}；冻结时间：{s['frozen_at']}**",f"Manifest：{F}（SHA-256 {sha(F)}）。生成前按类别内 SHA256 排序选题，各10题；E0的4题也同一时刻冻结。未按生成结果挑题。",
     "官方来源：[VGIF-Bench paper](https://arxiv.org/abs/2607.13527)、[VGIF-Score released code](https://github.com/PRIS-CV/VGIF-SCORE)、[VGIF official dataset](https://huggingface.co/datasets/Notyourkev/VGIF-Bench)；[PhyGenBench paper](https://arxiv.org/abs/2410.05363)、[PhyGenEval released code](https://github.com/OpenGVLab/PhyGenBench)。具体 commit、数据 SHA、分层候选全集见 JSON。",
     "VGIF 相近类别包括层次空间运镜、室内外过渡、重复门廊及遮挡重现；未找到严格镜头移开后回访原区间的完全对应原题，以相近任务覆盖。",
     "H3 原生 t2va base transformer，seed42、20次实际更新（21 sigma 点）、960×544/124f/24FPS，纯文字，无 proxy/参考图。一次生成，不重抽。",
     "VGIF 使用发布版 ST-DAG 依赖计分与 AutoRubric（Cin/Pur/Mot/Phy），本地 Qwen3.8-27B 替代原评测模型；主分数用发布代码 rating/5，同时保留论文 (rating−1)/4 归一化。PhyGen 使用官方单图、多图、视频自然度三阶段原问题/描述，Qwen 替代原 CLIP/VQAScore/GPT4o 等模型，因此**不是官方排行榜可直接横比的原始分数**。",
     "预冻结操作性通过门槛（非官方二值规则）：VGIF objective≥0.8、所有 causal QA 得分、平均 rubric≥3；PhyGen 三阶段均≥2。",
     "## 一次直出通过率",f"**{total['passed']}/{total['planned']} = {100*total['p_pass']:.1f}%**（有效评分 {total['valid_evaluations']}，语义失败 {total['failed_semantic']}，技术缺失 {total['technical_missing']}）。Wilson 95% 区间 {100*total['wilson95_planned'][0]:.1f}%–{100*total['wilson95_planned'][1]:.1f}%。",
     "", "| 数据集 | 通过/计划 | 有效评分 | 平均 Score | 平均 H3 进程秒 | 平均峰值 MiB |","|---|---:|---:|---:|---:|---:|"]
 for b,a in by.items():md.append(f"| {b} | {a['passed']}/{a['planned']} | {a['valid_evaluations']} | {fmt(a['mean_score'])} | {fmt(a['mean_h3_wall_seconds'],1)} | {fmt(a['mean_peak_vram_mib'],1)} |")
 md += ["","## 20 题逐项结果","","| ID | 分层 | VGIF Obj | VGIF Sub | Causal | Phy single/multi/video | 主 Score | Pass | H3 秒 | Max MiB |","|---|---|---:|---:|---|---|---:|---|---:|---:|"]
 for r in rows:
  causal=f"{r['causal_correct']}/{r['causal_count']}" if r['causal_count'] is not None else "—"
  phy="/".join(fmt(r[k]) for k in ("phy_single","phy_multi","phy_video")) if r["phy_single"] is not None else "—"
  md.append(f"| {r['pilot']} | {fmt(r['stratum'])} | {fmt(r['objective'])} | {fmt(r['subjective_code'])} | {causal} | {phy} | {fmt(r['score'])} | {fmt(r['pass'])} | {fmt(r['process_wall_seconds'],1)} | {fmt(r['peak_vram_mib'])} |")
 md += ["","## 失败类型（可重叠）","","| 诊断 | 直接错误问题/阶段数 | 直接错误案例数 | 依赖阻断节点数 | 阻断案例数 |","|---|---:|---:|---:|---:|"]
 for k in sorted(set(tag_nodes)|set(blocked_tags)|{t for q in P.values() for t in q.get("question_diagnostic_tags",{}).values()}):md.append(f"| {k} | {tag_nodes[k]} | {tag_cases[k]} | {blocked_tags[k]} | {blocked_case_tags[k]} |")
 md += ["",f"VGIF 因上游依赖未通过而阻断的节点数：{blocked}；存在 causal QA 未获分的 VGIF 案例数：{causal_failed}。直接错误与依赖阻断分开统计。",f"宽松敏感性分析（不作为主门槛）：{len(relax)}/20 = {len(relax)/20:.1%}。",
        "## 对 P4 的决策",s["p4_recommendation"],"这是确定性困难任务分层 pilot，不是完整基准总体的无偏估计；小样本区间和本地判分器偏差均须保留。"]
 (R/"p3_pass_rate_20.md").write_text("\n".join(md)+"\n")
 return s
def e0_report(rows,pure,final=False):
 pu={r["pilot"]:r for r in pure["rows"]};groups={}
 for r in rows:
  r["delta_vs_pure"]=r["score"]-pu[r["pilot"]]["score"] if r["score"] is not None and pu[r["pilot"]]["score"] is not None else None
  r["pure_score"]=pu[r["pilot"]]["score"];r["pure_pass"]=pu[r["pilot"]]["pass"]
 for method in ("cvm","coda"):
  for model in ("qwen","closed"):
   a=[r for r in rows if r["method"]==method and r["backbone"]==model];g=rate(a)
   g.update(coding_success=sum(r["coding_status"]=="PASS" for r in a),h3_success=sum(r["generation_status"]=="PASS" for r in a),
       mean_input_tokens=mean([r["input_tokens"] for r in a]),mean_cached_input_tokens=mean([r["cached_input_tokens"] for r in a]),
       mean_output_tokens=mean([r["output_tokens"] for r in a]),mean_reasoning_tokens=mean([r["reasoning_tokens"] for r in a]),
       mean_coding_wall_sec=mean([r["coding_wall_seconds"] for r in a]),mean_render_tool_seconds=mean([r["render_tool_seconds_sum"] for r in a]),
       mean_delta_vs_pure=mean([r["delta_vs_pure"] for r in a]),mean_tool_error_rate=mean([r["tool_error_rate"] for r in a]))
   groups[method+"__"+model]=g
 complete=sum(bool(r["coding_status"]=="PASS" and r["generation_status"]=="PASS" and r["evaluation_status"]=="PASS" and r.get("proxy_verified") and r.get("video_verified") and r.get("evaluation_verified")) for r in rows)
 cleanup=optional(R/"p3_finalization.json")
 s={"stage":"P3 E0","created_at":now(),"status":"PASS" if complete==16 and final and cleanup.get("status")=="PASS" else "PARTIAL" if final else "RUNNING",
  "cells_planned":16,"complete_cells":complete,"manifest":str(F),"manifest_sha256":sha(F),"e0":M["e0"],"common_renderer":optional(X/"configs/ref_policy.json"),
  "coding_protocols":{"cvm":"Released CVM agent/task/Three.js runtime contract, same explicit tool loop for both backbones; official Copilot CLI replaced by model-specific transport; trusted renderer and four visual refinements.",
   "coda":"Released Coda-DaVinci recursive Team, Blender CYCLES render/encode, skills, tool/acceptance workflow and independent reviewer. Stop at proxy; common H3 outside. External image/video generation disabled. Same H200 Blender 4.5.3 renderer for both, isolated per-agent mirrors and identical trusted warm CUDA cache.",
   "qwen":"same local Qwen3.8-27B weights; initial xhigh/temp0.2 then medium and released-model recommended sampling after recorded length truncations; seed42, actual raw usage, second identical coding replica",
   "closed":"local isolated codex exec gpt-6.2-astra xhigh, fresh no-memory runtime each model turn, no native tools or project mounts, only current-task transcript and renderer images; exact turn.completed usage",
   "tokens":"input_tokens includes cached_input_tokens; output_tokens includes reasoning_tokens (not additive). Missing provider fields remain null; raw receipts preserved. Model calls include root/child/reviewer/compaction/retries where usage returned. Timing is concurrent observed wall, not isolated latency."},
  "group_statistics":groups,"rows":rows,"cleanup":cleanup,"qwen_service":optional(R/"qwen_service.json"),"qwen_coding_service":optional(R/"qwen_coding_service.json"),"dispatch":optional(R/"qwen_dispatch.json"),"qwen_coding_policy_amendment":optional(R/"qwen_coding_policy.json"),"qwen_coding_policy_v2":optional(R/"qwen_coding_policy_v2.json"),"qwen_coding_policy_v3":optional(R/"qwen_coding_policy_v3.json"),"qwen_coding_policy_v4":optional(R/"qwen_coding_policy_v4.json"),"qwen_coding_policy_v5":optional(R/"qwen_coding_policy_v5.json"),"qwen_coding2_service":optional(R/"qwen_coding2_service.json"),"closed_session_audit":str(R/"closed_session_audit.json")}
 write(R/"p3_e0_cost_accounting.json",s)
 md=["# P3 E0 — CVM / Coda-DaVinci 真机 Coding 成本拆账",f"**状态：{s['status']}；有效完整闭环 {complete}/16**",f"冻结四题：{', '.join(M['e0']['ids'])}；四题×两方法×两 backbone。纯文生视频见同目录 P3 pass report。",
     "CVM 发布程序合约与 Three.js 渲染；[Coda-DaVinci](https://github.com/FrankYang-17/Coda) 发布 Blender/递归 agent/独立验收工具。CVM 的 Copilot 调用替换为同样的显式文件/渲染工具循环；Coda 使用原 Team 与官方角色提示，停止在 proxy 交付（不调用自带外部最终生成器）。两边不改上游。Coda 预检 Blender 4.5.3 CUDA 实渲染成功；同一预热内核缓存复制到隔离工作空间。",
     "闭源旗舰为本机全新隔离 Codex gpt-6.2-astra xhigh，每次只给本任务 transcript/图片，禁止原生执行网页等工具；渲染和文件由外层执行。Qwen 为本地相同 checkpoint。实际 token 账单口径不等同于文字 token 长度（系统开销、缓存、图像 token 均纳入）。",
     "共同最终渲染器：H3 ref2va 20次更新、keep=5、seed42、960×544/124f/24FPS。通过无参考图实 GPU 预检，前5步仅 proxy，后15步无参考；不需要替代图片。",
     "## 16 格 E0 逐项成本（token 取实际 API/CLI 回执）","","| Case | 方法 | Backbone | Coding | Input | Cached | Output | Reasoning | 模型调用/主流程轮数 | 工具报错/调用 | Coding 秒 | 渲染工具秒 | H3 秒 | H3 Max MiB |","|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|"]
 for r in rows:
  md.append("| "+" | ".join(map(str,[r["pilot"],r["method"],r["backbone"],r["coding_status"],fmt(r["input_tokens"]),fmt(r["cached_input_tokens"]),fmt(r["output_tokens"]),fmt(r["reasoning_tokens"]),fmt(r["model_calls"])+"/"+fmt(r["main_interaction_rounds"]),fmt(r["tool_errors"])+"/"+fmt(r["tool_calls"]),fmt(r["coding_wall_seconds"],1),fmt(r["render_tool_seconds_sum"],1),fmt(r["process_wall_seconds"],1),fmt(r["peak_vram_mib"])]))+" |")
 md+=["","## 同一评测协议最终视频结果","","| Case | 方法 | Backbone | H3 / 评测 | VGIF Obj/Sub | Phy stages | Pure Score | E0 Score | Δ | Pass |","|---|---|---|---|---|---|---:|---:|---:|---|"]
 for r in rows:
  md.append(f"| {r['pilot']} | {r['method']} | {r['backbone']} | {r['generation_status']}/{r['evaluation_status']} | {fmt(r['objective'])}/{fmt(r['subjective_code'])} | {fmt(r['phy_single'])}/{fmt(r['phy_multi'])}/{fmt(r['phy_video'])} | {fmt(r['pure_score'])} | {fmt(r['score'])} | {fmt(r['delta_vs_pure'])} | {fmt(r['pass'])} |")
 md+=["","## 按组成本与成功率","","| 方法+backbone | Coding成功 | H3成功 | 语义通过 | Mean input | Mean output | Mean reasoning | Mean coding s | Mean render s | Mean score | Mean Δ |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k,g in groups.items():md.append(f"| {k} | {g['coding_success']}/4 | {g['h3_success']}/4 | {g['passed']}/4 | {fmt(g['mean_input_tokens'],1)} | {fmt(g['mean_output_tokens'],1)} | {fmt(g['mean_reasoning_tokens'],1)} | {fmt(g['mean_coding_wall_sec'],1)} | {fmt(g['mean_render_tool_seconds'],1)} | {fmt(g['mean_score'])} | {fmt(g['mean_delta_vs_pure'])} |")
 md += ["","## Coda 团队与实际独立验收","","| Case | Backbone | 委派 Coding 子任务 | 独立评审会话 | 拒绝版本 | 最后验收 |","|---|---|---:|---:|---:|---|"]
 for r in rows:
  if r["method"]!="coda":continue
  a=r["coda_acceptance"];md.append(f"| {r['pilot']} | {r['backbone']} | {a['delegated_coding_children']} | {a['independent_review_sessions']} | {a['rejected_versions']} | {fmt((a.get('last_verdict') or {}).get('accepted'))} |")
 md += ["","## 证据与限制",""]
 for r in rows:
  p=r.get("proxy") or {};v=r.get("video") or {};md.append(f"- {r['id']}: coding {r['coding_receipt']}; proxy {p.get('path','—')}; final {v.get('path','—')}。")
  for k in ("coding_error","generation_error","evaluation_error"):
   if r.get(k):
    e=r[k];md.append(f"  - {k}: {fmt(e.get('message',e.get('type','error')) if isinstance(e,dict) else e)}")
  if r.get("proxy_normalization"):md.append("  - Coda 原生 proxy 与 H3 尺寸/帧率不同，确定性归一化；原生和适配后元数据均在 JSON。")
 md += ["","注：评分协议与 P3 pass report 一致；不是原始官方排行榜分数。成片分数不回流 Coding。耗时为实测并行作业，含工具等待；JSON 保留远机 renderer 秒、实际 token 覆盖、缓存、独立审查与错误明细。— 表示缺失/不可核实，不等于零。可选 EdenLive 扩展未纳入固定 E0 主对照。","GPU/进程清理："+str(cleanup.get("status","未封盘"))]
 (R/"p3_e0_cost_accounting.md").write_text("\n".join(md)+"\n")
 return s
def main():
 p=argparse.ArgumentParser();p.add_argument("--final",action="store_true");p.add_argument("--pure-only",action="store_true");a=p.parse_args()
 pure=[status(j) for j in J if j["type"]=="pure"];s=pure_report(pure);print("Pure",s["status"],s["total"])
 if not a.pure_only:
  e=e0_report([status(j) for j in J if j["type"]=="ref"],s,a.final);print("E0",e["status"],e["complete_cells"])
if __name__=="__main__":main()
