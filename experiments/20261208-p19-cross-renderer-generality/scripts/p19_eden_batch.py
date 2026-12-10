"""Dispatch byte-identical P7 Eden adapter per frozen RGB proxy.
Uses official 4-step recording manifest, per-video model load, and same
first decoded frame (not a Pure H3 image). Strict parent lease applies to
each subprocess and its descendants; no generation on other cards."""
from common import *
from p19_worker_common import *
from p15_worker_admit import admit
import argparse,signal,shutil
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 first=admit(a.card)
 from p19_contract import verify
 verify(gpu=True,history=False)
 jobs=read(a.group);jobs.sort(key=lambda j:hashlib.sha256(("p19-fixed:"+j["id"]).encode()).hexdigest())
 report=X/"reports/workers"/(a.worker_id+".json");rec={"status":"RUNNING","card":a.card,"worker_id":a.worker_id,"started_at":now(),"pre_admit":first,"delivered":[]};write(report,rec)
 def stop(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop)
 try:
  while True:
   if (X/"reports/STOP").exists():raise KeyboardInterrupt("stage stop")
   pending=[j for j in jobs if not terminal(j)]
   if not pending:break
   claimed=False
   for j in pending:
    with claim(j) as ok:
     if not ok:continue
     claimed=True;n=attempt(j)
     if n is None:break
     # A new child gets another fresh NVML admission. Parent is CPU-only.
     admit(a.card)
     root=X/"artifacts/eden_attempts"/j["id"]/(f"attempt_{time.time_ns()}");root.mkdir(parents=True,exist_ok=True);rp=root/(root.name+".worker.json");f=root/"job.json";write(f,j)
     cmd=[X/"scripts/p4_env.sh","edenlive","python","-B",X/"scripts/p7_eden_worker.py","--job",f,"--output",j["output"],"--receipt",rp]
     pk=Peak(a.card);t=time.perf_counter();r={"id":j["id"],"pilot":j["pilot"],"status":"FAIL","attempt":n,"started_at":now()}
     try:
      print(now(),"EDEN START",j["id"],flush=True)
      with (root/"worker.log").open("w") as log:q=subprocess.run([str(x) for x in cmd],cwd=X,env=os.environ.copy(),stdout=log,stderr=subprocess.STDOUT)
      if q.returncode==75:raise SystemExit(75)
      z=read(rp);v=z.get("video");nonblank=z.get("technical",{}).get("nonblank")
      # Well-formed but flat generated content is a scientific outcome.
      valid=(z["status"]=="PASS" and q.returncode==0) or (v and nonblank is False and z.get("error",{}).get("message")=="blank EdenLive video")
      if not valid:raise RuntimeError("P7 Eden adapter failed: "+str(z.get("error"))[:900])
      assert sha(v["path"])==v["sha256"] and (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(1280,704,121,24.,0)
      assert v["sha256"]!=z["condition_proxy_video"]["sha256"]
      c=read(j["coding_receipt"]);assert z["input_hashes"]["proxy"]==c["proxy"]["sha256"] and z["input_hashes"]["reference"]==c["cover"]["sha256"] and z["input_hashes"]["prompt"]==j["prompt_sha256"]
      w={**z,"original_p7_worker_receipt":str(rp),"original_p7_worker_sha256":sha(rp),"renderer":"eden","seed":42,"raw_prompt_sha256":j["prompt_sha256"],"actual_prompt_policy":"same original prompt across arms, no legend","physical_card":a.card,"transformer_state_elements":5012370624,"inference_seconds":z["engine_generate_seconds"],"service_seconds":max(0,z["generate_wall_seconds"]-sum(z["model_load_call_seconds"])),"actual_steps":4}
      # Source script metadata prose is generic P7; actual receipt above proves raw prompt.
      if j["smoke"] and (X/"artifacts/figures/smoke/edenlive.png").is_file():
       dest=X/"artifacts/figures/smoke"/(j["arm"]+"_eden.png");shutil.copy2(X/"artifacts/figures/smoke/edenlive.png",dest);w["smoke_preview"]={"path":str(dest),"sha256":sha(dest)}
      r.update(status="PASS",worker=w);rec["delivered"].append(j["id"])
     except SystemExit:raise
     except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
     finally:r.setdefault("worker",{}).update(pk.finish(),attempt_seconds=time.perf_counter()-t);r["finished_at"]=now()
     write(j["receipt"],r);write(report,rec);print(now(),"EDEN DONE",j["id"],r["status"],r["worker"].get("service_seconds"),flush=True)
     if j["smoke"] and r["status"]!="PASS":raise RuntimeError("predeclared Eden smoke failed")
     break
   if not claimed:break
  rec["status"]="PASS"
 except SystemExit as e:rec.update(status="YIELD_BEFORE_CHILD",error={"message":"new child no longer idle"});return int(e.code)
 except BaseException as e:rec.update(status="FAIL",error=err(e));print(rec["error"]["traceback"],flush=True)
 finally:
  rec["finished_at"]=now();write(report,rec)
  write(X/"reports/renderer_groups"/(Path(a.group).stem+".json"),{"status":rec["status"],"worker_id":a.worker_id,"card":a.card,"delivered":rec["delivered"],"error":rec.get("error"),"at":now()})
 return int(rec["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
