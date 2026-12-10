"""CPU audit and real frame contact sheets before H3 admission."""
from common import *
from PIL import Image,ImageDraw,ImageFont
import statistics,collections,textwrap,argparse
import numpy as np
R=X/"reports";F=X/"artifacts/figures"
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def fmt(x,n=3):return f"{x:.{n}f}" if type(x) in (int,float) else "NA"
def three(z,ids=(0,62,123)):
    if not z:return None
    assert sha(z["path"])==z["sha256"]
    return frames(z["path"],list(ids))
def grid(rows,fn):
    W0=382;CW=224;H0=153;HEAD=110;W=W0+9*CW+30;H=HEAD+len(rows)*H0+38
    im=Image.new("RGB",(W,H),"#eff3f7");d=ImageDraw.Draw(im)
    d.text((16,10),"BAM-4D v4.2 | Real 3D proxy comparison, frame 0 / 62 / 123",font=font(28,True),fill="#17334b")
    d.text((16,47),"All frozen cases. Same text; old v3.2/v4.1 vs fresh v4.2 Qwen B4. Scores are blind proxy review, not final-video correctness.",font=font(16),fill="#4b6580")
    for j,k in enumerate(("Frozen v3.2 RGB proxy","Frozen v4.1-norm proxy","New v4.2 proxy")):
        d.text((W0+j*3*CW+12,77),k,font=font(19,True),fill="#203c56")
    for i,r in enumerate(rows):
        y=HEAD+i*H0;b=r["case"];c=r["coding"];v=c.get("selected_validation",{});bl=c.get("blind",{}).get("result",{})
        d.rounded_rectangle((7,y,W0-4,y+H0-7),9,fill="white",outline="#d2dce7")
        d.text((16,y+5),b["id"]+" · "+b["difficulty"],font=font(16,True),fill="#233e58")
        for j,line in enumerate(textwrap.wrap(b["prompt"].strip(),43)[:3]):d.text((16,y+30+j*18),line,font=font(13),fill="#4a5e72")
        d.text((16,y+104),f"Dual {'PASS' if v.get('dual_pass') else 'FAIL'} | Gate {'PASS' if v.get('gate_pass') else 'FAIL'} | Blind {fmt(bl.get('score'))}",font=font(13,True),fill="#167557" if v.get("gate_pass") else "#b1494c")
        d.text((16,y+125),f"Qwen {fmt(c['coding_cost']['total_tokens']/1000,1)}K tokens",font=font(13),fill="#476682")
        for j,vv in enumerate((b["baselines"]["v32_final"]["proxy"],b["history_methods"]["v4"]["proxy"],c.get("proxy"))):
            ar=three(vv)
            for k in range(3):
                x=W0+(j*3+k)*CW+4
                d.rounded_rectangle((x,y,x+CW-5,y+H0-7),5,fill="white",outline="#d5dce4")
                if ar is None:d.text((x+10,y+54),"NO PROXY",font=font(15,True),fill="#a34c51")
                else:
                    q=Image.fromarray(ar[k]);q.thumbnail((CW-12,126));im.paste(q,(x+3,y+4))
                d.text((x+5,y+127),f"f{[0,62,123][k]}",font=font(12),fill="#55718a")
    d.text((16,H-30),"Actual encoded proxy video frames; no hand editing or synthetic score placeholders. Failed deliveries remain explicit.",font=font(15),fill="#4b6580")
    im.save(fn)
def main():
    a=argparse.ArgumentParser();a.add_argument("--version",default="v4.2");q=a.parse_args();m=read(X/"configs/p15_manifest.json");rows=[]
    for c in m["cases"]:
        p=R/"coding"/q.version/(c["id"]+".json");z=read(p)
        if z.get("status")=="PASS":assert sha(z["proxy"]["path"])==z["proxy"]["sha256"] and sha(z["final_ir"]["path"])==z["final_ir"]["sha256"]
        rows.append({"case":c,"coding":z})
    assert len(rows)==20
    summary=[];diag=[];mean=lambda xs:statistics.mean(xs) if xs else None
    for r in rows:
        c,z=r["case"],r["coding"];v=z.get("selected_validation",{});bl=z["blind"].get("result",{});ir=load(z.get("final_ir",{}).get("path",""))
        iv=load(z.get("final_inventory",""));pl=load(z.get("final_plan",""));groups=collections.Counter(o.get("shape") for o in iv.get("entities",[]))
        audit=z.get("semantic",{});issues=[e["code"] for e in v.get("diagnostics",{}).get("errors",[])]
        diag.append(dict(task=c["id"],difficulty=c["difficulty"],benchmark=c["benchmark"],category=c["category"],prompt=c["prompt"],status=z["status"],dual=v.get("dual_pass"),gate=v.get("gate_pass"),blind=bl,semantic=audit.get("audit"),visual_patch_accepted=audit.get("accepted"),visual_patch_rejection=audit.get("rejection_reasons"),diagnostics=v.get("diagnostics"),min_diam_px=min([a["min_diam_px"] for a in v.get("spatial",[]) if a.get("min_diam_px") is not None],default=None),directions=v.get("directional_measures",[]),border_margins=v.get("border_margins",[]),environment_audit=v.get("environment_audit"),camera=v.get("camera_fit"),shape_counts=dict(groups),inventory=[{k:o[k] for k in ("id","label","role","shape","size","color","parts") if k in o} for o in iv.get("entities",[])],plan=pl,proxy=z.get("proxy"),fitted_ir=z.get("final_ir"),preview=z.get("preview"),tokens=z["coding_cost"]["total_tokens"]))
    for name in ("All20","Medium","Hard","spatial","motion","count","VGIF","PhyGen"):
        if name=="All20":ss=rows
        elif name in ("Medium","Hard"):ss=[r for r in rows if r["case"]["difficulty"]==name]
        elif name in ("VGIF","PhyGen"):ss=[r for r in rows if r["case"]["benchmark"]==name]
        else:ss=[r for r in rows if r["case"]["difficulty"]=="Medium" and r["case"]["category"]=={"spatial":"spatial_relationships","motion":"motion_binding","count":"generative_numeracy"}[name]]
        if not ss:continue
        qq=[r["coding"] for r in ss];b=[z["blind"]["result"]["score"] for z in qq if z["blind"]["status"]=="PASS"]
        summary.append(dict(group=name,n=len(qq),compile_ok=sum(z["compile_ok"] for z in qq),delivered=sum(z["status"]=="PASS" for z in qq),dual_pass=sum(bool(z["selected_validation"].get("dual_pass")) for z in qq),gate_pass=sum(z["gate_pass"] for z in qq),blind_valid=len(b),blind_mean=mean(b),blind_delivery_mean=sum(b)/len(qq),blind_strict=sum(bool(z["blind"].get("result",{}).get("strict_pass")) for z in qq),tokens_mean=mean([z["coding_cost"]["total_tokens"] for z in qq]),coding_wall_mean=mean([z["coding_wall_seconds"] for z in qq]),visual_patch_accepted=sum(z.get("semantic",{}).get("accepted",False) for z in qq)))
    F.mkdir(exist_ok=True,parents=True);grid(rows,F/f"p15_v42_proxy_grid_{q.version}.png"); (F/"p15_v42_proxy_grid.png").write_bytes((F/f"p15_v42_proxy_grid_{q.version}.png").read_bytes())
    # Category-grouped QA images make actual failure modes inspectable.
    for name,ss in [("medium",[r for r in rows if r["case"]["difficulty"]=="Medium"]),("hard",[r for r in rows if r["case"]["difficulty"]=="Hard"])]:
        grid(ss,F/f"p15_proxy_qa_{q.version}_{name}.png")
    all_ready=all(r["coding"]["blind"]["status"] in ("PASS","UNEXECUTABLE") for r in rows)
    z={"status":"PASS" if all_ready else "PARTIAL","version":q.version,"groups":summary,"per_case":diag,"at":now(),"no_h3":True,"review_not_used_to_select_cases":True}
    write(R/f"phase1_proxy_audit_v42.json",z)
    lines=["# P15 Phase 1 — actual CPU / Qwen proxy audit",f"Version {q.version}; all 20 frozen prompts, no H3.", "| Group | Delivered | Dual | Gate | Blind score (valid) | Strict blind | Mean coding tokens | Wall s |","|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in summary:lines.append(f"| {s['group']} | {s['delivered']}/{s['n']} | {s['dual_pass']}/{s['n']} | {s['gate_pass']}/{s['n']} | {fmt(s['blind_mean'])} ({s['blind_valid']}) | {s['blind_strict']}/{s['n']} | {fmt(s['tokens_mean'],0)} | {fmt(s['coding_wall_mean'],1)} |")
    lines+=["","## Per-task independent audit (not coding selection)"]
    for d in diag:
        lines +=[f"### {d['task']}",f"- Prompt: {d['prompt']}",f"- Dual={d['dual']}; Gate={d['gate']}; Blind={fmt(d['blind'].get('score'))}; visible reason: {d['blind'].get('reason','NA')}",f"- Symbolic diagnostic: {json.dumps(d['diagnostics'],ensure_ascii=False)}",f"- Local audit: {d['semantic']}; visual patch accepted={d['visual_patch_accepted']}; rejection={d['visual_patch_rejection']}",f"- Direction evidence: {json.dumps(d['directions'],ensure_ascii=False)}"]
    (R/f"phase1_proxy_audit_v42.md").write_text("\n".join(lines)+"\n")
    print("PHASE1 PROXY AUDIT",z["status"],summary[0],flush=True)
if __name__=="__main__":main()
