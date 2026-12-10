from common import *
from p19_contract import verify
from p19_worker_common import good
from p19_prepare import task
def main():
 verify(gpu=True);js=read(X/"configs/render_jobs.json");q=[];ob=[];skips=[];noise=set();passed=[]
 for j in js:
  r=read(j["receipt"])
  if r["status"]=="SKIP":skips.append(j["id"]);continue
  assert good(j),(j["id"],r["status"])
  passed.append(j)
  w=r["worker"];v=w["video"]
  if j["renderer"]=="wan":noise.add(w["initial_latents"]["sha256"])
  for k in ("objective","objective_calibrated"):ob.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/k/(j["id"]+".json"))})
  for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j,"result":str(X/"reports"/("evaluation" if k=="final" else "style_eval")/(j["id"]+".json"))})
 assert len(noise)==1 and len(skips)==6 and len(passed)==114 and len(ob)==len(q)==228
 files=[];ts=[]
 f=X/"configs/eval_queue.json";write(f,ob+q);files.append(f)
 f=X/"configs/eval_objective_queue.json";write(f,ob);files.append(f)
 ts.append(task("objective_slot_0",ALLOWED[0],[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_objective_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/objective_groups/objective_slot_0.json"))
 for i,card in enumerate(ALLOWED):
  f=X/"configs/eval_slots"/f"qwen_slot_{i}.json";write(f,q);files.append(f)
  ts.append(task(f.stem,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p15_eval_dynamic.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/qwen_groups"/(f.stem+".json")))
 f=X/"configs/eval_tasks.json";write(f,ts);files.append(f)
 write(X/"reports/eval_matrix.json",{"status":"PASS","at":now(),"actual_wan":33,"actual_eden_holdout":21,"actual_eden_ablation":60,"all_33_wan_initial_noise_sha256":next(iter(noise)),"new_video_count":114,"logical_missing_coding":skips,"objective_receipts":228,"blind_vlm_style_receipts":228,"sha256":{str(p.relative_to(X)):sha(p) for p in files}})
 print("P19 EVAL admission 114/114, 456 frozen evaluations",flush=True)
if __name__=="__main__":
 if (X/"reports/eval_matrix.json").exists():verify(gpu=True);print("P19 existing eval queue SHA verified")
 else:main()
