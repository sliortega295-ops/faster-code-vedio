"""CPU-only sealed paired and integrated P15 accounting. No selection or historical re-run."""
from common import *
import csv,math,statistics as st,collections,textwrap,copy
import numpy as np
from PIL import Image,ImageFont,ImageDraw
R=X/"reports";F=X/"artifacts/figures";M=read(X/"configs/p15_manifest.json")
NAMES={"pure":"Pure H3","v32":"BAM v3.2 + Full20","cvm":"CVM-Qwen + Full20","v41":"BAM v4.1-norm + Full20","full":"BAM v4.2 + Full20","integrated":"Full System: Fork@8+2 + v4.2 + Draft"}
MAIN=("pure","v32","cvm","v41","full","integrated")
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
def category(c):
    if c["difficulty"]=="Hard":return c["benchmark"]
    return {"spatial_relationships":"Spatial","motion_binding":"Motion","generative_numeracy":"Count"}[c["category"]]
def aggregate(rows,method):
    q=[r["methods"][method] for r in rows if r["methods"].get(method) is not None]
    if not q:return None
    score=[z["original_score"] for z in q if num(z["original_score"])]
    out={"n":len(q),"delivered":sum(z["generation_status"]=="PASS" for z in q),"valid_score_n":len(score),"valid_score_mean":mean(score),"delivery_adjusted_score":sum(score)/len(q),"strict_pass":sum(z["strict_pass"] is True for z in q),"independent_box_passes":sum(z.get("independent_box_pass") is True for z in q),"independent_box_known":sum(type(z.get("independent_box_pass")) is bool for z in q)}
    for k in ("calibrated_score","independent_box_score","vlm_score","appearance","naturalness","coding_tokens","coding_tokens_all_in_known","coding_tokens_all_attempts_known","token_input","token_output","token_cached","token_reasoning","coding_wall_s","coding_llm_s","proxy_cpu_wall_s","coding_other_s","source_pure_h3_s","h3_service_s","service_sum_s","total_dit_nfe","first_round_core_s","gate_wall_s"):
        xs=[z.get(k) for z in q if num(z.get(k))];out[k+"_mean"]=mean(xs);out[k+"_n"]=len(xs)
    out["unknown_core_usage_calls"]=sum(z.get("unknown_core_usage_calls",0) or 0 for z in q)
    out["complete_core_usage_n"]=sum(z.get("complete_usage") is True for z in q)
    return out
def paired(rows,a,b,key):
    def measure(z):
        if key=="delivery_adjusted_score":
            x=z.get("original_score");return x if num(x) else 0.
        if key=="delivery_strict_pass":return float(z.get("strict_pass") is True)
        return z.get(key)
    q=[(measure(r["methods"][a]),measure(r["methods"][b])) for r in rows if r["methods"].get(a) is not None and r["methods"].get(b) is not None]
    q=[(x,y) for x,y in q if num(x) and num(y)]
    if not q:return {"n":0,"base":None,"new":None,"delta":None,"ci95":None}
    ds=np.array([y-x for x,y in q]);rng=np.random.default_rng(42);bs=ds[rng.integers(len(ds),size=(10000,len(ds)))].mean(1)
    return {"n":len(q),"base":mean([x for x,y in q]),"new":mean([y for x,y in q]),"delta":float(ds.mean()),"ci95":[float(x) for x in np.percentile(bs,[2.5,97.5])],"wins":int((ds>1e-9).sum()),"ties":int((abs(ds)<=1e-9).sum()),"losses":int((ds< -1e-9).sum())}
def old_methods(c):
    src=c["history_methods"];z={}
    for a,b in (("pure","pure"),("v32","v32_final"),("cvm","cvm_qwen_medium"),("v41","v4")):
        q=src.get(b)
        if q is None:z[a]=None;continue
        q=copy.deepcopy(q)
        if q.get("video"):assert sha(q["video"]["path"])==q["video"]["sha256"]
        q["total_dit_nfe"]=20 if a=="pure" else 40 if q.get("generation_status")=="PASS" else 20
        if a=="pure" and (q.get("appearance") is None or q.get("naturalness") is None):
            p=R/"style_eval"/("p15__pure_style_fill__"+c["id"]+".json")
            v=rr(p,q["video"])
            if v:q.update(appearance=v["score"],naturalness=v["naturalness"],appearance_receipt=str(p),appearance_basis="P15 missing-score fill on exact frozen Pure20 video; no generation")
        q["route"]="NATIVE" if a=="pure" else "UNCONDITIONAL_CODE"
        z[a]=q
    return z
def code_cost(c):
    z=read(R/"coding"/read(R/"v42_frozen_manifest.json")["coding_receipt_version"]/(c["id"]+".json"));co=z["coding_cost"];ti=z["timing"];cw=max(z["coding_wall_seconds"],ti["llm_cpu_union_s"])
    return {"coding_status":z["status"],"coding_tokens":co["total_tokens"],"coding_tokens_all_attempts_known":z.get("all_attempts_cost",co)["total_tokens"],"token_input":co["input_tokens"],"token_cached":co["cached_input_tokens"],"token_output":co["output_tokens"],"token_reasoning":co["reasoning_tokens"],"token_coverage":co["coverage"],"token_calls":co["calls"],"complete_usage":co["complete_usage"],"unknown_core_usage_calls":co["unknown_core_usage_calls"],"coding_wall_s":cw,"coding_current_wall_s":z["coding_wall_seconds"],"coding_llm_s":ti["llm_union_s"],"coding_cpu_union_s":ti["cpu_union_s"],"coding_llm_cpu_overlap_s":ti["overlap_s"],"coding_other_s":max(0,cw-ti["llm_cpu_union_s"]),"proxy_cpu_wall_s":z.get("proxy_cpu_wall_s"),"coding_receipt":str(R/"coding"/read(R/"v42_frozen_manifest.json")["coding_receipt_version"]/(c["id"]+".json")),"proxy":z.get("proxy"),"fitted_ir":z.get("final_ir"),"dual_pass":z["selected_validation"].get("dual_pass"),"gate_pass":z["gate_pass"],"border_margins":z["selected_validation"].get("border_margins"),"environment_audit":z["selected_validation"].get("environment_audit"),"directional_measures":z["selected_validation"].get("directional_measures"),"symbolic_diagnostics":z["selected_validation"].get("diagnostics"),"blind_proxy":z["blind"].get("result"),"semantic_audit":z.get("semantic"),"proxy_review_cost":z["blind"].get("cost"),"delivery":z.get("delivery")}
def new(c,j,old,code):
    r=load(j["receipt"]);route=j["route"];arm=j["method"];d=c["route"]["decision"]
    if r.get("reused_pure"):
        q=copy.deepcopy(old["pure"]);v=rr(R/"evaluation"/(j["id"]+".json"),q["video"])
        if v:q.update(vlm_score=v.get("score"),vlm_pass=val(v))
        q.update(route=route,reference_origin="NONE_ROUTED_PASS",coding_tokens=0,coding_tokens_all_attempts_known=0,token_input=0,token_cached=0,token_output=0,token_reasoning=0,coding_wall_s=0.,proxy_cpu_wall_s=0.,h3_service_s=None,first_round_core_s=d["first_round_resident_core_seconds"],gate_wall_s=d["gate_wall_seconds"],service_sum_s=d["first_round_plus_gate_seconds"],total_dit_nfe=22,first_round_nfe=22,actual_new_h3_nfe=0,reused_pure=True,timing_basis="P13 R4 resident first-round/estimated exact resume plus gate; original sealed Pure20 equivalent, no P15 per-task resume measurement")
        return q
    w=r.get("worker",{});v=w.get("video") if r.get("status")=="PASS" else None
    if v:assert sha(v["path"])==v["sha256"] and w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
    op=rr(R/"objective"/(j["id"]+".json"),v) if v and c["difficulty"]=="Medium" else None
    cal=rr(R/"objective_calibrated"/(j["id"]+".json"),v) if op else None
    ev=rr(R/"evaluation"/(j["id"]+".json"),v) if v else None
    app=rr(R/"style_eval"/(j["id"]+".json"),v) if v else None
    score=op if c["difficulty"]=="Medium" else ev
    indep=independent(op,read(c["entry_path"])) if op else {}
    full=arm=="v42_full"
    src=old["v41"].get("source_pure_h3_s") if full else d["first_round_resident_core_seconds"]
    gate=0. if full else d["gate_wall_seconds"]
    sty=old["v41"].get("style_preprocess_s") if full else c.get("draft_mosaic_cpu_s")
    h=w.get("service_seconds");serv=sum(x for x in (src,gate,sty,code["coding_wall_s"],h) if num(x)) if h is not None else None
    return {**code,"generation_status":r.get("status","MISSING"),"route":route,"reference_origin":j["source_mosaic"],"reused_pure":False,"video":v,"original_score":score.get("score") if score else None,"strict_pass":val(score) if score else None,"calibrated_score":cal.get("score") if cal else None,"calibrated_pass":val(cal) if cal else None,"independent_box_score":indep.get("score"),"independent_box_pass":indep.get("strict_pass"),"independent_box_details":indep,"vlm_score":ev.get("score") if ev else None,"vlm_pass":val(ev) if ev else None,"appearance":app.get("score") if app else None,"naturalness":app.get("naturalness") if app else None,"h3_service_s":h,"h3_generation_s":w.get("generation_seconds"),"h3_peak_vram_mib":w.get("torch_peak",{}).get("allocated_mib"),"source_pure_h3_s":src if full else None,"first_round_core_s":src,"gate_wall_s":gate,"style_preprocess_s":sty,"service_sum_s":serv,"first_round_nfe":20 if full else 10,"total_dit_nfe":(20 if full else 10)+(20 if v else 0),"actual_new_h3_nfe":20 if v else None,"timing_basis":"P15 measured coding interval/service + frozen P8 full20 source" if full else "P15 measured coding interval/service + P13 measured/derived R4 prefix/branch core and gate, no historical re-run","mosaic_sha256":j["style_ref"]["sha256"],"reference_policy":w.get("reference_policy"),"scheduler":w.get("scheduler"),"final_review_reason":ev.get("reason") if ev else None,"appearance_reason":app.get("reason") if app else None,"calibrated_tracking_valid":cal.get("tracking_valid") if cal else None,"evaluation_evidence":({k:op[k] for k in ("failure_diff","strict_frame_fraction","direction_correct_fraction","background_tracks","objects","detected_frames") if k in op} if op else {k:ev[k] for k in ("failure_tags","objective","raw_correct","dependency_correct","question_count","raw_mean_0_3","single","multi","video_choice") if k in ev} if ev else {})}
def integrity():
    fs=read(X/"configs/read_only_sha256.json");bad=[p for p,z in fs.items() if not Path(p).is_file() or sha(p)!=z["sha256"]]
    drift=[]
    for z in M["model_stats"]:
        p=Path(z["path"])
        if not p.exists() or p.stat().st_size!=z["size"] or p.stat().st_mtime_ns!=z["mtime_ns"]:drift.append(str(p))
    weights=[]
    for line in (X/"configs/objective_weights.sha256").read_text().splitlines():
        if not line.strip():continue
        dig,p=line.split(maxsplit=1);pp=Path(p.strip().lstrip("*"));pp=pp if pp.is_absolute() else D/pp
        actual=sha(pp) if pp.is_file() else None;weights.append({"path":str(pp),"expected":dig,"actual":actual,"match":actual==dig})
    from p15_prepare_phase2 import verify_freeze
    verify_freeze()
    derived=[c["draft_ref"] for c in M["cases"] if c["draft_ref_origin"].startswith("P15_CPU")]
    for q in derived:assert sha(q["path"])==q["sha256"]
    z={"status":"PASS" if not bad and not drift and all(x["match"] for x in weights) else "FAIL","historical_files":len(fs),"changed":bad,"model_stat_changes":drift,"objective_weight_sha256":weights,"derived_draft_hashes":derived,"frozen_v42_verified":True,"at":now()};write(R/"input_integrity_final.json",z);return z
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def actual_frame(v,f):
    assert sha(v["path"])==v["sha256"];return Image.fromarray(frames(v["path"],[f])[0])
def final_grid(rows,name="p15_v42_vs_cvm_final.png"):
    keys=("pure","cvm","v41","full","integrated");heads=("Pure H3","CVM-Qwen + Full20","BAM v4.1-norm","BAM v4.2 + Full20","Full System / Fork@8+2")
    LW=330;CW=350;RH=251;HEAD=105;W=LW+len(keys)*CW+24;H=HEAD+RH*len(rows)+37
    im=Image.new("RGB",(W,H),"#edf3f8");d=ImageDraw.Draw(im)
    d.text((14,9),"P15 | Exact matched Full20 vs routed Draft-Mosaic",font=font(26,True),fill="#19354e")
    d.text((14,45),"Actual frame 62; frozen Dev20, seed42. Integrated PASS reuses historical Pure20, FAIL gets the same v4.2 proxy + sealed Fork draft.",font=font(14),fill="#4b6379")
    for j,k in enumerate(heads):d.text((LW+j*CW+7,78),k,font=font(16,True),fill="#294e6b")
    for i,r in enumerate(rows):
        y=HEAD+i*RH;d.rounded_rectangle((6,y,LW-4,y+RH-6),8,fill="white",outline="#d2dce7")
        d.text((14,y+8),r["task"]+" · "+r["group"],font=font(15,True),fill="#203a53")
        for k,line in enumerate(textwrap.wrap(r["prompt"].strip(),39)[:8]):d.text((14,y+37+17*k),line,font=font(13),fill="#4f6377")
        for j,key in enumerate(keys):
            x=LW+j*CW+4;z=r["methods"].get(key);d.rounded_rectangle((x,y,x+CW-6,y+RH-6),7,fill="white",outline="#d4dfe9")
            if not z or not z.get("video"):
                d.text((x+10,y+85),"NOT RUN" if z is None else "NO DELIVERED VIDEO",font=font(16,True),fill="#a94449");continue
            q=actual_frame(z["video"],62);q.thumbnail((CW-14,197));im.paste(q,(x+3,y+4))
            d.text((x+5,y+203),f"Task {fmt(z.get('original_score'))} | App {fmt(z.get('appearance'))} | Nat {fmt(z.get('naturalness'),1)}/4",font=font(12,True),fill="#2d506d")
            if key=="integrated":
                badge="PASS · Pure20 reuse · 22 NFE" if z.get("reused_pure") else "FAIL · v4.2 + Draft · 30 NFE"
                d.text((x+6,y+226),badge,font=font(12,True),fill="#137c63" if z.get("reused_pure") else "#a16224")
    d.text((14,H-27),"No missing score fabricated. CVM has no matched Hard arm; its original Medium failure remains. Every cell uses a real encoded output frame.",font=font(13),fill="#587086");im.save(F/name)
def failure_grid(rows):
    q=[r for r in rows if any(r["methods"][k].get("strict_pass") is not True for k in ("full","integrated"))]
    if not q:return
    LW=320;CW=268;RH=180;HEAD=85;W=LW+9*CW+25;H=HEAD+RH*len(q)+33
    im=Image.new("RGB",(W,H),"#edf3f8");d=ImageDraw.Draw(im);d.text((14,9),"P15 failure audit | Actual proxy / Full20 / routed output over time",font=font(24,True),fill="#19354e")
    for j,k in enumerate(("Proxy f0","Proxy f62","Proxy f123","Full f0","Full f62","Full f123","Routed f0","Routed f62","Routed f123")):d.text((LW+j*CW+5,55),k,font=font(15,True),fill="#315575")
    for i,r in enumerate(q):
        y=HEAD+i*RH;z=r["methods"];d.rounded_rectangle((6,y,LW-4,y+RH-5),6,fill="white");d.text((14,y+7),r["task"],font=font(16,True),fill="#203a53")
        for k,line in enumerate(textwrap.wrap(r["prompt"],38)[:4]):d.text((14,y+30+k*16),line,font=font(12),fill="#4f6377")
        d.text((14,y+111),f"Full {fmt(z['full']['original_score'])} / routed {fmt(z['integrated']['original_score'])}",font=font(13,True),fill="#a84043")
        d.text((14,y+135),z["integrated"]["route"],font=font(12),fill="#315575")
        for j,(v,f) in enumerate([(z["full"].get("proxy"),f) for f in (0,62,123)]+[(z["full"].get("video"),f) for f in (0,62,123)]+[(z["integrated"].get("video"),f) for f in (0,62,123)]):
            x=LW+j*CW+4;d.rounded_rectangle((x,y,x+CW-6,y+RH-5),5,fill="white",outline="#d0dde9")
            if v:
                a=actual_frame(v,f);a.thumbnail((CW-12,165));im.paste(a,(x+3,y+5))
            else:d.text((x+12,y+60),"NO VIDEO",font=font(15,True),fill="#a94449")
    im.save(F/"p15_failure_audit_grid.png")
def write_csv(rows):
    a=[]
    for r in rows:
        for k,z in r["methods"].items():
            if z is None:continue
            q={"task":r["task"],"group":r["group"],"difficulty":r["difficulty"],"method":k}
            q.update({x:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for x,v in z.items()});a.append(q)
    fields=list(dict.fromkeys(k for x in a for k in x))
    with (R/"p15_per_task.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(a)
def cost_pairs(rows):
    out={}
    for k in ("full","integrated"):
        z={}
        rr_=[r for r in rows if r["difficulty"]=="Medium" and all(r["methods"][v].get("generation_status")=="PASS" for v in ("cvm",k))]
        for f in ("coding_tokens","coding_wall_s","proxy_cpu_wall_s","h3_service_s","service_sum_s","total_dit_nfe"):
            xs=[(r["methods"]["cvm"].get(f),r["methods"][k].get(f)) for r in rr_];xs=[(a,b) for a,b in xs if num(a) and num(b)];av=mean([a for a,b in xs]);bv=mean([b for a,b in xs])
            z[f]={"n":len(xs),"cvm":av,"new":bv,"ratio":av/bv if num(av) and num(bv) and bv>0 else None}
        out[k]=z
    return out
def report(S):
    A=S["groups"];T=S["targets"];rows=S["rows"];ph=S["phase1"]
    lines=["# P15 — BAM-4D v4.2: Dev-20 matched standalone and full integrated system",f"Stage {S['status']}; actual generation/assessment completeness and target achievement are distinct.",
    "## 1. Frozen protocol / source admission",f"- All 20 are the established Dev-20 prompts, no new holdout. The 9 mandatory CPU invariants passed. v4.2 compiler, runtime, prompts and all selected states were SHA-frozen before H3; see v42_frozen_manifest.json.",
    "- Only 20 standalone plus the 17 actually escalated integrated tasks need new H3 videos (same seed42/20-step/keep5); no successful historical arm regenerated. The two v4.2 arms share precisely the same new coding receipt/IR/proxy/prompt.",
    "- P13 R4_fjk8j2_gate is frozen: 3 PASS (reuse Pure20; deployment 22 NFE), 17 FAIL (10-NFE Fork preview + 20-NFE ref; 30 NFE). Fourteen escalated tasks reuse existing exact P13 PNGs. Three PhyGen escalations had no prior PNG; P15 deterministically derived it from the SHA-sealed P13 Fork preview. A separate CPU byte-equality replay proved the frozen mosaic transform. No oracle-score routing or reference image exposed to coding.",
    "- PASS uses the original frozen Pure20 equivalent output and P13's reported route timing/NFE, not a freshly measured per-task resumed execution. P13 established bit equality on its calibration case. Missing Pure appearance was filled on the exact historical video only, never via new generation.",
    "## 2. Phase 1 — fresh B4 coding and independent proxy survey","| Group | Delivered | Dual | Full gate | Blind mean (n) | Strict blind | Known coding tokens | Wall s |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for z in ph["groups"]:lines.append(f"| {z['group']} | {z['delivered']}/{z['n']} | {z['dual_pass']}/{z['n']} | {z['gate_pass']}/{z['n']} | {fmt(z['blind_mean'])} ({z['blind_valid']}) | {z['blind_strict']}/{z['n']} | {fmt(z['tokens_mean'],0)} | {fmt(z['coding_wall_mean'],1)} |")
    if S.get("compiler_reconciliation"):
        q=S["compiler_reconciliation"];lines.append(f"- Uniform final compiler replay: {q['unchanged']} exact valid proxy/IR states retained; {q['recoverable']} previously unexecutable states recovered from completed states; {q['unrecoverable']} remaining. The optional unsubstantiated exit flag denies any border exemption rather than rejecting geometry. No new B4 candidate draw.")
    lines+=["","See phase1_proxy_audit_v42.md and phase1_manual_qa.md. All executable proxies, including soft-gate failures, remain in the fixed comparison.",
    "## 3. Standalone v4.2 and full integrated results","| Cohort | Method | Delivered | Valid task mean (n) | All-delivery mean | Strict | Cal (n) | Independent box (n) | VLM (n) | App (n) | Nat /4 (n) | Mean total DiT NFE |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in ("Medium","Spatial","Motion","Count","Hard","VGIF","PhyGen","All20"):
        for k in MAIN:
            z=A[g].get(k)
            if not z:continue
            m=lambda key:fmt(z[key+"_mean"])+" ("+str(z[key+"_n"])+")"
            lines.append(f"| {g} | {NAMES[k]} | {z['delivered']}/{z['n']} | {fmt(z['valid_score_mean'])} ({z['valid_score_n']}) | {fmt(z['delivery_adjusted_score'])} | {z['strict_pass']}/{z['n']} | {m('calibrated_score')} | {m('independent_box_score')} | {m('vlm_score')} | {m('appearance')} | {m('naturalness')} | {fmt(z['total_dit_nfe_mean'],1)} |")
    lines+=["","All20 is a descriptive equal-task average across distinct normalized Medium and Hard protocols, not a new unified benchmark. CVM has no eight-task Hard arm; All20 CVM comparison is unavailable rather than padded with fictitious zeros.",
    "## 4. Paired bootstrap (10,000 draws over tasks; valid-pair metrics and explicit zero-on-failure delivery metrics)","| Cohort | Base | New arm | Metric | n | Base | New | Δ | 95% CI | W/T/L |","|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for k,z in S["paired"].items():
        if not z["n"]:continue
        t=k.split("|");ci=z["ci95"];lines.append(f"| {t[0]} | {NAMES[t[1]]} | {NAMES[t[2]]} | {t[3]} | {z['n']} | {fmt(z['base'])} | {fmt(z['new'])} | {fmt(z['delta'])} | [{fmt(ci[0])},{fmt(ci[1])}] | {z['wins']}/{z['ties']}/{z['losses']} |")
    lines+=["## 5. Explicit target verdict",f"- Standalone all12 {fmt(T['full_medium_all12'])} vs CVM {fmt(T['cvm_medium_all12'])}; common valid-{T['common_valid_n']} {fmt(T['full_common_score'])} vs {fmt(T['cvm_common_score'])}. User's strict rounded point thresholds >.640 and >.698: **{T['objective_target_met']}**.",
    f"- Common appearance {fmt(T['full_common_appearance'])} vs {fmt(T['cvm_common_appearance'])}; >.466 requirement **{T['appearance_target_met']}**, .75 aspiration {T['appearance_075_met']}. Coding compression on known billed usage {fmt(T['coding_compression'],2)}× (unknown core-usage calls: {T['full_medium_unknown_core_usage_calls']}; >10× confirmed: {T['token_target_met']}). Full beat-CVM conjunctive point target **{T['full_target_met']}**. Bootstrap intervals are separate; no claim of statistical decisiveness if a paired interval includes zero.",
    f"- Hard: Pure {fmt(T['hard_pure'])}, v4.1 {fmt(T['hard_v41'])}, standalone {fmt(T['hard_full'])}, integrated {fmt(T['hard_integrated'])}. Standalone/integrated exceed Pure: {T['hard_full_beats_pure']}/{T['hard_integrated_beats_pure']}.",
    "## 6. Cost / NFE / timing","| Cohort | Method | Mean coding tokens (n) | Input | Cache | Output | Reasoning | Coding wall s | CPU proxy s | First round s | Gate s | H3 s | Recorded service s | NFE |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in ("Medium","Hard","All20"):
        for k in MAIN:
            z=A[g].get(k)
            if not z:continue
            m=lambda f:fmt(z[f+"_mean"],1)
            lines.append(f"| {g} | {NAMES[k]} | {fmt(z['coding_tokens_mean'],0)} ({z['coding_tokens_n']}) | {fmt(z['token_input_mean'],0)} | {fmt(z['token_cached_mean'],0)} | {fmt(z['token_output_mean'],0)} | {fmt(z['token_reasoning_mean'],0)} | {m('coding_wall_s')} | {m('proxy_cpu_wall_s')} | {m('first_round_core_s')} | {m('gate_wall_s')} | {m('h3_service_s')} | {m('service_sum_s')} | {m('total_dit_nfe')} |")
    lines+=["- Coding is performed once per prompt physically in P15; the separate deployment cost models bill its full B4/repair/audit cost for each hypothetical code-guided arm, and zero for integrated PASS. All returned provider usage, including rejected/aborted attempts, is retained. Missing interrupted usage remains a lower bound. Cached input and reasoning are subsets, not added a second time.",
    "- Standalone counts 40 NFE for full20 source + output; integrated uses frozen P13 R4 policy (22/30 if delivered). Actual P15 new H3 generation count and modeled deployment NFE are different. P13 first-round timings exclude cold load/one-time movement per its own receipts; the mixed resident timings are not a simultaneous latency benchmark.",
    "### Matched delivered CVM Medium cost pairs","| New arm | Metric | n | CVM | New | Ratio |","|---|---|---:|---:|---:|---:|"]
    for k,q in S["matched_cvm_cost"].items():
        for f,z in q.items():lines.append(f"| {NAMES[k]} | {f} | {z['n']} | {fmt(z['cvm'],1)} | {fmt(z['new'],1)} | {fmt(z['ratio'],2)}× |")
    lines+=["## 7. Per-task actual evidence"]
    for r in rows:
        z=r["methods"];b=z["full"];i=z["integrated"];lines += [f"### {r['task']} ({r['group']})",f"- Route {i['route']}; pure {fmt(z['pure']['original_score'])}; v4.1 {fmt(z['v41']['original_score'])}; full {fmt(b['original_score'])}, routed {fmt(i['original_score'])}; full/routed app {fmt(b['appearance'])}/{fmt(i['appearance'])}.",f"- Proxy dual={b['dual_pass']}, gate={b['gate_pass']}, blind: {(b.get('blind_proxy') or {}).get('reason','NA')}. Border: {json.dumps(b.get('border_margins'),ensure_ascii=False)}.",f"- Full final evidence: {json.dumps(b.get('evaluation_evidence'),ensure_ascii=False)}; blind {b.get('final_review_reason')}.",f"- Routed evidence: {json.dumps(i.get('evaluation_evidence'),ensure_ascii=False)}; blind {i.get('final_review_reason')}."] 
    lines+=["## 8. Limitations / reproducibility",f"- {S['integrity']['historical_files']} historical file hashes {S['integrity']['status']}; v4.2 freeze verified. Cleanup {S['cleanup']['status']}; all own processes gone {S['cleanup']['all_own_processes_gone']}; foreign never signaled {S['cleanup']['foreign_processes_never_signaled']}.",
    "- Dev20 is the same known development cohort at one seed, not independent generalization. Neither the CPU floor-corner result nor the 8% proxy border implies a guaranteed H3/CoTracker pass. Frozen official adapted Hard rubrics are not the original external ensemble. Calibrated abstentions remain NA.",
    "Do not select/retune v4.2 based on these final scores; P16 must use its exact frozen source on a genuinely untouched holdout."]
    release=S.get("release_zero_evidence")
    if release:
        lines.append(f"- All six ever-leased devices individually have independent phase-release 0 MiB / 0% / zero-app proof: {release['all_leased_have_independent_zero_release_evidence']}. Final foreign reoccupation is explicitly retained in cleanup.json; follow-up own live/process/apps are {len(release['followup_live_owned_processes'])}/{len(release['followup_owned_compute_apps'])}. See release_zero_evidence.json. GPU 0/6 never leased.")
    sens=S.get("count_cross_label_sensitivity")
    if sens:
        lines+=["","## 9. Additional read-only count identity sensitivity (not the frozen primary metric)",
        "Score-free visual inspection showed an apparent single balloon simultaneously labeled as kite in the Full20 count0190 video. On all four count tasks and all six arms, we ran the same CPU-only greedy overlapping-box suppression at IoU>=.5 across labels, using the original detections. No score/receipt was modified. Confidence need not be calibrated across classes; this is sensitivity, not substitute ground truth.",
        "| Medium arm | All12 sensitivity | Valid mean (n) | Strict |","|---|---:|---:|---:|"]
        for k,z in sens["medium_aggregate"].items():lines.append(f"| {NAMES[k]} | {fmt(z['delivery_adjusted'])} | {fmt(z['valid_mean'])} ({z['valid']}) | {z['strict']}/12 |")
        pp=sens["paired_sensitivity"]["full"];aa=sens["paired_sensitivity"]["full_all12"]
        lines.append(f"- Common valid-{pp['n']}: CVM {fmt(pp['base'])}, v4.2 {fmt(pp['new'])}, Δ {fmt(pp['delta'])}, 95% CI {pp['ci95']}. All12 delivery Δ {fmt(aa['delta'])}, 95% CI {aa['ci95']}. Thus the original point-score target and robustness conclusion must be separated.")
        lines.append("- Exact detector overlay: artifacts/figures/p15_count0190_box_overlap.png; all per-frame conflicts and six-arm results: reports/p15_crosslabel_count_sensitivity.json.")
    extra=R/"posthoc_visual_diagnosis.md"
    if extra.exists():lines+=["","## 10. Actual downstream visual inspection",extra.read_text()]
    (R/"p15_v42_report.md").write_text("\n".join(lines)+"\n")
def main():
    jobs={(j["pilot"],j["method"]):j for j in read(X/"configs/render_jobs.json")};rows=[]
    for c in M["cases"]:
        old=old_methods(c);cost=code_cost(c)
        for k,a in (("full","v42_full"),("integrated","v42_integrated")):old[k]=new(c,jobs[c["id"],a],old,cost)
        rows.append({"task":c["id"],"difficulty":c["difficulty"],"group":category(c),"benchmark":c["benchmark"],"prompt":c["prompt"],"methods":old})
    A={};P={}
    for g in ("Medium","Hard","Spatial","Motion","Count","VGIF","PhyGen","All20"):
        q=rows if g=="All20" else [r for r in rows if r["difficulty"]==g or r["group"]==g]
        A[g]={k:aggregate(q,k) for k in MAIN}
        if g=="All20":A[g]["cvm"]=None
        for b in ("pure","v32","cvm","v41","full"):
            for a in ("full","integrated"):
                if a==b or g=="All20" and b=="cvm":continue
                for metric in ("original_score","delivery_adjusted_score","delivery_strict_pass","appearance","naturalness","calibrated_score","independent_box_score","vlm_score"):
                    P["|".join((g,b,a,metric))]=paired(q,b,a,metric)
    mm=A["Medium"];hd=A["Hard"];p=P["Medium|cvm|full|original_score"];ap=P["Medium|cvm|full|appearance"]
    T={"full_medium_all12":mm["full"]["delivery_adjusted_score"],"cvm_medium_all12":mm["cvm"]["delivery_adjusted_score"],"common_valid_n":p["n"],"full_common_score":p["new"],"cvm_common_score":p["base"],"full_common_appearance":ap["new"],"cvm_common_appearance":ap["base"],"coding_compression":mm["cvm"]["coding_tokens_mean"]/mm["full"]["coding_tokens_mean"] if mm["full"]["coding_tokens_mean"] else None,"hard_pure":hd["pure"]["delivery_adjusted_score"],"hard_v41":hd["v41"]["delivery_adjusted_score"],"hard_full":hd["full"]["delivery_adjusted_score"],"hard_integrated":hd["integrated"]["delivery_adjusted_score"],"full_medium_unknown_core_usage_calls":mm["full"]["unknown_core_usage_calls"]}
    T.update(objective_target_met=bool(T["full_medium_all12"]>.640 and p["n"]==11 and p["new"]>.698),appearance_target_met=bool(ap["n"]==11 and ap["new"]>.466),appearance_075_met=bool(mm["full"]["appearance_mean"] is not None and mm["full"]["appearance_mean"]>=.75),token_point_target_on_known_usage=bool(T["coding_compression"] and T["coding_compression"]>10),token_target_met=bool(T["coding_compression"] and T["coding_compression"]>10 and T["full_medium_unknown_core_usage_calls"]==0),hard_full_beats_pure=T["hard_full"]>T["hard_pure"],hard_integrated_beats_pure=T["hard_integrated"]>T["hard_pure"])
    T["full_target_met"]=all(T[k] for k in ("objective_target_met","appearance_target_met","token_target_met"))
    I=integrity();C=read(R/"cleanup.json");ph=read(R/"phase1_proxy_audit_v42.json")
    complete=all(r["methods"][k]["generation_status"]=="PASS" and all(num(r["methods"][k].get(f)) for f in ("original_score","vlm_score","appearance","naturalness")) for r in rows for k in ("full","integrated"))
    complete &= all(load(q["result"]).get("status")=="PASS" for q in read(X/"configs/eval_queue.json"))
    S={"stage":"P15","status":"PASS" if complete and I["status"]==C["status"]==ph["status"]=="PASS" else "PARTIAL","version":"v4.2","at":now(),"scientific_complete":complete,"rows":rows,"groups":A,"paired":P,"targets":T,"phase1":ph,"compiler_reconciliation":load(R/"compiler_norm_reconciliation.json"),"source_amendment":load(R/"source_amendment.json"),"matched_cvm_cost":cost_pairs(rows),"route_contract":read(X/"configs/route_contract.json"),"render_matrix":read(R/"render_matrix.json"),"evaluation_matrix":read(R/"eval_matrix.json"),"integrity":I,"cleanup":C,"frozen_manifest":read(R/"v42_frozen_manifest.json"),"pure_style_fill_plan":load(R/"pure_style_fill_plan.json")}
    S["count_cross_label_sensitivity"]=load(R/"p15_crosslabel_count_sensitivity.json") or None
    S["release_zero_evidence"]=load(R/"release_zero_evidence.json") or None
    S["counts"]={k:{"delivered":sum(r["methods"][k]["generation_status"]=="PASS" for r in rows),"evaluated":sum(num(r["methods"][k]["original_score"]) for r in rows)} for k in ("full","integrated")}
    write(R/"p15_summary.json",S);write_csv(rows);F.mkdir(parents=True,exist_ok=True);final_grid(rows);failure_grid(rows);report(S)
    write(R/"stage_done.json",dict(status=S["status"],scientific_complete=complete,counts=S["counts"],targets=T,cleanup=C["status"],input_integrity=I["status"],at=now()))
    print("P15 SEALED",S["status"],T,flush=True)
if __name__=="__main__":main()
