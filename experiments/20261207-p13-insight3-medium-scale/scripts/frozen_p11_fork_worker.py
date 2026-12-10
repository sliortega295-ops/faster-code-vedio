"""P11 native t2va harness. Replace only the in-memory loop block; every
original preparation, model weight, scheduler update and native final decode
is unchanged. Never mutate the installed CodeVideoModel/diffusers files."""
from common import *
from gpu_helpers import admit
import argparse,signal,gc,sys,math
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--case",required=True);a=p.parse_args()
 first=admit(a.card)
 import torch,numpy as np
 from diffusers import ModularPipeline,ComponentsManager
 from diffusers.utils.export_utils import encode_video
 from diffusers.modular_pipelines.minimax_h3.denoise import MiniMaxH3DenoiseStep
 from diffusers.modular_pipelines.minimax_h3.before_denoise import MiniMaxH3SetTimestepsStep
 from diffusers.schedulers.scheduling_minimax_h3 import MiniMaxH3Scheduler
 from cvm import check_video
 from cvm.video import H3,unpatchify
 admit(a.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
 device=torch.device("cuda:0");M=D/"models/MiniMax-H3-ref2va";manifest=read(X/"configs/p11_manifest.json");c=next(q for q in manifest["cases"] if q["id"]==a.case)
 jobs={j["method"]:j for j in c["preview_jobs"]};done=X/"reports/part_a"/(a.case+".json")
 if load(done).get("status")=="PASS":return 0
 parity_needed=c["parity_case"] and not (X/"reports/parity.json").exists()
 state_rec=dict(case=a.case,card=a.card,status="RUNNING",started_at=now(),preview_arms={},prefix_trace=[],snapshot_receipts={},model=str(M),workflow="native t2va transformer")
 def sync():torch.cuda.synchronize()
 def tsh(x):
  return hashlib.sha256(x.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()).hexdigest()
 def cpu_pair(v,a):return (v.detach().cpu().clone(),a.detach().cpu().clone())
 def gpu_pair(p):return tuple(z.to(device).clone() for z in p)
 def load_block(b):
  mg=ComponentsManager();p=b.init_pipeline(str(M),components_manager=mg);p.load_components(dtype=torch.bfloat16);return p,mg
 def schedule(s):
  return [float(x) for x in s.sigmas.cpu()]
 def new_sched(sig=None,steps=None,shift=12,begin=None):
  s=MiniMaxH3Scheduler(shift=shift)
  if sig is not None:s.set_timesteps(device=device,sigmas=sig)
  else:s.set_timesteps(steps+1,device=device)
  if begin is not None:s.set_begin_index(begin)
  return s
 preview={};branch_meta={};snaps={};raw_parity={}
 def save_snapshot(k,p,sv,sa,plan):
  q=X/"artifacts/snapshots"/a.case/f"x_t{k:02d}.pt";q.parent.mkdir(parents=True,exist_ok=True)
  tmp=q.with_suffix(".partial.pt")
  torch.save({"video":p[0],"audio":p[1],"completed_steps":k,"next_sigma_video":sv[k],"next_sigma_audio":sa[k],"video_sigmas":sv,"audio_sigmas":sa,"case":a.case,"seed":42,"model":str(M)},tmp);tmp.replace(q)
  state_rec["snapshot_receipts"][str(k)]=dict(path=str(q),sha256=sha(q),video_sha256=tsh(p[0]),audio_sha256=tsh(p[1]),sigma_video=sv[k],sigma_audio=sa[k])
 # Each process has exactly one harness; this class retains the exact native
 # expected components and inputs of the installed loop block.
 class ForkBlock(MiniMaxH3DenoiseStep):
  @torch.no_grad()
  def __call__(self,g,st):
   bs=self.get_block_state(st);assert bs.num_condition_video_rows==bs.num_condition_audio_rows==0
   sv,sa=schedule(g.scheduler),schedule(g.audio_scheduler);assert len(sv)==len(sa)==21
   assert sv==c["pure"]["scheduler"]["video_sigmas"] and sa==c["pure"]["scheduler"]["audio_sigmas"]
   plan=bs.row_timestep_plan;ao=bs.audio_timesteps;initial=cpu_pair(bs.latents,bs.audio_latents)
   state_rec["initial_noise"]=dict(video_sha256=tsh(initial[0]),audio_sha256=tsh(initial[1]),video_shape=list(initial[0].shape),audio_shape=list(initial[1].shape))
   state_rec["native_scheduler"]=dict(video=sv,audio=sa,video_shift=g.scheduler.shift,audio_shift=g.audio_scheduler.shift)
   pref={0:0.};total=0.
   for i in range(20 if parity_needed else 8):
    t=bs.timesteps[i];at=ao[i];k=i+1
    # Existing kth NFE predicts clean x0 at the input of that step, not at its
    # post-update snapshot. Exact upstream sign convention.
    before=(bs.latents.clone(),bs.audio_latents.clone()) if k in (4,6,8) else None
    sync();ts=time.perf_counter()
    g,bs=self.loop_step(g,bs,i=i,t=t)
    sync();dt=time.perf_counter()-ts;total+=dt;pref[k]=total
    state_rec["prefix_trace"].append(dict(step=k,video_sigma=sv[i],audio_sigma=sa[i],seconds=dt))
    if before:
     xv=before[0]+(1-t.to(device=device,dtype=before[0].dtype))*bs.noise_pred[0].float()
     xa=before[1]+(1-at.to(device=device,dtype=before[1].dtype))*bs.audio_noise_pred[0].float()
     arm=f"x0_k{k}";preview[arm]=cpu_pair(xv,xa)
     branch_meta[arm]=dict(nfe=k,prefix_steps=k,fork_steps=0,denoise_s=pref[k],prefix_denoise_s=pref[k],branch_denoise_s=0.,x0_prediction_sigma=sv[i],x0_audio_sigma=sa[i],snapshot_sigma=sv[k],snapshot_audio_sigma=sa[k],video_sigmas=sv[:k+1],audio_sigmas=sa[:k+1])
     snaps[k]=cpu_pair(bs.latents,bs.audio_latents);save_snapshot(k,snaps[k],sv,sa,plan)
    print(now(),a.case,"PREFIX",k,round(dt,3),flush=True)
   full=cpu_pair(bs.latents,bs.audio_latents) if parity_needed else None
   if full is not None:
    raw_parity["full_latent"]=dict(video=tsh(full[0]),audio=tsh(full[1]));branch_meta["full20_replay"]=dict(nfe=20,prefix_steps=20,branch_denoise_s=0.,denoise_s=pref[20],prefix_denoise_s=pref[20],video_sigmas=sv,audio_sigmas=sa)
   fields=bs.denoiser_input_fields
   vi=fields["video_indices"].cpu();ai=fields["audio_indices"].cpu();nt=fields["text_indices"].numel()
   def branch(arm,initial_pair,vs,aas,start=0,base_steps=0,base_s=0.,original_plan=False,shift=12):
    sch=new_sched(sig=vs,shift=shift,begin=start if start else None);asc=new_sched(sig=aas,shift=3,begin=start if start else None)
    bs.latents,bs.audio_latents=gpu_pair(initial_pair)
    traces=[];sync();t0=time.perf_counter()
    for j in range(start,len(vs)-1):
     tv,ta=sch.timesteps[j],asc.timesteps[j]
     # Exactly the native row-timestep layout and native denoiser. Branch-local
     # schedulers do not touch the original loop's step index or state.
     rr=plan[j] if original_plan else tuple(x.to(device) for x in MiniMaxH3SetTimestepsStep.build_row_timesteps(vi,ai,0,0,nt,float(tv),float(ta),max(float(tv),g.keyframe_noise_aug),1.))
     bs.row_timestep_plan=[rr];t=time.perf_counter()
     _,b2=self.sub_blocks["denoiser"](g,bs,i=0,t=tv)
     bs.latents=sch.step(b2.noise_pred[0].float(),tv,bs.latents,return_dict=False)[0]
     bs.audio_latents=asc.step(b2.audio_noise_pred[0].float(),ta,bs.audio_latents,return_dict=False)[0]
     sync();traces.append(dict(step=j,video_sigma=vs[j],audio_sigma=aas[j],wall_seconds=time.perf_counter()-t))
     print(now(),a.case,arm,"NFE",j-start+1,flush=True)
    secs=time.perf_counter()-t0;nfe=len(vs)-1-start
    branch_meta[arm]=dict(nfe=base_steps+nfe,prefix_steps=base_steps,fork_steps=nfe,prefix_denoise_s=base_s,branch_denoise_s=secs,denoise_s=base_s+secs,video_sigmas=schedule(sch),audio_sigmas=schedule(asc),trace=traces,video_shift=shift,audio_shift=3)
    return cpu_pair(bs.latents,bs.audio_latents)
   # Actual disk restoration for the one authorized exact continuation case.
   if parity_needed:
    path=state_rec["snapshot_receipts"]["6"]["path"];z=torch.load(path,map_location="cpu",weights_only=True)
    assert sha(path)==state_rec["snapshot_receipts"]["6"]["sha256"] and z["completed_steps"]==6
    resumed=branch("resume20",(z["video"],z["audio"]),sv,sa,start=6,base_steps=6,base_s=pref[6],original_plan=True)
    preview["resume20"]=resumed
    raw_parity.update(resume_latent=dict(video=tsh(resumed[0]),audio=tsh(resumed[1])),latent_video_equal=bool(torch.equal(full[0],resumed[0])),latent_audio_equal=bool(torch.equal(full[1],resumed[1])),latent_video_maxabs=float((full[0]-resumed[0]).abs().max()),latent_audio_maxabs=float((full[1]-resumed[1]).abs().max()))
   for k,n in ((6,2),(6,3),(8,2)):
    f=[1,.5,0] if n==2 else [1,.65,.25,0]
    vs=[sv[k]*x for x in f];aas=[sa[k]*x for x in f]
    arm=f"fj_k{k}_j{n}";preview[arm]=branch(arm,snaps[k],vs,aas,base_steps=k,base_s=pref[k])
   for sh in (12,5):
    vs=schedule(new_sched(steps=8,shift=sh));aas=schedule(new_sched(steps=8,shift=3))
    arm=f"direct_8step_s{sh}";preview[arm]=branch(arm,initial,vs,aas,shift=sh)
   # Native unpatchify+decoder runs exactly once (continuous20 on the parity
   # case, direct8 s5 otherwise); all remaining variants use identical VAE ops.
   chosen="full20_replay" if parity_needed else "direct_8step_s5"
   bs.latents,bs.audio_latents=gpu_pair(full if parity_needed else preview[chosen])
   bs.row_timestep_plan=plan
   self.set_block_state(st,bs);state_rec["native_decoded_arm"]=chosen
   state_rec["native_loop_end"]=time.perf_counter()
   return g,st
 def rawrgb(ims):
  h=hashlib.sha256()
  for im in ims:h.update(np.asarray(im).tobytes())
  return h.hexdigest()
 def write_video(arm,ims,audio,rate,decode_s):
  j=jobs.get(arm)
  out=Path(j["output"]) if j else X/"artifacts/parity"/(arm+".mp4")
  rp=Path(j["receipt"]) if j else X/"reports/parity_runs"/(arm+".json")
  if load(rp).get("status")=="PASS":
   q=read(rp);assert sha(q["worker"]["video"]["path"])==q["worker"]["video"]["sha256"];return q["worker"]
  assert len(ims)==FRAMES and ims[0].size==(WIDTH,HEIGHT)
  out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix(".partial.mp4")
  raw_sha=rawrgb(ims);t=time.perf_counter()
  encode_video(ims,fps=FPS,output_path=str(tmp),audio=audio,audio_sample_rate=int(rate))
  check_video(tmp,audio=True);v=probe(tmp);check_shape(v);tmp.replace(out);v["path"]=str(out)
  enc=time.perf_counter()-t;meta=branch_meta[arm]
  w=dict(arm=arm,pilot=a.case,status="PASS",video=v,raw_rgb_sha256=raw_sha,physical_card=a.card,workflow="native t2va",seed=42,model_load_seconds=state_rec["model_load_seconds"],warm_condition_and_move_s=state_rec["condition_total_s"],decode_s=decode_s,encode_validate_s=enc,
    **meta,service_seconds=state_rec["condition_total_s"]+meta["denoise_s"]+decode_s+enc,decode_inclusive_s=meta["denoise_s"]+decode_s+enc,
    peak_allocated_mib=float(torch.cuda.max_memory_allocated()/2**20))
  write(rp,dict(id=j["id"] if j else arm,pilot=a.case,status="PASS",worker=w));state_rec["preview_arms"][arm]=w
  print(now(),a.case,arm,"DELIVERED",w["service_seconds"],flush=True);return w
 def pixel_compare(p,q):
  aa=frames(p);bb=frames(q);assert aa.shape==bb.shape==(FRAMES,HEIGHT,WIDTH,3)
  eq=bool(np.array_equal(aa,bb));diff=np.subtract(aa,bb,dtype=np.float32)
  mse=float(np.mean(diff*diff,dtype=np.float64));return dict(pixel_equal=eq,mp4_byte_equal=sha(p)==sha(q),rgb_sha_A=hashlib.sha256(aa.tobytes()).hexdigest(),rgb_sha_B=hashlib.sha256(bb.tobytes()).hexdigest(),mse=mse,psnr_db="inf" if mse==0 else float(10*math.log10(255**2/mse)),max_abs_pixel=float(abs(diff).max()))
 def stopt(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stopt)
 text=None;g=None;mgs=[]
 try:
  t=time.perf_counter();w=ModularPipeline.from_pretrained(str(M),local_files_only=True).blocks.get_workflow("t2va");te=w.sub_blocks.pop("text_encoder")
  assert "denoise.denoise" in w.sub_blocks;w.sub_blocks["denoise.denoise"]=ForkBlock()
  text,tm=load_block(te);g,gm=load_block(w);mgs=[tm,gm];assert gm.get_one(name="transformer") is not None
  state_rec["model_load_seconds"]=time.perf_counter()-t
  # Same workflow split and same CPU generator draw order as frozen P5.
  with torch.inference_mode():
   t=time.perf_counter();text.to(device);sync()
   st=text(prompt=c["prompt"]);emb=st.get("prompt_embeds").detach().cpu();tags=st.get("text_token_tags").detach().cpu()
   text.to("cpu");gc.collect();torch.cuda.empty_cache();g.to(device);sync()
   state_rec["condition_total_s"]=time.perf_counter()-t
   torch.cuda.reset_peak_memory_stats();state=g(prompt_embeds=emb.to(device),text_token_tags=tags,height=HEIGHT,width=WIDTH,num_frames=FRAMES,num_inference_steps=21,generator=torch.Generator(device="cpu").manual_seed(42),output_type="pil")
   sync();native_decode=time.perf_counter()-state_rec.pop("native_loop_end")
   arm=state_rec["native_decoded_arm"];ims=state.get("videos")[0];audio=state.get("audio")[0];rate=int(state.get("sampling_rate"))
   nrec=write_video(arm,ims,audio,rate,native_decode);del ims,audio,state
   runner=H3("cuda:0","cuda:0");runner.generation=g
   shape=(1,24,37,34,60);af=207
   def decode(arm):
    p=preview[arm];v,au=gpu_pair(p);t=time.perf_counter()
    ims,audio=runner.decode(unpatchify(v,shape,g.patch_size),au,af);sync();dt=time.perf_counter()-t
    r=write_video(arm,ims,audio,int(g.audio_sampling_rate),dt);del ims,audio,v,au;return r
   if parity_needed:
    rc=decode("resume20")
    pf=pixel_compare(nrec["video"]["path"],c["pure"]["video"]["path"]);pr=pixel_compare(nrec["video"]["path"],rc["video"]["path"])
    parity=dict(case=a.case,status="PASS" if pf["pixel_equal"] and pr["pixel_equal"] and raw_parity["latent_video_equal"] and raw_parity["latent_audio_equal"] else "HELD",frozen=pf,resume=pr,**raw_parity,continuous=nrec["video"],resumed=rc["video"],frozen_video=c["pure"]["video"],continuous_denoise_s=branch_meta["full20_replay"]["denoise_s"],resume_denoise_s=branch_meta["resume20"]["denoise_s"],snapshot=state_rec["snapshot_receipts"]["6"],at=now())
    write(X/"reports/parity.json",parity);print(now(),"PARITY",parity["status"],pf["psnr_db"],pr["psnr_db"],flush=True)
   for arm in manifest["arms"]:
    if arm==state_rec["native_decoded_arm"]:continue
    if load(jobs[arm]["receipt"]).get("status")=="PASS":
     state_rec["preview_arms"][arm]=read(jobs[arm]["receipt"])["worker"];continue
    decode(arm)
   state_rec["status"]="PASS";state_rec["finished_at"]=now()
 except BaseException as e:
  state_rec.update(status="YIELD" if isinstance(e,KeyboardInterrupt) else "FAIL",error=err(e),finished_at=now());print(state_rec["error"]["traceback"],flush=True)
 finally:
  write(done,state_rec)
  del text,g
  for m in mgs:
   for i in list(m.get_ids()):m.remove(i)
  gc.collect();torch.cuda.empty_cache()
 return 0 if state_rec["status"]=="PASS" else 75 if state_rec["status"]=="YIELD" else 1
if __name__=="__main__":raise SystemExit(main())
