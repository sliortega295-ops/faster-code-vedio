"""Freeze existing geometry, all evaluation inputs and active renderer weights.
No model is called; all historical paths are read only."""
from common import *
import shutil
P7=X.parent/"20261203-p7-small-renderer-pilot"
P16=X.parent/"20261207-p16-unseen-holdout-beat-cvm"
P17=X.parent/"20261208-p17-insight1-e4-medium-scale"
P18=X.parent/"20261208-p18-hard8-cvm-and-3seed-holdout"
ARMS=("A0_base","A1_pbr","A2_shadow2048","A3_tex_fg","A5_low_contrast")
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" and not (X/"configs/p19_manifest.json").exists()
 H={};C={};weights={}
 def pin(p,h=None):
  p=Path(p);d=sha(p);assert h is None or d==h,(p,d,h)
  H[str(p)]={"sha256":d,"bytes":p.stat().st_size};return d
 def rec(p,h=None):return {"path":str(p),"sha256":pin(p,h)}
 def cp(p,q,h=None):
  d=pin(p,h);q=Path(q);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);assert sha(q)==d;C[str(q.relative_to(X))]=d;return {"path":str(q),"sha256":d,"source":str(p)}
 def pin_record(v):
  if v and v.get("path") and v.get("sha256"):pin(v["path"],v["sha256"])
 def weight(p,h=None,expected_bytes=None):
  p=Path(p);z=p.stat();assert expected_bytes is None or z.st_size==expected_bytes,p
  d=sha(p);assert h is None or d==h,(p,d,h)
  print("MODEL_SHA",p.name,z.st_size,d[:12],flush=True)
  weights[str(p)]={"sha256":d,"bytes":z.st_size,"mtime_ns":z.st_mtime_ns,"matched_prior_expected_sha256":h is not None}
 f7=read(P7/"reports/p7_final_verification.json");d7=read(P7/"reports/local_sync.json");assert f7["status"]==d7["status"]=="PASS"
 for n in ("p7_final_verification.json","controller_done.json","source_provenance.json","depth_polarity.json","assets_fun.json","parameter_breakdown.json","local_sync.json"):pin(P7/"reports"/n)
 assert read(P7/"reports/depth_polarity.json")["status"]=="PASS"
 pin(P7/"reports/p7_summary.json",d7["summary_sha256"]);pin(P7/"reports/p7_report.md",d7["report_sha256"])
 ss={}
 for p,st in ((P16,"p16"),(P17,"p17"),(P18,"p18")):
  z=read(p/"reports/stage_done.json");assert z["status"]==z["cleanup"]==z["input_integrity"]=="PASS" and z["scientific_complete"]
  pin(p/"reports/stage_done.json");f=p/"reports"/(st+"_summary.json");pin(f,z["summary_sha256"]);ss[st]=read(f)
 # Exact source copies: archived P7 adapters, P16 runtime, P18 safe scheduler & frozen evaluators.
 for p in (X/"scripts").iterdir():
  if not p.is_file():continue
  for root in (P7,P16,P18):
   old=root/"scripts"/p.name
   if old.is_file() and sha(old)==sha(p):
    C[str(p.relative_to(X))]=pin(old,sha(p));break
 for n in ("p7_worker.py","p7_eden_worker.py","render_depth.py","depth_extension.js","bam4d.js","bam_runner.py","vlm_follow.py","evaluate_p3.py","p4_env.sh"):
  assert sha(X/"scripts"/n)==pin(P7/"scripts"/n)
 f=read(P16/"reports/v42_freeze_verification.json");p15=X.parent/"20261207-p15-v42-beat-cvm";fm=read(p15/"reports/v42_frozen_manifest.json");pin(p15/"reports/v42_frozen_manifest.json",f["p15_frozen_manifest_sha256"])
 assert sha(X/"scripts/bam4d_v42_runtime.js")==pin(P16/"scripts/bam4d_v42_runtime.js",fm["source_sha256"]["bam4d_v42_runtime.js"])
 v=X/"artifacts/vendor/three.module.js";C[str(v.relative_to(X))]=pin(P16/"artifacts/vendor/three.module.js",sha(v));assert sha(v)==pin(P7/"artifacts/vendor/three.module.js")
 for n in ("assets_fun.json",):C["reports/"+n]=pin(P7/"reports"/n,sha(X/"reports"/n))
 for n in ("evaluation_adapter.json","pilot_20_manifest.json"):C["configs/"+n]=pin(P7/"configs"/n,sha(X/"configs"/n))
 assert sha(X/"configs/pilot_20_manifest.json")==read(X/"configs/evaluation_adapter.json")["pilot_manifest_sha256"]
 C["configs/objective_weights.sha256"]=pin(P16/"configs/objective_weights.sha256",sha(X/"configs/objective_weights.sha256"))
 # Read-only source trees used directly through P19 symlinks. Only the CPU
 # overlay/inference implementation and exact config are reused, never write caches there.
 ven=P7/"artifacts/vendor/FunOfficial"
 for n in ("videox_fun","config/wan2.1"):
  for p in sorted((ven/n).rglob("*")):
   if p.is_file() and p.suffix in (".py",".json",".yaml",".yml"):pin(p)
 for n in ("env_overlay","fun_overlay"):
  for p in sorted((P7/"artifacts"/n).rglob("*")):
   if p.is_file() and p.suffix in (".py",".json",".yaml",".yml",".so"):pin(p)
 eden=D/"repos/EdenLive/edenlive"
 for p in sorted(eden.rglob("*")):
  if p.is_file() and p.suffix in (".py",".yaml",".yml",".json"):pin(p)
 config=eden/"configs/wan22_5b_720p_few_step.yaml"
 # Check P7's actual recorded checkpoint and upstream config.
 p7jobs=read(P7/"configs/render_jobs.json");ej=next(j for j in p7jobs if j["method"]=="edenlive")
 er=read(ej["receipt"]);assert er["status"]=="PASS"
 ew=er["worker"];assert sha(config)==ew["upstream_config_sha256"]
 assert ew["video"]["frames"]==121 and ew["video"]["width"]==1280 and ew["video"]["height"]==704
 pin(ej["receipt"]);pin(config)
 # Verify exact active checkpoint bytes against historical published hashes.
 af=read(X/"reports/assets_fun.json");assert af["parameters"]["tensor_elements"]==1564502336
 for z in af["files"]:weight(Path(af["model_path"])/z["path"],z.get("actual_sha256") or z.get("expected_sha256"),z["bytes"])
 ep=D/"reports/edenlive-hf-plan.json";plan=read(ep);pin(ep);assert plan["revision"]=="4efc2c4c33af7863f6048e36c2bceb2c30bfae97"
 for z in plan["files"]:
  if z["path"].startswith("dit-5b-bidir/"):continue
  weight(Path(plan["root"])/z["path"],z["sha256"],z["size"])
 for n in plan["small"]:
  if not n.startswith("dit-5b-bidir/"):weight(Path(plan["root"])/n)
 for line in (X/"configs/objective_weights.sha256").read_text().splitlines():
  if line.strip():h,n=line.split(maxsplit=1);weight(n.strip().lstrip("*"),h)
 # Exact holdout coding snapshots, source geometry and original prompt bytes.
 m16=P16/"configs/holdout12_manifest.json";pin(m16,read(P16/"reports/holdout12_sampling_receipt.json")["manifest_sha256"])
 pin(P16/"configs/logical_arms.json")
 old16={r["task"]:r for r in ss["p16"]["rows"]};lj={r["id"]:r for r in read(P16/"configs/logical_arms.json")}
 def case(r,cohort):
  pid=r["id"];d=X/"artifacts/inputs"/pid
  pp=cp(r["prompt_path"],d/"prompt.txt",r["prompt_sha256"]);ee=cp(r["entry_path"],d/"entry.json",r["entry_sha256"])
  return {"id":pid,"cohort":cohort,"category":r["category"],"difficulty":"Medium","benchmark":"T2V-CompBench","prompt":r["prompt"],"prompt_path":pp["path"],"prompt_sha256":pp["sha256"],"entry_path":ee["path"],"entry_sha256":ee["sha256"]}
 hold=[]
 for r in read(m16)["rows"]:
  c=case(r,"Holdout");pid=c["id"];l=lj[pid];c["coding"]={}
  for a in ("cvm","bam"):
   j=l[a];co=read(j["coding_receipt"]);pin(j["coding_receipt"]);v=co.get("proxy")
   assert co["status"]==old16[pid]["methods"][a]["coding_status"];pin_record(v);pin_record(co.get("final_ir"));pin_record(co.get("render_prompt"))
   cf={"status":co["status"],"receipt":rec(j["coding_receipt"]),"proxy":v,"new_coding":False}
   if co["status"]=="PASS":
    check_shape(v);assert v["sha256"]==old16[pid]["methods"][a]["proxy"]["sha256"]
    if a=="bam":cf["fitted_ir"]=co["final_ir"]
    else:
     w=Path(co["workspace"]);files={str(f.relative_to(w)):pin(f) for f in sorted((w/"case").rglob("*")) if f.is_file() and f.suffix in (".js",".mjs",".html",".css",".json",".glsl",".wgsl") and f.name!="camera_trajectory.json"}
     assert hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()==co["source_sha256"],pid
     pin(w/"case/camera_trajectory.json");pin(w/"case/reconstruction.mp4",v["sha256"]);pin(w/"settings.json");files["vendor/three.module.js"]=pin(w/"vendor/three.module.js")
     assert co["render_records"][-1]["trusted_final"] and co["render_records"][-1]["source_sha256"]==co["source_sha256"] and co["render_records"][-1]["status"]=="PASS"
     cf.update(workspace=str(w),scene_files=files,source_sha256=co["source_sha256"],camera_trajectory=rec(w/"case/camera_trajectory.json"))
   c["coding"][a]=cf
  for a in ("pure","cvm","bam"):
   z=old16[pid]["methods"][a];pin_record(z.get("video"));pin(l[a]["receipt"])
   if z.get("video"):
    for k in ("objective","objective_calibrated","evaluation","style_eval"):
     e=P16/"reports"/k/(l[a]["id"]+".json");assert read(e)["video_sha256"]==z["video"]["sha256"];pin(e)
  hold.append(c)
 assert len(hold)==12 and sum(x["coding"]["cvm"]["status"]=="PASS" for x in hold)==9 and all(x["coding"]["bam"]["status"]=="PASS" for x in hold)
 failed=[x["id"] for x in hold if x["coding"]["cvm"]["status"]!="PASS"];assert set(failed)=={"tc_count_0033","tc_count_0066","tc_count_0070"}
 # P17 CPU geometry/pose/ID validation and exactly 60 already-rendered
 # source videos. No new render-time changes or refit of any IR.
 m17=P17/"configs/p17_scenes_manifest.json";pin(m17);p17audit=P17/"reports/cpu_manipulation_audit.json";aud=read(p17audit);pin(p17audit)
 assert aud["status"]=="PASS" and aud["all_7_per_scene_pose_id_geometry_equal"] and aud["all_pixel_tests_pass"] and aud["verified_proxies"]==84
 j17={(z["pilot"],z["method"]):z for z in read(P17/"configs/render_jobs.json")};pin(P17/"configs/render_jobs.json")
 ec17=read(P17/"reports/p17_execution_contract.json");pin(P17/"reports/p17_execution_contract.json");ar17={x["id"]:x for x in aud["rows"]}
 old17={z["task"]:z for z in ss["p17"]["rows"]};ab=[];unique={x["id"]:x for x in hold}
 for r in read(m17)["rows"]:
  c=case(r,r["cohort"]);pid=c["id"];pin_record(r["fitted_ir"]);pin_record(r["render_prompt"])
  if pid in unique:assert c["prompt_sha256"]==unique[pid]["prompt_sha256"] and c["entry_sha256"]==unique[pid]["entry_sha256"]
  else:unique[pid]=c
  c["arms"]={}
  for a in ARMS:
   j=j17[pid,a];co=read(j["coding_receipt"]);z=old17[pid]["arms"][a];assert co["status"]=="PASS" and co["proxy"]["sha256"]==z["proxy"]["sha256"]
   assert j["expected_fitted_ir_sha256"]==r["fitted_ir"]["sha256"]==z["fitted_ir_sha256"]
   # P17 summary field is the original arm render receipt hash, not
   # the distinct adapter JSON hash. Verify both against their own frozen ledgers.
   arm_receipt=ar17[pid]["receipts"][a]
   assert arm_receipt["sha256"]==z["proxy_receipt_sha256"]==co["source_arm_receipt_sha256"] and arm_receipt["video_sha256"]==co["proxy"]["sha256"]
   pin(arm_receipt["path"],arm_receipt["sha256"])
   pin(j["coding_receipt"],ec17["proxy_receipts_sha256"][str(Path(j["coding_receipt"]).relative_to(P17))]);pin_record(co["proxy"]);pin_record(z["video"]);pin(j["receipt"]);pin_record(co["render_prompt"])
   c["arms"][a]={"proxy":co["proxy"],"receipt":rec(j["coding_receipt"]),"p17_cpu_seconds":z["cpu_seconds"],"cpu_ratio":z["cpu_ratio_vs_A0"],"fitted_ir_sha256":z["fitted_ir_sha256"]}
  ab.append(c)
 assert len(ab)==12 and len(unique)==18 and sum(len(x["arms"]) for x in ab)==60
 pm=read(P16/"configs/p5_manifest.json");pm["stage"]="P19";pm["rows"]=list(unique.values());pm["selection"]={"holdout":"P16 exact 12","ablation":"P17 exact 12 incl 6 shared Holdout","no_new_coding":True};write(X/"configs/p5_manifest.json",pm)
 pro=read(P7/"reports/parameter_breakdown.json")
 m={"stage":"P19","status":"FROZEN","at":now(),"seed":42,"holdout":hold,"ablation":ab,"arms":list(ARMS),"planned":{"wan":33,"eden_holdout":21,"eden_ablation":60,"total":114},"failed_cvm":failed,"pure_eden_policy":"not supported by fixed official RGB checkpoint: proxy-DINO and image conditioning mandatory; no fake blank control or different checkpoint","pure_wan_policy":"same Fun checkpoint and official None control/ref/clip path; no fallback unless actual smoke proves required","source_policy":"Fun P7 camera-space metric RGB24 inverse-linear percentile [2,85] depth, source geometry from frozen final scene; Eden official P7 raw RGB proxy plus first decoded frame; identical raw original prompt all arms; no mosaic or color legend","p16_summary":rec(P16/"reports/p16_summary.json"),"p17_summary":rec(P17/"reports/p17_summary.json"),"p7_source":rec(P7/"reports/source_provenance.json"),"p17_cpu_audit":rec(p17audit),"history_files":H,"source_copies_sha256":C,"model_files":weights,"model_parameters":{"H3":pro["H3_per_active_transformer"],"Wan":pro["fun"],"Eden":pro["EdenLive"]},"zero_new_coding":True}
 write(X/"configs/p19_manifest.json",m)
 write(X/"reports/p19_freeze_verification.json",{"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/p19_manifest.json"),"historical_files":len(H),"source_copies":len(C),"model_files":len(weights),"model_bytes":sum(z["bytes"] for z in weights.values()),"checkpoint_sha256_verified":True,"matched_prior_expected_weight_hashes":sum(z["matched_prior_expected_sha256"] for z in weights.values()),"holdout":12,"cvm_delivered":9,"bam_delivered":12,"p17_proxies":60,"p17_geometry_id_pose_verified":True,"zero_new_coding":True,"frozen_source_parameters":m["model_parameters"],"failed_cvm":failed})
 print("P19 FROZEN",len(H),"historical files",len(weights),"weight/config files",flush=True)
if __name__=="__main__":main()
