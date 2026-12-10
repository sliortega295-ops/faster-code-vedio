from coding_model import *
import collections
def safe_events(path):
 for line in path.open():
  try:yield json.loads(line)
  except ValueError:continue
def main():
 contexts={}
 for base in (ROOT/"local_codex_runtime").glob("*"):
  for f in (base/"home/sessions").glob("**/*.jsonl"):
   thread=None;ctx=[]
   for q in safe_events(f):
    typ=q.get("type");payload=q.get("payload") or {}
    if typ=="session_meta":thread=payload.get("id")
    if typ=="turn_context":ctx.append({k:payload.get(k) for k in ("model","model_provider","effort","reasoning_effort") if payload.get(k) is not None})
   if thread:contexts[thread]={"runtime_id":base.name,"models":ctx}
 rows=[]
 for job in (ROOT/"artifacts/coding").glob("p45__full__closed__*"):
  for ev in job.rglob("events.jsonl"):
   r=ev.parent/"model_receipt.json"
   if not r.exists():continue
   z=load(r);events=list(safe_events(ev));th=[q.get("thread_id") for q in events if q.get("type")=="thread.started"];d=[q for q in events if q.get("type")=="turn.completed"]
   native=[q["item"]["type"] for q in events if q.get("type") in ("item.started","item.completed","item.updated") and q.get("item",{}).get("type") in ("command_execution","file_change","mcp_tool_call","web_search","collab_tool_call","browser_use","dynamic_tool_call")]
   models=[contexts[t] for t in th if t in contexts];u=d[-1]["usage"] if d else None
   rows.append({"job":job.name,"relative_event_path":str(ev.relative_to(ROOT)),"status":z.get("status"),"thread_ids":th,"session_context":models,"unexpected_native_tools":native,"raw_usage":u,"events_sha256":h(ev.read_bytes()),"isolation":z.get("isolation")})
 allthreads=[t for r in rows for t in r["thread_ids"]]
 result={"at":now(),"calls":len(rows),"unique_thread_ids":len(set(allthreads)),"thread_ids_observed":len(allthreads),"unexpected_native_count":sum(len(r["unexpected_native_tools"]) for r in rows),"closed_model_context_counts":dict(collections.Counter(c.get("model","missing") for r in rows for m in r["session_context"] for c in m["models"])),"all_turns_distinct":len(set(allthreads))==len(allthreads),"rows":rows}
 save(ROOT/"reports/closed_session_audit.json",result)
 print({k:v for k,v in result.items() if k!="rows"})
if __name__=="__main__":main()
