from common import *
from p19_contract import verify
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=verify()
 import p7_worker as p7;p7.set_imports("fun")
 import torch,inspect,diffusers,transformers
 from videox_fun.pipeline import WanFunControlPipeline
 from videox_fun.utils.utils import get_video_to_video_latent
 js=read(X/"configs/smoke_jobs.json");qs=[j for j in js if j["renderer"]=="wan"]
 rs=[]
 for j in qs:
  p=j.get("depth");control,mask,ref,clip=get_video_to_video_latent(p["path"] if p else None,81,[480,832],fps=16,ref_image=None)
  assert ref is None and clip is None
  if p:
   assert list(control.shape)==[1,3,81,480,832] and control.min()>=0 and control.max()<=1 and control.std()>0
   rs.append({"id":j["id"],"shape":list(control.shape),"range":[float(control.min()),float(control.max())],"std":float(control.std())})
  else:
   assert control is mask is None;rs.append({"id":j["id"],"control_is_none":True,"reference_is_none":True})
 src=Path(inspect.getsourcefile(WanFunControlPipeline));s=src.read_text()
 assert "control_video_latents = torch.zeros_like(latents)" in s and "ref_image_latentes_conv_in = torch.zeros_like(latents)" in s and "clip_context = torch.zeros_like(clip_context)" in s
 assert not torch.cuda.is_initialized()
 write(X/"reports/cpu_fun_preflight.json",{"status":"PASS","at":now(),"source":{"path":str(src),"sha256":sha(src)},"imports":True,"native_zero_control_branch":True,"same_backbone_pure":True,"input_test":rs,"versions":{"torch":torch.__version__,"diffusers":diffusers.__version__,"transformers":transformers.__version__},"call_signature":str(inspect.signature(WanFunControlPipeline.__call__)),"no_gpu":True})
 print("P19 exact Fun format and native None-control CPU PASS",flush=True)
if __name__=="__main__":main()
