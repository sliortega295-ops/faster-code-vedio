"""Build the local revised P9 and paper-facing tables, using only saved evidence."""
from pathlib import Path
import json,csv,statistics,math,copy
A=Path(__file__).resolve().parents[1];B=A.parent;P9=B/"20261204-p9-cvm-medium12-cost";P8=B/"20261204-p8-v32-main20";P75=B/"20261204-p7_5-h3-fullframe-ref";R=A/"reports";F=A/"artifacts/figures"
def read(p):return json.loads(Path(p).read_text())
def write(p,z):Path(p).write_text(json.dumps(z,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
def csvout(p,rs):
    fields=list(dict.fromkeys(k for r in rs for k in r))
    with Path(p).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rs])
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(rs):return statistics.mean(rs) if rs else None
def fmt(x,n=3):return f"{x:.{n}f}" if num(x) else "—"
def link(p,title=None):return "["+(title or Path(p).name)+"]("+str(p)+")"
MNAME={"pure":"Pure H3","v2_qwen":"BAM v2 / Qwen","v2_closed":"BAM v2 / 旗舰","v3":"BAM v3.1 B4 / Qwen","v3_style":"v3.1 + mosaic","v32_final":"BAM v3.2 + mosaic","route_v32_only":"Route-only v3.2","cvm_qwen_medium":"CVM-Qwen + mosaic"}
COST=read(R/"p9_cost_audit.json");S9=read(P9/"reports/p9_main_summary.json");S8=read(P8/"reports/p8_main_summary.json");S75=read(P75/"reports/p7_5_summary.json")
SENS=read(R/"spatial_identity_sensitivity.json")["rows"];SENS_IDX={(r["pilot"],r["method"]):r["distinct_iou_diagnostic_strict"] for r in SENS}
NAMES=("pure","v2_qwen","v2_closed","v3","v32_final","route_v32_only","cvm_qwen_medium")
def group(rs,method,tier,n):
    assert len(rs)==n
    delivered=[r for r in rs if r.get("generation_status")=="PASS"];primary=[r["original_score"] for r in delivered if num(r.get("original_score"))];assert len(primary)==len(delivered)
    q={"subset":tier,"method":method,"planned":n,"delivered":len(delivered),"original_score_mean_valid":mean(primary),"original_score_valid_n":len(primary),"original_score_delivery_adjusted_zero_missing":sum(primary)/n,"strict":sum(r.get("strict_pass") is True for r in rs)}
    q["strict_with_distinct_spatial_iou_sensitivity"]=sum((SENS_IDX.get((r["pilot"],r.get("routed_to",method)),r.get("strict_pass")) is True) for r in rs) if tier=="Medium" else None
    for k in ("calibrated_score","vlm_score","style_score","naturalness"):
        v=[r[k] for r in delivered if num(r.get(k))];q[k+"_mean"]=mean(v);q[k+"_n"]=len(v)
    q["calibrated_strict"]=sum(r.get("calibrated_pass") is True for r in rs);q["vlm_strict"]=sum(r.get("vlm_pass") is True for r in rs)
    return q
def full_main():
    rows=S8["rows"]+[r for r in S9["rows"] if r["method"]=="cvm_qwen_medium"]+S8["route_only"]["rows"]
    out=[]
    for tier,n in (("Medium",12),("Hard",8)):
        for method in NAMES:
            z=[r for r in rows if r["difficulty"]==tier and r["method"]==method]
            if z:out.append(group(z,method,tier,n))
    return out
def category_rows():
    rows=S8["rows"]+[r for r in S9["rows"] if r["method"]=="cvm_qwen_medium"]+S8["route_only"]["rows"]
    out=[]
    for tier,category,prefix in (("Medium","Spatial","tc_spatial_"),("Medium","Motion","tc_motion_"),("Medium","Counting","tc_count_"),("Hard","VGIF","vg_"),("Hard","PhyGen","phy_")):
        for method in NAMES:
            z=[r for r in rows if r["method"]==method and r["difficulty"]==tier and r["pilot"].startswith(prefix)]
            if z:out.append(dict(group(z,method,tier,4),category=category))
    return out
def category_md(rs):
    categories=("Spatial","Motion","Counting","VGIF","PhyGen")
    idx={(r["method"],r["category"]):r for r in rs}
    out=["| 方法 | 空间 4题 | 运动 4题 | 数量 4题 | VGIF 4题 | PhyGen 4题 |","|---|---:|---:|---:|---:|---:|"]
    for m in NAMES:
        vals=[]
        for c in categories:
            r=idx.get((m,c));vals.append(f"{fmt(r['original_score_delivery_adjusted_zero_missing'])}；{r['strict']}/{r['planned']}" if r else "—")
        out.append("| "+MNAME[m]+" | "+" | ".join(vals)+" |")
    return out
def route_cost_rows():
    out=[]
    for tier in ("Medium","Hard","All"):
        full=[r for r in S8["rows"] if r["method"]=="v32_final" and (tier=="All" or r["difficulty"]==tier)]
        routes=[r for r in S8["route_only"]["rows"] if tier=="All" or r["difficulty"]==tier]
        lat=[r for r in S8["latency"] if r["method"]=="v32_final" and (tier=="All" or r["difficulty"]==tier)]
        assert len(full)==len(routes)==len(lat) and {r["pilot"] for r in full}=={r["pilot"] for r in routes}=={r["pilot"] for r in lat}
        known_tok={r["pilot"]:r["token_input"]+r["token_output"] for r in lat}
        assert all(r["coding_tokens"]==(0 if r["routed_to"]=="pure" else known_tok[r["pilot"]]) for r in routes)
        a=sum(known_tok.values()); b=sum(r["coding_tokens"] for r in routes)
        x=sum(r["known_pipeline_service_s"] for r in lat);y=sum(r["known_pipeline_service_s"] for r in routes)
        out.append(dict(subset=tier,planned=len(full),early_exit=sum(r["routed_to"]=="pure" for r in routes),full_tokens=a,route_tokens=b,tokens_saved_fraction=1-b/a,full_service_s=x,route_service_s=y,service_saved_fraction=1-y/x,definition=S8["route_only"]["definition"]))
    return out
def route_cost_md(rs):
    out=["| 子集 | 早停 | Full Coding token | Route Coding token | Token 节约 | Full 服务和 s | Route 服务和 s | 服务和节约 |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rs:out.append(f"| {r['subset']} | {r['early_exit']}/{r['planned']} | {r['full_tokens']:,} | {r['route_tokens']:,} | {r['tokens_saved_fraction']:.1%} | {r['full_service_s']:.1f} | {r['route_service_s']:.1f} | {r['service_saved_fraction']:.1%} |")
    return out
def main_md(qs):
    o=["| 数据集 | 方法 | 交付 | 原客观有效均值 (n) | 全题交付均值¹ | 严格通过 | 独立框敏感性² | 校准均值 (n) | 盲评 VLM (n) | 外观 (n) | 自然度 /4 (n) |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in qs:
        def val(k,n=3):return fmt(r[k+"_mean"],n)+f" ({r[k+'_n']})" if r[k+"_n"] else "—"
        s=r["strict_with_distinct_spatial_iou_sensitivity"];o.append(f"| {r['subset']} | {MNAME[r['method']]} | {r['delivered']}/{r['planned']} | {fmt(r['original_score_mean_valid'])} ({r['original_score_valid_n']}) | {fmt(r['original_score_delivery_adjusted_zero_missing'])} | {r['strict']}/{r['planned']} | {str(s)+'/'+str(r['planned']) if s is not None else '—'} | {val('calibrated_score')} | {val('vlm_score')} | {val('style_score')} | {val('naturalness',2)} |")
    return o
def style_rows():
    out=[]
    for method in ("pure","v3","v3_style","h3_fullframe_ref"):
        q=[r["methods"][method] for r in S75["rows"]];med=[r["methods"][method] for r in S75["rows"] if r["difficulty"]=="Medium"];hard=[r["methods"][method] for r in S75["rows"] if r["difficulty"]=="Hard"]
        out.append({"method":method,"n":len(q),"medium_task":mean([r["original_score"] for r in med]),"medium_strict":sum(r["strict_pass"] is True for r in med),"hard_task":mean([r["original_score"] for r in hard]),"hard_strict":sum(r["strict_pass"] is True for r in hard),"appearance":mean([r["style_score"] for r in q]),"naturalness":mean([r["naturalness"] for r in q])})
    return out
def style_md(q):
    l=["| 方法 | Medium 4 题原客观 | Medium 严格 | Hard 4 题 | 外观（8 对） | 自然度 /4 |","|---|---:|---:|---:|---:|---:|"]
    for r in q:l.append(f"| {dict(MNAME,h3_fullframe_ref='完整原帧参考')[r['method']]} | {fmt(r['medium_task'])} | {r['medium_strict']}/4 | {fmt(r['hard_task'])} | {fmt(r['appearance'])} | {fmt(r['naturalness'],2)} |")
    return l
def rgb_rows():
    return [{"subset":r["subset"],"metric":r["metric"],"n":r["n"],"v31_mosaic":r["base_mean"],"v32_mosaic":r["new_mean"],"delta":r["delta"]} for r in S8["paired_statistics"] if r["base"]=="v3_style"]
def rgb_md(rs):
    l=["| 组别 | 指标 | 配对 n | v3.1+mosaic | v3.2+mosaic | Δ |","|---|---|---:|---:|---:|---:|"]
    for r in rs:l.append(f"| {r['subset']} | {r['metric']} | {r['n']} | {fmt(r['v31_mosaic'])} | {fmt(r['v32_mosaic'])} | {fmt(r['delta'])} |")
    return l
def failure():
    c=read(P9/"reports/coding/p9__cvm__qwen__tc_count_0109.json");raw=read(A/"artifacts/evidence/raw_timing.json");calls=[q for q in raw["calls"] if q["pilot"]==c["pilot"]];t=next(q for q in COST["rows"] if q["pilot"]==c["pilot"])
    ctx=[q for q in calls if "maximum context length" in str(q.get("error"))];turns=raw["failed_case_turns"];assert len(ctx)==44 and len(calls)==62
    previews=[r for r in c["render_records"] if r["mode"]=="preview"];video=[r for r in c["render_records"] if r["mode"]=="video"]
    x={"pilot":c["pilot"],"terminal_status":"FAIL","original_error":c["error"],"wall_active_s":t["active_worker_wall_s"],"llm_recorded_s":t["llm_recorded_request_wall_s"],"cpu_render_s":t["cpu_render_wall_s"],"other_active_s":t["other_active_wait_and_overhead_s"],"other_no_ready_qwen_s":t["other_overlap_no_ready_qwen_s"],"model_attempts":len(calls),"successful_model_calls":c["model_cost"]["successful_model_calls"],"usage_reported_calls":c["model_cost"]["usage_reported_calls"],"error_counts":t["model_error_counts"],"known_input_tokens":t["token_input"],"known_output_tokens":t["token_output"],"known_coding_tokens":t["coding_tokens_known"],"known_reasoning_tokens":t["token_reasoning_known"],"logical_turns":c["interaction_rounds"],"context_error_turns":[q["turn"] for q in ctx],"first_context_error":ctx[0],"turn_context_evidence":[q for q in turns if q["turn"] in ("turn_012","turn_013","turn_014","turn_015","turn_037","turn_038","turn_039","turn_040","turn_060")],"preview_passes":sum(q["status"]=="PASS" for q in previews),"preview_passes_required":5,"untrusted_full_render_passes":sum(q["status"]=="PASS" and not q["trusted_final"] for q in video),"finish_tool_calls":[q for q in c["tool_records"] if q["name"]=="finish"],"trusted_final_render":any(q["trusted_final"] and q["status"]=="PASS" for q in c["render_records"]),"delivered_h3":False,"draft_figure":str(F/"tc_count_0109_proxy_final_comparison.png")}
    write(R/"p9_count0109_failure_analysis.json",x);return x
def corrected_latency():
    by={q["pilot"]:q for q in COST["rows"]};out=[]
    for orig in S9["all_method_latency"]:
        q=copy.deepcopy(orig);m=q["method"]
        if m=="cvm_qwen_medium":
            c=by[q["pilot"]]
            q.update(coding_llm_critical_s=c["llm_recorded_request_wall_s"],proxy_cpu_wall_s=c["cpu_render_wall_s"],gate_validation_s=None,coding_other_s=c["other_active_wait_and_overhead_s"],coding_excl_proxy_s=c["active_worker_wall_s"]-c["cpu_render_wall_s"],full_coding_wall_s=c["active_worker_wall_s"],source_pure_h3_s=c["source_pure_h3_s"],known_pipeline_service_s=c["paired_observed_active_service_sum_s"],between_worker_gap_s=c["between_worker_gap_s"],first_launch_to_last_exit_s=c["first_launch_to_last_exit_s"],instrumented_service_sum_s=c["paired_instrumented_service_sum_s"],other_overlap_no_ready_qwen_s=c["other_overlap_no_ready_qwen_s"],timing_basis="controller-observed active case-process wall; exclusive request and render intervals; gap separate")
        else:q["timing_basis"]="frozen historical logical coding/critical-path receipt + proxy/H3 service"
        out.append(q)
    assert all(q.get("coding_other_s") is None or q["coding_other_s"]>=0 for q in out)
    csvout(R/"p9_all_methods_latency_corrected.csv",out)
    ks=("coding_llm_critical_s","proxy_cpu_wall_s","gate_validation_s","coding_other_s","source_pure_h3_s","final_h3_service_s","known_pipeline_service_s")
    means=[]
    for tier in ("Medium","Hard","All"):
        for m in ("pure","v2_qwen","v2_closed","v3","v3_style","v32_final","cvm_qwen_medium"):
            rs=[q for q in out if q["method"]==m and (tier=="All" or q["difficulty"]==tier)]
            if not rs:continue
            delivered=[q for q in rs if num(q.get("known_pipeline_service_s"))]
            row={"subset":tier,"method":m,"scope":"delivered service rows","planned_rows":len(rs),"delivered_service_rows":len(delivered)}
            for k in ks:
                vs=[q[k] for q in delivered if num(q.get(k))];row[k+"_mean"]=mean(vs);row[k+"_n"]=len(vs)
            means.append(row)
    csvout(R/"p9_latency_component_means_corrected.csv",means);return out,means
def timing_md(rs):
    o=["| Case | CVM Coding / H3 | LLM 请求 | CPU 渲染 | 独立 Gate | Other active | 进程活跃壁钟 | 进程间隔 | 首启至退出 | Pure 源 | 最终 H3 | 活跃服务合计 |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rs:
        fields=("llm_recorded_request_wall_s","cpu_render_wall_s","gate_validation_s","other_active_wait_and_overhead_s","active_worker_wall_s","between_worker_gap_s","first_launch_to_last_exit_s","source_pure_h3_s","final_h3_service_s","paired_observed_active_service_sum_s")
        o.append("| "+r["pilot"]+" | "+r["coding_status"]+" / "+r["generation_status"]+" | "+" | ".join(fmt(r[k],1) for k in fields)+" |")
    return o
def timing_means_md(rs):
    o=["| 数据集 | 方法 | 有效服务 n | LLM | CPU 代理 | Gate | Other | Pure 源 | H3 | 服务和 |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    ks=("coding_llm_critical_s","proxy_cpu_wall_s","gate_validation_s","coding_other_s","source_pure_h3_s","final_h3_service_s","known_pipeline_service_s")
    for r in rs:
        if r["subset"]=="All":continue
        o.append("| "+r["subset"]+" | "+MNAME[r["method"]]+" | "+str(r["delivered_service_rows"])+" | "+" | ".join(fmt(r[k+"_mean"],1)+(f" ({r[k+'_n']})" if r[k+"_n"] else "") for k in ks)+" |")
    return o
def cost_md():
    a=COST["paired_aggregate"];names={"tokens_delivered_pairs":"Coding token（共同出片）","tokens_all12_attempted":"Coding token（全部尝试）","coding_active_wall_delivered_pairs":"Coding+proxy（CVM 活跃 / BAM 逻辑，秒）","coding_active_wall_all12_attempted":"Coding+proxy（全部尝试，同上）","instrumented_service_delivered_pairs":"有回执的组件服务和（秒）","active_service_delivered_pairs":"活跃服务和（秒）","elapsed_including_gaps_delivered_pairs":"CVM 含重新排队间隔的服务和（秒）"}
    o=["| 口径 | n | CVM 均值 | BAM 均值 | CVM/BAM |","|---|---:|---:|---:|---:|"]
    for k,r in a.items():o.append(f"| {names[k]} | {r['n']} | {fmt(r['cvm_mean'],1)} | {fmt(r['bam_mean'],1)} | {fmt(r['cvm_over_bam_ratio_of_sums'],2)}× |")
    return o
def main():
    main=full_main();category=category_rows();route=route_cost_rows();style=style_rows();rgb=rgb_rows();fail=failure();lat,means=corrected_latency()
    csvout(R/"paper_main_table.csv",main);csvout(R/"paper_style_ablation.csv",style);csvout(R/"paper_rgb_ablation.csv",rgb);csvout(R/"paper_efficiency_table.csv",[{"measure":k,**v} for k,v in COST["paired_aggregate"].items()])
    csvout(R/"paper_category_table.csv",category);csvout(R/"paper_route_cost.csv",route)
    new=copy.deepcopy(S9);new.update(audit_status="SEALED_WITH_ONE_CODING_FAILURE",original_controller_status=S9["status"],delivery_adjusted_main_table=main,category_table=category,route_cost_counterfactual=route,all_method_latency=lat,component_means=means,corrected_paired_cost_aggregate=COST["paired_aggregate"],failure_analysis=fail,spatial_identity_sensitivity=SENS)
    by={q["pilot"]:q for q in COST["rows"]}
    new["latency"]=[q for q in lat if q["difficulty"]=="Medium" and q["method"] in ("v32_final","cvm_qwen_medium")]
    new["paired_cost"]=[{**r,"cvm_known_service_s":by[r["pilot"]]["paired_observed_active_service_sum_s"],"service_ratio_cvm_over_bam":(by[r["pilot"]]["paired_observed_active_service_sum_s"]/by[r["pilot"]]["bam_logical_service_sum_s"]) if by[r["pilot"]]["paired_observed_active_service_sum_s"] is not None else None,"service_basis":"CVM active worker wall versus BAM frozen logical coding path; not campaign wall clock"} for r in S9["paired_cost"]]
    new["paired_cost_means"]={"coding_tokens_known":{"n":11,"cvm_mean":COST["paired_aggregate"]["tokens_delivered_pairs"]["cvm_mean"],"bam_mean":COST["paired_aggregate"]["tokens_delivered_pairs"]["bam_mean"],"ratio_of_sums_cvm_over_bam":COST["paired_aggregate"]["tokens_delivered_pairs"]["cvm_over_bam_ratio_of_sums"]},"pipeline_service_seconds_corrected_active":{"n":11,"cvm_mean":COST["paired_aggregate"]["active_service_delivered_pairs"]["cvm_mean"],"bam_mean":COST["paired_aggregate"]["active_service_delivered_pairs"]["bam_mean"],"ratio_of_sums_cvm_over_bam":COST["paired_aggregate"]["active_service_delivered_pairs"]["cvm_over_bam_ratio_of_sums"]}}
    assert new["rows"]==S9["rows"]
    new["limits"]+=[COST["definition"],"Original context-budget failure retained; exact original primary scores unchanged. Delivery-adjusted scores and distinct-box sensitivity are separate columns."]
    write(R/"p9_main_summary_corrected.json",new)
    p9main=[r for r in main if r["subset"]=="Medium"]
    lines=["# P9 监督封盘：CVM-Qwen 与 BAM-4D（固定 12 题 Medium）","",
      "本地审计修订版。原远端 P9 已于 2026-12-04 17:50:46 UTC 正常结束，原始状态为 PARTIAL：12/12 Coding 已终止，11 条受信代理视频和 11 条 H3 成片成功，第 12 题为真实 Coding FAIL。11 条成片的 44 项评测均齐全，gpu_release=PASS。未重跑模型、渲染或评测。",
      "修订前双端 189/189 同步文件逐项一致；另核验 470 项冻结来源/输入、11 条 MP4 SHA 和 44 个评测 SHA。原始远端报告及原始评分、回执保持不变。此次仅修订本地派生报告和另存审计表。",
      "## 1. 同题主表",*main_md(p9main),"",
      "¹ 全题交付均值 = 原客观有效分之和 / 固定 12；仅未交付计 0。校准口径的追踪弃权仍为 NA，未把旧臂未经评分的外观错误补成 0。² 独立框敏感性为对全部 4 道空间题既有检测框增加跨标签 IoU<0.5 关系条件，其余题沿用原严格通过，不是官方新评分。原评分不变。",
      "CVM 11 条有效均分 0.698，固定 12 题交付均分 0.640；BAM v3.2 为 0.561。CVM 在共同成功的 11 对上客观均分高 0.137，但 BAM 外观均分 0.653 对 CVM 0.466。CVM 对照使用 CVM 发布的 Coding 合同、Qwen、与 BAM 相同的 H3 20-step/keep=5/seed=42 和马赛克参考；不是重新使用外部图像模型的完整官方 CVM pipeline。",
      "", "### 分任务类别（缺席计0；分数；原严格通过数/4）",*category_md(category),"各列均为冻结4题的交付口径，不是对有效视频的选择性均值。VGIF / PhyGen 为 P8 历史方法对照，CVM 没有 Hard 新生成。",
      "",
      "### 逐题配对（不重写原评分）","| Case | CVM Coding/H3 | CVM任务 | BAM任务 | CVM token | BAM token | CVM活跃服务 s | BAM逻辑服务 s |","|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in new["paired_cost"]:
        q=by[r["pilot"]];lines.append(f"| {r['pilot']} | {r['cvm_coding']}/{r['cvm_video']} | {fmt(r['cvm_task'])} | {fmt(r['bam_task'])} | {r['cvm_tokens_known']:,} | {r['bam_tokens_known']:,} | {fmt(q['paired_observed_active_service_sum_s'],1)} | {fmt(r['bam_known_service_s'],1)} |")
    lines+=["",
      "## 2. 唯一未交付：tc_count_0109",f"- 已知实际账单：Input {fail['known_input_tokens']:,}、Output {fail['known_output_tokens']:,}，合计 {fail['known_coding_tokens']:,} token；{fail['llm_recorded_s']:.1f}s 为 LLM 请求耗时，而非总 Coding。所有活动 worker 墙钟 {fail['wall_active_s']:.1f}s，其中 CPU 渲染 {fail['cpu_render_s']:.1f}s、Other active {fail['other_active_s']:.1f}s（其中 {fail['other_no_ready_qwen_s']:.1f}s 与无已就绪 Qwen 副本窗口重叠）。",
      "- 60 个逻辑轮次、62 次请求，16 次有效回复、18 次有 usage。46 次非有效回复由 44 次 HTTP 400 上下文超限、1 次 length 截断、1 次服务 abort 构成。已知 token 包括截断/abort 的实际 usage；拒绝请求无 usage，不擅自填充。",
      "- 第 14 轮读取完整 case/camera_trajectory.json 后，其返回文本成为约 45,443 字符的一条历史消息。第 15 轮首次被 vLLM 拒绝：max_model_len=65,536，固定 max_tokens=20,000，输入至少 45,537，总计至少 65,537。历史按字符阈值而非实际多模态 token 预算压缩，旧代码虽被裁短，完整工具输出和新增错误文本仍留在历史中。",
      "- 第 15–37 轮持续 HTTP 400；第 38 轮进一步压缩旧代码后短暂恢复并写 result.json，第 39 轮完成第二次完整候选视频渲染，第 40–60 轮再次超限。4 次 preview（合同要求初稿+4 次 refinement，即 5 次）、2 次未受信 full render，没有成功 finish/受信最终重渲染。最终触发 60-turn bounded run did not deliver a valid candidate。保留原 FAIL；其已有四女孩草稿仅作诊断，绝不当成已交付或计分视频。",
      "这首先是长期上下文合同与输出预留预算不协调造成的工程交付失败，不足以证实 Qwen 无法建模该题。",
      link(R/"p9_count0109_failure_analysis.json","逐请求失败证据")+" · "+link(F/"tc_count_0109_proxy_final_comparison.png","留存 draft 与已交付方法对照"),"",
      "## 3. 耗时审计与修订", 
      "旧公式以 wall_seconds = elapsed_before + time.monotonic() - t 作为 Coding 总壁钟。elapsed_before 只来自最后完成轮次的 checkpoint（cvm_coding.py:167–200），而 aggregate(turns) 汇总了被让卡/终止前已经落盘的全部请求回执。六个恢复题的最后未检查点尾段没有进入旧总壁钟，模型回执仍计入子项；相减产生负的残差。未发生时钟倒流，也不能用 max(0, residual) 修饰。",
      "| Case | 首段 worker UTC 活跃 s | 旧 checkpoint 保留 s（近似） | 遗漏尾段及启动/退出边界 s（近似） | 原 Other s（仅审计） | 修订 Other s |","|---|---:|---:|---:|---:|---:|"]
    for q in COST["rows"]:
        if q["original_report_other_coding_s"]<0:lines.append("| "+q["pilot"]+" | "+" | ".join(fmt(q[k],1) for k in ("observed_prior_worker_wall_s","checkpointed_prior_active_s_approx","omitted_or_boundary_prior_wall_s_approx","original_report_other_coding_s","other_active_wait_and_overhead_s"))+" |")
    lines+=["",
      "tc_motion_0163 实锤：15:21:04.962 启动，15:29:30.818 完成第 5 轮后最后写检查点，15:39:59.700 终止；15:57:32.459 从第 6 轮恢复。首段约 629s 未被旧 checkpoint 累计，期间已有请求和服务等待；tc_spatial_0103 与 tc_spatial_0032 的原/恢复日志同样支持此链路。",
      "### 统一拆解（秒）",
      "以监督器观察到的每题 CPU case worker 从启动到退出的真实 UTC 区间为全集 W。对 333 个原始模型请求及全部渲染回执的起止区间取并集，并与 W 交集。LLM、CPU 渲染与 Other 为互斥时间区间；Other = W 减去已记录 LLM 与渲染区间。重新排队的进程间隙单列，不塞入 Coding。不存在独立符号 Gate 的 CVM 保持 NA，视觉反馈已计入 LLM/CPU。计算的所有回执均位于 worker 区间内，LLM/CPU 重叠为 0，时间戳与 monotonic LLM 累计最大差小于 0.001s。边界含少量启动/退出轮询。",
      *timing_md(COST["rows"]),"",
      "每行 LLM + CPU + Other = 进程活跃墙钟，活跃墙钟 + 进程间隔 = 首启至退出。失败题没有最终 H3，也没有使用风格源图的最终管线，因此不填 H3 服务和。Other 含等待与未单独计时的文件/校验操作；不当作底座推理。详见逐区间 JSON 和无负数拆解 CSV。",
      link(F/"p9_corrected_coding_wall.png","修订耗时分布")+" · "+link(R/"p9_latency_breakdown_corrected.csv","无负数拆解 CSV")+" · "+link(R/"p9_cost_audit.json","逐区间审计 JSON"),"",
      "## 4. 配对效率与全尝试成本",*cost_md(),"",
      f"共同交付 11 题：CVM 平均活跃 Coding {COST['cvm_delivered11_means']['active_worker_wall_s']:.1f}s，LLM {COST['cvm_delivered11_means']['llm_recorded_request_wall_s']:.1f}s，CPU 渲染 {COST['cvm_delivered11_means']['cpu_render_wall_s']:.1f}s，Other {COST['cvm_delivered11_means']['other_active_wait_and_overhead_s']:.1f}s。全部 12 次尝试的活跃 Coding 均值 {COST['cvm_attempted12_means']['active_worker_wall_s']:.1f}s。",
      "原先报告的 2.10× 服务比弃用。修订后仅同交付 11 对的有回执组件服务和比为 2.15×；加 CVM 实测进程活跃等待的服务和比为 2.27×。BAM 使用历史 B4 的逻辑关键路径（不是四条并行候选 LLM 时间相加），CVM 使用实际进程区间；这些是已记录组件服务口径，不是直接测量的串行端到端时钟或硬件纯加速比。Token 比 17.69×（共同 11）/17.48×（包括失败的全部 12）不受计时修订影响。",
      "",
      "### 实际批运行窗口（与逐题服务和区分）","| Stage | Finished launches | Window s | GPU allocation wall s | Yielded allocation wall s |","|---|---:|---:|---:|---:|"]
    for w in S9["stage_execution_windows"]:
        lines.append("| "+w["stage"]+" | "+str(w["launches"])+" | "+" | ".join(fmt(w.get(k),1) for k in ("active_window_seconds","gpu_allocation_wall_seconds","yielded_gpu_wall_seconds"))+" |")
    lines+=["这些是监督器实际启动/退出窗口及卡分配时间，不是 GPU kernel 计时。",
      "",
      "## 5. 共用组件的耗时总览（仅有效服务行）",*timing_means_md(means),"",
      "各组件括注有效 n；若历史组件缺失，不能把不同 n 的均值机械相加。CVM 行在相同 11 个交付样本上可形成互斥活跃时间栈；全 12 编码尝试单独报告。原始旧方法耗时口径不改写。",
      "",
      "## 6. 冻结配对分数差（CVM 减对照）","| Base | Metric | n | Base | CVM | Δ |","|---|---|---:|---:|---:|---:|"]
    for r in S9["paired_statistics"]:
        lines.append(f"| {r['base']} | {r['metric']} | {r['n']} | {fmt(r['base_mean'])} | {fmt(r['new_mean'])} | {fmt(r['delta'])} |")
    lines+=["","## 7. RGB-only ablation（8 个相同 IR、相同 mosaic 的配对）",*rgb_md(rgb),"All 的任务分是各自冻结协议分数的描述性算术均值，不能把 Medium 检测分与 Hard VLM 协议视为统一量纲；以分层行作为结构效果的主要证据。",
      "",
      "## 8. 根因与下一步",link(R/"four_case_diagnosis.md","四题逐证据根因诊断"),link(R/"paper_experiment_summary.md","论文实验总表与最小补测建议"),
      "",
      "## 审计产物",link(R/"p9_main_summary_corrected.json","修订结构化汇总"),link(R/"p9_all_methods_latency_corrected.csv","全方法修订耗时 CSV"),link(R/"p9_latency_component_means_corrected.csv","同口径组件均值"),link(R/"p9_paired_cost_corrected.csv","修订配对成本"),link(A/"artifacts/evidence/original_synced/p9_report.md","封盘原始报告备份"),link(R/"remote_original_integrity.json","原始同步与冻结输入核验"),
      link(P9/"artifacts/figures/p9_overview.png","原 P9 全量并排图"),
      "原始本地 JSON/CSV、远端报告、所有视频和评分不改写；本地 p9_report.md 为有版本区分的审计修订。",link(R/"audit_seal.json","监督封盘校验记录")]
    (R/"p9_report_audited.md").write_text("\n".join(lines)+"\n")
    paper=["# P7.5–P9 实验总结（固定 Pilot，论文表格源）","","## A. 主实验：Medium 12 / Hard 8",*main_md(main),"",
      "¹ 原客观有效均值只对实际成片计；全题交付均值把无成片计 0。Hard 使用冻结 VGIF/PhyGen 评测，不能将其与 Medium 检测指标当成同一种度量。校准的 NA 是追踪弃权，旧臂没有的外观评测保持 NA。² 独立框敏感性仅对 4 道空间题检查跨标签候选框 IoU<0.5、其余沿用原严格标准；不是替换原评测。Route-only 是固定 Gate 输出的反事实路由，不是新增生成，也不是独立门控验证。",
      "同参考的 CVM-Qwen 交付 11/12，原客观有效均分 0.698，计未交付 0 后为 0.640；BAM v3.2 为 12/12、0.561。共同 11 对的 BAM 外观 0.653、CVM 0.466，VLM 0.693/0.773（BAM/CVM），体现约束保真、画质与 Coding 成本的真实取舍。Hard 是 8 题、所有所列方法严格通过 0/8；不能将 Medium 改善外推为复杂物理因果的全面胜出。",
      "", "### A.1 分任务类别（交付均值；原严格通过数/4）",*category_md(category),"每列 4 题，未交付计 0；原严格通过为冻结评测。独立框敏感性见主表。",
      "", "## B. 风格参考消融（P7.5，固定 8 对）",*style_md(style),
      "完整原帧使外观 +0.156，但 Medium 原客观 −0.295，严格 2/4→1/4；选择 mosaic。P7.5 这 8 题是开发配对，包含在 P8 的 20 题中，不是独立于选择的泛化测试。",
      "", "## C. RGB 视图消融（P8，相同参考 8 对）",*rgb_md(rgb),
      "20 题 v3.2 均复用原 IR，124 帧 × 20 的位姿、相机与 Color-ID raster 校验完全一致。只有 8 个旧 mosaic 配对严格隔离了 RGB 变量。Medium 任务均分 +0.040、Hard −0.006；8对外观 +0.078、自然度 +0.375，但冻结 VLM 均值 −0.066（Hard 沿用自身协议分）。All 任务分是各题冻结协议分的描述性算术均值，不是统一的跨数据集指标。其余题相比无图参考 v3.1 同时改变 RGB 与 image reference，不能将所有差异归因于 RGB；同 seed 单次变化也不是种子方差的估计。",
      "", "## D. 效率（P9 审计修订）",*cost_md(),
      "这里比较的是实际模型请求 usage（input+output，reasoning 已计入 output，cached 已计入 input）以及已记录组件服务的对照；共同交付和全尝试 token 都列出。CVM 所用 Coding 合同和 Qwen 底座、H3 与 mosaic 方案明确，失败开销不丢弃。活跃时间含共享机等待，不能声称纯硬件端到端 speedup。",
      "", "### D.1 Route-only 成本（冻结 Gate 反事实）",*route_cost_md(route),"同一20题中复用 Pure 早停5题；其余15题复用 v3.2。Full 的纯视频为生成风格源的必要成本，Route-only 另计原 Gate 的评估开销。省 token / 省服务和是离线账单，不是独立部署的时延实测。Medium gate 复用了任务检测；独立框审计还发现该题的一次误接受，不能把路由当成可靠最终验收器。",
      "", "## E. 已有结果支撑的结论", 
      "| 可写入实验章节 | 证据 | 不应声称 |","|---|---|---|",
      "| 结构/外观参考之间存在竞争 | P7.5 同题配对；完整原帧外观更高但空间/计数退步 | 所有参考图都必然泄露布局或独立泛化已证实 |",
      "| 中性 RGB 代理可以缓和卡纸/平色外观污染 | P8 同参考 8 对；几何轨迹未变；外观有提升 | 纯 RGB 变化普遍提高语义正确率 |",
      "| 紧凑 IR 显著降低实际 Coding token | P9 Qwen 同题 11 共同出片与全 12 尝试，17.69×/17.48× 已知 token 比 | 更低成本一定带来更高任务分、真实墙钟普遍 17× |",
      "| 限制仍然存在于语义建模、相机运动和 H3 的后期控制 | 四题源 IR、像素、检测日志、逐帧图 | 凡几何/带宽通过即保证真实语义或物理正确 |",
      "| 直出路由有条件节省成本 | P8 固定 Gate 的 Route-only 反事实 | 该 Gate 已是独立可靠的最终验收器 |",
      "",
      "## F. 建议的最小新增实验（当前不运行）",
      "优先 3 条 H3：① CVM 失败的 tc_count_0109，保留原轮次账单和不受信草稿，在独立补测目录做预算感知的完成流程，若受信代理完成只新生成 1 条；② tc_spatial_0032 补齐 old RGB+mosaic、new RGB+no ref 两个交叉臂（2 条），冻结原 IR、原提示词、seed、keep 和评测。先隔离色彩/参考变量和修复基线的工程缺口。",
      "再视结果补 2 条机制探针：③ tc_motion_0113 只用通用的独立转动部件约束和屏幕方向保持相机，不改变任务，先 CPU 验证净屏幕左移与局部轮转再出 1 条；④ tc_count_0170 对关键语义实体禁用静默默认盒回退、要求声明有效几何或触发通用局部修补，CPU 验证实体/语义角色后出 1 条。不得按题名硬编码宏，不重跑已有对照。",
      "tc_count_0109 的现有逐帧审计已经解释主要掉分，不立即重跑。若需论证 RGB 处理对计数的稳定性，再用另外两个预先固定的 seed 对旧/新 RGB+mosaic 做 4 条配对生成（独立于上述 5 条）。只用一个 seed 不足以估计采样方差。完整 20 题重跑应等关键机制通过再决定。",
      "",
      "## G. 可直接改入英文实验章节的简短表述",
      "On the fixed 12-example compositional subset, BAM-4D v3.2 delivers all examples and attains an objective score of 0.561. CVM-Qwen under the matched H3 and mosaic-reference configuration delivers 11 examples, with a valid-output mean of 0.698 and a delivery-adjusted mean of 0.640. Across the 11 common outputs, CVM-Qwen consumes 17.69 times as many recorded coding tokens as BAM-4D, while attaining higher objective scores. BAM-4D achieves higher appearance scores on the common outputs (0.653 vs. 0.466). In the eight paired RGB-view ablations with identical style references, the appearance mean increases from 0.695 to 0.773. The four Medium examples show a task-score increase of 0.040 but a blind VLM-score decrease of 0.125; the four Hard examples show a task-score decrease of 0.006 under their respective frozen protocols. These pilot measurements identify a fidelity–cost trade-off rather than uniform improvement. The undelivered CVM case is attributable to context-budget exhaustion in the coding harness; its incurred coding cost is included in the all-attempt accounting.",
      "", "详细证据："+link(R/"p9_report_audited.md","P9 修订报告")+" · "+link(R/"four_case_diagnosis.md","四题根因")+" · "+link(R/"paper_main_table.csv","主表 CSV")+" · "+link(R/"paper_efficiency_table.csv","效率 CSV")]
    (R/"paper_experiment_summary.md").write_text("\n".join(paper)+"\n")
    print("REPORTS_BUILT",len(main),"main rows",len(lat),"latency rows",len(COST["rows"]),"CVM intervals")
if __name__=="__main__":main()
