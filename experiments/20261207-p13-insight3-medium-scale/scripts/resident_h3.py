"""Single-card persistent P10 worker: exact upstream CVM ref2va solver on every arm,
including empty reference layout at keep=0. No native t2va generation weights.
Only the shared text-encoder block is loaded via the t2va workflow definition."""
from common import *
from gpu_helpers import admit
import argparse,signal,gc,sys,uuid
def args():
 p=argparse.ArgumentParser()
 p.add_argument("--card",type=int,required=True);p.add_argument("--queue",type=Path,required=True);p.add_argument("--worker-id",required=True)
 return p.parse_args()
def worker(a):
 first=admit(a.card) # before CUDA imports
 import torch
 from diffusers import ModularPipeline,ComponentsManager
 from diffusers.utils.export_utils import encode_video
 from cvm import check_video
 from cvm.video import H3,Condition,stream_seed,advance,unpatchify,STYLE_REFERENCE
 from diffusers.modular_pipelines.minimax_h3.before_denoise import patchify_video_latents
 from diffusers.modular_pipelines.minimax_h3.modular_pipeline import audio_latent_num_frames,video_latent_num_frames
 M=D/"models/MiniMax-H3-ref2va";device=torch.device("cuda:0")
 def sync():torch.cuda.synchronize()
 def blocks(b):
  mgr=ComponentsManager();pipe=b.init_pipeline(str(M),components_manager=mgr);pipe.load_components(dtype=torch.bfloat16);return pipe,mgr
 def move(c,d):return Condition(c.embeds.to(d),{k:v.to(d) for k,v in c.layout.items()},c.rows.to(d))
 def tensor_sha(z):return hashlib.sha256(z.contiguous().numpy().tobytes()).hexdigest()
 class Resident:
  def __init__(self):
   t=time.perf_counter()
   w=ModularPipeline.from_pretrained(str(M),local_files_only=True).blocks.get_workflow("t2va");text=w.sub_blocks.pop("text_encoder")
   gen=ModularPipeline.from_pretrained(str(M),local_files_only=True).blocks.get_workflow("ref2va")
   gen.sub_blocks.pop("before_encode");gen.sub_blocks.pop("text_encoder")
   self.text,self.tm=blocks(text);self.g,self.gm=blocks(gen)
   self.tr=self.gm.get_one(name="transformer_ref");assert self.tr is not None
   self.runner=H3("cuda:0","cuda:0");self.runner.conditioner=self.text;self.runner.generation=self.g
   self.runner.managers=[self.tm,self.gm];self.runner.transformer=self.tr
   self.load_seconds=time.perf_counter()-t;self.phase="cpu"
   g=self.g;ratio=g.vae_spatial_compression_ratio
   self.shape=(1,g.vae_latent_channels,video_latent_num_frames(N,g.vae_frames_per_chunk,g.vae_latents_per_chunk),H//ratio,W//ratio)
   self.af=audio_latent_num_frames(N)
   assert self.shape==(1,24,37,34,60),self.shape
   print(now(),"RESIDENT_LOADED ref2va",self.load_seconds,self.shape,flush=True)
  def stage_condition(self):
   if self.phase=="generation":self.g.to("cpu")
   self.text.to(device);self.g.vae.to(device);sync();self.phase="condition"
  def stage_generate(self):
   self.text.to("cpu");gc.collect();torch.cuda.empty_cache()
   self.g.to(device);sync();self.phase="generation"
  def prepare(self,j):
   seed=j["seed"];keep=j["keep"];assert seed in (42,2027) and keep in (0,5,10,20)
   assert j["part"]==1 and j["model"]==str(M) and j["shape"]==[W,H,N,FPS] and j["steps"]==STEPS
   runner=self.runner;g=self.g;geometry=(*self.shape[2:],self.af)
   # Base has no video, never encodes/reads it at keep=0, and never feeds a
   # video token into the presentation or its packed sequence.
   refs=[];latents=[];rows=[]
   s=j["prompt"];style=j.get("style_ref")
   if style:
    assert sha(style["path"])==style["sha256"]
    ref_image,image_latent=runner.image(Path(style["path"]))
    ir=runner.reference_rows(image_latent,stream_seed(seed,"target_first_frame_condition_noise",-20))
    refs.append(ref_image);latents.append(image_latent);rows.append(ir)
    s=s.rstrip()+"\n\nstyle_reference_guidance: "+STYLE_REFERENCE
   # Empty reference tensor uses the exact packed row width/dtype as H3.
   psz=g.patch_size;row_width=self.shape[1]*psz[0]*psz[1]*psz[2]
   br=torch.cat(rows) if rows else torch.empty((0,row_width),dtype=torch.float32,device=device)
   base=runner.condition(s,refs,latents,br,geometry)
   if keep:
    src=Path(j["proxy_path"]);assert sha(src)==j["proxy_sha256"];check_video(src)
    rv,vl=runner.proxy(src);assert tuple(vl.shape)==self.shape
    vr=runner.reference_rows(vl,stream_seed(seed,"ref2va_condition_noise"))
    full=runner.condition(s,[*refs,rv],[*latents,vl],torch.cat([br,vr]),geometry)
    assert full.rows.shape[0]-base.rows.shape[0]==18870
   else:full=base
   return dict(base=move(base,"cpu"),full=move(full,"cpu") if keep else None),dict(
     target_latent_shape=list(self.shape),audio_num_latents=self.af,condition_shapes=dict(base_rows=list(base.rows.shape),full_rows=list(full.rows.shape),base_text=list(base.embeds.shape),full_text=list(full.embeds.shape)),
     reference_policy={"base":["image"] if style else [],"full":((["image"] if style else [])+(["video"] if keep else []))},condition_noise_seed=stream_seed(seed,"ref2va_condition_noise") if keep else None,style_noise_seed=stream_seed(seed,"target_first_frame_condition_noise",-20) if style else None)
  def generate(self,j,p,r):
   g=self.g;runner=self.runner;keep=j["keep"]
   base=move(p["base"],device);full=move(p["full"],device) if keep else base
   for sch,shift in ((g.scheduler,12),(g.audio_scheduler,3)):
    sch.set_timesteps(STEPS+1,device=device);assert len(sch.timesteps)==STEPS and sch.shift==shift and len(sch.sigmas)==21
   r["scheduler"]=dict(video_shift=g.scheduler.shift,audio_shift=g.audio_scheduler.shift,video_sigmas=g.scheduler.sigmas.cpu().tolist(),audio_sigmas=g.audio_scheduler.sigmas.cpu().tolist(),video_timesteps=g.scheduler.timesteps.cpu().tolist(),audio_timesteps=g.audio_scheduler.timesteps.cpu().tolist())
   seed=stream_seed(j["seed"],"sdedit_base_noise");rng=torch.Generator(device="cpu").manual_seed(seed)
   vn=torch.randn(self.shape,generator=rng,dtype=torch.float32)
   an=torch.randn((self.af*g.audio_channels,g.audio_latent_channels),generator=rng,dtype=torch.float32)
   r["target_noise"]=dict(seed=seed,video_sha256=tensor_sha(vn),audio_sha256=tensor_sha(an))
   video=patchify_video_latents(vn.to(device),g.patch_size);audio=an.to(device)
   del vn,an
   t=time.perf_counter()
   for i in range(STEPS):
    st=time.perf_counter();cond=full if i<keep else base
    tv,ta=g.scheduler.timesteps[i],g.audio_scheduler.timesteps[i]
    vp,ap=runner.predict(cond,video,audio,float(tv),float(ta))
    video=advance(video,vp,tv,g.scheduler.sigmas[i],g.scheduler.sigmas[i+1])
    audio=advance(audio,ap,ta,g.audio_scheduler.sigmas[i],g.audio_scheduler.sigmas[i+1])
    sync();r["step_trace"].append(dict(step=i+1,proxy_active=i<keep,style_active=bool(j.get("style_ref")),condition_rows=cond.rows.shape[0],proxy_rows=full.rows.shape[0]-base.rows.shape[0] if i<keep else 0,video_sigma=float(g.scheduler.sigmas[i]),audio_sigma=float(g.audio_scheduler.sigmas[i]),wall=time.perf_counter()-st))
    print(now(),j["id"],"predict",i+1,"proxy",i<keep,flush=True)
   r["phase_seconds"]["denoise"]=time.perf_counter()-t
   t=time.perf_counter();ims,sound=runner.decode(unpatchify(video,self.shape,g.patch_size),audio,self.af);sync();r["phase_seconds"]["decode"]=time.perf_counter()-t
   assert len(ims)==N and ims[0].size==(W,H)
   out=Path(j["output"]);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_name(out.stem+"."+a.worker_id+".partial.mp4")
   t=time.perf_counter();encode_video(ims,fps=FPS,output_path=str(tmp),audio=sound,audio_sample_rate=int(g.audio_sampling_rate))
   check_video(tmp,audio=True);v=probe(tmp);check_shape(v);assert v["audio_streams"]==1
   tmp.replace(out);v["path"]=str(out);r["video"]=v;r["phase_seconds"]["encode"]=time.perf_counter()-t
   del ims,sound
 def commit(r,j):
  write(j["receipt"],r)
  print(now(),"DONE",j["id"],r["status"],r.get("service_seconds"),flush=True)
 # Patch batch to commit each completed video directly; no end-of-batch loss.
 def run_batch(self,jobs,batchid):
  start=time.perf_counter();prepared=[];failed=[];shared={}
  with torch.inference_mode():
   t=time.perf_counter();self.stage_condition();shared["condition_device_move"]=time.perf_counter()-t
   for j in jobs:
    t=time.perf_counter()
    r=dict(job=j,started_at=now(),status="FAIL",workflow="ref2va",transformer="transformer_ref",worker_id=a.worker_id,physical_card=a.card,batch_id=batchid,phase_seconds={},step_trace=[],model_load_seconds=self.load_seconds)
    try:
     torch.cuda.reset_peak_memory_stats();p,meta=self.prepare(j);sync();r.update(meta);r["phase_seconds"]["condition"]=time.perf_counter()-t
     r["condition_peak_mib"]=float(torch.cuda.max_memory_allocated()/2**20);prepared.append((j,p,r))
    except Exception as e:
     r["error"]=err(e);r["phase_seconds"]["condition"]=time.perf_counter()-t;print(r["error"]["traceback"],flush=True);failed.append((j,r))
   t=time.perf_counter()
   if prepared:self.stage_generate()
   shared["generation_device_move"]=time.perf_counter()-t
   share=sum(shared.values())/len(jobs)
   def finish(j,r):
    r["movement_share_s"]=share;r["service_seconds"]=r["phase_seconds"].get("condition",0)+r.get("generation_seconds",0)+share;r["finished_at"]=now();commit(r,j)
   for j,r in failed:finish(j,r)
   for j,p,r in prepared:
    t=time.perf_counter();torch.cuda.reset_peak_memory_stats()
    try:self.generate(j,p,r);r["status"]="PASS"
    except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
    r["generation_seconds"]=time.perf_counter()-t;r["peak_allocated_mib"]=max(r.get("condition_peak_mib",0),float(torch.cuda.max_memory_allocated()/2**20))
    finish(j,r)
  return dict(batch_id=batchid,card=a.card,jobs=[j["id"] for j in jobs],wall_seconds=time.perf_counter()-start,shared_seconds=shared)
 def stop(signum,frame):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop)
 path=X/"reports/workers"/(a.worker_id+".json");rec=dict(id=a.worker_id,card=a.card,started_at=now(),pre_gpu_snapshot=first,batches=[],status="RUNNING",model=str(M),workflow="ref2va")
 r=None
 try:
  admit(a.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
  r=Resident();rec["model_load_seconds"]=r.load_seconds;write(path,rec)
  while True:
   q=sorted(a.queue.glob("batch_*.json"))
   if not q:
    if (a.queue/"STOP").exists():break
    time.sleep(.3);continue
   f=q[0];running=f.with_suffix(".running");f.replace(running)
   b=run_batch(r,read(running),f.stem);rec["batches"].append(b);write(path,rec);running.replace(f.with_suffix(".done"))
  rec["status"]="PASS"
 except BaseException as e:rec["error"]=err(e);rec["status"]="YIELD" if isinstance(e,KeyboardInterrupt) or (isinstance(e,SystemExit) and e.code==75) else "FAIL";print(rec["error"]["traceback"],flush=True)
 finally:
  t=time.perf_counter()
  if r:
   # Process exit releases CUDA; free only our manager's component references.
   r.runner=None;r.tr=None;r.text=None;r.g=None
   for manager in (r.tm,r.gm):
    for i in list(manager.get_ids()):manager.remove(i)
   gc.collect();torch.cuda.empty_cache()
  rec["cleanup_seconds"]=time.perf_counter()-t;rec["finished_at"]=now();write(path,rec)
 return 0 if rec["status"]=="PASS" else 75 if rec["status"]=="YIELD" else 1
if __name__=="__main__":raise SystemExit(worker(args()))
