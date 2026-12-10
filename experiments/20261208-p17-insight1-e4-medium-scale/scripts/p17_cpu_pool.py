"""Polite CPU-only pool; fixed disjoint six-core affinity per slot, no CUDA."""
from common import *
from p17_contract import verify
import concurrent.futures as cf,argparse,queue,signal
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 p=argparse.ArgumentParser();p.add_argument("--smoke",action="store_true");p.add_argument("--workers",type=int,default=3);a=p.parse_args()
 m=verify();cpus=sorted(os.sched_getaffinity(0));n=a.workers;nc=min(6,len(cpus)//n);assert nc>=2
 # Distinct CPU sets, no changing other processes' affinity.
 slots=[cpus[i*nc:(i+1)*nc] for i in range(n)]
 prot={"status":"FROZEN","at":now(),"cpu_workers":n,"cores_per_worker":nc,"affinity_slots":slots,"nice":10,"arm_order":"scene-ID hashed deterministic permutation","samples":[0,18,35,53,70,88,105,123],"render_timing":"identical 3 warm frames; timed all124 RGB PNG capture+pipe+libx264 encode, separate ID audit; one fresh CPU browser per scene, reused across arms","source_sha256":{k:sha(X/"scripts"/k) for k in ("p17_cpu_render.py","p17_visual_extension.js","p17_cpu_pool.py","bam4d_v42_runtime.js")},"scenes_manifest_sha256":sha(X/"configs/p17_scenes_manifest.json"),"smoke":a.smoke}
 pp=X/"configs"/("p17_cpu_smoke_protocol.json" if a.smoke else "p17_cpu_protocol.json")
 if pp.exists():
  q=read(pp);assert q["source_sha256"]==prot["source_sha256"] and q["affinity_slots"]==slots
 else:write(pp,prot)
 sq=queue.Queue()
 for i in slots:sq.put(i)
 def one(r):
  cc=sq.get();pid=r["id"];log=X/"logs"/(("cpu_smoke_" if a.smoke else "cpu_")+pid+".log")
  try:
   cmd=["nice","-n","10","taskset","-c",",".join(map(str,cc)),str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/p17_cpu_render.py"),"--scene",pid]+(["--smoke"] if a.smoke else [])
   with log.open("a") as f:q=subprocess.run(cmd,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1"},stdout=f,stderr=subprocess.STDOUT,cwd=X)
   print(now(),"CPU_JOB",pid,q.returncode,flush=True)
   return {"scene":pid,"returncode":q.returncode,"cpu_affinity":cc}
  finally:sq.put(cc)
 with cf.ThreadPoolExecutor(max_workers=n) as pool:ys=list(pool.map(one,m["rows"]))
 z={"status":"PASS" if all(v["returncode"]==0 for v in ys) else "FAIL","at":now(),"smoke":a.smoke,"results":ys}
 write(X/"reports"/("cpu_smoke_pool.json" if a.smoke else "cpu_render_pool.json"),z);print(z["status"],flush=True);return int(z["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
