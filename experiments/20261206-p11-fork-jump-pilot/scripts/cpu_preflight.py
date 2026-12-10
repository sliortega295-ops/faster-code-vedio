"""No-CUDA preflight for safety, condition layout and evaluator arithmetic."""
from common import *
from gpu_helpers import parse_snapshot,idle,release_verified
from owned_process import classify_guard,conflict,Owned,ident
import argparse,sys,signal,subprocess
def main():
 p=argparse.ArgumentParser();p.add_argument("--h3-layout",action="store_true");a=p.parse_args()
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 if a.h3_layout:
  import torch
  from diffusers.modular_pipelines.minimax_h3.modular_pipeline import video_latent_num_frames,audio_latent_num_frames
  from diffusers.modular_pipelines.minimax_h3.before_denoise import MiniMaxH3Ref2VAPrepareLayoutStep,patchify_video_latents
  from diffusers.schedulers.scheduling_minimax_h3 import MiniMaxH3Scheduler
  from cvm.video import stream_seed
  n=video_latent_num_frames(124,17,5);af=audio_latent_num_frames(124);assert n==37 and af==207
  t=torch.randn((1,24,n,34,60),generator=torch.Generator(device="cpu").manual_seed(stream_seed(42,"sdedit_base_noise")))
  rows=patchify_video_latents(t,(1,2,2));assert tuple(rows.shape)==(18870,96),rows.shape
  layout=MiniMaxH3Ref2VAPrepareLayoutStep.build_ref2va_packed_sequence(torch.ones(8,dtype=torch.long),[],[],[],37,34,60,af,(1,2,2),2,2,0)
  pos,tags,vi,ai,ti,nv,na=layout
  assert nv==na==0 and len(vi)==18870 and len(ai)==414 and len(ti)==8,(nv,na,len(vi),len(ai),len(ti))
  sig={}
  for sh in (12,3):
   c=MiniMaxH3Scheduler(shift=sh);c.set_timesteps(21,device="cpu");assert len(c.timesteps)==20 and len(c.sigmas)==21
   sig[str(sh)]=c.sigmas.tolist()
  write(X/"reports/h3_layout_preflight.json",dict(status="PASS",at=now(),cpu_only=True,no_reference_rows=nv,target_rows=len(vi),row_width=rows.shape[1],latent_shape=list(t.shape),sigmas=sig,source="installed upstream ref2va layout+H3 solver"))
  print("H3_EMPTY_REF_CPU_LAYOUT PASS",len(vi),nv,len(ai),flush=True)
  return
 g=lambda i,u,m,v:{"index":i,"uuid":u,"used_mib":m,"util_pct":v}
 q=[g(i,"GPU-"+str(i),0,0) for i in range(8)]
 s={"gpus":q,"compute_apps":[],"unreadable_cards":[]}
 assert [r["index"] for r in idle(s)]==list(ALLOWED)
 s["compute_apps"]=[{"uuid":"GPU-1","pid":999999,"used_mib":1}]
 assert 1 not in [r["index"] for r in idle(s)]
 c=conflict(s,1,{})
 assert classify_guard(c)[0]=="YIELD_FOREIGN"
 s["compute_apps"]=[];s["gpus"][1]["used_mib"]=1
 assert 1 not in [r["index"] for r in idle(s)] and classify_guard(conflict(s,1,{}))[0]=="DRIVER_INIT_JITTER"
 assert not release_verified(s,{1},set())
 s["gpus"][1]["used_mib"]=0;assert release_verified(s,{1},set())
 # Exercise actual process identity capture and owned-only cleanup using two
 # CPU sleep processes; the unrelated process must survive.
 one=subprocess.Popen(["sleep","30"],start_new_session=True);unrelated=subprocess.Popen(["sleep","30"],start_new_session=True)
 try:
  o=Owned(one);assert one.pid in o.members() and unrelated.pid not in o.members()
  o.stop(grace=.3);assert one.poll() is not None and unrelated.poll() is None
 finally:
  if one.poll() is None:one.terminate();one.wait()
  unrelated.terminate();unrelated.wait()
 from report import ci,paired_delta,afc_bounds
 z=[dict(block="a",seed=42,x=1),dict(block="a",seed=2027,x=1),dict(block="b",seed=42,x=0),dict(block="b",seed=2027,x=0)]
 c=ci(z,"x");assert c["mean"]==.5 and c["valid_blocks"]==2 and c["valid_rows"]==4
 b=afc_bounds([dict(afc=1),dict(afc=None)]);assert b["lower_bound"]==.5 and b["upper_bound"]==1
 write(X/"reports/guard_preflight.json",dict(status="PASS",at=now(),cpu_only=True,tests=["strict ALLOWED", "exclude foreign process even 1 MiB", "processless init jitter only after admission", "cleanup zero threshold", "owned-only actual CPU process test","scene-cluster bootstrap not frame/seed pseudo-replication","AFC missing bounds"]))
 print("GUARD_STATISTICS_CPU_PREFLIGHT PASS",flush=True)
if __name__=="__main__":main()
