from common import *
from p2_jobs import specs,current
import statistics,math,csv
P1=D/"experiments/20261130-p1-baseline"
AXES=("Structure","prompt_anchored_structure","Style","Quality")
SCORE_KEYS=("Structure","prompt_anchored_structure","Style","Quality","Overall")
def try_read(p,default=None):return read(p) if Path(p).is_file() else default
def avg(xs):
    x=[v for v in xs if v is not None];return round(statistics.mean(x),4) if x else None
def delta(x,y):return None if x is None or y is None else round(x-y,4)
def rect(v):
    return None if v is None else f"{v['width']}x{v['height']}@{v['fps']:g}fps/{v['frames']}f"
def param_value(r):
    p=r.get("parameter")
    if isinstance(p,dict):return p["diameter_px"] if r["experiment"]=="B_spatial" else p["event_frames"]
    return p
def collect_run(j,r,reused,audits):
    z={k:j.get(k) for k in ("id","type","experiment","case","level","keep","seed","steps","style_shuffle","parameter","proxy","generation_reference","prompt","eval_inputs","output")}
    z.update(parameter_value=param_value(j),generation_status=r["status"],reused=reused,evaluation_status="NOT_RUN",scores={k:None for k in SCORE_KEYS},axes={},
        generation_receipt=r.get("source_p1_receipt") if reused else str(X/"reports/runs"/(j["id"]+".json")))
    if r["status"] not in ("PASS","REUSED_PASS"):
        z["error"]=r.get("worker",{}).get("error") or r.get("error")
        return z
    w=r["worker"];v=w["video"]
    z.update(video=v,video_path=str(v["path"]),shape=rect(v),peak_vram_mib=r.get("peak_vram_mib_max_card"),peak_vram_sum_mib=r.get("peak_vram_mib_simultaneous_sum"),
        gpu_count=r.get("gpu_count"),gpu_ids=r.get("gpu_ids"),full_call_s=w.get("generate_wall_seconds"),
        to_video_s=w.get("to_video_output_seconds",r.get("timing",{}).get("to_video_output_seconds")),
        process_wall_s=r.get("process_wall_seconds"),model_load_s=w.get("model_load_seconds"),engine_generate_s=w.get("engine_generate_seconds"),
        source_p1_id=r.get("reused_from"),input_hashes=w.get("input_hashes"))
    z["steps_trace_summary"]=None
    if j["type"]=="h3" and w.get("step_trace"):
        t=w["step_trace"];full=[s for s in t if s["condition"]=="full"];base=[s for s in t if s["condition"]=="base"]
        z["steps_trace_summary"]={"total":len(t),"condition_full":len(full),"condition_base":len(base),
            "full_reference_rows":full[0]["reference_rows"] if full else None,"base_reference_rows":base[0]["reference_rows"] if base else None,
            "additional_proxy_reference_rows":full[0]["reference_rows"]-base[0]["reference_rows"] if full and base else None,
            "full_video_rows":full[0]["packed_video_rows"] if full else None,"base_video_rows":base[0]["packed_video_rows"] if base else None,
            "full_text_rows":full[0]["text_rows"] if full else None,"base_text_rows":base[0]["text_rows"] if base else None,
            "predict_host_wall_seconds_sum":sum(s["seconds_host_wall"] for s in t)}
    if j["type"]=="edenlive":
        i=w["input_metadata"]["input"];z["eden_condition"]={"native":{k:i[k] for k in ("width","height","fps","num_frames","spatial_transform")},
            "actual_source_frame_indices":i["source_frame_indices"],"proxy_sample_indices":i["source_frame_indices"][::4],
            "proxy_sample_count":len(i["source_frame_indices"][::4]),"proxy_condition_video":w.get("condition_proxy_video")}
    review=[];passes=0
    for axis in AXES:
        st=(r["evaluation"]["axes"].get(axis) if reused else try_read(X/"artifacts/evaluation"/j["id"]/f"{axis}.judgment.json"))
        if not st:
            z["axes"][axis]={"status":"PENDING"};continue
        v={"status":st["status"],"score":st.get("score"),"response_path":st.get("response_path"),"request_path":st.get("request_path"),"attempt":st.get("attempt"),"request_wall_seconds":st.get("request_wall_seconds"),"usage":st.get("usage")}
        if st["status"]=="PASS":
            judgement=st["judgment"]
            v.update(needs_review=judgement["needs_review"],confidence=judgement["confidence"],consistency_flags=judgement.get("consistency_flags",[]),
                     score_caps=judgement.get("score_caps"),audit_verified=(j["id"],axis) in audits)
            passes+=1;z["scores"][axis]=st["score"]
            if v["needs_review"]:review.append(axis)
        else:v["error"]=(st.get("error") or {}).get("message")
        z["axes"][axis]=v
    official=[z["scores"][a] for a in ("Structure","Style","Quality")]
    if all(x is not None for x in official):
        z["scores"]["Overall"]=round(sum(official)/3,2)
        if reused:assert abs(z["scores"]["Overall"]-r["evaluation"]["overall"])<.011
    z["evaluation_status"]="PASS" if passes==4 else "PARTIAL"
    z["needs_review_axes"]=review
    if j["experiment"].startswith("B"):
        obj=try_read(X/"artifacts/objective"/j["id"]/"objective.json")
        if obj and obj["video_sha256"]==w["video"]["sha256"]:z["objective"]=obj
    return z
def collect_render(c,cfg,level):
    f=X/"artifacts/proxies/A"/c/f"{level}/render.json";data=try_read(f);inv=try_read(f.parent.parent/"inventory.json")
    if not data or data["status"]!="PASS":return {"case":c,"level":level,"status":data["status"] if data else "NOT_RUN"}
    r=data;stats=r["stats"];b=r["video"];after=stats["after"];dr=stats["draw"]
    model_input=cfg["official_proxy"] if level=="L0" else b
    base=try_read(f.parent.parent/"L0/render.json")
    return {"case":c,"level":level,"status":"PASS","render_seconds":r["render_wall_seconds"],"speedup_vs_l0":base["render_wall_seconds"]/r["render_wall_seconds"],
        "setup_seconds":r["setup_seconds"],"qa_seconds":r["qa_seconds"],"total_seconds":r["total_seconds"],
        "mean_mesh_objects":after["mesh_objects"]["mean"],"mean_mesh_instances":after["mesh_instances"]["mean"],"mean_geometry_triangles":after["geometry_triangles"]["mean"],
        "mean_draw_calls":dr["calls"]["mean"],"mean_draw_triangles":dr["triangles"]["mean"],"mean_submit_ms":stats["render_submit_ms"]["mean"],
        "mean_hidden_micro":stats["hidden_micro"]["mean"],"mean_hidden_shadow_decals":stats["hidden_shadow_decals"]["mean"],"mean_box_meshes":stats["box_meshes"]["mean"],
        "triangle_fraction":after["geometry_triangles"]["mean"]/base["stats"]["after"]["geometry_triangles"]["mean"],
        "mesh_fraction":after["mesh_instances"]["mean"]/base["stats"]["after"]["mesh_instances"]["mean"],
        "rerender_bytes":b["bytes"],"canonical_eden_or_degraded_bytes":model_input["bytes"],"h3_input_bytes":cfg["h3_proxy"]["bytes"] if level=="L0" else b["bytes"],
        "video":b,"receipt":str(f),"pose_camera_match":r["canonical_pose_camera_match"],"restore_pose_pass_frames":r["restore_pose_pass_frames"],
        "inventory_hide_count":len(inv["hide_paths"]) if inv else None,"inventory_protection_count":len(inv["protected_paths"]) if inv else None,
        "threshold_world":inv["world_diag_threshold"] if inv else None,"full_stats":stats}
def threshold(model,sweep,rows):
    bins=[16,32,64,96,160] if sweep=="spatial" else [2,4,8,16]
    selected={r["parameter_value"]:r.get("objective") for r in rows if r["type"]==model and r["experiment"]=="B_"+sweep}
    flags=[selected.get(x,{}).get("rule_pass") if selected.get(x) else None for x in bins]
    unit="px" if sweep=="spatial" else "frames"
    rec={"model":model,"sweep":sweep,"bins":bins,"rule_pass":flags,"unit":unit,"minimum_tested_pass":None,"monotone_observed":None,"status":"INCOMPLETE"}
    if None in flags:return rec
    positive=[x for x,f in zip(bins,flags) if f];mono=all(not flags[i] or flags[i+1] for i in range(len(flags)-1))
    rec.update(monotone_observed=mono,minimum_tested_pass=min(positive) if positive else None)
    if not positive:
        rec.update(status="NO_PASS_IN_GRID",statement=f"测试范围内全部未达标（最大 {bins[-1]} {unit}）；仅在单调假设下阈值 > {bins[-1]} {unit}",bracket=None)
    else:
        m=min(positive);k=bins.index(m)
        if not mono:rec.update(status="NON_MONOTONE",statement=f"最小实测达标档 {m} {unit}，但较大档仍有失败，不能给单调临界阈值",bracket=None)
        else:
            rec.update(status="BRACKETED" if k else "AT_OR_BELOW_FIRST_BIN",statement=(f"({bins[k-1]}, {m}] {unit}（最小通过 {m}）" if k else f"≤ {m} {unit}（最小测试档已通过）"),
                bracket={"lower_exclusive":bins[k-1] if k else None,"upper_inclusive":m})
        if sweep=="spatial":
            rec["nominal_source_vae_latent_cells_diameter_at_first_pass"]=m/16
            rec["nominal_source_dit_patch_cells_at_first_pass"]=m/32
        else:rec["minimum_tested_pass_seconds"]=m/24
    return rec
def write_csv(path,rows,fields):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
def collect():
    proto=read(X/"configs/protocol.json");cfg=read(X/"configs/case_inputs.json");aud=try_read(X/"reports/evaluation_audit.json",{})
    audits={(a["job"],a["axis"]) for a in aud.get("axes",[])}
    reused=read(X/"reports/reused.json");planned=specs()
    rows=[collect_run(j,j,True,audits) for j in reused]+[collect_run(j,current(j),False,audits) for j in planned]
    assert len(rows)==60 and len({r["id"] for r in rows})==60
    renders=[collect_render(c,cfg[c],f"L{i}") for c in CASES for i in range(4)]
    arows=[r for r in rows if r["experiment"]=="A"];shuf=[r for r in rows if r["experiment"]=="A_style"];brows=[r for r in rows if r["experiment"].startswith("B")]
    defs={(r["type"],r["case"],r["level"]):r for r in arows}
    curves=[]
    for m in ("h3","edenlive"):
        for c in CASES:
            base=defs[m,c,"L0"]
            for lev in ("L0","L1","L2","L3")+(("pure",) if m=="h3" else ()):
                r=defs[m,c,lev]
                curves.append({"model":m,"case":c,"level":lev,"id":r["id"],"status":r["evaluation_status"],"reused":r["reused"],**r["scores"],
                    **{f"delta_{k}_vs_L0":delta(r["scores"][k],base["scores"][k]) for k in SCORE_KEYS}})
    means=[]
    for m in ("h3","edenlive"):
        for lev in ("L0","L1","L2","L3")+(("pure",) if m=="h3" else ()):
            group=[r for r in curves if r["model"]==m and r["level"]==lev]
            # Means only over complete pairs/blocks; never silently dropping unfinished rows.
            complete=all(r["status"]=="PASS" for r in group) and len(group)==4
            vals={k:avg(r[k] for r in group) if complete else None for k in SCORE_KEYS}
            d={f"delta_{k}_vs_L0":avg(r[f"delta_{k}_vs_L0"] for r in group) if complete and all(r[f"delta_{k}_vs_L0"] is not None for r in group) else None for k in SCORE_KEYS}
            means.append({"model":m,"level":lev,"n_expected":4,"n_eval_pass":sum(r["status"]=="PASS" for r in group),**vals,**d})
    leakage=[]
    for r in shuf:
        orig=defs["h3",r["case"],r["level"]];l0=defs["h3",r["case"],"L0"];sh0=next(v for v in shuf if v["case"]==r["case"] and v["level"]=="L0")
        z={"case":r["case"],"level":r["level"],"original_id":orig["id"],"style_only_id":r["id"],"original_status":orig["evaluation_status"],"style_only_status":r["evaluation_status"]}
        for k in SCORE_KEYS:
            a=orig["scores"][k];b=r["scores"][k];oa=delta(a,l0["scores"][k]);sa=delta(b,sh0["scores"][k])
            z.update({f"original_{k}":a,f"style_only_{k}":b,f"shuffle_minus_original_{k}":delta(b,a),
                      f"original_{k}_delta_vs_L0":oa,f"style_only_{k}_delta_vs_L0":sa,f"contrast_of_degradation_{k}":delta(sa,oa)})
        leakage.append(z)
    objective_rows={}
    for sweep in ("spatial","temporal"):
        q=[]
        for r in sorted([r for r in brows if r["experiment"]=="B_"+sweep],key=lambda r:(r["type"],r["parameter_value"])):
            o=r.get("objective",{});event=o.get("event",{})
            z={"model":r["type"],"case":r["case"],"id":r["id"],"parameter":r["parameter_value"],"generation_status":r["generation_status"],"evaluation_status":r["evaluation_status"],
               "objective_rule_pass":o.get("rule_pass"),"active_frames":o.get("active_frames"),"presence_rate":o.get("tracking_color_presence_rate"),
               "position_match_rate":o.get("position_match_rate"),"expected_color_presence_rate":o.get("expected_color_presence_rate"),
               "median_detected_diameter_source_px":o.get("median_detected_diameter_source_px"),"median_diameter_ratio":o.get("median_diameter_ratio"),
               "median_position_error_source_px":o.get("median_position_error_source_px"),"event_recall":event.get("recall"),"event_precision":event.get("precision"),"event_iou":event.get("iou"),
               "event_gt_duration":event.get("gt_duration_frames"),"event_detected_duration":event.get("detected_duration_frames"),"event_onset_error_frames":event.get("onset_error_frames"),
               "eden_sampled_event_frames":o.get("eden_sampled_event_frames"),"source_vae_cells":r["parameter_value"]/16 if sweep=="spatial" else None,
               "seconds":r["parameter_value"]/24 if sweep=="temporal" else None,**r["scores"]}
            q.append(z)
        objective_rows[sweep]=q
    b_source=try_read(X/"reports/objective_progress.json",{});aa=try_read(X/"reports/artifact_audit.json",{});controller=try_read(X/"reports/gpu_controller.json",{})
    qa=try_read(X/"reports/render_visual_audit.json",{});qwen=try_read(X/"reports/qwen_server.json",{});objective_audit=try_read(X/"reports/objective_audit.json",{});b_visual=try_read(X/"reports/synthetic_visual_qa.json",{})
    completions={"new_generation_pass":sum(r["generation_status"]=="PASS" for r in rows if not r["reused"]),"new_generation_expected":54,
      "reused_generation_pass":sum(r["generation_status"]=="REUSED_PASS" for r in rows),"reused_expected":6,"new_h3_pass":sum(r["generation_status"]=="PASS" and r["type"]=="h3" for r in rows),
      "new_eden_pass":sum(r["generation_status"]=="PASS" and r["type"]=="edenlive" for r in rows),"new_evaluation_axes_pass":sum(v["status"]=="PASS" for r in rows if not r["reused"] for v in r["axes"].values()),
      "reused_evaluation_axes_pass":sum(v["status"]=="PASS" for r in rows if r["reused"] for v in r["axes"].values()),
      "fully_scored_candidates":sum(r["evaluation_status"]=="PASS" for r in rows),"replayed_axes":aud.get("axis_count",0),
      "evaluation_review_flags":sum(len(r.get("needs_review_axes",[])) for r in rows),"A_source_renders_pass":sum(r["status"]=="PASS" for r in renders),
      "B_source_renders_pass":b_source.get("source_count",0),"B_objective_candidates":sum("objective" in r for r in brows),"B_objective_replay_count":len(objective_audit.get("records",[]))}
    final_pass=(completions["new_generation_pass"]==54 and completions["reused_generation_pass"]==6 and completions["fully_scored_candidates"]==60 and completions["replayed_axes"]==240 and completions["B_objective_candidates"]==18 and completions["A_source_renders_pass"]==16 and completions["B_source_renders_pass"]==9 and b_source.get("source_pass") and aa.get("status")=="PASS" and aa.get("gpu_release",{}).get("status")=="PASS" and controller.get("status")=="PASS" and qa.get("status")=="PASS" and objective_audit.get("status")=="PASS" and b_visual.get("status")=="PASS")
    h3s=read(D/"models/MiniMax-H3-ref2va/vae/config.json");h3t=read(D/"models/MiniMax-H3-ref2va/transformer_ref/config.json");ev=read(D/"models/EdenLive/vae-5b/config.json");et=read(D/"models/EdenLive/dit-5b/config.json")
    architecture={"H3":{"vae_spatial_factor_nominal":math.prod(h3s["spatial_downsample_factors"]),"vae_temporal_factor_nominal":math.prod(h3s["temporal_downsample_factors"]),"dit_patch_size":h3t["patch_size"],"text_video_sample_fps":2.0,
                         "condition_row_counts_new_keep5":sorted({r["steps_trace_summary"]["additional_proxy_reference_rows"] for r in rows if r.get("steps_trace_summary") and r["keep"]==5})},
                  "EdenLive":{"vae_spatial_factor":ev["scale_factor_spatial"],"vae_temporal_factor":ev["scale_factor_temporal"],"dit_patch_size":et["patch_size"],"proxy_rgb_sample_fps":6.0}}
    z={"stage":"P2 E1","updated_at":now(),"status":"PASS" if final_pass else "RUNNING" if controller.get("status")=="RUNNING" else "PARTIAL",
       "root":str(X),"protocol":proto,"completion":completions,"case_inputs":cfg,"A":{"render_rows":renders,"quality_curves":curves,"mean_scores_n4":means,"style_only_pairs":leakage,"visual_qa":qa},
       "B":{"synthetic_configurations":read(X/"configs/synthetic_cases.json"),"reference_sha256":sha(X/"artifacts/proxies/B/reference.png"),"objective_policy":try_read(X/"configs/pixel_objective_policy.json"),
          "source_objective":b_source.get("source",[]),"objective_replay":objective_audit,"visual_qa":b_visual,"spatial_rows":objective_rows["spatial"],"temporal_rows":objective_rows["temporal"],
          "thresholds":[threshold(m,s,rows) for m in ("h3","edenlive") for s in ("spatial","temporal")]},
       "conditioning_architecture":architecture,"all_candidates":rows,"artifact_audit":aa,"evaluation_audit":{"status":aud.get("status"),"axis_count":aud.get("axis_count"),"new_axis_count":aud.get("new_axis_count"),"reused_axis_count":aud.get("reused_axis_count"),"review_flags":aud.get("review_flags"),"errors":aud.get("errors"),"receipt":str(X/"reports/evaluation_audit.json")},
       "gpu":{"controller_status":controller.get("status"),"events_count":len(controller.get("events",[])),"controller_wall_seconds":controller.get("wall_seconds"),"generation_terminal_elapsed_seconds":next(((datetime.datetime.fromisoformat(e["at"])-datetime.datetime.fromisoformat(controller["started_at"])).total_seconds() for e in controller.get("events",[]) if e["event"]=="all_generation_terminal"),None),"controller_receipt":str(X/"reports/gpu_controller.json"),
          "generations_by_gpu":{str(i):sum(v.get("gpu")==i and v["event"]=="generation_finished" and v["status"]=="PASS" for v in controller.get("events",[])) for i in range(8)},
          "qwen":{k:qwen.get(k) for k in ("status","gpu_ids","worker_concurrency","started_at","finished_at","startup_seconds","process_wall_seconds","peak_vram_mib_sampled","port","models_endpoint","own_gpu_processes_remaining","foreign_process_conflicts")},
          "qwen_requests":{"total":len(qwen.get("completed_requests",[])),"pass":sum(r["status"]=="PASS" for r in qwen.get("completed_requests",[])),"rejected":[r for r in qwen.get("completed_requests",[]) if r["status"]!="PASS"]},"release":aa.get("gpu_release")},
       "script_hashes":{str(p.relative_to(X)):sha(p) for p in sorted((X/"scripts").iterdir()) if p.is_file()}}
    return z
def write_results(z):
    out=X/"reports";write(out/"p2_e1_summary.json",z)
    rfs=["case","level","status","mean_mesh_objects","mean_mesh_instances","mean_geometry_triangles","mean_draw_calls","mean_draw_triangles","render_seconds","speedup_vs_l0","triangle_fraction","mesh_fraction","mean_submit_ms","rerender_bytes","canonical_eden_or_degraded_bytes","h3_input_bytes","mean_hidden_micro","mean_hidden_shadow_decals","mean_box_meshes","pose_camera_match"]
    write_csv(out/"a_render_stats.csv",z["A"]["render_rows"],rfs)
    fields=["model","case","level","id","status","reused",*SCORE_KEYS,*[f"delta_{k}_vs_L0" for k in SCORE_KEYS]]
    write_csv(out/"a_quality_curves.csv",z["A"]["quality_curves"],fields)
    write_csv(out/"a_mean_quality_curves.csv",z["A"]["mean_scores_n4"],["model","level","n_expected","n_eval_pass",*SCORE_KEYS,*[f"delta_{k}_vs_L0" for k in SCORE_KEYS]])
    fields=list(z["A"]["style_only_pairs"][0])
    write_csv(out/"a_style_only_comparison.csv",z["A"]["style_only_pairs"],fields)
    for sweep in ("spatial","temporal"):
        row=z["B"][sweep+"_rows"];write_csv(out/f"b_{sweep}_curve.csv",row,list(row[0]))
    table=[{**{k:v for k,v in r.items() if not isinstance(v,(dict,list))},**r["scores"]} for r in z["all_candidates"]]
    write_csv(out/"all_candidates.csv",table,["id","type","experiment","case","level","keep","steps","parameter_value","reused","generation_status","evaluation_status",*SCORE_KEYS,
             "gpu_count","model_load_s","full_call_s","to_video_s","process_wall_s","engine_generate_s","peak_vram_mib","peak_vram_sum_mib","shape","video_path","generation_receipt"])
if __name__=="__main__":
    z=collect();write_results(z);print(z["status"],z["completion"],flush=True)
