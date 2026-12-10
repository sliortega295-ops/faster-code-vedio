"""Exact matched styles, sealed gate (before objective scoring), native/reused
logical arms, resident ref generation and frozen unique-video eval queues."""
from common import *
from p16_contract import verify
from p16_prepare import job,guard_task
from mosaic import mosaic
import argparse
def video(j):
 q=read(j["receipt"]);assert q["status"]=="PASS"
 v=q["worker"]["video"];assert sha(v["path"])==v["sha256"];check_shape(v);return v
def post_native():
 m=verify(gpu=True)
 existing=X/"configs/p16_mosaic_manifest.json"
 if existing.exists():
  z=read(existing);assert z["status"]=="PASS" and len(z["rows"])==12
  for r in z["rows"]:
   for k in ("pure_video","fork_video","full20","draft"):assert sha(r[k]["path"])==r[k]["sha256"]
  print("P16 existing style mosaics SHA-verified");return
 q=read(X/"reports/k8_parity.json");assert q["status"]=="PASS" and q["latent_video_equal"] and q["latent_audio_equal"] and q["raw_rgb_equal"]
 ns=read(X/"configs/p16_native_manifest.json");rows=[]
 for c in ns["cases"]:
  p=c["pure_job"];f=c["preview_jobs"][0];pv=video(p);fv=video(f)
  nw=read(p["receipt"])["worker"];fw=read(f["receipt"])["worker"]
  assert nw["nfe"]==20 and nw["actual_snapshot_resume"] and nw["resume_steps"]==12 and fw["nfe"]==10 and fw["fork_steps"]==2
  refs={}
  for name,v in (("full20",pv),("draft",fv)):
   d=X/"artifacts/style_refs"/c["id"]/name;d.mkdir(parents=True,exist_ok=True);r=d/"receipt.json"
   if r.exists():z=read(r);assert z["source_video_sha256"]==v["sha256"] and sha(z["path"])==z["sha256"]
   else:
    st=time.perf_counter();z=mosaic(v,d/"style_only.png");z["cpu_seconds"]=time.perf_counter()-st;write(r,z)
   refs[name]=z
  rows.append({"id":c["id"],"pure_video":pv,"fork_video":fv,**refs})
 write(X/"configs/p16_mosaic_manifest.json",{"status":"PASS","at":now(),"rows":rows,"mosaic_source_sha256":sha(X/"scripts/mosaic.py"),"same_transform_both_sources":True})
 print("P16 Full20 & Draft mosaics",len(rows),flush=True)
def render():
 m=verify(gpu=True)
 if (X/"reports/render_matrix.json").exists():
  z=read(X/"reports/render_matrix.json");assert z["status"]=="PASS"
  for f,k in (("render_jobs.json","matrix_sha256"),("p16_route_manifest.json","route_manifest_sha256"),("logical_arms.json","logical_arms_sha256")):assert sha(X/"configs"/f)==z[k]
  print("P16 frozen existing routing/render matrix SHA-verified");return
 ns=read(X/"configs/p16_native_manifest.json");refs={r["id"]:r for r in read(X/"configs/p16_mosaic_manifest.json")["rows"]}
 assert read(X/"reports/bam_gate_done.json")["status"]=="PASS" and read(X/"reports/cvm_supervisor_done.json")["status"]=="PASS"
 native={c["id"]:c for c in ns["cases"]};cvmj={r["pilot"]:r for r in read(X/"configs/coding_jobs.json")};logical=[];jobs=[];todo=[];route=[]
 for c in m["rows"]:
  pid=c["id"];pure=native[pid]["pure_job"];pvid=video(pure);jobs.append(pure)
  f=native[pid]["preview_jobs"][0];fvid=video(f);gatep=X/"reports/online_gate"/pid/"fj_k8_j2.json";g=read(gatep)
  assert g["status"] in ("PASS","FAIL") and g["prompt_sha256"]==c["prompt_sha256"] and g["video_sha256"]==fvid["sha256"] and g["no_official_rubric_or_answers"]
  passed=g["status"]=="PASS" and g["result"]["pass"] is True
  r={"id":pid,"status":g["status"],"pass":passed,"raw_pass":g.get("result",{}).get("pass"),"score":g.get("result",{}).get("score"),"confidence":g.get("result",{}).get("confidence"),"defect":g.get("result",{}).get("defect"),"gate_wall_s":g["wall_seconds"],"api_s":g["api_seconds"],"receipt":{"path":str(gatep),"sha256":sha(gatep)},"prompt_sha256":c["prompt_sha256"],"fork_video_sha256":fvid["sha256"],"pure_video_sha256":pvid["sha256"]}
  route.append(r)
  old=cvmj[pid];raw=X/"reports/coding"/(old["id"]+".json");code=read(raw);assert code["status"] in ("PASS","FAIL")
  cvmd=X/"reports/cvm_delivery"/(old["id"]+".json")
  # Same delivery adapter as exact P9: original prompt, no BAM legend.
  write(cvmd,{**code,"original_coding_receipt":str(raw),"original_coding_receipt_sha256":sha(raw),"render_prompt":{"path":old["prompt_path"],"sha256":old["prompt_sha256"]},"matched_reference_style":"full20_mosaic"})
  cv={**job(c,"cvm","cvm_full"),"id":old["id"],"receipt":str(X/"reports/runs"/(old["id"]+".json")),"output":str(X/"artifacts/videos"/old["id"]/"candidate.mp4"),"coding_receipt":str(cvmd),"style_ref":refs[pid]["full20"]}
  bcp=X/"reports/coding/v4.2"/(pid+".json");bc=read(bcp);assert bc["status"] in ("PASS","FAIL")
  bam={**job(c,"bam_full","bam_full"),"coding_receipt":str(bcp),"style_ref":refs[pid]["full20"]}
  draft=None if passed else {**job(c,"bam_draft","bam_draft"),"coding_receipt":str(bcp),"style_ref":refs[pid]["draft"]}
  for j,co in [(cv,code),(bam,bc)]+([] if draft is None else [(draft,bc)]):
   jobs.append(j);assert sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
   if co["status"]!="PASS":
    write(j["receipt"],{"id":j["id"],"pilot":pid,"status":"SKIP","reason":"Frozen coding harness did not deliver executable proxy; no substitute video","coding_receipt_sha256":sha(j["coding_receipt"])})
   else:
    assert sha(co["proxy"]["path"])==co["proxy"]["sha256"] and sha(read(j["coding_receipt"])["render_prompt"]["path"])==read(j["coding_receipt"])["render_prompt"]["sha256"]
    check_shape(co["proxy"]);todo.append(j)
  assert cv["style_ref"]["sha256"]==bam["style_ref"]["sha256"]
  logical.append({"id":pid,"pure":pure,"cvm":cv,"bam":bam,"route_full":pure if passed else bam,"route_draft":pure if passed else draft,"route":"PASS" if passed else "FAIL","pure_reference":refs[pid]["full20"],"draft_reference":refs[pid]["draft"]})
 write(X/"configs/p16_route_manifest.json",{"status":"FROZEN","at":now(),"rows":route,"no_objective_truth_seen":True,"gate_source_sha256":sha(X/"scripts/p13_gate.py"),"real_pass":sum(z["pass"] for z in route)})
 write(X/"configs/logical_arms.json",logical);write(X/"configs/render_jobs.json",jobs);write(X/"configs/new_h3_jobs.json",todo)
 tasks=[]
 for i,card in enumerate(ALLOWED):
  f=X/"configs/dynamic_render_slots"/f"ref_slot_{i}.json";write(f,todo)
  tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","cvm","python","-B",X/"scripts/p16_ref_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/ref_groups"/(f.stem+".json")))
 write(X/"configs/phase2_render_tasks.json",tasks)
 rec={"status":"PASS","at":now(),"route_pass":sum(z["pass"] for z in route),"route_fail":sum(not z["pass"] for z in route),"physical_new_ref_jobs":len(todo),"cvm_new":sum(q["method"]=="cvm_full" for q in todo),"bam_full_new":sum(q["method"]=="bam_full" for q in todo),"bam_draft_new":sum(q["method"]=="bam_draft" for q in todo),"route4a_extra_renders":0,"route_fail_rule_all_retained":True,"nominal4a_fail_nfe":40,"actual4a_fail_nfe_including_two_fork_steps":42,"no_score_based_routing":True,"matrix_sha256":sha(X/"configs/render_jobs.json"),"route_manifest_sha256":sha(X/"configs/p16_route_manifest.json"),"logical_arms_sha256":sha(X/"configs/logical_arms.json")}
 write(X/"reports/render_matrix.json",rec);print("P16 render matrix",rec,flush=True)
def eval_():
 verify(gpu=True)
 if (X/"reports/eval_matrix.json").exists():
  z=read(X/"reports/eval_matrix.json");assert z["status"]=="PASS" and sha(X/"configs/eval_queue.json")==z["eval_queue_sha256"]
  print("P16 frozen existing eval matrix SHA-verified");return
 jobs=read(X/"configs/render_jobs.json");q=[];ob=[];missing=[]
 for j in jobs:
  r=read(j["receipt"])
  if r["status"]!="PASS":missing.append(j["id"]);continue
  v=video(j)
  if j["type"]=="ref":
   w=r["worker"];assert [z["proxy_rows"] for z in w["step_trace"]]==[18870]*5+[0]*15 and all(z["style_active"] for z in w["step_trace"]);assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
  for k in ("objective","objective_calibrated"):ob.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/k/(j["id"]+".json"))})
  for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/("style_eval" if k=="style" else "evaluation")/(j["id"]+".json"))})
 write(X/"configs/eval_queue.json",ob+q);tasks=[]
 if ob:
  f=X/"configs/eval_objective_queue.json";write(f,ob)
  tasks.append(guard_task("objective_slot_0",ALLOWED[0],[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_objective_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/objective_groups/objective_slot_0.json"))
 for i,card in enumerate(ALLOWED):
  f=X/"configs/dynamic_eval_slots"/f"qwen_slot_{i}.json";write(f,q)
  tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_eval_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/qwen_groups"/(f.stem+".json")))
 write(X/"configs/eval_tasks.json",tasks);write(X/"reports/eval_matrix.json",{"status":"PASS","at":now(),"unique_video_outputs":len(ob)//2,"objective_receipts":len(ob),"qwen_receipts":len(q),"missing_coded_deliveries":missing,"reused_logical_arms_not_rescored":True,"exact_frozen_protocols":True,"eval_queue_sha256":sha(X/"configs/eval_queue.json")})
 print("P16 eval",len(ob),len(q),"missing",missing,flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("mode",choices=["mosaic","render","eval"]);a=p.parse_args();{"mosaic":post_native,"render":render,"eval":eval_}[a.mode]()
if __name__=="__main__":main()
