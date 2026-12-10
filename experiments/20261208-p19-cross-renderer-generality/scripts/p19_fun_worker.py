"""Exact P7 controlled Fun worker functions, plus native same-checkpoint
None-control arm. Observer hashes initial latents BEFORE control encoding.
No extra generation, no quality-based retry."""
from common import *
from p19_worker_common import *
from p15_worker_admit import admit
import argparse,sys,signal
def tsh(x):
 import torch
 return hashlib.sha256(x.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--group",required=True);p.add_argument("--card",type=int,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 first=admit(a.card)
 from p19_contract import verify
 verify(gpu=True,history=False)
 import p7_worker as p7
 p7.set_imports("fun")
 import torch,numpy as np
 from videox_fun.utils.utils import get_video_to_video_latent
 admit(a.card,allow_own=True,initial_proof=first);torch.cuda.init();assert torch.cuda.device_count()==1
 jobs=read(a.group);jobs.sort(key=lambda j:hashlib.sha256(("p19-fixed:"+j["id"]).encode()).hexdigest())
 rec={"status":"RUNNING","worker_id":a.worker_id,"card":a.card,"physical_card":a.card,"pre_admit":first,"started_at":now(),"delivered":[]};rpath=X/"reports/workers"/(a.worker_id+".json");write(rpath,rec)
 pipe=None;current={};load_s=None
 def stop(*_):raise KeyboardInterrupt("OWNED_YIELD")
 signal.signal(signal.SIGTERM,stop)
 # Exact P7 technical test is a diagnostic, not a quality-selection rule.
 # If a well-formed video happens to be flat, still score it once.
 oldtech=p7.technical
 def tech(v,j):
  try:return oldtech(v,j)
  except AssertionError as e:
   if str(e)!="blank/near-constant generated video":raise
   arr=p7.frames(v);gray=arr.astype(np.float32).mean(axis=-1)
   return {"nonblank":False,"gray_std":float(gray.std()),"spatial_gray_std_mean":float(gray.std(axis=(1,2)).mean()),"frames_decoded":len(arr),"technical_only_not_semantic_quality":True,"no_quality_based_regeneration":True}
 p7.technical=tech
 def pure(j):
  prompt=Path(j["prompt_path"]).read_text().strip();assert sha(j["prompt_path"])==j["prompt_sha256"]
  t0=time.perf_counter();count=0
  def cb(p,i,t,kw):
   nonlocal count
   count+=1;return kw
  generator=torch.Generator(device="cuda:0").manual_seed(42)
  control,mask,ref,clip=get_video_to_video_latent(None,video_length=p7.N,sample_size=[p7.H,p7.W],fps=p7.FPS,ref_image=None)
  assert control is mask is ref is clip is None
  torch.cuda.synchronize();t=time.perf_counter()
  with torch.no_grad():out=pipe(prompt=prompt,negative_prompt=p7.NEGATIVE,width=p7.W,height=p7.H,num_inference_steps=50,generator=generator,callback_on_step_end=cb,num_frames=p7.N,guidance_scale=6.0,control_video=None,ref_image=None,clip_image=None).videos
  torch.cuda.synchronize();dt=time.perf_counter()-t
  x=out.detach().cpu().numpy() if isinstance(out,torch.Tensor) else np.asarray(out);assert x.shape==(1,3,p7.N,p7.H,p7.W)
  v=p7.save(x[0].transpose(1,2,3,0),j["output"]);qa=p7.technical(v,j)
  return {"video":v,"inputs":{"control_video":None,"ref_image":None,"clip_image":None,"source":"official native zero-control / zero-ref / zero-clip latent path, no separate checkpoint"},"prompt_used":prompt,"negative_prompt":p7.NEGATIVE,"inference_seconds":dt,"service_seconds":time.perf_counter()-t0,"requested_steps":50,"actual_steps":count,"guidance":6.0,"technical":qa}
 def init():
  nonlocal pipe,load_s
  t=time.perf_counter();asset=read(X/"reports/assets_fun.json");pipe=p7.load("fun",Path(asset["model_path"]));torch.cuda.synchronize();load_s=time.perf_counter()-t
  n=sum(v.numel() for v in pipe.transformer.state_dict().values());assert n==asset["parameters"]["tensor_elements"]==1564502336
  model_params={k:sum(v.numel() for v in getattr(pipe,k).parameters()) for k in ("transformer","text_encoder","vae","clip_image_encoder")}
  rec.update(model_load_seconds=load_s,model_parameters=model_params,transformer_state_elements=n,scheduler=dict(pipe.scheduler.config));write(rpath,rec)
  lat=pipe.prepare_latents;ctr=pipe.prepare_control_latents
  def lat_obs(*args,**kw):
   x=lat(*args,**kw);current["initial_latents"]={"shape":list(x.shape),"sha256":tsh(x)};return x
  def ctrl_obs(*args,**kw):
   x=ctr(*args,**kw);current["control_encode_calls"]=current.get("control_encode_calls",0)+1;return x
  pipe.prepare_latents=lat_obs;pipe.prepare_control_latents=ctrl_obs
  print(now(),"P19 FUN resident READY",load_s,n,flush=True)
 try:
  while True:
   if (X/"reports/STOP").exists():raise KeyboardInterrupt("stage stop")
   remaining=[j for j in jobs if not terminal(j)]
   if not remaining:break
   claimed=False
   for j in remaining:
    with claim(j) as ok:
     if not ok:continue
     claimed=True;n=attempt(j)
     if n is None:break
     if pipe is None:init()
     current.clear();current["control_encode_calls"]=0;torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();peak=Peak(a.card);t=time.perf_counter()
     w={"seed":42,"renderer":"wan","family":"fun","worker_id":a.worker_id,"physical_card":a.card,"model_load_seconds":load_s,"raw_prompt_sha256":j["prompt_sha256"],"model_parameters":rec["model_parameters"],"transformer_state_elements":rec["transformer_state_elements"],"scheduler":rec["scheduler"]}
     r={"id":j["id"],"pilot":j["pilot"],"status":"FAIL","attempt":n,"started_at":now(),"worker":w}
     try:
      print(now(),"FUN START",j["id"],flush=True)
      w.update(pure(j) if j["arm"]=="pure" else p7.generate(pipe,"fun",j));w.update(current)
      assert w["actual_steps"]==50 and w["initial_latents"] and w["control_encode_calls"]==(0 if j["arm"]=="pure" else 1)
      assert w["prompt_used"]==Path(j["prompt_path"]).read_text().strip()
      if j["arm"]!="pure":assert w["inputs"]["depth"]["sha256"]==j["depth"]["sha256"] and w["inputs"]["reference_image"] is None
      r["status"]="PASS";rec["delivered"].append(j["id"])
     except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
     finally:
      w.update(peak.finish());w["torch_peak_memory"]={"allocated_mib":torch.cuda.max_memory_allocated()/2**20,"reserved_mib":torch.cuda.max_memory_reserved()/2**20};w["attempt_seconds"]=time.perf_counter()-t;r["finished_at"]=now();write(j["receipt"],r);write(rpath,rec)
     print(now(),"FUN DONE",j["id"],r["status"],w.get("inference_seconds"),flush=True)
     if j["smoke"] and r["status"]!="PASS":raise RuntimeError("predeclared Fun smoke failed")
     break
   if not claimed:break
  rec["status"]="PASS"
 except BaseException as e:rec.update(status="FAIL",error=err(e));print(rec["error"]["traceback"],flush=True)
 finally:
  if pipe is not None:del pipe;torch.cuda.empty_cache()
  rec["finished_at"]=now();write(rpath,rec)
  write(X/"reports/renderer_groups"/(Path(a.group).stem+".json"),{"status":rec["status"],"worker_id":a.worker_id,"card":a.card,"delivered":rec["delivered"],"error":rec.get("error"),"at":now()})
 return int(rec["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
