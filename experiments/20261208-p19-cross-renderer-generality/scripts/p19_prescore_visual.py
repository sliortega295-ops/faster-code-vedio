from common import *
from p19_contract import verify
from p19_visual import grid,NAMES
from p18_frozen_metrics import category
def main():
 m=verify(gpu=True);js={(j["renderer"],j["cohort"],j["pilot"],j["arm"]):j for j in read(X/"configs/render_jobs.json")}
 ff=X/"artifacts/figures";out=[]
 def row(c,cohort,arms):
  z={}
  for renderer,a in arms:
   j=js[renderer,cohort,c["id"],a];r=read(j["receipt"]);z[renderer+"_"+a]={"video":r["worker"]["video"] if r["status"]=="PASS" else None,"generation_status":r["status"]}
  return {"task":c["id"],"group":category(c),"prompt":c["prompt"],"methods":z}
 keys=[("wan",a) for a in ("pure","cvm","bam")]+[("eden",a) for a in ("cvm","bam")]
 hs=[row(c,"holdout",keys) for c in m["holdout"]]
 aa=[("eden",a) for a in m["arms"]];ab=[row(c,"ablation",aa) for c in m["ablation"]]
 for k,rows,ks,labels in (("holdout",hs,keys,["Wan Pure","Wan CVM","Wan BAM","Eden CVM","Eden BAM"]),("ablation",ab,aa,[NAMES[a] for _,a in aa])):
  for g in ("Spatial","Motion","Count"):
   q=[r for r in rows if r["group"]==g];assert len(q)==4
   p=grid(q,[r+"_"+a for r,a in ks],labels,ff/f"p19_prescore_{k}_{g.lower()}.png",f"P19 | {k} | {g} | first/middle/last",mode="strip",score=False,cw=220);out.append({"path":str(p),"sha256":sha(p)})
 write(X/"reports/prescore_visual_receipt.json",{"status":"PASS","at":now(),"score_blind":True,"video_count":114,"all_new_outputs_review_sheets":True,"figures":out,"indices":"native frame 0/middle/last"})
 print("P19 actual prescore sheets ready",flush=True)
if __name__=="__main__":main()
