from common import *
from p2_jobs import specs,current
from PIL import Image,ImageDraw
import numpy as np
out=X/"artifacts/objective/visual_qa";out.mkdir(parents=True,exist_ok=True)
def select_frames(path,w,h,indices):
    # Sample exact native indices, not time approximations; downscale only the visual QA panels.
    indices=sorted(set(indices));sel="select="+ "+".join(f"eq(n\\,{v})" for v in indices)
    data=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(path),"-an","-vf",sel,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    assert len(data)==w*h*3*len(indices),(path,len(data))
    return {i:Image.fromarray(a.copy()) for i,a in zip(indices,np.frombuffer(data,dtype=np.uint8).reshape(len(indices),h,w,3))}
def rows_for(case):
    kind=case.split("_")[0];binfolder=X/"artifacts/proxies/B"/case
    proxy=read(binfolder/"render.json")["video"]
    obj=X/"artifacts/objective/source"/case
    yield "Source proxy",proxy,read(obj/"frames.json")
    for model in ("h3","edenlive"):
        j=next(r for r in specs() if r["case"]==case and r["type"]==model and r["experiment"]=="B_"+kind)
        r=current(j)
        p=X/"artifacts/objective"/j["id"]/"frames.json"
        if r["status"]=="PASS" and p.exists():
            yield "H3 20-step" if model=="h3" else "EdenLive 5B",r["worker"]["video"],read(p)
def main():
    records=[]
    for c in read(X/"configs/synthetic_cases.json"):
        case=c["case"];sp=case.startswith("spatial");times=[20,40,60,80,100] if sp else [58,60,61,63,67,75,77]
        available=list(rows_for(case))
        pw,ph=250,172;left=115;top=33
        sheet=Image.new("RGB",(left+pw*len(times),top+ph*len(available)),"white");dr=ImageDraw.Draw(sheet)
        dr.text((10,10),case+" | expected center = white ring; detected center = green/orange dot | exact source-index aligned stills",fill="black")
        for k,(name,v,frows) in enumerate(available):
            nearest=[min(frows,key=lambda r:abs(r["source_frame"]-t)) for t in times]
            selected=select_frames(v["path"],v["width"],v["height"],[r["output_frame"] for r in nearest])
            dr.text((4,top+k*ph+10),name,fill="black")
            for n,r in enumerate(nearest):
                im=selected[r["output_frame"]].copy();im.thumbnail((pw-6,136))
                sx=im.width/v["width"];sy=im.height/v["height"];d=ImageDraw.Draw(im)
                x,y=r["expected_center"];cx=x*sx;cy=y*sy
                d.ellipse((cx-3,cy-3,cx+3,cy+3),outline="white",width=1)
                for color,comp in r["components"].items():
                    if comp is not None:
                        xx=comp["center_x"]*sx;yy=comp["center_y"]*sy
                        d.ellipse((xx-2,yy-2,xx+2,yy+2),fill="#14ff31" if comp["matches_position"] else "#ff9b26")
                xpos=left+n*pw;yp=top+k*ph
                sheet.paste(im,(xpos+(pw-im.width)//2,yp))
                dr.text((xpos+2,yp+137),f"source f{r['source_frame']} / out f{r['output_frame']}",fill="black")
                dr.text((xpos+2,yp+151),f"GT {r['expected_color']} | matched {r['target_position_matched']} | event {r['cyan_position_matched']}",fill="black")
        p=out/(case+".png");sheet.save(p,optimize=True);records.append({"case":case,"rows":len(available),"source_frames_requested":times,"path":str(p),"sha256":sha(p)})
    write(X/"reports/synthetic_visual_qa.json",{"at":now(),"status":"PASS" if len(records)==9 and all(r["rows"]==3 for r in records) else "PARTIAL","cases":records,"note":"Diagnostic overlay only; metric was computed on unmodified videos before these QA stills."})
if __name__=="__main__":main()
