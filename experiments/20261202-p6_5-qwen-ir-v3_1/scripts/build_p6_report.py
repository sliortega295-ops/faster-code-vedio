"""Current/terminal report. Missing jobs are never promoted to success."""
from common import *
import statistics,collections,io
def maybe(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def mean(v):
    a=[float(x) for x in v if isinstance(x,(int,float)) and not isinstance(x,bool)]
    return statistics.mean(a) if a else None
def fmt(x,n=3):return "—" if x is None else f"{x:.{n}f}"
def token_info(r):
    c=r.get("model_cost",{})
    if "known_sums" in c:z=c["known_sums"];calls=c.get("calls");cov=c.get("coverage",{})
    else:
        t=c.get("tokens",{});z={k:t.get(k+"_known_sum",t.get(k)) for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")}
        calls=c.get("attempted_model_calls");cov={k:t.get(k+"_known_turns") for k in z}
    total=(z.get("input_tokens") or 0)+(z.get("output_tokens") or 0) if any(z.get(k) is not None for k in ("input_tokens","output_tokens")) else None
    return {"known_sums":z,"coding_tokens":total,"calls":calls,"coverage":cov}
def initial(r):return bool(r.get("initial_compile_ok",bool(r.get("attempts") and r["attempts"][0].get("compile_ok"))))
def normalized(r):
    a=r.get("arm");d=r.get("dual_ruler") or {};ti=token_info(r)
    return {"id":r["id"],"pilot":r.get("pilot"),"arm":a,"difficulty":r.get("difficulty"),"status":r.get("status","NOT_RUN"),"initial_compile_ok":initial(r),"initial_compile_after_inventory_repair":r.get("initial_compile_after_inventory_repair",initial(r)),"inventory_repair_calls":r.get("inventory_repair_calls"),"any_unassisted_initial_compile":r.get("any_unassisted_initial_compile"),"final_executable":r.get("status")=="PASS","original_dual_pass":d.get("both_pass"),"accepted":r.get("accepted"),"world_pass":d.get("world_pass"),"projection_pass":d.get("projection_pass"),"extended_pass":d.get("extended_pass"),"selected_sample":r.get("selected_sample"),"selected_round":r.get("selected_round"),"repair_rounds":r.get("repair_calls",r.get("repair_rounds")),"coding_wall_seconds":r.get("coding_wall_seconds"),"proxy":r.get("proxy"),"preview":r.get("preview"),"error":r.get("error"),**ti}
def phase2(m):
    p5=maybe(D/"experiments/20261201-p5-video-first-holdout/reports/p5_summary.json");pids={r["id"] for r in m["rows"] if r["source_stage"]=="P5"}
    rows=[]
    for r in p5.get("rows",[]):
        if r["pilot"] not in pids or r["method"] not in ("pure","direct"):continue
        cal=maybe(X/"reports/objective_calibrated"/(r["id"]+".json"))
        rows.append({"id":r["id"],"pilot":r["pilot"],"difficulty":r["difficulty"],"method":"pure" if r["method"]=="pure" else "v2_"+r["backbone"],"generation_status":r["generation_status"],"original_score":r.get("primary_score"),"strict_pass":r.get("strict_pass"),"vlm_score":r.get("vlm_score"),"calibrated_score":cal.get("result",{}).get("score"),"calibrated_pass":cal.get("result",{}).get("strict_pass"),"h3_seconds":r.get("h3_seconds"),"h3_service_seconds":r.get("h3_service_seconds"),"coding_seconds":r.get("coding_seconds"),"video":r.get("video"),"coding_tokens":r.get("coding_tokens_known",r.get("coding_tokens")),"style_score":maybe(X/"reports/style_eval"/(r["id"]+".json")).get("result",{}).get("score"),"source":"sealed P5" if not any(z["generation_status"]=="PENDING" for z in p5.get("rows",[])) else "P5 provisional"})
    for j in maybe_list(X/"configs/render_jobs.json"):
        r=maybe(j["receipt"]);v=maybe(X/"reports/evaluation"/(j["id"]+".json"));o=maybe(X/"reports/objective"/(j["id"]+".json"));cal=maybe(X/"reports/objective_calibrated"/(j["id"]+".json"));st=maybe(X/"reports/style_eval"/(j["id"]+".json"))
        vr=v.get("result",{});ob=o.get("result",{});cr=cal.get("result",{})
        z=ob if j["difficulty"]=="Medium" else vr
        c=maybe(j["coding_receipt"]);w=r.get("worker",{})
        wr=maybe(X/"reports/workers"/(str(w.get("worker_id"))+".json"))
        worker_jobs=sum(len(b.get("jobs",[])) for b in wr.get("batches",[]))
        h3s=w.get("service_seconds");load=w.get("worker_model_load_seconds")
        amortized=(float(load)/worker_jobs if isinstance(load,(float,int)) and worker_jobs else None)
        total_h3=h3s+amortized if isinstance(h3s,(float,int)) and amortized is not None else None
        rows.append({"id":j["id"],"pilot":j["pilot"],"difficulty":j["difficulty"],"method":j["method"],"generation_status":r.get("status","PENDING"),"original_score":z.get("score"),"strict_pass":z.get("strict_pass",z.get("pass")),"vlm_score":vr.get("score"),"calibrated_score":cr.get("score"),"calibrated_pass":cr.get("strict_pass"),"style_score":st.get("result",{}).get("score"),"h3_seconds":total_h3,"h3_service_seconds":h3s,"h3_amortized_load_seconds":amortized,"coding_seconds":c.get("coding_wall_seconds"),"coding_tokens":token_info(c)["coding_tokens"],"video":w.get("video"),"reference_policy":w.get("reference_policy"),"source":"P6.5"})
    return rows
def maybe_list(p):
    try:return read(p)
    except (OSError,ValueError):return []
def make_figures(m,records,p2):
    from PIL import Image,ImageDraw
    d=X/"artifacts/figures";d.mkdir(parents=True,exist_ok=True)
    cpu=maybe(X/"reports/cpu_runtime_tests.json")
    if cpu.get("tests"):
        cases=cpu["tests"];w=640;h=432;im=Image.new("RGB",(w*2,h*((len(cases)+1)//2)),"#ffffff");dr=ImageDraw.Draw(im)
        for k,q in enumerate(cases):
            x=(k%2)*w;y=(k//2)*h;f=X/"artifacts/cpu_checks"/q["fixture"]/"preview.png"
            dr.text((x+8,y+8),q["fixture"]+"  expected="+str(q["expected_gate"])+" actual="+str(q["gate_pass"]),fill="black")
            if f.exists():a=Image.open(f).convert("RGB");a.thumbnail((w-12,h-36));im.paste(a,(x+6,y+32))
        im.save(d/"cpu_synthetic_examples.png")
    selected=[r["pilot"] for r in m["style_cases"]]+["vg_sample_0166"]
    arms=m["protocol"]["arms"];R={(r["pilot"],r["arm"]):r for r in records}
    # Include missing cells explicitly, never choose visually best outputs.
    if any(R.get((p,a),{}).get("proxy") for p in selected for a in arms):
        w,h=240,162;im=Image.new("RGB",(w*len(arms),h*(len(selected)+1)),"white");dr=ImageDraw.Draw(im)
        for i,a in enumerate(arms):dr.text((i*w+7,8),a,fill="black")
        for k,p in enumerate(selected):
            for i,a in enumerate(arms):
                x=i*w;y=(k+1)*h;r=R.get((p,a),{});dr.text((x+5,y+2),p+" "+r.get("status","NOT_RUN"),fill="black")
                v=r.get("proxy")
                if v:
                    try:
                        raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","1","-i",v["path"],"-vf","select=eq(n\\,62)","-frames:v","1","-f","image2pipe","-vcodec","png","-"])
                        img=Image.open(io.BytesIO(raw)).convert("RGB");img.thumbnail((w-6,h-26));im.paste(img,(x+3,y+22))
                    except Exception:dr.text((x+6,y+35),"preview unavailable",fill="black")
        im.save(d/"phase1_proxy_comparison.png")
    style=[p for p in selected if any(r["pilot"]==p and r["method"]=="v3_style" and r.get("video") for r in p2)]
    if style:
        w,h=360,234;im=Image.new("RGB",(w*4,h*(len(style)+1)),"white");dr=ImageDraw.Draw(im)
        for i,a in enumerate(("Pure H3 (frozen)","v3.1 no style","v3.1 + style","style mosaic")):dr.text((i*w+8,8),a,fill="black")
        for k,p in enumerate(style):
            y=(k+1)*h
            for i,a in enumerate(("pure","v3","v3_style")):
                r=next((q for q in p2 if q["pilot"]==p and q["method"]==a),{})
                if r.get("video"):
                    v=r["video"];raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","1","-i",v["path"],"-vf","select=eq(n\\,62)","-frames:v","1","-f","image2pipe","-vcodec","png","-"]);f=Image.open(io.BytesIO(raw)).convert("RGB");f.thumbnail((w-6,h-30));im.paste(f,(i*w+3,y+24));dr.text((i*w+6,y+2),p+" "+fmt(r.get("style_score")),fill="black")
            f=X/"artifacts/style_ref"/p/"style_only.png"
            if f.exists():a=Image.open(f);a.thumbnail((w-6,h-30));im.paste(a,(3*w+3,y+24))
        im.save(d/"phase2_style_comparison.png")
    return [str(p) for p in sorted(d.glob("*.png"))]
def build(figures=False):
    m=maybe(X/"configs/p6_manifest.json")
    if not m:return None
    records=[];groups=[]
    for a in m["protocol"]["arms"]+m["protocol"].get("supplemental_arms",[]):
        for q in m["rows"]:
            f=X/"reports/coding"/f"p6__{a}__{q['id']}.json"
            if f.exists():records.append(normalized(read(f)))
    for a in m["protocol"]["arms"]:
        r=[x for x in records if x["arm"]==a];n=len(m["rows"])
        groups.append(dict(arm=a,planned=n,completed=len(r),initial_compiled=sum(x["initial_compile_ok"] for x in r),final_executable=sum(x["final_executable"] for x in r),
            after_inventory_repair_compiled=sum(x["initial_compile_after_inventory_repair"] for x in r),inventory_repair_calls=sum(x["inventory_repair_calls"] or 0 for x in r),original_dual_pass=sum(x["original_dual_pass"] is True for x in r) if a!="raw_one_shot" else None,extended_pass=sum(x["extended_pass"] is True for x in r) if a.startswith("v3") else None,gate_accepted=sum(x["accepted"] is True and x["final_executable"] for x in r) if a!="raw_one_shot" else None,
            known_mean_coding_tokens=mean([x["coding_tokens"] for x in r]),known_mean_coding_wall_seconds=mean([x["coding_wall_seconds"] for x in r]),cost_coverage=sum(x["coding_tokens"] is not None for x in r)))
    p2=phase2(m)
    from route_only import derive
    route=derive(p2) if (X/"configs/route_gate_manifest.json").exists() else {}
    replay=maybe(X/"reports/offline_replay.json").get("statistics",{})
    state=maybe(X/"reports/supervisor.json");cpu=maybe(X/"reports/cpu_ready.json");gate=maybe(X/"reports/phase2_gate.json")
    reviews=[read(p) for p in (X/"reports/proxy_review").glob("*.json")]
    fig=[]
    if figures:
        try:fig=make_figures(m,records,p2)
        except Exception as e:print("figure error",str(e),flush=True)
    else:fig=[str(p) for p in (X/"artifacts/figures").glob("*.png")]
    summary={"stage":"P6.5","offline_replay":replay,"route_only":route,"supplemental_v3_0_n1":[r for r in records if r["arm"]=="v3_0_n1"],"status":state.get("status","CPU_PREPARATION"),"at":now(),"manifest_sha256":sha(X/"configs/p6_manifest.json"),"cpu_ready":cpu,"supervisor":state,"phase1_groups":groups,"phase1_rows":records,"phase2_gate":gate,"phase2_rows":p2,"proxy_reviews":reviews,"figures":fig,"notes":["Phase1 old v2 baseline reuses actual frozen receipts; v3 extended acceptance stricter than v2's original dual ruler; raw dual N/A.","B4 and N1 share first sample physically; logical billing includes full relevant model calls, output includes reasoning. v3 wall is initial parallel critical path plus one repair and render, not aggregate GPU time.","Method comparison incomplete until all planned rows terminal. No fresh holdout claim after development on these prompts."]}
    write(X/"reports/p6_5_summary.json",summary)
    lines=["# P6.5 — Qwen IR v3.1 三类工程缺陷修复","",f"状态：**{summary['status']}**，截至 {summary['at']}（UTC）。",f"冻结配置 SHA-256：`{summary['manifest_sha256']}`。","",
       "## CPU 先行验证",f"CPU readiness: {cpu.get('status','NOT_READY')}；GPU 生成仍须阶段门槛。","仅修冗余 parts、模板容错/一次 Stage1 结构修复、时序起始帧与 requirement 审计解耦；几何宏、旧双尺阈值、模型和任务保持不变。","",
       "### 原始 96 候选零 GPU 离线回放",f"- Stage1: {replay.get('old_stage1_valid','—')}/96 → {replay.get('new_stage1_valid','—')}/96。",f"- 已保存 Stage2: {replay.get('stage2_saved','—')}；实际完整编译 {replay.get('old_full_compile_on_saved','—')} → {replay.get('new_full_compile_on_saved','—')}，实际接受 {replay.get('old_accepted_on_saved','—')} → {replay.get('new_accepted_on_saved','—')}。",f"- 新挽回但不存在旧 Stage2 输出：{replay.get('missing_stage2_after_rescue','—')}，不推算完整编译率/接受率。",f"- Stage1 新失败类型：{replay.get('new_stage1_errors',{})}。仍缺实际实体 ID 的场景不能凭字符串容错通过；交由一次结构修复，未放宽 Stage2 的实体引用、世界物理、带宽或动作阈值。",f"- 原几何与旧双尺保持一致：{replay.get('unchanged_geometry_and_original_rulers','—')}；错误计数 {replay.get('old_extended_error_counts',{})} → {replay.get('new_extended_error_counts',{})}。","",
       "## Phase 1：24 题白模矩阵","| 方法 | 已完成 | 初稿编译/24 | Stage1 修后编译/24 | 最终可执行/24 | 旧双尺通过 | 扩展尺通过 | 内部最终接受 | 平均已知 Coding Token | 平均 Coding 秒 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in groups:
        lines.append(f"| {m['protocol'].get('arm_labels',{}).get(g['arm'],g['arm'])} | {g['completed']}/24 | {g['initial_compiled']}/24 | {g['after_inventory_repair_compiled']}/24 | {g['final_executable']}/24 | {g['original_dual_pass'] if g['original_dual_pass'] is not None else 'N/A'} | {g['extended_pass'] if g['extended_pass'] is not None else 'N/A'} | {g['gate_accepted'] if g['gate_accepted'] is not None else 'N/A'} | {fmt(g['known_mean_coding_tokens'],1)} | {fmt(g['known_mean_coding_wall_seconds'],1)} |")
    oldn=[x for x in records if x["arm"]=="v3_0_n1"]
    if oldn:lines+=["",f"补充同 N=1：v3.0 冻结 {len(oldn)}/24，初稿 {sum(x['initial_compile_ok'] for x in oldn)}/24，最终可执行 {sum(x['final_executable'] for x in oldn)}/24，接受 {sum(x['accepted'] is True and x['final_executable'] for x in oldn)}/24。"]
    lines+=["","初稿严格排除模型 Stage1 修复；编译器确定性容错计初稿。未运行保留缺失；v3.0 历史扩展尺含合同门槛，v3.1 扩展尺为校准口径，不冒充完全同一接受指标。Raw 双尺不适用。","v2_nocut 与 v2_nocut_2shot 使用同一冻结语义驱动，分别隔离思考硬限额和通用示例影响；v3 N1 与 B4 共享首候选，逻辑与物理账单区分。","",
      "## Phase 2 门槛与端到端",f"门槛：{gate.get('status','NOT_RUN')}（全24与P5-20子集均要求初稿编译及最终接受≥80%）。","| 难度 | 方法 | 有效原分/计划 | 原均分 | 原严格通过 | 校准有效数 | 校准均分 | 校准通过 |","|---|---|---:|---:|---:|---:|---:|---:|"]
    for tier in ("Medium","Hard"):
        for method in ("pure","v2_qwen","v2_closed","v3","v3_style"):
            r=[z for z in p2 if z["difficulty"]==tier and z["method"]==method]
            if not r:continue
            den=len(r)
            lines.append(f"| {tier} | {method} | {sum(z.get('original_score') is not None for z in r)}/{den} | {fmt(mean([z.get('original_score') for z in r]))} | {sum(z.get('strict_pass') is True for z in r)}/{den} | {sum(z.get('calibrated_score') is not None for z in r)} | {fmt(mean([z.get('calibrated_score') for z in r]))} | {sum(z.get('calibrated_pass') is True for z in r)} |")
    if any(x["method"]=="v3_style" for x in p2):
        lines+=["","### Self-Style-Ref 成对消融","| Case | Pure 主分 | v3.1 无风格主分 | v3.1 风格主分 | Pure 外观 | 无风格外观 | 有风格外观 |","|---|---:|---:|---:|---:|---:|---:|"]
        for q in m["style_cases"]:
            a=next((x for x in p2 if x["pilot"]==q["pilot"] and x["method"]=="v3"),{});b=next((x for x in p2 if x["pilot"]==q["pilot"] and x["method"]=="v3_style"),{})
            pure=next((x for x in p2 if x["pilot"]==q["pilot"] and x["method"]=="pure"),{})
            lines.append(f"| {q['pilot']} | {fmt(pure.get('original_score'))} | {fmt(a.get('original_score'))} | {fmt(b.get('original_score'))} | {fmt(pure.get('style_score'))} | {fmt(a.get('style_score'))} | {fmt(b.get('style_score'))} |")
    if route.get("groups"):
        lines+=["","### Route-only（冻结 P5 Gate，完全不注入 Failure-Diff）","反事实复用成片与真实账单，非新增运行；接收则保留 Pure，拒绝则取对应 Direct。Gate、Coding、两次 H3 暖服务成本分别计入；缺失不填零。","| 难度 | 方法 | 有效分 | 均分 | 严格通过 | 保留 Pure | 已知 Coding tokens (覆盖) | Gate tokens (覆盖) | 完整暖服务秒 (覆盖) |","|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for g in route["groups"]:
            lines.append(f"| {g['tier']} | {g['method']} | {g['valid_score_n']}/{g['n']} | {fmt(g['mean_score'])} | {g['strict_pass_n']}/{g['n']} | {g['pure_retained_n']} | {g['known_coding_tokens_sum']} ({g['coding_known_n']}/{g['n']}) | {g['known_gate_tokens_sum']} ({g['gate_tokens_known_n']}/{g['n']}) | {fmt(g['complete_service_sum'],1)} ({g['complete_service_n']}/{g['n']}) |")
    if reviews:
        lines+=["","### 固定代表题的独立白模语义检查","| Arm | 已评 | 平均语义分 |","|---|---:|---:|"]
        for a in m["protocol"]["arms"]:
            rr=[v for v in reviews if f"p6__{a}__" in v["job"] and v.get("status")=="PASS"]
            lines.append(f"| {a} | {len(rr)} | {fmt(mean([v['result']['score'] for v in rr]))} |")
    if all(g["completed"]==24 for g in groups):
        gg={g["arm"]:g for g in groups};lines+=["","### 已知 token 对照（全24计划尝试）"]
        for a in ("v3_n1","v3_best4"):
            t=gg[a]["known_mean_coding_tokens"];b=gg["v2_frozen"]["known_mean_coding_tokens"];raw=gg["raw_one_shot"]["known_mean_coding_tokens"]
            if t:lines.append(f"- {a}: v2/tokens {b/t:.2f}×；Raw/tokens {raw/t:.2f}×；220K/tokens {220000/t:.2f}×（仅用户给定外部参考量级，非同题比较）。")
    lines+=["","Self-Style-Ref：只从已冻结失败 Pure 成片构造不含全局布局的风格拼图；局部语义残留可能存在，未使用官方参考或额外图像生成。","原评测与 NMS=.5/互斥身份/晚出现检测的新口径分别保留，无效跟踪校准分为 NA。","",
        "## 证据边界","VideoRSI 45轮/220K token 是用户给定的对照目标，不是本阶段同题复现，不能直接宣称严格10×胜出。实际数据以账单为准。","P6 前任必须 144/144 自然退出且清理完成；只接受 nvidia-smi 0占用、0利用率且无计算进程，永久排除 GPU 6；外来占用出现即仅让出自身作业。",""]
    if fig:lines+=["## 可视化",*[f"- {p}" for p in fig]]
    p=X/"reports/p6_5_report.md";tmp=p.with_suffix(".partial.md");tmp.write_text("\n".join(lines)+"\n");tmp.replace(p)
    return summary
if __name__=="__main__":
    import sys
    build("--figures" in sys.argv)
