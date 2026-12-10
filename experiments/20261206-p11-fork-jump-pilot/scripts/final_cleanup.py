from common import *
from gpu_helpers import snapshot,smi_card,release_verified
from owned_process import ident
def main():
 records=[load(X/"reports"/n) for n in ("part_a_cleanup.json","part_b_eval_cleanup.json")];rr=[r for r in records if r]
 ids={ (x["pid"],x["start"],x["uid"]):x for r in rr for x in r.get("own_identities",[])}
 def live():return [x for (pid,start,uid),x in ids.items() if (q:=ident(pid)) and (q.pid,q.start,q.uid)==(pid,start,uid)]
 leased=set(i for r in rr for i in r.get("leased",[]));ok=False;ss=None;final={};deadline=time.monotonic()+60
 while time.monotonic()<deadline:
  try:
   ss=snapshot();final={str(i):smi_card(i) for i in leased};pids={pid for (pid,st,uid),x in ids.items() if (q:=ident(pid)) is None or (q.start,q.uid)==(st,uid)}
   ok=all(r["status"]=="PASS" for r in rr) and bool(rr) and not live() and release_verified(ss,leased,pids) and all(release_verified(s,{int(i)},pids) for i,s in final.items())
   if ok:break
  except Exception as e:print(str(e)[:300],flush=True)
  time.sleep(2)
 # Separate external usage from the stage's process-release proof.
 z=dict(status="PASS" if ok else "FAIL",at=now(),leased=sorted(leased),own_identities=len(ids),live_owned=live(),final_nvml=ss,final_smi=final,stage_receipts=rr,excluded=[0,6],note="No P11 context/PID. Each leased card without external PID is exactly zero MiB and zero util; excluded/foreign jobs never signaled.")
 write(X/"reports/cleanup.json",z);print("P11 CLEANUP",z["status"],z["leased"],flush=True);return int(not ok)
if __name__=="__main__":raise SystemExit(main())
