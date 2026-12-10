"""Independent, bounded semantic detection and SAM region evidence. Runs only after CPU gate."""
from common import *
from gpu_helpers import admit
import argparse,signal,gc
SAMPLE=[0,15,31,46,62,77,93,108,123]
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--queue",type=Path,required=True);p.add_argument("--worker-id",required=True);a=p.parse_args()
 first=admit(a.card)
 import numpy as np,torch
 from PIL import Image
 from transformers import AutoProcessor,AutoModelForZeroShotObjectDetection,SamModel,SamProcessor
 from torchvision.ops import nms
 admit(a.card,allow_own=True,initial_proof=first)
 device="cuda:0";model=D/"models/compbench-p5"
 t=time.perf_counter()
 dp=AutoProcessor.from_pretrained(str(model/"grounding-dino-tiny"),local_files_only=True)
 dn=AutoModelForZeroShotObjectDetection.from_pretrained(str(model/"grounding-dino-tiny"),local_files_only=True).to(device).eval()
 sp=SamProcessor.from_pretrained(str(model/"sam-vit-base"),local_files_only=True)
 sm=SamModel.from_pretrained(str(model/"sam-vit-base"),local_files_only=True).to(device).eval()
 print(now(),"DETECTOR_READY",time.perf_counter()-t,flush=True)
 @torch.inference_mode()
 def detect(ims,label):
  ans=[]
  for i in range(0,len(ims),4):
   images=ims[i:i+4];sizes=[(im.height,im.width) for im in images]
   ins=dp(images=images,text=[label.strip().lower()+"."]*len(images),return_tensors="pt").to(device)
   out=dn(**ins)
   res=dp.post_process_grounded_object_detection(out,input_ids=ins.input_ids,threshold=.25,text_threshold=.25,target_sizes=sizes)
   for z in res:
    boxes=z["boxes"].detach().float().cpu();scores=z["scores"].detach().float().cpu()
    boxes[:,0::2]=boxes[:,0::2].clamp(0,W);boxes[:,1::2]=boxes[:,1::2].clamp(0,H)
    ks=nms(boxes,scores,.5)
    ans.append([dict(box=[float(x) for x in boxes[k]],score=float(scores[k])) for k in ks if boxes[k,2]>boxes[k,0] and boxes[k,3]>boxes[k,1]][:8])
  return ans
 @torch.inference_mode()
 def sam(im,boxes):
  if not boxes:return []
  ins=sp(images=im,input_boxes=[boxes],return_tensors="pt").to(device);o=sm(**ins,multimask_output=False)
  ms=sp.image_processor.post_process_masks(o.pred_masks.detach().cpu(),ins["original_sizes"].cpu(),ins["reshaped_input_sizes"].cpu())
  return [np.asarray(z[0])>0 for z in ms[0]]
 def one(j):
  t=time.perf_counter();b=j["block_spec"];v=read(j["receipt"])["video"]
  assert sha(v["path"])==v["sha256"];ids=SAMPLE
  if j["probe"]=="E1":
   ids=sorted(set(SAMPLE+[b["event_start"]-1,b["event_start"],b["event_start"]+3,b["event_start"]+7,b["event_start"]+15,b["event_start"]+16]))
  ar=frames(v["path"],ids);assert len(ar)==len(ids)
  ims=[Image.fromarray(x) for x in ar]
  noun=b["target_label"]
  alternate=b.get("alternative_label")
  labels=[noun]+([alternate] if alternate else [])
  res={l:detect(ims,l) for l in labels};rows=[];masks=[];mi=0
  for i,(f,im) in enumerate(zip(ids,ims)):
   det={k:res[k][i] for k in labels};dd=det[noun]
   # SAM proposals for up to three confidence-ranked target boxes; never rank
   # by source texture phase, ground-truth trajectory or task outcome.
   if j["probe"] in ("E2","E3","ID"):
    candidates=[q for q in dd if q["score"]>=.25][:3]
    for q,m in zip(candidates,sam(im,[q["box"] for q in candidates])):
     q["mask_index"]=mi;masks.append(m);mi+=1
   rows.append(dict(frame=f,detections=det))
  path=X/"artifacts/detection"/(j["id"]+".npz");path.parent.mkdir(parents=True,exist_ok=True)
  tmp=path.with_suffix(".partial.npz");np.savez_compressed(tmp,mask=np.array(masks,dtype=bool).reshape(-1,H,W));tmp.replace(path)
  return dict(status="PASS",job_id=j["id"],video_sha256=v["sha256"],target_label=noun,alternate_label=alternate,detector="GroundingDINO tiny (text and box >= .25), class NMS .5; SAM vit-base top3",rows=rows,mask_path=str(path),mask_sha256=sha(path),service_seconds=time.perf_counter()-t,finished_at=now())
 def stop(*_):raise KeyboardInterrupt("owned device yield")
 signal.signal(signal.SIGTERM,stop)
 q=a.queue
 while True:
  fs=sorted(q.glob("batch_*.json"))
  if not fs:
   if (q/"STOP").exists():break
   time.sleep(.3);continue
  f=fs[0];r=f.with_suffix(".running");f.replace(r)
  for j in read(r):
   dest=Path(j["detect_receipt"])
   if load(dest).get("status")=="PASS":continue
   try:out=one(j)
   except Exception as e:out=dict(status="FAIL",job_id=j["id"],error=err(e),finished_at=now());torch.cuda.empty_cache()
   write(dest,out);print(now(),"DETECTION",j["id"],out["status"],flush=True)
  r.replace(f.with_suffix(".done"))
 return 0
if __name__=="__main__":raise SystemExit(main())
