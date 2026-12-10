from common import *
from gpu_helpers import *
import argparse,concurrent.futures
def guarded(cmd,card,log):
 s=snapshot();r=next(g for g in idle(s) if g["index"]==card)
 env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card),"CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
 with open(log,"w") as f:p=subprocess.Popen(cmd,cwd=X,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 peak=0;foreign=[];t=time.perf_counter();conflict=None;rc=None
 try:
  while p.poll() is None:
   sn=snapshot();apps=[a for a in sn["compute_apps"] if a["uuid"]==r["uuid"]]
   foreign=[a for a in apps if not ours(a["pid"],p.pid)]
   peak=max(peak,next(g["used_mib"] for g in sn["gpus"] if g["uuid"]==r["uuid"]))
   if foreign:
    conflict=dict(snapshot=sn,foreign=foreign,at=now());print("Yield GPU to foreign process",conflict,flush=True);break
   time.sleep(2)
  if conflict is None:rc=p.wait()
 finally:stop_child(p)
 if rc is None:rc=p.poll()
 return dict(conflict=conflict,returncode=rc,wall_seconds=time.perf_counter()-t,peak_mib=peak,pre=s,post=snapshot(),foreign=foreign)
def frames_hash(p,kind="video"):
 ff=D/"tools/bin/ffmpeg";out=subprocess.check_output([str(ff),"-v","error","-threads","4","-i",str(p),"-map","0:v:0" if kind=="video" else "0:a:0","-f","framemd5","-"])
 return hashlib.sha256(out).hexdigest()
def bench(mode,card):
 folder=X/"artifacts/perf"/mode;folder.mkdir(parents=True,exist_ok=True)
 pp=folder/"prompt.txt";pp.write_text("A single brightly colored sphere travels steadily across a clean floor.")
 j=dict(id="p5_perf_"+mode+"_cold",type=mode,method="perf",pilot="nonholdout_fixture",backbone="none",difficulty="timing",seed=42,steps=20,keep=5 if mode=="ref" else 0,prompt_path=str(pp),prompt_sha256=sha(pp))
 if mode=="ref":
  proxy=P2/"artifacts/proxies/B/spatial_d160/proxy.mp4";assert proxy.exists()
  c=dict(status="PASS",proxy=probe(proxy),augmented_prompt=dict(path=str(pp),sha256=sha(pp)))
  cp=folder/"cold_coding_stub.json";write(cp,c);j.update(coding_receipt=str(cp),perf_proxy=str(proxy))
 coldj=folder/"cold_job.json";write(coldj,j);cp=folder/"cold.mp4";cr=folder/"cold.json"
 cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/"+("pure_worker.py" if mode=="pure" else "ref_worker.py"),"--job",str(coldj),"--output",str(cp),"--receipt",str(cr)]
 if cr.exists() and read(cr).get("status")=="PASS":
  rc=read(folder/"cold_guard.json") if (folder/"cold_guard.json").exists() else dict(returncode=0,wall_seconds=read(cr)["wall_seconds"],reused_verified_cold_receipt=True)
 else:
  rc=guarded(cmd,card,X/"logs"/("perf_"+mode+"_cold.log"));write(folder/"cold_guard.json",rc);assert rc["returncode"]==0,read(cr)
 cold=read(cr);assert cold["status"]=="PASS"
 # Wait until driver context is fully released, do not touch the GPU if another owner takes it.
 for i in range(60):
  if card in [q["index"] for q in idle(snapshot())]:break
  time.sleep(2)
 attempt=str(int(time.time()));q=folder/("queue_"+attempt);q.mkdir(exist_ok=True);jobs=[]
 for i in (1,2):
  jj={**j,"id":f"p5_perf_{mode}_resident{i}","output":str(folder/f"resident{attempt}_{i}.mp4"),"receipt":str(folder/f"resident{attempt}_{i}.json")}
  jobs.append(jj)
 write(q/"batch_001.json",jobs);(q/"STOP").touch()
 cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/resident_h3.py","--mode",mode,"--card",str(card),"--queue",str(q),"--worker-id","perf_"+mode+"_"+attempt]
 rr=guarded(cmd,card,X/"logs"/("perf_"+mode+"_resident_"+attempt+".log"))
 ww=read(X/"reports/workers"/("perf_"+mode+"_"+attempt+".json"))
 receipts=[read(j["receipt"])["worker"] for j in jobs if Path(j["receipt"]).exists()]
 compare=[]
 for work in receipts:
  if work["status"]!="PASS":continue
  v=work["video"];a=cold["video"];px=frames_hash(v["path"]);px0=frames_hash(a["path"]);au=frames_hash(v["path"],"audio");au0=frames_hash(a["path"],"audio")
  meta=all(v[k]==a[k] for k in ("width","height","frames","fps","audio_streams"))
  compare.append(dict(resident=work["id"],video_decoded_exact=px==px0,audio_decoded_exact=au==au0,metadata_equal=meta,video_counts=[len(cold["step_trace"]),len(work["step_trace"])],scheduler_equal=work["scheduler"]==cold["scheduler"],hashes=[px0,px,au0,au]))
 ok=(rr["returncode"]==0 and len(compare)==2 and all(c["video_decoded_exact"] and c["audio_decoded_exact"] and c["metadata_equal"] and c["scheduler_equal"] for c in compare))
 res=dict(mode=mode,status="PASS" if ok else "FAIL",card=card,cold=cold,cold_guard=rc,resident=receipts,resident_guard=rr,resident_worker=ww,comparison=compare,raw_wall_speedup=2*rc["wall_seconds"]/rr["wall_seconds"] if rr["wall_seconds"] else None,amortized_per_video_seconds=rr["wall_seconds"]/2,steady_service_seconds=[r.get("service_seconds") for r in receipts],same_fixture=True)
 write(X/"reports"/("p5_perf_"+mode+".json"),res);print(mode,res["status"],res["raw_wall_speedup"],flush=True)
 return res
def main():
 a=argparse.ArgumentParser();a.add_argument("--pure-card",type=int,required=True);a.add_argument("--ref-card",type=int,required=True);z=a.parse_args()
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
  f={ex.submit(bench,m,c):m for m,c in (("pure",z.pure_card),("ref",z.ref_card))}
  for t in concurrent.futures.as_completed(f):
   try:t.result()
   except Exception as e:
    m=f[t];write(X/"reports"/("p5_perf_"+m+".json"),dict(status="FAIL",mode=m,error=err(e)));print(err(e)["traceback"],flush=True)
if __name__=="__main__":main()
