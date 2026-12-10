"""Actual extracted-frame panels; all labels derived from frozen receipts."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
A=Path(__file__).resolve().parents[1];OUT=A/"artifacts/figures"
CASES=json.load(open(A/"artifacts/evidence/four_cases.json"))["cases"]
NAMES={"pure":"Pure H3","v2_qwen":"BAM v2 Qwen","v3":"BAM v3.1 B4","v3_style":"v3.1 + mosaic","v32_final":"v3.2 + mosaic","cvm_qwen_medium":"CVM Qwen + mosaic"}
ORDER=tuple(NAMES)
C=["#007FB4","#EE733B","#25A976","#8845B5","#D19B12"]
def font(n,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",n)
def fmt(x):return f"{x:.3f}" if isinstance(x,(int,float)) and not isinstance(x,bool) else "NA"
def frame(a,k,i):
    q=a[k+"_frames"];p=A/q["frame_prefix"]/f"f{i:03d}.png";assert p.exists(),p
    return Image.open(p).convert("RGB")
def paste(im,src,xy,wh):
    im.paste(src.resize(wh,Image.Resampling.LANCZOS),xy)
def write_sheet(c):
    ms=[m for m in ORDER if m in c["methods"]];inds=[0,31,62,92,123]
    w,h=302,171;left=260;header=110;step=h+12
    # For a missing arm reserve one explicit row, no fake images.
    items=[]
    for m in ms:
        a=c["methods"][m]
        if m!="pure":
            items.append((m,"draft" if a.get("draft_frames") else "proxy",True))
        items.append((m,"video" if m=="pure" or a.get("video_frames") else "missing",m=="pure"))
    im=Image.new("RGB",(left+5*w+12,header+len(items)*step+15),"#f3f6fa");d=ImageDraw.Draw(im)
    d.text((13,9),c["pilot"]+" | frozen proxy and H3 frames",font=font(25,True),fill="#172a42")
    d.text((13,44),c["prompt"].strip(),font=font(19),fill="#33445a")
    for i,n in enumerate(inds):d.text((left+i*w+5,82),f"{n/24:.2f}s  f{n}",font=font(16,True),fill="#40556f")
    for j,(m,k,first) in enumerate(items):
        a=c["methods"][m];r=a["row"];y=header+j*step
        d.rectangle((8,y-1,im.width-8,y+h+2),fill="white")
        d.text((16,y+9),NAMES[m],font=font(17,True),fill="#172a42")
        if k=="draft":
            d.text((16,y+37),"Unaccepted draft",font=font(16,True),fill="#af3f3f")
            d.text((16,y+63),"Not delivered",font=font(14),fill="#af3f3f")
        elif k=="proxy":d.text((16,y+37),"RGB proxy",font=font(16),fill="#40556f")
        else:
            d.text((16,y+37),"Final H3" if k=="video" else "Not delivered",font=font(16),fill="#40556f" if k=="video" else "#af3f3f")
            for l,(name,key) in enumerate((("Task","original_score"),("Cal","calibrated_score"),("VLM","vlm_score"),("App","style_score"))):d.text((16,y+64+20*l),name+" "+fmt(r.get(key)),font=font(15),fill="#40556f")
        if k+"_frames" in a:
            for i,n in enumerate(inds):paste(im,frame(a,k,n),(left+i*w,y),(w-6,h))
        else:d.text((left+15,y+62),"No accepted proxy / no H3 video (original coding result retained).",font=font(23),fill="#af3f3f")
    p=OUT/(c["pilot"]+"_proxy_final_comparison.png");im.save(p,optimize=True)
    return p
def labeled_boxes(src,boxes,source_wh=None):
    im=src.copy();d=ImageDraw.Draw(im);W,H=im.size
    sw,sh=source_wh or (W,H)
    for i,(label,bb) in enumerate(boxes.items()):
        color=C[i%len(C)]
        for j,q in enumerate(bb):
            b=q["box"];x0,y0,x1,y1=[b[0]*W/sw,b[1]*H/sh,b[2]*W/sw,b[3]*H/sh]
            d.rectangle((x0,y0,x1,y1),outline=color,width=3)
            st=f"{label} {j+1} {q['confidence']:.2f}"
            tx,ty=x0,max(0,y0-24-i*18)
            bbx=d.textbbox((tx,ty),st,font=font(16));d.rectangle(bbx,fill=color)
            d.text((tx,ty),st,font=font(16),fill="white")
    return im
def detection_sheet(c,m,k="objective",indices=None):
    a=c["methods"][m];r=a["metrics"][k]["receipt"]["result"];fs=r["frames"];samples=r["sample_indices"]
    if indices is None:indices=list(range(len(fs)))
    cols=4 if len(indices)>8 else min(len(indices),3);w,h=365,207;header=102;rowh=h+33
    im=Image.new("RGB",(cols*(w+9)+12,header+math.ceil(len(indices)/cols)*rowh+8),"#f3f6fa");d=ImageDraw.Draw(im)
    d.text((12,10),c["pilot"]+" | "+NAMES[m]+" | "+k,font=font(23,True),fill="#182d46")
    d.text((12,44),"Frozen detections only; boxes are not additional model predictions.",font=font(16),fill="#42566e")
    d.text((12,70),f"Task {fmt(r['score'])}; {len(fs)} samples",font=font(17,True),fill="#42566e")
    for z,i in enumerate(indices):
        f=fs[i];n=samples[i];x=10+(z%cols)*(w+9);y=header+(z//cols)*rowh
        im.paste(labeled_boxes(frame(a,"video",n),f["boxes"],(r["shape"][2],r["shape"][1])).resize((w,h),Image.Resampling.LANCZOS),(x,y))
        txt="f"+str(n)+"  "+(" / ".join(f"{l}: {v}" for l,v in f["actual"].items()) if "actual" in f else "pair score "+fmt(f["score"]))
        d.text((x+2,y+h+4),txt,font=font(15,True),fill="#22364e")
    p=OUT/(c["pilot"]+"_"+m+"_"+k+"_boxes.png");im.save(p,optimize=True);return p
def main():
    for c in CASES:
        print(write_sheet(c))
        if c["pilot"]=="tc_spatial_0032":
            for m in ("v3","v32_final","cvm_qwen_medium"):
                print(detection_sheet(c,m,indices=[0,4,8,12,15]))
        if c["pilot"]=="tc_count_0109":
            for m in ("v3_style","v32_final"):
                print(detection_sheet(c,m))
                if m=="v3_style":print(detection_sheet(c,m,"objective_calibrated",indices=[7,8]))
        if c["pilot"]=="tc_count_0170":
            for m in ("v2_qwen","v3","v32_final","cvm_qwen_medium"):
                print(detection_sheet(c,m,indices=[0,4,8,12,15]))
if __name__=="__main__":main()
