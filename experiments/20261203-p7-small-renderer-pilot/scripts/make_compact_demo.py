from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
X=Path(__file__).resolve().parents[1];pid="tc_count_0190";s=json.loads((X/"reports/p7_summary.json").read_text());r={x["method"]:x for x in s["rows"] if x["pilot"]==pid};assert s["status"]=="COMPLETE"
src=Image.open(X/"artifacts/figures"/(pid+"_paired.png")).convert("RGB")
im=Image.new("RGB",(1120,834),"#eef3f8");d=ImageDraw.Draw(im)
fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf";boldpath="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f=ImageFont.truetype(fontpath,14);small=ImageFont.truetype(fontpath,12);b=ImageFont.truetype(boldpath,19);title=ImageFont.truetype(boldpath,25)
d.text((18,12),"Same prompt and seed: two kites + one balloon",font=title,fill="#17324b")
d.text((18,47),"Actual middle frames · controlled arms share the BAM scene · detector score is not semantic accuracy",font=f,fill="#496278")
panels=[(0,"BAM-4D RGB proxy",None),(3,"Pure H3 (33.1B)","h3_pure"),(4,"H3 + BAM (keep=5)","h3_bam"),(5,"H3 + Self-Style-Ref","h3_style"),(6,"Fun-Control (1.565B)","fun_depth"),(7,"VACE depth (2.154B)","vace_depth"),(8,"VACE + style","vace_style"),(9,"SDEdit (1.419B)","sdedit"),(10,"EdenLive (5.012B)","edenlive")]
for i,(idx,label,key) in enumerate(panels):
    x=12+(i%3)*369;y=76+(i//3)*249
    d.rounded_rectangle((x,y,x+358,y+240),radius=8,fill="white",outline="#ccd8e4")
    d.text((x+11,y+7),label,font=b,fill="#17324b")
    tag="Geometry only · two plane-like shapes" if key is None else f"Objective {r[key]['original_score']:.2f} · VLM {r[key]['vlm_score']:.2f}"
    d.text((x+11,y+32),tag,font=small,fill="#42627b")
    fr=src.crop((575,104+idx*207,895,284+idx*207));im.paste(fr,(x+19,y+51))
out=X/"artifacts/figures/p7_kite_demo.png";im.save(out);print(out)
