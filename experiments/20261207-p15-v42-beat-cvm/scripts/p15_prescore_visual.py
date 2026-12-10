"""CPU-only, score-free direct contact sheets after all frozen H3 renders."""
from common import *
from PIL import Image,ImageDraw,ImageFont
import textwrap
from p15_prepare_phase2 import verify_freeze
def fnt(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def three(v):
 if v is None:return [None]*3
 assert sha(v["path"])==v["sha256"]
 return [Image.fromarray(a) for a in frames(v["path"],[0,62,123])]
def main():
 verify_freeze();m=read(X/"configs/p15_manifest.json");jobs={(j["pilot"],j["method"]):j for j in read(X/"configs/render_jobs.json")}
 rows=[]
 for c in m["cases"]:
  cp=read(X/"reports/coding/v4.2-frozen"/(c["id"]+".json"))
  a=read(jobs[c["id"],"v42_full"]["receipt"]);b=read(jobs[c["id"],"v42_integrated"]["receipt"])
  rows.append((c,cp.get("proxy"),a.get("worker",{}).get("video") if a["status"]=="PASS" else None,b.get("worker",{}).get("video") if b["status"]=="PASS" else None))
 out=X/"artifacts/figures/prescore_visual";out.mkdir(parents=True,exist_ok=True)
 Lw,CW,RH,HEAD=312,272,182,73;W=Lw+9*CW+14
 for g in range(4):
  block=rows[g*5:(g+1)*5];im=Image.new("RGB",(W,HEAD+RH*len(block)+12),"#edf2f7");d=ImageDraw.Draw(im)
  d.text((14,8),"P15 score-free actual video inspection | Proxy, matched Full20, routed",font=fnt(25,True),fill="#193a55")
  for j,k in enumerate(("Proxy f0","Proxy f62","Proxy f123","Full f0","Full f62","Full f123","Routed f0","Routed f62","Routed f123")):d.text((Lw+j*CW+8,48),k,font=fnt(16,True),fill="#315875")
  for i,(c,p,a,b) in enumerate(block):
   y=HEAD+i*RH;d.rounded_rectangle((5,y,Lw-4,y+RH-5),6,fill="white")
   d.text((13,y+7),c["id"],font=fnt(16,True),fill="#24415e")
   for k,t in enumerate(textwrap.wrap(c["prompt"],37)[:6]):d.text((13,y+32+17*k),t,font=fnt(13),fill="#435a70")
   d.text((13,y+150),"Route "+("PASS" if c["route"]["decision"]["fail_closed_pass"] else "FAIL"),font=fnt(14,True),fill="#155f51")
   for j,q in enumerate(three(p)+three(a)+three(b)):
    x=Lw+j*CW+3;d.rounded_rectangle((x,y,x+CW-6,y+RH-5),5,fill="white")
    if q is None:d.text((x+12,y+70),"NO VIDEO",font=fnt(16,True),fill="#a94449")
    else:q.thumbnail((CW-12,169));im.paste(q,(x+3,y+6))
  im.save(out/f"p15_prescore_{g+1}.png")
 print("P15 score-free grid generated from 20 actual proxy/full/routed rows",flush=True)
if __name__=="__main__":main()
