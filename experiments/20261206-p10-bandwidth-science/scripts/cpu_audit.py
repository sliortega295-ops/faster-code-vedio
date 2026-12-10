"""Strict CPU manipulation audit of actual decoded proxy bytes; never touches GPU."""
from common import *
import numpy as np,statistics,math,argparse,concurrent.futures as cf
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_erosion
MAN=X/"configs/p10_manifest.json"
ROOT=X/"artifacts/sources"
def folder(s):return ROOT/s
def r(s):return read(folder(s)/"render.json")
def f(s):return read(folder(s)/"frames.json")
def masks(s):return np.load(folder(s)/"target_masks.npz")["mask"]
def rgb(s,ids=None):return frames(folder(s)/"proxy.mp4",ids)
def luma(a):return .2126*a[...,0].astype(np.float32)+.7152*a[...,1].astype(np.float32)+.0722*a[...,2].astype(np.float32)
def q(v):return float(np.median(v)) if len(v) else None
def iou(a,b):
 inter=np.logical_and(a,b).sum();uni=np.logical_or(a,b).sum();return float(inter/uni) if uni else 1.
def center(m):
 y,x=np.nonzero(m)
 return np.array([x.mean()+.5,y.mean()+.5]) if len(x) else None
def bbox(m):
 y,x=np.nonzero(m)
 if not len(x):return None
 return int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1
def check_masks(a,b):
 x,y=f(a),f(b)
 # RGB manipulations may change material/render timing only.
 return {"pose_exact":all(p["state"]["pose"]==q["state"]["pose"] for p,q in zip(x,y)),"geometry_exact":all(p["state"]["geometry"]==q["state"]["geometry"] for p,q in zip(x,y)),
 "camera_exact":all(p["state"]["camera"]==q["state"]["camera"] for p,q in zip(x,y)),
 "full_id_pixels_exact":all(p["id_mask_sha256"]==q["id_mask_sha256"] for p,q in zip(x,y))}
def hexrgb(x):return np.array([(x>>16)&255,(x>>8)&255,x&255],np.float32)
def audit_e1(block,s):
 sid=s["id"];rr=r(sid);rows=f(sid);mm=masks(sid);d=s["params"]["diameter"];du=s["params"]["duration"]
 errors=[];diam=[];trajectory=[];pred=[];gt=[];coldata=None
 if du and block["event_type"]=="color":coldata=rgb(sid)
 for i,(row,ma) in enumerate(zip(rows,mm)):
  t=row["target"];actual=center(ma);bb=bbox(ma)
  visible=bb is not None
  event=bool(t["event"]);gt.append(event)
  expected_visible=not (event and block["event_type"]=="occlude")
  if expected_visible!=visible:errors.append(f"unexpected visible frame {i}")
  if bb:
   md=max(bb[2]-bb[0],bb[3]-bb[1]);diam.append(md)
   if abs(md-d)/d>.05+1e-8:errors.append(f"diameter {i}:{md} vs {d}")
   if np.linalg.norm(actual-np.array(t["expected_center"]))>1.6:errors.append(f"center {i}:{actual.tolist()} vs {t['expected_center']}")
  eventtype=block["event_type"]
  if eventtype=="occlude":obs=(ma.sum()<.1*(math.pi*(d/2)**2))
  elif eventtype in ("lift","shift"):
   obs=actual is not None and np.linalg.norm(actual-np.array(t["base_center"]))>24
  else:
   if coldata is not None and visible:
    e=binary_erosion(ma,iterations=2);pix=coldata[i][e if e.any() else ma].mean(axis=0)
    obs=np.linalg.norm(pix-hexrgb(block["alt_color"]))<np.linalg.norm(pix-hexrgb(block["base_color"]))
   else:obs=False
  pred.append(bool(obs));trajectory.append(dict(frame=i,diameter=None if bb is None else md,center=actual.tolist() if actual is not None else None,area=int(ma.sum()),expected=t["expected_center"],base=t["base_center"],event=bool(obs),gt=event))
 I=iou(np.array(pred),np.array(gt))
 if I!=1.:errors.append("event IoU "+str(I))
 return dict(id=sid,block=block["id"],probe="E1",status="PASS" if not errors else "FAIL",diameter=d,max_relative_diameter_error=max([abs(x-d)/d for x in diam] or [1.]),median_diameter=q(diam),event_iou=I,expected_event_frames=sum(gt),actual_event_frames=sum(pred),event_type=block["event_type"],errors=errors[:40],trajectory=trajectory)
def harmonic(D,m,lam,anchor):
 # Row-wise demean and least-squares sine/cosine. Retain independently visible
 # support; explicitly allow phase sign changes across different surface normals.
 y,x=np.nonzero(m)
 if len(x)<500:return None
 mask=m.astype(np.float32);n=mask.sum(axis=1);valid=n>=max(12,lam*1.1)
 if valid.sum()<3:return None
 v=mask[valid];z=D[valid]
 n=n[valid];phi=2*np.pi*(np.arange(W,dtype=np.float32)+.5-anchor)/lam
 S=np.sin(phi)[None,:];C=np.cos(phi)[None,:]
 def sums(a):return (v*a).sum(axis=1)
 sx,sy=sums(S),sums(C);dz=sums(z)
 ss=sums(S*S)-sx*sx/n;cc=sums(C*C)-sy*sy/n;sc=sums(S*C)-sx*sy/n
 zs=sums(z*S)-dz*sx/n;zc=sums(z*C)-dz*sy/n
 zz=sums(z*z)-dz*dz/n;det=ss*cc-sc**2
 usable=(det>1e-5)&(zz>1e-5)
 if not usable.any():return None
 e=(cc[usable]*zs[usable]**2+ss[usable]*zc[usable]**2-2*sc[usable]*zs[usable]*zc[usable])/det[usable]
 return float(np.clip(e.sum()/zz[usable].sum(),0,1))
def audit_e2(block,ss):
 base=ss[0]["id"];same={s["id"]:check_masks(base,s["id"]) for s in ss}
 pairs=[];allmask=masks(base)
 for lam in (8,16,32,64):
  a=next(s["id"] for s in ss if s["params"]==dict(wavelength=lam,sign=1));b=next(s["id"] for s in ss if s["params"]==dict(wavelength=lam,sign=-1))
  fa,fb=rgb(a),rgb(b);ma=masks(a);meta=f(a);vals=[]
  for i in range(N):
   m=binary_erosion(ma[i],iterations=3);bb=bbox(m)
   if bb is None or m.sum()<500 or bb[2]-bb[0]<64:continue
   Dlt=luma(fa[i])-luma(fb[i]);x=harmonic(Dlt,m,lam,meta[i]["anchor"])
   if x is None:continue
   vals.append(dict(frame=i,rms=float(np.sqrt(np.mean(Dlt[m]**2))),harmonic_r2=x,interior_area=int(m.sum()),bbox=list(bb)))
  medr=q([x["rms"] for x in vals]);medh=q([x["harmonic_r2"] for x in vals])
  pairs.append(dict(wavelength=lam,valid_frames=len(vals),median_rms=medr,median_harmonic_r2=medh,status="PASS" if len(vals)>=100 and medr>=4 and medh>=.20 else "FAIL",A=a,B=b,frames=vals))
  del fa,fb
 return dict(block=block["id"],probe="E2",scene=block["scene"],target=block.get("target_surface",block["target_label"]),status="PASS" if all(all(v.values()) for v in same.values()) and all(z["status"]=="PASS" for z in pairs) else "FAIL",invariance=same,pairs=pairs)
def centroid(m,v):
 yy,xx=np.nonzero(m);w=v[m].astype(np.float64)
 return float((xx*w).sum()/w.sum()) if w.sum()>1e-6 else None
def audit_e4(block,ss):
 sid={x["params"]["factor"]:x["id"] for x in ss};base=sid["B0"];ma=masks(base);A=rgb(base);Al=luma(A)
 invariance={factor:check_masks(base,p) for factor,p in sid.items()}
 res=[];cent=[];shadow_low=None
 for factor,p in sid.items():
  if factor=="B0":continue
  B=rgb(p);Bl=luma(B);Dlt=Al-Bl
  rms=[float(np.sqrt(np.mean(Dlt[i][ma[i]]**2))) if ma[i].any() else 0 for i in range(N)]
  frac=[float((np.abs(Dlt[i][ma[i]])>=2).mean()) if ma[i].any() else 0 for i in range(N)]
  if factor=="F_light_flip":
   for i in range(N):
    m=ma[i];c=center(m);a=centroid(m,Al[i]);b=centroid(m,Bl[i]);cent.append(dict(frame=i,base=a,flip=b,foreground_center=float(c[0]) if c is not None else None,separation=b-a if a is not None and b is not None else None))
  if factor=="F_shadow256":shadow_low=Bl.copy()
  if factor=="F_shadow2048" and shadow_low is not None:
   dvs=[float(np.sqrt(np.mean((shadow_low[i][ma[i]]-Bl[i][ma[i]])**2))) if ma[i].any() else 0 for i in range(N)]
   sf=[float((np.abs(shadow_low[i][ma[i]]-Bl[i][ma[i]])>=2).mean()) if ma[i].any() else 0 for i in range(N)]
   res.append(dict(factor="shadow2048_minus_shadow256",median_rms=q(dvs),median_fraction_changed=q(sf),status="PASS" if q(dvs)>=.25 and q(sf)>=.0005 else "FAIL"))
  res.append(dict(factor=factor,median_rms=q(rms),median_fraction_changed=q(frac),status="PASS" if q(rms)>=.5 and q(frac)>=.001 else "FAIL"))
 valid=[x for x in cent if x["separation"] is not None and x["foreground_center"] is not None]
 flipfrac=sum(x["base"]<x["foreground_center"] and x["flip"]>x["foreground_center"] for x in valid)/N
 sep=q([x["separation"] for x in valid])
 return dict(block=block["id"],probe="E4",scene=block["scene"],status="PASS" if all(all(v.values()) for v in invariance.values()) and all(x["status"]=="PASS" for x in res) and flipfrac>=.5 and sep>=20 else "FAIL",invariance=invariance,factors=res,light_flip=dict(frame_fraction=flipfrac,median_separation_px=sep,frames=cent),cpu_seconds={fac:r(p)["rgb_render_capture_encode_service_s"] for fac,p in sid.items()})
def audit_identity(block,ss):
 a=next(s["id"] for s in ss if s["params"]["identity"]=="detailed");b=next(s["id"] for s in ss if s["params"]["identity"]=="simplified")
 x,y=masks(a),masks(b);diam=[];di=[]
 for p,qv in zip(x,y):
  ds=[]
  for m in (p,qv):
   bb=bbox(m);ds.append(max(bb[2]-bb[0],bb[3]-bb[1]) if bb else 0)
  diam.append(min(ds));di.append(iou(p,qv))
 exact_camera=all(v["state"]["camera"]==w["state"]["camera"] for v,w in zip(f(a),f(b)))
 return dict(block=block["id"],probe="ID",target=block["target_label"],min_projected_diameter_px=min(diam),median_pair_mask_iou=q(di),camera_exact=exact_camera,status="PASS" if min(diam)>=128 and q(di)<.97 and exact_camera else "FAIL")
def run_unit(task):
 b,ss=task
 return audit_e1(b,ss[0]) if b["probe"]=="E1" else {"E2":audit_e2,"E4":audit_e4,"ID":audit_identity}[b["probe"]](b,ss)
def main():
 a=argparse.ArgumentParser();a.add_argument("--manifest",default=str(MAN));a.add_argument("--incremental",action="store_true");a.add_argument("--workers",type=int,default=10);z=a.parse_args();m=read(z.manifest)
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";bmap={b["id"]:b for b in m["blocks"]};sources=[s for s in m["sources"] if s["part"]==1]
 rows=[];pending=[];failed_sources=[];source_records={}
 for s in sources:
  sid=s["id"];p=folder(sid)/"render.json";rr=load(p)
  if rr.get("status")!="PASS":
   (failed_sources if rr else pending).append(dict(id=sid,detail=rr.get("error")));continue
  try:
   assert sha(folder(sid)/"proxy.mp4")==rr["video"]["sha256"];check_shape(rr["video"])
   assert len(f(sid))==N and all(q["restore_ok"] for q in f(sid))
   source_records[sid]=dict(video_sha256=rr["video"]["sha256"],frames_sha256=sha(folder(sid)/"frames.json"),mask_sha256=sha(folder(sid)/"target_masks.npz"),render_receipt_sha256=sha(p))
  except Exception as e:failed_sources.append(dict(id=sid,detail=repr(e)))
 tasks=[]
 for bid,b in bmap.items():
  if b["part"]!=1:continue
  ss=[s for s in sources if s["block"]==bid]
  if b["probe"]=="E1":
   tasks.extend((b,[s]) for s in ss if s["id"] in source_records)
  elif ss and all(s["id"] in source_records for s in ss):tasks.append((b,ss))
 with cf.ProcessPoolExecutor(max_workers=z.workers) as ex:
  futures={ex.submit(run_unit,t):t for t in tasks}
  for fut in cf.as_completed(futures):
   b,ss=futures[fut]
   try:out=fut.result()
   except Exception as exc:out=dict(block=b["id"],id=ss[0]["id"] if b["probe"]=="E1" else b["id"],probe=b["probe"],status="FAIL",error=err(exc))
   rows.append(out)
   if out.get("error"):detail=out["error"]["message"]
   elif b["probe"]=="E1":detail=[out["max_relative_diameter_error"],out["event_iou"]]
   elif b["probe"]=="E2":detail=[(x["wavelength"],x["valid_frames"],x["median_rms"],x["median_harmonic_r2"],x["status"]) for x in out["pairs"]]
   elif b["probe"]=="E4":detail=[(x["factor"],x["median_rms"],x["status"]) for x in out["factors"]]+[("flip",out["light_flip"]["frame_fraction"],out["light_flip"]["median_separation_px"])]
   else:detail=[out["min_projected_diameter_px"],out["median_pair_mask_iou"]]
   print(out.get("id",b["id"]),out["status"],detail,flush=True)
 rows.sort(key=lambda q:(q["probe"],q["block"],q.get("id","")))
 mismatches=[p for p,h in m["official_source_hashes"].items() if sha(p)!=h]
 runtime=[p for p,h in m["source_implementation_hashes"].items() if sha(p)!=h]
 status="PASS" if not pending and not failed_sources and not mismatches and not runtime and all(x["status"]=="PASS" for x in rows) and len(source_records)==len(sources) and len(rows)==82 else ("PENDING" if pending else "FAIL")
 # 64 E1 sources, 8 E2 blocks, 6 E4 blocks, 4 silhouette blocks.
 result=dict(stage="P10",status=status,at=now(),manifest_sha256=sha(z.manifest),planned_sources=len(sources),validated_source_count=len(source_records),pending=pending,failed_sources=failed_sources,rows=rows,source_records=source_records,official_source_mismatches=mismatches,implementation_mismatches=runtime,
 failed_units=[x.get("id",x["block"]) for x in rows if x["status"]!="PASS"],cpu_only=True,part=1,notes="E1 full-frame mask/decoded color event; E2 full-frame exact ID/camera/pose hash and harmonic manipulation; E4 matched geometry & centered raw luma centroid; ID separate shape intervention")
 write(X/"reports/cpu_manipulation_audit.json",result)
 print("CPU AUDIT",status,len(source_records),"/",len(sources),"units",len(rows),"; fail",result["failed_units"],"; pending",len(pending),"; source_fail",len(failed_sources),flush=True)
 return 0 if status=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
