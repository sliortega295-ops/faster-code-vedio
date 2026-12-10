"""Final CPU-only preflight and adapter hash seal prior to any GPU/model call."""
from common import *
from p16_contract import verify
import ast,math,sys
from owned_process import classify_guard
def fun(p,n):return next(x for x in ast.walk(ast.parse(Path(p).read_text())) if isinstance(x,ast.FunctionDef) and x.name==n)
def dump(x):return ast.dump(x,include_attributes=False)
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify();R=X/"reports";a=read(R/"cpu_preflight_v42.json");c=read(R/"cpu_cvm_preflight.json");p=read(R/"cpu_input_preparation.json")
 assert a["status"]==c["status"]==p["status"]=="PASS" and a["mandatory_tests"]==9
 assert a["compiler_sha256"]==sha(X/"scripts/ir_v42.py") and a["runtime_sha256"]==sha(X/"scripts/bam4d_v42_runtime.js") and a["prompt_sha256"]==sha(X/"scripts/v42_prompts.py")
 assert all(a["extra_regressions"].values())
 assert not list((X/"reports/runs").glob("*.json")) and not list((X/"artifacts/coding").rglob("model_receipt.json"))
 orig=X/"configs/frozen_protocols/p13/p13_native_worker.py";ad=X/"scripts/p16_native_worker.py"
 funcs=("branch","new_sched","schedule","tsh","cpu_pair","gpu_pair","load_block")
 assert all(dump(fun(orig,n))==dump(fun(ad,n)) for n in funcs)
 assert 'branch("direct_8step_s12"' not in ad.read_text()
 # Model-free CPU scheduler parity with the exact P13 frozen lists.
 import torch
 from diffusers.schedulers.scheduling_minimax_h3 import MiniMaxH3Scheduler
 assert not torch.cuda.is_available()
 proto=read(X/"configs/native_protocol.json")
 sigs={}
 for key,shift in (("video",12),("audio",3)):
  x=MiniMaxH3Scheduler(shift=shift);x.set_timesteps(21,device=torch.device("cpu"));v=[float(z) for z in x.sigmas]
  assert v==proto["scheduler"][key]
  f=MiniMaxH3Scheduler(shift=shift);f.set_timesteps(device=torch.device("cpu"),sigmas=[v[8]*q for q in (1,.5,0)])
  r=MiniMaxH3Scheduler(shift=shift);r.set_timesteps(device=torch.device("cpu"),sigmas=v);r.set_begin_index(8)
  assert len(f.sigmas)==3 and len(r.sigmas)==len(v) and all(abs(float(z)-y)<1e-7 for z,y in zip(r.sigmas,v))
  sigs[key]={"native_sigmas":v,"fork_sigmas":[float(z) for z in f.sigmas],"resume_begin_index":8}
 # Exact vLLM flags vs frozen P9 and P15 (loopback auth is only difference).
 old=fun(X/"cvm_p9/controller.py","qwen_args")
 env={"D":D,"json":json}
 exec(compile(ast.Module(body=[old],type_ignores=[]),"p9_qwen_args","exec"),env)
 expected=env["qwen_args"](12345)
 def service_args(path):
  t=ast.parse(Path(path).read_text());v=next(n.value for n in ast.walk(t) if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="args" for k in n.targets) and isinstance(n.value,ast.List))
  a=eval(compile(ast.Expression(v),str(path),"eval"),{"D":D,"json":json,"pt":12345,"key":"dummy-auth"})
  if "--api-key" in a:i=a.index("--api-key");del a[i:i+2]
  return a
 assert service_args(X/"scripts/p16_qwen_worker.py")==expected and service_args(X/"scripts/p15_qwen_dynamic.py")==expected
 # Check exact detector/model files before leasing, no CUDA context.
 weights=[]
 for ln in (X/"configs/objective_weights.sha256").read_text().splitlines():
  if not ln.strip():continue
  dig,n=ln.split(maxsplit=1);f=Path(n.strip().lstrip("*"));f=f if f.is_absolute() else D/f
  got=sha(f);assert got==dig,n;weights.append({"path":str(f),"sha256":got})
 assert ALLOWED==(1,2,3,4,5,7)
 # Exact live guard simulation: foreign process always forces yield.
 conflict={"gpu":{"index":1,"used_mib":10,"util_pct":0},"foreign_apps":[{"pid":12345}],"wrong_device_own":[],"unexplained_nonzero":False}
 assert classify_guard(conflict,0)[0]=="YIELD_FOREIGN"
 from gpu_helpers import snapshot
 snap=snapshot()
 # Source/prompt/spec admission includes every frozen P9 initial workspace.
 ws=read(R/"p9_workspace_admission.json");assert ws["exact_prompts"]==12
 for j,files in ws["workspace_initial_hashes"].items():
  for n,h in files.items():assert sha(X/"artifacts/coding"/j/"workspace"/n)==h
 # Syntax test all stage scripts without writing bytecode.
 for f in sorted((X/"scripts").glob("*.py")):compile(f.read_text(),str(f),"exec")
 for f in sorted((X/"scripts").glob("*.sh")):subprocess.run(["bash","-n",str(f)],check=True)
 adapters={str(f.relative_to(X)):sha(f) for f in sorted((X/"scripts").glob("p16_*.py"))}
 adapters["scripts/run_p16.sh"]=sha(X/"scripts/run_p16.sh")
 queues={f"configs/{n}":sha(X/"configs"/n) for n in ("p16_native_manifest.json","native_protocol.json","coding_inputs.json","coding_jobs.json","gate_inputs.json","p5_manifest.json","pilot_20_manifest.json","evaluation_adapter.json","native_smoke_tasks.json","native_tasks.json","bam_gate_tasks.json","cvm_service_tasks.json")}
 # Freeze per-group rows too, not just filenames.
 for n in ("native_groups","bam_gate_groups"):
  for f in sorted((X/"configs"/n).glob("*.json")):queues[str(f.relative_to(X))]=sha(f)
 for f in sorted((X/"configs/render_jobs").glob("*.json")):queues[str(f.relative_to(X))]=sha(f)
 z={"status":"PASS","at":now(),"adapter_sha256":adapters,"immutable_queue_sha256":queues,"frozen_v42_sources_unmodified":True,"frozen_p9_sources_unmodified":True,"native_exact_branch_ast":list(funcs),"model_calls_before_admission":0}
 write(R/"p16_execution_contract.json",z)
 out={"status":"PASS","at":now(),"gpu_used":False,"v42_mandatory_9":a["mandatory_tests"],"v42_extra_regressions":a["extra_regressions"],"cvm_preview_full_smoke":c["records"],"native_cpu_schedules":sigs,"vllm_flags_exact_p9_p15":True,"objective_weight_hashes":weights,"guard_foreign_immediate_yield":True,"snapshot":snap,"manifest_sha256":sha(X/"configs/holdout12_manifest.json"),"source_freeze_sha256":sha(R/"v42_freeze_verification.json"),"exec_contract_sha256":sha(R/"p16_execution_contract.json"),"cpu_input_preparation_sha256":sha(R/"cpu_input_preparation.json"),"no_gpu_no_model_calls":True}
 write(R/"cpu_preflight.json",out);print("P16 CPU admission PASS",len(adapters),"adapters",len(weights),"detector weight hashes",flush=True)
if __name__=="__main__":main()
