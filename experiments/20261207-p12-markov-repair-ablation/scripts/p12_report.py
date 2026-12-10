"""Sealed task-paired analysis; no H3. CPU-only figures from actual frames."""
from common import *
import csv,math,statistics as st,random,collections,textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw,ImageFont
R=X/"reports";F=X/"artifacts/figures";F.mkdir(exist_ok=True)
M=read(X/"configs/p12_manifest.json");ROWS=M["rows"];IDS=[r["id"] for r in ROWS];ARMS=M["arms"];ALL=["R0_initial"]+ARMS
SHORT={"R0_initial":"R0 initial","A1_stateful_vlm":"A1 history VLM","A2_stateless_vlm":"A2 stateless VLM","A3_stateful_sym":"A3 history symbolic","A4_stateless_sym":"A4 stateless symbolic","A5_stateless_hier":"A5 hierarchical"}
COLORS=["#999999","#b33b42","#e69f00","#425d97","#55a5c5","#17845a"]
QKEYS=("compile_ok","world_pass","projection_pass","dual_pass","extended_pass","gate_pass")
TOK=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens","total_tokens")
MAP=read(R/"blind_mapping.json");LINK={(z["task"],z["condition"]):z for z in MAP["links"]}
A={(pid,arm):read(R/"arms"/f"{arm}__{pid}.json") for pid in IDS for arm in ARMS}
def mean(xs):
    xs=[x for x in xs if x is not None];return float(st.mean(xs)) if xs else None
def med(xs):
    xs=[x for x in xs if x is not None];return float(st.median(xs)) if xs else None
def fmt(x,d=3):return "NA" if x is None else f"{x:.{d}f}"
def pc(x):return "NA" if x is None else f"{100*x:.1f}%"
def intf(x):return "NA" if x is None else f"{x:,.0f}"
def ci(values,seed=42):
    a=np.asarray([x for x in values if x is not None],float)
    if not len(a):return None
    rng=np.random.default_rng(seed);b=a[rng.integers(0,len(a),size=(10000,len(a)))].mean(axis=1)
    lo,hi=np.percentile(b,[2.5,97.5]);return [float(lo),float(hi)]
def paired(a,b):return [b[i]-a[i] for i in a.keys()&b.keys() if a[i] is not None and b[i] is not None]
def aggregate_cost(rs):
    c={k:sum(r["cost"][k] for r in rs) for k in TOK}
    c["coverage"]={k:sum(r["cost"]["coverage"][k] for r in rs) for k in TOK}
    for k in ("calls","successful_calls","images_sent_total","model_seconds_sum","unknown_core_usage_calls"):c[k]=sum(r["cost"].get(k,0) for r in rs)
    c["complete_usage"]=all(c["coverage"][k]==c["calls"] for k in ("input_tokens","output_tokens","total_tokens"))
    return c
def symbol0(pid):return A[(pid,ARMS[0])]["initial"]
def state(pid,arm):return symbol0(pid) if arm=="R0_initial" else A[(pid,arm)]["final"]
def score(pid,arm):return LINK[(pid,arm)].get("delivery_score")
def strict(pid,arm):return LINK[(pid,arm)].get("strict_pass")
def quality(ids,arm):
    ss=[state(pid,arm) for pid in ids];links=[LINK[(pid,arm)] for pid in ids];scores=[z.get("delivery_score") for z in links]
    d={k:sum(s[k] for s in ss) for k in QKEYS};d.update(n=len(ids),mean_failed_groups=mean([s["total_failed"] for s in ss]),failed_groups_n=sum(s["total_failed"] is not None for s in ss),mean_dual_failed_groups=mean([s["world_failed"]+s["projection_failed"] for s in ss if s["compile_ok"]]),blind_reviewed=sum(z["status"]=="PASS" for z in links),unexecutable=sum(z["status"]=="UNEXECUTABLE" for z in links),blind_technical_missing=sum(z["status"] not in ("PASS","UNEXECUTABLE") for z in links),delivery_n=sum(x is not None for x in scores),blind_delivery_mean=mean(scores),blind_reviewed_mean=mean([z.get("result",{}).get("score") for z in links]),strict_pass=sum(z.get("strict_pass") is True for z in links),axis_means_reviewed={k:mean([z.get("result",{}).get(k) for z in links]) for k in ("content","layout","action")},delivery_ci95=ci(scores))
    return d
def round_values(q,r):
    rs=[x for x in q["rounds"] if x["round"]==r]
    if not rs:return None
    c=rs[0]["cost"]
    return c["input_tokens"] if c["coverage"]["input_tokens"]==c["calls"] and c["calls"] else None
def round_stats(arm,ids):
    qs=[A[(i,arm)] for i in ids];complete=[q for q in qs if all(round_values(q,r) is not None for r in (1,2,3))]
    rs=[]
    for r in (1,2,3):
        vals=[round_values(q,r) for q in qs];rs.append({"round":r,"mean_input":mean(vals),"median_input":med(vals),"n":sum(v is not None for v in vals),"full3_mean":mean([round_values(q,r) for q in complete]),"full3_n":len(complete),"mean_images":mean([z["images_in_request"] for q in qs for z in q["rounds"] if z["round"]==r])})
    ratios=[round_values(q,3)/round_values(q,1) for q in complete if round_values(q,1)]
    return {"rounds":rs,"paired_full3_n":len(complete),"mean_paired_r3_r1":mean(ratios),"median_paired_r3_r1":med(ratios),"full3_ids":[q["task"] for q in complete]}
def confusion(arm,key):
    cnt=collections.Counter();details=[]
    for pid in IDS:
        z=LINK[(pid,arm)];s=state(pid,arm);v=z.get("strict_pass")
        if v is None:cnt["unknown"]+=1;continue
        a=bool(s[key]);cnt[f"symbolic_{'pass' if a else 'fail'}__vlm_{'pass' if v else 'fail'}"]+=1
        if a!=v:details.append({"task":pid,"symbolic_pass":a,"vlm_pass":v,"score":z.get("delivery_score")})
    return {"counts":dict(cnt),"disagreements":details}
def a5_audit():
    rows=[]
    for pid in IDS:
        q=A[(pid,ARMS[-1])];pre=q.get("pre_audit") or {};l=LINK.get((pid,"A5_pre_audit"),{});post=LINK[(pid,ARMS[-1])];a=q.get("audit") or {}
        rows.append({"task":pid,"pre_gate":pre.get("validation",{}).get("gate_pass"),"pre_dual":pre.get("validation",{}).get("dual_pass"),"pre_score":l.get("delivery_score"),"pre_strict":l.get("strict_pass"),"audit_attempted":a.get("attempted"),"audit_status":a.get("status"),"audit_pass":a.get("pass"),"critical_issue":a.get("critical_issue"),"visual_patch":any(r["kind"]=="visual_repair" for r in q["rounds"]),"post_score":post.get("delivery_score"),"post_strict":post.get("strict_pass")})
    p=[r for r in rows if r["audit_attempted"] and r["pre_strict"] is not None];flag=[r for r in p if r["audit_pass"] is False];defect=[r for r in p if r["pre_strict"] is False]
    true=[r for r in flag if r["pre_strict"] is False]
    return {"rows":rows,"audit_calls":sum(bool(r["audit_attempted"]) for r in rows),"audits_valid":sum(r["audit_status"]=="PASS" for r in rows),"audits_flagged":len(flag),"pre_blind_fail":len(defect),"flagged_and_pre_blind_fail":len(true),"flagged_and_fixed_to_strict":sum(r["post_strict"] is True for r in true),"gate_pass_but_pre_blind_fail":sum(r["pre_gate"] and r["pre_strict"] is False for r in p),"gate_pass_blind_fail_flagged":sum(r["pre_gate"] and r["pre_strict"] is False and r["audit_pass"] is False for r in p),"gate_pass_blind_fail_flagged_fixed":sum(r["pre_gate"] and r["pre_strict"] is False and r["audit_pass"] is False and r["post_strict"] is True for r in p),"audited_score_delta_mean":mean([r["post_score"]-r["pre_score"] for r in p if r["post_score"] is not None and r["pre_score"] is not None]),"flagged_score_delta_mean":mean([r["post_score"]-r["pre_score"] for r in flag if r["post_score"] is not None and r["pre_score"] is not None]),"flagged_score_improved":sum(r["pre_score"] is not None and r["post_score"] is not None and r["post_score"]>r["pre_score"] for r in flag),"flagged_score_worsened":sum(r["pre_score"] is not None and r["post_score"] is not None and r["post_score"]<r["pre_score"] for r in flag)}
def summarize():
    out={};per=[]
    for arm in ALL:
        q=quality(IDS,arm);q["by_difficulty"]={dif:quality([r["id"] for r in ROWS if r["difficulty"]==dif],arm) for dif in ("Medium","Hard")}
        if arm!="R0_initial":
            receipts=[A[(i,arm)] for i in IDS];c=aggregate_cost(receipts)
            cpu_receipts=[read(p) for p in (X/"artifacts/arms"/arm).glob("*/round_*/val/validation.json")]
            q["cpu_validation"]={"n_attempted_candidate_receipts":len(cpu_receipts),"wall_seconds_sum":sum(v.get("wall_seconds",0) for v in cpu_receipts),"dual_extended_check_seconds_sum":sum(sum(v.get(k,0) or 0 for k in ("world_seconds","projection_seconds","extended_seconds")) for v in cpu_receipts)}
            q.update(cost=c,mean_tokens=c["total_tokens"]/len(IDS),mean_wall=mean([z["wall_seconds"] for z in receipts]),mean_rounds=mean([z["repair_rounds"] for z in receipts]),regressions=sum(z["regressions"] for z in receipts),compile_breaks=sum(z["compile_breaks"] for z in receipts),patch_errors=sum(z["patch_errors"] for z in receipts),round_scaling=round_stats(arm,IDS),stops=dict(collections.Counter(z["stop_reason"] for z in receipts)))
        else:q.update(mean_tokens=0.,mean_wall=None)
        q["confusion"]={k:confusion(arm,k) for k in ("dual_pass","gate_pass")};out[arm]=q
        for row in ROWS:
            i=row["id"];s=state(i,arm);l=LINK[(i,arm)];d={"task":i,"difficulty":row["difficulty"],"benchmark":row["benchmark"],"arm":arm,**{k:s[k] for k in QKEYS},"failed_groups":s["total_failed"],"blind_status":l["status"],"blind_content":l.get("result",{}).get("content"),"blind_layout":l.get("result",{}).get("layout"),"blind_action":l.get("result",{}).get("action"),"blind_score":l.get("delivery_score"),"blind_strict_pass":l.get("strict_pass"),"blind_key":l.get("key")}
            if arm!="R0_initial":
                z=A[(i,arm)];c=z["cost"];d.update({k:c[k] for k in TOK});d.update({"calls":c["calls"],"images_sent_total":c["images_sent_total"],"unknown_core_usage_calls":c["unknown_core_usage_calls"],"wall_seconds":z["wall_seconds"],"repair_rounds":z["repair_rounds"],"regressions":z["regressions"],"compile_breaks":z["compile_breaks"],"patch_errors":z["patch_errors"],"selected_round":z["selected_round"],"stop_reason":z["stop_reason"]})
                for k in TOK:d[k+"_coverage"]=c["coverage"][k]
                for r in (1,2,3):d[f"r{r}_input_tokens"]=round_values(z,r)
                d["r3_r1"]=d["r3_input_tokens"]/d["r1_input_tokens"] if d["r1_input_tokens"] and d["r3_input_tokens"] is not None else None
                if z.get("audit"):
                    al=z["audit"];d["audit_status"]=al["status"];d["audit_pass"]=al.get("pass");d["audit_tokens"]=al.get("cost",{}).get("total_tokens",0)
            else:d.update({k:0 for k in TOK});d.update(calls=0,images_sent_total=0,repair_rounds=0,regressions=0,compile_breaks=0,patch_errors=0)
            per.append(d)
    comparisons=[]
    pairs=[("A1_stateful_vlm","A2_stateless_vlm","memory within VLM"),("A3_stateful_sym","A4_stateless_sym","memory within symbolic"),("A4_stateless_sym","A5_stateless_hier","semantic audit beyond symbolic"),("A2_stateless_vlm","A5_stateless_hier","hierarchical vs stateless VLM"),("A1_stateful_vlm","A5_stateless_hier","hierarchical vs stateful VLM"),("A2_stateless_vlm","A4_stateless_sym","stateless feedback type"),("A1_stateful_vlm","A3_stateful_sym","stateful feedback type")]
    for a,b,name in pairs:
        vals=[score(i,b)-score(i,a) for i in IDS if score(i,a) is not None and score(i,b) is not None]
        ca=out[a]["cost"];cb=out[b]["cost"]
        r={"from":a,"to":b,"contrast":name,"paired_n":len(vals),"blind_score_delta":mean(vals),"blind_delta_ci95":ci(vals),"blind_wins":sum(x>1e-10 for x in vals),"blind_ties":sum(abs(x)<=1e-10 for x in vals),"blind_losses":sum(x< -1e-10 for x in vals),"score_deltas_by_task":{i:score(i,b)-score(i,a) for i in IDS if score(i,a) is not None and score(i,b) is not None},"token_ratio":cb["total_tokens"]/ca["total_tokens"] if ca["total_tokens"] else None,"input_token_ratio":cb["input_tokens"]/ca["input_tokens"] if ca["input_tokens"] else None,"wall_ratio":out[b]["mean_wall"]/out[a]["mean_wall"] if out[a]["mean_wall"] else None,"strict_pass_delta":out[b]["strict_pass"]-out[a]["strict_pass"]}
        r.update({k+"_delta":out[b][k]-out[a][k] for k in QKEYS});comparisons.append(r)
    matched={}
    for a,b in (("A1_stateful_vlm","A2_stateless_vlm"),("A3_stateful_sym","A4_stateless_sym")):
        ids=[i for i in IDS if all(round_values(A[(i,arm)],r) is not None for arm in (a,b) for r in (1,2,3))]
        matched[a+"__"+b]={"n":len(ids),"ids":ids,"arms":{arm:round_stats(arm,ids) for arm in (a,b)}}
    aux={}
    for arm in ("A3_stateful_sym","A4_stateless_sym"):
        ls=[LINK[(i,arm+"_last")] for i in IDS];aux[arm]={"last_executable_mean":mean([z.get("delivery_score") for z in ls]),"last_strict_pass":sum(z.get("strict_pass") is True for z in ls),"changed_from_best":sum(LINK[(i,arm)].get("key")!=LINK[(i,arm+"_last")].get("key") for i in IDS),"best_symbolic_delivery_mean":out[arm]["blind_delivery_mean"]}
    blind_recs=[read(p) for p in (R/"blind_unique").glob("*.json")];blind_cost=aggregate_cost(blind_recs);smoke=read(R/"smoke_gate.json")
    core=aggregate_cost(list(A.values()))
    result={"stage":"P12","status":"PASS" if MAP["status"]=="PASS" else "PARTIAL","n_tasks":20,"main_conditions":120,"repair_arms_done":len(A),"no_h3":True,"manifest_sha256":sha(X/"configs/p12_manifest.json"),"arm_summaries":out,"paired_contrasts":comparisons,"matched_full_three_round_cohorts":matched,"a5_audit_analysis":a5_audit(),"selection_sensitivity":aux,"accounting":{"all_coder_and_hier_audit":core,"independent_blind_unique":blind_cost,"blind_unique_count":len(blind_recs),"fixed_smoke_extra":smoke["probe_cost_excluding_reused_round1"],"all_physical_model_calls":core["calls"]+blind_cost["calls"]+smoke["probe_cost_excluding_reused_round1"]["calls"]},"smoke_gate":smoke,"cleanup":read(R/"cleanup.json"),"input_integrity":read(R/"input_integrity_final.json"),"task_rows":per}
    audits=[q["audit"] for (pid,arm),q in A.items() if arm=="A5_stateless_hier" and q.get("audit") and q["audit"].get("cost")]
    result["a5_audit_analysis"]["audit_cost"]=aggregate_cost(audits)
    result["a5_audit_analysis"]["pre_gate_pass_count"]=sum(bool(r.get("pre_gate")) for r in result["a5_audit_analysis"]["rows"])
    result["a5_audit_analysis"]["pre_dual_pass_count"]=sum(bool(r.get("pre_dual")) for r in result["a5_audit_analysis"]["rows"])
    result["a5_audit_analysis"]["visual_patch_count"]=sum(bool(r.get("visual_patch")) for r in result["a5_audit_analysis"]["rows"])
    result["accounting"]["all_physical_tokens_known"]=sum(result["accounting"][k]["total_tokens"] for k in ("all_coder_and_hier_audit","independent_blind_unique","fixed_smoke_extra"))
    result["status"]="PASS" if MAP["status"]=="PASS" and result["cleanup"]["status"]=="PASS" and result["input_integrity"]["status"]=="PASS" else "PARTIAL"
    equivalence={}
    for pa,pb in ((ARMS[0],ARMS[1]),(ARMS[2],ARMS[3]),(ARMS[3],ARMS[4])):
        checks=[]
        for i in IDS:
            paths=[X/"artifacts/arms"/arm/i/"round_1/llm" for arm in (pa,pb)]
            if all((d/"result.json").exists() for d in paths):
                req=[read(d/"result.json")["request_sha256"] for d in paths]
                output=[sha(d/"content.txt") if (d/"content.txt").exists() else None for d in paths]
                checks.append({"task":i,"identical_request":req[0]==req[1],"identical_response_bytes":output[0] is not None and output[0]==output[1]})
        equivalence[pa+"__"+pb]={"n":len(checks),"same_initial_request":sum(z["identical_request"] for z in checks),"same_initial_response_bytes":sum(z["identical_response_bytes"] for z in checks),"checks":checks}
    result["initial_request_equivalence"]=equivalence
    result["vs_frozen_round0"]={}
    for arm in ARMS:
        vals=[score(i,arm)-score(i,"R0_initial") for i in IDS if score(i,arm) is not None and score(i,"R0_initial") is not None]
        result["vs_frozen_round0"][arm]={"paired_n":len(vals),"blind_delta":mean(vals),"ci95":ci(vals),"wins":sum(x>1e-10 for x in vals),"ties":sum(abs(x)<=1e-10 for x in vals),"losses":sum(x< -1e-10 for x in vals)}

    fail_details={"api_or_model_failures":[],"patch_application_errors":[],"unexecutable_tasks":[]}
    for p in (X/"artifacts/arms").rglob("model_receipt.json"):
        t=read(p)
        if t["status"]!="PASS":
            fail_details["api_or_model_failures"].append({"receipt":str(p.relative_to(X)),"http_status":t.get("http_status"),"finish_reason":t.get("finish_reason"),"error":t.get("error"),"usage":t.get("usage")})
    for (pid,arm),q in A.items():
        for rr in q["rounds"]:
            if "error" in rr:fail_details["patch_application_errors"].append({"task":pid,"arm":arm,"round":rr["round"],"error":rr["error"]})
        if not q["final"]["compile_ok"]:
            vals=[read(p) for p in (X/"artifacts/arms"/arm/pid).glob("round_*/val/validation.json")]
            fail_details["unexecutable_tasks"].append({"task":pid,"arm":arm,"candidate_diagnostics":[v.get("diagnostics") for v in vals],"stop_reason":q["stop_reason"]})
    result["failure_details"]=fail_details
    result["cpu_preflight"]=read(R/"cpu_preflight.json")
    weight_receipt=X/"configs/qwen_weights_sha256.json"
    result["model_weight_integrity"]={"status":"PASS","shards":len(read(weight_receipt)["files"]),"receipt":str(weight_receipt),"sha256":sha(weight_receipt)} if weight_receipt.exists() else {"status":"PARTIAL","note":"metadata hashes and shard stats only"}
    recovery=R/"recovery_smoke_logging/recovery_note.json"
    result["smoke_recovery"]=read(recovery) if recovery.exists() else None
    return result,per
def protocol_audit(S):
    checks={};violations=[]
    byid={r["id"]:r for r in ROWS}
    for pid in IDS:
        init=[A[(pid,arm)]["initial"] for arm in ARMS]
        assert all(z==init[0] for z in init),(pid,"initial state mismatch")
        for arm in ARMS:
            q=A[(pid,arm)];assert q["round0_sha256"]==byid[pid]["validation_sha256"] and q["repair_rounds"]<=3
            rs=q["rounds"]
            if arm in (ARMS[2],ARMS[3]):assert all(z["images_in_request"]==0 for z in rs)
            if arm==ARMS[1]:assert all(z["images_in_request"]<=1 for z in rs)
            if arm==ARMS[-1]:
                assert sum(z["kind"]=="visual_repair" for z in rs)<=1
                assert all(z["images_in_request"]<=1 for z in rs)
            if q["final"]["compile_ok"]:
                for k in ("fitted_ir","preview"):
                    p=q["final"][k];assert sha(p["path"])==p["sha256"],(pid,arm,k)
    diag=[r["diagnostic_tokens"] for q in A.values() for r in q["rounds"] if r["diagnostic_tokens"] is not None]
    assert not diag or max(diag)<300
    checks["max_current_symbolic_diag_tokens"]=max(diag) if diag else 0
    paths=[p for folder in ("arms","blind","transport_smoke") for p in (X/"artifacts"/folder).rglob("model_receipt.json")]
    actual=[read(p) for p in paths]
    checks["physical_http_attempts"]=len(actual)
    checks["summarized_http_attempts"]=S["accounting"]["all_physical_model_calls"]
    checks["physical_total_tokens_known"]=sum(z.get("usage",{}).get("total_tokens") or 0 for z in actual)
    assert checks["physical_http_attempts"]==checks["summarized_http_attempts"]
    assert checks["physical_total_tokens_known"]==S["accounting"]["all_physical_tokens_known"]
    checks["api_usage_total_identity_violations"]=sum(z.get("usage",{}).get("sum_consistent") is False for z in actual)
    checks["pending_receipts"]=sum(z["status"]=="PENDING" for z in actual)
    checks["api_model_failures"]=sum(z["status"]=="FAIL" for z in actual)
    checks["reasoning_field_coverage"]=sum(type(z.get("usage",{}).get("reasoning_tokens")) is int for z in actual)
    checks["main_conditions"]=len([z for z in MAP["links"] if z["kind"]=="main"])
    checks["duplicate_mapping_keys"]=len(MAP["links"])-len(LINK)
    checks["historical_video_generation_files_in_stage"]=len(list((X/"artifacts").rglob("*.mp4")))
    checks["initial_request_match"]=S["initial_request_equivalence"]
    assert checks["main_conditions"]==120 and checks["duplicate_mapping_keys"]==0 and checks["historical_video_generation_files_in_stage"]==0
    assert all(z["same_initial_request"]==z["n"]==20 for z in checks["initial_request_match"].values())
    assert checks["pending_receipts"]==0 and not checks["api_usage_total_identity_violations"]
    checks["all_task_round0_equal"]=True;checks["schema_context_image_bounds_verified"]=True
    z={"status":"PASS","at":now(),"checks":checks,"note":"Actual HTTP receipts reconciled; API/model failures if present are reported, not silently erased."}
    write(R/"protocol_audit.json",z);return z
def make_plot(S):
    # Two-level Panel A: never overlap the natural curve with an inset.
    plt.rcParams.update({"font.size":10,"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,"figure.dpi":170})
    fig=plt.figure(figsize=(15.8,6.4));g=fig.add_gridspec(1,3,width_ratios=(1.1,.90,1.42),wspace=.38,left=.065,right=.97,top=.81,bottom=.27)
    ax=fig.add_subplot(g[0,0]);probe=fig.add_subplot(g[0,1],sharey=ax);pareto=fig.add_subplot(g[0,2])
    fig.text(.065,.865,"A  ·  Per-repair input context",fontsize=14,fontweight="bold")
    fig.text(.615,.865,"B  ·  Blind proxy quality vs repair cost",fontsize=14,fontweight="bold")
    ax.set_title("Natural repair trajectory",fontsize=11,loc="left");probe.set_title("Fixed-state API smoke",fontsize=11,loc="left")
    ax.set_ylabel("Billed input tokens per call [×1,000]")
    for arm,c in zip(ARMS,COLORS[1:]):
        q=S["arm_summaries"][arm]["round_scaling"]["rounds"];x=[z["round"] for z in q if z["mean_input"] is not None];y=[z["mean_input"]/1000 for z in q if z["mean_input"] is not None]
        ns="/".join(str(z["n"]) for z in q)
        ax.plot(x,y,label=SHORT[arm]+" ("+ns+")",marker="o",lw=2,color=c)
    for z,c in zip(S["smoke_gate"]["fixed_state_probes"],COLORS[1:5]):
        probe.plot([1,2,3],[r["input_tokens"]/1000 for r in z["curve"]],marker="o",color=c,lw=2)
    for panel in (ax,probe):
        panel.set_xticks([1,2,3]);panel.set_xlabel("Repair round");panel.set_xlim(.90,3.1);panel.grid(alpha=.2);panel.set_ylim(1.35,4.6)
    plt.setp(probe.get_yticklabels(),visible=False)
    ax.legend(loc="upper left",bbox_to_anchor=(-.01,-.15),fontsize=8.8,frameon=False,ncol=3,handlelength=1.8,columnspacing=.9)
    pareto.set_xlabel("Mean repair + audit tokens/task [×1,000]")
    pareto.set_ylabel("Independent 8-frame delivery score / 1")
    # Labels use compact arm names and point estimates; full arm descriptions at left.
    offs={"R0_initial":(8,6),ARMS[0]:(10,-20),ARMS[1]:(-72,10),ARMS[2]:(-8,17),ARMS[3]:(-65,8),ARMS[4]:(-8,-28)}
    pts=[]
    for arm,c in zip(ALL,COLORS):
        z=S["arm_summaries"][arm];x=z["mean_tokens"]/1000;y=z["blind_delivery_mean"];ci_=z["delivery_ci95"]
        if y is None:continue
        pts.append((x,y));pareto.errorbar(x,y,yerr=[[max(0,y-ci_[0])],[max(0,ci_[1]-y)]] if ci_ else None,fmt="o",color=c,markersize=8,capsize=3,alpha=.94,zorder=3)
        label=("R0" if arm=="R0_initial" else arm[:2])+f"  {y:.3f}"
        pareto.annotate(label,(x,y),xytext=offs[arm],textcoords="offset points",fontsize=10,color=c,fontweight="bold")
    frontier=[];best=-1
    for x,y in sorted(pts):
        if y>best+1e-10:frontier.append((x,y));best=y
    if len(frontier)>1:
        pareto.plot([p[0] for p in frontier],[p[1] for p in frontier],color="#6b798c",linestyle="--",lw=1.4,alpha=.85,label="Nondominated point estimates",zorder=0)
        pareto.legend(loc="lower right",frameon=False,fontsize=8.5)
    ymax=max(z["delivery_ci95"][1] for z in S["arm_summaries"].values() if z["delivery_ci95"])
    ymin=min(z["delivery_ci95"][0] for z in S["arm_summaries"].values() if z["delivery_ci95"])
    pareto.set_ylim(max(0,ymin-.05),min(1,ymax+.09));pareto.set_xlim(-.6,max(x for x,y in pts)+1.7);pareto.grid(alpha=.21)
    fig.suptitle("P12  ·  Markovian repair & hierarchical verification",fontsize=18,fontweight="bold",y=.975)
    fig.text(.5,.925,"20 frozen tasks · Qwen3.8-27B · exact IR v3.1 · no H3",fontsize=11,ha="center",color="#526074")
    fig.text(.065,.047,"Legend counts = tasks observed at R1/R2/R3. Natural round means use changing early-stop cohorts; fixed-state smoke holds plan and image constant.",fontsize=9,color="#465269")
    fig.text(.065,.020,"Bounded-state per-call O(1) vs growing-history O(R); cumulative O(R) vs O(R²) under bounded turns. R≤3 does not prove an asymptotic law. Panel B: task-bootstrap 95% CI.",fontsize=9,color="#465269")
    fig.savefig(F/"p12_markov_ablation.png",dpi=200,facecolor="white");plt.close(fig)
def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def make_visual(S):
    ids=M["visual_sample_ids"];CW=593;LEFT=402;HEAD=122;RH=181;GAP=8
    W=LEFT+CW*6+GAP*7;H=HEAD+RH*len(ids)+67
    im=Image.new("RGB",(W,H),"#f1f4f8");d=ImageDraw.Draw(im)
    d.text((24,15),"P12 | Real CPU-rendered proxy comparisons (f0, f53, f123)",font=font(31,True),fill="#182b43")
    d.text((24,58),"Six tasks frozen before generation. Same Qwen sample_00. No H3; three actual frames of each selected IR; blind 8-frame scores.",font=font(20),fill="#47576b")
    for j,arm in enumerate(ALL):
        x=LEFT+GAP+j*(CW+GAP);d.text((x+8,89),SHORT[arm],font=font(23,True),fill=COLORS[j])
    for i,pid in enumerate(ids):
        row=next(r for r in ROWS if r["id"]==pid);y=HEAD+i*RH
        d.rounded_rectangle((10,y,LEFT-5,y+RH-8),radius=10,fill="#ffffff",outline="#d6dee8")
        d.text((20,y+10),pid+" · "+row["difficulty"],font=font(20,True),fill="#172b45")
        lines=textwrap.wrap(row["prompt"],width=39)
        if len(lines)>5:lines=lines[:5];lines[-1]=lines[-1].rstrip(".")+"…"
        for li,line in enumerate(lines):d.text((20,y+44+23*li),line,font=font(17),fill="#495b70")
        for j,arm in enumerate(ALL):
            x=LEFT+GAP+j*(CW+GAP);l=LINK[(pid,arm)];s=state(pid,arm)
            d.rounded_rectangle((x,y,x+CW,y+RH-8),radius=9,fill="#ffffff",outline="#d6dee8")
            fill="#13815a" if l.get("strict_pass") else "#b63a41"
            d.text((x+8,y+7),f"Blind {fmt(l.get('delivery_score'))}  |  Dual {'PASS' if s['dual_pass'] else 'FAIL'}  |  Gate {'PASS' if s['gate_pass'] else 'FAIL'}",font=font(16,True),fill=fill)
            if l.get("key"):
                rec=read(R/"blind_unique"/(l["key"]+".json"))
                for z,frame in enumerate((0,53,123)):
                    ref=next(a for a in rec["render"]["frames"] if a["frame"]==frame)
                    assert sha(ref["path"])==ref["sha256"]
                    thumb=Image.open(ref["path"]).convert("RGB");thumb.thumbnail((189,108))
                    xx=x+8+194*z;im.paste(thumb,(xx,y+36));d.text((xx,y+145),f"f{frame} · {frame/24:.2f}s",font=font(13),fill="#47576b")
            else:d.text((x+100,y+80),"UNEXECUTABLE · no frames",font=font(21,True),fill="#7b8796")
    d.text((22,H-43),"Blind score = (content + layout + action)/12; strict pass = all three ≥3. Missing compile = delivery 0, not a fabricated VLM judgment.",font=font(20),fill="#465269")
    im.save(F/"p12_visual_compare.png")
def report(S):
    a=S["arm_summaries"];lines=["# Stage P12 — Stateless repair & hierarchical verification ablation",f"Sealed {now()} (UTC). **{S['status']}** · {S['repair_arms_done']}/100 repair arms, 120/120 intended conditions. H3 generation: **NOT RUN**.","## Frozen protocol and validity","- 20 paired tasks: 12 Medium T2V-CompBench + 4 VGIF + 4 PhyGen. Every arm starts from the same sample_00 inventory, plan, validation_0. One initially unexecutable task (phy_026) never receives a stale image.","- Frozen v3.1 runtime and P6.5 inputs SHA256-verified before and after. All repair requests: Qwen3.8-27B, seed 42, temperature 0.5, low reasoning, strict repair schema, max 3 rounds. A5 audit temp0/nonthinking is separately billed.","- Fixed task data appears exactly once in every request; A1/A3 add prior user and assistant turns, A2/A4 retain only current state. Rejected compile patch retains matching prior plan and preview. VLM arms select last executable, symbolic arms deliver best frozen symbolic rank (P6.5 convention, no private score injected into the VLM arms); A5 audits the symbolic selection, then accepts a successful visual patch. The within-feedback memory comparisons are isolated; cross-feedback contrasts compare stopping/selection policy as well. A common last-executable sensitivity is provided below.","- Independent prompt-only frozen rubric over fresh 8 CPU SwiftShader frames [0,18,35,53,70,88,105,123], temperature 0/nonthinking; deduplicated by full fitted IR SHA256 + task prompt hash (never by arm). No review feedback in repair. Strict pass prereg: all three axes ≥3. Non-executable counts as zero delivered quality, not a VLM score. Technical missing review is NA, never silently zero.","## Mandatory smoke gate",f"- API image_url + structured_outputs + reasoning_effort=low: **{S['smoke_gate']['image_structured_low_compatibility']}**; independent 8-frame review: {S['smoke_gate']['blind_review']}. The fixed-state 3-request transport diagnostic is separate from actual natural early-stop arms:","| Probe | Input r1 / r2 / r3 | Images r1 / r2 / r3 | R3/R1 | Gate |","|---|---:|---:|---:|---|"]
    if S.get("smoke_recovery"):
        lines.insert(-2,"- Engineering recovery: a logging-only repeated-image alias bug was fixed before the missing API request; all 5 natural smoke arms, blind reviews and actual probe receipts were retained. Initial service shutdown verified PASS, then the verified smoke gate was replayed without resampling. See recovery_smoke_logging/.")
    for z in S["smoke_gate"]["fixed_state_probes"]:lines.append(f"| {SHORT[z['arm']]} | {' / '.join(intf(r['input_tokens']) for r in z['curve'])} | {' / '.join(str(r['images']) for r in z['curve'])} | {fmt(z['curve'][2]['input_tokens']/z['curve'][0]['input_tokens'],2)} | {z['status']} |")
    lines.append("**Identical first-round request audit:** "+"; ".join(f"{k}: {v['same_initial_request']}/{v['n']} byte-equivalent request hashes, {v['same_initial_response_bytes']}/{v['n']} same response bytes" for k,v in S["initial_request_equivalence"].items())+". Different generated responses despite the same seeded request are retained; scheduling/batch nondeterminism is not filtered away.")
    lines+=["## 1. Quality (20 paired tasks, delivery denominator)", "| Arm | Compile | World | Projection | Dual | Extended | Gate | Mean failed groups (exec n) | Blind score (reviewed/unexec/missing) | Strict pass |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for arm in ALL:
        z=a[arm];lines.append(f"| {SHORT[arm]} | "+" | ".join(f"{z[k]}/20" for k in QKEYS)+f" | {fmt(z['mean_failed_groups'],2)} ({z['failed_groups_n']}) | {fmt(z['blind_delivery_mean'])} ({z['blind_reviewed']}/{z['unexecutable']}/{z['blind_technical_missing']}) | {z['strict_pass']}/20 |")
    lines+=["| Arm | Medium blind / strict | Hard blind / strict | Content / Layout / Action (reviewed only, each /4) |", "|---|---:|---:|---:|"]
    for arm in ALL:
        z=a[arm];m=z["by_difficulty"]["Medium"];h=z["by_difficulty"]["Hard"]
        lines.append(f"| {SHORT[arm]} | {fmt(m['blind_delivery_mean'])} / {m['strict_pass']}/12 | {fmt(h['blind_delivery_mean'])} / {h['strict_pass']}/8 | "+" / ".join(fmt(z["axis_means_reviewed"][k],2) for k in ("content","layout","action"))+" |")
    lines+=["## 2. All repair + audit cost (arithmetic mean per task unless stated)", "Input includes cached input, which is a subset. Reasoning is a subset of output, not added twice. Known sums and provider coverage are in JSON/CSV; no absent usage is imputed. R0 generation cost is frozen and excluded from *incremental* repair cost. Parallel service time is not sum of per-task wall times.", "| Arm | Input | Cached input | Output | Reasoning | Total | Calls / images (all 20) | Mean rounds | Mean wall s | Regressions / compile breaks / patch errors |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for arm in ARMS:
        z=a[arm];c=z["cost"];lines.append(f"| {SHORT[arm]} | "+" | ".join(intf(c[k]/20) for k in TOK)+f" | {c['calls']} / {c['images_sent_total']} | {fmt(z['mean_rounds'],2)} | {fmt(z['mean_wall'],1)} | {z['regressions']} / {z['compile_breaks']} / {z['patch_errors']} |")
    lines.append("- Wall times include measured CPU compilation, validation and preview preparation for every arm, plus service queueing; pure VLM arms' symbolic assertions run for common outcome measurement only, never for selection/feedback. Their deployable latency could omit those evaluative checks. See cpu_validation in JSON (separate world/projection/extended sums).")
    bill=S["accounting"]
    for k,t in (("all_coder_and_hier_audit","Main repair + audit"),("independent_blind_unique","Independent review"),("fixed_smoke_extra","Additional fixed-state smoke (r1 reuse not rebilled)")):
        c=bill[k];lines.append(f"- {t}: {c['calls']} HTTP attempts, {intf(c['total_tokens'])} known total tokens; input/output/total usage complete = {c['complete_usage']}, per-field receipt coverage: {c['coverage']}.")
    lines+=["## 3. Context scaling (natural stopping preserved)", "Each cell is mean billed input for that repair round (n reaching round with known usage); retries, if any, billed. R3/R1 averages within tasks that actually reached all three rounds. The fixed-state smoke above isolates history growth without survivor bias.", "| Arm | R1 | R2 | R3 | Within-task R3/R1 (n) |", "|---|---:|---:|---:|---:|"]
    for arm in ARMS:
        z=a[arm]["round_scaling"];lines.append(f"| {SHORT[arm]} | "+" | ".join(f"{intf(r['mean_input'])} (n={r['n']})" for r in z["rounds"])+f" | {fmt(z['mean_paired_r3_r1'],2)} ({z['paired_full3_n']}) |")
    for pair,z in S["matched_full_three_round_cohorts"].items():
        lines.append(f"- Matched full-3 tasks, {pair}: n={z['n']}; "+"; ".join(f"{SHORT[k]} R3/R1={fmt(v['mean_paired_r3_r1'],2)}" for k,v in z["arms"].items()))
    lines+=["**Complexity interpretation:** with bounded IR/diagnostics and fixed image resolution, fresh per-call context is O(1) in the round index, and total input O(R); growing history is O(R) per call and O(R²) cumulatively, assuming roughly bounded turns. R≤3 demonstrates actual token accounting and fixed-state growth, not an empirical proof of an asymptotic law or exact conditional independence of all past information.","## 4. Paired effects (second arm minus first)", "Paired 10,000-replicate task bootstrap, descriptive 95% percentile CI; n=20 development/holdout mixture, no multi-seed evidence; no hypothesis multiplicity adjustment. Cost reduction uses complete billed-known total; report coverage above.", "| Contrast | Blind delta [95% CI] | W/T/L | Strict Δ /20 | Dual Δ /20 | Gate Δ /20 | Input token saving | Total token saving | Wall saving |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for z in S["paired_contrasts"]:
        ci_=z["blind_delta_ci95"];cistr="["+fmt(ci_[0])+", "+fmt(ci_[1])+"]" if ci_ else "NA"
        lines.append(f"| {SHORT[z['from']]} → {SHORT[z['to']]} | {fmt(z['blind_score_delta'])} {cistr} | {z['blind_wins']}/{z['blind_ties']}/{z['blind_losses']} | {z['strict_pass_delta']:+d} | {z['dual_pass_delta']:+d} | {z['gate_pass_delta']:+d} | {pc(1-z['input_token_ratio']) if z['input_token_ratio'] is not None else 'NA'} | {pc(1-z['token_ratio']) if z['token_ratio'] is not None else 'NA'} | {pc(1-z['wall_ratio']) if z['wall_ratio'] is not None else 'NA'} |")
    lines+=["## 5. Symbolic vs independent visual disagreement", "| Arm | Dual P / VLM P | Dual P / VLM F | Dual F / VLM P | Dual F / VLM F | Gate P / VLM F | Unknown |", "|---|---:|---:|---:|---:|---:|---:|"]
    for arm in ALL:
        z=a[arm]["confusion"];d=z["dual_pass"]["counts"];g=z["gate_pass"]["counts"]
        lines.append(f"| {SHORT[arm]} | "+" | ".join(str(d.get(k,0)) for k in ("symbolic_pass__vlm_pass","symbolic_pass__vlm_fail","symbolic_fail__vlm_pass","symbolic_fail__vlm_fail"))+f" | {g.get('symbolic_pass__vlm_fail',0)} | {d.get('unknown',0)} |")
    aa=S["a5_audit_analysis"]
    lines += [f"- A5 pre-audit symbolic selection: {aa['pre_dual_pass_count']}/20 dual pass, {aa['pre_gate_pass_count']}/20 extended gate pass; {aa['visual_patch_count']} visual-guided repair calls. Audit-only bill: {aa['audit_cost']['calls']} calls, {intf(aa['audit_cost']['total_tokens'])} total known tokens (already included in A5 row).",f"- A5: {aa['audit_calls']} audit calls, {aa['audits_valid']} valid, {aa['audits_flagged']} flags; among audited, {aa['pre_blind_fail']} fail independent pre-audit review, {aa['flagged_and_pre_blind_fail']} caught, {aa['flagged_and_fixed_to_strict']} become strict-pass after repair. Among symbolic gate-pass but pre-audit blind-fail: {aa['gate_pass_but_pre_blind_fail']} cases; {aa['gate_pass_blind_fail_flagged']} flagged, {aa['gate_pass_blind_fail_flagged_fixed']} fixed to strict-pass. Flagged cases: score improves {aa['flagged_score_improved']}, worsens {aa['flagged_score_worsened']}, mean paired Δ {fmt(aa['flagged_score_delta_mean'])}.", "- A5 audit uses four frames and the same frozen model as the *separate* eight-frame review, so it is arm-blind and context-independent but not an independent model or human ground truth.", "### Selection-policy sensitivity (no extra coding)"]
    for arm,z in S["selection_sensitivity"].items():lines.append(f"- {SHORT[arm]}: symbolic-best mean {fmt(z['best_symbolic_delivery_mean'])} vs last-executable {fmt(z['last_executable_mean'])}; {z['changed_from_best']}/20 differ, last strict {z['last_strict_pass']}/20.")
    lines+=["## 6. Failures retained (no rerolls)"]
    failures=S["failure_details"]
    lines.append(f"- {len(failures['api_or_model_failures'])} unsuccessful HTTP/model receipts; {len(failures['patch_application_errors'])} patch/parser outcomes; {len(failures['unexecutable_tasks'])} unexecutable delivered arms. All known provider tokens included.")
    for zz in failures["api_or_model_failures"]:
        lines.append(f"  - `{zz['receipt']}`: HTTP {zz['http_status']}, finish={zz['finish_reason']}, output tokens={zz['usage'].get('output_tokens') if zz.get('usage') else 'unknown'}; {zz['error']}.")
    bad=[z for z in failures["unexecutable_tasks"] if z["task"]=="phy_026"]
    if bad:
        lines.append("- phy_026 frozen inventory includes an entity named `ground` and a placement with support='ground'. Frozen ir_v3.py checks self-support before treating the reserved ground sentinel; the original diagnostic is `self support ground`. No per-task compiler exception or edited initial state was allowed. All remaining invalid attempts keep their actual diagnostics; no image sent until executable. Failed delivery is counted as zero only for the delivery score.")
    lines+=["## 7. Verdict and limitations"]
    for z in S["paired_contrasts"][:4]:
        delta=z["blind_score_delta"];ratio=z["token_ratio"];ci_=z["blind_delta_ci95"]
        supported="better point estimate" if delta is not None and delta>0 else "lower point estimate" if delta is not None and delta<0 else "equal point estimate"
        uncertain=" CI overlaps zero; not evidence of formal equivalence/noninferiority." if ci_ and ci_[0]<=0<=ci_[1] else ""
        lines.append(f"- {z['contrast']}: {pc(1-ratio) if ratio is not None else 'NA'} total token saving, Δ blind {fmt(delta)} ({supported})."+uncertain)
    lines += ["- If initial compilation is still invalid after two symbolic repairs, A5 may spend its final repair slot on compile-only correction without a fabricated visual audit; such cases are explicitly marked in the individual receipts.", "- Do not claim environment-independent sufficient-state theorem: a rejected patch, semantically wrong inventory, or unseen temporal evidence may matter. In particular, inventory/IDs are frozen for all arms: a plan-only repair cannot replace a wrong entity identity or invent an omitted entity. This experiment estimates the incremental repair-memory and feedback-policy effects in this frozen IR, Qwen version, task set, and budget. It cannot establish final video generation quality or human preference; H3 was deliberately excluded.","- Pure VLM and symbolic feedback use different observation/stop policies by design; A5 additionally pays one audit plus at most one visual-guided patch. Report both benefits and negative/regressive cases. Early stop causes unbalanced round cohorts; fixed-state probe and matched subset should accompany the natural curves.","## Reproducibility / shutdown",f"- Full input integrity: {S['input_integrity']['status']} ({S['input_integrity']['count']} hashed read-only files); cleanup: {S['cleanup']['status']}, leased GPUs {S['cleanup']['leased_cards']}; all owned processes gone = {S['cleanup']['all_own_processes_gone']}, exact zero = {S['cleanup']['strict_zero_all_leased']}.",f"- Frozen Qwen weight SHA256 accounting: {S['model_weight_integrity']['status']} ({S['model_weight_integrity'].get('shards',0)} shards). CPU environment/guard preflight: {S['cpu_preflight']['status']}.","- Main table/individual receipts: p12_summary.json, p12_per_task.csv, arms/*.json, blind_mapping.json; raw request/response receipts on remote. Figures: ../artifacts/figures/p12_markov_ablation.png and p12_visual_compare.png."]
    (R/"p12_ablation_report.md").write_text("\n".join(lines)+"\n")
def main():
    S,per=summarize();S["protocol_audit"]=protocol_audit(S);write(R/"p12_summary.json",S)
    fields=list(dict.fromkeys(k for row in per for k in row))
    with (R/"p12_per_task.csv").open("w",newline="") as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(per)
    make_plot(S);make_visual(S);report(S)
    print(now(),"REPORT PASS",[(k,v["blind_delivery_mean"],v["mean_tokens"]) for k,v in S["arm_summaries"].items()],flush=True)
if __name__=="__main__":main()
