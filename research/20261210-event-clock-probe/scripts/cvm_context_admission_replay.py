#!/usr/bin/env python3
"""CPU-only context-admission preflight for the frozen CVM baseline.

No coder or GPU inference. Replays selected historical requests with the
actual model processor, retains original system/user and newest exchange,
and removes oldest images/exchanges only if the original request cannot
fit the *unchanged* 20,000-token output reserve and 65,536 context limit.
This is a candidate fairness repair, not a reproduced coding baseline.
"""
from pathlib import Path
import argparse,copy,json,base64,io,time,hashlib,sys
MAX_CONTEXT=65536;OUTPUT_RESERVE=20000;INPUT_LIMIT=MAX_CONTEXT-OUTPUT_RESERVE
MARKER={"role":"user","content":"Earlier completed tool exchanges were omitted only to fit the model context limit. Current task files and tool evidence remain on disk; inspect the current source or request a new preview if needed."}

def admit_history(messages,count,limit=INPUT_LIMIT):
 """Return exact original message objects if admitted; otherwise remove old
 image attachments before dropping complete old assistant/tool exchanges.
 The system and initial user request and final exchange are pinned.
 A tokenizer count must be supplied and validated for the actual service.
 """
 assert len(messages)>=2 and [m["role"]for m in messages[:2]]==["system","user"]
 original=count(messages)
 if original<=limit:return messages,{"status":"ADMIT_UNCHANGED","before":original,"after":original,"dropped_messages":0,"dropped_images":0}
 # Partition the history into whole exchanges starting at assistant turns.
 # Orphan user protocol feedback before the first assistant is an exchange too.
 starts=[i for i,m in enumerate(messages[2:],2) if m["role"]=="assistant"]
 if starts and starts[0]>2:starts.insert(0,2)
 if not starts or len(starts)<2:
  return None,{"status":"PINNED_CONTEXT_TOO_LARGE","before":original,"after":None,"dropped_messages":0,"dropped_images":0}
 working=list(messages);removed=0
 # Keep the original fixed-six-image compaction policy already applied by
 # CVM; now remove additional *old* images only when the actual tokens
 # exceed capacity. Never remove images from the newest exchange.
 for i in range(2,starts[-1]):
  c=working[i].get("content")
  if not isinstance(c,list):continue
  while any(x.get("type")=="image_url" for x in c):
   k=next(k for k,x in enumerate(c)if x.get("type")=="image_url")
   c=c[:k]+[{"type":"text","text":"(Older visual evidence omitted for context capacity; may request a fresh preview.)"}]+c[k+1:]
   working[i]={**working[i],"content":c};removed+=1
   n=count(working)
   if n<=limit:
    return working,{"status":"ADMIT_OLD_IMAGES_OMITTED","before":original,"after":n,"dropped_messages":0,"dropped_images":removed}
 for cut in starts[1:]:
  out=working[:2]+[copy.deepcopy(MARKER)]+working[cut:]
  n=count(out)
  if n<=limit:
   return out,{"status":"ADMIT_OLDEST_EXCHANGES_OMITTED","before":original,"after":n,"dropped_messages":cut-2,"dropped_images":removed,"retained_suffix_index":cut}
 return None,{"status":"PINNED_CONTEXT_TOO_LARGE","before":original,"after":None,"dropped_messages":0,"dropped_images":removed}

def tests():
 m=[{"role":"system","content":"s"},{"role":"user","content":"p"}]
 for _ in range(4):m.extend([{"role":"assistant","content":"x"*50},{"role":"user","content":"y"*50}])
 orig=copy.deepcopy(m);c=lambda a:sum(len(i["content"]) for i in a)
 a,r=admit_history(m,c,1000);assert a is m and r["dropped_messages"]==0
 a,r=admit_history(m,c,c(m)-10);assert a[:2]==m[:2] and a[-2:]==m[-2:] and r["after"]<=c(m)-10 and r["dropped_messages"]%2==0
 assert m==orig
 a,r=admit_history(m,c,1);assert a is None and r["status"]=="PINNED_CONTEXT_TOO_LARGE"
 return {"status":"PASS","checks":3}

def convert(m):
 from PIL import Image
 m=dict(m)
 if isinstance(m.get("content"),list):
  arr=[]
  for x in m["content"]:
   if x["type"]=="image_url":
    u=x["image_url"]["url"] if isinstance(x["image_url"],dict) else x["image_url"];assert u.startswith("data:image/")
    raw=base64.b64decode(u.split(",",1)[1],validate=True)
    arr.append({"type":"image","image":Image.open(io.BytesIO(raw)).convert("RGB")})
   else:
    assert x["type"]=="text",x["type"];arr.append(x)
  m["content"]=arr
 return m

def main():
 p=argparse.ArgumentParser()
 p.add_argument("--stage",type=Path)
 p.add_argument("--model",type=Path)
 p.add_argument("--unit-only",action="store_true")
 a=p.parse_args();u=tests()
 if a.unit_only:print(json.dumps(u));return
 assert a.stage and a.model
 from transformers import AutoProcessor
 proc=AutoProcessor.from_pretrained(a.model,local_files_only=True)
 rows=[];start=time.monotonic()
 for job in sorted((a.stage/"artifacts/coding").glob("*__cvm__qwen__*")):
  calls=[]
  for f in sorted((job/"turns").glob("*/attempt_*/model_receipt.json")):
   r=json.loads(f.read_text());calls.append((f,r))
  good=[(f,r)for f,r in calls if r["status"]=="PASS" and isinstance(r.get("usage",{}).get("input_tokens"),int)]
  bad=[(f,r)for f,r in calls if r["status"]!="PASS" and "maximum context length" in r.get("error","")]
  selected=[]
  if good:selected.append(("accepted_highest",*max(good,key=lambda z:z[1]["usage"]["input_tokens"])))
  if bad:selected.append(("first_context_rejection",*bad[0]))
  for kind,f,rc in selected:
   rq=f.parent.parent/"request.json";raw=rq.read_bytes()
   m=json.loads(raw)["messages"];eff=rc.get("effective_policy",{}).get("reasoning_effort","medium")
   # Decode images once and keep actual multimodal inputs, not guessed
   # chars/token. Remapping cached Python objects preserves template input.
   converted={id(x):convert(x)for x in m}
   def count(ms):
    z=proc.apply_chat_template([converted[id(x)]if id(x)in converted else convert(x) for x in ms],tokenize=True,add_generation_prompt=True,return_dict=True,reasoning_effort=eff)
    return len(z["input_ids"][0])
   admitted,receipt=admit_history(m,count)
   reference=rc.get("usage",{}).get("input_tokens")
   provider_exact=(receipt["before"]==reference) if kind=="accepted_highest" else None
   guard_ok=admitted is not None and receipt["after"]<=INPUT_LIMIT
   if receipt["before"]<=INPUT_LIMIT:guard_ok=guard_ok and admitted is m
   exact=(provider_exact and guard_ok) if kind=="accepted_highest" else (receipt["before"]>INPUT_LIMIT and guard_ok)
   row={"job":job.name,"turn":f.parent.parent.name,"kind":kind,"request_sha256":hashlib.sha256(raw).hexdigest(),"provider_input_tokens":reference,"reasoning_effort":eff,
         "image_parts":sum(sum(x.get("type")=="image_url"for x in y["content"])for y in m if isinstance(y.get("content"),list)),
         **receipt,"provider_token_count_exact":provider_exact,"historical_accepted_above_strict_reserve":kind=="accepted_highest" and receipt["before"]>INPUT_LIMIT,"guard_ok":guard_ok,"preflight_match":exact}
   if admitted is not None:assert admitted[:2]==m[:2] and admitted[-1]==m[-1]
   rows.append(row);print(job.name,kind,receipt,file=sys.stderr,flush=True)
 result={"status":"PASS_CPU_ADMISSION_PREFLIGHT"if rows and all(x["preflight_match"]for x in rows) else "FAIL_PRECHECK_MISMATCH",
         "unit_tests":u,"configured_service_context":MAX_CONTEXT,"output_reserve":OUTPUT_RESERVE,"input_token_limit":INPUT_LIMIT,"cpu_accepted_parity_n":sum(x["kind"]=="accepted_highest"and x["preflight_match"]for x in rows),
         "cpu_rejected_repair_n":sum(x["kind"]=="first_context_rejection"and x["preflight_match"]for x in rows),
         "rows":rows,"new_model_calls":0,"gpu_inference":0,"seconds":time.monotonic()-start,
         "limits":["Historical CPU processor token count, not live vLLM admission or new coding success.",
                   "Requests within the strict processed-token reserve are unmodified. Oversized requests omit old images/exchanges and retain pinned task/current final exchange. A historical accepted prompt may exceed this conservative bound; the original server did not enforce all 20000 requested output tokens against fully expanded multimodal inputs.",
                   "Same output reserve, tool/turn/refinement budget intended. Need new same-model baseline pilot with live admission check and actual latency before scientific comparison."]}
 print(json.dumps(result,indent=2))
if __name__=="__main__":main()
