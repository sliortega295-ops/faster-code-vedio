"""Add final paired comparisons and explicit protocol limitations to the sealed P3 report."""
from common import *
from statistics import mean
R=X/"reports"
p=read(R/"p3_pass_rate_20.json")
e=read(R/"p3_e0_cost_accounting.json")
assert e["status"] in ("PASS","PARTIAL") and e["cleanup"].get("status")=="PASS"
def avg(xs):
    xs=[x for x in xs if isinstance(x,(int,float)) and not isinstance(x,bool)]
    return mean(xs) if xs else None
def f(x,n=3):
    return "—" if x is None else f"{x:.{n}f}"
def ratio(a,b):
    return a/b if a is not None and b else None
rows=e["rows"]
groups=e["group_statistics"]
paired={}
fields=["input_tokens","cached_input_tokens","output_tokens","reasoning_tokens","coding_wall_seconds",
        "remote_render_seconds_sum","render_tool_seconds_sum","process_wall_seconds","score"]
for model in ("qwen","closed"):
    a={(r["pilot"],r["method"]):r for r in rows if r["backbone"]==model}
    ids=[i for i in e["e0"]["ids"] if all(a[(i,m)]["coding_status"]=="PASS" and a[(i,m)]["generation_status"]=="PASS" and a[(i,m)]["evaluation_status"]=="PASS" for m in ("cvm","coda"))]
    paired[model]={"paired_ids":ids,"paired_n":len(ids),"means":{},"coda_div_cvm":{},"paired_score_delta_coda_minus_cvm":avg([a[(i,"coda")]["score"]-a[(i,"cvm")]["score"] for i in ids if a[(i,"coda")]["score"] is not None and a[(i,"cvm")]["score"] is not None])}
    d=paired[model]
    for field in fields:
        both=[i for i in ids if all(isinstance(a[(i,m)].get(field),(int,float)) for m in ("cvm","coda"))]
        d["means"][field]={"paired_n":len(both),**{m:avg([a[(i,m)][field] for i in both]) for m in ("cvm","coda")}}
        d["coda_div_cvm"][field]=ratio(d["means"][field]["coda"],d["means"][field]["cvm"])
group_details={}
token_fields=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
for k,g in groups.items():
    m,b=k.split("__")
    a=[r for r in rows if r["method"]==m and r["backbone"]==b]
    attempts=sum(r.get("model_calls") or 0 for r in a)
    reported=sum(r.get("model_calls_with_usage") or 0 for r in a)
    errors=sum(r.get("model_error_calls") or 0 for r in a)
    tools=sum(r.get("tool_calls") or 0 for r in a)
    toolerrors=sum(r.get("tool_errors") or 0 for r in a)
    group_details[k]={"model_attempts":attempts,"usage_reported":reported,"model_errors":errors,
        "model_error_rate":ratio(errors,attempts),"tool_calls":tools,"tool_errors":toolerrors,"tool_error_rate":ratio(toolerrors,tools),
        "mean_remote_render_seconds":avg([r["remote_render_seconds_sum"] for r in a]),
        "mean_h3_process_seconds":avg([r["process_wall_seconds"] for r in a]),
        "mean_h3_peak_mib":avg([r["peak_vram_mib"] for r in a]),
        "mean_end_to_end_wall_seconds":avg([r.get("observed_end_to_end_wall_seconds") for r in a]),
        "known_token_totals":{k2:sum(r.get("token_known_sums",{}).get(k2) or 0 for r in a) for k2 in token_fields},
        "token_receipt_counts":{k2:sum(r.get("token_receipt_coverage",{}).get(k2) or 0 for r in a) for k2 in token_fields},
        "matching_pure_mean_for_scored_cells":avg([r["pure_score"] for r in a if r["score"] is not None])}
audit=read(R/"closed_session_audit.json")
valid=[r for r in rows if r["score"] is not None]
base_pure=[r for r in p["rows"] if r["pilot"] in e["e0"]["ids"]]
d={
 "all_e0_scored":len(valid),"e0_semantic_passes":sum(r["pass"] is True for r in valid),
 "paired_coda_vs_cvm":paired,"group_details":group_details,
 "four_frozen_pure_score_mean_descriptive":avg([r["score"] for r in base_pure]),
 "four_frozen_pure_semantic_passes":sum(r["pass"] is True for r in base_pure),
 "final_score_vs_pure_counts":{"improved":sum(r["delta_vs_pure"]>1e-9 for r in valid),"tied":sum(abs(r["delta_vs_pure"])<=1e-9 for r in valid),"worse":sum(r["delta_vs_pure"]< -1e-9 for r in valid)},
 "individual_cell_denominators":{"planned":16,"coding_success":sum(r["coding_status"]=="PASS" for r in rows),"h3_success":sum(r["generation_status"]=="PASS" for r in rows),"valid_evaluations":len(valid)},
 "closed_isolation":{"calls":audit["calls"],"unique_thread_ids":audit["unique_thread_ids"],"unexpected_native_tool_events":audit["unexpected_native_count"],"model_context_counts":audit["closed_model_context_counts"]},
 "coda_actual_coding_children":sum(r["coda_acceptance"]["delegated_coding_children"] for r in rows if r["method"]=="coda"),
 "coda_actual_review_sessions":sum(r["coda_acceptance"]["independent_review_sessions"] for r in rows if r["method"]=="coda"),
 "coda_actual_rejected_versions":sum(r["coda_acceptance"]["rejected_versions"] for r in rows if r["method"]=="coda"),
 "coda_context_amendments":read(X/"configs/coda_transport_amendments.json"),
 "evaluation_transport_amendments":read(X/"configs/evaluation_transport_amendments.json"),
 "recovered_closed_cvm_receipts":[r["id"] for r in rows if r.get("receipt_recovery")],
 "note":"Comparisons are paired only over successful common cells, with per-field denominators; combined normalized benchmark means are descriptive, not official unified metrics. Costs are measured under concurrent scheduling and documented recovery, not isolated steady-state throughput.",
}
# Optimistic speed break-even: do not assume direct-first is always cheaper.
p_pass=p["total"]["p_pass"]
t2v=p["total"]["mean_h3_wall_seconds"]
d["direct_first_cost_lower_bound"]={
 "assumption":"Approximate serialized mean wall for a pure-first gate followed by the same full coding+proxy+H3 route on failure; ignore additional verifier cost and assume no quality/cost changes. Not a measured P4 throughput estimate.",
 "p_pass":p_pass,"mean_pure_h3_seconds":t2v,
 "min_full_coding_plus_h3_seconds_for_break_even_without_extra_verifier":t2v/p_pass if p_pass else None,
 "groups":{}
}
for k,g in groups.items():
 m,b=k.split("__")
 a=[r for r in rows if r["method"]==m and r["backbone"]==b]
 complete=[r for r in a if r["coding_status"]=="PASS" and r["generation_status"]=="PASS" and r["evaluation_status"]=="PASS"]
 c=avg([r["coding_wall_seconds"]+r["process_wall_seconds"] for r in complete if r["coding_wall_seconds"] is not None and r["process_wall_seconds"] is not None])
 if c:
  d["direct_first_cost_lower_bound"]["groups"][k]={"mean_coding_plus_h3_seconds_complete_cells":c,"optimistic_required_p_pass":t2v/c,"optimistic_delta_seconds_vs_always_code":t2v-p_pass*c,"complete_cells":len(complete),"mean_observed_route_seconds_all_attempts":avg([r["coding_wall_seconds"]+(r["process_wall_seconds"] or 0) for r in a if r["coding_wall_seconds"] is not None]),"attempts":len(a)}
# Preserve the actual unreleased baseline as a failure, not a zero-score video.
terminal=[]
for r in rows:
 if r["coding_status"]=="PASS":continue
 c=read(Path(r["coding_receipt"]))
 a={"id":r["id"],"status":r["coding_status"],"error":c.get("error"),"harness_result":c.get("harness_result"),"coding_wall_seconds":r["coding_wall_seconds"],"known_token_sums":r["token_known_sums"],"model_attempts":r["model_calls"],"usage_reported_calls":r["model_calls_with_usage"],"final_video_status":r["generation_status"],"evaluation_status":r["evaluation_status"],"score":r["score"]}
 if r["id"]=="e0__coda__qwen__vg_sample_0082":
  import re
  base=X/"artifacts/coding"/r["id"]
  log=X/"logs"/(r["id"]+".resume1.log")
  text=log.read_text()
  turns=[int(t) for t in re.findall(r"MainThread Model request (\d+)/300",text)]
  seq=base/"episode/scene/renders/f7977e13ceb64fb9b65a8e6fe495fcfb"
  meta=read(seq/"sequence.json")
  frames=list(seq.rglob("*.png"))
  assert len(turns)==300 and turns==list(range(23,323))
  assert len(meta["frames"])==len(frames)==124 and meta["fps"]==24
  assert not list((base/"episode/scene/renders").rglob("*.mp4")) and c["harness_result"]["status"]=="iteration_limit_reached"
  a.update({"prior_attempt":read(base/"attempts/attempt_1.json")["error"],"resume_root_iterations":len(turns),"resume_audit_range":[turns[0],turns[-1]],"released_max_turns_per_activation":300,"team_model_requests":c.get("interaction_rounds"),"resume_log":str(log),"full_candidate_frames":str(seq/"frames"),"full_candidate_frame_count":len(frames),"full_candidate_fps":meta["fps"],"sequence_manifest_sha256":sha(seq/"sequence.json"),"self_rejection_observation":"Root model log 2026-12-01 00:08:35 UTC: apple visibly above table in frames 0/11/14/43, washed-out scene; domino cascade present. It subsequently revised the scene, never produced an accepted MP4; 25th preview rebuild was interrupted by the native loop ending.","accepted_proxy":None})
 terminal.append(a)
d["terminal_baseline_failures"]=terminal
write(R/"p3_terminal_failures.json",{"at":now(),"failures":terminal})
e["engineering_conclusions"]=d
write(R/"p3_e0_cost_accounting.json",e)
md=["","## 封盘：成对成本差与证据边界","",
    f"同四题 Pure H3 描述性均分 {f(d['four_frozen_pure_score_mean_descriptive'])}，严格通过 {d['four_frozen_pure_semantic_passes']}/4；E0 最终有效 {len(valid)}/16，严格通过 {d['e0_semantic_passes']}/{len(valid)}。与同题 Pure 比，得分提升/持平/下降 = {d['final_score_vs_pure_counts']['improved']}/{d['final_score_vs_pure_counts']['tied']}/{d['final_score_vs_pure_counts']['worse']}。跨 VGIF/PhyGen 的归一化均分仅为描述性汇总，不是统一官方指标；不能将 4 题结果外推为总体排名。","",
    "| Backbone | 完整配对题数 | Coda/CVM input | Coda/CVM output | Coda/CVM coding wall | Coda/CVM 远机渲染秒 | Coda−CVM Score |",
    "|---|---:|---:|---:|---:|---:|---:|"]
for k,a in paired.items():
    q=a["coda_div_cvm"]
    md.append(f"| {k} | {a['paired_n']} | {f(q['input_tokens'],2)}× | {f(q['output_tokens'],2)}× | {f(q['coding_wall_seconds'],2)}× | {f(q['remote_render_seconds_sum'],2)}× | {f(a['paired_score_delta_coda_minus_cvm'])} |")
md += ["","未成功的格子不进入配对均值；模型请求失败次数与已知 token 消耗仍全部计入成本。每个字段的配对分母保存在 JSON。","",
       "| 组 | 模型成功返回 usage/请求 | 模型错误 | 工具错误 | Mean cached input | Mean 真实远机 renderer 秒 | Mean H3 秒 | Mean H3 峰值 MiB |",
       "|---|---:|---:|---:|---:|---:|---:|---:|"]
for k,g in group_details.items():
    md.append(f"| {k} | {g['usage_reported']}/{g['model_attempts']} | {g['model_errors']}/{g['model_attempts']} | {g['tool_errors']}/{g['tool_calls']} | {f(groups[k]['mean_cached_input_tokens'],1)} | {f(g['mean_remote_render_seconds'],1)} | {f(g['mean_h3_process_seconds'],1)} | {f(g['mean_h3_peak_mib'],1)} |")
md += ["",
       f"- 隔离与闭源计量：{audit['calls']} 次独立 Codex 调用、{audit['unique_thread_ids']} 个唯一线程、{audit['unexpected_native_count']} 次意外原生工具事件，真实 session context 为 gpt-6.2-astra；非全程同一个持续 Codex 会话。每次重复输入及图片均计费，不能直接把 token 差解释成模型固有推理效率。",
       f"- Coda 实际发生 {d['coda_actual_coding_children']} 次委派 Coding 子任务，{d['coda_actual_review_sessions']} 个独立审核会话，{d['coda_actual_rejected_versions']} 个被拒版本。启用了官方递归 Team 能力，但未发生的子任务不冒充多 Agent 编码工作；内部验收也不同于最终 benchmark 评分。",
       "- Coda 传输适配：原始通用上下文估计触发预算错误后，在同一官方任务历史上恢复，保留原任务、角色与验收标准；独立评审附上实际 ffprobe、来源清单和逐帧顺序字节核验，未提供 benchmark 问题/答案。记录见 configs/coda_transport_amendments.json；补测前后不抹掉失败调用。",
       "- Qwen Coding：初期 xhigh/低温引发长度截断，后改成 medium 和模型发布建议采样，工具请求使用 JSON 约束；同一请求持续截断时才降低 effort。逐请求 policy 阶段见 token_audit。评测只对实际反复长度截断的未成功请求调整输出预算/effort；所有已成功评分保持不变。故这是实际端到端工程代价，不是固定单一采样参数的严控延迟实验。",
       "- token 采用实际回执；input 包含 cached input，output 包含 reasoning。Qwen 无直接 reasoning 字段的请求用实际输出 token ID 及思考分隔符核算；没有返回 usage 的 HTTP/上下文拒绝不虚构成本，报告已知和、覆盖次数和缺失。闭源的四个 CVM 收据曾被后到的重复启动守卫覆盖（未实际再运行）；原模型/渲染日志和 proxy 哈希已找回，coding wall 改用原首次模型调用至原 proxy 发布的实测区间，非遗失的原 runner 精确尾部耗时。",
       "- Coding 墙钟时间含等待、上下文整理、工具及恢复，与逐模型请求时间、真实 Blender/Three.js 渲染秒分别记账。共享 GPU 同时运行和不同请求历史会影响 wall；不可将比值直接当作硬件 intrinsic 加速比。",
       "- VGIF/PhyGen 使用原数据问题、依赖和计分协议，但评分模型替换为本地 Qwen；严格一次通过规则为生成前冻结的研究操作门槛，而非官方公布的统一二值门槛。P3 完成后的建议仅为 P4 设计依据，未执行 P4。",
       ""]
if terminal:
 md += ["## 终止失败格（未冒充零分视频）",""]
 for a in terminal:
  md.append(f"- {a['id']}：{a['harness_result']!s}；累计 Coding {a['coding_wall_seconds']:.1f}s，已知 input {a['known_token_sums']['input_tokens']}、output {a['known_token_sums']['output_tokens']}、reasoning {a['known_token_sums']['reasoning_tokens']}；usage 回执 {a['usage_reported_calls']}/{a['model_attempts']}。")
  if a.get("resume_root_iterations"):
   md.append(f"  - 首次技术失败后保留历史恢复；发布版每次激活上限300轮，本次根 Agent 实际300轮，审计编号{a['resume_audit_range'][0]}–{a['resume_audit_range'][1]}（日志序号在恢复后累加）。累计 Team model_requests={a['team_model_requests']}，包含其他请求计量，非本次300轮的计数。")
   md.append(f"  - 实际完成过124帧/24 FPS的候选：{a['full_candidate_frames']}。模型自检指出苹果悬空、色调过曝；后续继续修改，未完成合格 MP4 及独立验收。最终原生超限关闭，因此没有 H3 成片、没有 benchmark 分数，保留原始帧而不将被拒草稿补算为正式成功。")
 md += ["","失败格完整审计见 reports/p3_terminal_failures.json。组成本均值涵盖所有4次计划尝试（包括失败的实际成本）；分数均值仅基于有有效分数的格子。Coda 的交互轮数原字段是 Team model_requests，不等于单个根 Agent 的迭代上限。",""]
md += ["## 对后续 P4 的成本判定","",
       "建议实验上加入一次生成 → 验收定位 → 按需纠偏的外层；10% 严格纯直出通过率说明不能把一次生成视为可交付。E0 也不能证明直接走完整 Coding 路径就能保证通过。应对比目标定位后的低成本纠偏与全面重建，而不是盲目反复完整重跑。",
       f"但不应据此宣称纯视频优先一定提速。若失败后仍支付完整 Coding+H3 代价 C，忽略额外验收成本时，纯直出优先相对始终走 Coding 的乐观盈亏条件为 p_pass × C > T_pure。当前 T_pure={t2v:.1f}s，p_pass={p_pass:.1%}，对应 C > {t2v/p_pass:.1f}s（{t2v/p_pass/60:.1f} min）。这仅为串行期望成本下界；真实 P4 还要纳入验收、排队、纠偏开销、通过率变化与小样本不确定性。",
       "P4 尚未执行；本阶段仅提供可复核的路由依据。",""]
path=R/"p3_e0_cost_accounting.md" 
s=path.read_text().split("\n## 封盘：成对成本差与证据边界",1)[0].rstrip()
path.write_text(s+"\n"+"\n".join(md)+"\n")
print(json.dumps({"valid":len(valid),"semantic_passes":d["e0_semantic_passes"],"paired":{k:{x:v[x] for x in ("paired_n","coda_div_cvm","paired_score_delta_coda_minus_cvm")} for k,v in paired.items()},"group_details":group_details,"coda_reviews":d["coda_actual_review_sessions"]},ensure_ascii=False,indent=2))
