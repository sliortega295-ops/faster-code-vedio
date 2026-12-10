from common import *
from report_common import *
from freeze_inputs import verify_frozen
from cost_accounting import historical,aggregate as cost_groups,paired_means,COMPONENTS,new_cvm_ledgers,launch_windows
P8=X.parent/"20261204-p8-v32-main20"
def cvm_latency(j,r,pure):
    c=read(j["coding_receipt"]);m=c.get("model_cost",{});t=m.get("tokens",{});wall=c.get("wall_seconds");llm=m.get("model_seconds_sum");render=c.get("render_seconds_sum")
    other=wall-llm-render if all(num(x) for x in (wall,llm,render)) else None
    trusted=[x for x in c.get("render_records",[]) if x.get("trusted_final") and x.get("status")=="PASS"]
    pure_s=pure.get("h3_service_seconds") or pure.get("h3_seconds");final=r.get("h3_service_seconds")
    z={"pilot":j["pilot"],"difficulty":"Medium","method":j["method"],"coding_status":c["status"],"generation_status":r["generation_status"],"coding_llm_critical_s":llm,"gate_validation_s":None,"coding_other_s":other,"coding_excl_proxy_s":wall-render if num(wall) and num(render) else None,"proxy_cpu_wall_s":render,"proxy_render_core_s":trusted[-1]["wall_seconds"] if trusted else None,"source_pure_h3_s":pure_s,"final_h3_service_s":final,"final_h3_generation_s":r.get("h3_generation_seconds"),"final_h3_amortized_load_s":r.get("h3_load_amortized_seconds"),"full_coding_wall_s":wall,"known_pipeline_service_s":wall+pure_s+final if all(num(v) for v in (wall,pure_s,final)) else None,
        "token_input":t.get("input_tokens_known_sum"),"token_cached":t.get("cached_input_tokens_known_sum"),"token_output":t.get("output_tokens_known_sum"),"token_reasoning":t.get("reasoning_tokens_known_sum"),"token_coverage":{k:t.get(k+"_known_turns") for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")},"token_calls":m.get("attempted_model_calls"),"usage_reported_calls":m.get("usage_reported_calls"),"model_successful_calls":m.get("successful_model_calls"),"interaction_rounds":c.get("interaction_rounds"),"tool_calls":c.get("tool_calls"),"tool_errors":c.get("tool_errors"),"render_calls":c.get("render_calls"),"render_errors":c.get("render_errors"),"validation_note":"CVM visual refinement/decisions are integrated in LLM and render tools; no independently timed gate, never filled with zero."}
    aborts=sum(x.get("name")=="model_protocol" and "no complete tool response: abort" in x.get("error","") for x in c.get("tool_records",[]))
    z["known_preemption_abort_tool_errors_before_transport_fix"]=aborts
    z["tool_errors_excluding_known_preemption"]=c["tool_errors"]-aborts if type(c.get("tool_errors"))==int else None
    return z
def build(status="IN_PROGRESS",make_figures=False,verify_sources=False):
    f=verify_frozen() if verify_sources else read(X/"reports/frozen_protocol.json");jobs=read(X/"configs/render_jobs.json");old=read(X/"configs/old_main_rows.json");new=new_rows(jobs);rows=old+new
    pids=[j["pilot"] for j in jobs];idx={(r["pilot"],r["method"]):r for r in rows};methods=("pure","v2_qwen","v2_closed","v3","v32_final",METHOD)
    gs=[group(rows,m,"Medium",12) for m in methods]
    cvm=[cvm_latency(j,idx[(j["pilot"],METHOD)],idx[(j["pilot"],"pure")]) for j in jobs]
    p8=read(P8/"reports/p8_main_summary.json");bam=[q for q in p8["latency"] if q["pilot"] in pids];assert len(bam)==12
    history=historical(p8["rows"],p8["latency"])
    all_cost=history+p8["latency"]+cvm
    agg=cost_groups(all_cost)
    bidx={q["pilot"]:q for q in bam};paired=[]
    for r in cvm:
        b=bidx[r["pilot"]];pid=r["pilot"];a=idx[(pid,METHOD)];v=idx[(pid,"v32_final")]
        def token(x):
            u=x.get("token_input");w=x.get("token_output");return u+w if num(u) and num(w) else None
        ct,bt=token(r),token(b);cw, bw=r.get("known_pipeline_service_s"),b.get("known_pipeline_service_s")
        paired.append({"pilot":pid,"cvm_coding":r["coding_status"],"cvm_video":r["generation_status"],"cvm_task":a.get("original_score"),"bam_task":v.get("original_score"),"task_delta_bam_minus_cvm":v["original_score"]-a["original_score"] if num(v.get("original_score")) and num(a.get("original_score")) else None,"cvm_tokens_known":ct,"bam_tokens_known":bt,"token_compression_cvm_over_bam":ct/bt if num(ct) and num(bt) and bt>0 else None,"cvm_known_service_s":cw,"bam_known_service_s":bw,"service_ratio_cvm_over_bam":cw/bw if num(cw) and num(bw) and bw>0 else None})
    windows=launch_windows()
    paired_aggregate=paired_means(paired)
    call_ledger,render_ledger,usage_audit=new_cvm_ledgers(jobs)
    stats=[pair(rows,m,METHOD,"Medium",k) for m in ("pure","v3","v32_final","v2_closed") for k in METRICS]
    pics=comparison_figures(rows,pids,("pure","v32_final",METHOD),{"pure":"Pure H3","v32_final":"BAM v3.2 Qwen",METHOD:"CVM Qwen"},"p9") if make_figures else []
    rgb_cases=[q["pilot"] for q in p8["rows"] if q["method"]=="v3_style"]
    assert len(rgb_cases)==8 and len(set(rgb_cases))==8
    rgb_ablation=[pair(p8["rows"],"v3_style","v32_final",tier,k) for tier in ("Medium","Hard","All") for k in METRICS]
    if make_figures:
        pics+=comparison_figures(p8["rows"],rgb_cases,("v3_style","v32_final"),{"v3_style":"v3.1 + same mosaic","v32_final":"v3.2 + same mosaic"},"p8_rgb_only")
    ver=verification(jobs);summary={"stage":"P9","status":status,"at":now(),"planned":12,"coding_terminal":read(X/"reports/coding_done.json"),"rows":rows,"groups":gs,"paired_statistics":stats,"latency":bam+cvm,"paired_cost":paired,"paired_cost_means":paired_aggregate,"usage_ledger_audit":usage_audit,"stage_execution_windows":windows,"all_method_latency":all_cost,"component_means":agg,"p8_rgb_only_ablation":{"cases":rgb_cases,"paired_statistics":rgb_ablation,"definition":"Same frozen B4 IR, prompt, style reference and H3 seed/schedule; only RGB proxy view changes; exactly the eight pre-existing mosaic cases."},"style_choice":f["style_choice"],"verification":ver,"gpu_release":maybe(X/"reports/gpu_release.json"),"figures":pics,"frozen_sources_verified":verify_sources,
        "limits":["CVM released coding contract with P3 explicit tool harness, Qwen only; matched H3 reference scheme, not a new external GPT-Image-2 full-CVM run.","All 12 cases fixed; no replacement of coding failures or valid scores. Old completed arms read-only; missing output/score NA.","Early incomplete vLLM aborts caused by explicit shared-card yields remain in actual token/turn records; known infrastructure-abort tool errors are separately flagged. After transport repair the same incomplete logical request retries without generating an extra correction prompt.","Only the eight exact same-reference v3.1 mosaic versus v3.2 pairs isolate RGB-view changes. Comparisons to v3.1 no-reference combine RGB change and style-reference recovery; do not attribute their entire delta to shading.","CVM LLM time includes visual-refinement decisions, CPU render sum includes all previews and final trusted render; independent symbolic validator absent, so gate time NA. B4 critical-path model time is not the sum across its four concurrent candidates.","Measured component service sums charge frozen Pure H3 style-source cost for both methods, but exclude unmeasured style preprocessing/inference evaluation; not a directly timed serial experiment. Token totals are known receipt sums with explicit coverage; reasoning included in output, cached included in input."]}
    write(X/"reports/p9_main_summary.json",summary);write_csv(X/"reports/p9_latency_breakdown.csv",bam+cvm);write_csv(X/"reports/p9_paired_cost.csv",paired);write_csv(X/"reports/p9_all_methods_latency.csv",all_cost);write_csv(X/"reports/p9_latency_component_means.csv",agg)
    write_csv(X/"reports/p9_per_call_usage.csv",call_ledger);write_csv(X/"reports/p9_per_render_usage.csv",render_ledger)
    write_csv(X/"reports/p9_case_results.csv",[{k:r.get(k) for k in ("pilot","method","generation_status",*METRICS,"strict_pass","calibrated_pass","vlm_pass")} for r in rows])
    md=["# P9 — CVM Qwen / BAM v3.2, complete 12-Medium paired comparison",f"- Status: {status}; CVM proxy {summary['coding_terminal']['coding_pass']}/12, final H3 {ver['delivered']}/12; matched style **{f['style_choice']}**.","","## Same frozen objective/VLM/appearance protocol",*groups_md(gs),"","## Per-case cost and task comparison","| Case | CVM coding | CVM score | BAM score | CVM / BAM tokens (known) | CVM / BAM measured service s |","|---|---|---:|---:|---|---|"]
    for p in paired:md.append(f"| {p['pilot']} | {p['cvm_coding']} | {fmt(p['cvm_task'])} | {fmt(p['bam_task'])} | {p['cvm_tokens_known']} / {p['bam_tokens_known']} | {fmt(p['cvm_known_service_s'],1)} / {fmt(p['bam_known_service_s'],1)} |")
    md+=["","## Latency decomposition (seconds)","| Case | Method | LLM critical | CPU proxy/tools | Separate gate/validation | Other coding | Pure source | Final H3 warm | Known service sum |","|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in bam+cvm:md.append("| "+r["pilot"]+" | "+r["method"]+" | "+" | ".join(fmt(r.get(k),1) for k in ("coding_llm_critical_s","proxy_cpu_wall_s","gate_validation_s","coding_other_s","source_pure_h3_s","final_h3_service_s","known_pipeline_service_s"))+" |")
    md+=["","Every new CVM model-call and proxy-render receipt is indexed in p9_per_call_usage.csv and p9_per_render_usage.csv. Token sums reconcile to the actual usage fields; interrupted attempts without a receipt are flagged, never imputed.","","## Paired cost summary (ratio of known measured sums)","| Measure | Paired n | CVM mean | BAM v3.2 mean | CVM/BAM |","|---|---:|---:|---:|---:|"]
    for k,r in paired_aggregate.items():md.append(f"| {k} | {r['n']} | {fmt(r['cvm_mean'],1)} | {fmt(r['bam_mean'],1)} | {fmt(r['ratio_of_sums_cvm_over_bam'],2)} |")
    md+=["","## Actual execution windows, including shared-server interruptions","| Stage | Finished launches | Window s | GPU allocated wall sum s | Yielded GPU wall sum s | Failed GPU wall sum s |","|---|---:|---:|---:|---:|---:|"]
    for w in windows:md.append("| "+w["stage"]+" | "+str(w["launches"])+" | "+" | ".join(fmt(w.get(k),1) for k in ("active_window_seconds","gpu_allocation_wall_seconds","yielded_gpu_wall_seconds","failed_gpu_wall_seconds"))+" |")
    md+=["GPU allocated-wall sums are reservation duration, not GPU-kernel time; yielded/failed launch overhead is kept separate from successful per-video service.","","## All-method timing overview, seconds (valid n in parentheses)","| Subset | Method | Coding LLM | CPU proxy/tools | Gate/validation | Other coding | Pure reference H3 | Final H3 service | Service sum |","|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    ks=("coding_llm_critical_s","proxy_cpu_wall_s","gate_validation_s","coding_other_s","source_pure_h3_s","final_h3_service_s","known_pipeline_service_s")
    for r in agg:md.append("| "+r["subset"]+" | "+r["method"]+" | "+" | ".join(fmt(r[k+"_mean"],1)+f" ({r[k+'_n']})" for k in ks)+" |")
    md+=["","Complete per-case timing/usage, including raw generation and amortized model-load time, is in p9_all_methods_latency.csv. Means with different n are not an additive stack; service sums are calculated on each individual row.","","## Measured paired deltas (CVM minus other methods)","| Base | Metric | n | Base | CVM | Δ |","|---|---|---:|---:|---:|---:|"]
    for s in stats:md.append(f"| {s['base']} | {s['metric']} | {s['n']} | {fmt(s['base_mean'])} | {fmt(s['new_mean'])} | {fmt(s['delta'])} |")
    md+=["","## RGB view-only ablation, matched mosaic reference (P8, eight cases)","| Subset | Metric | n | v3.1 same ref | v3.2 same ref | Delta |","|---|---|---:|---:|---:|---:|"]
    for s in rgb_ablation:md.append(f"| {s['subset']} | {s['metric']} | {s['n']} | {fmt(s['base_mean'])} | {fmt(s['new_mean'])} | {fmt(s['delta'])} |")
    md+=["","## Evidence and scope",*["- "+e for e in summary["limits"]],f"- Frozen inputs verified: {verify_sources}; GPU release: {summary['gpu_release'].get('status','PENDING')}.","","## Visual comparisons",*["- "+p for p in pics]]
    (X/"reports/p9_report.md").write_text("\n".join(md)+"\n")
    return summary
