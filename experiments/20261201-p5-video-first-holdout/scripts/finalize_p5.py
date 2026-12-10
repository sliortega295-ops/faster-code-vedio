from common import *
from gpu_helpers import snapshot
import collections
R=X/"reports";M=read(X/"configs/p5_manifest.json");J=read(X/"configs/render_jobs.json")
P45=D/"experiments/20261201-p4_5-bam4d-v2";checks={};details={}
def c(n,b,d=None):checks[n]=bool(b);details[n]=d
c("manifest_hash_preserved",sha(X/"configs/p5_manifest.json")==read(X/"configs/p5_runtime_sources.json")["frozen_manifest_sha256"])
old=read(D/"experiments/20261130-p3-baselines-e0/configs/pilot_20_manifest.json")["rows"]
norm=lambda x:" ".join(__import__("re").findall(r"\w+",x.lower()))
c("no_old_ids_or_text",not ({r["id"] for r in old}&{r["id"] for r in M["rows"]}) and not ({norm(r["prompt"]) for r in old}&{norm(r["prompt"]) for r in M["rows"]}))
hash_errors=[]
for r in M["rows"]:
 for f,k in (("prompt_path","prompt_sha256"),("entry_path","entry_sha256")):
  if f in r and sha(r[f])!=r[k]:hash_errors.append(r["id"]+":"+f)
c("selected_files_frozen",not hash_errors,hash_errors)
src_errors=[]
for r in M["rows"]:
 try:
  if sha(r["source_file"])!=r["source_sha256"]:src_errors.append(r["id"])
 except Exception:src_errors.append(r["id"])
c("source_dataset_bytes_frozen",not src_errors,src_errors)
try:
 wr=subprocess.run(["sha256sum","-c",str(X/"configs/objective_weights.sha256")],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 c("objective_weights_hash_verified",wr.returncode==0,wr.stdout)
except Exception as e:c("objective_weights_hash_verified",False,str(e))
bad=[]
for f,h in M["generation"]["core_source_hashes"].items():
 if sha(X/f)!=h or sha(P45/f)!=h:bad.append(f)
c("v2_exact_bytes",not bad,bad)
c("p45_finalization_unchanged",sha(P45/"reports/p4_5_finalization.json")==M["generation"]["p45_finalization_sha256"])
repos={}
for p in [D/"repos"/n for n in ("CodeVideoModel","EdenLive","MiniMax-H3","Coda")]+[D/"datasets"/n for n in ("CodeVideoBench","VGIF-Bench","PhyGenBench","T2V-CompBench")]:
 try:
  status=subprocess.check_output(["git","-C",str(p),"status","--porcelain"],text=True,stderr=subprocess.STDOUT).strip();head=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip();repos[p.name]={"status":status,"commit":head}
 except Exception as e:repos[p.name]={"error":str(e)}
c("upstream_clean",all("status" in repos[n] and not repos[n]["status"] for n in ("CodeVideoModel","EdenLive","MiniMax-H3","Coda")),repos)
c("compbench_checkout_clean",repos["T2V-CompBench"].get("status")=="" and repos["T2V-CompBench"].get("commit")==M["sources"]["T2V-CompBench"]["commit"])
gates={r["id"]:read(R/"gates"/(r["id"]+".json")) for r in M["rows"] if (R/"gates"/(r["id"]+".json")).exists()}
c("all_gate_decisions_bounded",len(gates)==24 and all(g["failure_diff_tokens"]<200 and len(g["failure_diff"].encode())<=600 for g in gates.values()),dict(count=len(gates)))
runs={j["id"]:read(j["receipt"]) for j in J if Path(j["receipt"]).exists()}
c("matrix_terminal",len(runs)==120 and all(r["status"] in ("PASS","FAIL","SKIP") for r in runs.values()),dict(collections.Counter(r["status"] for r in runs.values())))
alias_errors=[];vid_errors=[];eval_missing=[];objective_missing=[];unique={};leak_errors=[]
for j in J:
 r=runs.get(j["id"],{})
 if r.get("status")!="PASS":continue
 w=r["worker"];v=w["video"];j0=r.get("reused_job",j["id"])
 if r.get("reused_pure"):
  if j["method"]!="spec" or not gates[j["pilot"]]["gate_pass"] or gates[j["pilot"]]["source_video_sha256"]!=v["sha256"] or runs[j0]["worker"]["video"]["sha256"]!=v["sha256"]:alias_errors.append(j["id"])
 else:
  if v["path"] not in unique:
   try:
    vv=probe(v["path"]);assert vv["sha256"]==v["sha256"] and (vv["width"],vv["height"],vv["frames"],vv["fps"],vv["audio_streams"])==(WIDTH,HEIGHT,FRAMES,FPS,1)
    assert len(w["step_trace"])==STEPS and w["scheduler"]["video_shift"]==12 and w["scheduler"]["audio_shift"]==3
    if j["type"]=="ref":assert [x["proxy_active"] for x in w["step_trace"]]==[True]*5+[False]*15
    unique[v["path"]]=vv
   except Exception as e:vid_errors.append([j["id"],str(e)])
  if j["method"] in ("direct","spec"):
   c0=read(j["coding_receipt"]);original=Path(j["prompt_path"]).read_text().strip();ap=Path(c0["render_prompt"]["path"]).read_text()
   if sha(c0["render_prompt"]["path"])!=c0["render_prompt"]["sha256"] or not ap.startswith(original+"\n\nProxy color legend") or "Observed failures in the preliminary video (diagnosis" in ap:leak_errors.append(j["id"])
 for f,miss in ((R/"evaluation"/(j0+".json"),eval_missing),(R/"objective"/(j0+".json"),objective_missing)):
  if miss is objective_missing and j["difficulty"]!="Medium":continue
  if not f.exists() or read(f).get("status")!="PASS":miss.append(j["id"])
c("video_receipts_and_schedule_valid",not vid_errors,vid_errors);c("reuse_integrity",not alias_errors,alias_errors);c("no_diff_in_final_h3_prompt",not leak_errors,leak_errors)
c("all_delivered_vlm_scored",not eval_missing,eval_missing);c("all_medium_delivered_objective_scored",not objective_missing,objective_missing)
c("performance_semantic_gate",all((R/f"p5_perf_{m}.json").exists() and read(R/f"p5_perf_{m}.json")["status"]=="PASS" for m in ("pure","ref")))
closed=[]
for f in (X/"artifacts/coding").glob("*__closed__*/turns/**/model_receipt.json"):
 q=read(f);closed.append(q)
c("closed_turn_isolation",bool(closed) and all(q.get("isolation",{}).get("fresh_session")==True and q.get("unexpected_native_tools",0)==0 for q in closed),dict(turns=len(closed),successful=sum(q["status"]=="PASS" for q in closed),usage_reported=sum(bool(q.get("usage")) for q in closed)))
sn=snapshot();owned=[]
for a in sn["compute_apps"]:
 pid=a["pid"]
 try:
  cwd=os.readlink(f"/proc/{pid}/cwd");cmd=Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace").replace("\x00"," ")
  if cwd.startswith(str(X)) or str(X) in cmd:owned.append(a)
 except OSError:pass
svs=[read(p) for p in (R/"qwen_services").glob("*.json")]
c("qwen_closed",bool(svs) and all(s.get("status")=="PASS" and not s.get("remaining_own_compute") and not s.get("port_listening") for s in svs) and not list((X/"configs/qwen_endpoints").glob("*.json")) and not (X/"configs/qwen_endpoint.json").exists(),[{k:s.get(k) for k in ("gpu_id","status","remaining_own_compute","port_listening")} for s in svs])
c("gpu_cleanup",not owned,dict(snapshot=sn,owned=owned))
r=dict(status="PASS" if all(checks.values()) else "PARTIAL",at=now(),checks=checks,details=details,unique_physical_videos=len(unique),logical_delivered=sum(q.get("status")=="PASS" for q in runs.values()),scope="Closure audit: experimental missing videos due frozen coding failures remain SKIP/FAIL, not filled with invented scores.")
write(R/"p5_finalization.json",r);print(r["status"],[k for k,v in checks.items() if not v],flush=True)
