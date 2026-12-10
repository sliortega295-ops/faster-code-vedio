"""Read-only Phase1 audit + final reporting for the explicitly admitted Phase2.
Uses actual frozen score receipts and generated videos; no re-scoring of history.
"""
from common import *
from build_p6_report import build,maybe,mean,fmt
from route_only import combine,calc
import collections,statistics,io
R=X/"reports";P5=X.parent/"20261201-p5-video-first-holdout"
METHOD={"pure":"Pure H3","v2_qwen":"v2 Qwen","v2_closed":"v2 旗舰","v3":"v3.1 B4 Qwen","v3_style":"v3.1 B4 + Self-Style"}
FIELDS=("material_detail","lighting_coherence","naturalness","freedom_from_flat_proxy_artifacts")
def isnum(x):return isinstance(x,(int,float)) and not isinstance(x,bool)
def enrich_rows(rows):
    old={v["id"]:v for v in read(P5/"reports/p5_summary.json")["rows"]}
    for v in rows:
        q=old.get(v["id"])
        if q:
            v["vlm_pass"]=q.get("vlm_pass");v["vlm_status"]=q.get("vlm_status")
            v["original_evaluation_status"]=q.get("objective_status") if v["difficulty"]=="Medium" else q.get("vlm_status")
        else:
            ev=maybe(R/"evaluation"/(v["id"]+".json"));z=ev.get("result",{})
            v["vlm_pass"]=z.get("strict_pass",z.get("pass"));v["vlm_status"]=ev.get("status")
            v["original_evaluation_status"]=maybe(R/"objective"/(v["id"]+".json")).get("status") if v["difficulty"]=="Medium" else ev.get("status")
        st=maybe(R/"style_eval"/(v["id"]+".json"))
        if st.get("status")=="PASS" and v.get("video") and st.get("video_sha256")==v["video"]["sha256"]:
            v["appearance"]=st["result"]
            v["style_score"]=st["result"]["score"]
            v["naturalness"]=st["result"]["naturalness"]
        else:v["appearance"]=None;v["naturalness"]=None
    return rows
def group_rows(rows):
    out=[]
    for tier,n in (("Medium",12),("Hard",8)):
        for meth in ("pure","v2_qwen","v3","v2_closed","v3_style"):
            rs=[r for r in rows if r["difficulty"]==tier and r["method"]==meth]
            if meth=="v3_style" and not rs:continue
            count=len(rs) if meth=="v3_style" else n
            g={"difficulty":tier,"method":meth,"planned":count,"delivered":sum(r["generation_status"]=="PASS" for r in rs)}
            for score,passed,tag in (("original_score","strict_pass","original"),("calibrated_score","calibrated_pass","calibrated"),("vlm_score","vlm_pass","vlm")):
                g.update({tag+"_valid":sum(isnum(r.get(score)) for r in rs),tag+"_mean":mean([r.get(score) for r in rs]),tag+"_passed":sum(r.get(passed) is True for r in rs)})
            for field in ("coding_tokens","coding_seconds","h3_service_seconds","h3_seconds"):
                g[field+"_mean"]=mean([r.get(field) for r in rs]);g[field+"_known"]=sum(isnum(r.get(field)) for r in rs)
            out.append(g)
    return out
def extended_route(rows):
    m=read(X/"configs/route_gate_manifest.json");assert sha(P5/"reports/p5_summary.json")==m["source_p5_summary_sha256"]
    idx={(r["pilot"],r["method"]):r for r in rows};out=[]
    def direct(r,name,gate_tokens=0):
        ps=[r.get("coding_seconds"),r.get("h3_service_seconds")]
        return {"method":name,"pilot":r["pilot"],"difficulty":r["difficulty"],"routed_to":r["method"],"generation_status":r.get("generation_status","NOT_RUN"),"original_score":r.get("original_score"),"strict_pass":r.get("strict_pass"),"calibrated_score":r.get("calibrated_score"),"calibrated_pass":r.get("calibrated_pass"),"coding_tokens":r.get("coding_tokens"),"gate_tokens":gate_tokens,"known_service_seconds":sum(v for v in ps if isnum(v)),"complete_service_seconds":sum(ps) if all(isnum(v) for v in ps) else None,"failure_diff_injected":False}
    for g in m["rows"]:
        pid=g["pilot"];pure=idx[(pid,"pure")]
        assert pure["video"]["sha256"]==g["pure_video_sha256"] and sha(g["gate_source"])==g["gate_sha256"]
        p={**pure,"coding_tokens":0,"coding_seconds":0};out.append(direct(p,"pure"))
        for meth in ("v2_qwen","v3","v2_closed"):
            d=idx.get((pid,meth),{"pilot":pid,"difficulty":pure["difficulty"],"method":meth,"generation_status":"NOT_RUN"})
            out.append(direct(d,"direct_"+meth))
            z=combine(pure,d,g);z["method"]="route_"+meth;out.append(z)
    groups=[]
    for tier in ("Medium","Hard","All20"):
        for name in ("pure","direct_v2_qwen","route_v2_qwen","direct_v3","route_v3","direct_v2_closed","route_v2_closed"):
            rs=[r for r in out if r["method"]==name and (tier=="All20" or tier==r["difficulty"])]
            groups.append({"difficulty":tier,"method":name,**calc(rs)})
    return {"status":"DERIVED" if all(r.get("generation_status") in ("PASS","FAIL","SKIP") for r in out if r["method"]=="direct_v3") else "PARTIAL_DERIVED",
            "definition":"Counterfactual selection of frozen Pure/Direct outputs using exact frozen P5 gate. No Failure-Diff injection, no new routed generation. Costs are observed warm service sums; load amortization excluded; gate tokens separate. NAs retained.",
            "rows":out,"groups":groups}
def styles(rows,m):
    idx={(r["pilot"],r["method"]):r for r in rows};out=[]
    for c in m["style_cases"]:
        pp=c["pilot"];vs={meth:idx.get((pp,meth),{}) for meth in ("pure","v3","v3_style")}
        z={"pilot":pp,"category":c["category"],"difficulty":vs["pure"].get("difficulty"),"methods":{}}
        for meth,r in vs.items():
            z["methods"][meth]={k:r.get(k) for k in ("id","generation_status","original_score","strict_pass","calibrated_score","calibrated_pass","vlm_score","vlm_pass","style_score","naturalness","appearance","video")}
        out.append(z)
    ag=[]
    for metric in ("original_score","calibrated_score","vlm_score","style_score","naturalness"):
        for tier in ("Medium","Hard","All8"):
            v=[]
            for r in out:
                if tier!="All8" and r["difficulty"]!=tier:continue
                q=r["methods"];a,b=q["v3"].get(metric),q["v3_style"].get(metric);p=q["pure"].get(metric)
                if isnum(a) and isnum(b):v.append((a,b,p))
            ag.append({"metric":metric,"difficulty":tier,"paired_n":len(v),"no_style_mean":mean([a for a,b,p in v]),"with_style_mean":mean([b for a,b,p in v]),"paired_delta":mean([b-a for a,b,p in v]),"pure_on_same_pairs_mean":mean([p for a,b,p in v]),"pure_valid_n":sum(isnum(p) for a,b,p in v)})
    return {"rows":out,"paired_statistics":ag}
def validator_audit(m):
    """Diagnostic grouping, no change to prior rule outcomes. Manual interpretations
    are explicit report-only readings of prompt, measure and declared dependency."""
    cases=[];counts=collections.Counter();kinds=collections.Counter()
    for q in m["rows"]:
        f=R/"coding"/f"p6__v3_best4__{q['id']}.json"
        if not f.exists():continue
        r=read(f);d=r.get("dual_ruler") or {};v=r.get("selected_validation") or {}
        if not d.get("both_pass") or r.get("accepted"):continue
        exfile=Path(v["fitted_ir"]["path"]).parent/"extended.json";meta=read(exfile.parent/"lower_meta.json")
        ex=read(exfile);ems={e["id"]:e for e in meta["events"]};issues=[]
        for e in ex["errors"]:
            code=e["code"];kind=code.split(":")[0];cat="other_extended_check";note=""
            event=ems.get(e.get("id",code.split(":")[-1]),{})
            if kind=="event_order":
                reason=e.get("reason","")
                if reason in ("self dependency","unknown temporal event ID"):
                    cat="annotation_dependency";note="Invalid self-authored dependency, not evidence of physical failure."
                elif reason=="observed successor begins before predecessor":
                    prev=ems.get(e.get("resolved_event"),{})
                    if event.get("kind") in ("motion","flight","bounce") and prev.get("kind")=="contact":
                        cat="motion_before_contact_annotation";note="Motion is observed before contact; check prompt rather than treating an authored reversed dependency as physical inversion."
                    else:cat="observed_order_disagreement";note="Physical interpretation requires checking the original prompt; recorded onset disagreement is real."
                else:cat="unobservable_dependency"
            elif kind=="event_signal":
                ch=e.get("readable_change_frames")
                if isnum(ch) and 0<ch<8:cat="short_readable_event";note="Actual change exists but misses 8-frame readable-change heuristic."
                elif isnum(e.get("signed_px")) and isnum(e.get("net_peak_px")) and e["net_peak_px"]>=12:cat="signed_motion_heuristic";note="Substantial peak movement but insufficient final signed displacement; may penalize return/oscillation."
                elif isnum(e.get("net_peak_px")) and e["net_peak_px"]<12:cat="weak_observed_motion";note="Whole-subject net motion is very small; possible true action deficiency or fine-grained motion not represented by root centroid."
                else:cat="measured_event_signal_missing";note="Recorded required action/contact/change evidence insufficient."
            elif kind=="framing48":cat="extra_48px_threshold";note="Old bandwidth passed; extension's 48px recommended minimum is stricter."
            elif kind in ("contrast","adjacent_contrast","layout"):cat="additional_geometry_or_contrast"
            counts[cat]+=1;kinds[kind]+=1
            issues.append({"category":cat,"code":code,"note":note,"event":event,"measure":e})
        cases.append({"pilot":q["id"],"difficulty":q["difficulty"],"prompt":q["prompt"],"selected_receipt_sha256":sha(f),"extended_receipt_sha256":sha(exfile),"old_dual_pass":True,"extension_pass":False,"issues":issues})
    # Prompt-grounded interpretations for the already audited examples, used ONLY
    # in the report. Nothing is injected into compilation or scoring.
    notes={
      "phy_026":"球的下落和碰撞可见；弹性形变 5 帧，低于扩展尺 8 帧；throw after throw 是自依赖。短碰撞形变的合理性需看最终视频，不应等同真实物理失败。",
      "phy_028":"提示词是先投球再触地；记录 throw 起始 1 帧、impact 24 帧，实际顺序符合文字，错误来自自编 throw after impact。",
      "phy_131":"蛋先飞向石头再碰撞，hurl 第 1 帧、collide 第 48 帧；实际顺序符合文字，依赖声明反了。",
      "tc_motion_0163":"提示词明确先下落后落地；drop 第 1 帧、land 第 44 帧，实际顺序符合文字，drop after land 是标注反向。",
      "tc_count_0074":"三架飞机飞行，fly after fly 属于自依赖；不能仅据此判定三架飞机的动作失真。",
      "tc_count_0109":"画画需要局部肢体/笔触动作，root 净位移仅 1.5662px、世界位移 .0095、旋转 3.9667°；可疑真实动作不足，也说明整体质心不是局部动作的完备指标。",
      "tc_spatial_0103":"文字要求气球浮在羊下，不要求全程净向上。peak 33.9878px、末端 signed 0.5869px，净向上阈值误伤往返漂浮。"
    }
    interpretations={"phy_026":"mixed_short_event_and_annotation","phy_028":"metadata_reversed_dependency","phy_131":"metadata_reversed_dependency","tc_motion_0163":"metadata_reversed_dependency","tc_count_0074":"metadata_self_dependency","tc_count_0109":"weak_action_or_centroid_limitation","tc_spatial_0103":"signed_motion_heuristic"}
    for r in cases:
        if r["pilot"] in notes:r["prompt_grounded_manual_interpretation"]=notes[r["pilot"]]
        r["prompt_grounded_case_class"]=interpretations.get(r["pilot"],"needs_prompt_review")
    manual_counts=dict(collections.Counter(r["prompt_grounded_case_class"] for r in cases))
    return {"status":"PASS","prompt_grounded_case_counts":manual_counts,"scope":"B4 selected candidates with old world+projection PASS and extended FAIL; all24 plus P5_20 separated","cases":cases,"case_count":len(cases),"P5_20_case_count":sum(r["difficulty"]!="E0" for r in cases),"error_counts_by_category":dict(counts),"error_counts_by_rule":dict(kinds),
            "interpretation_boundary":"Observed signal/annotation evidence, not a complete physical solver; category counts are errors, may overlap within a case. No threshold or Phase1 receipt changed."}
def frames(v,inds,size):
    from PIL import Image
    assert sha(v["path"])==v["sha256"]
    w,h=size;select="select="+"+".join(f"eq(n\\,{i})" for i in inds)+f",scale={w}:{h}:flags=lanczos"
    b=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","1","-i",v["path"],"-an","-vf",select,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    assert len(b)==w*h*3*len(inds),(len(b),v["path"])
    return [Image.frombytes("RGB",(w,h),b[i*w*h*3:(i+1)*w*h*3]) for i in range(len(inds))]
def style_figures(st,m):
    from PIL import Image,ImageDraw,ImageFont
    out=X/"artifacts/figures";out.mkdir(exist_ok=True,parents=True)
    def font(n,bold=False):
        try:return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",n)
        except OSError:return ImageFont.load_default()
    f14,f18,f22,f28=font(14),font(18),font(22,True),font(28,True)
    def label(dr,xy,s,f=f18,color="#172a43"):dr.text(xy,s,font=f,fill=color)
    def draw_image(img,dr,v,xy,inds,wh):
        if v:
            for i,tile in enumerate(frames(v,inds,wh)):img.paste(tile,(xy[0]+i*(wh[0]+12),xy[1]))
        else:
            dr.rectangle([xy[0],xy[1],xy[0]+len(inds)*(wh[0]+12)-12,xy[1]+wh[1]],fill="#e9edf2")
            label(dr,(xy[0]+12,xy[1]+12),"NOT DELIVERED",f18)
    paths=[];overview=Image.new("RGB",(1550,100+len(st["rows"])*220),"#f4f7fb");d=ImageDraw.Draw(overview)
    label(d,(20,12),"Self-Style-Ref — paired actual H3 output frames",f28)
    for i,a in enumerate(("PURE H3","v3.1 B4","v3.1 + STYLE","STYLE-ONLY INPUT")):label(d,(190+i*335,52),a,f18)
    for k,q in enumerate(st["rows"]):
        pid=q["pilot"];methods=q["methods"];y=92+k*220
        label(d,(12,y+8),pid,f18);label(d,(12,y+34),q["category"],f14)
        pth=X/"artifacts/style_ref"/pid/"style_only.png"
        for i,meth in enumerate(("pure","v3","v3_style")):
            r=methods[meth];v=r.get("video")
            if v:draw_image(overview,d,v,(190+i*335,y+32),[62],(320,181))
            else:label(d,(190+i*335,y+62),"NOT DELIVERED",f18)
            label(d,(190+i*335,y+6),f"task {fmt(r.get('original_score'))} | style {fmt(r.get('style_score'))}",f14)
        if pth.exists():
            im=Image.open(pth).convert("RGB");im=im.resize((320,181));overview.paste(im,(1195,y+32))
        # Per-case full three-frame storyboard with inputs as its own row.
        W,H=1740,1520;im=Image.new("RGB",(W,H),"#f4f7fb");dr=ImageDraw.Draw(im);wh=(480,272);left=248
        label(dr,(20,14),pid+" — same prompt, seed=42, H3 20 steps",f28)
        label(dr,(20,51),"Video proxy kept for steps 1–5; style image kept for all 20 when enabled.",f18)
        for j,n in enumerate(("frame 0 | 0.00 s","frame 62 | 2.58 s","frame 123 | 5.13 s")):label(dr,(left+j*(wh[0]+12),79),n,f18)
        coding=maybe(R/"coding"/f"p6__v3_best4__{pid}.json");proxy=coding.get("proxy")
        for i,(meth,name,v) in enumerate((("proxy","BAM-4D proxy",proxy),("pure","Pure H3",methods["pure"].get("video")),("v3","v3.1 / no style",methods["v3"].get("video")),("v3_style","v3.1 / style",methods["v3_style"].get("video")))):
            yy=111+i*350;dr.rounded_rectangle([12,yy-6,W-12,yy+306],radius=12,fill="#ffffff",outline="#c9d5e6")
            label(dr,(24,yy+8),name,f22)
            if meth!="proxy":
                r=methods[meth];label(dr,(24,yy+43),"Task: "+fmt(r.get("original_score")),f18);label(dr,(24,yy+71),"Cal: "+fmt(r.get("calibrated_score")),f18);label(dr,(24,yy+99),"Style: "+fmt(r.get("style_score")),f18);label(dr,(24,yy+127),"Naturalness: "+fmt(r.get("naturalness"),1)+"/4",f18)
            else:label(dr,(24,yy+43),"Frozen B4 geometry",f14)
            draw_image(im,dr,v,(left,yy+10),[0,62,123],wh)
        f=out/f"p65_style_{pid}.png";im.save(f,optimize=True);paths.append(str(f))
    f=out/"p65_style_overview.png";overview.save(f,optimize=True);paths.append(str(f));return paths
def report(figures=False):
    # Frozen builder writes the canonical Phase1 and initial Phase2 tables first.
    s=build(figures);assert s is not None;m=read(X/"configs/p6_manifest.json")
    adm=maybe(R/"phase2_admission.json");rows=enrich_rows(s["phase2_rows"]);groups=group_rows(rows);route=extended_route(rows);st=styles(rows,m);au=validator_audit(m)
    write(R/"phase2_validator_audit.json",au);write(R/"phase2_route_only.json",route);write(R/"phase2_style_pairs.json",st)
    if adm:
        assert sha(R/"phase2_gate.json")==adm["original_gate_sha256"]
        from p65_phase2_override import verify_original
        verify_original(adm)
    cleanup=maybe(R/"cleanup.json")
    if adm and cleanup.get("at","")<adm["at"]:cleanup={"status":"PENDING","note":"prior PASS cleanup belongs to Phase1, not this run"}
    s.update(phase2_admission={k:v for k,v in adm.items() if k not in ("phase1_receipt_hashes",)},phase2_gate_original_unchanged=bool(adm),phase2_rows=rows,phase2_main_groups=groups,route_only=route,style_pairs=st,validator_audit=au,phase2_verification=maybe(R/"phase2_verification.json"),phase2_cleanup=cleanup)
    if figures and any(z["methods"]["v3_style"].get("video") for z in st["rows"]):
        s["figures"]=sorted(set(s.get("figures",[])+style_figures(st,m)))
    lines=["","## P6.5 Phase 2 显式准入与最终同口径补充表",
           f"- 原科学门槛：**{s.get('phase2_gate',{}).get('status','NOT_RUN')}**。显式用户准入：**{adm.get('status','NOT_ADMITTED')}**。原 gate SHA-256：`{adm.get('original_gate_sha256','—')}`，原 Phase 1 指标及 gate 未改写。",
           "- 本轮是探索性端到端验证，并非宣称原 ≥80% 扩展尺门槛已通过。",
           "- Medium 主分为冻结原检测/跟踪；校准分独立报告；VLM 是原 prompt-only 盲评。Hard 主分和 VLM 为冻结 VGIF / PhyGen 协议适配，不能视为独立两次评测。",
           "","| 难度 | 方法 | 出片 | 原分 (有效数) | 原严格通过 | 校准分 (有效数) | 校准通过 | VLM 分 (有效数) | 平均 Coding token | 平均 Coding 秒 | 平均 H3 暖秒 |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in groups:
        n=g["planned"];c="—" if g["difficulty"]=="Hard" else f"{fmt(g['calibrated_mean'])} ({g['calibrated_valid']}/{n})";cp="—" if g["difficulty"]=="Hard" else f"{g['calibrated_passed']}/{n}"
        lines.append(f"| {g['difficulty']} | {METHOD[g['method']]} | {g['delivered']}/{n} | {fmt(g['original_mean'])} ({g['original_valid']}/{n}) | {g['original_passed']}/{n} | {c} | {cp} | {fmt(g['vlm_mean'])} ({g['vlm_valid']}/{n}) | {fmt(g['coding_tokens_mean'],0)} | {fmt(g['coding_seconds_mean'],1)} | {fmt(g['h3_service_seconds_mean'],1)} |")
    lines+=["","### 无 Failure-Diff 的 Route-only 完整对照","冻结 P5 gate 的反事实选择，非重新生成；通过则保留原 Pure，不通过则选 Direct。Gate token 单列，暖服务秒含首轮 Pure、Gate、Coding+proxy、纠偏 H3（仅对路由组）。未交付或无效评测不填零。",
      "| 难度 | 方法 | 有效原分 | 原均分 | 严格通过 | 校准分(有效数) | 保留 Pure | 已知 Coding tokens(覆盖) | Gate tokens(覆盖) | 完整暖服务秒(覆盖) |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in route["groups"]:
        n=g["n"];lines.append(f"| {g['difficulty']} | {g['method']} | {g['valid_score_n']}/{n} | {fmt(g['mean_score'])} | {g['strict_pass_n']}/{n} | {fmt(g['calibrated_mean'])} ({g['calibrated_n']}/{n}) | {g['pure_retained_n']} | {g['known_coding_tokens_sum']} ({g['coding_known_n']}/{n}) | {g['known_gate_tokens_sum']} ({g['gate_tokens_known_n']}/{n}) | {fmt(g['complete_service_sum'],1)} ({g['complete_service_n']}/{n}) |")
    lines+=["","### Self-Style-Ref：8 题三方成对真实结果","写实外观 = 材质、光照一致性、自然度、无扁平代理伪影四项的 0–4 平均归一化；自然度单独保留 0–4。Style-only 图来自失败 Pure 成片打乱 patch 后模糊，仍可能有局部语义残留。","| Case | 方法 | 原主分 | 校准分 | VLM | 外观 | 自然度 /4 |","|---|---|---:|---:|---:|---:|---:|"]
    for q in st["rows"]:
        for meth,r in q["methods"].items():lines.append(f"| {q['pilot']} | {METHOD[meth]} | {fmt(r.get('original_score'))} | {fmt(r.get('calibrated_score'))} | {fmt(r.get('vlm_score'))} | {fmt(r.get('style_score'))} | {fmt(r.get('naturalness'),1)} |")
    lines+=["","| 指标 | 子集 | 有效成对 | 无风格 | 有风格 | Δ 有−无 | Pure 同对 |","|---|---|---:|---:|---:|---:|---:|"]
    for g in st["paired_statistics"]:
        if g["paired_n"]:lines.append(f"| {g['metric']} | {g['difficulty']} | {g['paired_n']} | {fmt(g['no_style_mean'])} | {fmt(g['with_style_mean'])} | {fmt(g['paired_delta'])} | {fmt(g['pure_on_same_pairs_mean'])} |")
    lines+=["","### B4 旧双尺 PASS / 扩展尺 FAIL：真实错误审计",f"共 {au['case_count']} 题（P5 20题子集 {au['P5_20_case_count']}），错误可在同题重叠；规则错误分布：`{au['error_counts_by_category']}`。按原 prompt 复核的题级解释：`{au['prompt_grounded_case_counts']}`。",
       "| 题目 | 实际校验证据 | 解释 |","|---|---|---|"]
    for r in au["cases"]:
        cells=[]
        for e in r["issues"]:
            z=e["measure"];vals={k:z[k] for k in ("reason","after","predecessor_onset_frame","successor_onset_frame","net_peak_px","signed_px","readable_change_frames","diameter","world_move","rotation_deg") if k in z}
            cells.append(e["code"]+" "+json.dumps(vals,ensure_ascii=False))
        lines.append(f"| {r['pilot']} | {'; '.join(cells)} | {r.get('prompt_grounded_manual_interpretation','; '.join(e['note'] for e in r['issues']))} |")
    lines+=["","真实信号不足与自编事件标注/启发式阈值需分开。以上为实际规则与原 prompt 的审计，不修改旧校验，也不声称通过者具备完整物理正确性。", "", "### 验证与清理",f"- 端到端验证：{s['phase2_verification'].get('status','NOT_RUN')}；出片 {s['phase2_verification'].get('delivered','—')}/{s['phase2_verification'].get('planned',28)}。",f"- 自有 GPU 清理：{s['phase2_cleanup'].get('status','PENDING')}。GPU6 永远排除。"]
    if figures:lines.extend(["","### 可视化",[p for p in s["figures"] if "p65_style" in p] and "\n".join("- "+p for p in s["figures"] if "p65_style" in p) or "尚无正式风格视频。"])
    f=R/"p6_5_report.md";txt=f.read_text();tmp=f.with_suffix(".phase2.partial.md");tmp.write_text(txt+"\n".join(lines)+"\n");tmp.replace(f)
    write(R/"p6_5_summary.json",s)
    return s
if __name__=="__main__":
    import sys
    report("--figures" in sys.argv)
