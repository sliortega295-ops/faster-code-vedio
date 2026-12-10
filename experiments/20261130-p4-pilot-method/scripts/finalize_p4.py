from common import *
from gpu_helpers import snapshot
import socket,collections
J=read(X/"configs/render_jobs.json");C=read(X/"configs/coding_jobs.json");F=read(X/"configs/p4_protocol.json");R=X/"reports"
def opt(p):return read(p) if Path(p).exists() else {}
r={"started_at":now(),"checks":{},"repositories":{},"services":{}}
for name,old in F["repos"].items():
 p=D/"repos"/name
 c=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
 status=subprocess.check_output(["git","-C",str(p),"status","--porcelain"],text=True).strip()
 r["repositories"][name]={"commit":c,"clean":not bool(status),"same_commit":c==old["commit"],"status":status}
r["checks"]["upstream_clean"]=all(q["clean"] and q["same_commit"] for q in r["repositories"].values())
r["checks"]["frozen_inputs"]=sha(X/"configs/pilot_20_manifest.json")==F["pilot_manifest_sha256"] and sha(X/"configs/coding_jobs.json")==F["jobs_sha256"] and sha(X/"configs/render_jobs.json")==F["render_jobs_sha256"] and sha(X/"configs/evaluation_adapter.json")==F["evaluation_adapter_sha256"]
m=read(X/"configs/pilot_20_manifest.json");r["checks"]["pilot_prompt_and_entries_unchanged"]=all(sha(p["prompt_path"])==p["prompt_sha256"] and sha(p["entry_path"])==p["entry_sha256"] for p in m["rows"])
# Source amendments are restricted to the two observed startup path issues (or explicitly recorded technical changes).
allowed={k:{v} for k,v in F["sources"].items()}
def change(path,file):
 q=opt(X/"configs"/file)
 if q and q.get("old_sha256") in allowed.get(path,set()):allowed[path].add(q["new_sha256"])
change("scripts/coding_driver.py","p4_prelaunch_transport_amendment.json")
change("scripts/qwen_service.py","p4_qwen_startup_amendment.json")
for f in (X/"configs").glob("p4_runtime_amendment_*.json"):
 q=read(f)
 for a in q.get("sources",[]):
  k=a["path"]
  if a["old_sha256"] in allowed.get(k,set()):allowed[k].add(a["new_sha256"])
r["source_mismatches"]=[k for k,v in allowed.items() if sha(X/k) not in v]
r["checks"]["frozen_sources_or_recorded_transport_amendment"]=not r["source_mismatches"]
def listening(port):
 if not port:return False
 with socket.socket() as s:s.settimeout(1);return s.connect_ex(("127.0.0.1",int(port)))==0
for f in (R/"qwen_services").glob("*.json"):
 q=read(f);r["services"][f.stem]={"status":q["status"],"port":q.get("port"),"listening":listening(q.get("port")),"remaining_own_compute":q.get("remaining_own_compute",[]),"foreign_conflicts":q.get("foreign_conflicts",[])}
q=opt(R/"qwen_router.json")
r["services"]["router"]={"status":q.get("status"),"port":q.get("port"),"listening":listening(q.get("port")),"remaining_own_compute":[]}
r["checks"]["all_owned_services_stopped"]=all(q["status"] in ("PASS","FAIL") and not q["listening"] and not q["remaining_own_compute"] for q in r["services"].values())
r["checks"]["private_endpoints_removed"]=not (X/"configs/qwen_endpoint.json").exists() and not list((X/"configs/qwen_endpoints").glob("*.json"))
r["active_reservations"]=[str(p) for p in (X/"configs").glob("gpu_reservation_*.json") if read(p).get("active")]
r["checks"]["no_active_reservations"]=not r["active_reservations"]
s=snapshot();own=[]
for a in s["compute_apps"]:
 try:
  pid=a["pid"];cmd=Path(f"/proc/{pid}/cmdline").read_bytes();cwd=os.readlink(f"/proc/{pid}/cwd")
  if str(X).encode() in cmd or str(X) in cwd:own.append(a)
 except OSError:pass
r["gpu_snapshot"]=s;r["own_gpu_compute"]=own;r["checks"]["own_gpu_released"]=not own
cs={c["id"]:opt(R/"coding"/(c["id"]+".json")).get("status","NOT_RUN") for c in C}
rs={j["id"]:opt(R/"runs"/(j["id"]+".json")).get("status","NOT_RUN") for j in J}
es={j["id"]:opt(R/"evaluation"/(j["id"]+".json")).get("status","NOT_RUN") for j in J}
r["states"]={k:dict(collections.Counter(v.values())) for k,v in (("coding",cs),("render",rs),("evaluation",es))}
r["checks"]["jobs_terminal"]=set(cs.values())<={"PASS","FAIL","BLOCKED"} and set(rs.values())<={"PASS","FAIL","SKIP"} and all(rs[j]!="PASS" or es[j] in ("PASS","FAIL") for j in rs)
r["checks"]["controller_terminal"]=opt(R/"controller.json").get("status") in ("PASS","PARTIAL") and opt(R/"generation_done.json").get("done") is True
a=opt(R/"closed_session_audit.json");r["closed_session_audit"]={k:v for k,v in a.items() if k!="rows"}
r["checks"]["closed_isolation"]=bool(a) and a["unexpected_native_count"]==0 and a["all_turns_distinct"] and set(a["closed_model_context_counts"])=={"gpt-6.2-astra"}
# Inspect exact saved message structure, not merely a claimed switch.
audit=[];problems=[]
try:
 from tokenizers import Tokenizer
 tokenizer=Tokenizer.from_file(str(D/"models/Qwen3.8-27B/tokenizer.json"))
except ImportError:
 tokenizer=None;problems.append("final audit requires validated cvm env tokenizer")
for c in C:
 base=X/"artifacts/coding"/c["id"];turns=base/"turns";rep=sorted(turns.glob("repair*/messages.json"));visual=list(turns.glob("visual/messages.json"));counts=[]
 if len(rep)>3 or len(visual)>1:problems.append(c["id"]+" repair/visual budget")
 for f in rep:
  q=read(f);counts.append(len(q))
  try:
   last=json.loads(q[-1]["content"]);assert set(last)=={"task","prompt","current_ir","diagnostics"} and last["prompt"]==c["prompt"]
   if c["variant"]!="history":assert len(q)==2 and q[0]["role"]=="system"
   if tokenizer is not None:assert len(tokenizer.encode(json.dumps(last["diagnostics"],ensure_ascii=False,separators=(",",":")),add_special_tokens=False).ids)<300
  except (AssertionError,ValueError,KeyError,TypeError):problems.append(c["id"]+" message contract")
 if c["variant"]=="history" and any(b<=a for a,b in zip(counts,counts[1:])):problems.append(c["id"]+" history did not grow")
 if c["initial_source"] and (base/"initial.json").exists():
  a=read(base/"initial.json");b=read(X/"artifacts/coding"/c["initial_source"]/"initial.json")
  if a["text"]!=b["text"]:problems.append(c["id"]+" initial reuse mismatch")
 for f in base.glob("validation_*/validation.json"):
  v=read(f)
  if v.get("diagnostic_tokens",0)>=300:problems.append(c["id"]+" diagnostic token overflow")
 audit.append({"id":c["id"],"variant":c["variant"],"repair_message_counts":counts,"visual_checks":len(visual),"initial_source":c["initial_source"]})
r["method_audit"]={"rows":audit,"problems":problems}
r["checks"]["method_message_contract"]=not problems
r["checks"]["smoke_pass"]=read(R/"bam_smoke.json")["status"]=="PASS"
r["status"]="PASS" if all(r["checks"].values()) else "FAIL";r["finished_at"]=now();write(R/"p4_finalization.json",r)
print(json.dumps({"status":r["status"],"checks":r["checks"],"states":r["states"],"own_gpu_compute":own,"source_mismatches":r["source_mismatches"],"audit_problems":problems},ensure_ascii=False,indent=2))
