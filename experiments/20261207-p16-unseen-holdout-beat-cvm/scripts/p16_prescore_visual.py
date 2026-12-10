"""CPU contact sheets, before any final objective/VLM evaluation is read."""
from common import *
from p16_contract import verify
from PIL import Image,ImageDraw,ImageFont
import textwrap
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def frames3(j):
 q=read(j["receipt"]);v=q.get("worker",{}).get("video") if q["status"]=="PASS" else None
 if not v:return [None]*3
 assert sha(v["path"])==v["sha256"];return [Image.fromarray(a) for a in frames(v["path"],[0,62,123])]
def main():
 verify(gpu=True)
 prev=load(X/"reports/prescore_visual_manifest.json")
 if prev.get("status")=="PASS":
  for p,h in prev["files"].items():assert sha(p)==h
  return
 cs={r["id"]:r for r in read(X/"configs/holdout12_manifest.json")["rows"]};rows=read(X/"configs/logical_arms.json")
 fo=X/"artifacts/figures/prescore_visual";fo.mkdir(parents=True,exist_ok=True)
 # One category per sheet: original 3 arms and routed Draft; routed Full
 # exactly reuses the already shown Pure or BAM reference.
 keys=("pure","cvm","bam","route_draft");heads=("Pure","CVM","v4.2 Full","4B Routed")
 for h in range(3):
  block=rows[h*4:h*4+4];lw=310;cw=230;rh=164;head=84;W=lw+12*cw+18;H=head+rh*len(block)+12
  im=Image.new("RGB",(W,H),"#edf3f7");d=ImageDraw.Draw(im)
  d.text((12,8),"P16 | Score-free actual output inspection, 0/62/123",font=font(25,True),fill="#173754")
  for j,n in enumerate(heads):d.text((lw+j*3*cw+6,48),n,font=font(18,True),fill="#315875")
  for i,l in enumerate(block):
   c=cs[l["id"]];y=head+i*rh;d.rounded_rectangle((5,y,lw-4,y+rh-5),6,fill="white");d.text((13,y+6),c["id"],font=font(16,True),fill="#24415e")
   for k,ln in enumerate(textwrap.wrap(c["prompt"],36)[:5]):d.text((13,y+30+k*17),ln,font=font(13),fill="#435a70")
   d.text((13,y+135),"Route "+l["route"],font=font(14,True),fill="#176d59")
   all_=[]
   for k in keys:all_+=frames3(l[k])
   for j,q in enumerate(all_):
    x=lw+j*cw+4;d.rounded_rectangle((x,y,x+cw-6,y+rh-5),5,fill="white")
    if q is None:d.text((x+10,y+62),"NO VIDEO",font=font(14,True),fill="#a94449")
    else:q.thumbnail((cw-12,145));im.paste(q,(x+3,y+4))
  im.save(fo/f"p16_prescore_{h+1}.png")
 write(X/"reports/prescore_visual_manifest.json",{"status":"PASS","at":now(),"files":{str(p):sha(p) for p in fo.glob("*.png")},"score_free":True})
 print("P16 score-free real visual grid",flush=True)
if __name__=="__main__":main()
