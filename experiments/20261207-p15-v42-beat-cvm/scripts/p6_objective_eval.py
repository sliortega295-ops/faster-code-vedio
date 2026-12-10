"""Run the frozen original P5 objective for new videos AND a distinct calibrated
protocol (NMS=.5 plus unique identities and late re-detection) for all arms."""
from common import *
from gpu_helpers import snapshot,idle
import argparse
if __name__=="__main__":
    before=snapshot();assert int(os.environ["CUDA_VISIBLE_DEVICES"]) in [g["index"] for g in idle(before)],"GPU busy"
from objective_worker import Eval,DEVICE,torch,np,Image,nms
from p5_eval_common import PILOTS,JOBS,sample
from calibrated_matching import earliest_assignment
class Calibrated(Eval):
    @torch.inference_mode()
    def detect(self,frames,labels,threshold):
        result=[{} for _ in frames]
        for label in labels:
            for start in range(0,len(frames),4):
                images=[Image.fromarray(x) for x in frames[start:start+4]];sizes=[(im.height,im.width) for im in images]
                ins=self.dp(images=images,text=[label.lower().strip()+"."]*len(images),return_tensors="pt").to(DEVICE)
                out=self.d(**ins);rows=self.dp.post_process_grounded_object_detection(out,input_ids=ins.input_ids,threshold=threshold,text_threshold=.25,target_sizes=sizes)
                for k,z in enumerate(rows,start):
                    b=z["boxes"].detach().float().cpu();s=z["scores"].detach().float().cpu()
                    b[:,0::2]=b[:,0::2].clamp(0,sizes[k-start][1]);b[:,1::2]=b[:,1::2].clamp(0,sizes[k-start][0])
                    keep=nms(b,s,.5);result[k][label]=[dict(box=[float(v) for v in b[i]],confidence=float(s[i])) for i in keep if b[i,2]>b[i,0] and b[i,3]>b[i,1]]
        return result
    @torch.inference_mode()
    def motion(self,frames,e):
        labels=[e["object_1"]];directions=[e["d_1"]]
        if e.get("object_2"):labels.append(e["object_2"]);directions.append(e["d_2"])
        det=self.detect(frames,labels,.35);start,assigned=earliest_assignment(det,labels,min_remaining=8)
        if assigned is None:return dict(score=None,strict_pass=None,tracking_valid=False,reason="no independent visible detection for all requested labels with >=8 sampled frames remaining",detections=det)
        fr=frames[start:];h,w=fr[0].shape[:2];masks=dict(zip(labels,self.masks(fr[0],[assigned[k]["box"] for k in labels])))
        # Cross-label assignment is exclusive; pixels shared by two masks are
        # removed from both foregrounds rather than double-counted.
        overlap=np.zeros((h,w),np.int32)
        for m in masks.values():overlap+=m.astype(np.int32)
        for k in list(masks):masks[k]=masks[k]&(overlap==1)
        masks["__background__"]=overlap==0
        groups={};pts=[];rng=np.random.default_rng(42)
        for l in [*labels,"__background__"]:
            yx=np.argwhere(masks[l]);k=min(len(yx),384 if l=="__background__" else 128)
            if k:
                ids=rng.choice(len(yx),k,replace=False);pa=yx[ids][:,::-1];groups[l]=(len(pts),len(pts)+k);pts.extend(pa.tolist())
        if not pts:return dict(score=None,strict_pass=None,tracking_valid=False,reason="empty masks")
        queries=torch.tensor(np.c_[np.zeros(len(pts)),np.array(pts)],device=DEVICE,dtype=torch.float32)[None]
        vid=torch.from_numpy(fr).permute(0,3,1,2)[None].to(DEVICE,dtype=torch.float32)
        tr,vis=self.tr(vid,queries=queries);tr=tr[0].float().cpu().numpy();vis=vis[0].cpu().numpy().astype(bool)
        good=vis[0]&vis[-1];delta=tr[-1]-tr[0];dis={}
        for l,(i,k) in groups.items():
            v=good[i:k];n=int(v.sum());dis[l]=dict(sampled=k-i,visible=n,delta=[float(q) for q in np.median(delta[i:k][v],axis=0)] if n else None)
        bg=dis.get("__background__",{});rs=[]
        for l,di in zip(labels,directions):
            d=dis.get(l,{});valid=bg.get("visible",0)>=8 and d.get("visible",0)>=8
            net=np.array(d["delta"])-np.array(bg["delta"]) if valid else None
            axis=0 if di in ("left","right") else 1;sign=-1 if di in ("left","up") else 1;den=w if axis==0 else h
            norm=float(sign*net[axis]/den) if valid else None
            rs.append({"object":l,"required_direction":di,"tracking_valid":valid,"net_xy_px":net.tolist() if valid else None,"signed_fraction":norm,"strict_correct":norm>=.03 if valid else None,"score":float(np.clip(norm,0,1)) if valid else None,"tracks":d})
        valid=all(r["tracking_valid"] for r in rs)
        return dict(score=float(np.mean([r["score"] for r in rs])) if valid else None,strict_pass=all(r["strict_correct"] for r in rs) if valid else None,
                    tracking_valid=valid,start_sample=start,remaining_samples=len(fr),distinct_boxes=assigned,objects=rs,background_tracks=bg)
def main():
    p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);a=p.parse_args()
    assert torch.cuda.device_count()==1 and os.environ["CUDA_VISIBLE_DEVICES"]==str(a.card)
    ev=Eval();cal=Calibrated.__new__(Calibrated);cal.__dict__.update(ev.__dict__)
    tasks=read(X/"configs/calibrated_jobs.json")
    for q in tasks:
        if q["source"]=="P6":
            r=read(q["run_receipt"])
            if r["status"]!="PASS":continue
            v=r["worker"]["video"]
            op=X/"reports/objective"/(q["id"]+".json")
            if not op.exists() or read(op).get("status")!="PASS":
                t=time.perf_counter();z={"job":q["id"],"status":"FAIL","video_sha256":v["sha256"]}
                try:z.update(status="PASS",result=ev.run(q,v))
                except Exception as e:z["error"]=err(e)
                z["wall_seconds"]=time.perf_counter()-t;write(op,z)
        else:v=q["video"]
        cp=X/"reports/objective_calibrated"/(q["id"]+".json")
        if cp.exists() and read(cp).get("status")=="PASS":continue
        t=time.perf_counter();r={"job":q["id"],"status":"FAIL","source":q["source"],"video_sha256":v["sha256"],"protocol":"DINO direct NMS=.5 + exclusive labels + earliest independent detection (>=8 remaining samples), abstain invalid tracks"}
        try:r.update(status="PASS",result=cal.run(q,v))
        except Exception as e:r["error"]=err(e)
        r["wall_seconds"]=time.perf_counter()-t;write(cp,r);print(now(),"calibrated",q["id"],r["status"],flush=True)
    write(X/"reports/objective_done.json",{"status":"PASS","at":now()})
if __name__=="__main__":main()
