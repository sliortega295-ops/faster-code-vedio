"""P5 single-card experiment worker. Native t2va blocks / exact P4.5 video-only ref denoising;
separate text and generation stages, once-per-worker model load, batched transfers.
No upstream modifications. A supervisor checks GPU isolation and sends only owned-process signals."""
from common import *
from gpu_helpers import snapshot,idle
from p15_worker_admit import admit
import argparse, gc, signal,sys
EARLY_GPU_SNAPSHOT=None
if __name__=="__main__":
 EARLY_GPU_SNAPSHOT=admit(int(os.environ["CUDA_VISIBLE_DEVICES"]))
import torch
from diffusers import ModularPipeline, ComponentsManager
from diffusers.utils.export_utils import encode_video
from cvm import check_video
from diffusers.modular_pipelines.minimax_h3.denoise import MiniMaxH3DenoiseStep
from cvm.video import H3,Condition,stream_seed,advance,unpatchify,STYLE_REFERENCE
from h3_conditioning import make_conditions,select_condition
from diffusers.modular_pipelines.minimax_h3.before_denoise import patchify_video_latents
from diffusers.modular_pipelines.minimax_h3.modular_pipeline import audio_latent_num_frames
MODEL=D/"models/MiniMax-H3-ref2va"
DEVICE=torch.device("cuda:0")
def sync():torch.cuda.synchronize()
def tsh(x):return hashlib.sha256(x.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()).hexdigest()
def noise_meta(v,a):return {"video_sha256":tsh(v),"audio_sha256":tsh(a),"video_shape":list(v.shape),"audio_shape":list(a.shape)}
def load_blocks(block):
 m=ComponentsManager();p=block.init_pipeline(str(MODEL),components_manager=m)
 p.load_components(dtype=torch.bfloat16);return p,m
def move_condition(c,d):return Condition(c.embeds.to(d),{k:v.to(d) for k,v in c.layout.items()},c.rows.to(d))
def job_prompt(j):
 p=Path(j["prompt_path"]);assert sha(p)==j["prompt_sha256"];s=p.read_text()
 if j["type"]=="ref":
  if "perf_proxy" in j:return s,Path(j["perf_proxy"])
  c=read(j["coding_receipt"]);assert c["status"]=="PASS"
  proxy=Path(c["proxy"]["path"]);assert sha(proxy)==c["proxy"]["sha256"]
  ap=Path(c["render_prompt"]["path"]);assert sha(ap)==c["render_prompt"]["sha256"]
  s=ap.read_text();assert s.startswith(p.read_text().strip())
  return s,proxy
 return s,None
def schedule(g):
 for sch,shift in ((g.scheduler,12),(g.audio_scheduler,3)):
  sch.set_timesteps(STEPS+1,device=DEVICE);assert len(sch.timesteps)==STEPS and sch.shift==shift
 return dict(video_shift=g.scheduler.shift,audio_shift=g.audio_scheduler.shift,video_sigmas=g.scheduler.sigmas.cpu().tolist(),audio_sigmas=g.audio_scheduler.sigmas.cpu().tolist())
class Resident:
 def __init__(self,mode):
  self.mode=mode;t=time.perf_counter()
  w=ModularPipeline.from_pretrained(str(MODEL),local_files_only=True).blocks.get_workflow("t2va")
  text=w.sub_blocks.pop("text_encoder")
  if mode=="pure":
   gen=w;name="transformer";owner=self
   class NativeAudit(MiniMaxH3DenoiseStep):
    @torch.no_grad()
    def __call__(block,components,state):
     bs=block.get_block_state(state);assert bs.num_condition_video_rows==bs.num_condition_audio_rows==0
     owner._native_record["initial_noise"]=noise_meta(bs.latents,bs.audio_latents)
     return super().__call__(components,state)
   assert "denoise.denoise" in gen.sub_blocks
   gen.sub_blocks["denoise.denoise"]=NativeAudit()
  else:
   gen=ModularPipeline.from_pretrained(str(MODEL),local_files_only=True).blocks.get_workflow("ref2va")
   gen.sub_blocks.pop("before_encode");gen.sub_blocks.pop("text_encoder");name="transformer_ref"
  self.text,self.tm=load_blocks(text);self.g,self.gm=load_blocks(gen)
  self.tr=self.gm.get_one(name=name);assert self.tr is not None
  self.runner=None
  if mode=="ref":
   self.runner=H3("cuda:0","cuda:0");self.runner.conditioner=self.text;self.runner.generation=self.g
   self.runner.managers=[self.tm,self.gm];self.runner.transformer=self.tr
  self.load_seconds=time.perf_counter()-t;self.phase="cpu";self.jobs=0
  print(now(),"RESIDENT_LOADED",mode,self.load_seconds,flush=True)
 def stage_condition(self):
  # Keep generation weights in host memory while the 62-GiB text encoder works.
  # Ref encoding may need the video VAE concurrently. Never move full 134-GiB model to a H200.
  if self.phase=="generation":self.g.to("cpu")
  self.text.to(DEVICE)
  if self.mode=="ref":self.g.vae.to(DEVICE)
  sync();self.phase="condition"
 def stage_generate(self):
  self.text.to("cpu")
  gc.collect();torch.cuda.empty_cache()
  self.g.to(DEVICE);sync();self.phase="generation"
 def prepare(self,j):
  s,p=job_prompt(j)
  if self.mode=="pure":
   state=self.text(prompt=s);emb=state.get("prompt_embeds");tags=state.get("text_token_tags")
   return {"embeds":emb.detach().cpu(),"tags":tags.detach().cpu()},{}
  check_video(p);runner=self.runner;g=self.g
  ref_video,latent=runner.proxy(p);shape=tuple(latent.shape);audio_frames=audio_latent_num_frames(FRAMES);geometry=(*shape[2:],audio_frames)
  rows=runner.reference_rows(latent,stream_seed(int(j["seed"]),"ref2va_condition_noise"))
  style=j.get("style_ref")
  if style:assert sha(style["path"])==style["sha256"]
  base,full=make_conditions(runner,s,ref_video,latent,rows,geometry,Path(style["path"]) if style else None,torch.cat,stream_seed(int(j["seed"]),"target_first_frame_condition_noise",-20),STYLE_REFERENCE)
  meta=dict(proxy=probe(p),style_reference=style,condition_shapes=dict(base_rows=list(base.rows.shape),full_rows=list(full.rows.shape),base_text=list(base.embeds.shape),full_text=list(full.embeds.shape)))
  return dict(shape=shape,audio_frames=audio_frames,base=move_condition(base,"cpu"),full=move_condition(full,"cpu")),meta
 def generate(self,j,p,r):
  g=self.g
  if self.mode=="pure":
   def step(mod,args,kw):
    x=kw.get("hidden_states",args[0] if args else None)
    r["step_trace"].append(dict(step=len(r["step_trace"])+1,hidden_shape=list(x.shape) if x is not None else None,at=now()))
    print(now(),j["id"],"predict",len(r["step_trace"]),flush=True)
   handle=self.tr.register_forward_pre_hook(step,with_kwargs=True)
   t=time.perf_counter()
   try:
    self._native_record=r
    state=g(prompt_embeds=p["embeds"].to(DEVICE),text_token_tags=p["tags"],height=HEIGHT,width=WIDTH,num_frames=FRAMES,num_inference_steps=STEPS+1,generator=torch.Generator(device="cpu").manual_seed(int(j["seed"])),output_type="pil")
    sync()
   finally:handle.remove();self._native_record=None
   r["phase_seconds"]["native_generation_pipeline"]=time.perf_counter()-t
   assert len(r["step_trace"])==20 and r.get("initial_noise")
   r["scheduler"]=dict(video_shift=g.scheduler.shift,audio_shift=g.audio_scheduler.shift,video_sigmas=g.scheduler.sigmas.cpu().tolist(),audio_sigmas=g.audio_scheduler.sigmas.cpu().tolist())
   assert (g.scheduler.shift,g.audio_scheduler.shift)==(12,3) and len(r["scheduler"]["video_sigmas"])==21
   frames=state.get("videos")[0];audio=state.get("audio")[0];rate=state.get("sampling_rate")
  else:
   runner=self.runner;shape=p["shape"];af=p["audio_frames"]
   base,full=move_condition(p["base"],DEVICE),move_condition(p["full"],DEVICE)
   r["scheduler"]=schedule(g)
   rng=torch.Generator(device="cpu").manual_seed(stream_seed(int(j["seed"]),"sdedit_base_noise"))
   video=patchify_video_latents(torch.randn(shape,generator=rng,dtype=torch.float32).to(DEVICE),g.patch_size)
   audio=torch.randn((af*g.audio_channels,g.audio_latent_channels),generator=rng,dtype=torch.float32).to(DEVICE)
   r["initial_noise"]=noise_meta(video,audio)
   r["seed_streams"]={k:stream_seed(int(j["seed"]),k,off) for k,off in (("ref2va_condition_noise",-1),("target_first_frame_condition_noise",-20),("sdedit_base_noise",-1))}
   t=time.perf_counter()
   for i in range(STEPS):
    st=time.perf_counter();cond=select_condition(i,base,full);tv,ta=g.scheduler.timesteps[i],g.audio_scheduler.timesteps[i]
    vp,ap=runner.predict(cond,video,audio,float(tv),float(ta))
    video=advance(video,vp,tv,g.scheduler.sigmas[i],g.scheduler.sigmas[i+1]);audio=advance(audio,ap,ta,g.audio_scheduler.sigmas[i],g.audio_scheduler.sigmas[i+1])
    sync();r["step_trace"].append(dict(step=i+1,proxy_active=i<5,style_active=bool(j.get("style_ref")),condition_rows=cond.rows.shape[0],proxy_rows=full.rows.shape[0]-base.rows.shape[0] if i<5 else 0,wall=time.perf_counter()-st))
    print(now(),j["id"],"predict",i+1,"proxy",i<5,flush=True)
   r["phase_seconds"]["denoise"]=time.perf_counter()-t
   t=time.perf_counter();frames,audio=runner.decode(unpatchify(video,shape,g.patch_size),audio,af);sync()
   r["phase_seconds"]["decode"]=time.perf_counter()-t;rate=int(g.audio_sampling_rate)
  pr=read(X/"configs/native_protocol.json")["scheduler"]
  assert r["scheduler"]["video_sigmas"]==pr["video"] and r["scheduler"]["audio_sigmas"]==pr["audio"]
  assert r["scheduler"]["video_shift"]==pr["video_shift"] and r["scheduler"]["audio_shift"]==pr["audio_shift"]
  assert len(frames)==FRAMES and frames[0].size==(WIDTH,HEIGHT)
  out=Path(j["output"]);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix(".partial.mp4")
  t=time.perf_counter();encode_video(frames,fps=FPS,output_path=str(tmp),audio=audio,audio_sample_rate=int(rate))
  check_video(tmp,audio=True);tmp.replace(out);r["phase_seconds"]["encode"]=time.perf_counter()-t;r["video"]=probe(out)
  del frames,audio
 def batch(self,jobs,batchid,workerid,card):
  t_batch=time.perf_counter();prepared=[];records={};shared={}
  with torch.inference_mode():
   t=time.perf_counter();self.stage_condition();shared["condition_device_move"]=time.perf_counter()-t
   for j in jobs:
    t=time.perf_counter();r=dict(**j,started_at=now(),status="FAIL",workflow="native t2va blocks split by exact text_encoder" if self.mode=="pure" else ("CVM reference style image retained, proxy keep=5" if j.get("style_ref") else "CVM exact video-only ref2va keep=5"),worker_id=workerid,batch_id=batchid,batch_size=len(jobs),physical_card=card,gpu_count=1,phase_seconds={},step_trace=[],reference_policy={"base":[],"full":[]} if self.mode=="pure" else {"base":["image"] if j.get("style_ref") else [],"full":["image","video"] if j.get("style_ref") else ["video"]})
    records[j["id"]]=r
    try:
     assert j["seed"] in (42,1024,2027) and j["steps"]==STEPS and j["type"]==self.mode and j["keep"]==(0 if self.mode=="pure" else 5)
     torch.cuda.reset_peak_memory_stats();p,meta=self.prepare(j);sync();r.update(meta)
     r["phase_seconds"]["condition"]=time.perf_counter()-t
     r["condition_peak_mib"]=torch.cuda.max_memory_allocated()/2**20;prepared.append((j,p,r))
    except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
   t=time.perf_counter()
   if prepared:self.stage_generate()
   shared["generation_device_move"]=time.perf_counter()-t
   shared_sec=sum(shared.values())/len(jobs)
   for j,p,r in prepared:
    t=time.perf_counter();torch.cuda.reset_peak_memory_stats()
    try:
     self.generate(j,p,r);r["status"]="PASS"
    except BaseException as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
    finally:
     r["generation_seconds"]=time.perf_counter()-t
     r["torch_peak"]=dict(allocated_mib=max(r.get("condition_peak_mib",0),torch.cuda.max_memory_allocated()/2**20),reserved_mib=torch.cuda.max_memory_reserved()/2**20)
     r["batch_movement_share_seconds"]=shared_sec
     r["service_seconds"]=r.get("phase_seconds",{}).get("condition",0)+r["generation_seconds"]+shared_sec
     r["to_video_seconds"]=r["service_seconds"];r["worker_model_load_seconds"]=self.load_seconds
     r["finished_at"]=now();self.jobs+=1
     write(j["receipt"],dict(**{k:j[k] for k in ("id","pilot","type","method","backbone","difficulty") if k in j},status=r["status"],worker=r))
     print(now(),"DONE",j["id"],r["status"],r["service_seconds"],flush=True)
   for j in jobs:
    r=records[j["id"]]
    if not Path(j["receipt"]).exists():write(j["receipt"],dict(id=j["id"],status="FAIL",worker=r))
  return dict(batch_id=batchid,worker_id=workerid,mode=self.mode,card=card,jobs=[j["id"] for j in jobs],shared_seconds=shared,wall_seconds=time.perf_counter()-t_batch)
 def close(self):
  # Release only at end. No per-video close(), no disk reload between batches.
  self.runner=None;self.tr=None;self.text=None;self.g=None
  for m in (self.tm,self.gm):
   for ident in list(m.get_ids()):m.remove(ident)
  gc.collect();torch.cuda.empty_cache()
def main():
 p=argparse.ArgumentParser();p.add_argument("--mode",choices=["pure","ref"],required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--queue",type=Path,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 assert torch.cuda.device_count()==1 and os.environ["CUDA_VISIBLE_DEVICES"]==str(a.card)
 q=a.queue;q.mkdir(parents=True,exist_ok=True)
 start=EARLY_GPU_SNAPSHOT or snapshot(); cardrec=next(g for g in start["gpus"] if g["index"]==a.card)
 admit(a.card,allow_own=True,initial_proof=start)
 rec=dict(id=a.worker_id,mode=a.mode,card=a.card,started_at=now(),pre_gpu_snapshot=start,batches=[],status="RUNNING")
 path=X/"reports/workers"/(a.worker_id+".json");r=None
 try:
  torch.cuda.init()
  r=Resident(a.mode);rec["model_load_seconds"]=r.load_seconds;write(path,rec)
  while True:
   pending=sorted(q.glob("batch_*.json"))
   if pending:
    f=pending[0];running=f.with_suffix(".running");f.replace(running);jobs=read(running)
    b=r.batch(jobs,f.stem,a.worker_id,a.card);rec["batches"].append(b);write(path,rec);running.replace(f.with_suffix(".done"))
   elif (q/"STOP").exists():break
   else:time.sleep(1)
  rec["status"]="PASS"
 except BaseException as e:
  rec["status"]="FAIL";rec["error"]=err(e);print(rec["error"]["traceback"],flush=True)
 finally:
  t=time.perf_counter()
  if r is not None:r.close()
  rec["cleanup_seconds"]=time.perf_counter()-t;rec["finished_at"]=now();write(path,rec)
 return int(rec["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
