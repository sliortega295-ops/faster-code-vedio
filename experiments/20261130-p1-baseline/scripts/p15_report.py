from p15_common import *
from gpu_supervisor import snapshot,ours
from datetime import datetime
import socket,sys,statistics
AXES={"official_structure":"Structure","prompt_anchored_structure":"prompt_anchored_structure","style":"Style","quality":"Quality"}
def maybe(p,d=None):return read(p) if p.exists() else d
def secs(v):return None if v is None else float(v)
def audit_repo(proto):
    res={}
    for name,old in proto["source_repos"].items():
        p=D/"repos"/name;env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"}
        h=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True,env=env).strip()
        status=subprocess.check_output(["git","-C",str(p),"status","--porcelain","--untracked-files=all"],text=True,env=env).strip()
        res[name]={"commit":h,"clean":not status,"same_commit":h==old,"status_porcelain":status}
    return res
def scores_from_axes(axes):
    vals={k:axes.get(a,{}).get("score") for k,a in AXES.items()}
    official=[vals[z] for z in ("official_structure","style","quality")]
    vals["overall"]=round(sum(official)/3,2) if all(v is not None for v in official) else None
    review=[k for k,a in AXES.items() if axes.get(a,{}).get("judgment",{}).get("needs_review")]
    severe={}
    for k,a in AXES.items():
        c=axes.get(a,{}).get("judgment",{}).get("checks",{})
        severe[k]=any(v.get("severity") in ("major","critical") for v in c.values())
    return vals,review,severe
def row_from_run(r,axes,origin):
    w=r.get("worker",{});s,review,severe=scores_from_axes(axes)
    if r["type"]=="h3":
        method="H3 20-step";steps=20;keep=r["keep"]
    elif r["type"]=="turbo8":
        method="H3 Turbo 8-step v1.1";steps=8;keep=r["keep"]
    else:
        method="EdenLive 5B (4-step/chunk)";steps=4;keep=None
    t=r.get("timing",{}).get("to_video_output_seconds",w.get("to_video_output_seconds",w.get("generate_wall_seconds")))
    nc=r.get("gpu_count",w.get("gpu_count"));pwall=r.get("process_wall_seconds")
    mem=r.get("peak_vram_mib_max_card");sum_mem=r.get("peak_vram_mib_simultaneous_sum")
    return {"job":r["id"],"case":r["case"],"method":method,"family":r["type"],"nfe_or_steps":steps,"keep":keep,
            "origin":origin,"status":r.get("status","NOT_RUN"),"gpu_count":nc,"physical_gpus":r.get("gpu_ids",[]),
            "model_load_seconds":w.get("model_load_seconds"),"base_component_load_seconds":w.get("base_component_load_seconds"),
            "lora_attach_seconds":w.get("lora_attach_seconds"),"to_video_seconds":t,"full_call_seconds":w.get("generate_wall_seconds"),
            "process_wall_seconds":pwall,"gpu_seconds_process":nc*pwall if nc and pwall is not None else None,
            "gpu_seconds_to_video":nc*t if nc and t is not None else None,
            "denoise_seconds_host_sum":sum(x["seconds_host_wall"] for x in w.get("phase_calls",[]) if x["phase"]=="predict") if w.get("phase_calls") else None,
            "peak_single_card_gib":mem/1024 if mem is not None else None,"peak_concurrent_sum_gib":sum_mem/1024 if sum_mem is not None else None,
            "video":w.get("video"),"scores":s,"review_axes":review,"severe_criteria_present":severe,
            "judgment_refs":{k:{"status":v.get("status"),"response_path":v.get("response_path"),"request_path":v.get("request_path"),
                "confidence":v.get("judgment",{}).get("confidence"),"flags":v.get("judgment",{}).get("consistency_flags",[])} for k,v in axes.items()}}
def new_axes(j):
    p=X/"artifacts/evaluation"/j["id"]
    return {a:maybe(p/f"{a}.judgment.json",{"status":"NOT_RUN"}) for a in AXES.values()}
def pair(rows,proto):
    lookup={(r["case"],r["family"],r["keep"]):r for r in rows}
    deltas=[];failures=[];uncertainty=[]
    limits=proto["decision_rule"]["max_allowed_controlled_loss"]
    for c in CASES:
        for bkeep,tkeep in ((0,0),(5,2)):
            b=lookup[(c,"h3",bkeep)];t=lookup[(c,"turbo8",tkeep)]
            vals={k:round(t["scores"][k]-b["scores"][k],2) if t["scores"][k] is not None and b["scores"][k] is not None else None for k in b["scores"]}
            d={"case":c,"pair":f"20-keep{bkeep} vs 8-keep{tkeep}","base":b["job"],"turbo":t["job"],"score_delta_turbo_minus_base":vals,
               "to_video_speedup":b["to_video_seconds"]/t["to_video_seconds"] if b["to_video_seconds"] and t["to_video_seconds"] else None,
               "process_gpu_seconds_reduction_pct":100*(1-t["gpu_seconds_process"]/b["gpu_seconds_process"]) if b["gpu_seconds_process"] and t["gpu_seconds_process"] else None,
               "review_axes":sorted(set(b["review_axes"]+t["review_axes"])),"guard_failures":[]}
            if all(v is not None for v in vals.values()):
                if tkeep==2:
                    for k,limit in limits.items():
                        if vals[k]<-limit:
                            d["guard_failures"].append(f"{k} loss {-vals[k]:.2f} > {limit}")
                        elif k in d["review_axes"] and vals[k]+limit<=2:
                            uncertainty.append(f"{c} controlled {k} review near loss threshold")
                    relevant=("official_structure","prompt_anchored_structure","quality")
                else:
                    if vals["prompt_anchored_structure"]<-10:d["guard_failures"].append(f"pure anchored loss {-vals['prompt_anchored_structure']:.2f} > 10")
                    elif "prompt_anchored_structure" in d["review_axes"] and vals["prompt_anchored_structure"]+10<=2:
                        uncertainty.append(f"{c} keep0 anchored review near threshold")
                    relevant=("official_structure","prompt_anchored_structure","quality")
                for k in relevant:
                    if t["severe_criteria_present"][k] and not b["severe_criteria_present"][k]:
                        d["guard_failures"].append(f"new major/critical criterion in {k}")
            failures.extend(f"{c} / {d['pair']}: {v}" for v in d["guard_failures"])
            deltas.append(d)
    base=[r for r in rows if r["family"]=="h3"];turbo=[r for r in rows if r["family"]=="turbo8"]
    def sum_or_none(rs,k):return sum(r[k] for r in rs) if all(r[k] is not None for r in rs) else None
    base_gpu=sum_or_none(base,"gpu_seconds_process");turbo_gpu=sum_or_none(turbo,"gpu_seconds_process")
    reduction=100*(1-turbo_gpu/base_gpu) if base_gpu and turbo_gpu is not None else None
    if reduction is not None and reduction<20:failures.append(f"process GPU-second saving {reduction:.2f}% < 20%")
    complete=all(r["status"]=="PASS" and all(v is not None for v in r["scores"].values()) for r in turbo)
    decision="PENDING"
    if complete:decision="RETURN_20_STEP" if failures or uncertainty else "LOCK_8_STEP"
    return deltas,{"recommendation":decision,"complete":complete,"guard_failures":failures,"review_boundary_uncertainty":uncertainty,
        "base_20_process_gpu_seconds":base_gpu,"turbo_8_process_gpu_seconds":turbo_gpu,"process_gpu_seconds_reduction_pct":reduction,
        "base_20_mean_to_video_seconds":statistics.mean(r["to_video_seconds"] for r in base) if all(r["to_video_seconds"] is not None for r in base) else None,
        "turbo_8_mean_to_video_seconds":statistics.mean(r["to_video_seconds"] for r in turbo) if all(r["to_video_seconds"] is not None for r in turbo) else None}
def main():
    final="--final" in sys.argv
    proto=read(C15/"protocol.json");p1=read(X/"reports/p1_summary.json")
    p1_hash_ok=sha(X/"reports/p1_summary.json")==proto["p1_summary_sha256"]
    same_inputs=sha(X/"configs/case_inputs.json")==proto["p1_case_inputs_sha256"]
    eval_script_same=sha(X/"scripts/eval_local.py")==p1["script_hashes"]["scripts/eval_local.py"]
    p1map={r["job"]:r["axes"] for r in p1["evaluation"]["score_rows"]}
    rows=[row_from_run(r,p1map[r["id"]],"P1 frozen") for r in p1["runs"]]
    new=[];eval_axes={}
    for j in jobs15():
        r=maybe(R15/(j["id"]+".json"),{**j,"status":"NOT_RUN"});new.append(r);a=new_axes(j);eval_axes[j["id"]]=a
        rows.append(row_from_run(r,a,"P1.5 fresh"))
    sortkey={"h3":0,"turbo8":1,"edenlive":2}
    rows=sorted(rows,key=lambda r:(list(CASES).index(r["case"]),0 if r["keep"]==0 else 1 if r["keep"] is not None else 2,sortkey[r["family"]]))
    deltas,decision=pair(rows,proto)
    gains=[]
    for case in CASES:
        for fam,keep in (("h3",5),("turbo8",2)):
            pure=next(r for r in rows if r["case"]==case and r["family"]==fam and r["keep"]==0)
            ctrl=next(r for r in rows if r["case"]==case and r["family"]==fam and r["keep"]==keep)
            g={k:round(ctrl["scores"][k]-pure["scores"][k],2) if ctrl["scores"][k] is not None and pure["scores"][k] is not None else None for k in pure["scores"]}
            gains.append({"case":case,"method":ctrl["method"],"contrast":f"keep{keep} minus keep0","score_gains":g})
    controller=maybe(R15/"controller.json",{})
    server=maybe(R15/"qwen_server.json",{})
    servers=[read(p) for p in sorted(R15.glob("qwen_server_attempt*.json"))]
    s=snapshot();groups={r["worker_pid"] for r in new if r.get("worker_pid")}
    groups|={z["server_pid"] for z in servers if z.get("server_pid")}
    own=[]
    for p in s["compute_apps"]:
        try:cmd=Path(f"/proc/{p['pid']}/cmdline").read_bytes().replace(b"\0",b" ").decode(errors="replace")
        except OSError:cmd=""
        if any(ours(p["pid"],g) for g in groups) or (str(X) in cmd and ("p15_" in cmd or "artifacts/p1_5" in cmd)):own.append(p)
    ports=[]
    for z in servers:
        with socket.socket() as sock:
            sock.settimeout(.3);ports.append({"attempt":z["attempt"],"port":z["port"],"listening":sock.connect_ex(("127.0.0.1",z["port"]))==0})
    a1=maybe(R15/"artifact_audit.json",{"status":"NOT_RUN"});a2=maybe(R15/"evaluation_audit.json",{"status":"NOT_RUN"})
    repo=audit_repo(proto)
    counts={"turbo_runs_passed":sum(r["status"]=="PASS" for r in new),
            "turbo_eval_axes_passed":sum(v["status"]=="PASS" for a in eval_axes.values() for v in a.values()),
            "eval_axes_needing_review":sum(v.get("judgment",{}).get("needs_review",False) for a in eval_axes.values() for v in a.values())}
    launch_events=[q for q in controller.get("events",[]) if q["event"]=="turbo_launch"]
    ends=[q for q in controller.get("events",[]) if q["event"]=="generation_finished"]
    makespan=(datetime.fromisoformat(ends[-1]["at"])-datetime.fromisoformat(launch_events[0]["at"])).total_seconds() if launch_events and ends else None
    ok=(counts["turbo_runs_passed"]==4 and counts["turbo_eval_axes_passed"]==16 and a1["status"]==a2["status"]=="PASS"
       and not own and not any(v["listening"] for v in ports) and server.get("status")=="PASS" and controller.get("status")=="PASS"
       and p1_hash_ok and same_inputs and eval_script_same and all(v["clean"] and v["same_commit"] for v in repo.values()))
    if final and not ok and decision["recommendation"]=="PENDING":decision["recommendation"]="RETURN_20_STEP_UNVERIFIED_8"
    summary={"stage":"P1.5","status":"PASS" if ok else "PARTIAL" if final else "RUNNING","updated_at":now(),"final_audit":final,
        "project":str(X),"counts":counts,"protocol":{k:v for k,v in proto.items() if k!="targets"},"protocol_path":str(C15/"protocol.json"),
        "frozen_p1_summary_unchanged":p1_hash_ok,"frozen_case_inputs_unchanged":same_inputs,"same_p1_eval_script_hash":eval_script_same,
        "comparison":rows,"paired_deltas":deltas,"within_model_control_gains":gains,"decision":decision,"new_runs":new,"new_evaluation_axes":eval_axes,
        "artifact_audit":a1,"evaluation_audit":a2,"controller":controller,"generation_parallel_makespan_seconds":makespan,
        "qwen_server":server,"qwen_server_attempts":servers,"gpu_audit":{"snapshot":s,"own_remaining":own,"ports":ports},
        "source_repos":repo,"qualitative_review":maybe(R15/"qualitative_review.json")}
    js=X/"reports/p1_5_8step_vs_20step.json";write(js,summary)
    def n(v,d=2):return "—" if v is None else f"{v:.{d}f}"
    def fmt(r,k):
        v=r["scores"].get(k);return n(v)+("†" if k in r["review_axes"] else "")
    def dims(v):return f"{v['width']}×{v['height']}/{v['frames']}@{v['fps']:g}" if v else "—"
    lines=["# P1.5 — H3 Turbo 8-step v1.1 vs 原 H3 20-step vs EdenLive", "",
       f"- 状态：**{summary['status']}**；{counts['turbo_runs_passed']}/4 Turbo 视频，{counts['turbo_eval_axes_passed']}/16 本地评分轴。",f"- 更新时间 UTC：{summary['updated_at']}",
       f"- 决策：**{decision['recommendation']}**（P2 尚未启动）。","",
       "## 固定实验协议","",
       "- 同 P1 两 case、原 prompt/reference/官方 proxy（跑车使用已校验无损 padding 副本用于 H3），seed=42；H3 keep0 对 keep0，Turbo keep2 对 20-step keep5（25% NFE）。",
       "- 精确 v1.1 BF16 Ref2V LoRA (312 modules, 624 A/B 核验，rank 128, alpha 8, scale=1, effective=.0625，不 fuse)，SHA256 "+proto["checkpoint_sha256"]+"；不测 H3 4-step。",
       "- 复用原 CVM 调用与 Euler 代码，仅进程内将 NFE 改 8（9 sigma 点）并挂 LoRA。视频/音频 shift=12/3，沿用 P1 960×544、124 frames、24FPS 与 reference resize。768p LoRA 本次在 P1 固定 544p 负载上测试。v1.1 发布只将 shift6 建议用于 FL2V；Ref2V 用此前 Ref2V 8-step 的 12/3 及当前 CVM 默认。",
       "- 来源：[v1.1发布](https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/57)、[Ref2V 8-step设置](https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/51)、[权重](https://huggingface.co/lightx2v/Minimax-h3-Turbo/blob/main/minimax_h3_ref2v_turbo_8step_v1.1_768p_bf16.safetensors)、[官方 Diffusers LoRA 装载](https://github.com/ModelTC/Minimax-H3-Turbo/blob/main/inference_minimax_h3.py)。",
       "- 全部 Turbo 独立单卡进程，动态填满空闲卡；Qwen 单卡常驻并发4个请求，P1 的 6 个视频/24 分数直接引用，不重复评分。同一 P1 eval_local payload/权重/评分规则 hash 校验。",
       "- 耗时：到视频 = 完整调用减实测 H3.close；完整调用包含清理，进程时间还含启动/退出。P1 H3 双卡，P1.5 单卡并发，不能把速度变化完全归因于 NFE。峰值 VRAM 是采样的物理卡 GiB（单卡最大/同时总和）。","",
       "## 1. 三种模型并排对照（工程耗时/显存）","",
       "| Case | 方法 | Keep | GPU | 加载(s) | 到视频(s) | 完整(s) | 进程(s) | Max/总 GiB | 分辨率/帧/FPS |",
       "|---|---|---:|---|---:|---:|---:|---:|---|---|"]
    for r in rows:
        lines.append(f"| {r['case']} | {r['method']} | {r['keep'] if r['keep'] is not None else '—'} | {r['gpu_count'] or '—'} {r['physical_gpus']} | {n(r['model_load_seconds'])} | {n(r['to_video_seconds'])} | {n(r['full_call_seconds'])} | {n(r['process_wall_seconds'])} | {n(r['peak_single_card_gib'])}/{n(r['peak_concurrent_sum_gib'])} | {dims(r['video'])} |")
    lines+=["",f"Turbo 并发生成阶段 makespan（含资源释放）：{n(makespan)} 秒；完整 P1.5 含评测 controller 墙钟：{n(controller.get('wall_seconds'))} 秒。",
        f"20-step mean 到视频 {n(decision['base_20_mean_to_video_seconds'])} s；Turbo mean {n(decision['turbo_8_mean_to_video_seconds'])} s。分配过程 GPU-s 20-step {n(decision['base_20_process_gpu_seconds'])} →8-step {n(decision['turbo_8_process_gpu_seconds'])}，减少 {n(decision['process_gpu_seconds_reduction_pct'])}%。","",
        "## 2. 同一评测协议分数","",
        "| Case | 方法 | Keep | 官方 Structure | Prompt-anchored | Style | Quality | Overall |","|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:lines.append(f"| {r['case']} | {r['method']} | {r['keep'] if r['keep'] is not None else '—'} | {fmt(r,'official_structure')} | {fmt(r,'prompt_anchored_structure')} | {fmt(r,'style')} | {fmt(r,'quality')} | {fmt(r,'overall')} |")
    lines+=["","Overall = 三官方轴分数平均，prompt-only 单列；† 是 rubric needs_review，不改原始分；非独立人类 GT。","",
        "## 3. 逐配对 8-step − 20-step 差值","",
        "| Case | 配对 | 官方 Structure Δ | Prompt Δ | Style Δ | Quality Δ | Overall Δ | 到视频比 20/8 | GPU-s 节省 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for d in deltas:
        v=d["score_delta_turbo_minus_base"]
        lines.append(f"| {d['case']} | {d['pair']} | {n(v['official_structure'])} | {n(v['prompt_anchored_structure'])} | {n(v['style'])} | {n(v['quality'])} | {n(v['overall'])} | {n(d['to_video_speedup'])} | {n(d['process_gpu_seconds_reduction_pct'])}% |")
    lines+= ["","### E1 相关：同模型 controlled − pure 响应","","| Case | 方法 | 对照 | Official Structure Δ | Prompt Δ | Style Δ | Quality Δ | Overall Δ |","|---|---|---|---:|---:|---:|---:|---:|"]
    for g in gains:
        v=g["score_gains"];lines.append(f"| {g['case']} | {g['method']} | {g['contrast']} | {n(v['official_structure'])} | {n(v['prompt_anchored_structure'])} | {n(v['style'])} | {n(v['quality'])} | {n(v['overall'])} |")
    lines+=["","## 4. 决策规则和结论","",
        "执行前冻结的工程门槛：两 controlled 配对各自的官方 Structure / prompt-only / Overall 下降不超过5分、Quality 下降不超过10分；pure keep0 的 prompt-only 下降≤10；两组均不得新触发 Structure/Quality 中心 major/critical；分配过程 GPU-s 总体节省≥20%。若复核标志会影响门槛，保守返回20。此规则是 P2 操作点选择，不是统计检验。",
        f"- **推荐 {decision['recommendation']}**。"]
    for why in decision["guard_failures"]:lines.append("- 未通过："+why)
    for why in decision["review_boundary_uncertainty"]:lines.append("- 复核边界："+why)
    if decision["recommendation"]=="LOCK_8_STEP":lines.append("- 两个 controlled 和 pure 门槛均通过，且 GPU-s 节省满足；建议仅对当前 P2 probe 锁定 8，后续扩大样本。")
    if decision["recommendation"].startswith("RETURN_20"):lines.append("- P2 使用已验证 20-step keep5（keep0 为 pure 对照），不因单次加速牺牲结构与质量；8-step 保留为已测替代点。")
    if summary["qualitative_review"]:lines.append("- 另有五帧对比拼图与目视描述，非人工分数：reports/p1_5_runs/qualitative_review.json。")
    lines+=["- P1.5 仅两个配对 case、seed42；不能声称总体结论。keep0 的官方实现仍预处理 proxy/full condition。","","## 5. 证据与输出",""]
    for r in rows:
        if r["video"]:lines.append(f"- {r['job']}: {r['video']['path']}")
    lines+=["",f"- P1 report/hash 未改：{p1_hash_ok}；输入 hash 未改：{same_inputs}；评测脚本同一 SHA：{eval_script_same}。",
            f"- 上游三 repo clean 且 commit 不变：{all(v['clean'] and v['same_commit'] for v in repo.values())}；新产物复核 {a1['status']}，16轴请求重建/分数重算 {a2['status']}。",
            f"- Qwen 服务原始回执 {server.get('status','NOT_RUN')}；P1.5 GPU 进程残留 {len(own)}，端口检查 {ports}。",
            f"- JSON: {js}；P2 未启动，等待用户确认。",""]
    (X/"reports/p1_5_8step_vs_20step.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"status":summary["status"],"counts":counts,"decision":decision["recommendation"],"own_gpu_processes":own,"guard_failures":decision["guard_failures"]},ensure_ascii=False),flush=True)
if __name__=="__main__":main()

