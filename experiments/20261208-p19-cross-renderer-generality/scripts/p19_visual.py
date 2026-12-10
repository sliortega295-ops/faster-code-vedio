from common import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np,textwrap,io
NAMES={"A0_base":"A0 Lambert","A1_pbr":"A1 PBR","A2_shadow2048":"A2 2048 shadows","A3_tex_fg":"A3 FG texture","A5_low_contrast":"A5 low contrast"}
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def sample(v,n=8,size=None,ids=None):
 assert sha(v["path"])==v["sha256"]
 if ids is None:ids=np.linspace(0,v["frames"]-1,n,dtype=int).tolist()
 else:ids=list(ids);n=len(ids)
 w,h=v["width"],v["height"];f="select="+"+".join(f"eq(n\\,{i})" for i in ids)
 if size:w,h=size;f+=f",scale={w}:{h}:flags=lanczos"
 b=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",v["path"],"-an","-vf",f,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
 assert len(b)==n*w*h*3,(v["path"],len(b),n*w*h*3)
 return np.frombuffer(b,np.uint8).reshape(n,h,w,3).copy()
def fr(v,mode="mid"):
 ids=[v["frames"]//2] if mode=="mid" else [0,v["frames"]//2,v["frames"]-1]
 a=sample(v,ids=ids);return [Image.fromarray(x) for x in a]
def fmt(x,d=3):return f"{x:.{d}f}" if type(x) in (int,float) else "NA"
def grid(rows,keys,labels,path,title,*,mode="mid",score=True,cw=253):
 lw=310;hh=84;fh=round((cw-12)*.585);n=1 if mode=="mid" else 3;rh=(fh+7)*n+42
 im=Image.new("RGB",(lw+len(keys)*cw+9,hh+len(rows)*rh+21),"#eef3f6");d=ImageDraw.Draw(im)
 d.text((12,7),title,font=font(23,True),fill="#18384d")
 d.text((12,42),"Actual native frames; fixed prompts; missing CVM coding deliveries retained. No synthetic visual examples.",font=font(13),fill="#476779")
 for k,l in enumerate(labels):d.text((lw+k*cw+6,62),l,font=font(14,True),fill="#294e65")
 for i,r in enumerate(rows):
  y=hh+i*rh;d.rounded_rectangle((5,y,lw-4,y+rh-4),6,fill="white",outline="#d4dee5")
  d.text((13,y+7),r["task"]+" | "+r["group"],font=font(14,True),fill="#1a405c")
  for k,t in enumerate(textwrap.wrap(r["prompt"],40)[:max(4,(rh-50)//17)]):d.text((13,y+31+k*17),t,font=font(12),fill="#486372")
  for k,a in enumerate(keys):
   z=r["methods"][a];x=lw+k*cw+3;d.rounded_rectangle((x,y,x+cw-5,y+rh-4),5,fill="white");v=z.get("video")
   if v:
    for i0,q in enumerate(fr(v,mode)):
     q.thumbnail((cw-12,fh),Image.Resampling.LANCZOS);im.paste(q,(x+4+(cw-12-q.width)//2,y+3+i0*(fh+7)))
   else:d.text((x+12,y+55),"NO DELIVERED VIDEO",font=font(13,True),fill="#ab434c")
   if score:d.text((x+3,y+rh-37),f"Task {fmt(z.get('original_score'))} | App {fmt(z.get('appearance'))}",font=font(12,True),fill="#244c63");d.text((x+3,y+rh-21),f"Nat {fmt(z.get('naturalness'),1)}/4 | {'STRICT' if z.get('strict_pass') else 'NO PASS'}",font=font(11),fill="#26705c")
   else:d.text((x+4,y+rh-24),z.get("generation_status","NA"),font=font(12),fill="#31536e")
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);im.save(p);return p
