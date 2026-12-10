"""Non-generative CompBench-style evidence. Official V2 metadata, DINO + SAM + bundled CoTracker3;
adapted sampling/track counts, not an official leaderboard number."""
from common import *
from gpu_helpers import snapshot,idle
EARLY_GPU_SNAPSHOT=None
if __name__=="__main__":
 EARLY_GPU_SNAPSHOT=snapshot();assert int(os.environ["CUDA_VISIBLE_DEVICES"]) in [g["index"] for g in idle(EARLY_GPU_SNAPSHOT)]
from p5_eval_common import *
import argparse,sys,torch,traceback
from transformers import AutoProcessor,AutoModelForZeroShotObjectDetection,SamModel,SamProcessor
from torchvision.ops import nms
from gpu_helpers import snapshot,idle
DEVICE="cuda:0";MODEL=D/"models/compbench-p5";TC=D/"datasets/T2V-CompBench"
# Load only the official bundled sparse tracker subtree. The vendored DOT package's
# top-level initializer otherwise imports unrelated dense optical flow dependencies.
import types
for name,relative in (("dot","dot"),("dot.models","dot/models"),("dot.models.shelf","dot/models/shelf")):
 module=types.ModuleType(name);module.__path__=[str(TC/"dot"/relative)];sys.modules[name]=module
from dot.models.shelf.cotracker3_utils.predictor import CoTrackerPredictor
def iou(a,b):
 a=np.array(a);b=np.array(b);wh=np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2]))
 inter=wh.prod();return float(inter/max(1e-12,np.maximum(0,a[2:]-a[:2]).prod()+np.maximum(0,b[2:]-b[:2]).prod()-inter))
def center(b):return (np.array(b[:2])+np.array(b[2:]))/2
class Eval:
 def __init__(self):
  t=time.perf_counter()
  self.dp=AutoProcessor.from_pretrained(str(MODEL/"grounding-dino-tiny"),local_files_only=True)
  self.d=AutoModelForZeroShotObjectDetection.from_pretrained(str(MODEL/"grounding-dino-tiny"),local_files_only=True).to(DEVICE).eval()
  self.sp=SamProcessor.from_pretrained(str(MODEL/"sam-vit-base"),local_files_only=True)
  self.s=SamModel.from_pretrained(str(MODEL/"sam-vit-base"),local_files_only=True).to(DEVICE).eval()
  self.tr=CoTrackerPredictor(checkpoint=str(MODEL/"cotracker3/scaled_offline.pth"),offline=True,v2=False,window_len=60).to(DEVICE).eval()
  self.load_seconds=time.perf_counter()-t
 @torch.inference_mode()
 def detect(self,frames,labels,threshold):
  result=[{} for _ in frames]
  for label in labels:
   for start in range(0,len(frames),4):
    images=[Image.fromarray(x) for x in frames[start:start+4]]
    sizes=[(im.height,im.width) for im in images]
    ins=self.dp(images=images,text=[label.lower().strip()+"."]*len(images),return_tensors="pt").to(DEVICE)
    out=self.d(**ins)
    rows=self.dp.post_process_grounded_object_detection(out,input_ids=ins.input_ids,threshold=threshold,text_threshold=.25,target_sizes=sizes)
    for k,z in enumerate(rows,start):
     boxes=z["boxes"].detach().float().cpu();scores=z["scores"].detach().float().cpu()
     boxes[:,0::2]=boxes[:,0::2].clamp(0,sizes[k-start][1]);boxes[:,1::2]=boxes[:,1::2].clamp(0,sizes[k-start][0])
     keep=nms(boxes,scores,.9)
     result[k][label]=[dict(box=[float(v) for v in boxes[i]],confidence=float(scores[i])) for i in keep if boxes[i,2]>boxes[i,0] and boxes[i,3]>boxes[i,1]]
  return result
 @torch.inference_mode()
 def masks(self,im,boxes):
  if not boxes:return []
  image=Image.fromarray(im);ins=self.sp(images=image,input_boxes=[boxes],return_tensors="pt").to(DEVICE)
  out=self.s(**ins,multimask_output=False)
  # Use the same original image sizes for segmentation and point sampling.
  masks=self.sp.image_processor.post_process_masks(out.pred_masks.cpu(),ins["original_sizes"].cpu(),ins["reshaped_input_sizes"].cpu())
  return [np.asarray(z[0])>0 for z in masks[0]]
 def spatial(self,frames,e):
  a,b=e["object_1"],e["object_2"];relation=e["spatial"];det=self.detect(frames,[a,b],.35);data=[];correct=[]
  h,w=frames[0].shape[:2]
  for k,d in enumerate(det):
   aa,bb=d[a],d[b];candidates=[]
   for aa0 in aa:
    for bb0 in bb:
     bbx,abox=bb0["box"],aa0["box"];dx,dy=(center(abox)-center(bbx))/np.array([w,h])
     # Released spatial_judge works on normalized centers, and picks the dominant axis.
     found=("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
     if found==relation:
      ov=iou(abox,bbx);candidates.append((.5*(1-ov)+.25*(aa0["confidence"]+bb0["confidence"]),ov,found,aa0,bb0))
   best=max(candidates,key=lambda x:x[0]) if candidates else None
   good=bool(best);raw=.4+.6*(1-best[1]) if best else .4 if aa and bb else .2 if aa or bb else 0.
   data.append(dict(frame=k,boxes=d,relation_correct=good,score=raw,best_pair=list(best[3:]) if best else None))
   correct.append(good)
  n=sum(correct);score=float(np.mean([k["score"] for k in data]));nd={l:sum(bool(x[l]) for x in det) for l in (a,b)}
  diff=f"{a} detected in {nd[a]}/16 frames; {b} in {nd[b]}/16. The required relation ({a} {relation} {b}) is visually detected in only {n}/16 frames."
  return dict(score=score,strict_pass=n>=12,strict_frame_fraction=n/16,frames=data,detected_frames=nd,failure_diff=diff)
 def count(self,frames,e):
  labels=[s.strip() for s in e["objects"].split(",")];nums=[int(s.strip()) for s in e["numbers"].split(",")];assert len(labels)==len(nums)
  det=self.detect(frames,labels,.4);rows=[]
  for k,d in enumerate(det):
   actual={l:len(d[l]) for l in labels};good=[actual[l]==n for l,n in zip(labels,nums)]
   rows.append(dict(frame=k,boxes=d,actual=actual,all_correct=all(good),score=sum(good)/len(good)))
  n=sum(r["all_correct"] for r in rows);diff=[]
  for l,goal in zip(labels,nums):
   observed=[r["actual"][l] for r in rows];matched=sum(x==goal for x in observed)
   if matched<12:diff.append(f"{l}: asked {goal}, detector median {np.median(observed):g}, exact in {matched}/16 frames")
  if not diff and n<12:diff.append(f"All counts correct simultaneously only {n}/16 frames.")
  return dict(score=float(np.mean([r["score"] for r in rows])),strict_pass=n>=12,strict_frame_fraction=n/16,frames=rows,failure_diff="; ".join(diff))
 @torch.inference_mode()
 def motion(self,frames,e):
  labels=[e["object_1"]];directions=[e["d_1"]]
  if e.get("object_2"):labels.append(e["object_2"]);directions.append(e["d_2"])
  # Initial frame masks plus actual tracked points; no RGB semantic judgment.
  d=self.detect(frames[:1],labels,.35)[0];valid=[l for l in labels if d[l]]
  b=[max(d[l],key=lambda r:r["confidence"])["box"] for l in valid]
  masks=dict(zip(valid,self.masks(frames[0],b)));h,w=frames[0].shape[:2]
  for l,m in masks.items():assert m.shape==(h,w),(l,m.shape,h,w)
  combined=np.zeros((h,w),bool)
  for m in masks.values():combined |=m
  masks["__background__"]=~combined
  groups={};pts=[];rng=np.random.default_rng(42)
  for l in [*valid,"__background__"]:
   yx=np.argwhere(masks[l]);k=min(len(yx),384 if l=="__background__" else 128)
   if k:
    ids=rng.choice(len(yx),k,replace=False);pa=yx[ids][:,::-1];groups[l]=(len(pts),len(pts)+k);pts.extend(pa.tolist())
  if not pts:raise RuntimeError("No trackable evidence")
  query=np.c_[np.zeros(len(pts)),np.array(pts)];queries=torch.tensor(query,device=DEVICE,dtype=torch.float32)[None]
  video=torch.from_numpy(frames).permute(0,3,1,2)[None].to(DEVICE,dtype=torch.float32)
  tracks,vis=self.tr(video,queries=queries);tracks=tracks[0].float().cpu().numpy();vis=vis[0].cpu().numpy().astype(bool)
  good=vis[0]&vis[-1];delta=tracks[-1]-tracks[0];dis={}
  for l,(i,k) in groups.items():
   valid=good[i:k];count=int(valid.sum())
   dis[l]=dict(sampled=k-i,visible=count,delta=[float(q) for q in np.median(delta[i:k][valid],axis=0)] if count else None)
  bg=dis.get("__background__",{});bgvalid=bg.get("visible",0)>=8;res=[];diff=[]
  for l,di in zip(labels,directions):
   x=dis.get(l,{});valid=bgvalid and x.get("visible",0)>=8
   net=(np.array(x["delta"])-np.array(bg["delta"])) if valid else np.array([0.,0.])
   axis=0 if di in ("left","right") else 1;sign=-1 if di in ("left","up") else 1;den=w if axis==0 else h
   norm=float(sign*net[axis]/den);correct=valid and norm>=.03;score=float(np.clip(norm,0,1)) if valid else 0.
   res.append(dict(object=l,required_direction=di,tracking_valid=valid,net_xy_px=net.tolist() if valid else None,signed_fraction=norm,strict_correct=correct,score=score,tracks=x))
   if not correct:
    if not valid:diff.append(f"{l}: insufficient visible foreground/background tracks for the requested {di} motion.")
    else:diff.append(f"{l}: requested {di}; background-corrected signed displacement {norm*100:.1f}% of frame axis (positive means correct), below 3% or reversed.")
  return dict(score=float(np.mean([r["score"] for r in res])),strict_pass=all(r["strict_correct"] for r in res),direction_correct_fraction=float(np.mean([r["strict_correct"] for r in res])),first_frame_boxes=d,background_tracks=bg,objects=res,failure_diff=" ".join(diff),track_count=len(pts))
 def run(self,j,v):
  pilot=PILOTS[j["pilot"]];e=read(pilot["entry_path"]);assert sha(pilot["entry_path"])==pilot["entry_sha256"]
  kind=pilot["category"];ids,frames=sample(j,v,16,(856,480) if kind=="motion_binding" else None)
  if kind=="spatial_relationships":r=self.spatial(frames,e)
  elif kind=="generative_numeracy":r=self.count(frames,e)
  else:r=self.motion(frames,e)
  r["sample_indices"]=ids;r["shape"]=list(frames.shape);return r
def main():
 p=argparse.ArgumentParser();p.add_argument("--card",required=True,type=int);p.add_argument("--smoke",action="store_true");a=p.parse_args()
 assert os.environ["CUDA_VISIBLE_DEVICES"]==str(a.card)
 assert (X/"configs/objective_weights.sha256").is_file(),"weights not verified"
 (X/"reports/objective").mkdir(exist_ok=True)
 ev=Eval();write(X/"reports/objective_service.json",dict(status="READY",card=a.card,load_seconds=ev.load_seconds,at=now()))
 if a.smoke:
  # Existing non-holdout P2 fixture, independent of scores and prompt selection.
  v=probe(P2/"artifacts/proxies/B/spatial_d160/proxy.mp4")
  ids,fr=sample({},v)
  z=ev.detect(fr[:1],["ball"],.35);print("DETECT",z,flush=True)
  ms=ev.masks(fr[0],[[200,100,500,400]]);assert len(ms)==1 and ms[0].shape==fr[0].shape[:2];print("SAM",ms[0].shape,int(ms[0].sum()),flush=True)
  print("MOTION",ev.motion(fr,e={"object_1":"ball","d_1":"right","object_2":"","d_2":""}),flush=True)
  return
 joblist=[j for j in JOBS if j["difficulty"]=="Medium"]
 attempted=set()
 while True:
  for j in joblist:
   jid=j["id"];out=X/"reports/objective"/(jid+".json")
   if jid in attempted or not run_path(j).exists():continue
   run=read(run_path(j))
   if run["status"]!="PASS" or run.get("reused_pure"):continue
   if out.exists() and read(out)["status"]=="PASS":
    if j["method"]=="pure" and not (X/"reports/gates"/(j["pilot"]+".json")).exists():
     prev=read(out);z=prev["result"];write_gate(j,run["worker"]["video"],z["strict_pass"],z["failure_diff"],prev["wall_seconds"],"PASS",evidence=str(out))
    attempted.add(jid);continue
   v=run["worker"]["video"];t=time.perf_counter()
   r=dict(job=jid,pilot=j["pilot"],status="FAIL",video_sha256=v["sha256"],started_at=now())
   for attempt in range(2):
    try:r["result"]=ev.run(j,v);r["status"]="PASS";break
    except Exception as exc:r["error"]=err(exc);print(jid,r["error"]["traceback"],flush=True);torch.cuda.empty_cache()
   r["wall_seconds"]=time.perf_counter()-t;r["finished_at"]=now();write(out,r);attempted.add(jid)
   if j["method"]=="pure" and not (X/"reports/gates"/(j["pilot"]+".json")).exists():
    z=r.get("result",{});write_gate(j,v,z.get("strict_pass",False),z.get("failure_diff","Objective verification unavailable; independently model the original prompt."),r["wall_seconds"],r["status"],evidence=str(out))
   print(now(),"OBJECTIVE",jid,r["status"],r.get("result",{}).get("score"),flush=True)
  if (X/"reports/generation_done.json").exists() and all(terminal(j) for j in joblist):break
  if (X/"reports/objective_idle_release.json").exists():break
  time.sleep(3)
 write(X/"reports/objective_service.json",dict(status="PASS",card=a.card,load_seconds=ev.load_seconds,processed=len(attempted),finished_at=now()))
if __name__=="__main__":main()
