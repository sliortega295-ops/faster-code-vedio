"""Remote read-only CPU collector. Output compact timing/usage evidence, not media or credentials."""
import json,csv,hashlib,os,collections
from pathlib import Path
P=Path.home()/"BAM4D_WORKSPACE/experiments/20261204-p9-cvm-medium12-cost"
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
ledger=list(csv.DictReader(open(P/"reports/p9_per_call_usage.csv")))
calls=[]
for r in ledger:
 p=Path(r["receipt"]);assert p.is_relative_to(P/"artifacts/coding") and p.name=="model_receipt.json" and sha(p)==r["sha256"]
 z=read(p)
 calls.append({"pilot":r["pilot"],"job":r["job"],"turn":r["turn"],"attempt":r["attempt"],"path":str(p),"sha256":r["sha256"],**{k:z.get(k) for k in ("started_at","finished_at","wall_seconds","status","finish_reason","usage","error","infrastructure_interruption","effective_policy","original_request_sha256")}})
jobs=[]
for p in sorted((P/"reports/coding").glob("*.json")):
 c=read(p);base=P/"artifacts/coding"/c["id"]
 check=base/"checkpoint.json";ck=read(check) if check.exists() else {}
 raw_renders=[]
 for f in sorted((base/"render_evidence").glob("*.json")):
  q=read(f);raw_renders.append({"receipt_path":str(f),"receipt_sha256":sha(f),**q})
 unrec=[str(f) for f in sorted((base/"turns").glob("turn_*/attempt_*")) if f.is_dir() and not (f/"model_receipt.json").is_file()]
 jobs.append({"pilot":c["pilot"],"job":c["id"],"final_checkpoint":{k:ck.get(k) for k in ("next_turn","active_wall_seconds","finished","source_sha256")},"raw_render_records":raw_renders,"unreceipted_attempts":unrec})
base=P/"artifacts/coding/p9__cvm__qwen__tc_count_0109"
turns=[]
def text_chars(m):
 v=m.get("content") or ""
 return len(v) if isinstance(v,str) else sum(len(x.get("text","")) for x in v if isinstance(x,dict))
for t in sorted((base/"turns").glob("turn_*")):
 p=t/"request.json"
 if not p.exists():continue
 req=read(p);msgs=req["messages"]
 ass=t/"assistant.json";tool_names=[]
 if ass.exists():
  q=read(ass).get("content") or ""
  try:tool_names=[v["name"] for v in json.loads(q[q.index("{"):]).get("tool_calls",[])]
  except (ValueError,KeyError):pass
 text=[(m.get("role"),text_chars(m)) for m in msgs]
 turns.append({"turn":t.name,"message_count":len(msgs),"text_chars":sum(b for a,b in text),"largest_text_messages":sorted(text,key=lambda x:x[1],reverse=True)[:5],"image_count":sum(x.get("type")=="image_url" for m in msgs if isinstance(m.get("content"),list) for x in m["content"] if isinstance(x,dict)),"compacted_prior_write_placeholders":sum(str(m.get("content","")).count("Prior source body retained on disk") for m in msgs if isinstance(m.get("content"),str)),"assistant_tool_names":tool_names,"request_sha256":sha(p)})
print(json.dumps({"calls":calls,"jobs":jobs,"failed_case_turns":turns,"scope":"read-only actual raw receipts; no request media copied; CPU only"},ensure_ascii=False))
