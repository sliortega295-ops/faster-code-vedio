from common import *
from p19_contract import verify
import csv,yaml,shutil
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 verify()
 import torch,inspect
 import edenlive.inference.offline as offline
 from edenlive.data.recording_manifest import RecordingManifestDataset
 from edenlive.inference.engine import InferenceEngine
 src=D/"repos/EdenLive/edenlive/configs/wan22_5b_720p_few_step.yaml";cfg=yaml.safe_load(src.read_text())
 assert cfg["model"]["proxy_dino"]["enabled"] and cfg["inference"]["use_image_condition"] and cfg["inference"]["num_inference_steps"]==4
 adapter=D/"repos/EdenLive/edenlive/models/adapters/wan22_diffusers/adapter.py";assert "Wan proxy-DINO conditioning requires a 'video_context' condition" in adapter.read_text()
 rows=[]
 for j in read(X/"configs/smoke_jobs.json"):
  if j["renderer"]!="eden":continue
  co=read(j["coding_receipt"]);root=X/"artifacts/cpu_eden_smoke"/j["id"];stage=root/"input";stage.mkdir(parents=True,exist_ok=True)
  for name,rec in (("recording.mp4",co["proxy"]),("cover.png",co["cover"])):
   f=stage/name
   if not f.exists():f.symlink_to(Path(rec["path"]).resolve())
   assert sha(f)==rec["sha256"]
  write(stage/"prompts.json",{"staticPrompt":Path(j["prompt_path"]).read_text().strip(),"dynamicPrompts":[],"durationMs":round(co["proxy"]["duration_seconds"]*1000)})
  f=root/"manifest.csv"
  with f.open("w",newline="") as w:
   dw=csv.DictWriter(w,fieldnames=["id","prompt","proxy_video","first_frame"]);dw.writeheader();dw.writerow({"id":"candidate","prompt":Path(j["prompt_path"]).read_text().strip(),"proxy_video":str(stage/"recording.mp4"),"first_frame":str(stage/"cover.png")})
  params=cfg["data"]["dataset"]["params"].copy();params.update(path=str(f),root=str(root),max_frames=None)
  ds=RecordingManifestDataset(**params);x=ds[0]
  # Archive exact object type and shape. Dataset code mandatory proxy/cover
  # is checked independently in source. Avoid model load in this CPU gate.
  def describe(v,depth=0):
   if depth>3:return str(type(v))
   if hasattr(v,"shape"):return {"shape":list(v.shape),"dtype":str(v.dtype)}
   if isinstance(v,dict):return {str(k):describe(a,depth+1) for k,a in v.items()}
   if isinstance(v,(str,int,float,bool)) or v is None:return v
   if hasattr(v,"__dict__"):return describe(vars(v),depth+1)
   if isinstance(v,(list,tuple)):return [describe(a,depth+1) for a in v[:4]]
   return str(type(v))
  rows.append({"id":j["id"],"decoded_dataset":describe(x)})
 assert len(rows)==2 and not torch.cuda.is_initialized()
 write(X/"reports/cpu_eden_preflight.json",{"status":"PASS","at":now(),"upstream_config_sha256":sha(src),"source_adapter_sha256":sha(adapter),"dataset_required_proxy":True,"use_image_condition":True,"native_pure_supported":False,"pure_reason":"frozen official 5B RGB config must supply video_context for Proxy-DINO, plus use_image_condition=true and first-frame input; disabling/zeroing control would be an unvalidated different conditioning protocol","smoke_inputs":rows,"dataset_parameters":cfg["data"]["dataset"]["params"],"no_gpu":True})
 print("P19 Eden official recording-manifest CPU PASS; native pure not supported",flush=True)
if __name__=="__main__":main()
