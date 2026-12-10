"""Read-only detector-identity ambiguity audit, not a new primary metric."""
from common import *
from PIL import Image,ImageDraw,ImageFont
import collections,statistics,copy
import p15_report as rep
TH=.5
ARMS=("pure","v32","cvm","v41","full","integrated")
def source(c,k):
 pid=c["id"]
 if k in ("pure","v32","cvm"):
  q=c["baselines"].get({"pure":"pure","v32":"v32_final","cvm":"cvm_qwen_medium"}[k],{}).get("evaluation_receipts",{}).get("objective")
  if q:assert sha(q["path"])==q["sha256"];return Path(q["path"])
  return None
 if k=="v41":
  v=c["baseline_v41"].get("video")
  if not v:return None
  p=Path(v["path"]);return p.parents[3]/"reports/objective"/(p.parent.name+".json")
 if k=="integrated" and c["route"]["decision"]["fail_closed_pass"]:return source(c,"pure")
 return X/"reports/objective"/f"p15__v42_{k}__{pid}.json"
def nms(boxes,cross):
 # Frozen score uses label exact counts; deterministic class-agnostic NMS
 # is a clearly separate sensitivity, not an assertion which class is right.
 a=[(lab,z) for lab,qs in boxes.items() for z in qs]
 a.sort(key=lambda q:(-float(q[1]["confidence"]),q[0],tuple(q[1]["box"])))
 keep=[];removed=[]
 for lab,z in a:
  overlapping=[(l,w,rep.iou(z["box"],w["box"])) for l,w in keep if (cross or l==lab) and rep.iou(z["box"],w["box"])>=TH]
  if overlapping:
   l,w,v=max(overlapping,key=lambda q:q[2]);removed.append(dict(suppressed=lab,retained=l,iou=v,suppressed_confidence=z["confidence"],retained_confidence=w["confidence"]))
  else:keep.append((lab,z))
 return collections.Counter(l for l,z in keep),removed
def one(c,k,p):
 if not p or not p.exists():return None
 a=read(p)
 if a.get("status")!="PASS":return None
 v=a["result"];e=read(c["entry_path"]);labels=[x.strip() for x in e["objects"].split(",")];nums=[int(x.strip()) for x in e["numbers"].split(",")]
 def score(n):return sum(n.get(l,0)==g for l,g in zip(labels,nums))/len(nums)
 fs=[]
 for f in v["frames"]:
  s,sr=nms(f["boxes"],False);k_,kr=nms(f["boxes"],True)
  cr=[r for r in kr if r["suppressed"]!=r["retained"]]
  fs.append(dict(frame=f["frame"],sameclass=dict(s),exclusive=dict(k_),same_score=score(s),exclusive_score=score(k_),cross_removed=cr))
 avg=lambda key:statistics.mean(z[key] for z in fs)
 ov=[q for z in fs for q in z["cross_removed"]]
 return {"task":c["id"],"arm":k,"receipt":str(p),"receipt_sha256":sha(p),"original_score":v["score"],"original_strict":v["strict_pass"],"same_class_nms_score":avg("same_score"),"same_class_strict":sum(z["same_score"]==1 for z in fs)>=12,"cross_label_exclusive_score":avg("exclusive_score"),"cross_label_strict":sum(z["exclusive_score"]==1 for z in fs)>=12,"cross_removed_frames":sum(bool(z["cross_removed"]) for z in fs),"cross_removed_count":len(ov),"max_cross_iou":max((z["iou"] for z in ov),default=None),"frames":fs}
def overlay(c):
 fnt=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n)
 W0,H0=960,544;im=Image.new("RGB",(2*W0,H0+92),"#edf2f7");d=ImageDraw.Draw(im)
 d.text((14,8),"P15 exact detector boxes | tc_count_0190 | duplicate cross-label identity",font=fnt(27),fill="#1c3952")
 for i,k in enumerate(("full","integrated")):
  p=source(c,k);z=read(p)["result"];j=read(X/"reports/runs"/f"p15__v42_{k}__{c['id']}.json");v=j["worker"]["video"]
  assert sha(v["path"])==v["sha256"]
  q=Image.fromarray(frames(v["path"],[z["sample_indices"][0]])[0]);dd=ImageDraw.Draw(q)
  colors={"kite":"#ff4040","balloon":"#11d7ff"}
  for l,b in z["frames"][0]["boxes"].items():
   for idx,b_ in enumerate(b):
    x0,y0,x1,y1=b_["box"];color=colors.get(l,"#ffff00")
    off=3 if l=="kite" else -3
    dd.rectangle((x0+off,y0+off,x1+off,y1+off),outline=color,width=4)
    yy=max(2,y0+(-27 if l=="kite" else 3));txt=f"{l} {b_['confidence']:.2f}";dd.rectangle((x0,yy,x0+145,yy+24),fill="#212d3b");dd.text((x0+4,yy+2),txt,font=fnt(16),fill=color)
  im.paste(q,(i*W0,50));d.text((i*W0+10,H0+57),f"{'Matched Full20' if k=='full' else 'Fork Draft'} | original count score {z['score']:.3f}",font=fnt(21),fill="#244766")
 im.save(X/"artifacts/figures/p15_count0190_box_overlap.png")
def main():
 m=read(X/"configs/p15_manifest.json");rows=[];count=[]
 for c in m["cases"]:
  if c["difficulty"]!="Medium":continue
  r={"task":c["id"],"methods":{}}
  for k in ARMS:
   p=source(c,k);z=load(p) if p else {};v=z.get("result") if z.get("status")=="PASS" else None
   if k=="v41" and c["baseline_v41"].get("video"):assert p.is_file(),p
   if c["category"]=="generative_numeracy" and v:
    q=one(c,k,p);count.append(q);s=q["cross_label_exclusive_score"];sp=q["cross_label_strict"]
   else:s=v.get("score") if v else None;sp=v.get("strict_pass") if v else None
   r["methods"][k]={"original_score":v.get("score") if v else None,"exclusive_sensitivity":s,"exclusive_strict":sp}
  rows.append(r)
 ag={}
 for k in ARMS:
  q=[r["methods"][k] for r in rows];s=[v["exclusive_sensitivity"] for v in q if rep.num(v["exclusive_sensitivity"])]
  ag[k]={"delivery_adjusted":sum(s)/12,"valid_mean":statistics.mean(s) if s else None,"valid":len(s),"strict":sum(v["exclusive_strict"] is True for v in q)}
 pairs={}
 for k in ("full","integrated"):
  pairs[k]=rep.paired(rows,"cvm",k,"exclusive_sensitivity")
  r2=copy.deepcopy(rows)
  for r in r2:
   for z in r["methods"].values():z["original_score"]=z["exclusive_sensitivity"]
  pairs[k+"_all12"]=rep.paired(r2,"cvm",k,"delivery_adjusted_score")
 result={"status":"PASS","at":now(),"frozen_scores_unchanged":True,"scope":"all 4 Medium count prompts and all six arms; original score retained for Spatial/Motion; CPU-only sensitivity from identical archived boxes","rule":"descending confidence greedy NMS across all labels at IoU>=0.5; confidence is not calibrated across classes, so this is diagnostic not an alternative ground-truth metric","per_count_task":count,"medium_aggregate":ag,"paired_sensitivity":pairs,"rows":rows}
 write(X/"reports/p15_crosslabel_count_sensitivity.json",result)
 overlay(next(c for c in m["cases"] if c["id"]=="tc_count_0190"))
 print(json.dumps({"medium":ag,"paired":pairs,"count0190":[{k:q[k] for k in ("arm","original_score","cross_label_exclusive_score","cross_removed_frames","max_cross_iou")} for q in count if q["task"]=="tc_count_0190"]},indent=2),flush=True)
if __name__=="__main__":main()
