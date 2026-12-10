"""CPU evidence sheets made from actual final decoded proxies, not illustrations."""
from common import *
import numpy as np,argparse
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_erosion
def font(n):
 for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/usr/share/fonts/dejavu/DejaVuSans.ttf"):
  if Path(p).exists():return ImageFont.truetype(p,n)
 return ImageFont.load_default()
def box(m):
 y,x=np.nonzero(m)
 if len(x):return (max(0,int(x.min())-6),max(0,int(y.min())-6),min(W,int(x.max())+7),min(H,int(y.max())+7))
 return (0,0,W,H)
def picture(s,i=62):
 p=X/"artifacts/sources"/s;z=frames(p/"proxy.mp4",[i])[0];return Image.fromarray(z),np.load(p/"target_masks.npz")["mask"][i]
def tile(im,wh):
 im=im.copy();im.thumbnail(wh,Image.Resampling.LANCZOS)
 t=Image.new("RGB",wh,"#e9edf1");t.paste(im,((wh[0]-im.width)//2,(wh[1]-im.height)//2));return t
def sheet(tag,title,heads,rows,cell=(310,176)):
 cw,ch=cell;lr=210;top=62;gap=9
 im=Image.new("RGB",(lr+len(heads)*(cw+gap)+12,top+len(rows)*(ch+27)+12),"#f4f7fa");d=ImageDraw.Draw(im)
 d.text((12,8),title,font=font(21),fill="#14283d")
 for c,s in enumerate(heads):d.text((lr+c*(cw+gap),39),s,font=font(14),fill="#27384a")
 for r,(caption,items) in enumerate(rows):
  y=top+r*(ch+27);d.multiline_text((9,y+5),caption,font=font(15),fill="#233850",spacing=4)
  for c,(pic,lab) in enumerate(items):
   x=lr+c*(cw+gap);im.paste(tile(pic,(cw,ch)),(x,y))
   d.text((x+3,y+ch+3),lab,font=font(13),fill="#233850")
 path=X/"artifacts/figures"/("cpu_source_qa_"+tag+".png");path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
 return dict(path=str(path),sha256=sha(path),pixel_size=list(im.size))
def main():
 a=argparse.ArgumentParser();a.add_argument("--manifest",default=str(X/"configs/p10_manifest.json"));p=a.parse_args();m=read(p.manifest);audit=read(X/"reports/cpu_manipulation_audit.json")
 block=[b for b in m["blocks"] if b["part"]==1]
 results=[]
 for mode in ("spatial","temporal"):
  rows=[];levels=(16,32,48,96) if mode=="spatial" else (2,4,8,16)
  for b in block:
   if b["probe"]!="E1":continue
   it=[]
   for lev in levels:
    sid=b["id"]+("__d%03d"%lev if mode=="spatial" else "__t%02d"%lev)
    f=62 if mode=="spatial" else b["event_start"]
    pic,ma=picture(sid,f)
    # draw an outline only in QA (not generator input), add actual bbox coordinate.
    draw=ImageDraw.Draw(pic);bb=box(ma)
    if ma.any():draw.rectangle(bb,outline="#ffffff",width=2)
    it.append((pic,"frame %d | %d px²"%(f,int(ma.sum()))))
   rows.append((b["id"]+"\n"+b["target_label"]+"\n"+(b["stratum"] if mode=="spatial" else b["event_type"]),it))
  results.append(sheet("e1_"+mode,"E1 input manipulation | actual decoded source frames",[(str(v)+" px" if mode=="spatial" else str(v)+" frames") for v in levels],rows))
 rows=[]
 for b in block:
  if b["probe"]!="E2":continue
  it=[]
  for w in (8,16,32,64):
   A,ma=picture(b["id"]+"__w%02dA"%w);B,mb=picture(b["id"]+"__w%02dB"%w)
   roi=box(ma);a=np.asarray(A).astype(float);bb=np.asarray(B).astype(float)
   dd=np.clip(127.5+(a-bb)*1.5,0,255).astype(np.uint8);dd[~ma]=127
   trip=Image.new("RGB",(315,183),"#f2f4f6")
   for i,img in enumerate((A.crop(roi),B.crop(roi),Image.fromarray(dd).crop(roi))):
    trip.paste(tile(img,(105,154)),(105*i,17));ImageDraw.Draw(trip).text((105*i+3,0),["A","B","A-B"][i],font=font(13),fill="#172b3a")
   it.append((trip,"f62  | interior crop"))
  rows.append((b["id"]+"\n"+b["target_label"]+"\n"+b["scene_kind"],it))
 results.append(sheet("e2","E2 matched internal-surface normal-relief perturbation (A, B, signed RGB difference)",["8 px","16 px","32 px","64 px"],rows,cell=(315,183)))
 rows=[]
 for b in block:
  if b["probe"]!="E4":continue
  items=[]
  for fac in ("B0","F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"):
   im,ma=picture(b["id"]+"__"+fac);items.append((im,"frame 62"))
  rows.append((b["id"]+"\n"+b["scene"].replace("_","\n",1),items))
 results.append(sheet("e4","E4 official CVB locally re-rendered | same camera, geometry and state",["B0","PBR only","texture only","light flip","shadow256","shadow2048"],rows,(245,139)))
 rows=[]
 for b in block:
  if b["probe"]!="ID":continue
  it=[]
  for v in ("detailed","simplified"):
   im,ma=picture(b["id"]+"__"+v);it.append((im,"frame 62"))
  rows.append((b["id"]+"\n"+b["target_label"],it))
 results.append(sheet("identity","Separate identity-critical geometry counterexamples (not E2 same-mask arms)",["identity parts","simplified envelope"],rows,(450,255)))
 write(X/"reports/cpu_visual_qa.json",dict(status="FIGURES_READY",at=now(),manifest_sha256=sha(p.manifest),audit_sha256=sha(X/"reports/cpu_manipulation_audit.json"),figures=results))
 print("CPU QA FIGURES",len(results),flush=True)
if __name__=="__main__":main()
