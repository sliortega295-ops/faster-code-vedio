from common import *
from mosaic import mosaic
import shutil
P5=D/"experiments/20261201-p5-video-first-holdout";P65=D/"experiments/20261202-p6_5-qwen-ir-v3_1";P8=D/"experiments/20261204-p8-v32-main20"
CASES=[("tc_spatial_0006",True,1),("tc_spatial_0018",True,2),("tc_count_0109",False,3),("tc_spatial_0103",False,4),("tc_motion_0007",False,5),("vg_sample_0085",False,7)]
ARMS=["x0_k4","x0_k6","x0_k8","fj_k6_j2","fj_k6_j3","fj_k8_j2","direct_8step_s12","direct_8step_s5"]
def evidence(p):
 assert Path(p).is_file(),p;return {"path":str(p),"sha256":sha(p)}
def read_evidence(p):return dict(evidence(p),record=read(p))
def passrun(p):
 r=read(p);assert r["status"]=="PASS";w=r["worker"];v=w["video"];assert sha(v["path"])==v["sha256"];check_shape(v)
 return r,w,v
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";out=X/"configs/p11_manifest.json";assert not out.exists()
 # Copy only safe frozen evaluator config/metadata; never endpoints.
 for nm,src in [("p5_manifest.json",P5),("pilot_20_manifest.json",P5),("evaluation_adapter.json",P5),("objective_weights.sha256",P5)]:
  shutil.copy2(src/"configs"/nm,X/"configs"/nm)
 pilots={r["id"]:r for r in read(P5/"configs/p5_manifest.json")["rows"]}
 pj={j["pilot"]:j for j in read(P5/"configs/render_jobs.json") if j["type"]=="pure"}
 sj={j["pilot"]:j for j in read(P65/"configs/render_jobs.json") if j.get("method")=="v3_style"}
 style_rows={r["pilot"]:r for r in read(P65/"reports/phase2_style_pairs.json")["rows"]}
 cases=[];evaljobs=[]
 def job(c,arm,stage):
  jid=f"p11__{arm}__{c['id']}"
  return dict(id=jid,pilot=c["id"],type="pure" if stage=="A" else "ref",method=arm,difficulty=c["difficulty"],benchmark=c["benchmark"],seed=42,steps=20 if stage=="B" else None,keep=5 if stage=="B" else 0,backbone="none" if stage=="A" else "qwen",stage=stage,prompt_path=c["prompt_path"],prompt_sha256=c["prompt_sha256"],output=str(X/"artifacts/videos"/c["id"]/(arm+".mp4")),receipt=str(X/"reports/runs"/(jid+".json")))
 for cid,passed,card in CASES:
  j=pj[cid];p=pilots[cid];r,w,v=passrun(Path(j["receipt"]));assert w["workflow"]=="native t2va blocks split by exact text_encoder" and j["seed"]==42 and j["steps"]==20
  assert sha(j["prompt_path"])==j["prompt_sha256"]==p["prompt_sha256"]
  assert len(w["scheduler"]["video_sigmas"])==21 and (w["scheduler"]["video_shift"],w["scheduler"]["audio_shift"])==(12,3)
  obj=P5/"reports/objective"/(j["id"]+".json");ev=P5/"reports/evaluation"/(j["id"]+".json");cal=P65/"reports/objective_calibrated"/(j["id"]+".json");st=P65/"reports/style_eval"/(j["id"]+".json")
  if p["difficulty"]=="Medium":
   z=read(obj);assert z["status"]=="PASS" and bool(z["result"]["strict_pass"])==passed and z["video_sha256"]==v["sha256"]
  else:assert style_rows[cid]["methods"]["pure"]["strict_pass"]==passed
  c=dict(id=cid,expected_pure_pass=passed,preferred_card=card,difficulty=p["difficulty"],benchmark=p["benchmark"],category=p.get("category"),prompt_path=j["prompt_path"],prompt_sha256=j["prompt_sha256"],prompt=Path(j["prompt_path"]).read_text(),pure={"receipt":evidence(j["receipt"]),"video":v,"service_seconds":w["service_seconds"],"phase_seconds":w["phase_seconds"],"scheduler":w["scheduler"],"gate":evidence(P5/"reports/gates"/(cid+".json")),"objective":evidence(obj) if obj.exists() else None,"calibrated":evidence(cal) if cal.exists() else None,"evaluation":evidence(ev),"style":evidence(st) if st.exists() else None},parity_case=cid==CASES[0][0])
  if not passed:
   sj0=sj[cid];rr,ww,bv=passrun(Path(sj0["receipt"]));co=read(sj0["coding_receipt"]);assert co["status"]=="PASS"
   pr=co["proxy"];rp=co["render_prompt"];sr=sj0["style_ref"];assert sha(pr["path"])==pr["sha256"] and sha(rp["path"])==rp["sha256"] and sha(sr["path"])==sr["sha256"]
   assert sj0["seed"]==42 and sj0["steps"]==20 and sj0["keep"]==5
   rb=mosaic(v,X/"artifacts/mosaic_qa"/cid/"reproduced.png");assert rb["sha256"]==sr["sha256"],(cid,rb["sha256"],sr["sha256"])
   old=style_rows[cid]["methods"]["v3_style"];assert old["id"]==sj0["id"] and old["video"]["sha256"]==bv["sha256"]
   c["full_mosaic"]=dict(arm=sj0["id"],receipt=evidence(sj0["receipt"]),coding_receipt=evidence(sj0["coding_receipt"]),proxy=pr,render_prompt=rp,image=sr,video=bv,service_seconds=ww["service_seconds"],scores=old,style_reproduction=rb)
  c["preview_jobs"]=[job(c,a,"A") for a in ARMS];evaljobs.extend(c["preview_jobs"])
  # If missing frozen style-only score on a pure PASS, score its old bytes once.
  if c["pure"]["style"] is None:
   f=job(c,"frozen20_style_only","frozen");f["type"]="pure";f["output"]=v["path"];f["receipt"]=j["receipt"];f["style_only"]=True;evaljobs.append(f)
  if not passed:c["downstream_jobs"]=[job(c,a,"B") for a in ("draft_fj_k6_j3","draft_direct8_selected")]
  else:c["downstream_jobs"]=[]
  evaljobs.extend(c["downstream_jobs"]);cases.append(c)
 assert len(cases)==6 and sum(not c["expected_pure_pass"] for c in cases)==4 and sum(c["difficulty"]=="Medium" for c in cases)==5
 # Render-job list is used by unchanged imported evaluator modules only.
 write(X/"configs/render_jobs.json",evaljobs)
 m=dict(stage="P11-Pilot",status="PRE_REGISTERED",created_at=now(),model=str(D/"models/MiniMax-H3-ref2va"),pure_workflow="native t2va transformer with exact P5 split text_encoder and CPU generator seed=42",ref_workflow="transformer_ref, official STYLE_REFERENCE, video keep5, same saved IR proxy",shape=[960,544,124,24],seed=42,arms=ARMS,parity_case=CASES[0][0],cases=cases,planned_preview=48,planned_downstream=8,parity_new_videos=2,
 fork_schedule={"2":[1,.5,0],"3":[1,.65,.25,0],"audio":"same fractions on original audio sigma_k; distinct audio grid"},
 x0_convention="zero additional NFE; use data-ward estimate from kth already computed forward at sigma[k-1], before Euler update; fork uses snapshot after k updates at sigma[k]",
 direct_rule="across four FAIL cases, select s12 only if native-sized-frame median Laplacian variance is higher than s5 on at least 3/4 AND mean log1p(Laplacian variance) across the four cases is higher; otherwise s5. Same selected arm for all four. Sharpness is proxy, not proof of quality. Selection recorded before any downstream generation.",
 old_baseline_policy="readonly reuse; only continuous+resumed 20-step parity video for tc_spatial_0006; no old mosaic generation or baseline regeneration",history_input_hashes={str(p):sha(p) for p in [P5/"configs/p5_manifest.json",P5/"configs/render_jobs.json",P65/"configs/render_jobs.json",P65/"reports/phase2_style_pairs.json",P65/"scripts/prepare_phase2.py",P5/"scripts/resident_h3.py",D/"repos/CodeVideoModel/cvm/video.py"]})
 write(out,m);print("P11 FROZEN",sha(out),[(c["id"],c["expected_pure_pass"],c["difficulty"]) for c in cases],flush=True)
if __name__=="__main__":main()
