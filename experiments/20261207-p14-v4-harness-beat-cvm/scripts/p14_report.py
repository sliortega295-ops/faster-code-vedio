"""CPU-only reporting; no historical reruns, no selection using final scores."""
from common import *
import csv,math,statistics as st,collections,textwrap
import numpy as np
from PIL import Image,ImageFont,ImageDraw
R=X/"reports";F=X/"artifacts/figures";M=read(X/"configs/p14_manifest.json")
NAMES={"pure":"Pure H3","v3":"BAM v3.1","v32_final":"BAM v3.2 + mosaic","cvm_qwen_medium":"CVM-Qwen + mosaic","v4":"BAM v4 + mosaic"}
MAIN=("pure","v32_final","cvm_qwen_medium","v4")
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(xs):
    z=[x for x in xs if num(x)];return st.mean(z) if z else None
def fmt(x,d=3):return f"{x:.{d}f}" if num(x) else "NA"
def rate(x):return fmt(100*x,1)+"%" if num(x) else "NA"
def val(z):return z.get("strict_pass",z.get("pass"))
def rr(p,video=None):
    z=load(p)
    if z.get("status")!="PASS":return None
    if video:assert z.get("video_sha256")==video["sha256"],p
    return z["result"]
def iou(a,b):
    area=lambda q:max(0,q[2]-q[0])*max(0,q[3]-q[1])
    ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]);return ov/max(1e-18,area(a)+area(b)-ov)
def independent(z,e):
    """Exactly P13's frozen spatial independent-box sensitivity, not primary score."""
    if not z:return {"score":None,"strict_pass":None}
    if e.get("spatial") is None:return {"score":z["score"],"strict_pass":z["strict_pass"],"applicable":False}
    a,b=e["object_1"],e["object_2"];h,w=z["shape"][1:3];fs=[]
    for x in z["frames"]:
        aa,bb=x["boxes"][a],x["boxes"][b];cand=[]
        for u in aa:
            au=u["box"]
            for v in bb:
                bv=v["box"];ov=iou(au,bv);dx=((au[0]+au[2])-(bv[0]+bv[2]))/(2*w);dy=((au[1]+au[3])-(bv[1]+bv[3]))/(2*h)
                rel=("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
                if rel==e["spatial"] and ov<.5:cand.append((.5*(1-ov)+.25*(u["confidence"]+v["confidence"]),ov))
        best=max(cand) if cand else None;fs.append((bool(best),.4+.6*(1-best[1]) if best else .4 if aa and bb else .2 if aa or bb else 0.))
    return {"score":mean([v for _,v in fs]),"strict_pass":sum(x for x,_ in fs)>=12,"independent_frames":sum(x for x,_ in fs),"applicable":True,"threshold":"IoU<0.5; frozen original relation formula"}
def numeric(x):
    try:return float(x) if x not in (None,"") else None
    except (TypeError,ValueError):return None
def old(case,key):
    b=case["baselines"].get(key)
    if not b:return None
    s=b["scores"];out={"generation_status":s.get("generation_status"),"original_score":s.get("original_score"),"strict_pass":s.get("strict_pass"),"calibrated_score":s.get("calibrated_score"),"calibrated_pass":s.get("calibrated_pass"),"vlm_score":s.get("vlm_score"),"vlm_pass":s.get("vlm_pass"),"appearance":s.get("style_score"),"naturalness":s.get("naturalness"),"video":b.get("video"),"proxy":b.get("proxy"),"h3_service_s":s.get("h3_service_seconds"),"h3_generation_s":s.get("h3_generation_seconds"),"coding_tokens":s.get("coding_tokens"),"coding_wall_s":s.get("coding_seconds")}
    if out["video"]:assert sha(out["video"]["path"])==out["video"]["sha256"]
    if case["difficulty"]=="Medium" and b.get("evaluation_receipts",{}).get("objective"):
        z=rr(b["evaluation_receipts"]["objective"]["path"],out["video"]);assert z["score"]==s["original_score"]
        e=read(case["entry_path"]);q=independent(z,e);out.update(independent_box_score=q["score"],independent_box_pass=q["strict_pass"],independent_box_details=q)
    l=b.get("latency",{})
    if key=="cvm_qwen_medium":
        out.update(coding_tokens=numeric(l.get("coding_tokens_known")),token_input=numeric(l.get("token_input")),token_output=numeric(l.get("token_output")),token_cached=numeric(l.get("token_cached")),token_reasoning=numeric(l.get("token_reasoning_known")),coding_wall_s=numeric(l.get("active_worker_wall_s")),coding_llm_s=numeric(l.get("llm_recorded_request_wall_s")),proxy_cpu_wall_s=numeric(l.get("cpu_render_wall_s")),coding_other_s=numeric(l.get("other_active_wait_and_overhead_s")),source_pure_h3_s=numeric(l.get("source_pure_h3_s")),service_sum_s=numeric(l.get("paired_observed_active_service_sum_s")),coding_status=l.get("coding_status"),timing_basis="P9 supervision corrected active worker wall, disjoint component accounting")
    elif key=="v32_final":
        out.update(coding_tokens=sum(l.get(x) or 0 for x in ("token_input","token_output")),token_input=l.get("token_input"),token_output=l.get("token_output"),token_cached=l.get("token_cached"),token_reasoning=l.get("token_reasoning"),coding_wall_s=l.get("historic_coding_wall_s"),coding_llm_s=l.get("coding_llm_critical_s"),proxy_cpu_wall_s=l.get("proxy_cpu_wall_s"),source_pure_h3_s=l.get("source_pure_h3_s"),gate_validation_s=l.get("gate_validation_s"),service_sum_s=l.get("known_pipeline_service_s"),timing_basis="P8 frozen logical critical-path service components")
    elif key=="pure":out.update(coding_tokens=0,coding_wall_s=0.,service_sum_s=out["h3_service_s"],timing_basis="frozen Pure native service")
    return out
def new(case,j,version):
    pid=case["id"];c=read(R/"coding"/version/(pid+".json"));r=load(j["receipt"]);v=r.get("worker",{}).get("video") if r.get("status")=="PASS" else None
    if v:assert sha(v["path"])==v["sha256"]
    ev=rr(R/"evaluation"/(j["id"]+".json"),v) if v else None
    style=rr(R/"style_eval"/(j["id"]+".json"),v) if v else None
    op=rr(R/"objective"/(j["id"]+".json"),v) if v and case["difficulty"]=="Medium" else None
    cal=rr(R/"objective_calibrated"/(j["id"]+".json"),v) if v and case["difficulty"]=="Medium" else None
    score=op if case["difficulty"]=="Medium" else ev
    indep=independent(op,read(case["entry_path"])) if op else {}
    w=r.get("worker",{});cost=c["coding_cost"];timing=c["timing"]
    b=case["baselines"]["v32_final"]["latency"];src=b.get("source_pure_h3_s");sty=b.get("style_preprocess_s")
    # New active wall is measured (concurrent calls already overlap). For an
    # interrupted/resumed case list interval-union and current execution separately;
    # use the explicit service union lower bound rather than silently lose prior cost.
    cw=c["coding_wall_seconds"];accounted=max(cw,timing["llm_cpu_union_s"])
    h3=w.get("service_seconds")
    service=sum(x for x in (accounted,src,sty,h3) if num(x)) if h3 is not None else None
    return {"generation_status":r.get("status","MISSING"),"coding_status":c["status"],"original_score":score.get("score") if score else None,"strict_pass":val(score) if score else None,"calibrated_score":cal.get("score") if cal else None,"calibrated_pass":val(cal) if cal else None,"independent_box_score":indep.get("score"),"independent_box_pass":indep.get("strict_pass"),"independent_box_details":indep,"vlm_score":ev.get("score") if ev else None,"vlm_pass":val(ev) if ev else None,"appearance":style.get("score") if style else None,"naturalness":style.get("naturalness") if style else None,"video":v,"proxy":c.get("proxy"),"fitted_ir":c.get("final_ir"),"coding_tokens":cost["total_tokens"],"coding_tokens_all_in_known":c.get("all_including_v40_cost",cost)["total_tokens"],"all_in_usage":c.get("all_including_v40_cost",cost),"new_request_cost":c.get("new_request_cost"),"reused_initial_cost":c.get("reused_initial_cost"),"token_input":cost["input_tokens"],"token_output":cost["output_tokens"],"token_cached":cost["cached_input_tokens"],"token_reasoning":cost["reasoning_tokens"],"token_coverage":cost["coverage"],"token_calls":cost["calls"],"complete_usage":cost["complete_usage"],"coding_wall_s":accounted,"coding_current_plus_reused_wall_s":cw,"coding_llm_s":timing["llm_union_s"],"coding_cpu_union_s":timing["cpu_union_s"],"coding_llm_cpu_overlap_s":timing["overlap_s"],"coding_other_s":max(0,accounted-timing["llm_cpu_union_s"]),"proxy_cpu_wall_s":c.get("proxy_cpu_wall_s"),"gate_validation_s":None,"source_pure_h3_s":src,"style_preprocess_s":sty,"h3_service_s":h3,"h3_generation_s":w.get("generation_seconds"),"h3_peak_vram_mib":w.get("torch_peak",{}).get("allocated_mib"),"service_sum_s":service,"timing_basis":"measured current wall with explicit recorded LLM/CPU interval unions; max(current, union) on resume; source Pure from frozen P8, downstream resident service incl amortized movement; not concurrent end-to-end stage runtime","directional_measures":c["selected_validation"].get("directional_measures",[]),"dual_pass":c["selected_validation"].get("dual_pass"),"gate_pass":c["gate_pass"],"blind_proxy":c["blind"].get("result"),"audit_issue":c.get("semantic",{}).get("audit"),"visual_patch_accepted":c.get("semantic",{}).get("accepted"),"visual_patch_rejection":c.get("semantic",{}).get("rejection_reasons"),"symbolic_diagnostics":c["selected_validation"].get("diagnostics"),"original_evaluation_evidence":({k:op[k] for k in ("failure_diff","strict_frame_fraction","direction_correct_fraction","background_tracks","objects","detected_frames") if k in op} if op else {k:ev[k] for k in ("failure_tags","objective","raw_correct","dependency_correct","question_count","raw_mean_0_3","single","multi","video_choice") if k in ev} if ev else {}),"final_review_reason":ev.get("reason") if ev else None,"appearance_reason":style.get("reason") if style else None,"calibrated_tracking_valid":cal.get("tracking_valid") if cal else None,"proxy_review_cost":c["blind"].get("cost"),"coding_receipt":str(R/"coding"/version/(pid+".json")),"mosaic_sha256":j["style_ref"]["sha256"],"reference_policy":w.get("reference_policy"),"scheduler":w.get("scheduler"),"delivery":c.get("delivery")}
def category(c):
    if c["difficulty"]=="Hard":return c["benchmark"]
    return {"spatial_relationships":"Spatial","motion_binding":"Motion","generative_numeracy":"Count"}[c["category"]]
def aggregate(rows,method):
    q=[r["methods"][method] for r in rows if r["methods"].get(method) is not None]
    if not q:return None
    score=[z["original_score"] for z in q if num(z["original_score"])]
    out={"n":len(q),"delivered":sum(z["generation_status"]=="PASS" for z in q),"valid_score_n":len(score),"valid_score_mean":mean(score),"delivery_adjusted_score":sum(score)/len(q),"strict_pass":sum(z["strict_pass"] is True for z in q),"independent_box_passes":sum(z.get("independent_box_pass") is True for z in q),"independent_box_known":sum(type(z.get("independent_box_pass")) is bool for z in q)}
    for k in ("calibrated_score","independent_box_score","vlm_score","appearance","naturalness","coding_tokens","coding_tokens_all_in_known","token_input","token_output","token_cached","token_reasoning","coding_wall_s","coding_llm_s","proxy_cpu_wall_s","coding_other_s","source_pure_h3_s","h3_service_s","service_sum_s"):
        xs=[z.get(k) for z in q if num(z.get(k))];out[k+"_mean"]=mean(xs);out[k+"_n"]=len(xs)
    return out
def paired(rows,a,b,key):
    q=[(r["methods"][a].get(key),r["methods"][b].get(key)) for r in rows if r["methods"].get(a) is not None and r["methods"].get(b) is not None]
    q=[(x,y) for x,y in q if num(x) and num(y)]
    if not q:return {"n":0,"base":None,"new":None,"delta":None,"ci95":None}
    ds=np.array([y-x for x,y in q]);rng=np.random.default_rng(42);bs=ds[rng.integers(len(ds),size=(10000,len(ds)))].mean(1)
    return {"n":len(q),"base":mean([x for x,y in q]),"new":mean([y for x,y in q]),"delta":float(ds.mean()),"ci95":[float(x) for x in np.percentile(bs,[2.5,97.5])],"wins":int((ds>1e-9).sum()),"ties":int((abs(ds)<=1e-9).sum()),"losses":int((ds< -1e-9).sum())}
def integrity():
    fs=read(X/"configs/read_only_sha256.json")
    bad=[p for p,z in fs.items() if not Path(p).is_file() or sha(p)!=z["sha256"]]
    drift=[]
    for z in M["model_stats"]:
        p=Path(z["path"])
        if not p.exists() or p.stat().st_size!=z["size"] or p.stat().st_mtime_ns!=z["mtime_ns"]:drift.append(str(p))
    # Frozen detector weights are verified physically, not just copied metadata.
    weightcheck=[]
    for line in (X/"configs/objective_weights.sha256").read_text().splitlines():
        if not line.strip():continue
        dig,p=line.split(maxsplit=1);p=p.strip().lstrip("*")
        # The frozen manifest uses absolute paths.
        pp=Path(p)
        if not pp.is_absolute():pp=D/pp
        actual=sha(pp) if pp.is_file() else None;weightcheck.append({"path":str(pp),"expected":dig,"actual":actual,"match":actual==dig})
    z={"status":"PASS" if not bad and not drift and all(x["match"] for x in weightcheck) else "FAIL","historical_files":len(fs),"changed":bad,"model_stat_changes":drift,"objective_weight_sha256":weightcheck,"at":now()}
    write(R/"input_integrity_final.json",z);return z
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def get_frame(v,f):
    assert sha(v["path"])==v["sha256"]
    return Image.fromarray(frames(v["path"],[f])[0])
def final_grid(rows):
    LW=385;CW=418;RH=263;HEAD=100;W=LW+4*CW+30;H=HEAD+RH*len(rows)+40
    im=Image.new("RGB",(W,H),"#f0f4f9");d=ImageDraw.Draw(im)
    d.text((15,8),"P14 | Matched final H3: Pure / v3.2 / CVM-Qwen / BAM v4",font=font(28,True),fill="#18344d")
    d.text((16,45),"Frame 62 from actual encoded outputs. Same original prompts, seed42; matched Full20-Mosaic for code-controlled arms.",font=font(16),fill="#4a6481")
    for j,key in enumerate(MAIN):d.text((LW+j*CW+8,77),NAMES[key],font=font(18,True),fill="#274c6b")
    for i,r in enumerate(rows):
        y=HEAD+i*RH;d.rounded_rectangle((7,y,LW-4,y+RH-7),10,fill="white",outline="#d4dfe8")
        d.text((17,y+9),r["task"]+" · "+r["group"],font=font(18,True),fill="#18344d")
        lines=textwrap.wrap(r["prompt"].strip(),41)
        if len(lines)>8:lines=lines[:8];lines[-1]=lines[-1][:38]+"..."
        for k,ln in enumerate(lines):d.text((17,y+42+k*20),ln,font=font(15),fill="#536b80")
        for j,key in enumerate(MAIN):
            x=LW+j*CW+5;d.rounded_rectangle((x,y,x+CW-7,y+RH-7),7,fill="white",outline="#d7e0e8");z=r["methods"].get(key)
            if not z or not z.get("video"):
                d.text((x+16,y+100),"NOT RUN" if z is None else "NO DELIVERED VIDEO",font=font(19,True),fill="#aa4c4e");continue
            q=get_frame(z["video"],62);q.thumbnail((CW-16,231));im.paste(q,(x+4,y+4))
            d.text((x+7,y+235),f"Task {fmt(z.get('original_score'))}  | App {fmt(z.get('appearance'))}  | Nat {fmt(z.get('naturalness'),1)}/4",font=font(14,True),fill="#315575")
    d.text((15,H-30),"NA is missing/not applicable, never a fabricated evaluation. CVM has no matched Hard arm; one Medium coding failure retained.",font=font(15),fill="#4c6780")
    im.save(F/"p14_v4_vs_cvm_final.png")
def failure_grid(rows):
    q=[r for r in rows if r["methods"]["v4"].get("strict_pass") is not True or r["methods"]["v4"].get("gate_pass") is False]
    if not q:return
    LW=340;CW=315;RH=215;HEAD=85;W=LW+6*CW+20;H=HEAD+len(q)*RH+35
    im=Image.new("RGB",(W,H),"#edf3fa");d=ImageDraw.Draw(im);d.text((16,8),"P14 failure audit | Actual proxy and final frames at three times",font=font(25,True),fill="#203e56")
    for j,k in enumerate(("Proxy f0","Proxy f62","Proxy f123","Final f0","Final f62","Final f123")):d.text((LW+j*CW+6,55),k,font=font(16,True),fill="#2d5277")
    for i,r in enumerate(q):
        z=r["methods"]["v4"];y=HEAD+i*RH;d.rounded_rectangle((6,y,LW-4,y+RH-5),8,fill="white",outline="#d0dce8");d.text((14,y+7),r["task"],font=font(17,True),fill="#20344b")
        for k,ln in enumerate(textwrap.wrap(r["prompt"].strip(),39)[:5]):d.text((14,y+32+k*17),ln,font=font(13),fill="#516b80")
        d.text((14,y+146),f"Proxy blind {fmt((z.get('blind_proxy') or {}).get('score'))}",font=font(14),fill="#315575");d.text((14,y+168),f"Final score {fmt(z.get('original_score'))}",font=font(14,True),fill="#a93845")
        for j,(v,f) in enumerate([(z.get("proxy"),f) for f in (0,62,123)]+[(z.get("video"),f) for f in (0,62,123)]):
            x=LW+j*CW+3;d.rounded_rectangle((x,y,x+CW-5,y+RH-5),5,fill="white",outline="#d0dce8")
            if v:im_=get_frame(v,f);im_.thumbnail((CW-12,199));im.paste(im_,(x+3,y+5))
            else:d.text((x+10,y+90),"NO VIDEO",font=font(17,True),fill="#a64b50")
    d.text((16,H-25),"Visual evidence complements, but does not replace, frozen objective/VLM scores.",font=font(14),fill="#4f667f");im.save(F/"p14_failure_audit_grid.png")
def write_csv(rows):
    flat=[]
    for r in rows:
        for key,z in r["methods"].items():
            if z is None:continue
            a={"task":r["task"],"difficulty":r["difficulty"],"group":r["group"],"method":key}
            for k,v in z.items():
                a[k]=json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v
            flat.append(a)
    fields=list(dict.fromkeys(k for x in flat for k in x));p=R/"p14_per_task.csv"
    with p.open("w",newline="") as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(flat)
def report(S):
    rows=S["rows"];A=S["groups"];T=S["targets"];phase=S["phase1"]
    lines=["# Stage P14 — Failure-driven BAM-4D v4 (matched mosaic)","**Stage status: "+S["status"]+"; scientific targets evaluated separately.**",f"Version: {S['version']}, same frozen 12 Medium + 8 Hard, Qwen3.8-27B, H3 20-step keep=5 seed42. All modern-control arms share exact P8/P9 Full20 mosaic bytes.","## 1. General-purpose changes and CPU proof","- Reserved support sentinel canonicalization; ambient role normalization and foreground-only camera fitting; no unknown-template fallback; explicit 2–8-part composites, generic chair-like/biped/quadruped/wheeled families and independent child spin; raw and background-relative direction ≥15%; contrast-preserving Lambert + P10-style deterministic procedural texture with no PBR/shadow maps.","- B4 costs include all four candidates, all attempted repair calls and semantic audit. Up to 2 zero-image stateless repairs + one current-frame audit and at most one visual repair; visual acceptance requires compilation and nonregression of world/projection/dual. Blind fresh 8-frame review is separate and not used for individual selection.","- P10 texture improvement is a small-sample prior, not guaranteed for this cohort. P9 diagnoses are development-set evidence; P14 is a same-cohort failure-driven iteration, not an independent holdout. No task IDs, benchmark answers, historical scores or reference images supplied to the coding model.","## 2. Phase 1: proxy-only evidence"]
    if S.get("v40_recovery"):
        v=S["v40_recovery"];lines.append(f"- v4.0 early stop preserved {v['prior_candidates']} terminal candidate receipts and {v['raw_inventory_count']} completed raw inventories. Generic v4.1 CPU replay validity {v['v40_pass']}/{v['raw_inventory_count']} → {v['v41_pass']}/{v['raw_inventory_count']}; no H3 before the amendment. Identical successful initial requests reused, not rerolled. Earlier interrupted engineering calls counted separately with unknown usage if not returned.")
    if S.get("compiler_normalization"):
        n=S["compiler_normalization"]
        lines.append(f"- Final compiler-only uniform reconciliation: {n['unchanged']} exact pre-camera IRs / original proxies reused; {n['recoverable']} recovered from genuinely completed selected/cached B4 plans, {n['changed_valid']} previously executable states changed, {n['unrecoverable']} still unrecoverable. Complementary duplicate tracks merged only when fields agree; explicit motion actors are unioned into the same event subject set; native primitive may spin locally about its real root. Unknown geometry remains an error. No new initial sample and no benchmark-score selection; only previously unused audit/repair slots plus independent review for recovered proxies.")
    if S.get("phase1_original"):
        b=S["phase1_original"]["groups"][0];q=phase["groups"][0];lines.append(f"- Original v4.1 final proxy delivery {b['delivered']}/{b['n']} → normalized {q['delivered']}/{q['n']}; old dual {b['dual_pass']} → {q['dual_pass']}; blind delivery-adjusted mean {fmt(b['blind_delivery_mean'])} → {fmt(q['blind_delivery_mean'])}. Original receipts preserved.")
    lines+=["| Group | Delivered | Dual | Gate | Blind (valid n) | Strict blind | Coding tokens | Coding wall s |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for z in phase["groups"]:lines.append(f"| {z['group']} | {z['delivered']}/{z['n']} | {z['dual_pass']}/{z['n']} | {z['gate_pass']}/{z['n']} | {fmt(z['blind_mean'])} ({z['blind_valid']}) | {z['blind_strict']}/{z['n']} | {fmt(z['tokens_mean'],0)} | {fmt(z['coding_wall_mean'],1)} |")
    lines +=["","Phase 1 review and version decision: see phase2_admission.json and phase1_proxy_audit*.md.","## 3. Matched end-to-end results","| Group | Method | Delivered | Valid task mean (n) | Delivery-adjusted task mean | Strict | Calibrated (n) | Independent box (n) | VLM (n) | App (n) | Nat /4 (n) |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in ("Medium","Spatial","Motion","Count","Hard","VGIF","PhyGen"):
        for k in MAIN:
            z=A[g].get(k)
            if not z:continue
            m=lambda k:fmt(z[k+"_mean"])+" ("+str(z[k+"_n"])+")"
            lines.append(f"| {g} | {NAMES[k]} | {z['delivered']}/{z['n']} | {fmt(z['valid_score_mean'])} ({z['valid_score_n']}) | {fmt(z['delivery_adjusted_score'])} | {z['strict_pass']}/{z['n']} | {m('calibrated_score')} | {m('independent_box_score')} | {m('vlm_score')} | {m('appearance')} | {m('naturalness')} |")
    lines +=["","### Paired differences (v4 minus baseline; valid common pairs, 10,000 task bootstrap)","| Cohort | Base | Metric | n | Base | v4 | Δ | 95% CI | W/T/L |","|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for k,z in S["paired"].items():
        if not z["n"]:continue
        t=k.split("|");ci=z["ci95"];lines.append(f"| {t[0]} | {NAMES[t[1]]} | {t[2]} | {z['n']} | {fmt(z['base'])} | {fmt(z['new'])} | {fmt(z['delta'])} | [{fmt(ci[0])},{fmt(ci[1])}] | {z['wins']}/{z['ties']}/{z['losses']} |")
    lines +=["## 4. Target accounting",f"- Medium delivery: v4 {fmt(T['medium_v4_all12'])} vs CVM {fmt(T['medium_cvm_all12'])}; common valid pair n={T['medium_common_valid_n']}, v4 {fmt(T['medium_v4_common'])} vs CVM {fmt(T['medium_cvm_common'])}. Appearance on matched valid pairs: v4 {fmt(T['medium_v4_common_app'])} vs CVM {fmt(T['medium_cvm_common_app'])}.",f"- Medium objective and appearance target: **{T['medium_target_met']}**. Hard 8: v4 {fmt(T['hard_v4_all8'])}, Pure {fmt(T['hard_pure_all8'])}, v3.2 {fmt(T['hard_v32_all8'])}; target **{T['hard_target_met']}**.",f"- Token compression (all 12 coding attempts incl no delivery): {fmt(T['medium_token_compression'],2)}×, token accounting coverage in individual rows. No claim of speedup from unmeasured intervals.",f"- Including v4.0 engineering overhead, known all-in mean tokens {fmt(A['Medium']['v4']['coding_tokens_all_in_known_mean'],0)}; compression at most {fmt(T['medium_all_in_known_token_compression_upper_bound'],2)}× if aborted usage is unknown. Deployed-method table bills all reused initial requests once plus new calls.", "## 5. Cost and latency", "| Group | Method | Mean coding tokens (n) | Input | Cached input | Output | Reasoning | Coding wall s | LLM union/critical s | Proxy render s | Source Pure s | H3 s | Recorded service s |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in ("Medium","Hard"):
        for k in MAIN:
            z=A[g].get(k)
            if not z:continue
            m=lambda k:fmt(z[k+"_mean"],1)
            lines.append(f"| {g} | {NAMES[k]} | {fmt(z['coding_tokens_mean'],0)} ({z['coding_tokens_n']}) | {fmt(z['token_input_mean'],0)} | {fmt(z['token_cached_mean'],0)} | {fmt(z['token_output_mean'],0)} | {fmt(z['token_reasoning_mean'],0)} | {m('coding_wall_s')} | {m('coding_llm_s')} | {m('proxy_cpu_wall_s')} | {m('source_pure_h3_s')} | {m('h3_service_s')} | {m('service_sum_s')} |")
    if S.get("matched_cvm_cost"):
        c=S["matched_cvm_cost"]
        lines+=["", "### Common delivered Medium cases — cost without a missing-delivery confound", "| Metric | n | CVM mean | v4 mean | CVM/v4 |", "|---|---:|---:|---:|---:|"]
        for k,z in c.items():
            lines.append(f"| {k} | {z['n']} | {fmt(z['cvm'],1)} | {fmt(z['v4'],1)} | {fmt(z['ratio'],2)}× |")
        lines.append("- Common-pair timings use observed corrected P9 active-service receipts and P14 recorded case/interval service. They are not a simultaneous hardware throughput benchmark.")
    unknown_method=sum(not (r["methods"]["v4"].get("complete_usage") is True) for r in rows)
    unknown_all=sum(r["methods"]["v4"].get("all_in_usage",{}).get("unknown_core_usage_calls",0) for r in rows)
    lines.append(f"- Final-method rows with incomplete provider core usage: {unknown_method}/20. Total all-in engineering interrupted calls without full provider usage: {unknown_all}; known tokens are lower bounds, not fabricated exact charges.")
    if S.get("phase2_recovery"):
        q=S["phase2_recovery"]
        lines.append(f"- H3 engineering recovery: {len(q['reused_completed'])} completed videos were SHA-verified and retained; only {len(q['remaining'])} missing jobs were re-sharded. Temporarily excluded card(s) {q['excluded_temporarily']} after repeated external reoccupation, without relaxing the guard. No successful arm was re-generated. These scheduler interruptions are not hidden speedup credit: the main table reports the delivered-case resident service receipts; campaign wall includes wait/restart.")
    if S.get("gpu_campaign"):
        q=S["gpu_campaign"]
        lines.append(f"- Campaign ownership guard events: {q['events']}; phases with leases {q['phase_count']}. Final physical-zero map {S['cleanup'].get('physical_zero_by_card')}; any later external occupancy is left untouched.")
    lines +=["- CVM timing uses corrected P9 supervisor audit; failed deliveries are not assigned fictitious H3 service. v4 measured case wall includes B4 concurrency, model audit and render/CPU wait; interval union excludes duplicate overlapping call time. Model tokens are provider counts; reasoning is a subset of output, not added twice. Cache is a subset of input. Old and new timings are receipt-based, not identical simultaneous hardware benchmarking.","## 6. Per-case diagnostic evidence","Blind proxy reasons and frozen detector/official final findings are observations, not proofs of causal attribution. Visual failure grid includes all proxy-gate or final-strict failures."]
    for r in rows:
        z=r["methods"]["v4"];b=r["methods"]["cvm_qwen_medium"] or r["methods"]["pure"];v32=r["methods"]["v32_final"]
        lines +=[f"### {r['task']} ({r['group']})",f"- Task: {fmt(z['original_score'])} / strict {z['strict_pass']}; frozen base {fmt(b.get('original_score'))}; v3.2 {fmt(v32['original_score'])}; app {fmt(z['appearance'])}; proxy dual={z['dual_pass']}, gate={z['gate_pass']}.",
                  f"- Proxy blind: {(z.get('blind_proxy') or {}).get('reason','NA')}; audit: {z.get('audit_issue')}; visual repair accepted {z.get('visual_patch_accepted')}; rejection {z.get('visual_patch_rejection')}.",
                  f"- Symbolic: {json.dumps(z.get('symbolic_diagnostics'),ensure_ascii=False)}.",
                  f"- Direction: {json.dumps(z.get('directional_measures'),ensure_ascii=False)}.",
                  f"- Final detector/official observations: {json.dumps(z.get('original_evaluation_evidence'),ensure_ascii=False)}; final blind: {z.get('final_review_reason','NA')}; calibrated tracking validity: {z.get('calibrated_tracking_valid')}."]
    lines+=["## 7. Limitations and failure-driven next decision","- Targets are assessed on known development prompts, single seed. Avoid benchmark-conditioned asset engineering, per-case re-draw based on downstream score, and claiming stronger causal/numerical effects than measured. Any future generic revision should be versioned, tested on new synthetic/holdout cases, and separately accounted.","- Frozen appearance/quality for Pure may cover only 4/12 Medium and 4/8 Hard; no missing historical scores fabricated. Calibrated track abstentions remain NA. Hard scores use frozen Qwen-adapted official protocols, not original external ensembles. CVM not run on Hard; its one Medium coding failure counts 0 for delivery adjusted, not for matched valid averages.","## Reproducibility",f"- Input integrity {S['integrity']['status']} ({S['integrity']['historical_files']} historical files), cleanup {S['cleanup']['status']}; own processes gone {S['cleanup']['all_own_processes_gone']}, foreign never signaled {S['cleanup']['foreign_processes_never_signaled']}.","- All per-task receipts preserved. CPU proof, paired scores, raw evaluation outputs, SHA ledger and figures available within the isolated P14 stage."]
    extra=R/"posthoc_visual_diagnosis.md"
    if extra.exists():lines+=["","## 8. Visual inspection / generic revision decision",extra.read_text()]
    (R/"p14_v4_report.md").write_text("\n".join(lines)+"\n")
def main():
    ad=read(R/"phase2_admission.json");version=ad["version"];jobs={j["pilot"]:j for j in read(X/"configs/render_jobs.json")}
    rows=[]
    for c in M["cases"]:
        j=jobs[c["id"]];methods={k:old(c,k) for k in ("pure","v3","v32_final","cvm_qwen_medium")};methods["v4"]=new(c,j,version)
        rows.append({"task":c["id"],"group":category(c),"difficulty":c["difficulty"],"benchmark":c["benchmark"],"prompt":c["prompt"],"methods":methods})
    A={};P={}
    for group in ("Medium","Hard","Spatial","Motion","Count","VGIF","PhyGen"):
        q=[r for r in rows if r["difficulty"]==group or r["group"]==group];A[group]={k:aggregate(q,k) for k in MAIN}
        for k in ("pure","v32_final","cvm_qwen_medium"):
            for metric in ("original_score","appearance","naturalness","calibrated_score","independent_box_score","vlm_score"):
                P[group+"|"+k+"|"+metric]=paired(q,k,"v4",metric)
    m=A["Medium"];hard=A["Hard"];score=P["Medium|cvm_qwen_medium|original_score"];app=P["Medium|cvm_qwen_medium|appearance"]
    T={"medium_v4_all12":m["v4"]["delivery_adjusted_score"],"medium_cvm_all12":m["cvm_qwen_medium"]["delivery_adjusted_score"],"medium_common_valid_n":score["n"],"medium_v4_common":score["new"],"medium_cvm_common":score["base"],"medium_v4_common_app":app["new"],"medium_cvm_common_app":app["base"],"hard_v4_all8":hard["v4"]["delivery_adjusted_score"],"hard_pure_all8":hard["pure"]["delivery_adjusted_score"],"hard_v32_all8":hard["v32_final"]["delivery_adjusted_score"]}
    T["medium_target_met"]=bool(T["medium_v4_all12"]>T["medium_cvm_all12"] and score["n"]==11 and score["new"]>score["base"] and app["n"]==11 and app["new"]>app["base"])
    T["hard_target_met"]=bool(T["hard_v4_all8"]>max(T["hard_pure_all8"],T["hard_v32_all8"]))
    T["medium_token_compression"]=m["cvm_qwen_medium"]["coding_tokens_mean"]/m["v4"]["coding_tokens_mean"] if m["v4"]["coding_tokens_mean"] else None
    T["medium_all_in_known_token_compression_upper_bound"]=m["cvm_qwen_medium"]["coding_tokens_mean"]/m["v4"]["coding_tokens_all_in_known_mean"] if m["v4"]["coding_tokens_all_in_known_mean"] else None
    I=integrity();C=read(R/"cleanup.json");ph=read(R/f"phase1_proxy_audit_{version}.json")
    # A scientific target miss is not an engineering failure. All delivered
    # cases must have their requested evaluations; missing coded proxies remain explicit.
    eval_complete=True
    for c in M["cases"]:
        j=jobs[c["id"]];w=load(j["receipt"])
        if w.get("status")!="PASS":continue
        required=["evaluation","style_eval"]+(["objective","objective_calibrated"] if c["difficulty"]=="Medium" else [])
        for k in required:eval_complete &= load(R/k/(j["id"]+".json")).get("status")=="PASS"
    complete=eval_complete and all(z["methods"]["v4"]["generation_status"]=="PASS" and num(z["methods"]["v4"]["original_score"]) and num(z["methods"]["v4"]["appearance"]) and num(z["methods"]["v4"]["naturalness"]) and num(z["methods"]["v4"]["vlm_score"]) for z in rows)
    recovery=load(R/"v4_0_recovery/v41_offline_replay.json");norm=load(R/"compiler_norm_reconciliation.json");original_phase=load(R/"phase1_proxy_audit_v4.1.json")
    S={"stage":"P14","status":"PASS" if complete and I["status"]=="PASS" and C["status"]=="PASS" and ph["status"]=="PASS" else "PARTIAL","at":now(),"version":version,"counts":{"tasks":len(rows),"delivered":sum(r["methods"]["v4"]["generation_status"]=="PASS" for r in rows),"evaluated":sum(num(r["methods"]["v4"]["original_score"]) for r in rows)},"targets":T,"groups":A,"paired":P,"rows":rows,"phase1":ph,"v40_recovery":recovery,"compiler_normalization":norm,"phase1_original":original_phase,"phase1_version_amendment":load(R/"phase1_version_amendment.json"),"transport_recovery":load(R/"transport_recovery/audit.json"),"scheduling_reshard":load(R/"scheduling_reshard/audit.json"),"admission":ad,"integrity":I,"cleanup":C}
    # Cost comparison on exact common delivered tasks, in addition to
    # all-attempt token and coding wall accounting.
    matched=[r for r in rows if r["difficulty"]=="Medium" and all(r["methods"][k].get("generation_status")=="PASS" for k in ("cvm_qwen_medium","v4"))]
    S["matched_cvm_cost"]={}
    for k in ("coding_tokens","coding_wall_s","proxy_cpu_wall_s","h3_service_s","service_sum_s"):
        pairs=[(r["methods"]["cvm_qwen_medium"].get(k),r["methods"]["v4"].get(k)) for r in matched]
        pairs=[(a,b) for a,b in pairs if num(a) and num(b)]
        av=mean([a for a,b in pairs]);bv=mean([b for a,b in pairs])
        S["matched_cvm_cost"][k]={"n":len(pairs),"cvm":av,"v4":bv,"ratio":av/bv if num(av) and num(bv) and bv>0 else None}
    S["phase2_recovery"]=load(R/"phase2_recovery_plan.json")
    S["posthoc_generic_cpu"]=load(R/"posthoc_generic_cpu/receipt.json")
    S["evaluation_transport"]=load(R/"eval_transport_preflight.json")
    S["phase1_visual_qa"]={"path":str(R/"phase1_manual_qa.md"),"sha256":sha(R/"phase1_manual_qa.md")}
    S["posthoc_visual_diagnosis"]={"path":str(R/"posthoc_visual_diagnosis.md"),"sha256":sha(R/"posthoc_visual_diagnosis.md")} if (R/"posthoc_visual_diagnosis.md").exists() else None
    guards=list((X/"logs").glob("*_guard.jsonl"))
    events=collections.Counter()
    for p in guards:
        for ln in p.read_text().splitlines():
            try:events[json.loads(ln)["event"]]+=1
            except (ValueError,KeyError):continue
    S["gpu_campaign"]={"events":dict(events),"phase_count":len(guards),"timing_basis":"per-stage admission and yield history retained; not assigned to final sample service"}
    write(R/"p14_summary.json",S);write_csv(rows);F.mkdir(exist_ok=True,parents=True);final_grid(rows);failure_grid(rows);report(S)
    write(R/"stage_done.json",{"status":S["status"],"scientific_complete":complete,"version":version,"counts":S["counts"],"targets":T,"cleanup":C["status"],"input_integrity":I["status"],"at":now()})
    print("P14 SEALED",S["status"],T,flush=True)
if __name__=="__main__":main()
