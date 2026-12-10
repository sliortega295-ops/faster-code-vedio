"""Render actual geometry's metric depth and official control-map conventions."""
from common import *
from bam_runner import INDEX
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import numpy as np,io,base64,secrets,threading,concurrent.futures as cf
W7,H7,N7,F7=832,480,81,16
class DepthServer:
    def __init__(self):
        self.token=secrets.token_urlsafe(24);ctx=self
        files={"/":(INDEX,"text/html"),"/bam4d.js":((X/"scripts/bam4d.js").read_bytes()+b"\n"+(X/"scripts/depth_extension.js").read_bytes(),"text/javascript"),"/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                if self.headers.get("X-BAM-Token")!=ctx.token or self.path not in files:self.send_error(403);return
                data,typ=files[self.path];self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
        self.s=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
    def close(self):self.s.shutdown();self.s.server_close();self.th.join()
def metric(z):
    a=np.asarray(Image.open(io.BytesIO(base64.b64decode(z["png"]))).convert("RGBA"),dtype=np.uint32)
    q=(a[...,0]<<16)|(a[...,1]<<8)|a[...,2]
    hit=q>0
    dep=q.astype(np.float32)*(float(z["far"])/16777214.)
    return dep,hit
def control(dep,hit,kind):
    assert np.isfinite(dep).all() and hit.any()
    vals=dep[hit]
    if kind=="fun":
        lo,hi=np.percentile(vals,[2,85])
        if hi-lo<1e-5:lo,hi=vals.min(),vals.max()
        raw=(hi-dep)/max(float(hi-lo),1e-5)
    elif kind=="vace":
        z=1/np.maximum(dep,1e-6);v=z[hit];lo,hi=float(v.min()),float(v.max());raw=(z-lo)/max(hi-lo,1e-8)
    else:raise ValueError(kind)
    if hi-lo<1e-8:raw=np.ones_like(dep)
    a=np.where(hit,np.clip(raw,0,1)*255,0).astype(np.uint8)
    return np.repeat(a[...,None],3,axis=2),{"near_field":float(vals.min()),"far_field":float(vals.max()),"foreground_fraction":float(hit.mean()),"lo":float(lo),"hi":float(hi),"gray_std":float(a.std())}
def open_page(pw,server,ir):
    b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
    page=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-BAM-Token":server.token})
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(server.origin+"/") else r.abort())
    page.goto(server.origin+"/",wait_until="load",timeout=120000);page.wait_for_function("()=>!!window.P7Depth",timeout=120000)
    c=page.evaluate("i=>window.BAM.compile(i)",ir);assert c["ok"],c
    page.evaluate("window.P7Depth.init()");return b,page,c
def calibration():
    # Known view-space near/far geometry, no floor, same projection for both boxes.
    ir={"version":"bam4d-2","duration_sec":124/24,"environment":{"ground":False,"background":"gray"},
        "objects":[{"id":"near","label":"near cube","type":"box","size":[1,1,1],"pos":[-1,2,2],"role":"hero","color_id":"red","support":"free"},{"id":"far","label":"far cube","type":"box","size":[1,1,1],"pos":[1,2,-2],"role":"hero","color_id":"blue","support":"free"}],
        "camera":{"mode":"orthographic","pos":[0,2,10],"target":[0,2,0],"span":4},
        "events":[{"id":"visible","type":"hold","subjects":["near","far"],"start_sec":0,"end_sec":124/24}]}
    server=DepthServer();folder=X/"artifacts/depth_calibration";folder.mkdir(parents=True,exist_ok=True)
    try:
        with sync_playwright() as pw:
            b,p,c=open_page(pw,server,ir)
            zz=p.evaluate("window.P7Depth.frame(0,832,480)")
            dep,hit=metric(zz);left=hit[:,:W7//2];right=hit[:,W7//2:]
            nl=float(np.median(dep[:,:W7//2][left]));nr=float(np.median(dep[:,W7//2:][right]))
            assert abs(nl-7.5)<.01 and abs(nr-11.5)<.01,(nl,nr)
            stats={}
            for kind in ("fun","vace"):
                a,st=control(dep,hit,kind);l=float(np.median(a[:,:W7//2,0][left]));r=float(np.median(a[:,W7//2:,0][right]))
                assert l>r+80,(kind,l,r)
                Image.fromarray(a).save(folder/(kind+".png"));stats[kind]={"near_brightness":l,"far_brightness":r,**st}
            b.close()
        r={"status":"PASS","at":now(),"known_depths":{"near":7.5,"far":11.5},"measured_depths":{"near":nl,"far":nr},"maps":stats,"gpu_visible":"","runtime":"SwiftShader CPU metric view-Z RGB24"}
    finally:server.close()
    write(X/"reports/depth_polarity.json",r);return r
def encode(folder,kind):
    p=folder/(kind+".partial.mp4")
    cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W7}x{H7}","-r",str(F7),"-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","0","-pix_fmt","yuv420p","-threads","2",str(p)]
    return subprocess.Popen(cmd,stdin=subprocess.PIPE),p
def render(row):
    pid=row["id"];d=X/"artifacts/depth"/pid;d.mkdir(parents=True,exist_ok=True);receipt=d/"depth_receipt.json"
    if receipt.exists() and read(receipt)["status"]=="PASS":return read(receipt)
    t=time.perf_counter();r={"status":"FAIL","pilot":pid,"ir_sha256":row["ir"]["sha256"],"gpu_visible":"","frames":N7,"fps":F7,"size":[W7,H7],"method":"actual camera-space scene rasterization, no vision depth estimator"}
    server=None;procs={};stats={"fun":[],"vace":[]};previews={}
    try:
        assert sha(row["ir"]["path"])==row["ir"]["sha256"];ir=read(row["ir"]["path"]);server=DepthServer()
        for k in ("fun","vace"):procs[k]=encode(d,k)
        with sync_playwright() as pw:
            b,p,c=open_page(pw,server,ir)
            for i in range(N7):
                sec=(123/24)*i/(N7-1)
                z=p.evaluate("t=>window.P7Depth.frame(t,832,480)",sec)
                dep,hit=metric(z)
                for k in stats:
                    a,st=control(dep,hit,k);stats[k].append(st);procs[k][0].stdin.write(a.tobytes())
                    if i in (0,40,80):previews[(k,i)]=Image.fromarray(a)
            b.close()
        maps={}
        for k,(proc,pth) in procs.items():
            proc.stdin.close();assert proc.wait()==0
            dest=d/(k+"_depth.mp4");pth.replace(dest);v=probe(dest)
            assert (v["width"],v["height"],v["frames"],v["fps"])==(W7,H7,N7,float(F7))
            assert min(x["foreground_fraction"] for x in stats[k])>0 and max(x["gray_std"] for x in stats[k])>8
            maps[k]=v
        im=Image.new("RGB",(998,410),"white");draw=ImageDraw.Draw(im)
        for j,k in enumerate(("fun","vace")):
            draw.text((6,7+j*205),k+" / near white",fill="black")
            for i,f in enumerate((0,40,80)):
                a=previews[k,f];a.thumbnail((320,180));im.paste(a,(i*332+5,j*205+23))
        im.save(d/"depth_preview.png")
        r.update(status="PASS",maps=maps,statistics=stats,preview={"path":str(d/"depth_preview.png"),"sha256":sha(d/"depth_preview.png")})
    except Exception as e:r["error"]=err(e)
    finally:
        if server:server.close()
        for p,q in procs.values():
            if p.poll() is None:p.terminate();p.wait()
        r.update(wall_seconds=time.perf_counter()-t,finished_at=now());write(receipt,r)
        print(pid,r["status"],r.get("error",{}).get("message",""),flush=True)
    return r
if __name__=="__main__":
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";m=read(X/"configs/p7_manifest.json");calibration()
    with cf.ThreadPoolExecutor(max_workers=3) as e:rows=list(e.map(render,m["rows"]))
    write(X/"reports/depth_done.json",{"status":"PASS" if all(r["status"]=="PASS" for r in rows) else "FAIL","at":now(),"rows":rows})
    raise SystemExit(not all(r["status"]=="PASS" for r in rows))
