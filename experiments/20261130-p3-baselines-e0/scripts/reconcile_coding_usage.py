from common import *
from collections import Counter
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
def qwen_exact(b):
 u=b.get("usage") or {};pd=u.get("prompt_tokens_details") or {};cd=u.get("completion_tokens_details") or {};ch=(b.get("choices") or [{}])[0];msg=ch.get("message",{});tokens=ch.get("token_ids")
 reason=cd.get("reasoning_tokens");basis="provider field"
 if reason is None and isinstance(tokens,list):
  start,end=248068,248069;prefix=b.get("prompt_token_ids") or []
  if end in tokens:
   i=tokens.index(end);j=tokens.index(start)+1 if start in tokens[:i] else 0;reason=i-j;basis="raw generated ids before </think>, delimiter excluded"
  elif (msg.get("reasoning") or msg.get("reasoning_content")) and not msg.get("content") and (start in prefix[-5:] or start in tokens):
   first=tokens.index(start)+1 if start in tokens else 0;reason=len(tokens)-first;basis="reason-only raw ids, prompt/open delimiter confirmed, truncation before </think>"
  elif not (msg.get("reasoning") or msg.get("reasoning_content")) and isinstance(msg.get("content"),str) and end in prefix[-5:]:
   reason=0;basis="prompt closed thinking block; no reason content"
 return {"input_tokens":u.get("prompt_tokens"),"cached_input_tokens":pd.get("cached_tokens"),"output_tokens":u.get("completion_tokens"),"reasoning_tokens":reason,"basis":basis,"raw_output_ids":len(tokens) if isinstance(tokens,list) else None}
def codex_exact(path):
 events=[]
 for ln in path.open():
  try:events.append(json.loads(ln))
  except ValueError:pass
 d=[q for q in events if q.get("type")=="turn.completed"];thread=[q.get("thread_id") for q in events if q.get("type")=="thread.started"]
 if not d:return {},thread
 u=d[-1]["usage"]
 return {"input_tokens":u.get("input_tokens"),"cached_input_tokens":u.get("cached_input_tokens"),"output_tokens":u.get("output_tokens"),"reasoning_tokens":u.get("reasoning_output_tokens"),"basis":"raw codex turn.completed event"},thread
def main():
 pol={}
 for log in (X/"logs").glob("qwen_coding_policy*.jsonl"):
  for l in log.open():
   try:
    q=json.loads(l)
    if q.get("response_id"):pol[q["response_id"]]=q
   except ValueError:pass
 for f in sorted((X/"reports/coding").glob("e0__*.json")):
  c=read(f);id=c["id"];backbone=c["backbone"];base=X/"artifacts/coding"/id;calls=[]
  for hpath in sorted(base.rglob("model_receipt.json")):
   rec=read(hpath);p=hpath.parent;u={};extra={}
   if backbone=="qwen" and (p/"response.json").exists():
    r=read(p/"response.json");b=r.get("body")
    if r.get("http_status")==200 and isinstance(b,dict):
     u=qwen_exact(b);extra={"response_id":b.get("id"),"effective_policy":pol.get(b.get("id"),{}).get("effective_policy",{"reasoning_effort":"xhigh","temperature":0.2})}
   if backbone=="closed" and (p/"events.jsonl").exists():
    u,threads=codex_exact(p/"events.jsonl");extra={"thread_ids":threads}
   calls.append({"path":str(hpath),"status":rec.get("status"),"usage":u,"wall_seconds":rec.get("wall_seconds"),**extra})
  totals={}
  known=[q for q in calls if q["usage"]]
  for k in FIELDS:
   v=[q["usage"].get(k) for q in known]
   totals[k]=sum(v) if v and all(type(x)==int for x in v) else None
   totals[k+"_known_turns"]=sum(type(x)==int for x in v);totals[k+"_known_sum"]=sum(x for x in v if type(x)==int)
  phase={}
  for q in calls:
   eff=q.get("effective_policy",{});key="codex_xhigh" if backbone=="closed" else "qwen_low_length_fallback" if eff.get("reasoning_effort")=="low" else "qwen_medium_json" if eff.get("response_format") else "qwen_medium" if eff.get("reasoning_effort")=="medium" else "qwen_initial_xhigh_or_unknown"
   a=phase.setdefault(key,{"calls":0,"failed":0,"known_tokens":{k:0 for k in FIELDS},"known_turns":{k:0 for k in FIELDS}})
   a["calls"]+=1;a["failed"]+=int(q["status"]!="PASS")
   for k in FIELDS:
    v=q["usage"].get(k)
    if type(v)==int:a["known_tokens"][k]+=v;a["known_turns"][k]+=1
  result={"id":id,"at":now(),"policy_phase_breakdown":phase,"attempted_model_calls":len(calls),"successful_model_calls":sum(q["status"]=="PASS" for q in calls),"usage_reported_calls":len(known),
   "model_error_calls":sum(q["status"]!="PASS" for q in calls),"model_seconds_sum":sum(q.get("wall_seconds") or 0 for q in calls),"tokens":totals,
   "reasoning_count_bases":sorted({q["usage"].get("basis","unknown") for q in known}),"calls":calls,
   "complete_usage":all(totals[k+"_known_turns"]==len(calls) for k in FIELDS),"note":"Raw provider return data only. Any missing usage fields are null, not estimated. Totals over reported calls; see coverage."}
  write(X/"reports/token_audit"/(id+".json"),result)
  print(id,len(calls),totals["input_tokens"],totals["output_tokens"],totals["reasoning_tokens"],result["complete_usage"])
if __name__=="__main__":main()
