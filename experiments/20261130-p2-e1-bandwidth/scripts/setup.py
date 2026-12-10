from common import *
from cvm import check_video
from PIL import Image,ImageFilter
import numpy as np, random, csv
P1=D/"experiments/20261130-p1-baseline"
p1=read(P1/"reports/p1_summary.json");p15=read(P1/"reports/p1_5_8step_vs_20step.json")
assert p1["status"]=="PASS" and p15["status"]=="PASS" and p15["decision"]["recommendation"]=="RETURN_20_STEP"
old={r["id"]:r for r in p1["runs"]};oldscore={r["job"]:r for r in p1["evaluation"]["score_rows"]}
oldinputs=read(P1/"configs/case_inputs.json");stats=read(P1/"reports/cvb_code_stats.json")
source_stats={r["case"]:r for r in stats["cases"]}
inputs={};reused=[];jobs=[]
def link(p,target):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert p.resolve()==Path(target).resolve(),(p,target)
    else:p.symlink_to(target)
def mkjob(exp,family,case,level=None,keep=5,style=False,param=None):
    if exp in ("A","A_style"):
        stem=f"{exp.lower()}__{family}__{case}__{level}"
        original=inputs[case]
        folder=X/"artifacts/proxies/A"/case/(level if level!="pure" else "L0")
        canonical=original["official_proxy"]["path"]
        ref=original["reference"]["path"]
        prompt=original["prompt"]["path"]
        proxy=folder/("h3_proxy.mp4" if family=="h3" and level in ("L0","pure") else "canonical.mp4" if level in ("L0","pure") else "proxy.mp4")
        render_receipt=None if level in ("L0","pure") else str(folder/"render.json")
        generation_ref=original["style_only"]["path"] if style else ref
    else:
        stem=f"{exp.lower()}__{family}__{case}"
        folder=X/"artifacts/proxies/B"/case
        proxy=folder/"proxy.mp4";canonical=str(proxy)
        ref=str(X/"artifacts/proxies/B/reference.png");generation_ref=ref
        prompt=str(X/"configs"/("b_spatial_prompt.txt" if exp=="B_spatial" else "b_temporal_prompt.txt"))
        render_receipt=str(folder/"render.json")
    j={"id":stem,"type":family,"experiment":exp,"case":case,"level":level,"keep":keep if family=="h3" else None,
       "seed":42,"steps":20 if family=="h3" else 4,"style_shuffle":style,"parameter":param,
       "proxy":str(proxy),"generation_reference":str(generation_ref),"prompt":str(prompt),"render_receipt":render_receipt,
       "eval_inputs":{"proxy":str(canonical),"reference":str(ref),"prompt":str(prompt)},
       "output":str(X/"artifacts/videos"/stem/"candidate.mp4")}
    return j
def reuse(j,oid):
    r=old[oid];assert r["status"]=="PASS"
    path=Path(r["worker"]["video"]["path"]);assert sha(path)==r["worker"]["video"]["sha256"]
    # Reuse immutable original outputs, no repeated generation or evaluation.
    link(Path(j["output"]),path)
    reused.append({**j,"status":"REUSED_PASS","reused_from":oid,"source_p1_receipt":str(P1/"reports/runs"/(oid+".json")),
                   "worker":r["worker"],"gpu_count":r["gpu_count"],"gpu_ids":r["gpu_ids"],"timing":r["timing"],
                   "peak_vram_mib_max_card":r["peak_vram_mib_max_card"],"peak_vram_mib_simultaneous_sum":r["peak_vram_mib_simultaneous_sum"],
                   "process_wall_seconds":r["process_wall_seconds"],"evaluation":oldscore[oid]})
def make_shuffle(case,ref):
    im=Image.open(ref).convert("RGB");w,h=im.size
    rng=np.random.default_rng(42);n=8;order=np.arange(n*n)
    while True:
        perm=rng.permutation(order)
        if np.all(perm!=order):break
    xs=[round(i*w/n) for i in range(n+1)];ys=[round(i*h/n) for i in range(n+1)]
    out=Image.new("RGB",(w,h))
    for dest,src in enumerate(perm):
        sy,sx=divmod(int(src),n);dy,dx=divmod(dest,n)
        tile=im.crop((xs[sx],ys[sy],xs[sx+1],ys[sy+1]))
        size=(xs[dx+1]-xs[dx],ys[dy+1]-ys[dy])
        if tile.size!=size:tile=tile.resize(size,Image.Resampling.BICUBIC)
        out.paste(tile,(xs[dx],ys[dy]))
    sigma=max(1,min(w,h)*.0125)
    out=out.filter(ImageFilter.GaussianBlur(radius=sigma))
    p=X/"artifacts/style_refs"/case/"style_only.png";p.parent.mkdir(parents=True,exist_ok=True);out.save(p)
    a=np.array(im).astype(np.float32);b=np.array(out).astype(np.float32)
    hd=[]
    for k in range(3):
        ha=np.histogram(a[:,:,k],bins=32,range=(0,256))[0]/(w*h)
        hb=np.histogram(b[:,:,k],bins=32,range=(0,256))[0]/(w*h)
        hd.append(float(.5*np.abs(ha-hb).sum()))
    rec={"path":str(p),"sha256":sha(p),"source_sha256":sha(ref),"width":w,"height":h,"grid":[n,n],"permutation_dest_to_source":perm.tolist(),
         "fixed_tiles":0,"seed":42,"gaussian_blur_radius_px":sigma,"mean_rgb_original":a.mean((0,1)).tolist(),
         "mean_rgb_shuffled":b.mean((0,1)).tolist(),"histogram_total_variation_rgb_32_bins":hd,
         "meaning":"large derangement plus blur removes global layout, not a proof of zero residual semantic leakage; evaluation Style still uses original canonical reference"}
    write(p.parent/"recipe.json",rec);return rec
for c in CASES:
    p=DATA/"Cases"/c;src=DATA/"Programs"/c
    # Verify frozen original source bytes from P1 all-case census.
    for z in source_stats[c]["files"]:assert sha(src/z["path"])==z["sha256"]
    raw=p/"code_video.mp4";ref=p/"reference.png";prompt=p/"prompt.txt";v=probe(raw)
    h3=Path(oldinputs[c]["h3_proxy"]["path"]) if c in oldinputs else raw
    check_video(h3)
    folder=X/"artifacts/proxies/A"/c/"L0";link(folder/"canonical.mp4",raw);link(folder/"h3_proxy.mp4",h3)
    inp={"case":c,"label":CASES[c],"official_proxy":v,"h3_proxy":probe(h3),
         "reference":{"path":str(ref),"sha256":sha(ref)},"prompt":{"path":str(prompt),"sha256":sha(prompt)},
         "source_stats":{k:source_stats[c][k] for k in ("source_files","total_lines","qwen_token_count")}}
    if c in oldinputs:inp["style_only"]=make_shuffle(c,ref)
    inputs[c]=inp
write(X/"configs/case_inputs.json",inputs)
# B prompts do not encode the swept numerical diameter or event length.
spatial="A fixed-camera, clean 3D visualization of one bright saturated magenta ball moving continuously from offscreen left to offscreen right across a plain light neutral-gray ground. Start with an empty view before the ball enters; the single round ball crosses the middle at constant speed and leaves the right edge. Keep its size and magenta color constant, with no other colored objects, no camera movement, no cuts, and no background changes. Make a clean matte photorealistic visualization with the simple floor style of the supplied reference."
temporal="A fixed-camera, clean 3D visualization of one bright saturated magenta ball moving continuously from offscreen left to offscreen right across a plain light neutral-gray ground. Start with an empty view before the ball enters. While passing near the middle, the same ball briefly changes to bright saturated cyan, then returns to magenta and continues to the right edge at the same speed. Keep one ball, one continuous trajectory, constant size, no other colored objects, no camera movement, no cuts, and no background changes. Make a clean matte photorealistic visualization with the simple floor style of the supplied reference."
(X/"configs/b_spatial_prompt.txt").write_text(spatial+"\n")
(X/"configs/b_temporal_prompt.txt").write_text(temporal+"\n")
# Start with new L0 and pure bounds, independent of degradation rendering.
for c in CASES:
    for level,keep in (("L0",5),("pure",0)):
        j=mkjob("A","h3",c,level,keep)
        if c in oldinputs:reuse(j,f"h3__{c}__keep{keep}")
        else:jobs.append(j)
# Mix other families so newly-ready jobs can be dispatched as proxies arrive.
for c in CASES:
    j=mkjob("A","edenlive",c,"L0")
    if c in oldinputs:reuse(j,f"edenlive__{c}")
    else:jobs.append(j)
for level in ("L1","L2","L3"):
    for c in CASES:
        jobs.append(mkjob("A","h3",c,level,5))
        jobs.append(mkjob("A","edenlive",c,level))
for c in list(oldinputs):
    for level in ("L0","L1","L3"):
        jobs.append(mkjob("A_style","h3",c,level,5,style=True))
for size in (16,32,64,96,160):
    for fam in ("h3","edenlive"):
        case=f"spatial_d{size:03d}"
        jobs.append(mkjob("B_spatial",fam,case,param={"diameter_px":size,"event_frames":0}))
for duration in (2,4,8,16):
    for fam in ("h3","edenlive"):
        case=f"temporal_f{duration:02d}"
        jobs.append(mkjob("B_temporal",fam,case,param={"diameter_px":160,"event_frames":duration,"event_start_frame":60}))
assert len(jobs)==54 and len(reused)==6
assert sum(j["type"]=="h3" for j in jobs)==31 and sum(j["type"]=="edenlive" for j in jobs)==23
assert len({j["id"] for j in jobs+reused})==60
for j in jobs:write(X/"configs/jobs"/(j["id"]+".json"),j)
write(X/"configs/jobs.json",jobs);write(X/"reports/reused.json",reused)
proto={"stage":"P2 E1","at":now(),"p1_summary_sha256":sha(P1/"reports/p1_summary.json"),"p15_summary_sha256":sha(P1/"reports/p1_5_8step_vs_20step.json"),
       "p1_eval_script_sha256":sha(P1/"scripts/eval_local.py"),"cases":list(CASES),"planned_new":54,"planned_reuse":6,
       "new_h3":31,"new_edenlive":23,"new_axes":216,"seed":42,
       "h3":{"steps":20,"keep":5,"pure_keep":0,"single_gpu":True,"shape":[960,544,124,24]},
       "eden":{"steps_per_chunk":4,"native_shape":[1280,704,121,24],"effective_proxy_fps":6,"cover_semantics":"first-frame reference"},
       "render":{"level0":"official original proxy for model/eval; rerender same source for geometry/time census",
                 "l1":"unlit solid semantic colors, no maps/PBR/shadows",
                 "l2":"L1 + frozen secondary hide mask; bbox<2.5% scene diagonal, projected salience<48px, protect independent motion/primary mesh per moving group; repeated static instanced micro detail handled per instance size",
                 "l3":"L2 retained mesh replaced by local AABB BoxGeometry at same transform; nonmesh decorative renderables omitted",
                 "note":"runtime changes reverted after draw; source/camera/pose invariance audit; geometry stats per frame and renderer draw stats; speedup measured within same CPU workload, not file/token bitrate."},
       "style_test":{"cases":list(oldinputs),"levels":["L0","L1","L3"],"reference_generation":"deranged 8x8 blurred patch-shuffle","evaluation_reference":"original canonical reference to keep scoring target fixed"},
       "synthetic":{"width":960,"height":544,"frames":124,"fps":24,"camera":"orthographic static","target":"saturated magenta sphere; spatial sizes 16/32/64/96/160 px, temporal at 160px switches cyan at source frame 60 for 2/4/8/16 frames",
                    "reference":"empty floor first frame shared, no swept size/duration leaked; prompts fixed within sweep",
                    "spatial_pass":"active target color presence >=0.8, projected position match rate >=0.7, median diameter ratio in [0.5,2.0]",
                    "temporal_pass":"event target cyan position matched; event frame recall>=0.5, precision>=0.5, interval IoU>=0.3; total target tracking>=0.7",
                    "threshold_definition":"minimum tested bin satisfying frozen objective rule, report nonmonotonicity and unresolved >largest-bin if none; no interpolation beyond tested bins"},
       "evaluation":{"model":"local Qwen3.8-27B","original_rubric":"same P1 payload/score weights/seed42/xhigh, nominal 2fps video loader + official stills",
                     "official_structure":"all A L1/2/3 and style-shuffle compared to same original L0 official proxy; B compared to its own synthetic canonical parameter proxy","prompt_anchored":"candidate+original prompt only","overall":"mean 3 official axes"},
       "source_repos":{r:subprocess.check_output(["git","-C",str(D/"repos"/r),"rev-parse","HEAD"],text=True).strip() for r in ("CodeVideoModel","EdenLive","MiniMax-H3")}}
write(X/"configs/protocol.json",proto)
print("P2 setup PASS",len(jobs),"new",len(reused),"reused",len(jobs)*4,"new axes",flush=True)

