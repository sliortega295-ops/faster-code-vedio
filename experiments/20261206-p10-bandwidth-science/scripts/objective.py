"""Independent pixel/geometry measurements. No video-generation or CUDA.
Target association and ROI registration do NOT maximize phase-template gain.
Failures remain separate; report conditional estimates and all-attempt bounds.
"""
from common import *
import numpy as np,cv2,math,statistics,concurrent.futures as cf,argparse,functools
cv2.setNumThreads(1)
SAMPLE=[0,15,31,46,62,77,93,108,123]
SOURCE=X/"artifacts/sources"
EPS=1e-9
def avg(x):
 x=[q for q in x if q is not None and np.isfinite(q)];return float(np.mean(x)) if x else None
def median(x):
 x=[q for q in x if q is not None and np.isfinite(q)];return float(np.median(x)) if x else None
def ffrac(a):return float(np.mean(a)) if len(a) else None
def iou(a,b):
 n=(a|b).sum();return float((a&b).sum()/n) if n else 1.
def luma(a):return .2126*a[...,0].astype(np.float32)+.7152*a[...,1].astype(np.float32)+.0722*a[...,2].astype(np.float32)
def gray(a):return cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
def center(m):
 y,x=np.nonzero(m);return [float(x.mean()+.5),float(y.mean()+.5)] if len(x) else None
def bbox(m):
 x,y,w,h=cv2.boundingRect(m.astype(np.uint8));return [x,y,x+w,y+h] if w and h else None
def morph(m,op,k):
 return op(m.astype(np.uint8),np.ones((2*k+1,2*k+1),np.uint8)).astype(bool)
def erode(m,k):return morph(m,cv2.erode,k)
def dilate(m,k):return morph(m,cv2.dilate,k)
def mask_boundary(m):return m & ~erode(m,1)
def warp(a,M,nearest=False,inverse=False):
 return cv2.warpAffine(a,M,(W,H),flags=(cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR)|(cv2.WARP_INVERSE_MAP if inverse else 0),borderMode=cv2.BORDER_CONSTANT)
def box_overlap_fraction(mask,box):
 x1,y1,x2,y2=map(int,[max(0,box[0]),max(0,box[1]),min(W,box[2]+1),min(H,box[3]+1)])
 return float(mask[y1:y2,x1:x2].sum()/max(1,mask.sum()))
def matrix_ok(M):
 if M is None or not np.isfinite(M).all():return False
 A=M[:,:2];s=np.linalg.svd(A,compute_uv=False)
 return bool(np.linalg.det(A)>0 and s.min()>=.5 and s.max()<=2.0 and s.max()/s.min()<=1.5)
def inside(p,mask):
 xy=np.rint(p).astype(int);return np.array([bool(mask[y,x]) if 0<=x<W and 0<=y<H else False for x,y in xy])
def roi_coverage(m,M):
 out=warp(m.astype(np.uint8),M,True).astype(bool);return out,float(out.sum()/max(1,m.sum()*abs(np.linalg.det(M[:,:2]))))
def boundary_error(a,b):
 ea,eb=mask_boundary(a),mask_boundary(b)
 if not ea.any() or not eb.any():return float("inf")
 da=cv2.distanceTransform((~ea).astype(np.uint8),cv2.DIST_L2,3)
 db=cv2.distanceTransform((~eb).astype(np.uint8),cv2.DIST_L2,3)
 return float(np.sqrt((np.mean(da[eb]**2)+np.mean(db[ea]**2))/2))
def detection_packet(j):
 r=load(j["detect_receipt"])
 if r.get("status")!="PASS":return {},[]
 if sha(r["mask_path"])!=r["mask_sha256"]:raise ValueError("detection mask hash")
 return {x["frame"]:x["detections"] for x in r["rows"]},np.load(r["mask_path"])["mask"]
def detections(packet,i,noun):return packet[0].get(i,{}).get(noun,[])
def reg_identity():
 return dict(matrix=[[1.,0.,0.],[0.,1.,0.]],method="known_identity",error_px=0.,coverage=1.,semantic_overlap=1.)
def register(source,output,m,*,objects=None,output_masks=None,full_scene=False):
 """Source is the *A/B average*, not A or B separately. Use invariant geometry:
 masked SIFT on low-passed context + edge neighborhood, or SAM outline.
 Neither objective uses the frequency template or A/B label.
 """
 if not m.any():return dict(reason="empty_source_roi")
 objects=objects or [];output_masks=output_masks if output_masks is not None else []
 results=[]
 # Silhouette correspondences are allowed only with a detected instance whose
 # transformed mask closely matches the actual reference target silhouette.
 if not full_scene:
  bm=bbox(m)
  for obj in objects:
   if obj.get("mask_index") is None:continue
   out=output_masks[obj["mask_index"]];bo=bbox(out)
   if bo is None or bm is None:continue
   sx=(bo[2]-bo[0])/max(1,bm[2]-bm[0]);sy=(bo[3]-bo[1])/max(1,bm[3]-bm[1])
   mat=np.array([[sx,0,bo[0]-sx*bm[0]],[0,sy,bo[1]-sy*bm[1]]],np.float32)
   if not matrix_ok(mat):continue
   wr,cov=roi_coverage(m,mat);ov=iou(wr,out);e=boundary_error(wr,out)
   if cov>=.80 and ov>=.70 and e<=4:
    results.append(dict(matrix=mat.tolist(),method="semantic_mask_bbox_geometry",error_px=e,coverage=cov,semantic_overlap=box_overlap_fraction(wr,obj["box"]),silhouette_iou=ov,mask_index=obj["mask_index"]))
 # Use contour/context keypoints, explicitly exclude E2 target interior.
 # Reference averaging + fixed lowpass prevent registration to injected phase.
 clahe=cv2.createCLAHE(clipLimit=2.0,tileGridSize=(8,8))
 aa=clahe.apply(cv2.GaussianBlur(gray(source),(0,0),2.0))
 bb=clahe.apply(cv2.GaussianBlur(gray(output),(0,0),2.0))
 allowed=np.ones((H,W),np.uint8)*255 if full_scene else ((~erode(m,9)).astype(np.uint8)*255)
 sift=cv2.SIFT_create(nfeatures=950,contrastThreshold=.015,edgeThreshold=12)
 k1,d1=sift.detectAndCompute(aa,allowed);k2,d2=sift.detectAndCompute(bb,None)
 diag=dict(source_features=len(k1),output_features=len(k2),matched=0,inliers=0)
 if d1 is not None and d2 is not None and len(d1)>=8 and len(d2)>=8:
  raw=cv2.BFMatcher(cv2.NORM_L2).knnMatch(d1,d2,k=2)
  pairs=[x[0] for x in raw if len(x)==2 and x[0].distance<.72*x[1].distance];diag["matched"]=len(pairs)
  if len(pairs)>=8:
   pp=np.float32([k1[x.queryIdx].pt for x in pairs]);qq=np.float32([k2[x.trainIdx].pt for x in pairs])
   cv2.setRNGSeed(42)
   M,valid=cv2.estimateAffine2D(pp,qq,method=cv2.RANSAC,ransacReprojThreshold=3.0,maxIters=3000,confidence=.995,refineIters=10)
   if matrix_ok(M):
    keep=valid.ravel().astype(bool);p=pp[keep];q=qq[keep];diag["inliers"]=int(keep.sum())
    qhat=p@M[:,:2].T+M[:,2];error=float(np.sqrt(np.mean(np.sum((qhat-q)**2,axis=1)))) if len(p) else 99.
    wr,cov=roi_coverage(m,M)
    # Require spread and local support at the target boundary, not just one
    # repeated texture or a background alignment. For scene-wide E4 use spread.
    spread=np.ptp(p,axis=0) if len(p) else [0,0]
    nr=inside(p,dilate(m,30)&~erode(m,9)).sum() if not full_scene else len(p)
    sem=max([box_overlap_fraction(wr,o["box"]) for o in objects] or [0.])
    if len(p)>=8 and len(p)/len(pairs)>=.35 and min(spread)>=24 and nr>=4 and cov>=.80 and error<=3.0:
     results.append(dict(matrix=M.tolist(),method="mean_source_invariant_geometry_SIFT",error_px=error,coverage=cov,semantic_overlap=sem if not full_scene else 1.,inliers=int(len(p)),local_inliers=int(nr),features=diag))
 if not results:return dict(reason="no_independently_supported_geometry_transform",features=diag,target_detections=len(objects))
 # Prefer semantically localized solutions; ties decided by geometry residual,
 # not the source perturbation template. Fixed criterion across wavelengths.
 results.sort(key=lambda z:(z["semantic_overlap"]<.5,z["error_px"],-z["coverage"]))
 q=results[0];q["geometric_valid"]=True;q["semantic_supported"]=full_scene or q["semantic_overlap"]>=.5
 return q
def align(im,registration):
 if "matrix" not in registration:return None,None
 M=np.asarray(registration["matrix"],np.float32)
 return warp(luma(im),M,inverse=True),warp(np.ones((H,W),np.uint8),M,True,True).astype(bool)
def center_rows(a,m):
 n=m.sum(axis=1);s=(a*m).sum(axis=1);v=np.zeros(H,np.float32)
 np.divide(s,n,out=v,where=n>0)
 return (a-v[:,None])*m
def signed_terms(D,Y,mask,rowwise=True):
 if mask.sum()<500:return None
 if rowwise:
  D=center_rows(D,mask);Y=center_rows(Y,mask);x=D[mask];y=Y[mask]
 else:
  x=D[mask].astype(float);y=Y[mask].astype(float);x-=x.mean();y-=y.mean()
 den=float(np.dot(x,x))
 if den<1e-5:return None
 num=float(np.dot(x,y));y2=float(np.dot(y,y))
 return dict(num=num,den=den,output_energy=y2,pixels=int(len(x)),gain=num/den,correlation=num/math.sqrt(den*y2) if y2>1e-8 else None,source_rms=math.sqrt(den/len(x)),output_rms=math.sqrt(y2/len(x)))
def choice(g):return 1. if g>1e-8 else 0. if g< -1e-8 else .5
def pool(terms,eligible):
 z=[x["projection"] for x in terms if eligible(x) and x.get("projection") is not None]
 if not z:return dict(valid_frames=0,signed_gain=None,afc=None,source_rms=None,output_rms=None)
 gain=sum(x["num"] for x in z)/sum(x["den"] for x in z)
 return dict(valid_frames=len(z),signed_gain=float(gain),afc=choice(gain),source_rms=math.sqrt(sum(x["den"] for x in z)/sum(x["pixels"] for x in z)),output_rms=math.sqrt(sum(x["output_energy"] for x in z)/sum(x["pixels"] for x in z)))
def source_samples(s,ids=SAMPLE):return frames(SOURCE/s/"proxy.mp4",ids),np.load(SOURCE/s/"target_masks.npz")["mask"][ids]
def output_samples(j,ids=SAMPLE):
 r=load(j["receipt"])
 if r.get("status")!="PASS":return None
 v=r["video"];assert sha(v["path"])==v["sha256"]
 arr=frames(v["path"],ids);assert len(arr)==len(ids);return arr
def blind_identity(j):
 r=load(j["blind_receipt"]);return r["result"]["identity"] if r.get("status")=="PASS" else "unresolved"
def sem_evidence(j):
 ds,ms=detection_packet(j);noun=j["block_spec"]["target_label"];alt=j["block_spec"].get("alternative_label")
 n=len(ds);target=sum(bool(d.get(noun)) for d in ds.values());alt_n=sum(bool(d.get(alt)) for d in ds.values()) if alt else None
 return dict(detection_samples=n,target_detected_frames=target,target_detection_fraction=target/n if n else None,alternative_detected_frames=alt_n,alternative_only_frames=sum(bool(d.get(alt)) and not bool(d.get(noun)) for d in ds.values()) if alt else None,blind_identity=blind_identity(j) if j["probe"]!="E1" else None,identity_unresolved=not n or not target)
def frequency_pair(a,b,keep,lam):
 rec=dict(probe="frequency",block=a["block"],seed=a["seed"],keep=keep,wavelength=lam,job_A=a["id"],job_B=b["id"],status="UNRESOLVED",primary=dict(valid_frames=0,signed_gain=None,afc=None),geometric_only=dict(valid_frames=0,signed_gain=None,afc=None))
 A=output_samples(a);B=output_samples(b) if b["id"]!=a["id"] else A
 if A is None or B is None:rec["reason"]="generation_missing";return rec
 if keep==0:
  rec.update(status="PASS",primary=dict(valid_frames=len(SAMPLE),signed_gain=0.,afc=.5),geometric_only=dict(valid_frames=len(SAMPLE),signed_gain=0.,afc=.5),notes="same empty-reference matched control reused; zero source-conditioned contrast by construction (not independent registration evidence)",identity_A=sem_evidence(a),identity_B=sem_evidence(b));return rec
 sa,ma=source_samples(a["source_id"]);sb,mb=source_samples(b["source_id"]);assert np.array_equal(ma,mb)
 da,db=detection_packet(a),detection_packet(b);noun=a["block_spec"]["target_label"];detail=[]
 for i,f in enumerate(SAMPLE):
  m=erode(ma[i],3);common=((sa[i].astype(np.uint16)+sb[i].astype(np.uint16))//2).astype(np.uint8)
  ra=register(common,A[i],ma[i],objects=detections(da,f,noun),output_masks=da[1])
  rb=register(common,B[i],mb[i],objects=detections(db,f,noun),output_masks=db[1])
  x=dict(frame=f,A=ra,B=rb,geometry_valid=False,semantic_valid=False,phase_precision_valid=False,projection=None)
  if "matrix" in ra and "matrix" in rb:
   oa,va=align(A[i],ra);ob,vb=align(B[i],rb);support=m&va&vb
   # Restrict to explicitly observed registered ROI. Source geometry is fixed;
   # no pixels are selected by the sign/magnitude of the output difference.
   if ra.get("mask_index") is not None:support &= warp(da[1][ra["mask_index"]].astype(np.uint8),np.asarray(ra["matrix"],np.float32),True,True).astype(bool)
   if rb.get("mask_index") is not None:support &= warp(db[1][rb["mask_index"]].astype(np.uint8),np.asarray(rb["matrix"],np.float32),True,True).astype(bool)
   projection=signed_terms(luma(sa[i])-luma(sb[i]),oa-ob,support)
   if support.sum()>=.65*m.sum() and projection:
    x.update(geometry_valid=True,semantic_valid=bool(ra["semantic_supported"] and rb["semantic_supported"]),phase_precision_valid=max(ra["error_px"],rb["error_px"])<=min(4,lam/4),projection=projection,support_fraction=float(support.sum()/max(1,m.sum())))
  detail.append(x)
 primary=pool(detail,lambda x:x["geometry_valid"] and x["semantic_valid"] and x["phase_precision_valid"])
 geom=pool(detail,lambda x:x["geometry_valid"])
 # Require at least 3 separate registered time samples for a pair, not a lucky frame.
 for z in (primary,geom):
  if z["valid_frames"]<3:z.update(signed_gain=None,afc=None)
 rec.update(status="PASS" if primary["signed_gain"] is not None else "UNRESOLVED",primary=primary,geometric_only=geom,frames=detail,identity_A=sem_evidence(a),identity_B=sem_evidence(b),reason=None if primary["signed_gain"] is not None else "insufficient independently registered semantic/phase precision samples")
 return rec
def lumcent(m,y):
 xx=np.arange(W,dtype=np.float64);weights=(y*m).sum(axis=0,dtype=np.float64)
 return float(np.dot(weights,xx)/weights.sum()) if weights.sum()>EPS else None
def factor_pair(a,b):
 rec=dict(probe="E4_factor",block=a["block"],seed=a["seed"],factor=b["factor"],reference=bool(a["reference"]),job_base=a["id"],job_factor=b["id"],status="UNRESOLVED")
 A=output_samples(a);B=output_samples(b)
 if A is None or B is None:rec["reason"]="generation_missing";return rec
 sa,ma=source_samples(a["source_id"]);sb,mb=source_samples(b["source_id"]);assert np.array_equal(ma,mb);rows=[]
 for i,f in enumerate(SAMPLE):
  ia=sa[i];ib=sb[i];m=erode(ma[i],2);common=((ia.astype(np.uint16)+ib.astype(np.uint16))//2).astype(np.uint8)
  ra=register(common,A[i],ma[i],full_scene=True);rb=register(common,B[i],ma[i],full_scene=True)
  row=dict(frame=f,A=ra,B=rb,valid=False)
  if "matrix" in ra and "matrix" in rb:
   ya,va=align(A[i],ra);yb,vb=align(B[i],rb);q=m&va&vb
   if q.sum()>=.65*m.sum() and q.sum()>=500:
    xa=luma(ia);xb=luma(ib);Dlt=xb-xa;DY=yb-ya;proj=signed_terms(Dlt,DY,q,rowwise=False)
    sc=[lumcent(q,xa),lumcent(q,xb)];oc=[lumcent(q,ya),lumcent(q,yb)]
    sd=sc[1]-sc[0] if all(x is not None for x in sc) else None;od=oc[1]-oc[0] if all(x is not None for x in oc) else None
    sr=float(np.sqrt(np.mean(Dlt[q]**2)));or_=float(np.sqrt(np.mean(DY[q]**2)))
    row.update(valid=True,source_centroids=sc,output_centroids=oc,source_centroid_delta=sd,output_centroid_delta=od,
      source_rms=sr,output_rms=or_,condition_amplitude_ratio=or_/sr if sr>.25 else None,projection=proj)
  rows.append(row)
 good=[q for q in rows if q["valid"]];sd=avg([q.get("source_centroid_delta") for q in good]);od=avg([q.get("output_centroid_delta") for q in good]);light=None
 if b["factor"]=="F_light_flip" and len(good)>=3 and sd is not None and abs(sd)>2 and od is not None:light=choice(sd*od)
 corr=None
 Z=[q for q in good if q.get("source_centroid_delta") is not None and q.get("output_centroid_delta") is not None]
 if len(Z)>=3:
  x=[p["source_centroid_delta"] for p in Z];y=[p["output_centroid_delta"] for p in Z]
  if np.std(x)>EPS and np.std(y)>EPS:corr=float(np.corrcoef(x,y)[0,1])
 proj=pool(rows,lambda x:x["valid"])
 rec.update(status="PASS" if len(good)>=3 else "UNRESOLVED",valid_frames=len(good),light_afc=light,source_centroid_delta_px=sd,output_centroid_delta_px=od,centroid_pearson=corr,
  condition_amplitude_ratio=median([z["condition_amplitude_ratio"] for z in good]) if len(good)>=3 else None,
  source_rms=median([z["source_rms"] for z in good]),output_rms=median([z["output_rms"] for z in good]),signed_gain=proj["signed_gain"] if len(good)>=3 else None,frames=rows)
 return rec
# E1: color-component association independent of the expected source trajectory.
def hx(c):return np.array([(c>>16)&255,(c>>8)&255,c&255],np.uint8)
def color_components(im,colors):
 hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV).astype(np.float32);lab=cv2.cvtColor(im,cv2.COLOR_RGB2LAB).astype(np.float32)
 broad=[];strict=[];dist=[]
 for c in colors:
  px=hx(c)[None,None];hc=cv2.cvtColor(px,cv2.COLOR_RGB2HSV)[0,0].astype(float);lc=cv2.cvtColor(px,cv2.COLOR_RGB2LAB)[0,0].astype(float)
  dl=np.linalg.norm(lab-lc,axis=2)
  hue=np.abs(hsv[:,:,0]-hc[0]);hue=np.minimum(hue,180-hue)
  if hc[1]>=65:
   d=hue/13+np.abs(hsv[:,:,1]-hc[1])/180+np.abs(hsv[:,:,2]-hc[2])/255+.3*dl/35
   m=(hue<=14)&(hsv[:,:,1]>=max(36,hc[1]*.42))&(hsv[:,:,2]>=max(25,hc[2]*.28))
  else:
   d=dl/35;m=d<.85
  broad.append(m);strict.append(dl<=19);dist.append(d)
 res=[]
 # Two generic color-isolation scales prevent a low-contrast target from
 # merging into a broad same-hue backdrop. No source location/size is used.
 for name,masks in (("core",strict),("broad",broad)):
  union=np.logical_or.reduce(masks).astype(np.uint8);n,labels,stats,cent=cv2.connectedComponentsWithStats(union,connectivity=8)
  for i in range(1,n):
   x,y,w,h,area=map(int,stats[i]);d=max(w,h);roundness=min(w,h)/max(w,h);fill=area/(w*h)
   if area<10 or d<4 or d>310 or roundness<.35 or fill<.26:continue
   crop=labels[y:y+h,x:x+w]==i
   ds=[float(np.mean(z[y:y+h,x:x+w][crop])) for z in dist]
   c=int(np.argmin(ds));errcol=ds[c];score=1.8-errcol+.6*roundness+.25*min(fill,.85)+(0.10 if name=="broad" else 0)
   candidate=dict(center=[float(cent[i,0]+.5),float(cent[i,1]+.5)],diameter=d,box=[x,y,x+w,y+h],area=area,roundness=roundness,color_index=c,score=score,color_mode=name)
   # collapse duplicate core/broad detections if centers and extents agree.
   duplicate=next((j for j,q in enumerate(res) if np.linalg.norm(np.array(q["center"])-candidate["center"])<max(2,min(q["diameter"],d)*.10) and .70<q["diameter"]/d<1.43),None)
   if duplicate is None:res.append(candidate)
   elif candidate["score"]>res[duplicate]["score"]:res[duplicate]=candidate
 return res
def track_video(arr,b,detect=None):
 colors=[b["base_color"]]+([b["alt_color"]] if b["event_type"]=="color" else [])
 rows=[];prev=None;vx=np.zeros(2);miss=0
 for f,im in enumerate(arr):
  cand=color_components(im,colors);det=(detect or {}).get(f,{}).get(b["target_label"],[])
  for c in cand:
   xy=np.array(c["center"])
   # Motion cue from observed nearby frames only; static same-color objects
   # are not automatically the target. No known target position or phase.
   x1,y1,x2,y2=c["box"];patch=im[y1:y2,x1:x2].astype(np.int16)
   near=[k for k in (max(0,f-8),min(len(arr)-1,f+8)) if k!=f]
   motion=max([float(np.mean(np.abs(patch-arr[k][y1:y2,x1:x2].astype(np.int16)))) for k in near] or [0.])
   c["motion_evidence"]=motion;c["score"]+=1.4*min(motion/18.,1.)
   if any(o["box"][0]<=xy[0]<=o["box"][2] and o["box"][1]<=xy[1]<=o["box"][3] for o in det):c["score"]+=2.0;c["semantic_support"]=True
   else:c["semantic_support"]=False
   if prev is not None:
    old=np.array(prev["center"]);d=np.linalg.norm(xy-(old+vx*(miss+1)))
    # Track association from past observations, never the expected source coordinates.
    c["score"]-=d/45+abs(math.log(c["diameter"]/max(1,prev["diameter"])))*.7
    c["jump_px"]=float(np.linalg.norm(xy-old))
   else:c["jump_px"]=None
  cand.sort(key=lambda x:x["score"],reverse=True);best=cand[0] if cand and cand[0]["score"]>.15 else None
  if best and prev and best["jump_px"]>max(115,4*(miss+1)+.9*prev["diameter"]) and not best["semantic_support"]:best=None
  if best:
   if prev:
    dv=(np.array(best["center"])-np.array(prev["center"]))/(miss+1)
    if np.linalg.norm(dv)<25:vx=.7*vx+.3*dv
   prev=best;miss=0
  else:miss+=1
  rows.append(dict(frame=f,track=best,candidate_count=len(cand),ambiguous=bool(len(cand)>1 and cand[0]["score"]-cand[1]["score"]<.20)))
 return rows
def evaluate_track(rows,b,source):
 src=read(SOURCE/source/"frames.json");gt=[x["target"] for x in src]
 valid=[];sz=[];err=[];is_visible=[];matched=[]
 for r,s in zip(rows,src):
  t=s["target"];tr=r["track"];vis=s["target_area"]>0;is_visible.append(vis)
  if vis:
   valid.append(tr is not None)
   d=float(t["diameter"])
   if tr:
    e=float(np.linalg.norm(np.array(tr["center"])-np.array(t["expected_center"])));err.append(e);sz.append(tr["diameter"]/d);matched.append(e<=16.)
   else:matched.append(False)
 g=np.array([t["event"] for t in gt],bool);pred=np.zeros(N,bool);event=b["event_type"]
 track_valid=np.array([r["track"] is not None for r in rows])
 # Same exclusion window for every duration, including matched keep=0 control.
 t0=b["event_start"];baseline=((np.arange(N)<t0-4)|(np.arange(N)>=t0+20))&track_valid
 base_ok=baseline.sum()>=.60*((t0-4)+(N-(t0+20)))
 if event=="color":
  pred=np.array([bool(r["track"] and r["track"]["color_index"]==1) for r in rows])
 elif event in ("shift","lift") and baseline.sum()>=10:
  axis=0 if event=="shift" else 1;xx=np.array([r["track"]["center"][axis] if r["track"] else np.nan for r in rows])
  fit=np.polyfit(np.arange(N)[baseline],xx[baseline],1)
  dev=xx-np.polyval(fit,np.arange(N));pred=(dev>24 if event=="shift" else dev< -24)&track_valid
 elif event=="occlude" and base_ok:
  seen=np.where(track_valid)[0]
  if len(seen)>=2:pred[seen[0]:seen[-1]+1]=~track_valid[seen[0]:seen[-1]+1]
 inter=int((g&pred).sum());union=int((g|pred).sum());recall=inter/int(g.sum()) if g.any() else None
 precision=inter/int(pred.sum()) if pred.any() else (0. if g.any() else None)
 onset=int(np.flatnonzero(pred)[0]-np.flatnonzero(g)[0]) if pred.any() and g.any() else None
 return dict(position_match_rate=ffrac(matched),position_tolerance_px=16,visible_source_frames=sum(is_visible),track_visible_fraction=ffrac(valid),median_center_error_px=median(err),median_size_ratio=median(sz),size_ratio_n=len(sz),ambiguous_track_fraction=ffrac([x["ambiguous"] for x in rows]),
  event_type=event,event_truth_frames=int(g.sum()),event_predicted_frames=int(pred.sum()),event_recall=recall,event_precision=precision,event_iou=inter/union if union else 1.,
  onset_offset_frames=onset,event_track_baseline_sufficient=bool(base_ok),source_id=source,predicted_event_indices=np.flatnonzero(pred).tolist(),truth_event_indices=np.flatnonzero(g).tolist())
def e1_job(j):
 b=j["block_spec"];a=output_samples(j,range(N))
 if a is None:return dict(probe="E1",job=j["id"],block=j["block"],seed=j["seed"],task=j["task"],keep=j["keep"],status="UNRESOLVED",reason="generation_missing")
 ds,_=detection_packet(j);rows=track_video(a,b,ds);sources=[j["source_id"]]
 if j["keep"]==0:sources=[b["id"]+("__d%03d"%i if j["task"]=="spatial" else "__t%02d"%i) for i in ((16,32,48,96) if j["task"]=="spatial" else (2,4,8,16))]
 sem=sem_evidence(j);sem["track_semantic_support_fraction"]=ffrac([bool(r["track"] and r["track"]["semantic_support"]) for r in rows if r["frame"] in ds])
 return dict(probe="E1",job=j["id"],block=j["block"],seed=j["seed"],task=j["task"],keep=j["keep"],status="PASS",identity=sem,track=rows,matches=[evaluate_track(rows,b,s) for s in sources])
def block_work(payload):
 bid,js=payload;out=X/"reports/objective"/(bid+".json")
 if out.exists() and load(out).get("status")=="PASS":return bid,"reused"
 result=[]
 try:
  j0=js[0];probe_type=j0["block_spec"]["probe"]
  if probe_type=="E1":result=[e1_job(j) for j in js]
  elif probe_type=="E2":
   for seed in (42,2027):
    base=next(j for j in js if j["seed"]==seed and j["keep"]==0)
    for w in (8,16,32,64):
     result.append(frequency_pair(base,base,0,w))
     for k in (5,10,20):
      pair=[j for j in js if j["seed"]==seed and j["keep"]==k and j.get("wavelength")==w]
      if not pair:continue
      assert len(pair)==2;A=next(j for j in pair if j["sign"]==1);B=next(j for j in pair if j["sign"]==-1)
      result.append(frequency_pair(A,B,k,w))
  elif probe_type=="E4":
   for seed in (42,2027):
    for ref in (False,True):
     rr=[j for j in js if j["seed"]==seed and bool(j["reference"])==ref];base=next(j for j in rr if j["factor"]=="B0")
     for j in rr:
      if j["factor"]!="B0":result.append(factor_pair(base,j))
  else:
   for j in js:
    rec=load(j["receipt"]);result.append(dict(probe="ID",job=j["id"],block=j["block"],seed=j["seed"],variant=j["variant"],status="PASS" if rec.get("status")=="PASS" else "UNRESOLVED",identity=sem_evidence(j)))
  write(out,dict(block=bid,status="PASS",results=result,finished_at=now(),algorithm_sha256=sha(__file__)));return bid,"PASS"
 except Exception as exc:
  write(out,dict(block=bid,status="FAIL",partial_results=result,error=err(exc),algorithm_sha256=sha(__file__)))
  return bid,"FAIL:"+str(exc)
def selftest():
 # Known translated/scaled-independent geometry + signed perturbation. The
 # scorer itself never sees the answer label except for the final projection.
 m=np.zeros((H,W),bool);m[150:390,240:720]=True
 x=np.arange(W,dtype=np.float32);Dlt=np.tile(30*np.sin(2*np.pi*x/16),(H,1));Dlt*=m
 t=signed_terms(Dlt,Dlt,m);assert abs(t["gain"]-1)<1e-6
 assert signed_terms(Dlt,-Dlt,m)["gain"]<-.99
 assert abs(signed_terms(Dlt,np.zeros_like(Dlt),m)["gain"])<1e-9
 base=np.full((H,W,3),110,np.uint8);base[m]=160
 M=np.array([[1,0,17],[0,1,-12]],np.float32);out=warp(base,M);m2=warp(m.astype(np.uint8),M,True).astype(bool)
 bb=bbox(m2);r=register(base,out,m,objects=[dict(box=bb,score=.99,mask_index=0)],output_masks=[m2])
 assert r["semantic_supported"] and r["error_px"]<=.1,(r)
 assert np.max(np.abs(np.asarray(r["matrix"])-M))<.1,r
 assert iou(warp(m2.astype(np.uint8),M,True,True).astype(bool),m)==1
 print("METRIC_SELFTEST PASS",flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument("--workers",type=int,default=8);p.add_argument("--selftest",action="store_true");a=p.parse_args()
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";selftest()
 if a.selftest:return
 js=read(X/"configs/part1_jobs.json");assert all(j["part"]==1 for j in js)
 groups={}
 for j in js:groups.setdefault(j["block"],[]).append(j)
 with cf.ProcessPoolExecutor(max_workers=a.workers) as pool:
  fs=[pool.submit(block_work,t) for t in sorted(groups.items())]
  for f in cf.as_completed(fs):print(now(),*f.result(),flush=True)
 status={k:load(X/"reports/objective"/(k+".json")).get("status","MISSING") for k in groups}
 write(X/"reports/objective_done.json",dict(status="PASS" if all(v=="PASS" for v in status.values()) else "PARTIAL",blocks=status,at=now(),algorithm_sha256=sha(__file__)))
if __name__=="__main__":main()
