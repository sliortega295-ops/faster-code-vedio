from common import *
from report_common import *
from freeze_inputs import verify_frozen
from latency import v32_latency
def build(status="IN_PROGRESS",make_figures=False,verify_sources=False):
    f=verify_frozen() if verify_sources else read(X/"reports/frozen_protocol.json")
    jobs=read(X/"configs/render_jobs.json");old=read(X/"configs/old_main_rows.json");new=new_rows(jobs);rows=old+new
    idx={(r["pilot"],r["method"]):r for r in rows};pids=[j["pilot"] for j in jobs];style=read(X/"configs/style_decision.json")
    methods=("pure","v2_qwen","v2_closed","v3","v3_style",METHOD)
    gs=[]
    for tier,n in (("Medium",12),("Hard",8),("All",20)):
      for m in methods:
        count=sum(r["method"]==m and (tier=="All" or r["difficulty"]==tier) for r in rows) if m=="v3_style" else n
        if count:gs.append(group(rows,m,tier,count))
    lat=[v32_latency(j,idx[(j["pilot"],METHOD)],idx[(j["pilot"],"pure")]) for j in jobs]
    rt=read(X/"configs/route_gate_manifest.json");gate={r["pilot"]:r for r in rt["rows"]};route=[]
    for j,l in zip(jobs,lat):
        pid=j["pilot"];g=gate[pid];p=idx[(pid,"pure")];z=idx[(pid,METHOD)]
        assert p["video"]["sha256"]==g["pure_video_sha256"] and sha(g["gate_source"])==g["gate_sha256"]
        use_pure=g["gate_pass"] is True
        v={**(p if use_pure else z),"method":"route_v32_only","routed_to":"pure" if use_pure else METHOD,"gate_pass":use_pure,"failure_diff_injected":False}
        cost=l["source_pure_h3_s"] if use_pure else l["known_pipeline_service_s"];v["route_gate_s"]=g.get("gate_seconds");v["known_pipeline_service_s"]=cost+g["gate_seconds"] if num(cost) and num(g.get("gate_seconds")) else None
        v["coding_tokens"]=0 if use_pure else (l["token_input"]+l["token_output"] if num(l["token_input"]) and num(l["token_output"]) else None)
        route.append(v)
    for tier,n in (("Medium",12),("Hard",8),("All",20)):gs.append(group(route,"route_v32_only",tier,n))
    pairs=[pair(rows,m,METHOD,t,k) for m in ("pure","v3","v3_style","v2_closed") for t in ("Medium","Hard","All") for k in METRICS]
    rs=read(X/"reports/proxy_render_all.json")["rows"];qa=[{"pilot":r["pilot"],"old_tan":r["appearance"]["old"]["mean_tan_card_fraction"],"v32_tan":r["appearance"]["new"]["mean_tan_card_fraction"],"all_pose_equal":r["qa"]["all_124_pose_equal"],"all_id_equal":r["qa"]["all_124_id_mask_equal"],"proxy_cpu_wall_s":r["wall_seconds"],"proxy_core_render_s":r["render_seconds"]} for r in rs]
    pics=[]
    if make_figures:
        pics=comparison_figures(rows,pids,("pure","v3","v2_closed",METHOD),{"pure":"Pure H3","v3":"Qwen v3.1","v2_closed":"Flagship v2","v32_final":"Qwen v3.2 final"},"p8")
        out=X/"artifacts/figures";im=Image.new("RGB",(960,len(rs)*390),"#f4f7fb")
        for k,r in enumerate(rs):im.paste(Image.open(r["comparison"]["path"]).convert("RGB"),(0,k*390))
        # One separate 4-case compact smoke contact sheet plus full per-case proxy comparisons.
        for r in rs:
            p=out/(r["pilot"]+"_proxy_rgb.png")
            Image.open(r["comparison"]["path"]).save(p);pics.append(str(p))
    ver=verification(jobs);summary={"stage":"P8","status":status,"at":now(),"new_coding_calls":0,"old_rows_reused":len(old),"source_hashes_verified":verify_sources,"style_selection":style,"rows":rows,"groups":gs,"paired_statistics":pairs,"route_only":{"definition":"Frozen P5 gate counterfactual, no Failure-Diff; Pure is charged for style source or gate, no rerun","rows":route},"latency":lat,"proxy_qa":qa,"verification":ver,"gpu_release":maybe(X/"reports/gpu_release.json"),"figures":pics,
    "limits":["Only RGB render appearance changed; same frozen IR, camera and all-frame ID masks. Existing proxy semantic/geometry mistakes may survive.","Old arms unchanged; missing old appearance/VLM scores not re-evaluated and reported NA.","Style choice selected on frozen eight P7.5 cases; 20-pilot includes those cases, not an independent held-out test.","Pipeline service sum includes frozen Pure H3 style-source cost and original B4 coding; not measured serial end-to-end job wall, excludes unmeasured style extraction and evaluation. Aggregate parallel model time is not wall time.","Route-only reuses original gate including its non-independent Medium objective checks; this is counterfactual selection, not fresh gate generation."]}
    write(X/"reports/p8_main_summary.json",summary)
    write_csv(X/"reports/p8_case_results.csv",[{k:r.get(k) for k in ("pilot","difficulty","method","generation_status",*METRICS,"strict_pass","calibrated_pass","vlm_pass","h3_service_seconds","h3_seconds")} for r in rows])
    write_csv(X/"reports/p8_latency.csv",lat);write_csv(X/"reports/p8_proxy_qa.csv",qa);write_csv(X/"reports/p8_route_only.csv",route)
    md=["# P8 — v3.2 renderer-only fix, 20-Pilot main comparison",f"- Status: {status}; new H3 {ver['delivered']}/20; zero new coding calls; 88 historical result rows read-only.",f"- One global style choice: **{style['winner']}**; explicit frozen P7.5 selection, see style_decision.json.","- All 20 proxy videos: exact original 124-frame camera, object transforms and ID rasters; only low-saturation Lambert / neutral sky-ground RGB view changed.","","## Main table (valid n in parentheses)",*groups_md(gs),"","## Case table","| Case | Tier | Method | Task | Strict | Cal | VLM | Appearance | Natural |","|---|---|---|---:|---|---:|---:|---:|---:|"]
    for p in pids:
      for m in methods:
        if (p,m) not in idx:continue
        r=idx[p,m];md.append(f"| {p} | {r['difficulty']} | {m} | {fmt(r.get('original_score'))} | {r.get('strict_pass')} | {fmt(r.get('calibrated_score'))} | {fmt(r.get('vlm_score'))} | {fmt(r.get('style_score'))} | {fmt(r.get('naturalness'),1)} |")
    md+=["","## Paired deltas vs v3.2","| Base | Subset | Metric | n | Old | New | Delta |","|---|---|---|---:|---:|---:|---:|"]
    for r in pairs:md.append(f"| {r['base']} | {r['subset']} | {r['metric']} | {r['n']} | {fmt(r['base_mean'])} | {fmt(r['new_mean'])} | {fmt(r['delta'])} |")
    md+=["","## Wall-clock component accounting (historical B4 critical path + actual new view/H3)","| Case | LLM critical s | Validation s | Other coding s | CPU proxy wall s | Pure style-source H3 s | Final H3 service s | Known service sum s |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in lat:md.append("| "+r["pilot"]+" | "+" | ".join(fmt(r.get(k),1) for k in ("coding_llm_critical_s","gate_validation_s","coding_other_s","proxy_cpu_wall_s","source_pure_h3_s","final_h3_service_s","known_pipeline_service_s"))+" |")
    md+=["","## Route-only","Frozen gate, no Failure-Diff. Exact per-case selections and service/token accounting in p8_route_only.csv.","","## Evidence boundaries",*["- "+x for x in summary["limits"]],f"- Frozen sources verified at final: {verify_sources}; GPU release: {summary['gpu_release'].get('status','PENDING')}.","","## Figures",*["- "+x for x in pics]]
    (X/"reports/p8_main_report.md").write_text("\n".join(md)+"\n")
    return summary
