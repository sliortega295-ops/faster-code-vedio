"""Read-only final identity audit across all P18 phase leases."""
from common import *
from owned_process import ident
from gpu_helpers import snapshot,smi_card,readable,release_verified
def main():
 phases={};ids={};leased=set()
 receipts=[(p.stem.removesuffix("_cleanup"),p) for p in sorted((X/"reports").glob("*_cleanup.json")) if p.stem.startswith(("native","bam_gate","cvm","phase2","eval"))]
 receipts += [(str(p.relative_to(X/"reports")),p) for p in (X/"reports").glob("recovery_*/**/*_cleanup.json")]
 for n,p in receipts:
  if not p.exists():continue
  z=read(p);phases[n]={"status":z["status"],"sha256":sha(p),"leased":z["leased"]};leased.update(z["leased"])
  for i in z["own_identities"]:ids[(i["pid"],i["start"],i["uid"])]=i
 def live():return [z for key,z in ids.items() if (q:=ident(z["pid"])) and q.key==key]
 from gpu_helpers import DeviceSampler
 sampler=DeviceSampler(set(leased)) if leased else None
 deadline=time.monotonic()+90
 while True:
  ss={};errors={};owned_apps=[];foreign=[]
  # Prefer independent per-card CLI; a fresh NVML inventory may verify
  # cards whose external driver lock blocks the CLI, never infer zero.
  try:fresh=sampler.snapshot(wait=3) if sampler else {"gpus":[],"compute_apps":[]}
  except Exception:fresh={}
  for i in sorted(leased):
   try:s=smi_card(i)
   except Exception as e:
    try:fresh=sampler.snapshot(wait=3) if sampler else {}
    except Exception:fresh={}
    g=next((q for q in fresh.get("gpus",[]) if q["index"]==i),None)
    if g is None:errors[str(i)]=str(e);continue
    s={"source":"fresh NVML fallback after CLI timeout","at":fresh["at"],"gpus":[g],"compute_apps":[q for q in fresh["compute_apps"] if q["uuid"]==g["uuid"]]}
   ss[str(i)]=s
   for a in s["compute_apps"]:
    q=ident(a["pid"])
    if q and q.key in ids:owned_apps.append({"gpu":i,**a})
    elif q is None and any(k[0]==a["pid"] for k in ids):owned_apps.append({"gpu":i,**a,"stale_recorded_pid":True})
    else:foreign.append({"gpu":i,**a})
  zero={k:bool(not s["compute_apps"] and s["gpus"][0]["used_mib"]==0 and s["gpus"][0]["util_pct"]==0) for k,s in ss.items()}
  idle_clear=all(s["compute_apps"] or zero[k] for k,s in ss.items())
  own=not live() and not owned_apps
  ok=own and not errors and idle_clear
  if ok or time.monotonic()>=deadline:break
  time.sleep(1)
 phase_zero={str(i):[] for i in sorted(leased)}
 for n,p in receipts:
  if not p.exists():continue
  zz=read(p)
  for k,v in zz.get("final_smi",{}).items():
   gg=v["gpus"][0]
   if gg["used_mib"]==gg["util_pct"]==0 and not v["compute_apps"]:phase_zero.setdefault(k,[]).append({"phase":n,"receipt":str(p),"sha256":sha(p),"at":zz["at"]})
 rec={"status":"PASS" if ok else "FAIL","at":now(),"leased_cards":sorted(leased),"phases":phases,"all_own_processes_gone":not live(),"live_own":live(),"owned_compute_apps":owned_apps,"foreign_processes_never_signaled":True,"foreign_compute_apps_observed":foreign,"physical_zero_by_card":zero,"strict_all_leased_zero":len(zero)==len(leased) and all(zero.values()),"physical_zero_release_evidence_by_card":phase_zero,"smi":ss,"unreadable":errors,"recorded_identity_count":len(ids),"permanent_excluded":[0,6],"note":"PASS means all P18 identities/context gone and zero MiB/0% on leased cards without external compute applications. Occupancy by others after release is not disturbed."}
 write(X/"reports/cleanup.json",rec);print("P18 CLEANUP",rec["status"],"own",own,"foreign",len(foreign),flush=True);return int(not ok)
if __name__=="__main__":raise SystemExit(main())
