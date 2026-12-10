"""Fixed 120 logical slots, 114 physical outputs, exact frozen inputs.
A single predetermined Holdout case is the smoke for both renderers;
successful smoke video bytes are reused as scientific samples."""
from common import *
from p19_contract import verify
def task(tid,card,cmd,result):return dict(id=tid,preferred_card=card,command=[str(x) for x in cmd],result=str(result))
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify();d=read(X/"reports/depth_done.json");assert d["status"]=="PASS" and d["passed"]==21
 assert not (X/"reports/p19_execution_contract.json").exists()
 jobs=[];wan=[];eden=[];smoke_pid=m["holdout"][0]["id"];assert m["holdout"][0]["coding"]["cvm"]["status"]=="PASS"
 def make(c,renderer,cohort,arm,proxy=None,source=None,depth=None):
  pid=c["id"];jid=f"p19__{renderer}__{cohort}__{arm}__{pid}";j={"id":jid,"pilot":pid,"category":c["category"],"difficulty":"Medium","benchmark":"T2V-CompBench","cohort":cohort,"renderer":renderer,"arm":arm,"method":renderer+"_"+arm,"type":"edenlive" if renderer=="eden" else "fun","seed":42,"steps":4 if renderer=="eden" else 50,"prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"output":str(X/"artifacts/videos"/jid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(jid+".json")),"smoke":cohort=="holdout" and pid==smoke_pid,"zero_new_coding":True}
  missing=(proxy is None and arm!="pure")
  if missing:
   assert arm=="cvm" and cohort=="holdout" and pid in m["failed_cvm"]
   write(j["receipt"],{"status":"SKIP","id":jid,"pilot":pid,"reason":"P16 fixed CVM coding non-delivery; no substitute and no recoding","source_coding":source})
  if proxy:
   assert sha(proxy["path"])==proxy["sha256"];check_shape(proxy);j["proxy"]=proxy;j["source_coding"]=source
   if renderer=="wan":assert depth and sha(depth["path"])==depth["sha256"];j["depth"]=depth
   else:
    # Use the same actual first frame of the exact input RGB video, for ALL arms.
    cdir=X/"artifacts/eden_inputs"/jid;cdir.mkdir(parents=True,exist_ok=True);cover=cdir/"cover.png"
    subprocess.run([str(D/"tools/bin/ffmpeg"),"-v","error","-nostdin","-y","-threads","1","-i",proxy["path"],"-frames:v","1","-c:v","png","-threads","1",str(cover)],check=True)
    p=cdir/"coding_adapter.json";write(p,{"status":"PASS","proxy":proxy,"cover":{"path":str(cover),"sha256":sha(cover)},"render_prompt":{"path":c["prompt_path"],"sha256":c["prompt_sha256"]},"source_coding":source,"no_new_coding":True,"first_frame_source":"decoded frame 0 of the same frozen proxy","raw_prompt_policy":"identical original prompt across all arms; no renderer-specific legend"})
    j["coding_receipt"]=str(p)
  jobs.append(j)
  if not missing:(wan if renderer=="wan" else eden).append(j)
  return j
 for c in m["holdout"]:
  make(c,"wan","holdout","pure")
  for a in ("cvm","bam"):
   co=c["coding"][a];v=co["proxy"]
   if v:
    r=read(X/"artifacts/depth"/a/c["id"]/"receipt.json");assert r["status"]=="PASS" and r["frozen_proxy_sha256"]==v["sha256"];depth=r["depth"]
   else:depth=None
   make(c,"wan","holdout",a,v,co["receipt"],depth);make(c,"eden","holdout",a,v,co["receipt"])
 for c in m["ablation"]:
  for a in m["arms"]:
   x=c["arms"][a];j=make(c,"eden","ablation",a,x["proxy"],x["receipt"]);j["p17_cpu_seconds"]=x["p17_cpu_seconds"];j["p17_cpu_ratio"]=x["cpu_ratio"]
 assert len(jobs)==120 and len(wan)==33 and len(eden)==81
 write(X/"configs/render_jobs.json",jobs);write(X/"configs/wan_jobs.json",wan);write(X/"configs/eden_jobs.json",eden)
 smoke=[j for j in wan+eden if j["smoke"]];assert len(smoke)==5;write(X/"configs/smoke_jobs.json",smoke)
 def renderer_task(phase,tid,card,renderer,js):
  f=X/"configs/renderer_slots"/(tid+".json");write(f,js)
  cmd=[X/"scripts/p4_env.sh","cvm","python","-B",X/"scripts/p19_fun_worker.py"] if renderer=="wan" else ["python3","-B",X/"scripts/p19_eden_batch.py"]
  return task(tid,card,cmd+["--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/renderer_groups"/(tid+".json"))
 st=[renderer_task("smoke","smoke_wan",4,"wan",[j for j in smoke if j["renderer"]=="wan"]),renderer_task("smoke","smoke_eden",5,"eden",[j for j in smoke if j["renderer"]=="eden"])]
 write(X/"configs/smoke_tasks.json",st)
 for renderer,js in (("wan",wan),("eden",eden)):
  ts=[renderer_task(renderer,f"{renderer}_slot_{i}",card,renderer,js) for i,card in enumerate(ALLOWED)]
  write(X/"configs"/(renderer+"_tasks.json"),ts)
 write(X/"reports/cpu_input_preparation.json",{"status":"PASS","at":now(),"planned_different_physical_outputs":114,"logical_slots":120,"no_new_coding":True,"smoke_case":smoke_pid,"smoke_outputs":5,"native_wan_no_control":12,"native_eden_no_control":"UNSUPPORTED_FIXED_RGB_CHECKPOINT","depth_maps":21,"first_frame_covers":81,"frozen_raw_prompt_all_arms":True,"no_mosaic_on_new_renderers":True})
 print("P19 prepared: 33 Wan, 81 Eden, 6 fixed CVM skips. Smoke",smoke_pid,flush=True)
if __name__=="__main__":main()
