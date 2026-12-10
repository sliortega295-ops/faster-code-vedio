from common import *
from PIL import Image,ImageDraw,ImageOps
import io
R=X/"reports";S=read(R/"p4_pilot_summary.json")
out=R/"figures";out.mkdir(exist_ok=True)
emap={(r["pilot"],r["backbone"]):r for r in S["rows"] if r["renderer"]=="edenlive"}
def frames(v):
 path=Path(v["path"]);assert sha(path)==v["sha256"]
 n=v["frames"];idx=[0,round((n-1)/3),round(2*(n-1)/3),n-1];select="select="+ "+".join(f"eq(n\\,{i})" for i in idx)
 w,h=320,180
 cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(path),"-an","-vf",select+f",scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2","-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"]
 data=subprocess.check_output(cmd);assert len(data)==len(idx)*w*h*3,(path,len(data))
 return [Image.frombytes("RGB",(w,h),data[i*w*h*3:(i+1)*w*h*3]) for i in range(len(idx))]
allout=[]
for case in S["protocol"]["experiment_matrix"]["e0_ids"]:
 rows=[]
 for method,model in (("pure","none"),("cvm","qwen"),("cvm","closed"),("coda","qwen"),("coda","closed"),("ours","qwen"),("ours","closed")):
  r=next(r for r in S["e0"] if r["pilot"]==case and r["method"]==method and r["backbone"]==model)
  rows.append((method+" "+model,r))
 for b in ("qwen","closed"):rows.append(("ours "+b+" Eden",emap[(case,b)]))
 W=1480;rowh=194;im=Image.new("RGB",(W,38+len(rows)*rowh),"white");d=ImageDraw.Draw(im)
 d.text((8,8),case+" | fixed normalized timeline; missing cells left blank",fill="black")
 for j,(label,r) in enumerate(rows):
  y=38+j*rowh;d.text((4,y+12),label+"\nScore "+(f'{r["score"]:.3f}' if r["score"] is not None else "missing"),fill="black",spacing=3)
  v=r.get("video")
  if not v or r["generation_status"]!="PASS":
   d.text((220,y+90),"No delivered video",fill="black");continue
  for i,fr in enumerate(frames(v)):im.paste(fr,(180+i*325,y))
 path=out/("e0_"+case+"_contact_sheet.png");im.save(path);allout.append({"case":case,"path":str(path),"sha256":sha(path),"rows":len(rows)})
write(R/"p4_qualitative_figures.json",allout);print(len(allout),"qualitative sheets")
