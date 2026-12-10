from common import *
from gpu_supervisor import jobs,snapshot
import statistics,sys,importlib.metadata as metadata,socket
from collections import Counter
from datetime import datetime as dt

def run_cmd(args):
    return subprocess.check_output(args,text=True,env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"}).strip()
def source_status():
    r={}
    for repo in ("CodeVideoModel","EdenLive","MiniMax-H3"):
        path=D/"repos"/repo
        r[repo]={"path":str(path),"commit":run_cmd(["git","-C",str(path),"rev-parse","HEAD"]),
                 "status_porcelain":run_cmd(["git","-C",str(path),"status","--porcelain","--untracked-files=all"])}
        r[repo]["clean"]=not r[repo]["status_porcelain"]
    return r
def package_versions():
    r={}
    for env in ("cvm","edenlive","qwen"):
        code="import json,sys,importlib.metadata as m\n"+"pkgs=['torch','torchvision','diffusers','transformers','playwright','vllm','triton','av','imageio','edenlive','flash-attn-4']; r={}\nfor p in pkgs:\n try:r[p]=m.version(p)\n except m.PackageNotFoundError: pass\nprint(json.dumps({'python':sys.version.split()[0],'packages':r}))"
        ret=run_cmd([str(D/"envs"/env/"bin/python"),"-B","-c",code])
        r[env]=json.loads(ret)
    return r
def integrity(stats,inputs):
    bad_src=[]
    for case in stats.get("cases",[]):
        for f in case["files"]:
            p=DATA/"Programs"/case["case"]/f["path"]
            if not p.is_file() or sha(p)!=f["sha256"]: bad_src.append(str(p))
    bad_assets=[]
    for c in inputs.values():
        for name in ("official_proxy","reference","prompt"):
            p=Path(c[name]["path"])
            if not p.is_file() or sha(p)!=c[name]["sha256"]: bad_assets.append(str(p))
    return {"source_hash_mismatches":bad_src,"selected_original_input_hash_mismatches":bad_assets}

def one(p, default=None): return read(p) if p.exists() else default
def available_eval(jid):
    folder=X/"artifacts/evaluation"/jid
    out={}
    for axis in ("Structure","prompt_anchored_structure","Style","Quality"):
        v=one(folder/f"{axis}.judgment.json",{"status":"NOT_RUN"})
        history=[]
        for p in sorted(folder.glob(f"{axis}.attempt*.response.json")):
            q=read(p);resp=q.get("response",{});body=resp.get("body",{})
            record={"response_path":str(p),"http_status":resp.get("http_status"),"request_sha256":q.get("request_sha256"),"wall_seconds":q.get("seconds")}
            if resp.get("http_status")!=200:
                err=body.get("error",{}).get("message","") if isinstance(body,dict) else str(body)
                record["error"]=err[:250]
            elif isinstance(body,dict) and body.get("choices"):
                record["finish_reason"]=body["choices"][0].get("finish_reason")
            history.append(record)
        v["attempt_history"]=history
        out[axis]=v
    vals=[out[a].get("score") for a in ("Structure","Style","Quality")]
    return out,round(sum(vals)/3,2) if all(v is not None for v in vals) else None
def attempt_log_excerpt(r):
    if r.get("status")!="FAIL": return None
    if "worker" in r and r["worker"].get("error"): return r["worker"]["error"].get("message")
    if r.get("runner_error"): return r["runner_error"].get("message")
    p=Path(r.get("logs","/nonexistent"))
    return "\n".join(p.read_text(errors="replace").splitlines()[-7:]) if p.is_file() else None

def main():
    final="--final" in sys.argv
    stats=one(X/"reports/cvb_code_stats.json",{})
    inp=one(X/"configs/case_inputs.json",{})
    render=[one(X/"reports"/f"rerender_{c}.json",{"case":c,"label":label,"status":"NOT_RUN"}) for c,label in CASES.items()]
    rr=X/"reports/runs"; allruns=[];score_rows=[]
    for j in jobs():
        current=one(rr/f"{j['id']}.json",{**j,"status":"NOT_RUN"})
        attempts=[]
        for a in sorted(rr.glob(f"{j['id']}.attempt*.json")):
            if ".worker." in a.name: continue
            z=read(a)
            attempts.append({k:z[k] for k in ("attempt","status","process_wall_seconds","gpu_ids","logs","returncode","own_gpu_processes_remaining") if k in z})
            attempts[-1]["receipt"]=str(a)
            err=attempt_log_excerpt(z)
            if err: attempts[-1]["error"]=err
        current["attempt_history"]=attempts
        w=current.get("worker",{})
        if current["type"]=="edenlive" and w and current.get("logs"):
            load_calls=[]
            for line in Path(current["logs"]).read_text(errors="replace").splitlines():
                if " model load end " in line:
                    try: load_calls.append(float(line.rsplit(" model load end ",1)[1]))
                    except ValueError: pass
            if load_calls:
                w["model_load_seconds_raw_receipt_last_callback"]=w.get("model_load_seconds")
                w["model_load_seconds"]=load_calls[0]
                w["model_load_call_seconds"]=load_calls
                w["model_load_measurement_note"]="Initial offline load is first synchronized callback in immutable log; subsequent near-zero idempotent calls otherwise overwrote raw receipt field. Summary corrected from measured first log line; raw attempt receipt retained."
        if w.get("generate_wall_seconds") is not None:
            cleanup=sum(q["seconds_host_wall"] for q in w.get("phase_calls",[]) if q["phase"]=="close")
            current["timing"]={"full_official_call_seconds":w["generate_wall_seconds"],"recorded_cleanup_seconds":cleanup,
                "to_video_output_seconds":w["generate_wall_seconds"]-cleanup,
                "definition":"H3 full official call minus measured final H3.close wrapper duration; Eden full offline call"}
        path=Path(current.get("gpu_samples","/nonexistent"))
        if path.is_file():
            samples=[]
            with path.open() as fd:
                for line in fd:
                    try: samples.append(dt.fromisoformat(json.loads(line)["at"]))
                    except (ValueError,KeyError): pass
            if len(samples)>1: current["gpu_sampling_median_interval_seconds"]=statistics.median((b-a).total_seconds() for a,b in zip(samples,samples[1:]))
        allruns.append(current)
        vals,overall=available_eval(j["id"])
        score_rows.append({"job":j["id"],"case":j["case"],"method":"H3 keep="+str(j["keep"]) if j["type"]=="h3" else "EdenLive 5B 4-step",
                           "generation_status":current["status"],"axes":vals,"overall":overall})
    deltas=[]
    for c in CASES:
        pair=[r for r in score_rows if r["case"]==c and r["method"].startswith("H3")]
        if len(pair)==2:
            a,b=sorted(pair,key=lambda r: r["method"])
            dd={}
            for axis in a["axes"]:
                aa=a["axes"][axis].get("score");bb=b["axes"][axis].get("score")
                if aa is not None and bb is not None: dd[axis]=round(bb-aa,2)
            if a["overall"] is not None and b["overall"] is not None: dd["overall"]=round(b["overall"]-a["overall"],2)
            deltas.append({"case":c,"definition":"keep5 minus keep0, one seed only","score_deltas":dd})
    artifact_audit=one(X/"reports/artifact_audit.json",{"status":"NOT_RUN"})
    evaluation_audit=one(X/"reports/evaluation_audit.json",{"status":"NOT_RUN"})
    dryruns={}
    for c in CASES:
        p=X/"logs"/f"official_dryrun_{c}.log"
        body=p.read_text() if p.exists() else ""
        dryruns[c]={"status":"PASS" if all(f"{a}: input preparation ready" in body for a in ("Structure","Style","Quality")) else "NOT_PASSED",
                    "log":str(p),"note":"Packaging only; official proxy as stand-in candidate; no model score/API call"}
    server=one(X/"reports/qwen_server.json",{"status":"NOT_RUN"})
    # Keep every server attempt, including startup/protocol errors and teardown.
    server_attempts=[read(p) for p in sorted((X/"reports").glob("qwen_server_attempt*.json"))]
    gpu_snapshot=snapshot()
    p1_own=[]
    for p in gpu_snapshot["compute_apps"]:
        try: cmd=Path(f"/proc/{p['pid']}/cmdline").read_bytes().replace(b"\0",b" ").decode(errors="replace")
        except (OSError,PermissionError): cmd=""
        if str(X) in cmd: p1_own.append({**p,"command":cmd})
    # Engine subprocess names may not contain the full path; recorded process groups/PIDs are also checked.
    from gpu_supervisor import ours
    groups={v["worker_pid"] for v in allruns if v.get("worker_pid")}
    groups|={z["server_pid"] for z in server_attempts if z.get("server_pid")}
    for p in gpu_snapshot["compute_apps"]:
        if any(ours(p["pid"],g) for g in groups) and not any(z["pid"]==p["pid"] for z in p1_own): p1_own.append(p)
    ports=[]
    for z in server_attempts:
        with socket.socket() as sock:
            sock.settimeout(.2)
            ports.append({"attempt":z["attempt"],"port":z["port"],"listening_at_audit":sock.connect_ex(("127.0.0.1",z["port"]))==0})
    repo=source_status()
    inputs_integrity=integrity(stats,inp)
    totals={"stats_complete":stats.get("complete_count",0),"rerenders_passed":sum(r["status"]=="PASS" for r in render),
            "h3_passed":sum(r["type"]=="h3" and r["status"]=="PASS" for r in allruns),
            "edenlive_passed":sum(r["type"]=="edenlive" and r["status"]=="PASS" for r in allruns),
            "eval_axes_passed":sum(v["status"]=="PASS" for row in score_rows for v in row["axes"].values()),
            "eval_rows_with_all_scores":sum(all(v["status"]=="PASS" for v in row["axes"].values()) for row in score_rows),
            "eval_axes_needing_review":sum(v.get("judgment",{}).get("needs_review",False) for row in score_rows for v in row["axes"].values())}
    all_complete=(totals["stats_complete"]==22 and totals["rerenders_passed"]==2 and totals["h3_passed"]==4 and totals["edenlive_passed"]==2 and totals["eval_axes_passed"]==24 and server.get("ready_at") and server["status"] in ("PASS","PARTIAL") and not server.get("own_gpu_processes_remaining") and not p1_own and all(not p["listening_at_audit"] for p in ports)
        and all(v["clean"] for v in repo.values()) and not any(inputs_integrity.values()) and artifact_audit["status"]=="PASS" and evaluation_audit["status"]=="PASS")
    summary={"stage":"P1","project":str(X),"host":socket.gethostname(),"updated_at":now(),"final_audit":final,
        "status":"PASS" if all_complete else ("PARTIAL" if final else "RUNNING"),
        "completion_counts":totals,"cases":inp,"source_repos":repo,"integrity":inputs_integrity,"environments":package_versions(),
        "statistics":{k:stats.get(k) for k in ("case_count","complete_count","means","totals","heaviest_top5","lightest_top5","method")},
        "statistics_receipt":str(X/"reports/cvb_code_stats.json"),"rerenders":render,"runs":allruns,"artifact_audit":artifact_audit,"qualitative_review":one(X/"reports/qualitative_review.json"),"official_dryrun":dryruns,
        "evaluation":{"backend":"local Qwen3.8-27B via vLLM localhost only",
                    "protocol":"official code for all three axes; Structure/source original native proxy, Style/reference + source still + 5 candidate stills, Quality/full candidate + official stills; anchored: original text+candidate only, 3 candidate-only stills, same weights/caps; no OpenRouter",
                    "transport_changes":"Remove provider routing/cost fields; xhigh reasoning_effort mapping, local Qwen3VL media loader at nominal 2fps (10 samples per ~5s clip), secondary HF sampling disabled; processor resizing; local API identity checked, original rubric.validate for official axes",
                    "overall_definition":"arithmetic mean of capped Structure/Style/Quality; anchored separate",
                    "server":server,"server_attempts":server_attempts,"recoveries":one(X/"configs/qwen_recoveries.json",[]),"recovery_follower":one(X/"reports/qwen_recovery_follow.json"),"extra_worker":one(X/"reports/qwen_extra_worker.json"),"independent_evaluation_audit":evaluation_audit,"media_preflight":one(X/"reports/qwen_media_preflight_v2.json"),"score_rows":score_rows,"h3_pair_deltas":deltas},
        "gpu_audit":{"at":gpu_snapshot["at"],"snapshot":gpu_snapshot,"p1_own_running_gpu_processes":p1_own,"server_port_audit":ports},
        "script_hashes":{str(p.relative_to(X)):sha(p) for p in sorted((X/"scripts").glob("*")) if p.is_file()}}
    write(X/"reports/p1_summary.json",summary)
    def num(v,d=2): return "—" if v is None else f"{v:.{d}f}"
    def size(v): return f"{v['width']}×{v['height']} / {v['frames']} / {v['fps']:g}" if v else "—"
    def fmt_path(v): return str(v or "—")
    def md_escape(v): return str(v).replace("|","\\|").replace("\n"," ")
    lines=["# P1 — 最小端到端基线验证", "",f"- 远端工作目录：{X}",f"- 更新时间（UTC）：{summary['updated_at']}",
           f"- 状态：**{summary['status']}**；{totals['stats_complete']}/22 数据齐全，{totals['rerenders_passed']}/2 重渲染，{totals['h3_passed']}/4 H3，{totals['edenlive_passed']}/2 EdenLive，{totals['eval_axes_passed']}/24 评分轴通过 schema。",
           "- 固定案例：sports_car = product_cinematography_01（跑车静止，镜头强运动）；chair_placement = scene_world_editing_01_a（椅子靠窗，家具保持静止）。", "",
           "## 1. CodeVideoBench 全量源码统计",""]
    if stats:
        lines += [f"22-case 完备性：{stats['complete_count']}/{stats['case_count']}。总源码文件（含 HTML/JS）{stats['totals']['source_files']}；平均 {stats['means']['total_lines']:.2f} 行 / {stats['means']['total_chars']:.2f} 字符 / {stats['means']['estimated_tokens_chars_div_4']:.2f} chars/4 估算 token / {stats['means']['qwen_token_count']:.2f} Qwen tokenizer 实际源码 token。",
          "计数为案例私有 HTML/JS/MJS 等源码，含原始审计 instrumentation、注释与空白，排除共享 three.js/rapier/scene-host 库；逐文件 tokenizer，不含 chat模板。排序按 Qwen 真实源码 token；变体并列不代表复杂度有差异。","",
          "| 分组 | Case | 文件 | 行 | 字符 | chars/4 | Qwen token |","|---|---|---:|---:|---:|---:|---:|"]
        for group,key in [("Top5","heaviest_top5"),("Bottom5","lightest_top5")]:
            for v in stats[key]: lines.append(f"| {group} | {v['case']} | {v['source_files']} | {v['total_lines']} | {v['total_chars']} | {v['estimated_tokens_chars_div_4']} | {v['qwen_token_count']} |")
    lines += ["","## 2. 官方源码无头重渲染","",
              "使用官方 inference.render（Chromium/SwiftShader, CPU软件渲染），只复制原始 program bytes 到隔离场景，shared→vendor 路径适配。CVM 固定 960×544、124 帧、24 FPS；不要求 pixel-identical。","",
              "| Case | 官方视频尺寸/帧/FPS | 重渲染尺寸/帧/FPS | 渲染秒 | check_video | 输出 |","|---|---|---|---:|---|---|"]
    for r in render:
        lines.append(f"| {r['case']} | {size(r.get('official'))} | {size(r.get('rerender'))} | {num(r.get('render_seconds'))} | {r.get('check_video',r['status'])} | {fmt_path(r.get('rerender',{}).get('path'))} |")
        if r.get("error"): lines.append(f"\n错误：{md_escape(r['error']['message'])}\n")
    lines += ["","## 3. H3 / EdenLive 生成基线","",
      "H3：官方 cvm.video.generate，20 次去噪更新，seed=42，keep=0/5；两组均读取相同输入。keep=0 不使用 proxy condition 进行去噪，但官方实现仍执行 proxy/full condition 预处理。reference 在 H3 用作 style condition。",
      "跑车官方 proxy 的 960×540 不符合 CVM check_video：上下各 padding 2 像素（lossless H.264，帧/帧率不变），仅 H3 使用该副本；官方评测和 EdenLive 使用原始 proxy。",
      "EdenLive：官方 wan22_5b_720p_few_step.yaml，4-step 每 chunk、chunk_causal；保留官方完整长度与尺寸，seed 由默认值改为 42。原始 proxy→recording.mp4，原参考图→cover.png（EdenLive 实际首帧条件而非仅风格），原 prompt→staticPrompt，无动态事件。原生数据路径 center crop+bilinear→1280×704、24FPS、1+4k 对齐、每4帧一 proxy latent RGB 输入。",
      "耗时为模型调用墙钟，含初始化、实际 lazy transfer、生成与编码；H3 总推理为完整调用减实测 H3.close 清理时长，完整调用亦列出；EdenLive 用完整 offline 调用。VRAM 为 nvidia-smi 轮询采样的物理卡峰值与同时总和（GiB，采样间隔见 JSON），非瞬时严格上界；worker receipts 同时保存 PyTorch allocated/reserved 峰值。","",
      "| Case | 方法 | 状态 | GPU | 加载(s) | 到视频(s) | 完整调用(s) | 进程(s) | Peak单卡 GiB / 同时总 GiB | 输出尺寸/帧/FPS | 视频绝对路径 |",
      "|---|---|---|---|---:|---:|---:|---:|---|---|---|"]
    for r in allruns:
        w=r.get("worker",{}); peak=r.get("peak_vram_mib_max_card");summ=r.get("peak_vram_mib_simultaneous_sum")
        mem=f"{num(peak/1024 if peak is not None else None)} / {num(summ/1024 if summ is not None else None)}"
        method=f"H3 keep={r['keep']}" if r["type"]=="h3" else "EdenLive 5B 4-step"
        lines.append(f"| {r['case']} | {method} | {r['status']} | {r.get('gpu_count','—')} ({','.join(map(str,r.get('gpu_ids',[])))}) | {num(w.get('model_load_seconds'))} | {num(r.get('timing',{}).get('to_video_output_seconds'))} | {num(w.get('generate_wall_seconds'))} | {num(r.get('process_wall_seconds'))} | {mem} | {size(w.get('video'))} | {fmt_path(w.get('video',{}).get('path'))} |")
    lines+=["","### 输入适配与未成功尝试",""]
    for r in allruns:
        if r["type"]=="edenlive" and r.get("worker",{}).get("input_metadata"):
            i=r["worker"]["input_metadata"]["input"]
            lines.append(f"- {r['case']} 实测 Eden 输入：source/crop/output={i['spatial_transform']}，{i['num_frames']} native frames，{i['fps']} FPS，proxy RGB timeline {(i['num_frames']-1)//4+1} frame。实际 engine.generate {r['worker'].get('engine_generate_seconds',0):.2f}s；初始加载耗时采用日志中第一次同步 load callback（后续 idempotent 调用不作为初始加载）。")
        for a in r["attempt_history"]:
            if a["status"]=="FAIL": lines.append(f"- {r['id']} attempt {a['attempt']} FAIL：{md_escape(a.get('error','检查日志'))}（日志 {a.get('logs')}）")
    lines+=["","## 4. 本地 Qwen3.8-27B 评测","",
             f"官方 dry-run：{', '.join(c+': '+v['status'] for c,v in dryruns.items())}。本地 vLLM 直接复用官方 payload 构造与官方 rubric.validate；保留 Structure 3对 still / Style 5 still / Quality 17 uniformly sampled native-frame stills + temporal pairs；全 MP4 交给本地 Qwen3VL loader 以 nominal 2fps 预采样（约 5s 视频 10 帧，含首尾），HF processor 不再二次采样，仅做尺寸变换；非逐帧观看。Style 仅用官方仍帧包。路由、API cost 由本地服务替代；xhigh reasoning effort 与其余官方请求设置保留。",
             "额外 prompt_anchored_structure 的 3 个子项 composition/camera_motion/prompt_alignment 与 Structure 权重/严重性封顶一致，仅给候选视频（和由候选提取的 timestamped still）及原 prompt；不给 source proxy / reference。Overall = 官方三轴最终分算术平均，不包含额外指标。",
             "| Case | 方法 | Structure(official) | Structure(prompt_anchored) | Style | Quality | Overall | Review |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for row in score_rows:
        a=row["axes"]; rev=[k for k,v in a.items() if v.get("judgment",{}).get("needs_review")]; fail=[k for k,v in a.items() if v["status"]!="PASS"]
        note="; ".join((["review: "+", ".join(rev)] if rev else [])+(["not passed: "+", ".join(fail)] if fail else [])) or "—"
        lines.append(f"| {row['case']} | {row['method']} | {num(a['Structure'].get('score'))} | {num(a['prompt_anchored_structure'].get('score'))} | {num(a['Style'].get('score'))} | {num(a['Quality'].get('score'))} | {num(row['overall'])} | {note} |")
    lines+=["","### H3 keep5 − keep0 同案例差值（仅 P1 单 seed）",""]
    for v in deltas: lines.append(f"- {v['case']}：{v['score_deltas']}。")
    lines+=["","### 评分证据与进程回收",""]
    for row in score_rows:
        for axis,v in row["axes"].items():
            if v["status"]=="FAIL": lines.append(f"- {row['job']}/{axis}：FAIL，{md_escape(v.get('error',{}).get('message','未知错误'))}")
            if v.get("judgment",{}).get("needs_review"):
                lines.append(f"- {row['job']}/{axis}：needs_review（confidence={v['judgment']['confidence']}；{md_escape(v['judgment'].get('consistency_flags'))}）。保留原始分数，需人工复核。")
    for z in summary["evaluation"]["recoveries"]:
        lines.append(f"- vLLM attempt {z['attempt']} 已记录兼容性问题：{z['error']}；适配：{z['recovery']}。")
    lines += [f"- 本地服务控制器原始状态：{server['status']}（PARTIAL 可表示初始请求失败、后续修复分数另存；最终以全部轴实际验证为准）；P1 活跃 GPU 进程：{len(p1_own)}；监听端口审计：{ports}。","",
              "## 5. 工程发现与 P2 建议","",
              "- 先冻结代理输入规格与时序。跑车原始 540p 高度需 H3 padding，室内原始 544p 无需。P2 的降质变量应基于固定生成条件副本，不改正式源或评测参考。",
              "- H3 keep=0 和 keep=5 的总耗时并非 proxy preprocessing 开/关比较；lazy CPU-offload、首次搬权重及清理时间显著变化，不能据单次冷/暖 wall time 归因。P2 应冻结相同 seed、reference/prompt、GPU 拓扑与源相机轨迹；逐级改变有效空间分辨率/时间采样/编码预算，分别记录传输字节、实际 latent/token 数、控制持续步数、分阶段时间和 GPU 峰值。H3 官方输入最终固定为 960×544/124/24，降采样后再回填只降低信息内容/传输表示，不自动减少实际模型 token；Eden 在 24FPS 视频中每4帧取一条件帧，24→12FPS 等退化是否改变实际 6FPS 条件须检查。",
              "- EdenLive 的 4-step 是每 chunk 的采样，输入原生形状/帧数及 reference 语义与 H3 不同。跨模型时间/显存仅工程 baseline，不作等工作量 speedup。",
              "- 官方 Structure 使用同一 proxy，有潜在评测循环偏置；prompt-anchored 无 proxy/图像，但仍是同一 VLM judge，不是独立人类 ground truth，且原 prompt 中对 supplied video 的指代不可验证。对 P2 保持评分协议和原始 eval proxy 固定；必要时独立人工评议。",
              "- 两个案例、单个 seed 的分数只用于流水线验证/挑选探针；不要推断总体显著性。P2 多 case/seed 配对，评测时始终给 official Structure 未降质的冻结 canonical proxy；报告 prompt-only 和官方 Structure 各自随实际带宽的变化，以及 Style/Quality 代价，保留失败。",
              f"- 源仓库状态：{', '.join(k+': '+('clean' if v['clean'] else 'dirty')+' @ '+v['commit'][:12] for k,v in repo.items())}。源/原始输入 hash mismatches：{inputs_integrity}。",
              "- 独立产物复核见 reports/artifact_audit.json：全部正式视频和 Eden 保存的条件视频重新解码/检查，源文件副本 SHA256 核验；跑车 padding 后裁回原尺寸的 per-frame YUV420P hash 与原 proxy 124/124 完全一致。",
              "- 额外目视 sanity check（非人工评分）：artifacts/previews/ 两张 5-frame 统一进度拼图。EdenLive 室内后续样本可见额外椅子和家具几何变化，与 Qwen count/persistence 缺陷方向一致；H3 keep=5 采样布局/结束视点更贴近 canonical proxy。仅凭稀疏 still 不判定全程运动或因果。",
              "- 评测独立复核：reports/evaluation_audit.json 重构本地 payload 哈希、核对媒体角色、验证 raw HTTP 200/finish_reason=stop 并重算 rubric；仅确证的评分纳入。",
              "- 完整证据：reports/p1_summary.json，reports/cvb_code_stats.json，reports/runs/，artifacts/evaluation/ 每轴 request（媒体哈希）、原始 response、judgment，logs/ 每次 GPU 采样。",
              ""]
    (X/"reports/p1_report.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"status":summary["status"],"counts":totals,"gpu_processes":p1_own,"source_clean":all(v["clean"] for v in repo.values())},ensure_ascii=False),flush=True)
if __name__=="__main__":main()

