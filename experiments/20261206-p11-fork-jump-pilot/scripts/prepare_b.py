"""CPU preview statistics, one globally fixed direct-arm selection, exact
P6.5 mosaic reproduction on draft frames. No GPU model invoked here."""
from common import *
from mosaic import mosaic
import numpy as np,cv2,math
cv2.setNumThreads(1)
def metrics(v):
 assert sha(v["path"])==v["sha256"];ids=np.linspace(0,v["frames"]-1,16,dtype=int).tolist();a=frames(v["path"],ids)
 vals=[];hs=np.zeros(512,np.float64)
 for im in a:
  gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);vals.append(float(cv2.Laplacian(gray,cv2.CV_64F).var()))
  q=(im.astype(np.int32)//32);idx=q[:,:,0]*64+q[:,:,1]*8+q[:,:,2];hs+=np.bincount(idx.ravel(),minlength=512)
 hs/=hs.sum();return float(np.median(vals)),hs,ids
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";m=read(X/"configs/p11_manifest.json")
 rows=[]
 for c in m["cases"]:
  pv=c["pure"]["video"];l,h,ids=metrics(pv)
  rows.append(dict(case=c["id"],arm="full20",laplacian=l,palette_tv=0.,video_sha256=pv["sha256"],indices=ids))
  for j in c["preview_jobs"]:
   r=load(j["receipt"])
   if r.get("status")!="PASS":continue
   v=r["worker"]["video"];p,q,i=metrics(v)
   rows.append(dict(case=c["id"],arm=j["method"],laplacian=p,palette_tv=float(.5*np.abs(q-h).sum()),video_sha256=v["sha256"],indices=i))
 write(X/"reports/pixel_metrics.json",dict(status="PASS" if len(rows)==54 else "PARTIAL",at=now(),metric="median native-resolution grayscale Laplacian variance across 16 frames; 8x8x8 joint RGB palette normalized histogram TV",rows=rows))
 parity=load(X/"reports/parity_acceptance.json");assert parity.get("status")=="PASS","exact trajectory / encoder-null parity gate not passed"
 assert len(rows)==54,"missing preview outputs"
 by={(r["case"],r["arm"]):r for r in rows};fails=[c for c in m["cases"] if not c["expected_pure_pass"]]
 comparison=[dict(case=c["id"],s12=by[c["id"],"direct_8step_s12"]["laplacian"],s5=by[c["id"],"direct_8step_s5"]["laplacian"]) for c in fails]
 choice="direct_8step_s12" if sum(q["s12"]>q["s5"] for q in comparison)>=3 and sum(math.log1p(q["s12"])-math.log1p(q["s5"]) for q in comparison)>0 else "direct_8step_s5"
 selection=dict(status="PASS",selected=choice,rule=m["direct_rule"],case_comparisons=comparison,at=now(),parity_sha256=sha(X/"reports/parity_acceptance.json"),manifest_sha256=sha(X/"configs/p11_manifest.json"))
 write(X/"reports/direct_selection.json",selection)
 tasks=[];all_jobs=[]
 for c in fails:
  prepared=[]
  for j,arm in zip(c["downstream_jobs"],("fj_k6_j3",choice)):
   src=next(z for z in c["preview_jobs"] if z["method"]==arm);r=read(src["receipt"])["worker"];v=r["video"]
   tt=time.perf_counter();ref=mosaic(v,X/"artifacts/draft_mosaic"/c["id"]/arm/"draft_mosaic.png");elapsed=time.perf_counter()-tt
   full=c["full_mosaic"];p=full["proxy"];s=full["render_prompt"];assert sha(p["path"])==p["sha256"] and sha(s["path"])==s["sha256"]
   raw=dict(id=j["id"],part=1,probe="P11",task="draft_mosaic",seed=42,keep=5,steps=20,model=m["model"],shape=m["shape"],prompt=Path(s["path"]).read_text(),proxy_path=p["path"],proxy_sha256=p["sha256"],style_ref=ref,output=j["output"],receipt=str(X/"reports/ref_generation"/(j["id"]+".json")))
   q=dict(job=j,raw_job=raw,preview_arm=arm,preview_receipt=src["receipt"],draft_mosaic=ref,mosaic_seconds=elapsed,frozen_full=full)
   prepared.append(q);all_jobs.append(q)
  fc=X/"configs/part_b_cases"/(c["id"]+".json");write(fc,prepared)
  tasks.append(dict(id=c["id"],preferred_card=c["preferred_card"],command=[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/ref_case.py"),"--case",c["id"],"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports/part_b"/(c["id"]+".json"))))
 write(X/"configs/part_b_jobs.json",all_jobs)
 # On remaining two idle cards, old exact objective and Qwen scoring can
 # evaluate A while the four Fail-case workers generate their two B arms.
 for tid,card,script in [("objective",2,"objective_pilot.py"),("qwen",1,"qwen_pilot.py")]:
  tasks.append(dict(id=tid,preferred_card=card,command=[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts"/script),"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports"/(tid+"_done.json"))))
 write(X/"configs/part_b_eval_tasks.json",tasks)
 print("DIRECT SELECTION",choice,"B jobs",len(all_jobs),flush=True)
if __name__=="__main__":main()
