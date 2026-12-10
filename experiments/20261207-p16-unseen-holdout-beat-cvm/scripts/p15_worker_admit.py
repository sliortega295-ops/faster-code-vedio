"""Strict pre-CUDA *fresh NVML* recheck for workers already admitted by the
controller's two nvidia-smi 0/0/no-PID samples. Avoid concurrent CLI driver-lock
timeouts during large H3 device moves. No change to parent admission or guard.
Unlocatable, nonzero, foreign, stale or unreadable device -> yield without CUDA.
"""
from common import *
from gpu_helpers import DeviceSampler,idle,readable
_S={}
def admit(card,allow_own=False,initial_proof=None):
 assert card in ALLOWED and os.environ.get("CUDA_VISIBLE_DEVICES")==str(card)
 if allow_own:
  assert initial_proof and card in {r["index"] for r in idle(initial_proof)}
  uuid0=next(r["uuid"] for r in idle(initial_proof) if r["index"]==card)
 else:uuid0=None
 if card not in _S:_S[card]=DeviceSampler({card})
 sampler=_S[card];end=time.monotonic()+55
 while time.monotonic()<end:
  try:s=sampler.snapshot(wait=5)
  except Exception as e:
   print(now(),"WAIT_BEFORE_CUDA_NVML_UNREADABLE",card,str(e),flush=True);time.sleep(.5);continue
  if not readable(s,card):time.sleep(.5);continue
  g=s["gpus"][0];apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
  if uuid0 and uuid0!=g["uuid"]:break
  if not apps and g["used_mib"]==0 and g["util_pct"]==0:return s
  foreign=[a for a in apps if a["pid"]!=os.getpid()]
  if foreign:break
  if allow_own and (apps or (g["used_mib"]<=16 and g["util_pct"]==0)):return s
  if not apps and g["used_mib"]<=16 and g["util_pct"]==0:time.sleep(.4);continue
  break
 print(now(),"YIELD_BEFORE_CUDA_NVML_NONIDLE",card,flush=True);raise SystemExit(75)
