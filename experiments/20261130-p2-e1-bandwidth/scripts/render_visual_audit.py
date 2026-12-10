from common import *
from PIL import Image,ImageDraw
import numpy as np,statistics,math,io
inds=[0,31,62,92,123]
inputs=read(X/"configs/case_inputs.json")
def read_sample(path,w,h):
    select="select="+ "+".join(f"eq(n\\,{i})" for i in inds)
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(path),"-an","-vf",select,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    assert len(raw)==w*h*3*len(inds),(path,len(raw),w,h)
    return np.frombuffer(raw,dtype=np.uint8).reshape(len(inds),h,w,3)
def main():
    out=X/"artifacts/render_qa";out.mkdir(parents=True,exist_ok=True);result=[]
    for case,c in inputs.items():
        base=X/"artifacts/proxies/A"/case
        if not all((p:=base/f"L{i}/render.json").exists() and read(p)["status"]=="PASS" for i in range(4)):continue
        ov=c["official_proxy"];rv=read(base/"L0/render.json")["video"]
        raw=read_sample(Path(ov["path"]),ov["width"],ov["height"]);rr=read_sample(Path(rv["path"]),rv["width"],rv["height"])
        if raw.shape[1]!=rr.shape[1]:
            assert raw.shape[2]==rr.shape[2] and abs(raw.shape[1]-rr.shape[1])==4
            rr=rr[:,2:-2,:,:];adapt="L0 rerender crop 2+2 for source-vs-rerender image metric only"
        else:adapt="none"
        assert raw.shape==rr.shape
        diff=(raw.astype(np.float32)-rr.astype(np.float32))/255.
        mae=np.abs(diff).mean(axis=(1,2,3));mse=(diff**2).mean(axis=(1,2,3));psnr=[float(-10*math.log10(m)) if m else None for m in mse]
        sheet=Image.new("RGB",(1600,5*200+30),"white");d=ImageDraw.Draw(sheet)
        d.text((8,8),case+" | official canonical, fresh L0, L1, L2, L3 (5 progress points)",fill="black")
        for j,i in enumerate(inds):
            im=Image.fromarray(raw[j]);im.thumbnail((320,180));sheet.paste(im,(j*320,30));d.text((j*320+4,210),f"official f{i}",fill="black")
        for level in range(4):
            im=Image.open(base/f"L{level}/preview.png").convert("RGB");assert im.size==(1600,200);sheet.paste(im,(0,230+level*200))
        p=out/(case+".png");sheet.save(p,optimize=True)
        result.append({"case":case,"official_sha256":ov["sha256"],"fresh_l0_sha256":rv["sha256"],"sample_frames":inds,
                       "alignment":adapt,"rgb_mae_0_1":mae.tolist(),"rgb_psnr_db":psnr,
                       "mean_rgb_mae_0_1":float(mae.mean()),"mean_psnr_db":statistics.mean(x for x in psnr if x is not None) if any(x is not None for x in psnr) else None,
                       "preview":str(p),"note":"diagnostic only; original official proxy is still used for L0 model input and every Structure evaluation; pixel-level L0 equality is not assumed"})
        print(case,"L0 sample vs original",float(mae.mean()),"preview",p,flush=True)
    write(X/"reports/render_visual_audit.json",{"at":now(),"status":"PASS" if len(result)==4 else "PARTIAL","case_count":len(result),"cases":result})
if __name__=="__main__":main()
