"""P17 samples from frozen manifests only; scores are read only after IDs fixed."""
from common import *
import random,shutil
P15=X.parent/"20261207-p15-v42-beat-cvm"
P16=X.parent/"20261207-p16-unseen-holdout-beat-cvm"
P10=X.parent/"20261206-p10-bandwidth-science"
CATS=("spatial_relationships","motion_binding","generative_numeracy")
ARMS=(
 ("A0_base",5,False,False,False,False,False),
 ("A1_pbr",5,True,False,False,False,False),
 ("A2_shadow2048",5,False,True,False,False,False),
 ("A3_tex_fg",5,False,False,True,False,False),
 ("A4_tex_full",5,False,False,True,True,False),
 ("A5_low_contrast",5,False,False,False,False,True),
 ("A6_heavy_keep20",20,True,True,True,False,False),
)
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 out=X/"configs/p17_scenes_manifest.json";assert not out.exists()
 H={};C={}
 def pin(p,expected=None):
  p=Path(p);h=sha(p);assert expected is None or h==expected,(p,h,expected)
  H[str(p)]={"sha256":h,"bytes":p.stat().st_size};return h
 def cp(p,q,expected=None):
  h=pin(p,expected);q=Path(q);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);assert sha(q)==h
  C[str(q.relative_to(X))]=h;return {"path":str(q),"sha256":h,"original_path":str(p)}
 p15m=P15/"configs/p15_manifest.json";p16m=P16/"configs/holdout12_manifest.json"
 f15=read(P15/"reports/v42_frozen_manifest.json");f16=read(P16/"reports/v42_freeze_verification.json")
 assert f15["status"]==f16["status"]=="PASS"
 pin(P15/"reports/v42_frozen_manifest.json",f16["p15_frozen_manifest_sha256"]);pin(P16/"reports/v42_freeze_verification.json")
 pin(p15m,f15["manifest_sha256"]);pin(p16m,read(P16/"reports/holdout12_sampling_receipt.json")["manifest_sha256"])
 by={"Dev":(P15,[r for r in read(p15m)["cases"] if r["difficulty"]=="Medium"]),"Holdout":(P16,read(p16m)["rows"])}
 assert all(len(v[1])==12 for v in by.values())
 assert not ({r["id"] for r in by["Dev"][1]}&{r["id"] for r in by["Holdout"][1]})
 rng=random.Random(20261208);selection=[];buckets=[]
 for cohort,(p,rr) in by.items():
  for cat in CATS:
   pool=sorted([r for r in rr if r["category"]==cat],key=lambda r:r["id"])
   assert len(pool)==4
   original=[r["id"] for r in pool];rng.shuffle(pool)
   selection.extend((cohort,p,r) for r in pool[:2]);buckets.append({"cohort":cohort,"category":cat,"sorted_ids":original,"shuffled_ids":[r["id"] for r in pool],"selected_ids":[r["id"] for r in pool[:2]]})
 contract={"status":"FROZEN","at":now(),"seed":20261208,"rule":"one Python random.Random(20261208) stream; sorted ID buckets in Dev then Holdout, Spatial/Motion/Count order; shuffle each bucket and take first 2; no score, proxy quality, or rendering outcome used","buckets":buckets,"no_replacements":True,"score_files_not_read_for_sampling":True}
 write(X/"configs/p17_sampling_contract.json",contract)
 # Only after cohort IDs have been written do we read historical summaries, for artifact verification.
 summaries={};jobs={};done={}
 for p,stage in ((P15,"p15"),(P16,"p16")):
  d=p/"reports/stage_done.json";z=read(d);assert z["status"]=="PASS" and z["cleanup"]=="PASS" and z["input_integrity"]=="PASS"
  pin(d);sp=p/"reports"/(stage+"_summary.json");pin(sp,z["summary_sha256"]);summaries[p]={r["task"]:r for r in read(sp)["rows"]}
  jp=p/"configs/render_jobs.json";pin(jp);jobs[p]=read(jp);done[p]=z
 # Exact frozen compiler/renderer source and vendor: verify both originals.
 for n,h in f15["source_sha256"].items():
  pin(P15/"scripts"/n,h);pin(P16/"scripts"/n,h)
 vendor=P15/"artifacts/vendor/three.module.js";pin(vendor,f15["selected_sha256"][str(vendor)])
 assert sha(X/"scripts/bam4d_v42_runtime.js")==f15["source_sha256"]["bam4d_v42_runtime.js"]
 assert sha(X/"artifacts/vendor/three.module.js")==sha(vendor)
 for q in sorted((X/"scripts").glob("*")):
  o=P16/"scripts"/q.name
  if o.is_file():C[str(q.relative_to(X))]=pin(o,sha(q))
 for n in ("pilot_20_manifest.json","evaluation_adapter.json","objective_weights.sha256"):
  q=X/"configs"/n;C[str(q.relative_to(X))]=pin(P16/"configs"/n,sha(q))
 assert sha(X/"configs/pilot_20_manifest.json")==read(X/"configs/evaluation_adapter.json")["pilot_manifest_sha256"]
 C["artifacts/vendor/three.module.js"]=pin(P16/"artifacts/vendor/three.module.js",sha(vendor))
 rows=[]
 for cohort,p,r in selection:
  pid=r["id"];q=summaries[p][pid]["methods"]["full" if cohort=="Dev" else "bam"]
  assert q["coding_status"]==q["generation_status"]=="PASS"
  j=next(j for j in jobs[p] if j["pilot"]==pid and j["method"]==("v42_full" if cohort=="Dev" else "bam_full"))
  assert j["seed"]==42 and j["steps"]==20 and j["keep"]==5
  rec=Path(j["coding_receipt"]);c=read(rec);assert c["status"]=="PASS" and c["final_ir"]==q["fitted_ir"]
  pin(rec,f15["selected_sha256"].get(str(rec)) if cohort=="Dev" else None)
  pin(j["receipt"]);w=read(j["receipt"]);assert w["status"]=="PASS" and w["worker"]["style_reference"]["sha256"]==j["style_ref"]["sha256"]
  assert j["style_ref"]["sha256"]==q.get("mosaic_sha256",q.get("reference_sha256"))
  if cohort=="Dev":
   for n in ("final_ir","render_prompt","proxy"):
    assert f15["selected_sha256"][c[n]["path"]]==c[n]["sha256"]
  d=X/"artifacts/inputs"/pid
  ir=cp(c["final_ir"]["path"],d/"fitted_ir.json",c["final_ir"]["sha256"])
  rp=cp(c["render_prompt"]["path"],d/"render_prompt.txt",c["render_prompt"]["sha256"])
  pp=cp(r["prompt_path"],d/"prompt.txt",r["prompt_sha256"])
  ee=cp(r["entry_path"],d/"entry.json",r.get("entry_sha256"))
  ss=cp(j["style_ref"]["path"],d/"full20_mosaic.png",j["style_ref"]["sha256"])
  pin(c["proxy"]["path"],c["proxy"]["sha256"])
  e=read(ee["path"]);assert r["benchmark"]=="T2V-CompBench" and r["difficulty"]=="Medium"
  if r["category"]=="spatial_relationships":assert e.get("object_1") and e.get("object_2") and e["spatial"] in ("left","right","above","below")
  elif r["category"]=="motion_binding":assert e.get("object_1") and e.get("d_1")
  else:assert e.get("objects") and e.get("numbers")
  assert Path(rp["path"]).read_text().startswith(Path(pp["path"]).read_text().strip())
  rr={"id":pid,"cohort":cohort,"category":r["category"],"difficulty":"Medium","benchmark":"T2V-CompBench","prompt":r["prompt"],"prompt_path":pp["path"],"prompt_sha256":pp["sha256"],"entry_path":ee["path"],"entry_sha256":ee["sha256"],"fitted_ir":ir,"render_prompt":rp,"style_ref":ss,"source_coding_receipt":{"path":str(rec),"sha256":sha(rec)},"historical_proxy":c["proxy"],"historical_generation_receipt":{"path":j["receipt"],"sha256":sha(j["receipt"])},"parseability_verified":True}
  rows.append(rr)
 assert len(rows)==len({r["id"] for r in rows})==12
 for q in (P10/"reports/stage_done.json",P10/"reports/p10_part1_summary.json",P10/"reports/p10_part1_report.md",P10/"reports/p10_part1_diagnostic.json"):
  pin(q)
 assert read(P10/"reports/stage_done.json")["generation_passed"]==512
 model_stats=read(p15m)["model_stats"]
 for z in model_stats:
  q=Path(z["path"]);assert q.stat().st_size==z["size"] and q.stat().st_mtime_ns==z["mtime_ns"]
 # Frozen exact detector weight hashes (local model path source list).
 weight_checks=[]
 for line in (X/"configs/objective_weights.sha256").read_text().splitlines():
  if not line.strip():continue
  h,n=line.split(maxsplit=1);n=n.strip().lstrip("*");pin(n,h);weight_checks.append(n)
 m={"stage":"P17","status":"FROZEN","at":now(),"sampling_seed":20261208,"sampling_contract_sha256":sha(X/"configs/p17_sampling_contract.json"),"seed":42,"steps":20,"width":960,"height":544,"frames":124,"fps":24,"rows":rows,"arms":[dict(name=a,keep=k,pbr=p,shadow2048=s,tex_fg=f,tex_bg=b,low_contrast=l) for a,k,p,s,f,b,l in ARMS],"planned":84,"geometry_camera_policy":"read exact final lowered IR, no lower/refit; apply RGB materials/lights only; common neutral backdrop/ground and common finite frozen RGB floor geometry; exact framewise pose and ID raster test","no_new_coding":True,"frozen_sources_sha256":f15["source_sha256"],"history_files":H,"stage_input_copies_sha256":C,"model_stats":model_stats,"objective_weight_hashes":len(weight_checks),"p10_comparison_source":str(P10/"reports/p10_part1_summary.json")}
 write(out,m)
 pm=read(P16/"configs/p5_manifest.json");pm["stage"]="P17";pm["rows"]=rows;pm["selection"]=contract;write(X/"configs/p5_manifest.json",pm)
 write(X/"reports/input_freeze.json",{"status":"PASS","at":now(),"manifest_sha256":sha(out),"historical_inputs":len(H),"copied_inputs":len(C),"selected_ids":[r["id"] for r in rows],"objective_weight_count":len(weight_checks),"no_new_coding":True,"historical_files_unchanged":True})
 print(json.dumps({"selected_ids":[r["id"] for r in rows],"history_inputs":len(H),"source_copies":len(C),"manifest_sha256":sha(out)},indent=2))
if __name__=="__main__":main()
