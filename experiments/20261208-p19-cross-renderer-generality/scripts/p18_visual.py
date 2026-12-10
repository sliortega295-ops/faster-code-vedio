"""Real decoded frames only; no generated illustration or rerendering."""
from common import *
from PIL import Image,ImageDraw,ImageFont
import textwrap
NAMES={"pure":"Pure H3","cvm":"CVM-Qwen + Full20","bam":"Frozen v4.2 + Full20","full_system":"Fork + v4.2 + Draft"}
def font(n,b=False):
 return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def fmt(x,d=3):
 return f"{x:.{d}f}" if x is not None else "NA"
def grid(rows,keys,name,*,title,indices=(62,),score=True,width=310):
 # For multiframe audits each method column shows a vertical temporal strip.
 cw=width;lw=320;hh=90;fh=round((cw-12)*544/960);rh=(fh+9)*len(indices)+42;W=lw+cw*len(keys)+8;H=hh+rh*len(rows)+23
 im=Image.new("RGB",(W,H),"#edf3f7");d=ImageDraw.Draw(im)
 d.text((14,7),title,font=font(24,True),fill="#173853")
 d.text((14,42),"Real encoded frames "+", ".join(str(i) for i in indices)+"; fixed task IDs; missing deliveries are not replaced.",font=font(14),fill="#46657e")
 for k,a in enumerate(keys):d.text((lw+k*cw+6,66),NAMES.get(a,a),font=font(15,True),fill="#284965")
 for i,r in enumerate(rows):
  y=hh+i*rh;d.rounded_rectangle((6,y,lw-4,y+rh-4),6,fill="white",outline="#d2dce7")
  d.text((14,y+7),r["task"]+" · "+r["group"],font=font(15,True),fill="#203a53")
  for k,line in enumerate(textwrap.wrap(r["prompt"],39)[:max(4,(rh-54)//17)]):d.text((14,y+30+17*k),line,font=font(12),fill="#4a6276")
  for k,a in enumerate(keys):
   z=r["methods"][a];v=z.get("video");x=lw+k*cw+3
   d.rounded_rectangle((x,y,x+cw-6,y+rh-4),5,fill="white")
   if v:
    assert sha(v["path"])==v["sha256"]
    fr=frames(v["path"],list(indices));assert len(fr)==len(indices)
    for n,f in enumerate(fr):
     q=Image.fromarray(f);q.thumbnail((cw-12,fh),Image.Resampling.LANCZOS);im.paste(q,(x+3,y+3+n*(fh+9)))
   else:d.text((x+12,y+50),"NO DELIVERED VIDEO",font=font(15,True),fill="#a94449")
   if score:
    t0=f"Task {fmt(z.get('original_score'))} | App {fmt(z.get('appearance'))} | Nat {fmt(z.get('naturalness'),1)}"
    t1=f"{'STRICT PASS' if z.get('strict_pass') else 'NO PASS'} | {z.get('generation_status','NA')}"
    if a=="full_system":t1+=" · "+str(z.get("route","")).replace("PASS_REUSE_RESUMED_PURE","PASS").replace("PASS_REUSE_PURE","PASS").replace("FAIL_CODE_DRAFT","FAIL")[:17]
    d.text((x+4,y+rh-36),t0,font=font(12,True),fill="#31536e");d.text((x+4,y+rh-20),t1,font=font(11),fill="#26705c")
   else:d.text((x+5,y+rh-24),z.get("generation_status","NA"),font=font(12),fill="#31536e")
 d.text((14,H-19),"Decoded from SHA-verified MP4s; frame strips are not an independent video-level judgment.",font=font(12),fill="#4c6580")
 p=X/"artifacts/figures"/name;p.parent.mkdir(parents=True,exist_ok=True);im.save(p);return str(p)
