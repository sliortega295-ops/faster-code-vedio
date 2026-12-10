"""Seed-matched mosaics and exact frozen downstream/evaluation queues."""
from common import *
from p18_contract import verify
from p18_prepare import job,guard_task
from mosaic import mosaic
import argparse
def video(j):
 q=read(j["receipt"]);assert q["status"]=="PASS"
 w=q["worker"];v=w["video"];assert w["seed"]==j["seed"] and w["steps"]==20 and sha(v["path"])==v["sha256"];check_shape(v)
 assert len(w["step_trace"])==20 and w["initial_noise"]
 return v,w
def make_matrix(files,extra):
 return dict(status="PASS",at=now(),**extra,sha256={str(p.relative_to(X)):sha(p) for p in files})
def same_noise(by):
 for s,ns in by.items():assert len(set(ns))==1,(s,ns)
 assert len({n[0] for n in by.values()})==len(by),by
def noise(w):
 return (w["initial_noise"]["video_sha256"],w["initial_noise"]["audio_sha256"])
def render():
 m=verify(gpu=True)
 if (X/"reports/render_matrix.json").exists():print("P18 existing frozen render matrix verified");return
 assert read(X/"reports/cvm_supervisor_done.json")["status"]=="PASS"
 native=read(X/"configs/native_jobs.json");jobs=list(native);todo=[];refs={};ns={};mrows=[];pinned=[]
 for j in native:
  v,w=video(j);s=j["seed"];pid=j["pilot"];ns.setdefault(s,[]).append(noise(w))
  d=X/"artifacts/style_refs"/f"s{s}"/pid;d.mkdir(parents=True,exist_ok=True);q=d/"receipt.json"
  if q.exists():
   z=read(q);assert z["source_video_sha256"]==v["sha256"] and sha(z["path"])==z["sha256"]
  else:
   t=time.perf_counter();z=mosaic(v,d/"style_only.png");z["cpu_seconds"]=time.perf_counter()-t;write(q,z)
  refs[s,pid]=z;mrows.append({"seed":s,"id":pid,"pure_video":v,"full20":z,"initial_noise":w["initial_noise"]})
  pinned.extend((q,Path(z["path"])))
 same_noise(ns)
 z=X/"configs/p18_mosaics.json";write(z,{"status":"PASS","at":now(),"rows":mrows,"mosaic_sha256":sha(X/"scripts/mosaic.py"),"native_seed_noise_identical_within_seed":True,"native_seed_noise_distinct_across_seeds":True});pinned.append(z)
 def add(j,co):
  jobs.append(j);assert sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
  if co["status"]!="PASS":
   assert co["status"]=="FAIL"
   write(j["receipt"],{"id":j["id"],"pilot":j["pilot"],"seed":j["seed"],"status":"SKIP","reason":"Frozen coding harness did not deliver executable proxy; no synthetic substitute","coding_receipt_sha256":sha(j["coding_receipt"])})
  else:
   assert sha(co["proxy"]["path"])==co["proxy"]["sha256"] and sha(co["render_prompt"]["path"])==co["render_prompt"]["sha256"]
   check_shape(co["proxy"]);todo.append(j)
 for c in m["hard"]:
  pid=c["id"];jid=f"p18__cvm__qwen__{pid}";raw=X/"reports/coding"/(jid+".json");co=read(raw);assert co["status"] in ("PASS","FAIL")
  ad=X/"reports/cvm_delivery"/(jid+".json")
  co={**co,"original_coding_receipt":str(raw),"original_coding_receipt_sha256":sha(raw),"render_prompt":{"path":c["prompt_path"],"sha256":c["prompt_sha256"]},"matched_reference_style":"full20_mosaic"}
  write(ad,co);pinned.extend([raw,ad])
  if co["status"]=="PASS":pinned.append(Path(co["proxy"]["path"]))
  j={**job(c,"cvm_hard",42),"id":jid,"output":str(X/"artifacts/videos"/jid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(jid+".json")),"coding_receipt":str(ad),"style_ref":c["style_ref"]}
  add(j,co)
 for s in m["new_seeds"]:
  for c in m["holdout"]:
   for arm in ("cvm","bam"):
    f=c["frozen_coding"][arm];co=read(f["receipt"]["path"]);assert sha(f["receipt"]["path"])==f["receipt"]["sha256"] and f["status"]==co["status"]
    j={**job(c,arm,s),"coding_receipt":f["receipt"]["path"],"style_ref":refs[s,c["id"]],"fixed_coding_seed":42,"new_coding_calls":0}
    add(j,co)
 assert len(jobs)==80 and sum(j["difficulty"]=="Medium" for j in todo)==42
 a=X/"configs/render_jobs.json";b=X/"configs/new_ref_jobs.json";write(a,jobs);write(b,todo);pinned.extend((a,b))
 tasks=[]
 for i,card in enumerate(ALLOWED):
  f=X/"configs/ref_slots"/f"ref_slot_{i}.json";write(f,todo);pinned.append(f)
  tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","cvm","python","-B",X/"scripts/p18_h3_dynamic.py","--mode","ref","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/ref_groups"/(f.stem+".json")))
 f=X/"configs/phase2_render_tasks.json";write(f,tasks);pinned.append(f)
 write(X/"reports/render_matrix.json",make_matrix(pinned,{"logical_slots":len(jobs),"native_new":24,"ref_new":len(todo),"hard_delivered":len(todo)-42,"holdout_total_new":66,"holdout_ref_new":42,"holdout_new_coding":0,"pure_matched_mosaics":24,"historical_matched_mosaics_hard":8}))
 print("P18 render matrix PASS",len(todo),"ref jobs",flush=True)
def eval_():
 verify(gpu=True)
 if (X/"reports/eval_matrix.json").exists():print("P18 existing frozen eval matrix verified");return
 jobs=read(X/"configs/render_jobs.json");q=[];ob=[];missing=[];ns={};hard=0;med=0;files=[]
 for j in jobs:
  rr=read(j["receipt"])
  if rr["status"]!="PASS":missing.append(dict(id=j["id"],status=rr["status"],reason=rr.get("reason")));continue
  v,w=video(j)
  if j["type"]=="ref":
   assert [z["proxy_rows"] for z in w["step_trace"]]==[18870]*5+[0]*15 and all(z["style_active"] for z in w["step_trace"])
   assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"] and w["proxy"]["sha256"]==read(j["coding_receipt"])["proxy"]["sha256"]
   ns.setdefault(j["seed"],[]).append(noise(w))
  if j["difficulty"]=="Medium":
   med+=1
   for k in ("objective","objective_calibrated"):ob.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/k/(j["id"]+".json"))})
  else:hard+=1;assert j["difficulty"]=="Hard" and j["benchmark"] in ("VGIF","PhyGen")
  for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/("style_eval" if k=="style" else "evaluation")/(j["id"]+".json"))})
 same_noise(ns)
 f=X/"configs/eval_queue.json";write(f,ob+q);files.append(f);tasks=[]
 if ob:
  f=X/"configs/eval_objective_queue.json";write(f,ob);files.append(f)
  tasks.append(guard_task("objective_slot_0",ALLOWED[0],[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_objective_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/objective_groups/objective_slot_0.json"))
 for i,card in enumerate(ALLOWED):
  f=X/"configs/dynamic_eval_slots"/f"qwen_slot_{i}.json";write(f,q);files.append(f)
  tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_eval_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/qwen_groups"/(f.stem+".json")))
 f=X/"configs/eval_tasks.json";write(f,tasks);files.append(f)
 write(X/"reports/eval_matrix.json",make_matrix(files,{"unique_video_outputs":med+hard,"medium_outputs":med,"hard_outputs":hard,"objective_receipts":len(ob),"qwen_receipts":len(q),"missing_deliveries":missing,"exact_frozen_protocols":True,"ref_noise_group_equal_and_distinct_seeds":True}))
 print("P18 eval",med,hard,len(ob),len(q),"missing",len(missing),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("mode",choices=["render","eval"]);a=p.parse_args();{"render":render,"eval":eval_}[a.mode]()
