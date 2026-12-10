"""CPU-only freeze of the exact P5/P8/P11 bytes and text-only cohort.
No official CVB proxy/reference/answer image is read for new Easy cases."""
from common import *
from mosaic import mosaic
import shutil,collections,re
P5=D/"experiments/20261201-p5-video-first-holdout";P8=D/"experiments/20261204-p8-v32-main20";P11=D/"experiments/20261206-p11-fork-jump-pilot"
ARMS=["x0_k8","fj_k8_j2","direct_8step_s12"]
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 if (X/"configs/p13_manifest.json").exists():raise RuntimeError("manifest already frozen; do not overwrite")
 files={}
 def h(p,expected=None):
  p=Path(p);assert p.is_file(),p
  if str(p) not in files:files[str(p)]={"sha256":sha(p),"bytes":p.stat().st_size}
  s=files[str(p)]["sha256"];assert expected is None or s==expected,(p,s,expected);return {"path":str(p),"sha256":s}
 def ev(p):v=h(p);return v|{"record":read(p)}
 def video(v):h(v["path"],v["sha256"]);check_shape(v);return v
 m5=read(P5/"configs/p5_manifest.json");h(P5/"configs/p5_manifest.json")
 p5jobs={j["pilot"]:j for j in read(P5/"configs/render_jobs.json") if j["type"]=="pure"};h(P5/"configs/render_jobs.json")
 m11=read(P11/"configs/p11_manifest.json");h(P11/"configs/p11_manifest.json");cases11={z["id"]:z for z in m11["cases"]}
 parity=read(P11/"reports/parity_acceptance.json");assert parity["status"]=="PASS" and parity["trajectory_exact"] and parity["raw_rgb_exact"];h(P11/"reports/parity_acceptance.json")
 for nm in ["fork_worker.py","resident_h3.py","mosaic.py","objective_worker.py","p6_objective_eval.py","p6_vlm_eval.py","vlm_follow.py","evaluate_p3.py","p5_eval_common.py","gpu_helpers.py","owned_process.py","env.sh"]:
  z=h(P11/"scripts"/nm);dest=X/"scripts"/("frozen_p11_fork_worker.py" if nm=="fork_worker.py" else nm)
  assert sha(dest)==z["sha256"],nm
 for p in [D/"repos/CodeVideoModel/cvm/video.py",D/"scripts/activate.sh",P5/"scripts/resident_h3.py",P8/"scripts/prepare_jobs.py",P8/"reports/frozen_protocol.json",P8/"configs/style_decision.json"]:h(p)
 assert read(P8/"configs/style_decision.json")["winner"]=="mosaic"
 for name in ("pilot_20_manifest.json","evaluation_adapter.json","objective_weights.sha256"):
  h(P5/"configs"/name);shutil.copy2(P5/"configs"/name,X/"configs"/name)
 # Official score inputs are isolated from online gate prompts.
 for r in m5["rows"]:
  h(r["prompt_path"],r["prompt_sha256"])
  if r.get("entry_path"):h(r["entry_path"],r["entry_sha256"])
 # Text-only whitelist eligibility: one static product / architectural scene / static room-layout camera shot.
 # Original source text is unedited. Product prompts mention supplied video timing;
 # this is not independently verifiable without the supplied video. Never feed it.
 # Exclude physical chains, time-freeze/stunt, reference-dependent navigation, weapons,
 # and P5 exact task IDs. This is new-to-P5, NOT a globally unseen CVB holdout.
 cvb=D/"datasets/CodeVideoBench/Cases";p5ids={r["id"] for r in m5["rows"]}
 eligible=[];selection=[]
 for p in sorted(cvb.glob("*/prompt.txt")):
  cid=p.parent.name;pid="cvb_"+cid;t=p.read_text();h(p)
  allowed=cid.startswith(("architectural_cinematics","product_cinematography","scene_world_editing_01"))
  reason="eligible text-described single product or scene-level camera/layout" if allowed else "outside simple camera/static single-product/room family; complex event/route, external reference or safety exclusion"
  if pid in p5ids:allowed=False;reason="already frozen P5 task"
  rank=hashlib.sha256(("p13-easy-42:"+cid).encode()).hexdigest()
  selection.append({"id":pid,"source":str(p),"sha256":files[str(p)]["sha256"],"eligible":allowed,"reason":reason,"rank":rank,"mentions_external_reference":bool(re.search(r"supplied|provided|reference image|shown in the reference",t,re.I))})
  if allowed:eligible.append((rank,p,pid))
 eligible.sort();assert len(eligible)==4,selection
 new=[]
 for rank,p,pid in eligible:
  dst=X/"configs/prompts"/(pid+".txt");dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
  new.append(dict(id=pid,difficulty="Easy",benchmark="CVB",category=p.parent.name.rsplit("_",1)[0],stratum="new_easy_text_camera_or_product",prompt=p.read_text(),prompt_path=str(dst),prompt_sha256=sha(dst),source_file=str(p),source_sha256=sha(p),selection_rank=rank,new_to_p5=True,prior_stage_exposure_possible=True))
 rows=list(m5["rows"])+new
 assert collections.Counter(r["difficulty"] for r in rows)=={"Easy":8,"Medium":12,"Hard":8}
 sd=read(P8/"reports/p8_main_summary.json");h(P8/"reports/p8_main_summary.json");p8scores={r["pilot"]:r for r in sd["rows"] if r.get("method")=="v32_final"}
 p8jobs={j["pilot"]:j for j in read(P8/"configs/render_jobs.json")};h(P8/"configs/render_jobs.json")
 cases=[];evaljobs=[]
 def job(r,arm,kind="pure"):
  jid=f"p13__{arm}__{r['id']}"
  return dict(id=jid,pilot=r["id"],method=arm,type=kind,backbone="none" if kind=="pure" else "qwen",difficulty=r["difficulty"],benchmark=r["benchmark"],category=r.get("category"),seed=42,steps=20 if arm in ("pure20","draft_mosaic") else None,keep=5 if kind=="ref" else 0,prompt_path=r["prompt_path"],prompt_sha256=r["prompt_sha256"],output=str(X/"artifacts/videos"/r["id"]/(arm+".mp4")),receipt=str(X/"reports/runs"/(jid+".json")))
 noisearm=read(P11/"reports/part_a"/(m11["parity_case"]+".json"));h(P11/"reports/part_a"/(m11["parity_case"]+".json"));noise=noisearm["initial_noise"];sched=noisearm["native_scheduler"]
 for row in rows:
  pid=row["id"];isnew=pid not in p5jobs;pj=job(row,"pure20")
  c=dict(id=pid,difficulty=row["difficulty"],benchmark=row["benchmark"],category=row.get("category"),prompt_path=row["prompt_path"],prompt_sha256=row["prompt_sha256"],prompt=Path(row["prompt_path"]).read_text(),new_easy=isnew,pure_job=pj,preview_jobs=[],downstream_job=None,parity_case=isnew and pid==new[0]["id"])
  assert sha(row["prompt_path"])==row["prompt_sha256"]
  if not isnew:
   j=p5jobs[pid];assert j["seed"]==42 and j["steps"]==20 and j["prompt_sha256"]==row["prompt_sha256"]
   rr=read(j["receipt"]);w=rr["worker"];assert rr["status"]=="PASS" and "native t2va" in w["workflow"];v=video(w["video"]);h(j["receipt"])
   assert w["scheduler"]["video_sigmas"]==sched["video"] and w["scheduler"]["audio_sigmas"]==sched["audio"]
   qs=P5/"reports"/("objective" if row["difficulty"]=="Medium" else "evaluation")/(j["id"]+".json")
   er=read(qs);assert er["status"]=="PASS" and er["video_sha256"]==v["sha256"];h(qs);z=er["result"]
   truth=z.get("strict_pass",z.get("pass"));assert type(truth) is bool,(pid,z.keys())
   pp=w["phase_seconds"];core=pp["native_generation_pipeline"]+pp["encode"]
   c["pure"]=dict(video=v,run_receipt=h(j["receipt"]),eval_receipt=h(qs),score=z["score"],strict_pass=truth,core_seconds=core,core_basis="frozen P5 native_pipeline (includes denoise+decode/setup) + encode; excludes shared movement/cold load",condition_seconds=pp.get("condition"),service_seconds=w["service_seconds"],scheduler=w["scheduler"])
   pj.update(output=v["path"],frozen=True)
   write(pj["receipt"],dict(id=pj["id"],pilot=pid,status="PASS",worker=w,reused_source=h(j["receipt"])))
  else:
   c["pure"]=None
  for arm in ARMS:
   j=job(row,arm);c["preview_jobs"].append(j);evaljobs.append(j)
   if pid in cases11:
    old=cases11[pid];assert old["prompt_sha256"]==row["prompt_sha256"] and old["pure"]["video"]["sha256"]==c["pure"]["video"]["sha256"]
    pa=read(P11/"reports/part_a"/(pid+".json"));h(P11/"reports/part_a"/(pid+".json"))
    assert pa["status"]=="PASS" and pa["initial_noise"]==noise and pa["native_scheduler"]==sched
    oldj=next(q for q in old["preview_jobs"] if q["method"]==arm);oldr=read(oldj["receipt"]);assert oldr["status"]=="PASS";w=oldr["worker"];v=video(w["video"]);assert w["seed"]==42 and w["nfe"]==(10 if arm.startswith("fj") else 8)
    h(oldj["receipt"]);snap=pa["snapshot_receipts"]["8"];h(snap["path"],snap["sha256"])
    j.update(output=v["path"],frozen=True)
    write(j["receipt"],dict(id=j["id"],pilot=pid,status="PASS",worker=w|{"core_seconds":w["denoise_s"]+w["decode_s"]+w["encode_validate_s"],"core_basis":"P11 synchronized denoise+decode+encode (cold move excluded; setup not recorded)","reused_p11":True},reused_source=h(oldj["receipt"])))
    if row["difficulty"]=="Medium":
     op=P11/"reports/objective"/(oldj["id"]+".json")
     if op.exists():
      orc=read(op)
      if orc["status"]=="PASS" and orc["video_sha256"]==v["sha256"]:
       h(op);write(X/"reports/objective"/(j["id"]+".json"),orc|{"job":j["id"],"reused_source":h(op)})
  evaljobs.append(pj)
  if row["difficulty"]=="Medium" or row["benchmark"]=="VGIF":
   j8=p8jobs[pid];assert j8["seed"]==42 and j8["steps"]==20 and j8["keep"]==5
   rr=read(j8["receipt"]);assert rr["status"]=="PASS";w=rr["worker"];v=video(w["video"]);h(j8["receipt"])
   co=read(j8["coding_receipt"]);assert co["status"]=="PASS";h(j8["coding_receipt"])
   for k in ("proxy","render_prompt"):h(co[k]["path"],co[k]["sha256"])
   sr=j8["style_ref"];h(sr["path"],sr["sha256"]);q=mosaic(c["pure"]["video"],X/"artifacts/mosaic_qa"/pid/"reference.png")
   assert q["sha256"]==sr["sha256"],(pid,"P8 exact mosaic reproduction failed",q,sr)
   score=p8scores[pid];assert score["video"]["sha256"]==v["sha256"] and score["generation_status"]=="PASS"
   evs={}
   for kind in ("evaluation","style_eval","objective","objective_calibrated"):
    p=P8/"reports"/kind/(j8["id"]+".json")
    if p.exists():
     e=read(p);assert e["status"]=="PASS" and e["video_sha256"]==v["sha256"],p;evs[kind]=h(p)
   d=job(row,"draft_mosaic","ref");c["downstream_job"]=d;evaljobs.append(d)
   c["full_mosaic"]=dict(job=j8["id"],video=v,proxy=co["proxy"],render_prompt=co["render_prompt"],style_ref=sr,receipt=h(j8["receipt"]),coding_receipt=h(j8["coding_receipt"]),scores=score,evaluation_receipts=evs,exact_mosaic_reproduction=q)
  cases.append(c)
 # P5/JOBS is read by frozen evaluators; append new rows but keep all existing fields.
 write(X/"configs/p5_manifest.json",m5|{"stage":"P13 frozen evaluation adapter","rows":rows})
 write(X/"configs/render_jobs.json",evaljobs)
 models={"h3":str(D/"models/MiniMax-H3-ref2va"),"qwen":str(D/"models/Qwen3.8-27B")}
 model_stats=[]
 for key,path in models.items():
  for p in sorted(Path(path).rglob("*")):
   if p.is_file():
    st=p.stat();model_stats.append({"path":str(p),"size":st.st_size,"mtime_ns":st.st_mtime_ns})
    if p.suffix in (".json",".py",".jinja") and st.st_size<30_000_000:h(p)
 z={"stage":"P13","status":"FROZEN","frozen_at":now(),"n_routing":28,"n_downstream":16,"shape":[W,H,N,FPS],"seed":42,"arms":ARMS,"model":models["h3"],"scheduler":sched,"expected_initial_noise":noise,"p11_parity":parity,"new_easy_selection":{"rule":"Exclude exact P5 IDs; deterministic text-only eligibility of architectural/product/scene_world_editing_01 families; rank SHA256(p13-easy-42:ID). Exclude complex events, violence/stunts, navigation requiring visual assets. Original prompts unchanged; two product prompts mention supplied timing which is not independently measurable; chair variant shares scene family; new-to-P5 only, not globally unseen.","candidates":selection,"selected":[r["id"] for r in new]},"cases":cases,"gate_protocol":{"route_prompt_blind":{"temperature":0,"thinking":False,"schema":{"route":"DIRECT_VIDEO|NEED_CODE","reason":"str"}},"online_gate":{"temperature":0,"thinking":False,"frames":[int(i*(FRAMES-1)/7) for i in range(8)],"schema":{"pass":"bool","score":"integer 0..4","confidence":"number 0..1","defect":"str"}},"adaptive":"R5 decision equals R3; a failed x0 gate takes 2 jumps solely for mosaic; never uses R4 verdict to change decision."},"model_file_stats":model_stats}
 assert sum(c["downstream_job"] is not None for c in cases)==16
 assert sum(j.get("frozen",False) for c in cases for j in c["preview_jobs"])==18
 # Freeze clean gate inputs without ground truth or benchmark rubric keys.
 gate=[{"case":c["id"],"prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"method":arm,"receipt":j["receipt"] if j else None} for c in cases for arm,j in [("prompt_blind",None),("pure20",c["pure_job"]),*[(j["method"],j) for j in c["preview_jobs"]]]]
 write(X/"configs/gate_inputs.json",gate);write(X/"configs/read_only_sha256.json",files);write(X/"configs/p13_manifest.json",z)
 print("FROZEN",len(cases),"new Easy",[r["id"] for r in new],"reused previews",18,"read-only files",len(files),flush=True)
 # Distribute incomplete native cases across six resident batches, longest (new baseline) first.
 fresh=[c for c in cases if any(not j.get("frozen") for j in c["preview_jobs"])]
 fresh.sort(key=lambda c:(not c["new_easy"],c["id"]));chunks=[[] for _ in range(6)]
 for i,c in enumerate(fresh):chunks[i%6].append(c["id"])
 tasks=[]
 for i,ch in enumerate(chunks):
  if not ch:continue
  gp=X/"configs/native_groups"/f"group_{i}.json";write(gp,ch)
  tasks.append(dict(id=f"native_{i}",preferred_card=ALLOWED[i],command=[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/p13_native_worker.py"),"--group",str(gp),"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports/native_groups"/f"group_{i}.json")))
 write(X/"configs/part_a_tasks.json",tasks)
if __name__=="__main__":main()
