"""Exact frozen v3.1 GL runtime, CPU SwiftShader; 8 independent fresh frames."""
from common import *
from p6_runner import V3Server
from bam_runner import render_frames
from playwright.sync_api import sync_playwright
from PIL import Image
import io,argparse
INDICES=[0,18,35,53,70,88,105,123]
def render(ir_path,out):
    ir_path=Path(ir_path);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    t=time.monotonic();server=V3Server();errors=[]
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
            try:
                p=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-BAM-Token":server.token})
                p.on("pageerror",lambda e:errors.append(str(e)))
                p.route("**/*",lambda z:z.continue_() if z.request.url.startswith(server.origin+"/") else z.abort())
                p.goto(server.origin+"/",wait_until="load",timeout=120000);p.wait_for_function("()=>!!window.BAM3",timeout=120000)
                z=p.evaluate("i=>window.BAM.compile(i)",read(ir_path));assert z["ok"],z
                renderer=p.evaluate("""()=>{let canvas=document.createElement('canvas');let gl=canvas.getContext('webgl2');let x=gl.getExtension('WEBGL_debug_renderer_info');return x?gl.getParameter(x.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)}""")
                assert "swiftshader" in renderer.lower(),renderer
                raw=render_frames(p,INDICES)
                assert not errors,errors
                frames=[]
                for i,bytes_ in zip(INDICES,raw):
                    f=out/f"f{i:03d}.jpg";im=Image.open(io.BytesIO(bytes_)).convert("RGB");assert im.size==(WIDTH,HEIGHT);im.save(f,quality=88)
                    frames.append({"frame":i,"path":str(f),"sha256":sha(f),"png_sha256":hashlib.sha256(bytes_).hexdigest()})
            finally:b.close()
    finally:server.close()
    r={"status":"PASS","fitted_ir_sha256":sha(ir_path),"renderer":renderer,"frames":frames,"wall_seconds":time.monotonic()-t,"at":now()};write(out/"render.json",r);return r
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--ir",required=True);a.add_argument("--out",required=True);z=a.parse_args();assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";render(z.ir,z.out)
