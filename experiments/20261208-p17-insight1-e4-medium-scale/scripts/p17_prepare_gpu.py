"""Seal CPU manipulation evidence and queue, import-check frozen evaluators
before any GPU lease. Only visual conditioning depth varies."""
from common import *
from p17_contract import verify
import ast,textwrap
# Load the exact CPU-only thresholds without importing browser dependencies.
_consts={t.targets[0].id:ast.literal_eval(t.value) for t in ast.parse((X/"scripts/p17_cpu_render.py").read_text()).body if isinstance(t,ast.Assign) and len(t.targets)==1 and isinstance(t.targets[0],ast.Name) and t.targets[0].id in ("THRESH","SAMPLES")}
THRESH,SAMPLES=_consts["THRESH"],_consts["SAMPLES"]
from PIL import Image,ImageDraw,ImageFont
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def guard_task(name,card,command,result):
 return {"id":name,"preferred_card":card,"command":[str(z) for z in command],"result":str(result),"success_status":["PASS"]}
def cpu_grid(m):
 arms=[a["name"] for a in m["arms"]];lw=306;cw=244;rh=172;hh=88;W0=lw+7*cw+12;H0=hh+12*rh+30
 im=Image.new("RGB",(W0,H0),"#f0f4f8");d=ImageDraw.Draw(im)
 d.text((12,6),"P17 | Same frozen geometry, exactly controlled 3D appearance",font=font(25,True),fill="#173754")
 d.text((12,37),"Actual source frame 53; neutral support geometry fixed. All 124 frame poses and ID pixels audited. A6 is combined fidelity + keep20.",font=font(14),fill="#47617a")
 for i,a in enumerate(arms):d.text((lw+i*cw+6,63),a,font=font(14,True),fill="#254967")
 for i,r in enumerate(m["rows"]):
  y=hh+i*rh;d.rounded_rectangle((4,y,lw-5,y+rh-5),6,fill="white")
  d.text((12,y+6),r["id"]+" · "+r["cohort"],font=font(15,True),fill="#273d53")
  for j,t in enumerate(textwrap.wrap(r["prompt"],36)[:6]):d.text((12,y+30+j*16),t,font=font(13),fill="#4a6172")
  for k,a in enumerate(arms):
   x=lw+k*cw+3;d.rounded_rectangle((x,y,x+cw-5,y+rh-5),5,fill="white")
   p=X/"artifacts/proxy_manipulation"/r["id"]/a;q=Image.open(p/"rgb_053.png").convert("RGB");q.thumbnail((cw-13,137));im.paste(q,(x+3,y+4))
   rec=read(p/"render.json");d.text((x+5,y+144),f"CPU {rec['render_capture_encode_seconds']:.2f}s | keep={rec['keep']} | ID =",font=font(12),fill="#22685b")
 d.text((12,H0-23),"Actual uncompressed PNG frames; identical frozen IR and fitted camera. The baseline contains no procedural textures, including the floor.",font=font(13),fill="#456079")
 out=X/"artifacts/figures/p17_proxy_manipulation_grid.png";im.save(out);return out
def seal_cpu():
 m=verify();rows=[];jobs=[];a0=[];total=0
 for r in m["rows"]:
  pid=r["id"];folder=X/"artifacts/proxy_manipulation"/pid;z=read(folder/"scene_audit.json")
  assert z["status"]=="PASS" and z["all_7_geometry_equal"] and z["all_7_id_masks_equal"] and z["all_7_pose_camera_equal"] and z["all_frame_count"]==124 and all(z["pixel_tests"].values()),pid
  recs={};baseline=None
  for arm in m["arms"]:
   a=arm["name"];rp=folder/a/"render.json";q=read(rp);assert q["status"]=="PASS" and q["frames"]==124 and q["compiled_ir_sha256"]==r["fitted_ir"]["sha256"] and sha(q["video"]["path"])==q["video"]["sha256"]
   seq=(q["geometry_sha256"],q["frame_pose_sha256"],q["frame_id_buffer_sha256"])
   if baseline is None:baseline=seq
   assert baseline==seq
   for f,v in q["uncompressed_samples"].items():
    for u in v.values():assert sha(u["path"])==u["sha256"]
   recs[a]={"path":str(rp),"sha256":sha(rp),"cpu_seconds":q["render_capture_encode_seconds"],"setup_warm_seconds":q["setup_warm_seconds"],"video_sha256":q["video"]["sha256"]}
   jid=f"p17__{a}__{pid}";cr=X/"reports/proxy_receipts"/(jid+".json")
   # Adapter, not a new coding call; exact frozen historical render prompt.
   write(cr,{"status":"PASS","pilot":pid,"method":a,"no_new_coding":True,"fitted_ir":r["fitted_ir"],"historical_coding_receipt":r["source_coding_receipt"],"proxy":q["video"],"render_prompt":r["render_prompt"],"source_arm_receipt_sha256":sha(rp)})
   j={"id":jid,"pilot":pid,"cohort":r["cohort"],"method":a,"type":"ref","backbone":"frozen_v42","difficulty":"Medium","benchmark":r["benchmark"],"category":r["category"],"seed":42,"steps":20,"keep":arm["keep"],"prompt_path":r["prompt_path"],"prompt_sha256":r["prompt_sha256"],"coding_receipt":str(cr),"style_ref":r["style_ref"],"expected_fitted_ir_sha256":r["fitted_ir"]["sha256"],"output":str(X/"artifacts/videos"/jid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(jid+".json"))}
   jobs.append(j);total+=1
  rows.append({"id":pid,"cohort":r["cohort"],"category":r["category"],"scene_audit":{"path":str(folder/"scene_audit.json"),"sha256":sha(folder/"scene_audit.json")},"all_7_pose_mask_geometry_equal":True,"geometry_sha256":baseline[0],"all_124_pose_sha256":canonical(baseline[1]),"all_124_id_masks_sha256":canonical(baseline[2]),"pixel_tests":z["pixel_tests"],"pixel_stats":z["stats"],"silhouette_contrast_ratio_A5_A0":z["silhouette_contrast_ratio_A5_A0"],"interobject_contrast_ratio_A5_A0":z["interobject_contrast_ratio_A5_A0"],"receipts":recs})
 assert total==84
 grid=cpu_grid(m)
 out=X/"reports/cpu_manipulation_audit.json"
 write(out,{"status":"PASS","at":now(),"planned_proxies":84,"verified_proxies":total,"unique_scenes":12,"all_7_per_scene_pose_id_geometry_equal":True,"exact_framewise_pose_and_id_checks":84*124,"all_pixel_tests_pass":True,"pixel_thresholds":THRESH,"samples":SAMPLES,"cpu_protocol_sha256":sha(X/"configs/p17_cpu_protocol.json"),"source_grid":{"path":str(grid),"sha256":sha(grid)},"rows":rows,"no_gpu_no_model_calls":True})
 write(X/"configs/render_jobs.json",jobs)
 tasks=[]
 for i,c in enumerate(ALLOWED):
  f=X/"configs/render_slots"/f"ref_slot_{i}.json";write(f,jobs)
  tasks.append(guard_task(f.stem,c,[X/"scripts/env.sh","cvm","python","-B",X/"scripts/p17_ref_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/ref_groups"/(f.stem+".json")))
 write(X/"configs/phase2_render_tasks.json",tasks)
 print("P17 all CPU proxies and manipulation checks PASS",total)
def preflight():
 # CPU-only import and dependency check; called in exact Qwen environment.
 m=verify();a=read(X/"reports/cpu_manipulation_audit.json");assert a["status"]=="PASS"
 qa=read(X/"reports/cpu_visual_qa.json");assert qa["status"]=="PASS" and qa["source_grid_sha256"]==a["source_grid"]["sha256"]
 from h3_conditioning import select_condition
 assert [select_condition(i,0,1,keep=5) for i in range(20)]==[1]*5+[0]*15
 assert [select_condition(i,0,1,keep=20) for i in range(20)]==[1]*20
 import p6_vlm_eval,vlm_follow,p5_eval_common,evaluate_p3
 assert set(p5_eval_common.PILOTS)=={r["id"] for r in m["rows"]}
 jobs=read(X/"configs/render_jobs.json");assert len(jobs)==84 and all(j["difficulty"]=="Medium" for j in jobs)
 j=jobs[0];v=read(j["coding_receipt"])["proxy"]
 ids,ff=p5_eval_common.sample(j,v,16,(480,272));ids8,ff8=p5_eval_common.sample(j,v,8)
 assert ff.shape==(16,272,480,3) and ff8.shape==(8,544,960,3)
 # Engine source parity: only keep parameter propagation, receipt text, fixed arm check.
 o=(X/"scripts/p15_ref_engine.py").read_text();n=(X/"scripts/p17_ref_engine.py").read_text()
 t=n.replace('cond=select_condition(i,base,full,keep=int(j["keep"]));','cond=select_condition(i,base,full);').replace('proxy_active=i<int(j["keep"]),','proxy_active=i<5,').replace('if i<int(j["keep"]) else 0','if i<5 else 0').replace('"proxy",i<int(j["keep"]),','"proxy",i<5,').replace(' and j["keep"] in (5,20)','').replace('f"CVM reference style image retained, proxy keep={j[\'keep\']}" if j.get("style_ref") else f"CVM exact video-only ref2va keep={j[\'keep\']}"','"CVM reference style image retained, proxy keep=5" if j.get("style_ref") else "CVM exact video-only ref2va keep=5"')
 assert t==o,"unexpected H3 engine change"
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 write(X/"reports/p17_cpu_preflight.json",{"status":"PASS","at":now(),"all_84_proxies":True,"exact_keep_only_engine_amendment":True,"keep5":[1]*5+[0]*15,"keep20":[1]*20,"frozen_qwen_evaluator_import_ok":True,"actual_medium_only_ids_equal":True,"actual_video_sample_16":list(ff.shape),"actual_video_sample_8":list(ff8.shape),"gpu_used":False})
 # Final execution contract sealed once all scripts/configs are present.
 scripts={str(p.relative_to(X)):sha(p) for p in (X/"scripts").glob("*") if p.is_file() and p.suffix in (".py",".js",".sh")}
 cfg={}
 for p in (X/"configs").rglob("*"):
  if p.is_file() and p.suffix in (".json",".sha256"):cfg[str(p.relative_to(X))]=sha(p)
 write(X/"reports/p17_execution_contract.json",{"status":"PASS","at":now(),"scenes_manifest_sha256":sha(X/"configs/p17_scenes_manifest.json"),"cpu_audit_sha256":sha(X/"reports/cpu_manipulation_audit.json"),"cpu_preflight_sha256":sha(X/"reports/p17_cpu_preflight.json"),"source_sha256":scripts,"config_sha256":cfg,"proxy_receipts_sha256":{str(p.relative_to(X)):sha(p) for p in (X/"reports/proxy_receipts").glob("*.json")},"cpu_visual_qa_sha256":sha(X/"reports/cpu_visual_qa.json"),"scientific_frozen":True})
 print("P17 CPU evaluator import, keep schedule and execution contract PASS")
def eval_queue():
 m=verify(gpu=True);q=[];ob=[];missing=[]
 for j in read(X/"configs/render_jobs.json"):
  r=read(j["receipt"])
  if r["status"]!="PASS":missing.append(j["id"]);continue
  w=r["worker"];v=w["video"];assert sha(v["path"])==v["sha256"]
  assert w["proxy"]["sha256"]==read(j["coding_receipt"])["proxy"]["sha256"] and w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
  assert [s["proxy_rows"] for s in w["step_trace"]]==[18870]*j["keep"]+[0]*(20-j["keep"]) and all(s["style_active"] for s in w["step_trace"])
  for k in ("objective","objective_calibrated"):ob.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/k/(j["id"]+".json"))})
  for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/("style_eval" if k=="style" else "evaluation")/(j["id"]+".json"))})
 out=X/"reports/eval_matrix.json"
 if out.exists():
  assert sha(X/"configs/eval_queue.json")==read(out)["eval_queue_sha256"];return
 write(X/"configs/eval_queue.json",ob+q);tasks=[]
 if ob:
  f=X/"configs/eval_objective_queue.json";write(f,ob)
  tasks.append(guard_task("objective_slot_0",ALLOWED[0],[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_objective_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/objective_groups/objective_slot_0.json"))
 for i,c in enumerate(ALLOWED):
  f=X/"configs/eval_qwen_slots"/f"qwen_slot_{i}.json";write(f,q)
  tasks.append(guard_task(f.stem,c,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_eval_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/qwen_groups"/(f.stem+".json")))
 write(X/"configs/eval_tasks.json",tasks)
 write(out,{"status":"PASS","at":now(),"planned_videos":84,"delivered":len(q)//2,"missing":missing,"objective_receipts":len(ob),"qwen_receipts":len(q),"eval_queue_sha256":sha(X/"configs/eval_queue.json"),"eval_config_sha256":{str(p.relative_to(X)):sha(p) for p in [X/"configs/eval_tasks.json",X/"configs/eval_objective_queue.json",*sorted((X/"configs/eval_qwen_slots").glob("*.json"))]},"exact_frozen_evaluators":True})
 print("P17 eval queue",len(ob),len(q),"missing",missing)
if __name__=="__main__":
 import sys
 {"seal_cpu":seal_cpu,"preflight":preflight,"eval":eval_queue}[sys.argv[1]]()
