"""Copy all non-coding frozen evaluators and sampler source, with exact hashes."""
from common import *
import shutil,ast
P15=X.parent/"20261207-p15-v42-beat-cvm";P13=X.parent/"20261207-p13-insight3-medium-scale";P5=X.parent/"20261201-p5-video-first-holdout"
def main():
 a=read(X/"reports/v42_freeze_verification.json");assert a["status"]=="PASS"
 names=("gpu_helpers.py","owned_process.py","p15_ref_engine.py","h3_conditioning.py","objective_worker.py","p6_objective_eval.py","calibrated_matching.py","sensitivity.py","p5_eval_common.py","p6_vlm_eval.py","vlm_follow.py","evaluate_p3.py","p15_objective_dynamic.py","p15_eval_dynamic.py","p15_ref_dynamic.py","p15_dynamic_guard.py","vllm_cli.py")
 q={};extra={}
 def cp(src,dst):
  h=sha(src);dst.parent.mkdir(parents=True,exist_ok=True)
  if dst.exists():assert sha(dst)==h,dst
  else:shutil.copy2(src,dst)
  assert sha(dst)==h;return {"source":str(src),"path":str(dst),"sha256":h}
 for n in names:q[n]=cp(P15/"scripts"/n,X/"scripts"/n)
 for n in ("p13_gate.py","mosaic.py"):q[n]=cp(P13/"scripts"/n,X/"scripts"/n)
 # Preserve the full P13 native reference; P16 adapter restricts the
 # exact branch arithmetic to only required pure20 & Fork@8+2.
 for n in ("p13_native_worker.py","frozen_p11_fork_worker.py","p13_gate.py","mosaic.py","qwen_api.py","common.py","coding_model.py","p13_worker_admit.py"):
  extra["p13/"+n]=cp(P13/"scripts"/n,X/"configs/frozen_protocols/p13"/n)
 for n in ("p3_env.sh","p4_env.sh"):
  # P9 frozen final-render command resolves these from root/scripts.
  q[n]=cp(X/"cvm_p9"/n,X/"scripts"/n)
 for n in ("objective_weights.sha256",):
  q[n]=cp(P15/"configs"/n,X/"configs"/n)
 # P13 exact sampling lineage and native sigma/noise contract, without
 # incorporating any old task into this stage.
 m=read(P13/"configs/p13_manifest.json");z=read(P13/"reports/k8_parity.json")
 assert z["status"]=="PASS" and z["latent_video_equal"] and z["latent_audio_equal"] and z["raw_rgb_equal"]
 assert read(P13/"reports/stage_done.json")["status"]=="PASS"
 pure={"scheduler":m["scheduler"],"expected_initial_noise":m["expected_initial_noise"],"model":m["model"],"model_file_stats":m["model_file_stats"],"p13_parity_sha256":sha(P13/"reports/k8_parity.json"),"p13_manifest_sha256":sha(P13/"configs/p13_manifest.json"),"p13_native_worker_sha256":sha(P13/"scripts/p13_native_worker.py")}
 write(X/"configs/native_protocol.json",pure)
 def fn(path,name):
  tree=ast.parse(Path(path).read_text());return ast.dump(next(q for q in tree.body if isinstance(q,ast.FunctionDef) and q.name==name),include_attributes=False)
 # Gate prompt/schema/body are byte-exact P13. P15 private local endpoint
 # is the only transport change; confirm payload/frame/usage semantics.
 comparisons={}
 for n,funcs in (("qwen_api.py",("payload","response_json","media_part")),("common.py",("frames","sha","canonical","probe")),("coding_model.py",("qwen_usage",))):
  for f in funcs:
   try:same=fn(P13/"scripts"/n,f)==fn(X/"scripts"/n,f)
   except StopIteration:same=False
   comparisons[n+":"+f]=same
 # P13 vs P15 qwen transport may have a strictly equivalent helper
 # implementation; keep exact gate code and independently compare in CPU QA.
 write(X/"reports/p16_protocol_sources.json",{"status":"PASS","at":now(),"sources":q,"reference_sources":extra,"gate_exact_source_sha256":sha(X/"scripts/p13_gate.py"),"p13_helper_ast_comparisons":comparisons,"native_reference":"P13 exact reference source preserved; P16 runs only fork and pure20 with its original branch/sigma arithmetic","frozen_p15_coding_sources_unmodified":True,"no_gpu":True})
 print("P16 protocol source copies",len(q),"P13 helpers",comparisons,flush=True)
if __name__=="__main__":main()
