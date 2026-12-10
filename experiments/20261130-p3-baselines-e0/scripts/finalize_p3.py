from common import *
from gpu_helpers import snapshot
import collections,socket
jobs=read(X/"configs/render_jobs.json");m=read(X/"configs/pilot_20_manifest.json")
assert sha(X/"configs/pilot_20_manifest.json")=="84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89"
r={"started_at":now(),"checks":{},"repositories":{},"final_snapshot":snapshot()}
for name in ("CodeVideoModel","EdenLive","MiniMax-H3","Coda"):
 p=D/"repos"/name
 def git(*args):return subprocess.check_output(["git","-C",str(p),*args],text=True).strip()
 r["repositories"][name]={"commit":git("rev-parse","HEAD"),"status_porcelain":git("status","--porcelain"),"diff_clean":subprocess.run(["git","-C",str(p),"diff","--quiet","HEAD","--"]).returncode==0}
r["checks"]["upstream_repos_clean"]=all(not q["status_porcelain"] and q["diff_clean"] for q in r["repositories"].values())
r["checks"]["pilot_entries_unchanged"]=all(sha(q["prompt_path"])==q["prompt_sha256"] and sha(q["entry_path"])==q["entry_sha256"] for q in m["rows"])
services={}
for name in ("qwen_service","qwen_coding_service","qwen_coding2_service","qwen_dispatch","qwen_coding_policy","qwen_coding_policy_v2","qwen_coding_policy_v3","qwen_coding_policy_v4","qwen_coding_policy_v5"):
 f=X/"reports"/(name+".json")
 if f.exists():
  q=read(f);port=q.get("port");listen=False
  if port:
   with socket.socket() as sk:sk.settimeout(1);listen=sk.connect_ex(("127.0.0.1",int(port)))==0
  services[name]={"status":q.get("status"),"port":port,"listening":listen,"remaining_own_compute":q.get("remaining_own_compute",[]),"foreign_conflicts":q.get("foreign_conflicts",[])}
r["services"]=services
r["checks"]["all_own_qwen_services_stopped"]=bool(services) and all(q["status"] in ("PASS","FAIL") and not q["listening"] and not q["remaining_own_compute"] for q in services.values())
r["checks"]["private_endpoints_unlinked"]=not any((X/"configs"/f).exists() for f in ("qwen_endpoint.json","qwen_coding_endpoint.json","qwen_coding2_endpoint.json"))
# Detect only this experiment's actual GPU pids, not other users' jobs.
own=[]
for a in r["final_snapshot"]["compute_apps"]:
 try:
  cmd=Path(f"/proc/{a['pid']}/cmdline").read_bytes().replace(b"\x00",b" ").decode(errors="replace")
  cwd=os.readlink(f"/proc/{a['pid']}/cwd")
 except OSError:continue
 if str(X) in cmd or str(X) in cwd:own.append({**a,"cmd":cmd})
r["own_remaining_gpu_processes"]=own;r["checks"]["own_gpu_released"]=not own
r["active_reservations"]=[]
for f in (X/"configs").glob("gpu_reservation_*.json"):
 q=read(f)
 if q.get("active"):r["active_reservations"].append({"file":str(f),**q})
r["checks"]["no_active_p3_reservation"]=not r["active_reservations"] and not read(X/"configs/qwen_reservation.json").get("active")
states={"pure":collections.Counter(),"ref":collections.Counter(),"evaluation":collections.Counter(),"coding":collections.Counter()}
for j in jobs:
 id=j["id"];p=X/"reports/runs"/(id+".json");g=read(p) if p.exists() else {"status":"NOT_RUN"};states[j["type"]][g["status"]]+=1
 p=X/"reports/evaluation"/(id+".json");e=read(p) if p.exists() else {"status":"NOT_RUN"};states["evaluation"][e["status"]]+=1
 if j["type"]=="ref":
  p=X/"reports/coding"/(id+".json");c=read(p) if p.exists() else {"status":"NOT_RUN"};states["coding"][c["status"]]+=1
r["experiment_states"]={k:dict(v) for k,v in states.items()}
r["checks"]["jobs_terminal"]=set(states["pure"]) <= {"PASS","FAIL"} and set(states["ref"]) <= {"PASS","FAIL","SKIP"} and set(states["coding"]) <= {"PASS","FAIL","BLOCKED","NOT_RUN_FINAL"}
gdone=read(X/"reports/generation_done.json") if (X/"reports/generation_done.json").exists() else {}
r["checks"]["generation_controller_terminated"]=gdone.get("done") is True
audit=X/"reports/closed_session_audit.json"
if audit.exists():
 c=read(audit);r["closed_session_audit"]={"calls":c["calls"],"all_turns_distinct":c["all_turns_distinct"],"unexpected_native_count":c["unexpected_native_count"],"closed_model_context_counts":c["closed_model_context_counts"]}
 r["checks"]["closed_isolation_audit_pass"]=c["all_turns_distinct"] and c["unexpected_native_count"]==0 and set(c["closed_model_context_counts"])=={"gpt-6.2-astra"}
else:r["checks"]["closed_isolation_audit_pass"]=False
r["finished_at"]=now();r["status"]="PASS" if all(r["checks"].values()) else "FAIL"
write(X/"reports/p3_finalization.json",r);print(json.dumps({"status":r["status"],"checks":r["checks"],"states":r["experiment_states"],"remaining_own":own},ensure_ascii=False,indent=2))
