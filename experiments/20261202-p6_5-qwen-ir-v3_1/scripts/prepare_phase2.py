"""Gate-checked preparation. No H3 work is admitted until the frozen Phase 1 target is met."""
from common import *
import statistics
def records():
    m=read(X/"configs/p6_manifest.json");rows=[]
    for r in m["rows"]:
        for a in m["protocol"]["arms"]:
            p=X/"reports/coding"/f"p6__{a}__{r['id']}.json"
            if p.exists():rows.append(read(p))
    return m,rows
def initial_ok(r):
    if "initial_compile_ok" in r:return bool(r["initial_compile_ok"])
    return bool(r.get("attempts") and r["attempts"][0].get("compile_ok"))
def gate_report():
    m,all_r=records();need=read(X/"reports/phase1_done.json")
    assert need["status"]=="PASS" and len(all_r)==len(m["rows"])*len(m["protocol"]["arms"])
    r=[r for r in all_r if r["arm"]=="v3_best4"];assert len(r)==24
    g=[]
    for subset in ("all24","P5_20"):
        rs=r if subset=="all24" else [q for q in r if q["difficulty"] in ("Medium","Hard")]
        a=sum(initial_ok(x) for x in rs);b=sum(bool(x.get("accepted")) and x.get("status")=="PASS" for x in rs);n=len(rs)
        g.append({"subset":subset,"n":n,"initial_compiled":a,"accepted_and_delivered":b,"initial_rate":a/n,"accept_rate":b/n,"pass":a/n>=.8 and b/n>=.8})
    out={"status":"PASS" if all(x["pass"] for x in g) else "HELD","at":now(),"threshold":.8,"subsets":g};write(X/"reports/phase2_gate.json",out);return out
def style_ref(case):
    from PIL import Image,ImageFilter
    import io,random
    d=X/"artifacts/style_ref"/case["pilot"];d.mkdir(parents=True,exist_ok=True)
    source=case["pure_video"];assert sha(source["path"])==source["sha256"]
    rp=d/"style_receipt.json"
    if rp.exists():
        z=read(rp);assert sha(z["style_image"]["path"])==z["style_image"]["sha256"];return z
    f=source["frames"]//2
    data=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","1","-i",source["path"],"-an","-vf",f"select=eq(n\\,{f})","-frames:v","1","-f","image2pipe","-vcodec","png","-"])
    im=Image.open(io.BytesIO(data)).convert("RGB")
    # Small cells preserve local palette/texture but destroy long-range arrangement.
    # No target frame is used, and residual local semantic fragments are disclosed.
    positive=im.resize((720,408),Image.Resampling.LANCZOS);nx,ny=15,12;tw,th=48,34
    patches=[positive.crop((x*tw,y*th,(x+1)*tw,(y+1)*th)) for y in range(ny) for x in range(nx)]
    ids=list(range(nx*ny));rng=random.Random(42)
    while True:
        rng.shuffle(ids)
        if all(i!=v for i,v in enumerate(ids)):break
    style=Image.new("RGB",(720,408))
    for i,j in enumerate(ids):style.paste(patches[j],((i%nx)*tw,(i//nx)*th))
    style=style.filter(ImageFilter.GaussianBlur(2.5));out=d/"style_only.png";style.save(out)
    receipt={"status":"PASS","pure_video_sha256":source["sha256"],"source_frame":f,"grid":[nx,ny],"permutation_seed":42,"fixed_tiles":0,"blur_radius":2.5,
             "style_image":{"path":str(out),"sha256":sha(out)},"note":"Pure H3 output only; spatial layout destroyed by fixed patch permutation, no ground truth; local semantic fragments may remain"};write(rp,receipt);return receipt
def main():
    gate=gate_report()
    if gate["status"]!="PASS":print("Phase2 held",gate,flush=True);return 2
    m=read(X/"configs/p6_manifest.json");styles={r["pilot"]:r for r in m["style_cases"]};jobs=[]
    for r in m["rows"]:
        if r["source_stage"]!="P5":continue
        pid=r["id"];coding=X/"reports/coding"/f"p6__v3_best4__{pid}.json";c=read(coding)
        for variant in ("v3","v3_style") if pid in styles else ("v3",):
            jid=f"p6__{variant}__qwen__{pid}";out=X/"artifacts/videos"/jid/"candidate.mp4";rp=X/"reports/runs"/(jid+".json")
            j={"id":jid,"pilot":pid,"type":"ref","method":variant,"backbone":"qwen","difficulty":r["difficulty"],"benchmark":r["benchmark"],
               "prompt_path":r["prompt_path"],"prompt_sha256":r["prompt_sha256"],"seed":42,"steps":20,"keep":5,"coding_receipt":str(coding),"output":str(out),"receipt":str(rp)}
            if variant=="v3_style" and c["status"]=="PASS":
                z=style_ref(styles[pid]);j["style_ref"]=z["style_image"]
            if c["status"]!="PASS":write(rp,dict(id=jid,status="SKIP",reason="no executable v3 proxy"))
            jobs.append(j)
    write(X/"configs/render_jobs.json",jobs)
    # Calibrated measurement on every already delivered original-baseline Medium
    # video and every new P6 Medium video. Baseline originals remain untouched.
    ps=read(D/"experiments/20261201-p5-video-first-holdout/reports/p5_summary.json")
    cal=[]
    for r in ps["rows"]:
        if r["difficulty"]=="Medium" and r["method"] in ("pure","direct") and r["generation_status"]=="PASS":
            cal.append({"id":r["id"],"pilot":r["pilot"],"video":r["video"],"source":"P5"})
    for j in jobs:
        if j["difficulty"]=="Medium":cal.append({"id":j["id"],"pilot":j["pilot"],"run_receipt":j["receipt"],"source":"P6"})
    write(X/"configs/calibrated_jobs.json",cal)
    print("prepared",len(jobs),"H3 jobs",len(cal),"objective comparisons")
    return 0
if __name__=="__main__":raise SystemExit(main())
