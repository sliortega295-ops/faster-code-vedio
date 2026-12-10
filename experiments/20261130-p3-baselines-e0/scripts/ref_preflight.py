from common import *
from restricted_exec import reserve_gpu
from gpu_helpers import snapshot,ours,stop_child
import signal
g,minor,res,before=reserve_gpu()
rec={"at":now(),"gpu":g,"before":before};f=X/"reports/ref2va_video_only_preflight.json"
try:
 env={**os.environ,"CUDA_VISIBLE_DEVICES":str(g["index"]),"CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
 cmd=["bash",str(X/"scripts/p3_env.sh"),"cvm","python",str(X/"scripts/ref_worker.py"),"--smoke","--output",str(X/"artifacts/ref_preflight/candidate.mp4"),"--receipt",str(f)]
 with (X/"logs/ref2va_video_only_worker.log").open("w") as l:p=subprocess.Popen(cmd,cwd=X,env=env,stdout=l,stderr=subprocess.STDOUT,start_new_session=True)
 peak=0
 while p.poll() is None:
  s=snapshot();peak=max(peak,next(q["used_mib"] for q in s["gpus"] if q["uuid"]==g["uuid"]))
  foreign=[v for v in s["compute_apps"] if v["uuid"]==g["uuid"] and not ours(v["pid"],p.pid)]
  if foreign:rec["foreign_conflicts"]=foreign;stop_child(p);break
  time.sleep(1)
 rec.update(returncode=p.wait(),peak_vram_mib=peak)
finally:
 write(res,{"active":False,"gpu":g["index"],"at":now()})
 rec["postflight"]=snapshot();write(X/"reports/ref_preflight_schedule.json",rec)
