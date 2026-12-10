"""Resident native t2va worker. Exact P11 native loop/branch arithmetic, with
only k=8 and direct-8 schedules retained. One text and one generation load per group.
New Easy native20 generated once; k8 raw-latent/RGB parity on one new case."""
from common import *
from p13_worker_admit import admit
import argparse,signal,gc,sys
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--group",required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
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
 device=torch.device("cuda:0");M=D/"models/MiniMax-H3-ref2va";m=read(X/"configs/p13_manifest.json")
 cases={c["id"]:c for c in m["cases"]};ids=read(a.group);grp=Path(a.group).stem
 out=X/"reports/native_groups"/(grp+".json");worker_rec={"status":"RUNNING","worker":a.worker_id,"group":ids,"card":a.card,"started_at":now(),"pre_gpu_snapshot":first,"task_receipts":[]}
 def valid(j):
  r=load(j["receipt"])
  if r.get("status")!="PASS":return False
  v=r["worker"]["video"];assert sha(v["path"])==v["sha256"];return True
 def complete(c):
  js=c["preview_jobs"]+([c["pure_job"]] if c["new_easy"] else [])
  return all(valid(j) for j in js) and (not c["parity_case"] or load(X/"reports/k8_parity.json").get("status")=="PASS")
 todo=[cases[i] for i in ids if not complete(cases[i])]
 if not todo:write(out,{"status":"PASS","group":ids,"reused":True,"at":now()});return 0
 def sync():torch.cuda.synchronize()
 def tsh(x):return hashlib.sha256(x.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()).hexdigest()
 def cpu_pair(v,au):return (v.detach().cpu().clone(),au.detach().cpu().clone())
 def gpu_pair(p):return tuple(z.to(device).clone() for z in p)
 def load_block(b):
  mg=ComponentsManager();p=b.init_pipeline(str(M),components_manager=mg);p.load_components(dtype=torch.bfloat16);return p,mg
 def schedule(s):return [float(x) for x in s.sigmas.cpu()]
 def new_sched(sig=None,steps=None,shift=12,begin=None):
  s=MiniMaxH3Scheduler(shift=shift)
  if sig is not None:s.set_timesteps(device=device,sigmas=sig)
  else:s.set_timesteps(steps+1,device=device)
  if begin is not None:s.set_begin_index(begin)
  return s
 def rawrgb(ims):
  h=hashlib.sha256()
  for im in ims:h.update(np.asarray(im).tobytes())
  return h.hexdigest()
 cur={};mgs=[];text=None;g=None
 class ForkBlock(MiniMaxH3DenoiseStep):
  @torch.no_grad()
  def __call__(self,g,st):
   c=cur["case"];r=cur["receipt"];bs=self.get_block_state(st);assert bs.num_condition_video_rows==bs.num_condition_audio_rows==0
   sv,sa=schedule(g.scheduler),schedule(g.audio_scheduler);assert len(sv)==len(sa)==21
   assert sv==m["scheduler"]["video"] and sa==m["scheduler"]["audio"]
   plan=bs.row_timestep_plan;ao=bs.audio_timesteps;initial=cpu_pair(bs.latents,bs.audio_latents)
   r["initial_noise"]=dict(video_sha256=tsh(initial[0]),audio_sha256=tsh(initial[1]),video_shape=list(initial[0].shape),audio_shape=list(initial[1].shape))
   assert r["initial_noise"]==m["expected_initial_noise"],(c["id"],r["initial_noise"])
   r["native_scheduler"]=dict(video=sv,audio=sa,video_shift=g.scheduler.shift,audio_shift=g.audio_scheduler.shift)
   assert r["native_scheduler"]==m["scheduler"]
   sync();r["native_setup_s"]=time.perf_counter()-cur["pipeline_start"]
   pref={0:0.};total=0.;snaps={};preview=cur["preview"];branch_meta=cur["meta"]
   need_full=c["new_easy"] and (not valid(c["pure_job"]) or c["parity_case"] and load(X/"reports/k8_parity.json").get("status")!="PASS")
   for i in range(20 if need_full else 8):
    t=bs.timesteps[i];at=ao[i];k=i+1
    before=(bs.latents.clone(),bs.audio_latents.clone()) if k==8 else None
    sync();ts=time.perf_counter();g,bs=self.loop_step(g,bs,i=i,t=t);sync();dt=time.perf_counter()-ts;total+=dt;pref[k]=total
    r["prefix_trace"].append(dict(step=k,video_sigma=sv[i],audio_sigma=sa[i],seconds=dt))
    if before:
     # Exact P11 x0 sign, input of eighth NFE; snapshot is after eighth Euler update.
     xv=before[0]+(1-t.to(device=device,dtype=before[0].dtype))*bs.noise_pred[0].float()
     xa=before[1]+(1-at.to(device=device,dtype=before[1].dtype))*bs.audio_noise_pred[0].float()
     preview["x0_k8"]=cpu_pair(xv,xa);snaps[8]=cpu_pair(bs.latents,bs.audio_latents)
     branch_meta["x0_k8"]=dict(nfe=8,prefix_steps=8,fork_steps=0,denoise_s=pref[8],prefix_denoise_s=pref[8],branch_denoise_s=0.,x0_prediction_sigma=sv[i],x0_audio_sigma=sa[i],snapshot_sigma=sv[8],snapshot_audio_sigma=sa[8],video_sigmas=sv[:9],audio_sigmas=sa[:9])
     q=X/"artifacts/snapshots"/c["id"]/"x_t08.pt";q.parent.mkdir(parents=True,exist_ok=True);tmp=q.with_suffix(".partial.pt")
     torch.save({"video":snaps[8][0],"audio":snaps[8][1],"completed_steps":8,"next_sigma_video":sv[8],"next_sigma_audio":sa[8],"video_sigmas":sv,"audio_sigmas":sa,"case":c["id"],"seed":42,"model":str(M)},tmp);tmp.replace(q)
     r["snapshot"]={"path":str(q),"sha256":sha(q),"video_sha256":tsh(snaps[8][0]),"audio_sha256":tsh(snaps[8][1])}
    print(now(),c["id"],"PREFIX",k,round(dt,3),flush=True)
   full=cpu_pair(bs.latents,bs.audio_latents) if need_full else None
   if full is not None:
    branch_meta["pure20"]=dict(nfe=20,prefix_steps=20,fork_steps=0,denoise_s=pref[20],prefix_denoise_s=pref[20],branch_denoise_s=0.,video_sigmas=sv,audio_sigmas=sa)
   fields=bs.denoiser_input_fields;vi=fields["video_indices"].cpu();ai=fields["audio_indices"].cpu();nt=fields["text_indices"].numel()
   def branch(arm,initial_pair,vs,aas,start=0,base_steps=0,base_s=0.,original_plan=False,shift=12):
    sch=new_sched(sig=vs,shift=shift,begin=start if start else None);asc=new_sched(sig=aas,shift=3,begin=start if start else None);bs.latents,bs.audio_latents=gpu_pair(initial_pair)
    traces=[];sync();t0=time.perf_counter()
    for j in range(start,len(vs)-1):
     tv,ta=sch.timesteps[j],asc.timesteps[j]
     rr=plan[j] if original_plan else tuple(x.to(device) for x in MiniMaxH3SetTimestepsStep.build_row_timesteps(vi,ai,0,0,nt,float(tv),float(ta),max(float(tv),g.keyframe_noise_aug),1.))
     bs.row_timestep_plan=[rr];t=time.perf_counter();_,b2=self.sub_blocks["denoiser"](g,bs,i=0,t=tv)
     bs.latents=sch.step(b2.noise_pred[0].float(),tv,bs.latents,return_dict=False)[0];bs.audio_latents=asc.step(b2.audio_noise_pred[0].float(),ta,bs.audio_latents,return_dict=False)[0]
     sync();traces.append(dict(step=j,video_sigma=vs[j],audio_sigma=aas[j],wall_seconds=time.perf_counter()-t));print(now(),c["id"],arm,"NFE",j-start+1,flush=True)
    secs=time.perf_counter()-t0;nfe=len(vs)-1-start
    branch_meta[arm]=dict(nfe=base_steps+nfe,prefix_steps=base_steps,fork_steps=nfe,prefix_denoise_s=base_s,branch_denoise_s=secs,denoise_s=base_s+secs,video_sigmas=schedule(sch),audio_sigmas=schedule(asc),trace=traces,video_shift=shift,audio_shift=3)
    return cpu_pair(bs.latents,bs.audio_latents)
   if c["parity_case"] and full is not None and load(X/"reports/k8_parity.json").get("status")!="PASS":
    ss=torch.load(r["snapshot"]["path"],map_location="cpu",weights_only=True);assert sha(r["snapshot"]["path"])==r["snapshot"]["sha256"] and ss["completed_steps"]==8
    resumed=branch("resume20_k8",(ss["video"],ss["audio"]),sv,sa,start=8,base_steps=8,base_s=pref[8],original_plan=True);preview["resume20_k8"]=resumed
    cur["parity"]=dict(latent_video_equal=bool(torch.equal(full[0],resumed[0])),latent_audio_equal=bool(torch.equal(full[1],resumed[1])),full_video_sha256=tsh(full[0]),resumed_video_sha256=tsh(resumed[0]),full_audio_sha256=tsh(full[1]),resumed_audio_sha256=tsh(resumed[1]),extra_proof_nfe=12,extra_proof_denoise_s=branch_meta["resume20_k8"]["branch_denoise_s"])
   preview["fj_k8_j2"]=branch("fj_k8_j2",snaps[8],[sv[8]*x for x in (1,.5,0)],[sa[8]*x for x in (1,.5,0)],base_steps=8,base_s=pref[8])
   vs=schedule(new_sched(steps=8,shift=12));aas=schedule(new_sched(steps=8,shift=3))
   preview["direct_8step_s12"]=branch("direct_8step_s12",initial,vs,aas,shift=12)
   chosen="pure20" if full is not None else "direct_8step_s12"
   bs.latents,bs.audio_latents=gpu_pair(full if full is not None else preview[chosen]);bs.row_timestep_plan=plan
   self.set_block_state(st,bs);r["native_decoded_arm"]=chosen;cur["native_loop_end"]=time.perf_counter()
   return g,st
 def write_video(arm,ims,audio,rate,decode_s):
  c=cur["case"];r=cur["receipt"];j=next(j for j in c["preview_jobs"]+[c["pure_job"]] if j["method"]==arm)
  if valid(j):return read(j["receipt"])["worker"]
  dest=Path(j["output"]);dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_name(dest.stem+"."+a.worker_id+".partial.mp4")
  assert len(ims)==FRAMES and ims[0].size==(WIDTH,HEIGHT);raw=rawrgb(ims);t=time.perf_counter()
  encode_video(ims,fps=FPS,output_path=str(tmp),audio=audio,audio_sample_rate=int(rate));check_video(tmp,audio=True);v=probe(tmp);check_shape(v);tmp.replace(dest);v["path"]=str(dest)
  enc=time.perf_counter()-t;meta=cur["meta"][arm];core=r["native_setup_s"]+meta["denoise_s"]+decode_s+enc
  w=dict(arm=arm,pilot=c["id"],status="PASS",video=v,raw_rgb_sha256=raw,physical_card=a.card,worker_id=a.worker_id,workflow="native t2va resident (exact P11 arithmetic)",seed=42,model_load_seconds=worker_rec["model_load_seconds"],condition_s=r["condition_s"],resident_setup_s=r["native_setup_s"],decode_s=decode_s,encode_validate_s=enc,core_seconds=core,core_basis="synchronized native setup+denoise+decode+encode; resident, excludes one-time model device movement/load",service_seconds=r["condition_s"]+core,peak_allocated_mib=float(torch.cuda.max_memory_allocated()/2**20),**meta)
  write(j["receipt"],dict(id=j["id"],pilot=c["id"],status="PASS",worker=w));r["arms"][arm]=w
  print(now(),c["id"],arm,"DELIVERED",round(core,2),flush=True);return w
 def stop(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop)
 try:
  t=time.perf_counter();w=ModularPipeline.from_pretrained(str(M),local_files_only=True).blocks.get_workflow("t2va");te=w.sub_blocks.pop("text_encoder")
  assert "denoise.denoise" in w.sub_blocks;w.sub_blocks["denoise.denoise"]=ForkBlock()
  text,tm=load_block(te);g,gm=load_block(w);mgs=[tm,gm];assert gm.get_one(name="transformer") is not None
  worker_rec["model_load_seconds"]=time.perf_counter()-t
  embeddings={}
  with torch.inference_mode():
   t=time.perf_counter();text.to(device);sync();worker_rec["text_move_s"]=time.perf_counter()-t
   for c in todo:
    assert sha(c["prompt_path"])==c["prompt_sha256"]
    t=time.perf_counter();st=text(prompt=c["prompt"]);sync();emb=st.get("prompt_embeds").detach().cpu().clone();tags=st.get("text_token_tags").detach().cpu().clone()
    embeddings[c["id"]]=(emb,tags,time.perf_counter()-t);del st
   t=time.perf_counter();text.to("cpu");gc.collect();torch.cuda.empty_cache();g.to(device);sync();worker_rec["generation_move_s"]=time.perf_counter()-t
   write(X/"reports/workers"/(a.worker_id+".json"),worker_rec)
   runner=H3("cuda:0","cuda:0");runner.generation=g;shape=(1,24,37,34,60);af=207
   for c in todo:
    r={"case":c["id"],"status":"RUNNING","worker_id":a.worker_id,"card":a.card,"started_at":now(),"prefix_trace":[],"arms":{}}
    emb,tags,cs=embeddings[c["id"]];r["condition_s"]=cs;cur.clear();cur.update(case=c,receipt=r,preview={},meta={},pipeline_start=time.perf_counter())
    assert tags.device.type=="cpu";torch.cuda.reset_peak_memory_stats();state=g(prompt_embeds=emb.to(device),text_token_tags=tags,height=HEIGHT,width=WIDTH,num_frames=FRAMES,num_inference_steps=21,generator=torch.Generator(device="cpu").manual_seed(42),output_type="pil")
    sync();native_decode=time.perf_counter()-cur["native_loop_end"];arm=r["native_decoded_arm"];ims=state.get("videos")[0];audio=state.get("audio")[0];rate=int(state.get("sampling_rate"))
    nrec=write_video(arm,ims,audio,rate,native_decode);full_rgb=rawrgb(ims);del ims,audio,state
    def decode(k,save=True):
     pair=cur["preview"][k];v,au=gpu_pair(pair);t=time.perf_counter();ims,audio=runner.decode(unpatchify(v,shape,g.patch_size),au,af);sync();dt=time.perf_counter()-t
     raw=rawrgb(ims)
     if save:write_video(k,ims,audio,int(g.audio_sampling_rate),dt)
     del ims,audio,v,au;return raw,dt
    if "parity" in cur:
     rr,ds=decode("resume20_k8",False);q=cur["parity"]|{"case":c["id"],"snapshot":r["snapshot"],"full_raw_rgb_sha256":full_rgb,"resumed_raw_rgb_sha256":rr,"raw_rgb_equal":full_rgb==rr,"extra_proof_decode_s":ds,"at":now()}
     q["status"]="PASS" if q["latent_video_equal"] and q["latent_audio_equal"] and q["raw_rgb_equal"] else "HELD";write(X/"reports/k8_parity.json",q);assert q["status"]=="PASS",q
    for j in c["preview_jobs"]:
     k=j["method"]
     if k==arm or valid(j):continue
     decode(k)
    assert complete(c),c["id"]
    r["status"]="PASS";r["finished_at"]=now();write(X/"reports/native_cases"/(c["id"]+".json"),r);worker_rec["task_receipts"].append(c["id"]);write(X/"reports/workers"/(a.worker_id+".json"),worker_rec)
    cur.clear();gc.collect()
  worker_rec["status"]="PASS"
 except BaseException as e:
  worker_rec.update(status="YIELD" if isinstance(e,KeyboardInterrupt) or isinstance(e,SystemExit) and e.code==75 else "FAIL",error=err(e));print(worker_rec["error"]["traceback"],flush=True)
 finally:
  worker_rec["finished_at"]=now();write(X/"reports/workers"/(a.worker_id+".json"),worker_rec);write(out,worker_rec)
  del text,g
  for mg in mgs:
   for i in list(mg.get_ids()):mg.remove(i)
  gc.collect();torch.cuda.empty_cache()
 return 0 if worker_rec["status"]=="PASS" else 75 if worker_rec["status"]=="YIELD" else 1
if __name__=="__main__":raise SystemExit(main())
