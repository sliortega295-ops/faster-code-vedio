"""Reproducible paired scores, coverage, measured resource receipts and contact sheets."""
from common import *
import argparse,csv,math,statistics
M=read(X/"configs/p7_manifest.json")
JOBS=read(X/"configs/render_jobs.json")
P5=D/"experiments/20261201-p5-video-first-holdout"
P65=D/"experiments/20261202-p6_5-qwen-ir-v3_1"
METHODS=["h3_pure","h3_bam","h3_style","fun_depth","vace_depth","vace_style","sdedit","edenlive"]
NAMES={"h3_pure":"Pure H3 20-step","h3_bam":"H3 20-step, keep=5","h3_style":"H3 + Self-Style-Ref","fun_depth":"Fun-Control 1.3B / depth","vace_depth":"VACE 1.3B / depth","vace_style":"VACE / depth+style","sdedit":"T2V 1.3B / SDEdit","edenlive":"EdenLive 5B / RGB"}
def optional(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def score(r,k="score"):
    return r.get("result",{}).get(k) if r.get("status")=="PASS" else None
def metric(vals):
    q=[x for x in vals if isinstance(x,(int,float)) and math.isfinite(x)]
    return {"mean":statistics.mean(q) if q else None,"n":len(q),"min":min(q) if q else None,"max":max(q) if q else None}
def pass_count(vals):return {"pass":sum(v is True for v in vals),"evaluated":sum(type(v) is bool for v in vals),"total":len(vals)}
def rows():
    z=[]
    for p in M["rows"]:
        for f in p["frozen_h3"]:
            arm={"pure":"h3_pure","v3":"h3_bam","v3_style":"h3_style"}[f["method"]]
            rp=(P5 if arm=="h3_pure" else P65)/"reports/runs"/(f["id"]+".json")
            w=read(rp)["worker"];assert w["video"]["sha256"]==f["video"]["sha256"]
            t=w.get("torch_peak",w.get("torch_peak_memory",{}))
            z.append({"id":f["id"],"pilot":p["id"],"method":arm,"difficulty":p["difficulty"],"benchmark":p["benchmark"],"generation_status":"PASS","video":f["video"],"original_score":f.get("original_score"),"strict_pass":f.get("strict_pass"),"calibrated_score":f.get("calibrated_score"),"calibrated_pass":f.get("calibrated_pass"),"vlm_score":f.get("vlm_score"),"vlm_pass":f.get("vlm_pass"),"appearance_score":f.get("style_score"),"naturalness":f.get("naturalness"),"appearance":f.get("appearance"),"inference_seconds":w.get("generation_seconds"),"service_seconds":f["h3_service_seconds"],"load_seconds":w.get("worker_model_load_seconds"),"torch_allocated_mib":t.get("allocated_mib"),"torch_reserved_mib":t.get("reserved_mib"),"sampled_peak_mib":None,"parameters":optional(X/"reports"/("parameters_h3.json" if arm=="h3_pure" else "parameters_h3_ref.json")).get("tensor_elements"),"steps":20,"receipt":str(rp),"source":f["source"],"coding_tokens":f.get("coding_tokens"),"coding_seconds":f.get("coding_seconds")})
    for j in JOBS:
        r=optional(j["receipt"]);w=r.get("worker",{});v=w.get("video")
        original=optional(X/"reports/objective"/(j["id"]+".json"))
        cal=optional(X/"reports/objective_calibrated"/(j["id"]+".json"))
        vlm=optional(X/"reports/evaluation"/(j["id"]+".json"))
        appearance=optional(X/"reports/style_eval"/(j["id"]+".json"))
        if r.get("status")=="PASS":
            for q in (original,cal,vlm,appearance):
                if q.get("status")=="PASS" and q.get("video_sha256")!=v.get("sha256"):
                    q["status"]="STALE_VIDEO_HASH"
        else:
            for q in (original,cal,vlm,appearance):
                if q.get("status")=="PASS":q["status"]="STALE_VIDEO_HASH"
        arm=j["method"]
        a=(optional(X/"reports/parameters_eden_5b.json") if arm=="edenlive" else optional(X/"reports"/("assets_"+{"fun_depth":"fun","vace_depth":"vace","vace_style":"vace","sdedit":"sdedit"}[arm]+".json")).get("parameters",{}))
        t=w.get("torch_peak_memory",{})
        service=w.get("service_seconds")
        cold_wall=None
        if arm=="edenlive" and isinstance(w.get("generate_wall_seconds"),(int,float)):
            cold_wall=w["generate_wall_seconds"]
            loads=w.get("model_load_call_seconds",[])
            service=cold_wall-sum(loads) if loads else None
        row={"id":j["id"],"pilot":j["pilot"],"method":arm,"difficulty":j["difficulty"],"benchmark":j["benchmark"],"generation_status":r.get("status","PENDING"),"video":v if r.get("status")=="PASS" else None,"original_score":score(original) if j["difficulty"]=="Medium" else score(vlm),"strict_pass":score(original,"strict_pass") if j["difficulty"]=="Medium" else score(vlm,"pass"),"calibrated_score":score(cal),"calibrated_pass":score(cal,"strict_pass"),"vlm_score":score(vlm),"vlm_pass":score(vlm,"pass"),"appearance_score":score(appearance),"naturalness":score(appearance,"naturalness"),"appearance":appearance.get("result"),"inference_seconds":w.get("inference_seconds"),"service_seconds":service,"cold_wall_seconds":cold_wall,"load_seconds":w.get("model_load_seconds"),"torch_allocated_mib":t.get("allocated_mib"),"torch_reserved_mib":t.get("reserved_mib"),"sampled_peak_mib":w.get("max_vram_mib"),"parameters":a.get("tensor_elements"),"model_parameters_loaded":w.get("model_parameters"),"steps":w.get("actual_steps",j["steps"] if r.get("status")=="PASS" and arm=="edenlive" else None),"receipt":j["receipt"],"evaluation_status":{"original":original.get("status") if j["difficulty"]=="Medium" else vlm.get("status"),"calibrated":cal.get("status"),"vlm":vlm.get("status"),"appearance":appearance.get("status")},"error":r.get("error",r.get("reason")),"source":"P7"}
        z.append(row)
    return z

def summaries(z):
    out={}
    for arm in METHODS:
        ar=[r for r in z if r["method"]==arm]
        g={"delivered":sum(r["generation_status"]=="PASS" for r in ar),"expected":len(ar),"parameters":next((r["parameters"] for r in ar if r["parameters"] is not None),None),"native_metadata":sorted({(v["width"],v["height"],v["frames"],v["fps"]) for r in ar if (v:=r.get("video"))}),"metrics":{}}
        for label,q in (("all",ar),("Medium",[r for r in ar if r["difficulty"]=="Medium"]),("Hard",[r for r in ar if r["difficulty"]=="Hard"]),("VGIF",[r for r in ar if r["benchmark"]=="VGIF"]),("PhyGen",[r for r in ar if r["benchmark"]=="PhyGen"])):
            g["metrics"][label]={k:metric([r[k] for r in q]) for k in ("original_score","calibrated_score","vlm_score","appearance_score","naturalness","inference_seconds","service_seconds","load_seconds","torch_allocated_mib","torch_reserved_mib","sampled_peak_mib")}
            for k in ("strict_pass","calibrated_pass","vlm_pass"):g["metrics"][label][k]=pass_count([r[k] for r in q])
        out[arm]=g
    return out
def paired(z,a,b,key,level=None):
    m={r["pilot"]:r for r in z if r["method"]==a and (level is None or r["difficulty"]==level)}
    q={r["pilot"]:r for r in z if r["method"]==b and (level is None or r["difficulty"]==level)}
    r=[]
    for pid in m:
        x,y=m[pid][key],q[pid][key]
        if isinstance(x,(int,float)) and isinstance(y,(int,float)):r.append({"pilot":pid,"a":x,"b":y,"delta":x-y})
    return {"a":a,"b":b,"metric":key,"difficulty":level,"summary":metric([t["delta"] for t in r]),"rows":r}
def fmt(x,digits=3):return "—" if x is None else f"{x:.{digits}f}"
def show(m,digits=3):return fmt(m["mean"],digits)+f' ({m["n"]})'
def passes(m):return f'{m["pass"]}/{m["total"]} (有效{m["evaluated"]})'
def gb(x):return fmt(x/1024,1) if x is not None else "—"
def figures(z):
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    folder=X/"artifacts/figures";folder.mkdir(parents=True,exist_ok=True)
    def font(size,bold=False):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"):
            if Path(p).is_file():return ImageFont.truetype(p,size)
        return ImageFont.load_default()
    f,big,small=font(14),font(22,True),font(11)
    def samples(v):
        path=v["path"];assert sha(path)==v["sha256"]
        ids=[0,v["frames"]//2,v["frames"]-1];flt="select="+"+".join(f"eq(n\\,{i})" for i in ids)+",scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2:color=black"
        raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",path,"-an","-vf",flt,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
        return ids,np.frombuffer(raw,np.uint8).reshape(3,180,320,3)
    made=[]
    for p in M["rows"]:
        pid=p["id"];depth=read(X/"artifacts/depth"/pid/"depth_receipt.json")["maps"]
        entries=[("BAM-4D RGB proxy",p["proxy"],""),("Fun metric-Z depth",depth["fun"],"Near white / far black"),("VACE inverse-Z depth",depth["vace"],"Near white / far black")]
        by={r["method"]:r for r in z if r["pilot"]==pid}
        for arm in METHODS:
            r=by[arm];label=NAMES[arm];note=r["generation_status"]
            if r["video"]:note="Score "+fmt(r["original_score"],2)+" | look "+fmt(r["appearance_score"],2)
            entries.append((label,r["video"],note))
        rowh=207;canvas=Image.new("RGB",(1238,100+rowh*len(entries)),"#eef3f9");d=ImageDraw.Draw(canvas)
        d.text((18,12),pid+" | "+p["difficulty"]+" / "+p["benchmark"],font=big,fill="#162d43")
        text=p["prompt"].replace("\n"," ")
        # Avoid huge multi-line titles; full prompt in manifest.
        d.text((18,44),(text[:145]+"..." if len(text)>145 else text),font=f,fill="#344e63")
        d.text((255,76),"FIRST",font=f,fill="#1c4468");d.text((586,76),"MIDDLE",font=f,fill="#1c4468");d.text((917,76),"LAST",font=f,fill="#1c4468")
        for i,(name,v,note) in enumerate(entries):
            y=99+i*rowh;d.rounded_rectangle((8,y,1230,y+201),radius=6,fill="#ffffff",outline="#c3d0df")
            # labels split to fit sidebar
            words=name.split();lines=[];line=""
            for w in words:
                if line and d.textlength(line+" "+w,font=f)>224:lines.append(line);line=w
                else:line=(line+" "+w).strip()
            if line:lines.append(line)
            for k,line in enumerate(lines):d.text((17,y+17+k*18),line,font=f,fill="#14334f")
            d.text((17,y+64),note,font=small,fill="#366354" if v else "#a93434")
            if v:
                ids,fr=samples(v)
                d.text((17,y+85),f'{v["width"]}×{v["height"]}, {v["frames"]}@{v["fps"]:g}',font=small,fill="#567080")
                for k,x in enumerate(fr):
                    dx=246+329*k;canvas.paste(Image.fromarray(x),(dx,y+5))
                    d.text((dx,y+187),f'{ids[k]/v["fps"]:.2f}s (native frame {ids[k]})',font=small,fill="#435c70")
            else:
                for k in range(3):d.rectangle((246+329*k,y+5,566+329*k,y+184),fill="#e5e9ee")
                d.text((254,y+80),"Not delivered",font=f,fill="#9f3330")
        dest=folder/(pid+"_paired.png");canvas.save(dest,optimize=True);made.append(str(dest))
    return made

def main():
    p=argparse.ArgumentParser();p.add_argument("--final",action="store_true");p.add_argument("--figures",action="store_true");a=p.parse_args()
    if a.final:
        try:subprocess.run([__import__("sys").executable,str(X/"scripts/proxy_copy_diagnostic.py")],check=True,cwd=X)
        except Exception as e:print("proxy diagnostic unavailable",str(e),flush=True)
    z=rows();sm=summaries(z)
    # Every historical control input and report stays frozen and hash-identical.
    verified={"p65_summary":sha(P65/"reports/p6_5_summary.json")==M["p65_summary_sha256"],"p65_manifest":sha(P65/"configs/p6_manifest.json")==M["p65_manifest_sha256"],"input_hashes":all(sha(r[k]["path"])==r[k]["sha256"] for r in M["rows"] for k in ("ir","proxy","cover","style","render_prompt","coding_receipt"))}
    assert all(verified.values()),verified
    pairs=[paired(z,arm,"h3_bam",key,level) for arm in METHODS[3:] for key in ("original_score","calibrated_score","appearance_score","service_seconds") for level in ("Medium","Hard")]
    pairs.extend(paired(z,"vace_style","vace_depth",key) for key in ("original_score","calibrated_score","vlm_score","appearance_score","naturalness","service_seconds"))
    ctrl=optional(X/"reports/controller_done.json");state=ctrl.get("status") if ctrl else "IN_PROGRESS"
    out={"stage":"P7 small renderer pilot","status":state,"at":now(),"manifest_sha256":sha(X/"configs/p7_manifest.json"),"frozen_protocol":M["protocol"],"technical_amendments":[optional(X/"configs/p7_vace_adapter_amendment.json")],"freeze_verification":verified,"rows":z,"aggregates":sm,"paired_deltas":pairs,"parameter_breakdown":optional(X/"reports/parameter_breakdown.json"),"proxy_copy_diagnostic":optional(X/"reports/proxy_copy_diagnostic.json"),"sdedit_noise_cpu_check":optional(X/"reports/sdedit_noise_cpu_check.json"),"sdedit_shared_checkpoint_audit":optional(X/"reports/sdedit_shared_checkpoint_audit.json"),"assets":{n:optional(X/"reports"/("assets_"+n+".json")) for n in ("fun","vace","sdedit")},"depth_polarity":read(X/"reports/depth_polarity.json"),"depth_render_receipts":read(X/"reports/depth_done.json"),"controller":ctrl,"gpu_release":optional(X/"reports/gpu_release.json"),"known_limitations":["Eight fixed P6.5 style-pair cases, not a random/full benchmark; 4 Medium, 2 VGIF, 2 PhyGen.","Native model settings differ: Wan 832x480 / 81@16, H3 960x544 / 124@24; not equal pixels, duration or steps.","Hard scores are frozen local Qwen official-protocol adaptations, not independent benchmark leaderboards; Medium objective original and calibrated both reported.","Style reference is the frozen structure-scrambled image. VACE reference conditioning persists throughout its own denoising, unlike H3 keep=5 scheduling.","Model tensor counts are per active diffusion transformer (including adapter tensors where present), not full text encoder + VAE/CLIP footprint.","Peak torch reserved and allocated are reported separately from sampled NVML peak; historic H3 per-job NVML peak unavailable (no estimate)."]}
    d=X/"reports";write(d/"p7_summary.json",out)
    with (d/"p7_case_results.csv").open("w",newline="",encoding="utf-8") as f:
        fields=["pilot","difficulty","benchmark","method","generation_status","parameters","steps","original_score","strict_pass","calibrated_score","calibrated_pass","vlm_score","vlm_pass","appearance_score","naturalness","inference_seconds","service_seconds","cold_wall_seconds","load_seconds","torch_allocated_mib","torch_reserved_mib","sampled_peak_mib","width","height","frames","fps","output","receipt"]
        w=csv.DictWriter(f,fields,extrasaction="ignore");w.writeheader()
        for r in z:
            v=r["video"] or {};w.writerow({**r,**{k:v.get(k) for k in ("width","height","frames","fps")},"output":v.get("path")})
    lines=["# P7｜1.3B 小 Renderer 配对试点实测",f"状态：**{state}**。新生成 {sum(sm[k]['delivered'] for k in METHODS[3:])}/40；历史 H3 24 条为冻结结果。",f"冻结清单 SHA256：`{out['manifest_sha256']}`。所有 P6.5 引用输入和封盘报告 hash 校验通过。","## 1. 模型、生成耗时与显存","参数量为服务器本地 safetensors 张量元素之和（单个实际启用的 diffusion transformer，VACE 含控制分支；不含 VAE、T5、CLIP）。耗时为已出片样本均值，括号是有效样本数；显存为实测 torch peak reserved 最大值，另列 NVML 采样峰值。历史 H3 使用冻结服务时间，不重测。EdenLive 的服务时间从实测 offline 总墙钟扣除已独立计量的模型加载调用；原总墙钟保存在 CSV/JSON。各模型推理与服务的细分范围以 worker receipt 为准。","| 方法 | 出片 | 参数量 B | 原生分辨率/帧率 | 推理 s | 服务 s | 冷加载 s | 最大 reserved GiB | 最大 NVML GiB |","|---|---:|---:|---|---:|---:|---:|---:|---:|"]
    for k in METHODS:
        g=sm[k];q=g["metrics"]["all"];native="; ".join(f"{w}×{h} {n}@{fps:g}" for w,h,n,fps in g["native_metadata"]) or "—"
        lines.append(f"| {NAMES[k]} | {g['delivered']}/{g['expected']} | {fmt(g['parameters']/1e9,3) if g['parameters'] else '—'} | {native} | {show(q['inference_seconds'],1)} | {show(q['service_seconds'],1)} | {show(q['load_seconds'],1)} | {gb(q['torch_reserved_mib']['max'])} | {gb(q['sampled_peak_mib']['max'])} |")
    lines.extend(["","- 参数拆账：VACE = 1,418,996,800 个基座张量元素 + 734,975,232 个 VACE 控制分支元素。三套 Wan 都还加载 5,680,910,336 参数的文本编码器与 126,892,531 参数的 VAE；Fun 另有 1,193,014,785 参数的 CLIP。这里 1.3B 是扩散骨干的标称规模，不是整个管线。","", "## 2. Medium：原客观指标、校准去重、独立盲评","| 方法 | 原客观均分 | 严格通过 | 校准客观均分 | 校准通过 | VLM | 写实/外观 |","|---|---:|---|---:|---|---:|---:|"])
    for k in METHODS:
        q=sm[k]["metrics"]["Medium"];lines.append(f"| {NAMES[k]} | {show(q['original_score'])} | {passes(q['strict_pass'])} | {show(q['calibrated_score'])} | {passes(q['calibrated_pass'])} | {show(q['vlm_score'])} | {show(q['appearance_score'])} |")
    lines.extend(["","## 3. Hard：冻结 VGIF 与 PhyGen 本地协议","| 方法 | Hard 均分 | 严格通过 | VGIF (2) | PhyGen (2) | 外观 | 自然度 /4 |","|---|---:|---|---:|---:|---:|---:|"])
    for k in METHODS:
        q=sm[k]["metrics"];h=q["Hard"];lines.append(f"| {NAMES[k]} | {show(h['original_score'])} | {passes(h['strict_pass'])} | {show(q['VGIF']['original_score'])} | {show(q['PhyGen']['original_score'])} | {show(h['appearance_score'])} | {show(h['naturalness'],2)} |")
    lines.extend(["","## 4. VACE 风格参考配对增量（style − depth）","| 指标 | 平均配对变化 | 有效对数 |","|---|---:|---:|"])
    for r in pairs:
        if r["a"]=="vace_style" and r["b"]=="vace_depth":
            lines.append(f"| {r['metric']} | {fmt(r['summary']['mean'])} | {r['summary']['n']} |")
    depth_rows=out["depth_render_receipts"]["rows"]
    lines.extend(["","## 5. 深度、输入与评测验证",f"- 同时生成两路深度图耗时（8 题 CPU，每题墙钟包含 81 帧真正光栅化与两次视频编码）：均值 {statistics.mean([r['wall_seconds'] for r in depth_rows]):.2f}s，范围 {min(r['wall_seconds'] for r in depth_rows):.2f}–{max(r['wall_seconds'] for r in depth_rows):.2f}s；既有白模 coding 时间不重复计入 Renderer 耗时。","- CPU 真深度：已校准 7.5 与 11.5 单位相机 Z 深度，测得 "+str(out["depth_polarity"]["measured_depths"])+"；两路近白、远黑。无视觉深度估计。","- Fun 使用官方 2025-04 commit 278a4c3（V1.0 控制权重），50 步 FlowMatchEuler，官方 shift=5，无 TeaCache，实际运行官方 PyTorch SDPA fallback（未另装 FlashAttention）。VACE UniPC flow_shift=3、官方 mask=None（内部全白 reactive 控制），50 步；SDEdit strength=0.7（实际 35 步）。所有 seed=42。","- P6.5 8 题无同题 EdenLive 成片，故补同一 B4 RGB proxy + 同一确定性首帧 / 语义映射，在原 4-step 适配器运行。","- VACE P7-VACE-01：首次 smoke 使用黑 mask，实际是保留原图；官方 prepare_source 在有 src_video/无 src_mask 时补 ones，已改为 mask=None 并原 seed 重跑。初次错误格式的输出和日志独立保存，不作为评分样本。","- 冻结评测代码只做 native FPS 时间标签适配，不改问答/评分/阈值。Medium 采用 P5 原 DINO/SAM/CoTracker 与 P6.5 的 NMS=.5+身份独占校准；Hard 采用 VGIF ST-DAG 与 PhyGen 三阶段本地适配。","- 预检让卡、依赖异常、重试及所有失败均保留在 launch/attempt receipts，不作为模型分数。",""])
    copy=out["proxy_copy_diagnostic"].get("aggregates",{})
    if copy:
        lines.extend(["### 像素级外观保留诊断（不参与冻结评分）","对相同白模与最终成片按归一化时间取 8 帧、统一 320×184，统计 RGB MAE 和每通道误差均 ≤10 的像素比例，避免把几何正确误认为已完成写实渲染。","| 方法 | 样本数 | RGB MAE /255 | 三通道均接近白模 |","|---|---:|---:|---:|"])
        for k in METHODS[3:]:
            if k in copy:
                r=copy[k];lines.append(f"| {NAMES[k]} | {r['n']} | {r['mean_rgb_mae_0_255']:.2f} | {100*r['mean_fraction_within_10']:.2f}% |")
        n=out["sdedit_noise_cpu_check"]
        if n.get("status")=="PASS":lines.append(f"本地 SDEdit scheduler CPU 验证确实加入非零噪声：初始 timestep={n['first_timestep']}，clean={n['initial_clean_coefficient']:.3f}，noise={n['initial_noise_coefficient']:.3f}，实际 35 步；不是关闭了噪声。EdenLive 取实际生成视频（121 帧），与 6fps/31 帧条件视频文件、哈希均不同。")
    lines.extend(["## 6. 各题配对结果","| case | 方法 | 结构/客观 | 校准 | VLM | 外观 | 服务 s | 最大 torch reserved GiB | 结果 |","|---|---|---:|---:|---:|---:|---:|---:|---|"])
    for p in M["rows"]:
        by={r["method"]:r for r in z if r["pilot"]==p["id"]}
        for arm in METHODS:
            r=by[arm];lines.append(f"| {p['id']} | {NAMES[arm]} | {fmt(r['original_score'])} | {fmt(r['calibrated_score'])} | {fmt(r['vlm_score'])} | {fmt(r['appearance_score'])} | {fmt(r['service_seconds'],1)} | {gb(r['torch_reserved_mib'])} | {r['generation_status']} |")
    lines.extend(["","### 关键帧人工复核（不修改任何冻结分数）",
        "- **tc_count_0190：风筝 vs 飞机的语义差异。** 原 prompt 是 two kites + one balloon。真实白模的两个形状类似飞机；Fun 和 VACE 保持了数量/轨迹却仍渲染出类似飞机的物体。H3 控制组更接近风筝的语义。即便检测/计数分高，也不等于原 prompt 完全正确；须同时查看 VLM 与实际帧。",
        "- **phy_133：瓶子碰岩石。** 白模可见的是圆柱靠近巨大方块，抽样首/中/末帧没有明确碎裂。Fun 把材质转成有外观的瓶和障碍，但不能仅凭这个简单接触补出正确碎裂因果。H3 的末帧也可见高饱和红色泄漏。这里不能把所有失败归咎于 Renderer。",
        "- **VACE：可见条纹及 patch 风格泄漏。** 在 tc_spatial_0103、tc_count_0190、phy_133 的正确 mask 结果中有背景横条；风格 arm 在 phy_133 可见块状材质。理想几何深度与训练时估计深度的分布差异是待检验解释，不是已证实因果。VACE 的 reference 条件并不保证只传风格。",
        "- **SDEdit/EdenLive：结构照搬不等于渲染成功。** RGB 像素诊断与盲评外观共同显示，此配置下两者大量保留原白模颜色与形状。EdenLive 首帧也是原白模，因此不能据此泛化为该模型在有高质量风格首帧时仍失败。"])
    lines.extend(["","## 7. 结论范围及 GPU 释放","- 本试点 8 题是已冻结的风格配对代表子集，不能外推为全 benchmark 排名。未出片/无有效检测不当作零分凑均值。","- Wan 与 H3/Eden 的原生大小、步数与模型编码器不同，实测服务耗时可作部署比较，不是同算量的 kernel 加速比。"])
    if state=="COMPLETE":
        for level in ("Medium","Hard"):
            q=[(k,sm[k]["metrics"][level]["original_score"]["mean"]) for k in METHODS[3:] if sm[k]["metrics"][level]["original_score"]["n"]==4]
            if q:
                best=max(q,key=lambda x:x[1]);b=sm["h3_bam"]["metrics"][level]["original_score"]["mean"]
                lines.append(f"- {level} 4 题中，小模型/Eden 的原协议最高均分为 **{NAMES[best[0]]} {best[1]:.3f}**，H3 keep=5 为 {b:.3f}；配对差 {best[1]-b:+.3f}。")
        for arm in METHODS[3:]:
            g=sm[arm]["metrics"]["all"];h=sm["h3_bam"]["metrics"]["all"];t=g["service_seconds"]["mean"];base=h["service_seconds"]["mean"];q=g["appearance_score"]["mean"]
            if t is not None and q is not None:lines.append(f"- {NAMES[arm]}：服务时间 {t:.1f}s（相对 H3 {base/t:.2f}×），外观均分 {q:.3f}。")
        lines.append("- 是否替换主 Renderer 应看同题结构、外观和时间三个维度的配对差，不因标称参数小就直接锁定；该试点不据此自动改动主线 H3。")
    if ctrl:
        lines.append(f"- 控制器：{ctrl.get('status')}，剩余自有计算进程：{ctrl.get('remaining_own_compute')}，评测缺失：{ctrl.get('evaluation_missing',[])}。GPU 6 全程排除。")
    else:lines.append("- 当前还在运行，不作最终排名；实时状态见 supervisor.json。")
    if a.figures or a.final:
        try:out["figures"]=figures(z);write(d/"p7_summary.json",out);lines.extend(["","## 8. 关键帧并排图",*[f"- [{Path(p).name}](../artifacts/figures/{Path(p).name})" for p in out["figures"]]])
        except Exception as e:out["figure_error"]=err(e);write(d/"p7_summary.json",out);lines.append("- 生成接触图异常："+str(e))
    (d/"p7_report.md").write_text("\n".join(lines)+"\n")
    print(state,"render delivered",sum(sm[k]["delivered"] for k in METHODS[3:]),"/40",flush=True)
if __name__=="__main__":main()
