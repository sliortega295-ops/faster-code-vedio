"""Continuation of the same frozen isolated closed-model jobs after draining the original 8-slot pool.
No duplicate initial/repair calls. Global concurrency is at most 12 including old in-flight jobs."""
import dispatch_coding as dc
from pathlib import Path
import json,os,time,concurrent.futures,collections
ROOT=dc.ROOT
split=dc.cd.load(ROOT/"configs/closed_partition.json");exclude=set(split["excluded_started_ids"]);oldpid=split["draining_parent_pid"];limit=split["total_concurrency"]
assert dc.cd.LOCAL
jobs=[j for j in dc.cd.load(ROOT/"configs/coding_jobs.json") if j["backbone"]=="closed"]
byid={j["id"]:j for j in jobs}
g=dc.gates();assert len(g)==24
def needed(j):return j["method"]!="spec" or not g[j["pilot"]].get("gate_pass",False)
def state(jid):
 p=ROOT/"reports/coding"/(jid+".json")
 if not p.exists():return None
 try:return dc.cd.load(p)
 except Exception:return None
def terminal(jid):
 r=state(jid)
 return bool(r and (r.get("status")=="FAIL" or (r.get("status")=="PASS" and r.get("render_prompt"))))
def old_alive():
 try:return Path(f"/proc/{oldpid}/stat").read_text().split(") ",1)[1][0]!="Z"
 except OSError:return False
active={};finished=set();targets=[j for j in jobs if needed(j)]
with concurrent.futures.ThreadPoolExecutor(max_workers=limit) as pool:
 while True:
  for jid,f in list(active.items()):
   if f.done():
    try:f.result()
    except Exception as e:print(jid,"partition outer error",repr(e),flush=True)
    active.pop(jid);finished.add(jid)
  old_active=sum(jid in byid and needed(byid[jid]) and not terminal(jid) for jid in exclude)
  if not old_alive():
   # An unexpectedly missing old receipt is a terminal transport failure, not a fresh sample.
   for jid in exclude:
    if jid not in byid or not needed(byid[jid]) or terminal(jid):continue
    r=state(jid) or {k:v for k,v in byid[jid].items() if k!="prompt"}
    r.update(status="FAIL",error="Original drained closed worker exited without terminal receipt; preserved partial attempts, no new initial sample",finished_at=dc.cd.now())
    dc.cd.publish(Path("reports/coding")/(jid+".json"),r)
   old_active=0
  for j in targets:
   jid=j["id"]
   if jid in exclude or jid in active or jid in finished or terminal(jid):continue
   if len(active)+old_active>=limit:break
   active[jid]=pool.submit(dc.run,j,g[j["pilot"]] if j["method"]=="spec" else None)
   print(dc.cd.now(),"partition start",jid,"old-active",old_active,"new-active",len(active),flush=True)
  if all(terminal(j["id"]) for j in targets) and not active:break
  time.sleep(2)
dc.cd.publish(Path("reports/p5_coding_done_closed.json"),dict(status="PASS",backbone="closed",terminal=len(targets),planned=len(jobs),early_stops=len(jobs)-len(targets),concurrency=limit,at=dc.cd.now()))
print("closed partition terminal",flush=True)
