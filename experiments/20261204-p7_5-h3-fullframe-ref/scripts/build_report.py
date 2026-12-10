"""Four-arm paired report. Old score dictionaries are copied byte-for-byte logically;
new scores come only from valid new receipts. No evaluation of old arms is performed.
"""
from common import *
from receipts import *
import math,statistics,csv,argparse
from PIL import Image,ImageDraw,ImageFont
from freeze_inputs import verify_frozen
ARMS=("pure","v3","v3_style",METHOD)
NAMES={"pure":"Pure H3","v3":"H3 + BAM-4D / no reference","v3_style":"H3 + mosaic Self-Style-Ref",METHOD:"H3 + full-frame ref"}
SHORT={"pure":"Pure H3","v3":"No ref","v3_style":"Mosaic",METHOD:"Full frame"}
METRICS=("original_score","calibrated_score","vlm_score","style_score","naturalness")
def isnum(v):return type(v) in (int,float) and math.isfinite(v)
def avg(v):return statistics.mean(v) if v else None
def fmt(v,n=3):return f"{v:.{n}f}" if isnum(v) else "NA"
def pair_metrics(rows,method,base,tier,metric):
    pairs=[]
    for r in rows:
        if tier!="All8" and r["difficulty"]!=tier:continue
        a,b=r["methods"][base].get(metric),r["methods"][method].get(metric)
        if isnum(a) and isnum(b):pairs.append((r["pilot"],a,b))
    return {"metric":metric,"difficulty":tier,"base":base,"method":method,"paired_n":len(pairs),"base_mean":avg([a for _,a,b in pairs]),"new_mean":avg([b for _,a,b in pairs]),"delta":avg([b-a for _,a,b in pairs]),"improved":sum(b>a+1e-9 for _,a,b in pairs),"worse":sum(b<a-1e-9 for _,a,b in pairs),"equal":sum(abs(b-a)<=1e-9 for _,a,b in pairs),"cases":[{"pilot":p,"base":a,"new":b,"delta":b-a} for p,a,b in pairs]}
def row_new(j):
    z={"id":j["id"],"generation_status":"PENDING",**{k:None for k in (*METRICS,"strict_pass","calibrated_pass","vlm_pass","appearance","video")}}
    r=maybe(j["receipt"]);z["generation_status"]=r.get("status","PENDING")
    if not generation_pass(j):return z
    w=r["worker"];z["video"]=w["video"];z["service_seconds"]=w.get("service_seconds");z["torch_peak"]=w.get("torch_peak");z["reference_policy"]=w["reference_policy"];z["condition_shapes"]=w["condition_shapes"]
    def fetch(k):return read(result_path(j,k))["result"] if eval_pass(j,k) else {}
    ev=fetch("evaluation");st=fetch("style_eval");od=fetch("objective") if j["difficulty"]=="Medium" else ev;ca=fetch("objective_calibrated") if j["difficulty"]=="Medium" else {}
    passed=lambda x:x.get("strict_pass",x.get("pass"))
    z.update(original_score=od.get("score"),strict_pass=passed(od),calibrated_score=ca.get("score"),calibrated_pass=passed(ca),vlm_score=ev.get("score"),vlm_pass=passed(ev),style_score=st.get("score"),naturalness=st.get("naturalness"),appearance=st or None)
    # Retain official-adapter stage diagnostics rather than treating VGIF and
    # PhyGen as independent extra VLM scores.
    if j["difficulty"]=="Hard":z["benchmark_detail"]={k:ev.get(k) for k in ("benchmark","single","multi","video_naturalness","score","pass","failure_tags") if k in ev}
    return z
def aggregates(rows):
    groups=[]
    for tier in ("Medium","Hard","All8"):
        rr=[r for r in rows if tier=="All8" or r["difficulty"]==tier]
        for meth in ARMS:
            v=[r["methods"][meth] for r in rr]
            a={"difficulty":tier,"method":meth,"planned":len(v),"delivered":sum(x["generation_status"]=="PASS" for x in v),"strict_passed":sum(x.get("strict_pass") is True for x in v),"cal_passed":sum(x.get("calibrated_pass") is True for x in v)}
            for k in METRICS:
                vals=[x[k] for x in v if isnum(x.get(k))];a[k+"_mean"]=avg(vals);a[k+"_n"]=len(vals)
            groups.append(a)
    return groups
def frame_images(v,ids=(0,62,123),size=(400,227)):
    assert sha(v["path"])==v["sha256"]
    w,h=size;vf="select="+ "+".join(f"eq(n\\,{i})" for i in ids)+f",scale={w}:{h}:flags=lanczos"
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-threads","1","-filter_threads","1","-i",v["path"],"-an","-vf",vf,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=90)
    assert len(raw)==len(ids)*w*h*3,(v["path"],len(raw))
    return [Image.frombytes("RGB",(w,h),raw[k*w*h*3:(k+1)*w*h*3]) for k in range(len(ids))]
def font(n,bold=False):
    p=Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(str(p),n) if p.exists() else ImageFont.load_default()
def figures(rows,fr):
    out=X/"artifacts/figures";out.mkdir(parents=True,exist_ok=True)
    refs={r["pilot"]:r for r in fr["frames"]};pmap={r["pilot"]:r for r in fr["job_equivalence"]}
    W,H=1780,110+len(rows)*270
    ov=Image.new("RGB",(W,H),"#f4f7fb");draw=ImageDraw.Draw(ov)
    draw.text((12,10),"P7.5 — frozen 8-case four-arm comparison / frame 62",font=font(26,True),fill="#20314a")
    for i,m in enumerate(ARMS):draw.text((190+i*395,58),SHORT[m],font=font(20,True),fill="#20314a")
    paths=[]
    for k,row in enumerate(rows):
        pid=row["pilot"];y=98+k*270;draw.text((12,y+7),pid,font=font(16,True),fill="#20314a");draw.text((12,y+32),row["difficulty"],font=font(15),fill="#52637a")
        for i,m in enumerate(ARMS):
            z=row["methods"][m];xx=190+i*395;v=z.get("video")
            draw.text((xx,y+3),"Task "+fmt(z.get("original_score"))+" | Style "+fmt(z.get("style_score"))+" | Nat "+fmt(z.get("naturalness"),1),font=font(16),fill="#20314a")
            if v:ov.paste(frame_images(v,(62,),(380,216))[0],(xx,y+32))
            else:draw.text((xx,y+75),"NOT DELIVERED",font=font(18),fill="#ba3340")
        # Three actual frames per arm, plus the two reference inputs and exact B4 proxy.
        ww,hh=400,227;left=300;W2=left+3*(ww+12)+12;H2=118+4*(hh+54)+300
        im=Image.new("RGB",(W2,H2),"#f4f7fb");d=ImageDraw.Draw(im)
        d.text((18,12),pid+" — exact same B4 proxy, prompt, seed 42 / 20 updates",font=font(23,True),fill="#20314a")
        d.text((18,48),"Full frame: decoded Pure H3 frame 62; unshuffled, unblurred; style remains all 20 steps.",font=font(17),fill="#344763")
        for i,n in enumerate((0,62,123)):d.text((left+i*(ww+12),90),f"frame {n} / {n/24:.2f}s",font=font(16,True),fill="#20314a")
        for i,m in enumerate(ARMS):
            yy=118+i*(hh+54);z=row["methods"][m]
            d.rectangle((12,yy-5,W2-12,yy+hh+31),fill="white")
            d.text((22,yy+8),SHORT[m],font=font(19,True),fill="#20314a")
            for q,(name,key) in enumerate((("Task","original_score"),("Calibrated","calibrated_score"),("VLM","vlm_score"),("Appearance","style_score"),("Naturalness /4","naturalness"))):
                d.text((22,yy+42+q*27),name+": "+fmt(z.get(key),1 if key=="naturalness" else 3),font=font(16),fill="#344763")
            if z.get("video"):
                for ii,pic in enumerate(frame_images(z["video"])):im.paste(pic,(left+ii*(ww+12),yy+3))
            else:d.text((left,yy+70),"NOT DELIVERED",font=font(19),fill="#ba3340")
        yy=118+4*(hh+54);d.text((18,yy+5),"Input references and B4 proxy (frame 62)",font=font(19,True),fill="#20314a")
        c=read(pmap[pid]["new_job"]["coding_receipt"])
        inp=[("Frozen B4 proxy",frame_images(c["proxy"],(62,))[0]),("Frozen mosaic style",Image.open(pmap[pid]["old_job"]["style_ref"]["path"]).convert("RGB").resize((ww,hh),Image.Resampling.LANCZOS)),("Full-frame reference",Image.open(refs[pid]["reference"]["path"]).convert("RGB").resize((ww,hh),Image.Resampling.LANCZOS))]
        for ii,(name,pic) in enumerate(inp):
            xx=left+ii*(ww+12);d.text((xx,yy+34),name,font=font(16),fill="#344763");im.paste(pic,(xx,yy+59))
        p=out/(pid+"_four_arms.png");im.save(p,optimize=True);paths.append(str(p))
    p=out/"p75_four_arm_overview.png";ov.save(p,optimize=True);paths.append(str(p));return paths
def metric_evidence(rows):
    """Read existing/new scored receipts only; no detector/model call."""
    p65=X.parent/"20261202-p6_5-qwen-ir-v3_1";p5=X.parent/"20261201-p5-video-first-holdout"
    pilots={r["id"]:r for r in read(X/"configs/p5_manifest.json")["rows"]}
    count=[];hard=[]
    for r in rows:
        pid=r["pilot"];e=read(pilots[pid]["entry_path"])
        for meth in ARMS:
            z=r["methods"][meth];v=z.get("video")
            if not v:continue
            genbase=X if meth==METHOD else p5 if meth=="pure" else p65
            if r["category"]=="generative_numeracy":
                goals=dict(zip([a.strip() for a in e["objects"].split(",")],[int(a.strip()) for a in e["numbers"].split(",")]))
                for k,base in (("objective",genbase),("objective_calibrated",X if meth==METHOD else p65)):
                    rr=maybe(base/"reports"/k/(z["id"]+".json"))
                    if rr.get("status")!="PASS":continue
                    assert rr["video_sha256"]==v["sha256"];f=rr["result"].get("frames",[])
                    if not f or not all("actual" in a for a in f):continue
                    evidence={a:{"target":n,"median_detected":statistics.median([b["actual"][a] for b in f]),"exact_frames":sum(b["actual"][a]==n for b in f)} for a,n in goals.items()}
                    count.append({"pilot":pid,"method":meth,"protocol":k,"frame_n":len(f),"all_correct_frames":sum(a["all_correct"] is True for a in f),"counts":evidence})
            elif r["difficulty"]=="Hard":
                rr=maybe(genbase/"reports/evaluation"/(z["id"]+".json"))
                if rr.get("status")=="PASS":
                    assert rr["video_sha256"]==v["sha256"];ev=rr["result"]
                    hard.append({"pilot":pid,"method":meth,**{k:ev.get(k) for k in ("benchmark","single","multi","video_naturalness","raw_correct","dependency_correct","question_count","score") if k in ev}})
    return {"count":count,"hard":hard}
def build(status="IN_PROGRESS",make_figures=False,verify_sources=False):
    fr=verify_frozen() if verify_sources else read(X/"reports/frozen_protocol.json")
    old=read(X/"configs/frozen_pairs.json")
    jobs=read(X/"configs/render_jobs.json");by={j["pilot"]:j for j in jobs}
    rows=[]
    for r in old["rows"]:
        z={**r,"methods":{**r["methods"],METHOD:row_new(by[r["pilot"]])}}
        assert all(z["methods"][a]==r["methods"][a] for a in ARMS[:-1])
        rows.append(z)
    gs=aggregates(rows);evidence=metric_evidence(rows)
    stats=[pair_metrics(rows,METHOD,b,tier,m) for b in ARMS[:-1] for tier in ("Medium","Hard","All8") for m in METRICS]
    diffs=[]
    for r in rows:
        z=r["methods"][METHOD];a=r["methods"]["v3"];b=r["methods"]["v3_style"];p=r["methods"]["pure"]
        # Per-case structural drift flags are measured differences, not proof of
        # causal copying; the exact layout still needs visual comparison.
        ds={k:(z["original_score"]-m["original_score"] if isnum(z.get("original_score")) and isnum(m.get("original_score")) else None) for k,m in (("vs_no_ref",a),("vs_mosaic",b),("vs_pure",p))}
        diffs.append({"pilot":r["pilot"],"category":r["category"],"difficulty":r["difficulty"],"task_delta":ds,"strict_lost_vs_mosaic":b.get("strict_pass") is True and z.get("strict_pass") is False,"strict_lost_vs_no_ref":a.get("strict_pass") is True and z.get("strict_pass") is False})
    v=verification(jobs)
    pics=figures(rows,fr) if make_figures else []
    summary={"stage":"P7.5","status":status,"at":now(),"new_method":METHOD,"only_new_jobs":8,"reused_old_rows":24,"old_arms_unchanged_verified":verify_sources,"frozen_pairs_sha256":sha(X/"configs/frozen_pairs.json"),"frozen_protocol_sha256":sha(X/"reports/frozen_protocol.json"),"rows":rows,"groups":gs,"paired_statistics":stats,"structural_drift":diffs,"metric_evidence":evidence,"verification":v,"gpu_release":maybe(X/"reports/gpu_release.json"),"figures":pics,
             "limitations":["Eight selected original failed-Pure pairs; not a new holdout or all Medium/Hard cases.","Full original frame retains object identity and possibly incorrect layout; this is an intentional test, not a leakage-free style-only reference.","Medium original/calibrated detector scores and prompt-only VLM are distinct; Hard task/VLM are the same frozen official-protocol adaptation.","NA is excluded per metric from paired means, never imputed as zero. A passing objective score does not guarantee photorealism."]}
    write(X/"reports/p7_5_summary.json",summary)
    csvpath=X/"reports/p7_5_case_results.csv"
    with csvpath.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["pilot","difficulty","category","method","generation_status",*METRICS,"strict_pass","calibrated_pass","vlm_pass","video_path","video_sha256"]);w.writeheader()
        for r in rows:
            for a in ARMS:
                z=r["methods"][a];vi=z.get("video") or {}
                w.writerow({"pilot":r["pilot"],"difficulty":r["difficulty"],"category":r["category"],"method":a,**{k:z.get(k) for k in ("generation_status",*METRICS,"strict_pass","calibrated_pass","vlm_pass")},"video_path":vi.get("path"),"video_sha256":vi.get("sha256")})
    md=["# Stage P7.5 — H3 完整原帧参考图消融","",f"- 状态：**{status}**；新生成 {v['delivered']}/8；旧三臂 24 条视频与评分只读复用，未重跑。","- 原 P6.5 固定 4 Medium + 4 Hard；冻结 B4 proxy、原 Prompt 与 color legend；H3 20 次更新、seed=42、keep=5、官方 STYLE_REFERENCE。前 5 步 image+video，后 15 步仅 image。","- 新图为冻结 Pure H3 第 62 帧（0-based，2.583s），960×544 原生解码 RGB 的无损 PNG；不做马赛克、模糊、裁剪或缩放。H3 内部 image() 处理与旧 style 臂一致。","- 完整帧可能带有错误语义/布局；这正是此消融需要检验的因素，不视为无泄漏的 style-only 条件。","",
        "## 四臂逐题配对（原评分冻结）","| Case | 难度 | 方法 | 原任务分 | 严格通过 | 校准分 | VLM | 外观 | 自然度 /4 |","|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        for a in ARMS:
            z=r["methods"][a];p=z.get("strict_pass")
            md.append(f"| {r['pilot']} | {r['difficulty']} | {SHORT[a]} | {fmt(z.get('original_score'))} | {('✓' if p else '✗') if p is not None else 'NA'} | {fmt(z.get('calibrated_score'))} | {fmt(z.get('vlm_score'))} | {fmt(z.get('style_score'))} | {fmt(z.get('naturalness'),1)} |")
    md+=["","## 分组均分（有效数 / 计划数）","| 子集 | 方法 | 出片 | 原任务分 | 通过 | 校准分 | VLM | 外观 | 自然度 /4 |","|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for g in gs:
        def fm(k,n=3):return f"{fmt(g[k+'_mean'],n)} ({g[k+'_n']}/{g['planned']})"
        md.append(f"| {g['difficulty']} | {SHORT[g['method']]} | {g['delivered']}/{g['planned']} | {fm('original_score')} | {g['strict_passed']}/{g['planned']} | {fm('calibrated_score')} | {fm('vlm_score')} | {fm('style_score')} | {fm('naturalness',1)} |")
    md+=["","## 核心问题①：完整原帧的外观与自然度提升（同题有效配对）","| 子集 | 对比基线 | 指标 | n | 旧 | 新 | Δ |","|---|---|---|---:|---:|---:|---:|"]
    for s in stats:
        if s["metric"] not in ("style_score","naturalness"):continue
        md.append(f"| {s['difficulty']} | {SHORT[s['base']]} | {s['metric']} | {s['paired_n']} | {fmt(s['base_mean'])} | {fmt(s['new_mean'])} | {fmt(s['delta'])} |")
    md+=["","## 核心问题②：结构与数量是否被 Pure 布局拉偏？","| 子集 | 对比基线 | 指标 | n | 旧 | 新 | Δ | 好转/持平/变差 |","|---|---|---|---:|---:|---:|---:|---:|"]
    for s in stats:
        if s["metric"] not in ("original_score","calibrated_score","vlm_score"):continue
        md.append(f"| {s['difficulty']} | {SHORT[s['base']]} | {s['metric']} | {s['paired_n']} | {fmt(s['base_mean'])} | {fmt(s['new_mean'])} | {fmt(s['delta'])} | {s['improved']}/{s['equal']}/{s['worse']} |")
    md+=["","逐题对比（负差表示结构退步，不能仅据分差证明复制了原帧布局）：","| Case | 类别 | Δ vs 无参考 | Δ vs 马赛克 | Δ vs Pure | 马赛克通过→不通过 |","|---|---|---:|---:|---:|---|"]
    for z in diffs:
        d=z["task_delta"];md.append(f"| {z['pilot']} | {z['category']} | {fmt(d['vs_no_ref'])} | {fmt(d['vs_mosaic'])} | {fmt(d['vs_pure'])} | {z['strict_lost_vs_mosaic']} |")
    md+=["","### 数量证据（冻结检测结果，非人工判定）","| Case | 方法 | 口径 | 各类目标→检测中位数、正确帧数 | 全部数量正确帧数 |","|---|---|---|---|---:|"]
    for a in evidence["count"]:
        details="; ".join(f"{k}: {v['target']}→{v['median_detected']:g}, {v['exact_frames']}/{a['frame_n']}" for k,v in a["counts"].items())
        md.append(f"| {a['pilot']} | {SHORT[a['method']]} | {a['protocol']} | {details} | {a['all_correct_frames']}/{a['frame_n']} |")
    md+=["","### Hard 原协议分解（复用已存 VGIF/PhyGen 记录）","| Case | 方法 | VGIF dependency-correct / Q | PhyGen Single | Multi | Video |","|---|---|---:|---:|---:|---:|"]
    for a in evidence["hard"]:
        vgif_count=f"{a['dependency_correct']}/{a['question_count']}" if "dependency_correct" in a else "NA"
        md.append(f"| {a['pilot']} | {SHORT[a['method']]} | {vgif_count} | {fmt(a.get('single'),1)} | {fmt(a.get('multi'),1)} | {fmt(a.get('video_naturalness'),1)} |")
    md+=["","### 实测结论（配对差值；不足样本明确注明）"]
    for tier in ("Medium","Hard","All8"):
        u=next(s for s in stats if s["difficulty"]==tier and s["base"]=="v3_style" and s["metric"]=="style_score")
        n=next(s for s in stats if s["difficulty"]==tier and s["base"]=="v3_style" and s["metric"]=="naturalness")
        o=next(s for s in stats if s["difficulty"]==tier and s["base"]=="v3_style" and s["metric"]=="original_score")
        md.append(f"- {tier}：相对马赛克，外观 Δ={fmt(u['delta'])}（n={u['paired_n']}），自然度 Δ={fmt(n['delta'])}（n={n['paired_n']}），结构任务 Δ={fmt(o['delta'])}（n={o['paired_n']}），结构下降 {o['worse']} 题。")
    md+=["","### 边界与清理",*["- "+x for x in summary["limitations"]],f"- 冻结源内容哈希复核：{'PASS' if verify_sources else '待最终核验'}。",f"- 本阶段 GPU 释放：{summary['gpu_release'].get('status','PENDING')}。",f"- 新视频/评测完整性：{v['status']}；缺失项：{v['evaluation_missing']}。","", "### 对比图",*["- "+p for p in pics]]
    (X/"reports/p7_5_report.md").write_text("\n".join(md)+"\n")
    return summary
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--status",default="IN_PROGRESS");p.add_argument("--final",action="store_true");a=p.parse_args();s=build(a.status,a.final,a.final);print(now(),s["status"],s["verification"],flush=True)
