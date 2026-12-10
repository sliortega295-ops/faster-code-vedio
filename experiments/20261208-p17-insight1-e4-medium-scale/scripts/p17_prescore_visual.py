"""Score-free decoded real output sheets, created before final scoring."""
from common import *
from p17_contract import verify
from PIL import Image,ImageDraw,ImageFont
import textwrap
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def main():
 m=verify(gpu=True);jobs={(j["pilot"],j["method"]):j for j in read(X/"configs/render_jobs.json")};arms=[a["name"] for a in m["arms"]]
 root=X/"artifacts/figures/prescore";root.mkdir(parents=True,exist_ok=True);z=load(X/"reports/prescore_visual_manifest.json")
 if z.get("status")=="PASS":
  for f,h in z["files"].items():assert sha(f)==h
  return
 for category in ("spatial_relationships","motion_binding","generative_numeracy"):
  rr=[r for r in m["rows"] if r["category"]==category];lw=300;cw=256;rh=492;hh=80
  im=Image.new("RGB",(lw+cw*7+12,hh+rh*len(rr)+20),"#edf3f7");d=ImageDraw.Draw(im)
  d.text((10,6),"P17 | Score-free measured outputs · "+category.replace("_"," "),font=font(24,True),fill="#173754")
  for j,a in enumerate(arms):d.text((lw+j*cw+6,55),a,font=font(15,True),fill="#315875")
  for i,r in enumerate(rr):
   y=hh+i*rh;d.rounded_rectangle((5,y,lw-4,y+rh-5),6,fill="white")
   d.text((13,y+8),r["id"]+" · "+r["cohort"],font=font(16,True),fill="#24415e")
   for k,ln in enumerate(textwrap.wrap(r["prompt"],34)[:9]):d.text((13,y+33+k*17),ln,font=font(13),fill="#435a70")
   for j,a in enumerate(arms):
    x=lw+j*cw+4;d.rounded_rectangle((x,y,x+cw-6,y+rh-5),5,fill="white")
    job=jobs[(r["id"],a)];receipt=read(job["receipt"])
    if receipt["status"]!="PASS":
     d.text((x+8,y+180),"NO VIDEO",font=font(16,True),fill="#a94449");continue
    v=receipt["worker"]["video"];assert sha(v["path"])==v["sha256"]
    for k,(f,z) in enumerate(zip([0,62,123],frames(v["path"],[0,62,123]))):
     q=Image.fromarray(z);q.thumbnail((cw-12,142));im.paste(q,(x+3,y+4+k*162));d.text((x+5,y+146+k*162),f"frame {f}",font=font(12),fill="#45617a")
  im.save(root/(category+".png"))
 write(X/"reports/prescore_visual_manifest.json",{"status":"PASS","at":now(),"files":{str(p):sha(p) for p in root.glob("*.png")},"score_free":True,"frames":[0,62,123],"no_scores_read":True})
 print("P17 score-free sheets ready")
if __name__=="__main__":main()
