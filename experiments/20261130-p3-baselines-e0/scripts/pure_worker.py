from common import *
import argparse,gc
p=argparse.ArgumentParser();p.add_argument("--job",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True);a=p.parse_args()
j=read(a.job);assert j["type"]=="pure" and j["seed"]==42 and j["steps"]==20
r={**j,"started_at":now(),"status":"FAIL","workflow":"native diffusers MiniMaxH3 t2va, base transformer, text alone","reference_count":0,"phase_seconds":{},"step_trace":[]}
import torch
from diffusers import ModularPipeline,ComponentsManager
from diffusers.utils.export_utils import encode_video
from cvm import check_video
assert torch.cuda.device_count()==1
r["gpu_count"]=1;r["physical_card"]=os.environ.get("CUDA_VISIBLE_DEVICES")
path=Path(j["prompt_path"]);assert sha(path)==j["prompt_sha256"];prompt=path.read_text()
model=D/"models/MiniMax-H3-ref2va";assert all(p.is_file() for p in (model/"transformer").glob("*.safetensors"))
t0=time.perf_counter();mgr=None;pipe=None;handle=None
try:
 torch.cuda.init();tmp=torch.empty(1,device="cuda:0");del tmp;torch.cuda.reset_peak_memory_stats(0)
 t=time.perf_counter();mgr=ComponentsManager();mgr.enable_auto_cpu_offload(device="cuda:0",memory_reserve_margin="16GB")
 pipe=ModularPipeline.from_pretrained(str(model),workflow="t2va",components_manager=mgr,local_files_only=True)
 pipe.load_components(dtype=torch.bfloat16)
 tr=mgr.get_one(name="transformer");assert tr is not None
 r["phase_seconds"]["model_load"]=time.perf_counter()-t
 r["component_names"]=[str(k) for k in mgr.get_ids()]
 def step(mod,args,kwargs):
  x=kwargs.get("hidden_states",args[0] if args else None)
  r["step_trace"].append({"step":len(r["step_trace"])+1,"hidden_shape":list(x.shape) if x is not None else None,"at":now()})
  print(now(),"native t2va predict",len(r["step_trace"]),flush=True)
 handle=tr.register_forward_pre_hook(step,with_kwargs=True)
 t=time.perf_counter()
 with torch.inference_mode():
  state=pipe(prompt=prompt,height=HEIGHT,width=WIDTH,num_frames=FRAMES,num_inference_steps=STEPS+1,generator=torch.Generator(device="cpu").manual_seed(SEED),output_type="pil")
 torch.cuda.synchronize()
 r["phase_seconds"]["native_pipeline"]=time.perf_counter()-t
 assert len(r["step_trace"])==STEPS,(len(r["step_trace"]),str(pipe.scheduler.timesteps))
 r["scheduler"]={"video_shift":pipe.scheduler.shift,"audio_shift":pipe.audio_scheduler.shift,"video_sigmas":pipe.scheduler.sigmas.cpu().tolist(),"audio_sigmas":pipe.audio_scheduler.sigmas.cpu().tolist()}
 assert (pipe.scheduler.shift,pipe.audio_scheduler.shift)==(12,3) and len(r["scheduler"]["video_sigmas"])==21
 frames=state.get("videos")[0];audio=state.get("audio")[0];rate=state.get("sampling_rate")
 assert len(frames)==FRAMES and frames[0].size==(WIDTH,HEIGHT)
 t=time.perf_counter();a.output.parent.mkdir(parents=True,exist_ok=True)
 temp=a.output.with_suffix(".partial.mp4")
 encode_video(frames,fps=FPS,output_path=str(temp),audio=audio,audio_sample_rate=int(rate));check_video(temp,audio=True);temp.replace(a.output)
 r["phase_seconds"]["encode"]=time.perf_counter()-t;r["to_video_seconds"]=time.perf_counter()-t0;r["video"]=probe(a.output);r["status"]="PASS"
except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
finally:
 r["torch_peak"]={"allocated_mib":torch.cuda.max_memory_allocated(0)/2**20,"reserved_mib":torch.cuda.max_memory_reserved(0)/2**20}
 t=time.perf_counter()
 if handle:handle.remove()
 try:
  if mgr:
   mgr.disable_auto_cpu_offload()
   pipe=None
   for id in list(mgr.get_ids()):mgr.remove(id)
   gc.collect()
 except Exception as e:r["cleanup_error"]=str(e)
 r["phase_seconds"]["cleanup"]=time.perf_counter()-t;r["wall_seconds"]=time.perf_counter()-t0;r["finished_at"]=now();write(a.receipt,r)
raise SystemExit(r["status"]!="PASS")
