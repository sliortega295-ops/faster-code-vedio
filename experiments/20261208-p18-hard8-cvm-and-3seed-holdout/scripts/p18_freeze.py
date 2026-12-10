"""Freeze Hard baseline and Holdout downstream-only cohorts before model calls."""
from common import *
import shutil,ast,sys
P15=X.parent/"20261207-p15-v42-beat-cvm";P16=X.parent/"20261207-p16-unseen-holdout-beat-cvm";P9=X.parent/"20261204-p9-cvm-medium12-cost"
HARD=("vg_sample_0141","vg_sample_0167","vg_sample_0161","vg_sample_0085","phy_004","phy_026","phy_133","phy_008")
SEEDS=(42,1024,2027)
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 assert not (X/"configs/p18_manifest.json").exists()
 H={};C={};p9={}
 def pin(p,h=None):
  p=Path(p);d=sha(p);assert h is None or d==h,(p,d,h)
  H[str(p)]={"sha256":d,"bytes":p.stat().st_size};return d
 def cp(p,q,h=None):
  d=pin(p,h);q=Path(q);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);assert sha(q)==d;C[str(q.relative_to(X))]=d
  return {"path":str(q),"sha256":d,"source":str(p)}
 def rec(p,h=None):return {"path":str(p),"sha256":pin(p,h)}
 def pin_record(v):
  if not isinstance(v,dict):return
  if v.get("path") and v.get("sha256"):pin(v["path"],v["sha256"])
 # Audit both sealed result snapshots and their exact inputs.
 ds={}
 for p,st in ((P15,"p15"),(P16,"p16")):
  d=read(p/"reports/stage_done.json");assert d["status"]==d["cleanup"]==d["input_integrity"]=="PASS" and d["scientific_complete"]
  pin(p/"reports/stage_done.json");sp=p/"reports"/(st+"_summary.json");pin(sp,d["summary_sha256"]);ds[p]=read(sp)
 fm=P15/"reports/v42_frozen_manifest.json";f=read(fm);f16=read(P16/"reports/v42_freeze_verification.json")
 assert f["status"]==f16["status"]=="PASS" and f["version"]=="v4.2";pin(fm,f16["p15_frozen_manifest_sha256"]);pin(P16/"reports/v42_freeze_verification.json")
 for n,h in f["source_sha256"].items():pin(P15/"scripts"/n,h);pin(P16/"scripts"/n,h);pin(P15/"configs/versions/v4.2-final/scripts"/n,h)
 for n,v in f16["p9_sources"].items():
  h=v["sha256"];pin(P9/"scripts"/n,h);pin(P16/"cvm_p9"/n,h)
  p9[n]=cp(P9/"scripts"/n,X/"cvm_p9"/n,h)
 assert len(p9)==36
 for p,h in f16["p9_upstream_source_hashes_verified"].items():pin(p,h)
 pin(P9/"configs/source_provenance.json",f16["p9_original_provenance_sha256"])
 for n in ("restricted_exec.py","cvm_render_guard.py"):
  q=X/"scripts"/n;q.symlink_to(Path("../cvm_p9")/n);assert sha(q)==p9[n]["sha256"];C[str(q.relative_to(X))]=p9[n]["sha256"]
 for n in ("p3_env.sh","p4_env.sh"):assert sha(X/"scripts"/n)==p9[n]["sha256"]
 for q in sorted((X/"scripts").iterdir()):
  z=P16/"scripts"/q.name
  if q.is_file() and z.is_file():C[str(q.relative_to(X))]=pin(z,sha(q))
 for n in ("pilot_20_manifest.json","evaluation_adapter.json"):
  q=X/"configs"/n;C[str(q.relative_to(X))]=pin(P15/"configs"/n,sha(q))
 assert sha(X/"configs/pilot_20_manifest.json")==read(X/"configs/evaluation_adapter.json")["pilot_manifest_sha256"]
 for n in ("objective_weights.sha256","native_protocol.json"):
  q=X/"configs"/n;C[str(q.relative_to(X))]=pin(P16/"configs"/n,sha(q))
 parity=read(P16/"reports/k8_parity.json");assert parity["status"]=="PASS" and parity["latent_video_equal"] and parity["latent_audio_equal"] and parity["raw_rgb_equal"]
 pin(P16/"reports/k8_parity.json");pin(P16/"scripts/p16_native_worker.py");pin(P16/"configs/p16_mosaic_manifest.json");pin(P16/"configs/logical_arms.json");pin(P16/"reports/holdout12_sampling_receipt.json")
 # Native uninterrupted P16 parity was already demonstrated. Exact software
 # implementing native loop and flow updates is SHA pinned now.
 dd=D/"envs/cvm/lib/python3.10/site-packages/diffusers"
 native_src=[dd/"modular_pipelines/minimax_h3"/n for n in ("denoise.py","before_denoise.py","modular_pipeline.py")]+[dd/"schedulers/scheduling_minimax_h3.py",D/"repos/CodeVideoModel/cvm/video.py"]
 for n in native_src:pin(n)
 p15m=P15/"configs/p15_manifest.json";pin(p15m,f["manifest_sha256"]);p16m=P16/"configs/holdout12_manifest.json";pin(p16m,read(P16/"reports/holdout12_sampling_receipt.json")["manifest_sha256"])
 d15={r["id"]:r for r in read(p15m)["cases"]};d16=read(p16m)["rows"];s15={r["task"]:r for r in ds[P15]["rows"]};s16={r["task"]:r for r in ds[P16]["rows"]}
 j15=read(P15/"configs/render_jobs.json");pin(P15/"configs/render_jobs.json")
 old16={r["id"]:r for r in read(P16/"configs/logical_arms.json")};legacy={r["id"]:r for r in read(X/"configs/pilot_20_manifest.json")["rows"]}
 assert {r["id"] for r in d16}==set(s16) and len(d16)==12
 assert {k for k,r in d15.items() if r["difficulty"]=="Hard"}==set(HARD)
 assert set(read(X/"configs/evaluation_adapter.json")["phygen_explicit"])==set(HARD[4:])
 def copy_case(r,cohort):
  pid=r["id"];base=X/"artifacts/inputs"/pid
  p=cp(r["prompt_path"],base/"prompt.txt",r["prompt_sha256"])
  assert Path(p["path"]).read_text().strip()==r["prompt"].strip()
  hh=r.get("entry_sha256",legacy.get(pid,{}).get("entry_sha256"))
  e=cp(r["entry_path"],base/"entry.json",hh)
  return {"id":pid,"cohort":cohort,"difficulty":r["difficulty"],"benchmark":r["benchmark"],"category":r["category"],"prompt":r["prompt"],"prompt_path":p["path"],"prompt_sha256":p["sha256"],"entry_path":e["path"],"entry_sha256":e["sha256"]}
 def pin_run(j,p):
  rp=Path(j["receipt"]);pin(rp);z=read(rp)
  if z["status"]=="PASS":
   v=z["worker"]["video"];pin_record(v)
   for k in ("objective","objective_calibrated","evaluation","style_eval"):
    q=p/"reports"/k/(j["id"]+".json")
    if q.exists():
     e=read(q);assert e["status"]=="PASS" and e["video_sha256"]==v["sha256"];pin(q)
  return z
 hard=[]
 for pid in HARD:
  c=d15[pid];r=copy_case(c,"Hard");j=next(x for x in j15 if x["pilot"]==pid and x["method"]=="v42_full");assert j["seed"]==42 and j["keep"]==5 and j["steps"]==20
  v=s15[pid]["methods"]["full"];w=pin_run(j,P15);assert w["status"]=="PASS" and j["style_ref"]["sha256"]==v["mosaic_sha256"]==w["worker"]["style_reference"]["sha256"]
  r["style_ref"]=cp(j["style_ref"]["path"],X/"artifacts/inputs"/pid/"full20_mosaic_42.png",j["style_ref"]["sha256"])
  r["historical_full_job"]=rec(j["receipt"]);r["frozen_hard_evaluation_entry"]=rec(legacy[pid]["entry_path"],legacy[pid]["entry_sha256"])
  # All original (true Hard) baselines sealed; no coding model sees eval entry.
  for k in ("pure","full","integrated"):
   x=s15[pid]["methods"][k];assert x["generation_status"]=="PASS";pin_record(x["video"])
  for j0 in j15:
   if j0["pilot"]==pid and Path(j0["receipt"]).exists():pin_run(j0,P15)
  for b in c.get("baselines",{}).values():
   if isinstance(b,dict):
    for n in ("video","run"):pin_record(b.get(n))
    for z in b.get("evaluation_receipts",{}).values():pin_record(z)
  r["legacy_p9_admission_difficulty"]="Medium";r["actual_difficulty"]="Hard"
  hard.append(r)
 hold=[]
 for c in d16:
  pid=c["id"];r=copy_case(c,"Holdout");r["stratum"]=c["stratum"];l=old16[pid];m=s16[pid]["methods"]
  for k in ("pure","cvm","bam"):
   z=pin_run(l[k],P16);assert z["status"]==m[k]["generation_status"];pin_record(m[k].get("video"))
  assert m["pure"]["generation_status"]==m["bam"]["generation_status"]=="PASS"
  pin_record(l["pure_reference"]);assert l["pure_reference"]["sha256"]==l["bam"]["style_ref"]["sha256"]==l["cvm"]["style_ref"]["sha256"]
  r["seed42_reference"]=rec(l["pure_reference"]["path"],l["pure_reference"]["sha256"])
  r["seed42_pure_run"]=rec(l["pure"]["receipt"])
  r["frozen_coding"]={}
  for k in ("cvm","bam"):
   p=l[k]["coding_receipt"];z=read(p);pin(p);assert z["status"]==m[k]["coding_status"]
   if k=="cvm":pin(z["original_coding_receipt"],z["original_coding_receipt_sha256"])
   assert z["render_prompt"]["sha256"]==pin(z["render_prompt"]["path"])
   proxy=None
   if z["status"]=="PASS":
    proxy=z["proxy"];pin_record(proxy);assert proxy==m[k]["proxy"]
    if k=="bam":pin_record(z["final_ir"]);assert z["final_ir"]==m[k]["fitted_ir"]
   r["frozen_coding"][k]={"status":z["status"],"receipt":rec(p),"proxy":proxy,"render_prompt":z["render_prompt"],"seed42_run":rec(l[k]["receipt"]),"coding_seed":42}
  hold.append(r)
 assert sum(c["frozen_coding"]["cvm"]["status"]=="PASS" for c in hold)==9
 assert sum(c["frozen_coding"]["bam"]["status"]=="PASS" for c in hold)==12
 failed=[c["id"] for c in hold if c["frozen_coding"]["cvm"]["status"]=="FAIL"];assert set(failed)=={"tc_count_0033","tc_count_0070","tc_count_0066"}
 # Pin all actual 32 seed42 baselines for the master table, not just the
 # current generated set, including previous missing deliveries.
 for p,s in ds.items():
  for r in s["rows"]:
   for k,z in r["methods"].items():
    if k in ("pure","cvm","full","bam","integrated","route_draft") and isinstance(z,dict):
     pin_record(z.get("video"));cp0=z.get("coding_receipt");rr=z.get("receipt")
     if cp0 and Path(cp0).is_file():pin(cp0)
     if rr and Path(rr).is_file():pin(rr)
 modelstats=read(p15m)["model_stats"]
 for z in modelstats:assert Path(z["path"]).stat().st_size==z["size"] and Path(z["path"]).stat().st_mtime_ns==z["mtime_ns"]
 for line in (X/"configs/objective_weights.sha256").read_text().splitlines():
  if line.strip():h,n=line.split(maxsplit=1);pin(n.strip().lstrip("*"),h)
 # The exact P9 harness accepts the literal "Medium" in get_job; it
 # otherwise never reads difficulty. Preserve code and real task labels.
 src=(X/"cvm_p9/cvm_coding.py").read_text();tree=ast.parse(src)
 sites=[n for n in ast.walk(tree) if isinstance(n,ast.Subscript) and isinstance(n.slice,ast.Constant) and n.slice.value=="difficulty"]
 assert len(sites)==1
 m={"stage":"P18","status":"FROZEN","at":now(),"hard":hard,"holdout":hold,"seeds":list(SEEDS),"new_seeds":[1024,2027],"seed42_reused":True,"fixed_seed_coding":42,"new_coding_hard_only":8,"holdout_new_coding":0,"planned_holdout_new_videos":66,"planned_hard_max_videos":8,"frozen_failed_cvm_ids":failed,"history_files":H,"source_copies_sha256":C,"model_stats":modelstats,"p9_sources":p9,"hard_harness_admission_note":"Exact P9 get_job contains the only difficulty check, requires literal Medium. Internal coding dispatch carries compatibility tag Medium and separate actual_difficulty Hard, real prompt unchanged and metadata never sent to model. True difficulty Hard in scientific manifest and evaluation jobs; no prior coding/evaluation source edited.","native_parity_source":rec(P16/"reports/k8_parity.json"),"primary_master_seed":42,"P15_summary":rec(P15/"reports/p15_summary.json"),"P16_summary":rec(P16/"reports/p16_summary.json")}
 write(X/"configs/p18_manifest.json",m)
 pm=read(P16/"configs/p5_manifest.json");pm["stage"]="P18";pm["rows"]=hard+hold;pm["selection"]={"hard":"fixed Dev8","holdout":"frozen P16 manifest","new_coding":"Hard only"};write(X/"configs/p5_manifest.json",pm)
 write(X/"reports/p18_freeze_verification.json",{"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/p18_manifest.json"),"p9_sources":p9,"p9_source_count":36,"byte_identical_p9_and_p16":True,"history_files":len(H),"source_copies":len(C),"hard_ids":list(HARD),"holdout_ids":[r["id"] for r in hold],"holdout_cvm_delivered":9,"holdout_bam_delivered":12,"holdout_failed_cvm":failed,"no_new_model_calls":True,"no_history_modification":True,"hard_admission_compatibility":m["hard_harness_admission_note"],"seed42_parity_verified":True})
 print("P18 FROZEN 36 exact P9 sources, 8 Hard, 12 Holdout, 21 reused delivered proxies; historical files",len(H),flush=True)
if __name__=="__main__":main()
