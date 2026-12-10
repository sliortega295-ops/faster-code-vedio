from common import *
from gpu_helpers import DeviceSampler
import contextlib,threading,fcntl
def good(j):
 z=load(j["receipt"])
 if z.get("status")!="PASS":return False
 v=z["worker"]["video"];assert sha(v["path"])==v["sha256"] and v["path"]==j["output"]
 assert z["worker"]["seed"]==42 and z["worker"]["raw_prompt_sha256"]==j["prompt_sha256"]
 if j["renderer"]=="wan":assert (v["width"],v["height"],v["frames"],v["fps"])==(832,480,81,16.) and z["worker"]["actual_steps"]==50
 else:assert (v["width"],v["height"],v["frames"],v["fps"])==(1280,704,121,24.)
 return True
def terminal(j):return good(j) or load(j["receipt"]).get("status") in ("SKIP","FAIL_FINAL")
@contextlib.contextmanager
def claim(j):
 p=X/"logs/render_claims"/(j["id"]+".lock");p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("a") as f:
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:yield False;return
  yield not terminal(j)
def attempt(j):
 d=X/"reports/attempts"/j["id"];d.mkdir(parents=True,exist_ok=True)
 p=Path(j["receipt"]);old=load(p)
 if old.get("status")=="FAIL":
  # Preserve all bounded technical attempts; no valid output ever selected away.
  p.rename(d/(str(time.time_ns())+".json"))
 n=len(list(d.glob("*.json")))
 if n>=2:
  write(p,{**old,"status":"FAIL_FINAL","reason":"two terminal technical attempts; no successful result replaced"});return None
 out=Path(j["output"])
 if out.exists() or out.is_symlink():
  out.rename(out.with_name(out.stem+f".interrupted_{time.time_ns()}.mp4"))
 return n+1
class Peak:
 def __init__(self,card):
  self.sampler=DeviceSampler({card});self.card=card;self.peak=0;self.errors=0;self.samples=0;self.stop=threading.Event();self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
 def loop(self):
  while not self.stop.is_set():
   try:
    z=self.sampler.snapshot(wait=1.5);g=next(x for x in z["gpus"] if x["index"]==self.card);self.peak=max(g["used_mib"],self.peak);self.samples+=1
   except Exception:self.errors+=1
   self.stop.wait(.5)
 def finish(self):
  self.stop.set();self.thread.join(3);return {"max_vram_mib":self.peak if self.samples else None,"nvml_peak_samples":self.samples,"nvml_read_errors":self.errors}
