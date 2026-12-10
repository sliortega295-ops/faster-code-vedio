"""Freeze one global style choice from sealed P7.5; no new coding."""
from common import *
from PIL import Image,ImageFilter
import io,random,statistics
P65=X.parent/"20261202-p6_5-qwen-ir-v3_1";P75=X.parent/"20261204-p7_5-h3-fullframe-ref"
METHOD="v32_final"
def mean(x):return statistics.mean(x) if x else None
def decide(s,pol):
    assert s["status"]=="COMPLETE" and s["verification"]["status"]=="PASS" and len(s["rows"])==8
    rows=s["rows"];a="v3_style";b="h3_fullframe_ref";margin=pol["margin"];checks={};metrics={}
    for tier in ("Medium","Hard","All8"):
        rr=[q["methods"] for q in rows if tier=="All8" or q["difficulty"]==tier]
        d={}
        for k in ("original_score","calibrated_score","vlm_score","style_score","naturalness"):
            pairs=[(q[a][k],q[b][k]) for q in rr if type(q[a].get(k)) in (int,float) and type(q[b].get(k)) in (int,float)]
            d[k]={"n":len(pairs),"mosaic":mean([x for x,y in pairs]),"fullframe":mean([y for x,y in pairs]),"delta":mean([y-x for x,y in pairs])}
        d["strict_pass"]={"mosaic":sum(q[a]["strict_pass"] is True for q in rr),"fullframe":sum(q[b]["strict_pass"] is True for q in rr)}
        metrics[tier]=d
        if tier!="All8":
            checks[tier+"_task"]=d["original_score"]["n"]==len(rr) and d["original_score"]["delta"]>=-margin
            checks[tier+"_strict"]=d["strict_pass"]["fullframe"]>=d["strict_pass"]["mosaic"]
    c=metrics["Medium"]["calibrated_score"];checks["calibrated_if_available"]=c["n"]==0 or c["delta"]>=-margin
    a=metrics["All8"]["style_score"];checks["appearance_gain"]=a["n"]==8 and a["delta"]>0
    return {"winner":"fullframe" if all(checks.values()) else "mosaic","checks":checks,"metrics":metrics,"rule":pol}
def make_ref(pid,v,kind):
    t=time.monotonic()
    folder=X/"artifacts/style_ref"/pid;folder.mkdir(parents=True,exist_ok=True)
    idx=v["frames"]//2
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-threads","1","-i",v["path"],"-an","-vf",f"select=eq(n\\,{idx})","-frames:v","1","-f","image2pipe","-vcodec","png","-"],timeout=90)
    im=Image.open(io.BytesIO(raw)).convert("RGB");assert im.size==(960,544)
    output=folder/"reference.png"
    if kind=="mosaic":
        source=im.resize((720,408),Image.Resampling.LANCZOS);nx,ny=15,12;tw,th=48,34
        tiles=[source.crop((x*tw,y*th,(x+1)*tw,(y+1)*th)) for y in range(ny) for x in range(nx)]
        ids=list(range(nx*ny));rng=random.Random(42)
        while True:
            rng.shuffle(ids)
            if all(i!=v for i,v in enumerate(ids)):break
        style=Image.new("RGB",(720,408))
        for i,j in enumerate(ids):style.paste(tiles[j],((i%nx)*tw,(i//nx)*th))
        im=style.filter(ImageFilter.GaussianBlur(2.5))
    im.save(output)
    ref={"path":str(output),"sha256":sha(output)}
    return {"pilot":pid,"style_ref":ref,"pure_video_sha256":v["sha256"],"frame":idx,"kind":kind,"reused":False,"preprocess_seconds":time.monotonic()-t}
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    if (X/"reports/frozen_protocol.json").exists():
        from freeze_inputs import verify_frozen
        verify_frozen();return
    done=read(P75/"reports/controller_done.json");assert done["status"]=="COMPLETE" and done["gpu_release"]=="PASS" and done["frozen_sources_unchanged"]
    s75=read(P75/"reports/p7_5_summary.json");pol=read(X/"configs/style_selection_policy.json");d=decide(s75,pol);d.update(status="PASS",at=now(),p75_summary_sha256=sha(P75/"reports/p7_5_summary.json"))
    write(X/"configs/style_decision.json",d);print("GLOBAL_STYLE_WINNER",d["winner"],d["checks"],flush=True)
    m=read(X/"configs/scene_manifest.json");sources=dict(m["source_hashes"]);loc={}
    def seal(p,h=None):
        p=Path(p);v=sha(p);assert h is None or h==v,p
        (loc if p.is_relative_to(X) else sources)[str(p.relative_to(X)) if p.is_relative_to(X) else str(p)]=v
    for p in (P75/"reports/controller_done.json",P75/"reports/p7_5_summary.json",P75/"reports/fullframe_manifest.json",P65/"configs/render_jobs.json"):seal(p)
    full={q["pilot"]:q["reference"] for q in read(P75/"reports/fullframe_manifest.json")["rows"]}
    mosaic={j["pilot"]:j["style_ref"] for j in read(P65/"configs/render_jobs.json") if j["method"]=="v3_style"}
    refs0=full if d["winner"]=="fullframe" else mosaic
    refs=[];jobs=[]
    for r in m["rows"]:
        pid=r["pilot"];rrp=X/"reports/proxy_receipts"/(pid+".json");rr=read(rrp);assert rr["status"]=="PASS" and rr["source_ir_sha256"]==r["ir"]["sha256"] and rr["qa"]["all_124_pose_equal"] and rr["qa"]["all_124_id_mask_equal"]
        seal(rrp);seal(rr["proxy"]["path"],rr["proxy"]["sha256"])
        if pid in refs0:
            z={"pilot":pid,"style_ref":refs0[pid],"pure_video_sha256":r["pure_video"]["sha256"],"frame":62,"kind":d["winner"],"reused":True}
        else:z=make_ref(pid,r["pure_video"],d["winner"])
        seal(z["style_ref"]["path"],z["style_ref"]["sha256"]);refs.append(z)
        c=read(r["coding_receipt"]);cp=X/"reports/coding"/(pid+".json")
        # New stage-local receipt; same IR, coding prompt and historic token bill.
        c={**c,"proxy":rr["proxy"],"v32_rgb_receipt":str(rrp),"original_coding_receipt":r["coding_receipt"],"original_coding_sha256":r["coding_receipt_sha256"],"new_coding_calls":0,"historical_coding_wall_seconds":c.get("coding_wall_seconds"),"historical_proxy_wall_seconds":c.get("render_wall_seconds"),"new_rgb_proxy_wall_seconds":rr["wall_seconds"],"new_rgb_proxy_render_seconds":rr["render_seconds"]}
        write(cp,c);seal(cp)
        jid="p8__v32_final__"+pid;old=r["job"]
        j={**old,"id":jid,"method":METHOD,"coding_receipt":str(cp),"output":str(X/"artifacts/videos"/jid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(jid+".json")),"style_ref":z["style_ref"]}
        assert (j["seed"],j["steps"],j["keep"])==(42,20,5);jobs.append(j)
    assert len(jobs)==20
    write(X/"configs/style_ref_manifest.json",{"status":"PASS","winner":d["winner"],"rows":refs,"decision_sha256":sha(X/"configs/style_decision.json")})
    write(X/"configs/render_jobs.json",jobs)
    spec={"directory":X.name,"stage":"P8","method":METHOD,"planned":20,"old_arms_reused":len(read(X/"configs/old_main_rows.json")),"predecessor":P75.name}
    write(X/"configs/stage_spec.json",spec)
    for p in list((X/"configs").glob("*.json"))+[X/"reports/proxy_render_all.json",X/"reports/proxy_smoke.json",X/"scripts/frozen_bam4d.js",X/"artifacts/vendor/three.module.js"]:seal(p)
    # Compare every reused evaluator script and original model/config snapshot.
    p75f=read(P75/"reports/frozen_protocol.json")
    for path,h in p75f["source_hashes"].items():
        if "/models/" in path or "/repos/CodeVideoModel/cvm/" in path:seal(path,h)
    for n in ("resident_h3.py","h3_conditioning.py","p6_vlm_eval.py","p6_objective_eval.py","objective_worker.py","evaluate_p3.py","vlm_follow.py","p5_eval_common.py","calibrated_matching.py","sensitivity.py","qwen_api.py","p6_model.py","coding_model.py","p4_env.sh","common.py"):
        assert sha(X/"scripts"/n)==sha(P65/"scripts"/n),n
        seal(P65/"scripts"/n);seal(X/"scripts"/n)
    write(X/"reports/frozen_protocol.json",{"status":"PASS","stage":"P8","method":METHOD,"planned_new":20,"source_hashes":sources,"local_hashes":loc,"style_choice":d["winner"],"new_coding_calls":0,"old_source_rows":spec["old_arms_reused"]})
    print("P8_FROZEN",len(jobs),d["winner"],flush=True)
if __name__=="__main__":main()
