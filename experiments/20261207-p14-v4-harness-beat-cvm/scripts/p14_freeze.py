"""Freeze all matched baselines and evaluator contracts before Qwen/H3.
Coding inputs are a separate prompt-only file (no evaluation answers or videos).
"""
from common import *
import collections,shutil,csv
P5=D/"experiments/20261201-p5-video-first-holdout"
P65=D/"experiments/20261202-p6_5-qwen-ir-v3_1"
P8=D/"experiments/20261204-p8-v32-main20"
P9=D/"experiments/20261204-p9-cvm-medium12-cost"
P10=D/"experiments/20261206-p10-bandwidth-science"
P12=D/"experiments/20261207-p12-markov-repair-ablation"
P13=D/"experiments/20261207-p13-insight3-medium-scale"
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 dest=X/"configs/p14_manifest.json";assert not dest.exists(),"manifest already frozen"
 fs={}
 def h(p,expected=None):
  p=Path(p);assert p.is_file(),p
  if str(p) not in fs:fs[str(p)]={"sha256":sha(p),"bytes":p.stat().st_size}
  a=fs[str(p)]["sha256"];assert expected is None or a==expected,(p,a,expected)
  return {"path":str(p),"sha256":a}
 def v(vv):
  if vv:h(vv["path"],vv["sha256"]);check_shape(vv)
  return vv
 def receipt(p,video=None,required=True):
  p=Path(p)
  if not p.is_file():
   assert not required,p;return None
  a=h(p);z=read(p)
  if video and z.get("status")=="PASS":assert z.get("video_sha256")==video["sha256"],p
  return a
 def read_hash(p):h(p);return read(p)
 p6=read_hash(P65/"configs/p6_manifest.json")
 p8=read_hash(P8/"reports/p8_main_summary.json")
 p9=read_hash(P9/"reports/p9_main_summary.json")
 p8_jobs={j["pilot"]:j for j in read_hash(P8/"configs/render_jobs.json")}
 p9_jobs={j["pilot"]:j for j in read_hash(P9/"configs/render_jobs.json")}
 p5jobs={j["pilot"]:j for j in read_hash(P5/"configs/render_jobs.json") if j["type"]=="pure"}
 p8_scene={a["pilot"]:a for a in read_hash(P8/"configs/scene_manifest.json")["rows"]}
 p8_scores={(x["pilot"],x["method"]):x for x in p8["rows"]}
 p9_scores={(x["pilot"],x["method"]):x for x in p9["rows"]}
 p8_latency={a["pilot"]:a for a in p8["latency"]}
 p9_uncorrected={a["pilot"]:a for a in p9["latency"] if a["method"]=="cvm_qwen_medium"}
 corrections={r["pilot"]:r for r in csv.DictReader((X/"configs/audit_sources/p9_latency_breakdown_corrected.csv").open())}
 assert len(corrections)==12
 for p in (P8/"reports/frozen_protocol.json",P8/"configs/style_ref_manifest.json",P9/"configs/style_ref_manifest.json",
            P10/"reports/p10_part1_report.md",P12/"reports/p12_ablation_report.md",P12/"artifacts/figures/p12_visual_compare.png",
            P13/"reports/p13_insight3_report.md",P13/"reports/input_integrity_final.json",P13/"configs/p13_manifest.json",
            D/"scripts/activate.sh",D/"repos/CodeVideoModel/cvm/video.py"):
  h(p)
 # Same frozen evaluator adapter as P13, source definitions separately sealed.
 for n in ("p5_manifest.json","pilot_20_manifest.json","evaluation_adapter.json","objective_weights.sha256"):
  src=P13/"configs"/n;h(src);shutil.copyfile(src,X/"configs"/n)
 # P13 p5_manifest added 4 easy; evaluator gets only frozen relevant entries.
 for n in ("p6_objective_eval.py","objective_worker.py","vlm_follow.py","evaluate_p3.py","p6_vlm_eval.py","p5_eval_common.py","calibrated_matching.py","sensitivity.py","h3_conditioning.py","gpu_helpers.py","owned_process.py","p13_ref_engine.py","p13_guarded_batch.py","p13_worker_admit.py","common.py","env.sh"):
  a=h(P13/"scripts"/n);dst=X/"scripts"/n.replace("p13_","p14_")
  # Unmodified scientific evaluators and conditioning; guard/entry name adaptations identified by hashes.
  if n in {"p6_objective_eval.py","objective_worker.py","vlm_follow.py","evaluate_p3.py","p6_vlm_eval.py","p5_eval_common.py","calibrated_matching.py","sensitivity.py","h3_conditioning.py","gpu_helpers.py","owned_process.py","common.py","env.sh"}:assert sha(dst)==a["sha256"],n
 for n in ("ir_v3.py","bam4d_v3_runtime.js","p6_runner.py","bam_runner.py","p6_prompts.py","p6_phase1.py"):
  h(P65/"scripts"/n)
 h(P12/"scripts/p12_blind_eval.py");h(P12/"scripts/p12_transport.py")
 h(P65/"artifacts/vendor/three.module.js")
 t=P65/"artifacts/vendor/three.module.js";shutil.copyfile(t,X/"artifacts/vendor/three.module.js")
 rows=[r for r in p6["rows"] if r["difficulty"] in ("Medium","Hard")]
 assert len(rows)==20 and collections.Counter(r["difficulty"] for r in rows)=={"Medium":12,"Hard":8}
 cases=[];coding=[]
 for row in rows:
  pid=row["id"];prompt=Path(row["prompt_path"]);h(prompt,row["prompt_sha256"]);assert prompt.read_text()==row["prompt"]
  if row.get("entry_path"):h(row["entry_path"],row["entry_sha256"])
  j8=p8_jobs[pid];j5=p5jobs[pid];s8=p8_scene[pid]
  assert j8["seed"]==42 and j8["steps"]==20 and j8["keep"]==5 and j8["prompt_sha256"]==row["prompt_sha256"]
  style=j8["style_ref"];h(style["path"],style["sha256"])
  r8=read_hash(j8["receipt"]);assert r8["status"]=="PASS"
  assert [s["proxy_rows"] for s in r8["worker"]["step_trace"]]==[18870]*5+[0]*15 and all(s["style_active"] for s in r8["worker"]["step_trace"])
  co8=read_hash(j8["coding_receipt"]);pr8=v(co8["proxy"]);h(co8["render_prompt"]["path"],co8["render_prompt"]["sha256"])
  pv=v(p8_scores[(pid,"pure")]["video"]);p5r=read_hash(j5["receipt"]);assert p5r["worker"]["video"]["sha256"]==pv["sha256"]
  # Keep baseline rows and actual evaluation receipts; independent-box sensitivity computed later without a rerun.
  b={}
  for name in ("pure","v3","v32_final"):
   score=p8_scores[(pid,name)];v(score["video"]);b[name]={"scores":score,"video":score["video"]}
  b["pure"]["run"]=h(j5["receipt"]);b["v32_final"]["run"]=h(j8["receipt"])
  b["v3"]["proxy"]=v(s8["old_proxy"]);h(s8["ir"]["path"],s8["ir"]["sha256"]);h(s8["coding_receipt"],s8["coding_receipt_sha256"])
  b["v32_final"]["proxy"]=pr8;b["v32_final"]["latency"]=p8_latency[pid]
  for key,stage,j in [("pure",P5,j5),("v32_final",P8,j8)]:
   es={}
   for k in ("evaluation","style_eval","objective","objective_calibrated"):
    pp=stage/"reports"/k/(j["id"]+".json")
    q=receipt(pp,b[key]["video"],required=False)
    if q:es[k]=q
   # Medium original objective / Hard official receipt cannot be missing.
   assert ("objective" if row["difficulty"]=="Medium" else "evaluation") in es,(pid,key,es)
   b[key]["evaluation_receipts"]=es
  if row["difficulty"]=="Medium":
   j9=p9_jobs[pid];assert j9["style_ref"]["sha256"]==style["sha256"] and j9["seed"]==42 and j9["steps"]==20 and j9["keep"]==5 and j9["prompt_sha256"]==row["prompt_sha256"]
   h(j9["prompt_path"],row["prompt_sha256"]);q=read_hash(j9["receipt"]);co=read_hash(j9["coding_receipt"]);score=p9_scores[(pid,"cvm_qwen_medium")]
   b["cvm_qwen_medium"]={"scores":score,"video":v(score.get("video")),"run":h(j9["receipt"]),"coding":h(j9["coding_receipt"]),"latency":corrections[pid],"uncorrected_timing_do_not_use":p9_uncorrected[pid]}
   if q["status"]=="PASS":
    assert score["video"]["sha256"]==q["worker"]["video"]["sha256"];b["cvm_qwen_medium"]["proxy"]=v(co["proxy"]);h(co["render_prompt"]["path"],co["render_prompt"]["sha256"])
    es={}
    for k in ("evaluation","style_eval","objective","objective_calibrated"):
     a=receipt(P9/"reports"/k/(j9["id"]+".json"),score["video"]);es[k]=a
    b["cvm_qwen_medium"]["evaluation_receipts"]=es
   else:assert score.get("video") is None
  cp=X/"configs/prompts"/(pid+".txt");cp.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(prompt,cp)
  coding.append({"id":pid,"prompt_path":str(cp),"prompt_sha256":sha(cp),"prompt":cp.read_text()})
  cases.append({"id":pid,"difficulty":row["difficulty"],"benchmark":row["benchmark"],"category":row.get("category"),"prompt_path":str(cp),"prompt_sha256":sha(cp),"prompt":cp.read_text(),"entry_path":row.get("entry_path"),"style_ref":style,"baselines":b,"frozen_prompt_source":h(prompt)})
 # Verify resident model identity with P13's sealed stats, and hash all small configs.
 prev=read_hash(P13/"configs/p13_manifest.json");stats=prev["model_file_stats"]
 for z in stats:
  p=Path(z["path"]);st=p.stat();assert st.st_size==z["size"] and st.st_mtime_ns==z["mtime_ns"],p
  if p.suffix in (".json",".py",".jinja") and st.st_size<30_000_000:h(p)
 # Preserve the full earlier Qwen SHA ledger (P12 verified shards); no need to
 # reread hundreds of GB of immutable model weights on a shared filesystem.
 qw=read_hash(P12/"configs/qwen_weights_sha256.json")
 write(X/"configs/coding_inputs.json",coding)
 write(X/"configs/read_only_sha256.json",fs)
 write(dest,dict(stage="P14",status="FROZEN",at=now(),cases=cases,seed=42,shape=[960,544,124,24],h3_steps=20,keep=5,style="exact frozen P8/P9 Full20 mosaic",coding_protocol=dict(b4=4,candidate_seeds=[42,43,44,45],initial_effort="low",initial_max_tokens=12000,initial_temperature=.75,symbolic_repairs=2,repair_effort="low",repair_max_tokens=8000,repair_temperature=.5,semantic_audit_calls=1,visual_repair_calls=1,online_history=False,selection="CPU symbolic score only; one final stateless semantic audit; visual patch nonregression; blind review never selection",version_iteration="at most one general-purpose preregistered diagnosis-driven v4.1 before H3, no per-task branch; retained v4.0 evidence"),model_stats=stats,qwen_prior_full_hash_manifest=h(P12/"configs/qwen_weights_sha256.json"),frozen_hash_count=len(fs),local_audit_sha256=sha(X/"configs/local_audit_sha256.txt")))
 print("FROZEN",len(cases),"source files",len(fs),flush=True)
if __name__=="__main__":main()
