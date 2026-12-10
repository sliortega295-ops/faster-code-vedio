"""CPU-only verification before leasing H200: frozen inputs, exact model
schedule, reference policy, P9 tool smoke, evaluator definitions and guards."""
from common import *
from p18_contract import verify
import ast,sys
def fun(p,n):return next(x for x in ast.walk(ast.parse(Path(p).read_text())) if isinstance(x,ast.FunctionDef) and x.name==n)
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify();R=X/"reports"
 a=read(R/"cpu_cvm_preflight.json");b=read(R/"cpu_input_preparation.json");ws=read(R/"p9_workspace_admission.json");ev=read(R/"cpu_evaluator_preflight.json")
 assert a["status"]==b["status"]==ws["status"]==ev["status"]=="PASS"
 assert not list((R/"runs").glob("*.json")) and not list((X/"artifacts/coding").rglob("model_receipt.json"))
 for j,files in ws["workspace_initial_hashes"].items():
  for n,h in files.items():assert sha(X/"artifacts/coding"/j/"workspace"/n)==h
 import torch
 from p18_h3_engine import stream_seed,MiniMaxH3DenoiseStep,MODEL,select_condition,ModularPipeline
 from diffusers.schedulers.scheduling_minimax_h3 import MiniMaxH3Scheduler
 assert not torch.cuda.is_available()
 # The exact native block graph, text encoder and native denoise loop, without loading weights.
 work=ModularPipeline.from_pretrained(str(MODEL),local_files_only=True).blocks.get_workflow("t2va")
 assert "denoise.denoise" in work.sub_blocks and type(work.sub_blocks["denoise.denoise"]) is MiniMaxH3DenoiseStep
 proto=read(X/"configs/native_protocol.json");sigs={}
 for k,shift in (("video",12),("audio",3)):
  f=MiniMaxH3Scheduler(shift=shift);f.set_timesteps(21,device=torch.device("cpu"))
  sigs[k]=[float(z) for z in f.sigmas];assert sigs[k]==proto["scheduler"][k] and len(f.timesteps)==20
 assert sigs["video"][-1]==sigs["audio"][-1]==0.
 assert [select_condition(i,"base","full") for i in range(20)]==["full"]*5+["base"]*15
 streams={str(s):{k:stream_seed(s,k,off) for k,off in (("ref2va_condition_noise",-1),("target_first_frame_condition_noise",-20),("sdedit_base_noise",-1))} for s in m["seeds"]}
 assert len({n for a in streams.values() for n in a.values()})==9
 # Byte-identical native loop (subclass observer only, uses super.__call__).
 orig=Path(m["native_parity_source"]["path"]);assert read(orig)["raw_rgb_equal"]
 old=fun(X/"cvm_p9/controller.py","qwen_args");env={"D":D,"json":json}
 exec(compile(ast.Module(body=[old],type_ignores=[]),"frozen_qwen_args","exec"),env)
 expected=env["qwen_args"](12345)
 def service_args(p):
  v=next(n.value for n in ast.walk(ast.parse(p.read_text())) if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="args" for k in n.targets) and isinstance(n.value,ast.List))
  a=eval(compile(ast.Expression(v),str(p),"eval"),{"D":D,"json":json,"pt":12345,"key":"dummy-auth"})
  if "--api-key" in a:i=a.index("--api-key");del a[i:i+2]
  return a
 for n in ("p18_qwen_worker.py","p15_eval_dynamic.py"):assert service_args(X/"scripts"/n)==expected,n
 from owned_process import classify_guard
 assert classify_guard({"gpu":{"index":2,"used_mib":10,"util_pct":0},"foreign_apps":[{"pid":12345}],"wrong_device_own":[],"unexplained_nonzero":False},0)[0]=="YIELD_FOREIGN"
 from gpu_helpers import snapshot
 for i in range(5):
  try:s=snapshot();break
  except RuntimeError:
   if i==4:raise
   time.sleep(2)
 assert ALLOWED==(1,2,3,4,5,7)
 for f in sorted((X/"scripts").glob("*.py")):compile(f.read_text(),str(f),"exec")
 for f in sorted((X/"scripts").glob("*.sh")):subprocess.run(["bash","-n",str(f)],check=True)
 out={"status":"PASS","at":now(),"no_gpu_no_model_calls":True,"exact_cvm_smoke":a["records"],"frozen_evaluators":ev,"native_schedules":sigs,"reference_stream_seeds":streams,"ref_policy":["full"]*5+["base"]*15,"native_uninterrupted_parent_loop":True,"seed42_parity_source":m["native_parity_source"],"vllm_flags_exact_p9_p15":True,"manifest_sha256":sha(X/"configs/p18_manifest.json"),"guard_foreign_immediate_yield":True,"snapshot":s}
 write(R/"cpu_preflight.json",out)
 sc={str(f.relative_to(X)):sha(f) for d in ("scripts","cvm_p9") for f in sorted((X/d).iterdir()) if f.is_file() and f.suffix in (".py",".js",".sh",".json",".txt",".md")}
 co={str(f.relative_to(X)):sha(f) for f in (X/"configs").rglob("*") if f.is_file() and f.name!="render_jobs.json" and f.suffix in (".json",".sha256")}
 write(R/"p18_execution_contract.json",{"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/p18_manifest.json"),"cpu_preflight_sha256":sha(R/"cpu_preflight.json"),"source_sha256":sc,"config_sha256":co,"holdout_new_coding":0})
 verify(gpu=True);print("P18 CPU ADMISSION PASS",len(sc),"source files;",len(co),"initial config files",flush=True)
if __name__=="__main__":main()
