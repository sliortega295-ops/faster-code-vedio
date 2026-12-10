"""Read-only CPU acquisition of frozen case sources, metric receipts and actual video frames."""
from pathlib import Path
import io,tarfile,json,hashlib,os,subprocess,sys
from PIL import Image
D=Path.home()/"BAM4D_WORKSPACE";E=D/"experiments"
P5=E/"20261201-p5-video-first-holdout";P65=E/"20261202-p6_5-qwen-ir-v3_1";P8=E/"20261204-p8-v32-main20";P9=E/"20261204-p9-cvm-medium12-cost"
TARGET=("tc_spatial_0032","tc_motion_0113","tc_count_0170","tc_count_0109")
METHOD=("pure","v2_qwen","v3","v3_style","v32_final","cvm_qwen_medium")
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def probe(p):
    q=json.loads(subprocess.check_output([str(D/"tools/bin/ffprobe"),"-v","error","-count_frames","-show_streams","-of","json",str(p)],timeout=90))
    v=next(x for x in q["streams"] if x["codec_type"]=="video")
    return {"path":str(p),"sha256":sha(p),"width":v["width"],"height":v["height"],"frames":int(v["nb_read_frames"]),"fps":v["avg_frame_rate"]}
def add(tf,n,data):
    q=tarfile.TarInfo(n);q.size=len(data);q.mtime=0;tf.addfile(q,io.BytesIO(data))
def addjson(tf,n,z):add(tf,n,(json.dumps(z,indent=2,ensure_ascii=False)+"\n").encode())
seen={}
def extract(tf,v,prefix,indices):
    assert Path(v["path"]).is_relative_to(E) and sha(v["path"])==v["sha256"]
    key=(v["sha256"],tuple(indices))
    if key in seen:
        return {"frame_prefix":seen[key],"indices":indices,"video_sha256":v["sha256"],"reused_identical_video":True}
    w,h=v["width"],v["height"];assert (w,h)==(960,544) and v["frames"]==124
    vf="select="+ "+".join(f"eq(n\\,{i})" for i in indices)
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-hwaccel","none","-threads","1","-filter_threads","1","-i",v["path"],"-an","-vf",vf,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=90)
    assert len(raw)==len(indices)*w*h*3
    for z,i in enumerate(indices):
        im=Image.frombytes("RGB",(w,h),raw[z*w*h*3:(z+1)*w*h*3]);b=io.BytesIO();im.save(b,format="PNG",compress_level=3);add(tf,prefix+f"/f{i:03d}.png",b.getvalue())
    seen[key]=prefix
    return {"frame_prefix":prefix,"indices":indices,"video_sha256":v["sha256"],"reused_identical_video":False}
def metric(root,jid,k,v):
    for p in (root/"reports"/k/(jid+".json"),P65/"reports"/k/(jid+".json")):
        if p.exists():
            z=read(p)
            if v and z.get("video_sha256")!=v["sha256"]:raise ValueError("score hash mismatch "+str(p))
            return {"path":str(p),"sha256":sha(p),"receipt":z}
    return None
def source_file(tf,p,n,hash_expected=None):
    p=Path(p);assert p.is_file() and p.is_relative_to(D)
    h=sha(p);assert hash_expected is None or h==hash_expected
    add(tf,n,p.read_bytes());return {"path":str(p),"sha256":h,"local":n}
def main():
    s=read(P9/"reports/p9_main_summary.json");scene={r["pilot"]:r for r in read(P8/"configs/scene_manifest.json")["rows"]}
    config=read(P8/"configs/p5_manifest.json")
    rows=[];tf=tarfile.open(fileobj=sys.stdout.buffer,mode="w|")
    for pid in TARGET:
        p=Path(scene[pid]["job"]["prompt_path"]);assert sha(p)==scene[pid]["job"]["prompt_sha256"]
        ccase={"pilot":pid,"prompt":p.read_text(),"prompt_path":str(p),"prompt_sha256":sha(p),"methods":{}}
        # These are frozen benchmark metadata, only used for interpreting scores.
        ccase["benchmark_manifest_entry"]=next((r for r in config.get("rows",[]) if r.get("id")==pid or r.get("pilot")==pid),None)
        ccase["rgb_qa"]=read(P8/"reports/proxy_receipts"/(pid+".json"))
        for r in s["rows"]:
            if r["pilot"]!=pid or r["method"] not in METHOD:continue
            method=r["method"];jid=r["id"];root=P5 if method in ("pure","v2_qwen") else P65 if method in ("v3","v3_style") else P8 if method=="v32_final" else P9
            rp=root/"reports/runs"/(jid+".json");run=read(rp);w=run.get("worker",{});v=w.get("video");cpath=w.get("coding_receipt",run.get("coding_receipt"));c=read(cpath) if cpath and Path(cpath).exists() else {}
            ar={"row":r,"run_path":str(rp),"run_sha256":sha(rp),"run_status":run["status"],"seed":w.get("seed"),"steps":w.get("steps"),"keep":w.get("keep"),"reference_policy":w.get("reference_policy"),"style_reference":w.get("style_reference"),"coding_path":cpath,"coding_status":c.get("status"),"coding_error":c.get("error"),"coding_attempts":c.get("attempts"),"selected_validation":c.get("selected_validation"),"final_ir":c.get("final_ir"),"proxy":w.get("proxy",c.get("proxy")),"video":v,"metrics":{k:metric(root,jid,k,v) for k in ("objective","objective_calibrated","evaluation","style_eval") if v},"source_files":[]}
            if c.get("final_ir"):
                q=c["final_ir"];ar["source_files"].append(source_file(tf,q["path"],f"artifacts/evidence/cases/{pid}/{method}/ir.json",q["sha256"]))
            if method=="cvm_qwen_medium" and c:
                ws=Path(c["workspace"]);assert ws.is_relative_to(P9/"artifacts/coding")
                for f in sorted((ws/"case").rglob("*")):
                    if f.is_file() and f.suffix in (".js",".mjs",".html",".css",".json") and f.stat().st_size<=1000000:
                        ar["source_files"].append(source_file(tf,f,f"artifacts/evidence/cases/{pid}/{method}/source/{f.relative_to(ws)}"))
                if run["status"]!="PASS" and (ws/"case/reconstruction.mp4").exists():
                    ar["unaccepted_candidate"]=probe(ws/"case/reconstruction.mp4")
                    ar["unaccepted_candidate_note"]="Last non-trusted full-render draft from failed coding; not delivered proxy, no H3 and no benchmark score."
            if ar["style_reference"]:
                ref=ar["style_reference"];ar["reference_evidence"]=source_file(tf,ref["path"],f"artifacts/evidence/cases/{pid}/{method}/style_reference.png",ref["sha256"])
            base=f"artifacts/frames/{pid}/{method}"
            inds=[0,15,31,46,62,77,92,108,123] if pid=="tc_motion_0113" else [0,31,62,92,123]
            # Add the exact detector sample frames for failure analysis of the final videos.
            # Only target case frames are extracted; no new rendering/evaluation.
            if ar["proxy"]:ar["proxy_frames"]=extract(tf,ar["proxy"],base+"/proxy",inds)
            if v:
                e=ar["metrics"].get("objective")
                sample=e["receipt"]["result"].get("sample_indices",[]) if e else []
                ar["video_frames"]=extract(tf,v,base+"/final",sorted(set(inds+list(map(int,sample)))))
            if ar.get("unaccepted_candidate"):ar["draft_frames"]=extract(tf,ar["unaccepted_candidate"],base+"/draft",inds)
            ccase["methods"][method]=ar
        rows.append(ccase)
        print("extracted "+pid,file=sys.stderr,flush=True)
    # Exact scoring and RGB adapter source, not new model code or outputs.
    for name in ("p6_objective_eval.py","objective_worker.py","p5_eval_common.py","calibrated_matching.py","rgb_view.js"):
        p=P8/"scripts"/name
        if p.exists():source_file(tf,p,"artifacts/evidence/scoring_source/"+name)
    addjson(tf,"artifacts/evidence/four_cases.json",{"scope":"read-only existing artifacts, native frames via CPU ffmpeg, no GPU or model calls","cases":rows})
    tf.close()
if __name__=="__main__":main()
