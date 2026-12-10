"""Experiment-only adaptation of the released CVM denoising loop: no image reference."""
from common import *
import argparse,gc
p=argparse.ArgumentParser()
p.add_argument("--job",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True)
p.add_argument("--smoke",action="store_true");a=p.parse_args()
if a.smoke:
 j={"id":"ref2va_video_only_preflight","seed":42,"steps":20,"keep":5}
 proxy=P2/"artifacts/proxies/B/spatial_d160/proxy.mp4"
 prompt="A single brightly colored sphere travels steadily across a clean floor."
else:
 j=read(a.job);assert j["type"]=="ref" and j["seed"]==42 and j["steps"]==20 and j["keep"]==5
 c=read(j["coding_receipt"]);assert c["status"]=="PASS";proxy=Path(c["proxy"]["path"]);assert sha(proxy)==c["proxy"]["sha256"]
 path=Path(j["prompt_path"]);assert sha(path)==j["prompt_sha256"];ap=Path(c["augmented_prompt"]["path"]);assert sha(ap)==c["augmented_prompt"]["sha256"];prompt=ap.read_text();assert prompt.startswith(path.read_text().strip())
 assert read(X/"configs/ref_policy.json")["policy"]=="video_only"
r={**j,"augmented_prompt_sha256":sha(ap) if not a.smoke else None,"status":"FAIL","started_at":now(),"workflow":"CVM released 20-update integration, video-only proxy reference for updates 1-5, then no reference; no synthetic image; BAM semantic-color mapping suffix","reference_policy":{"base":[],"full":["video"]},"proxy":probe(proxy),"phase_seconds":{},"step_trace":[]}
import torch
from cvm import check_video
from cvm.video import H3,stream_seed,advance,unpatchify
from diffusers.modular_pipelines.minimax_h3.before_denoise import patchify_video_latents
from diffusers.modular_pipelines.minimax_h3.modular_pipeline import audio_latent_num_frames
from diffusers.utils.export_utils import encode_video
assert torch.cuda.device_count()==1
t0=time.perf_counter();runner=H3("cuda:0","cuda:0");r["gpu_count"]=1;r["physical_card"]=os.environ.get("CUDA_VISIBLE_DEVICES")
try:
 check_video(proxy);torch.cuda.init();torch.cuda.reset_peak_memory_stats()
 with torch.inference_mode():
  t=time.perf_counter();runner.load(D/"models/MiniMax-H3-ref2va");g=runner.generation;r["phase_seconds"]["model_load"]=time.perf_counter()-t
  t=time.perf_counter();ref_video,video_latent=runner.proxy(proxy);shape=video_latent.shape;audio_frames=audio_latent_num_frames(FRAMES);geometry=(*shape[2:],audio_frames)
  video_rows=runner.reference_rows(video_latent,stream_seed(SEED,"ref2va_condition_noise"))
  empty=video_rows[:0].clone()
  base=runner.condition(prompt,[],[],empty,geometry)
  full=runner.condition(prompt,[ref_video],[video_latent],video_rows,geometry)
  assert base.rows.shape[0]==0 and full.rows.shape[0]>0
  r["condition_shapes"]={"base_rows":list(base.rows.shape),"full_rows":list(full.rows.shape),"base_text":list(base.embeds.shape),"full_text":list(full.embeds.shape)}
  r["phase_seconds"]["condition"]=time.perf_counter()-t
  print(now(),"conditions",r["condition_shapes"],flush=True)
  for scheduler,shift in ((g.scheduler,12),(g.audio_scheduler,3)):
   scheduler.set_timesteps(STEPS+1,device=runner.device);assert len(scheduler.timesteps)==STEPS and scheduler.shift==shift
  r["scheduler"]={"video_shift":g.scheduler.shift,"audio_shift":g.audio_scheduler.shift,"video_sigmas":g.scheduler.sigmas.cpu().tolist(),"audio_sigmas":g.audio_scheduler.sigmas.cpu().tolist()}
  runner.managers[0].disable_auto_cpu_offload();gc.collect();torch.cuda.empty_cache()
  rng=torch.Generator(device="cpu").manual_seed(stream_seed(SEED,"sdedit_base_noise"))
  video=patchify_video_latents(torch.randn(shape,generator=rng,dtype=torch.float32).to(runner.device),g.patch_size)
  audio=torch.randn((audio_frames*g.audio_channels,g.audio_latent_channels),generator=rng,dtype=torch.float32).to(runner.device)
  t=time.perf_counter()
  for i in range(STEPS):
   st=time.perf_counter();condition=full if i<5 else base;tv,ta=g.scheduler.timesteps[i],g.audio_scheduler.timesteps[i]
   vp,ap=runner.predict(condition,video,audio,float(tv),float(ta))
   video=advance(video,vp,tv,g.scheduler.sigmas[i],g.scheduler.sigmas[i+1])
   audio=advance(audio,ap,ta,g.audio_scheduler.sigmas[i],g.audio_scheduler.sigmas[i+1])
   torch.cuda.synchronize()
   r["step_trace"].append({"step":i+1,"proxy_active":i<5,"condition_rows":condition.rows.shape[0],"wall":time.perf_counter()-st})
   print(now(),"predict",i+1,"proxy",i<5,flush=True)
  r["phase_seconds"]["denoise"]=time.perf_counter()-t
  t=time.perf_counter();frames,sound=runner.decode(unpatchify(video,shape,g.patch_size),audio,audio_frames);torch.cuda.synchronize();r["phase_seconds"]["decode"]=time.perf_counter()-t
  t=time.perf_counter();a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".partial.mp4")
  encode_video(frames,fps=FPS,output_path=str(tmp),audio=sound,audio_sample_rate=int(g.audio_sampling_rate))
  check_video(tmp,audio=True);tmp.replace(a.output);r["phase_seconds"]["encode"]=time.perf_counter()-t
  r["to_video_seconds"]=time.perf_counter()-t0;r["video"]=probe(a.output);r["status"]="PASS"
except BaseException as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
finally:
 r["torch_peak"]={"allocated_mib":torch.cuda.max_memory_allocated()/2**20,"reserved_mib":torch.cuda.max_memory_reserved()/2**20}
 t=time.perf_counter()
 try:runner.close()
 except Exception as e:r["cleanup_error"]=str(e)
 r["phase_seconds"]["cleanup"]=time.perf_counter()-t;r["wall_seconds"]=time.perf_counter()-t0;r["finished_at"]=now();write(a.receipt,r)
 if a.smoke and r["status"]=="PASS":
  write(X/"configs/ref_policy.json",{"policy":"video_only","verified_at":now(),"evidence":str(a.receipt),"reference_counts":{"steps_1_to_5":1,"steps_6_to_20":0},"image":None,"prompt_suffix":None,"runner_sha256":sha(Path(__file__)),"note":"Native ref2va component supports optional image; released CVM H3 class used without image. This is a controlled CVM input adaptation, not the unmodified CVM CLI."})
raise SystemExit(r["status"]!="PASS")
