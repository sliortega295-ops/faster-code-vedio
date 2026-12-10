"""CPU-only new RGB render; assert exact original ID raster before/after every frame."""
from common import *
import argparse,base64,threading,secrets,io,concurrent.futures as cf
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageFont
import numpy as np
SMOKE=("tc_spatial_0103","tc_motion_0007","tc_count_0190","phy_008")
HTML=b'<html><head><meta charset="utf-8"></head><body style="margin:0"><canvas></canvas><script type="module" src="/rgb_view.js"></script></body></html>'
class Server:
    def __init__(self):
        self.token=secrets.token_urlsafe(24);ctx=self
        files={"/":(HTML,"text/html"),"/rgb_view.js":((X/"scripts/rgb_view.js").read_bytes(),"text/javascript"),"/frozen_bam4d.js":((X/"scripts/frozen_bam4d.js").read_bytes(),"text/javascript"),"/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
        class H(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                if self.headers.get("X-Render-Token")!=ctx.token or self.path not in files:self.send_error(403);return
                data,typ=files[self.path];self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        self.s=ThreadingHTTPServer(("127.0.0.1",0),H);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
    def close(self):self.s.shutdown();self.s.server_close();self.th.join()
def extract(v,ids=(0,62,123)):
    assert sha(v["path"])==v["sha256"]
    vf="select="+ "+".join(f"eq(n\\,{i})" for i in ids)
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-threads","1","-filter_threads","1","-i",v["path"],"-an","-vf",vf,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=90)
    return np.frombuffer(raw,dtype=np.uint8).reshape(len(ids),HEIGHT,WIDTH,3).copy()
def appearance(fr):
    f=fr.astype(np.int16);target=np.array([200,168,120],dtype=np.int16)
    beige=(np.max(np.abs(f-target),axis=-1)<=18).mean(axis=(1,2))
    top=f[:,:70].mean(axis=(1,2));bottom=f[:,-70:].mean(axis=(1,2))
    sat=(f.max(axis=-1)-f.min(axis=-1)).mean(axis=(1,2))
    return {"tan_card_fraction":beige.tolist(),"mean_tan_card_fraction":float(beige.mean()),"top_bottom_rgb_l2":np.linalg.norm(top-bottom,axis=1).tolist(),"mean_channel_chroma":sat.tolist()}
def one(row):
    pid=row["pilot"];folder=X/"artifacts/proxy_v32"/pid;folder.mkdir(parents=True,exist_ok=True);rp=X/"reports/proxy_receipts"/(pid+".json")
    if rp.exists():
        r=read(rp)
        if r["status"]=="PASS":
            assert sha(r["proxy"]["path"])==r["proxy"]["sha256"] and r["source_ir_sha256"]==row["ir"]["sha256"];return r
    t=time.perf_counter();s=None;b=None;pr=None;rec={"pilot":pid,"status":"FAIL","source_ir_sha256":row["ir"]["sha256"],"source_proxy_sha256":row["old_proxy"]["sha256"],"new_coding_calls":0,"started_at":now()}
    try:
        assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" and sha(row["ir"]["path"])==row["ir"]["sha256"]
        s=Server();qa=[]
        with sync_playwright() as pw:
            b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
            page=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-Render-Token":s.token})
            page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(s.origin+"/") else r.abort())
            errs=[];page.on("pageerror",lambda e:errs.append(str(e)));page.goto(s.origin+"/",wait_until="load",timeout=120000);page.wait_for_function("()=>!!window.V32",timeout=120000)
            q=page.evaluate("ir=>window.V32.init(ir)",read(row["ir"]["path"]));rec["geometry"]=q
            check=page.evaluate("a=>window.V32.frames(a)",[0,123,0]);assert check[0]["png"]==check[2]["png"],"nonstateless RGB seek"
            tmp=folder/"proxy.partial.mp4";render_t=time.perf_counter()
            pr=subprocess.Popen([str(D/"tools/bin/ffmpeg"),"-v","error","-y","-f","image2pipe","-vcodec","png","-framerate","24","-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2","-crf","19",str(tmp)],stdin=subprocess.PIPE)
            for st in range(0,FRAMES,6):
                ids=list(range(st,min(st+6,FRAMES)))
                vals=page.evaluate("a=>window.V32.frames(a)",ids)
                for d in vals:
                    qa.append(d["qa"]);pr.stdin.write(base64.b64decode(d["png"],validate=True))
            pr.stdin.close();assert pr.wait()==0;rec["render_seconds"]=time.perf_counter()-render_t
            assert not errs,errs;assert len(qa)==124 and all(a["pose_equal"] and a["id_mask_equal"] for a in qa)
            b.close();b=None
        from cvm import check_video
        check_video(tmp);dest=folder/"proxy.mp4";tmp.replace(dest);v=probe(dest)
        assert (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(960,544,124,24,0)
        old=extract(row["old_proxy"]);new=extract(v);rec.update(status="PASS",proxy=v,qa={"all_124_pose_equal":True,"all_124_id_mask_equal":True,"deterministic_seek":True,"frames":qa},appearance={"old":appearance(old),"new":appearance(new)})
        assert rec["appearance"]["new"]["mean_tan_card_fraction"]<.15,"tan background was not removed"
        # Actual encoded frames, no hand retouching or new geometry.
        sheet=Image.new("RGB",(960,390),"#f4f7fb");d=ImageDraw.Draw(sheet);d.text((5,4),pid+"  v3.1 top / RGB v3.2 bottom",fill="#22334a")
        for yy,vv in ((20,old),(205,new)):
            for i,im in enumerate(vv):sheet.paste(Image.fromarray(im).resize((320,181),Image.Resampling.LANCZOS),(i*320,yy))
        sheet.save(folder/"comparison.png");rec["comparison"]={"path":str(folder/"comparison.png"),"sha256":sha(folder/"comparison.png")}
    except BaseException as e:rec.update(status="FAIL",error=err(e));print(err(e)["traceback"],flush=True)
    finally:
        if pr and pr.poll() is None:pr.terminate();pr.wait()
        if b:b.close()
        if s:s.close()
        rec["wall_seconds"]=time.perf_counter()-t;rec["finished_at"]=now();write(rp,rec)
    print(now(),pid,rec["status"],rec.get("appearance",{}).get("new",{}).get("mean_tan_card_fraction"),flush=True)
    return rec
def main():
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["smoke","all"],required=True);p.add_argument("--workers",type=int,default=4);a=p.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    rows=read(X/"configs/scene_manifest.json")["rows"]
    if a.mode=="smoke":rows=[r for pid in SMOKE for r in rows if r["pilot"]==pid]
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:rs=list(pool.map(one,rows))
    success=all(r["status"]=="PASS" for r in rs);out={"status":"PASS" if success else "FAIL","at":now(),"mode":a.mode,"passed":sum(r["status"]=="PASS" for r in rs),"planned":len(rs),"rows":rs}
    write(X/"reports"/("proxy_smoke.json" if a.mode=="smoke" else "proxy_render_all.json"),out)
    assert success
if __name__=="__main__":main()
