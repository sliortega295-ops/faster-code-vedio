"""P7.5 CPU freeze: exactly eight new jobs, exact lossless decoded middle RGB.
All predecessor reads are read-only; no model imports or CUDA initialization.
"""
from common import *
from PIL import Image
import shutil, collections, sys
P65=X.parent/"20261202-p6_5-qwen-ir-v3_1"
P5=X.parent/"20261201-p5-video-first-holdout"
METHOD="h3_fullframe_ref"
EXPECTED=("tc_spatial_0103","tc_motion_0007","tc_count_0190","tc_count_0109","vg_sample_0141","vg_sample_0085","phy_133","phy_008")
COPY_SCRIPTS=("common.py","resident_h3.py","h3_conditioning.py","p4_env.sh","p5_eval_common.py","p6_vlm_eval.py","p6_model.py","coding_model.py","qwen_api.py","vlm_follow.py","evaluate_p3.py","objective_worker.py","p6_objective_eval.py","calibrated_matching.py","sensitivity.py","vllm_cli.py")
COPY_CONFIGS=("p5_manifest.json","pilot_20_manifest.json","evaluation_adapter.json")
MODELS=(D/"models/MiniMax-H3-ref2va",D/"models/Qwen3.8-27B",D/"models/compbench-p5")
def exact_rgb(v,index):
    """Frame number is decoded-frame index, not an approximate seek time."""
    args=[str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-threads","1","-filter_threads","1","-i",v["path"],"-an","-vf",f"select=eq(n\\,{index})","-vsync","0","-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"]
    raw=subprocess.check_output(args,timeout=90)
    assert len(raw)==v["width"]*v["height"]*3,(len(raw),v)
    return raw
def valid_trace(w,style):
    assert w["seed"]==42 and w["steps"]==20 and w["keep"]==5
    assert w["reference_policy"]=={"base":["image"] if style else [],"full":["image","video"] if style else ["video"]}
    t=w["step_trace"];assert len(t)==20
    assert [r["step"] for r in t]==list(range(1,21))
    assert [r["proxy_active"] for r in t]==[True]*5+[False]*15
    assert [r["style_active"] for r in t]==[style]*20
    assert all(r["proxy_rows"]>0 for r in t[:5]) and all(r["proxy_rows"]==0 for r in t[5:])
    base=w["condition_shapes"]["base_rows"][0];full=w["condition_shapes"]["full_rows"][0]
    assert (base>0 if style else base==0) and full>base
    assert all(r["condition_rows"]==(full if i<5 else base) for i,r in enumerate(t))
    return {"base_rows":base,"full_rows":full,"proxy_rows":full-base}
def verify_frozen(full=True):
    f=read(X/"reports/frozen_protocol.json")
    assert f["status"]=="PASS" and f["method"]==METHOD and f["planned_new"]==8
    for path,h in f["source_hashes"].items():assert sha(path)==h,"predecessor content changed: "+path
    for path,h in f["local_hashes"].items():assert sha(X/path)==h,"frozen stage input changed: "+path
    jobs=read(X/"configs/render_jobs.json");assert len(jobs)==8 and len({j["id"] for j in jobs})==8
    assert set(j["pilot"] for j in jobs)==set(EXPECTED)
    for j in jobs:
        assert j["method"]==METHOD and (j["type"],j["seed"],j["steps"],j["keep"])==("ref",42,20,5)
        assert Path(j["output"]).is_relative_to(X/"artifacts/videos") and Path(j["receipt"]).is_relative_to(X/"reports/runs")
        assert Path(j["style_ref"]["path"]).is_relative_to(X/"artifacts/fullframe_ref")
        assert sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
    if full:
        for row in f["frames"]:
            im=Image.open(row["reference"]["path"])
            assert im.mode=="RGB" and im.size==(row["width"],row["height"])
            assert hashlib.sha256(im.tobytes()).hexdigest()==row["rgb_sha256"]
    return f
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" and X.name=="20261204-p7_5-h3-fullframe-ref"
    if (X/"reports/frozen_protocol.json").exists():
        f=verify_frozen();print("EXISTING_FREEZE_VERIFIED",len(f["frames"]));return
    src={};local={};frames=[];proof=[];jobs=[]
    def seal(p,expect=None):
        p=Path(p);h=sha(p)
        if expect is not None:assert h==expect,str(p)
        if str(p) in src:assert src[str(p)]==h
        src[str(p)]=h;return h
    def copy(p,dst):
        p=Path(p);dst=Path(dst);h=seal(p)
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():assert sha(dst)==h,dst
        else:shutil.copyfile(p,dst)
        local[str(dst.relative_to(X))]=h
    def video(v,root):
        p=Path(v["path"]);assert p.resolve().is_relative_to(root.resolve())
        assert (v["width"],v["height"],v["frames"],v["fps"])==(960,544,124,24),v
        assert p.stat().st_size==v["bytes"]
        seal(p,v["sha256"])
        return p
    def receipt(p,v=None):
        seal(p);r=read(p);assert r["status"]=="PASS",(p,r.get("status"))
        if v is not None:assert r["video_sha256"]==v["sha256"],p
        return r
    def passval(r):return r.get("strict_pass",r.get("pass"))
    assert read(P65/"reports/phase2_override_finished.json")["status"]=="COMPLETE"
    assert read(P65/"reports/phase2_verification.json")["status"]=="PASS"
    for p in (P65/"reports/phase2_override_finished.json",P65/"reports/phase2_verification.json",P65/"reports/p6_5_summary.json",P65/"reports/p6_5_report.md",P65/"reports/frozen_protocol.json",P65/"configs/p6_manifest.json",P65/"configs/render_jobs.json",P5/"reports/p5_summary.json"):seal(p)
    frozen=read(P65/"reports/frozen_protocol.json")["source_hashes"]
    for name in COPY_SCRIPTS:
        p=P65/"scripts"/name
        if "scripts/"+name in frozen:seal(p,frozen["scripts/"+name])
        copy(p,X/"scripts"/name)
    for name in COPY_CONFIGS:copy(P65/"configs"/name,X/"configs"/name)
    copy(P5/"configs/objective_weights.sha256",X/"configs/objective_weights.sha256")
    copy(P65/"reports/phase2_style_pairs.json",X/"configs/frozen_pairs.json")
    assert sha(X/"configs/pilot_20_manifest.json")==read(X/"configs/evaluation_adapter.json")["pilot_manifest_sha256"]
    pairs=read(X/"configs/frozen_pairs.json");rows=pairs["rows"]
    assert len(rows)==8 and set(r["pilot"] for r in rows)==set(EXPECTED)
    assert collections.Counter(r["difficulty"] for r in rows)=={"Medium":4,"Hard":4}
    assert all(set(r["methods"])=={"pure","v3","v3_style"} for r in rows)
    oldjobs={r["pilot"]:r for r in read(P65/"configs/render_jobs.json") if r.get("style_ref")}
    assert len(oldjobs)==8 and set(oldjobs)==set(EXPECTED)
    pilots={r["id"]:r for r in read(X/"configs/p5_manifest.json")["rows"]}
    for row in rows:
        pid=row["pilot"];methods=row["methods"];old=oldjobs[pid];p=pilots[pid]
        assert (old["type"],old["seed"],old["steps"],old["keep"],old["method"])==("ref",42,20,5,"v3_style")
        seal(old["prompt_path"],old["prompt_sha256"]);assert p["prompt_sha256"]==old["prompt_sha256"]
        seal(p["entry_path"],p["entry_sha256"])
        seal(old["coding_receipt"]);c=read(old["coding_receipt"]);assert c["status"]=="PASS" and c["pilot"]==pid
        proxy=c["proxy"];video(proxy,P65);seal(c["final_ir"]["path"],c["final_ir"]["sha256"])
        seal(c["render_prompt"]["path"],c["render_prompt"]["sha256"])
        mosaic=old["style_ref"];seal(mosaic["path"],mosaic["sha256"])
        old_runs={}
        for meth,r in methods.items():
            base=P5 if meth=="pure" else P65;v=r["video"];job=r["id"]
            assert r["generation_status"]=="PASS"
            video(v,base)
            runpath=base/"reports/runs"/(job+".json");run=receipt(runpath);w=run["worker"]
            assert w["video"]["sha256"]==v["sha256"] and w["video"]["path"]==v["path"]
            ev=receipt(base/"reports/evaluation"/(job+".json"),v)["result"]
            st=receipt(P65/"reports/style_eval"/(job+".json"),v)["result"]
            assert r["vlm_score"]==ev["score"] and r["vlm_pass"]==passval(ev)
            assert r["style_score"]==st["score"] and r["naturalness"]==st["naturalness"] and r["appearance"]==st
            if row["difficulty"]=="Medium":
                od=receipt(base/"reports/objective"/(job+".json"),v)["result"]
                ca=receipt(P65/"reports/objective_calibrated"/(job+".json"),v)["result"]
                assert r["original_score"]==od["score"] and r["strict_pass"]==passval(od)
                assert r["calibrated_score"]==ca["score"] and r["calibrated_pass"]==passval(ca)
            else:assert r["original_score"]==ev["score"] and r["strict_pass"]==passval(ev)
            if meth!="pure":
                assert w["proxy"]["sha256"]==proxy["sha256"]
                valid_trace(w,meth=="v3_style")
            if meth=="v3_style":
                assert w["style_reference"]["sha256"]==mosaic["sha256"]
                assert w["coding_receipt"]==old["coding_receipt"]
            old_runs[meth]={"id":job,"video_sha256":v["sha256"],"receipt_sha256":src[str(runpath)],"scores_verified":True}
        v=methods["pure"]["video"];idx=v["frames"]//2;raw=exact_rgb(v,idx);rh=hashlib.sha256(raw).hexdigest()
        out=X/"artifacts/fullframe_ref"/pid/"reference.png";out.parent.mkdir(parents=True,exist_ok=True)
        if not out.exists():
            tmp=out.with_suffix(".partial.png");Image.frombytes("RGB",(v["width"],v["height"]),raw).save(tmp,format="PNG",compress_level=6);tmp.replace(out)
        with Image.open(out) as im:assert im.mode=="RGB" and im.size==(v["width"],v["height"]) and im.tobytes()==raw
        ref={"path":str(out),"sha256":sha(out)}
        local[str(out.relative_to(X))]=ref["sha256"]
        frames.append({"pilot":pid,"difficulty":row["difficulty"],"source_video":v,"frame_index":idx,"timestamp_sec":idx/v["fps"],"width":v["width"],"height":v["height"],"mode":"RGB","rgb_sha256":rh,"reference":ref,"transforms":[],"pixel_exact":True})
        jid="p75__h3_fullframe_ref__"+pid
        new={**old,"id":jid,"method":METHOD,"output":str(X/"artifacts/videos"/jid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(jid+".json")),"style_ref":ref}
        assert {k for k in new if new[k]!=old[k]}=={"id","method","output","receipt","style_ref"}
        assert not Path(new["output"]).exists() and not Path(new["receipt"]).exists()
        jobs.append(new);proof.append({"pilot":pid,"old_job":old,"new_job":new,"old_runs":old_runs,"same_coding_proxy_sha256":proxy["sha256"],"same_render_prompt_sha256":c["render_prompt"]["sha256"],"middle_frame":idx})
        print(now(),"FROZEN",pid,idx,ref["sha256"],"RGB",rh,flush=True)
    for d in MODELS:assert d.is_dir(),d
    # Existing model snapshots are reused, no weight download. Check their identity/config and
    # the complete, already-frozen objective detector manifest in the CPU preflight.
    for f in (D/"models/MiniMax-H3-ref2va/modular_model_index.json",D/"models/Qwen3.8-27B/config.json",D/"models/Qwen3.8-27B/tokenizer.json",D/"repos/CodeVideoModel/cvm/video.py",D/"repos/CodeVideoModel/cvm/__init__.py"):
        seal(f)
    for ln in (X/"configs/objective_weights.sha256").read_text().splitlines():
        h,p=ln.split(maxsplit=1);seal(p.strip(),h)
    write(X/"configs/render_jobs.json",jobs);local["configs/render_jobs.json"]=sha(X/"configs/render_jobs.json")
    write(X/"reports/fullframe_manifest.json",{"status":"PASS","at":now(),"rows":frames,"reference_type":"lossless decoded native RGB, exact frame frames//2; no patch shuffle, blur, crop, resize or filtering"})
    local["reports/fullframe_manifest.json"]=sha(X/"reports/fullframe_manifest.json")
    revision=subprocess.check_output(["git","-C",str(D/"repos/CodeVideoModel"),"rev-parse","HEAD"],text=True).strip()
    fr={"status":"PASS","at":now(),"method":METHOD,"planned_new":8,"old_arms_readonly":24,"cases":list(EXPECTED),"gpu_visible":"","excluded_cards":[6],"source_hashes":src,"local_hashes":local,"frames":frames,"job_equivalence":proof,"cvm_commit":revision,
        "style_reference_schedule":{"steps_1_5":["image","video"],"steps_6_20":["image"],"keep":5},"evaluation":"Exact P6.5 scripts, same local Qwen/CompBench/Hard adapter, valid receipts only; no old-arm reevaluation."}
    write(X/"reports/frozen_protocol.json",fr)
    verify_frozen();print("CPU_FREEZE_PASS",len(frames),len(src),len(local),flush=True)
if __name__=="__main__":main()
