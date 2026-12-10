from common import *
from vllm.multimodal.media.video import VideoMediaIO
from vllm.multimodal.media.image import ImageMediaIO
from transformers import AutoProcessor
import base64,torch
assert not torch.cuda.is_available()
io=VideoMediaIO(ImageMediaIO(),num_frames=-1,video_backend="qwen3_vl",fps=2)
processor=AutoProcessor.from_pretrained(str(D/"models/Qwen3.8-27B"),local_files_only=True)
paths={}
for c in CASES:
    paths[c+"_official_proxy"]=DATA/"Cases"/c/"code_video.mp4"
for p in sorted((X/"artifacts/h3").glob("*/*.mp4")):
    paths[p.parent.name+"_"+p.stem]=p
for p in sorted((X/"reports/runs").glob("edenlive__*.json")):
    if ".attempt" in p.name: continue
    z=read(p)
    if z.get("status")=="PASS":paths[z["id"]]=Path(z["worker"]["video"]["path"])
out={}
for name,p in paths.items():
    print("CPU video loader",name,flush=True)
    frame,meta=io.load_base64("video/mp4",base64.b64encode(p.read_bytes()).decode("ascii"))
    rec={"path":str(p),"decoded_shape":list(frame.shape),"metadata":meta}
    try:
        v=processor.video_processor(videos=[frame],video_metadata=[{k:v for k,v in meta.items() if k!="do_sample_frames"}],fps=2,do_sample_frames=False,return_tensors="pt")
        rec["processor_tensors"]={k:list(x.shape) for k,x in v.items() if hasattr(x,"shape")}
        rec["processor_status"]="PASS"
    except Exception as e:
        rec["processor_status"]="FAIL";rec["processor_error"]=record_error(e)
    print(name,rec["decoded_shape"],rec["processor_status"],rec.get("processor_tensors"),flush=True)
    # metadata from NumPy may contain ndarray; normalize for JSON.
    rec["metadata"]=json.loads(json.dumps(meta,default=lambda x:x.tolist() if hasattr(x,"tolist") else str(x)))
    out[name]=rec
    write(X/"reports/qwen_media_preflight_v2.json",out)

