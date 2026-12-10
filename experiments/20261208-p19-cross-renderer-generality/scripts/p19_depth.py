"""Actual geometric depth for both frozen CVM JS and v4.2 lowered IR.
The original P7 metric decoder, percentile mapping and lossless encoding
are imported byte-for-byte. The instrumented Three.js exists only in a local
authenticated server response; all original files remain read-only.
"""
from common import *
from p19_contract import verify
from render_depth import metric,control,encode,calibration,W7,H7,N7,F7
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import concurrent.futures as cf
import base64,io,mimetypes,numpy as np,secrets,threading
from urllib.parse import urlsplit
HOOK=(X/"scripts/p19_depth_hook.js").read_bytes()
INJECT=b"this.render = function ( scene, camera ) {"
PROBE=(0,31,62,93,123)
def instrument(vendor):
 assert vendor.count(INJECT)==1
 return vendor.replace(INJECT,INJECT+b"\n if(globalThis.__P19DepthEnabled && !globalThis.__P19InsideDepth) globalThis.__P19CaptureDepth(this,scene,camera);\n",1)+b"\n"+HOOK
class Server:
 def __init__(self,files):
  ctx=self;self.token=secrets.token_urlsafe(24)
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*a):pass
   def do_GET(self):
    k=urlsplit(self.path).path
    if self.headers.get("X-Depth-Token")!=ctx.token or k not in files:self.send_error(403);return
    body=files[k];typ="text/javascript" if k.endswith((".js",".mjs")) else "text/html" if k=="/" else mimetypes.guess_type(k)[0] or "text/plain"
    self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
  self.s=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
 def close(self):self.s.shutdown();self.s.server_close();self.th.join()
def open_page(pw,files,arm,ir=None):
 s=Server(files)
 try:
  b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
  p=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-Depth-Token":s.token})
  errors=[];p.on("pageerror",lambda e:errors.append(str(e)));p.route("**/*",lambda r:r.continue_() if r.request.url.startswith(s.origin+"/") else r.abort())
  p.goto(s.origin+("/case/index.html" if arm=="cvm" else "/"),wait_until="networkidle",timeout=120000)
  if arm=="cvm":
   p.wait_for_function("()=>typeof window.reconstruction?.seek==='function' && typeof window.reconstruction?.pause==='function'",timeout=120000);p.evaluate("window.reconstruction.pause()")
  elif arm=="bam":
   p.wait_for_function("()=>!!window.BAM4",timeout=120000)
   v=p.evaluate("i=>window.BAM.compile(i)",ir);assert v["ok"],v
   p.evaluate("window.BAM4.initEvents()")
  else:p.wait_for_function("()=>!!window.__P19Synthetic",timeout=120000)
  assert not errors,errors
  return s,b,p,errors
 except Exception:s.close();raise
def raw(png):return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"),dtype=np.uint8).copy()
def take(p,arm,index,depth=False,rgb=False):
 # Capture exact render state during the real RGB call, not a guessed scene
 # or a visual depth estimator. P7 sampled continuous endpoint-aligned time.
 p.evaluate("b=>{window.__P19DepthEnabled=b;window.__P19DepthLast=null;window.__P19DepthCount=0;}",depth)
 if arm=="bam":
  z=p.evaluate("f=>window.BAM4.frames([f])[0]",index);rgb0=raw(base64.b64decode(z)) if rgb else None
 elif arm=="cvm":
  p.evaluate("async t=>{await window.reconstruction.seek(t);}",index/24)
  rgb0=raw(p.locator("canvas").screenshot(timeout=30000)) if rgb else None
 else:
  p.evaluate("()=>window.__P19Synthetic()");rgb0=None
 if depth:
  z=p.evaluate("()=>{const p=window.__P19DepthLast;window.__P19DepthEnabled=false;return {depth:p,count:window.__P19DepthCount};}")
  assert z["count"]>=1 and z["depth"],(arm,index,z["count"])
  return z["depth"],rgb0,z["count"]
 return None,rgb0,0
def files_for(c,arm):
 f=c["coding"][arm]
 if arm=="bam":
  files={"/":b'<!doctype html><html><body style="margin:0"><canvas></canvas><script type="module" src="/runtime.js"></script></body></html>',"/runtime.js":(X/"scripts/bam4d_v42_runtime.js").read_bytes(),"/three.module.js":(X/"artifacts/vendor/three.module.js").read_bytes()}
  ir=read(f["fitted_ir"]["path"]);assert sha(f["fitted_ir"]["path"])==f["fitted_ir"]["sha256"];vn="/three.module.js"
 else:
  w=Path(f["workspace"]);files={}
  for n,h in f["scene_files"].items():p=w/n;assert sha(p)==h;files["/"+n]=p.read_bytes()
  vn="/vendor/three.module.js";ir=None
 orig=files[vn];files[vn]=instrument(orig)
 return files,ir,hashlib.sha256(orig).hexdigest(),hashlib.sha256(files[vn]).hexdigest()
def synthetic():
 # Original P7 calibration and direct injection calibration. Two unit cubes
 # at exact known view-space front depths 7.5 and 11.5.
 old=calibration();assert old["status"]=="PASS"
 vendor=(X/"artifacts/vendor/three.module.js").read_bytes()
 js=b'''import * as T from "/three.module.js";
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(960,544);document.body.appendChild(r.domElement);
const s=new T.Scene();s.background=new T.Color(0x888888);const c=new T.OrthographicCamera(-2*960/544,2*960/544,2,-2,.01,4000);c.position.set(0,2,10);c.lookAt(0,2,0);
for(const [x,z,color] of [[-1,2,0xff0000],[1,-2,0x0000ff]]){const q=new T.Mesh(new T.BoxGeometry(1,1,1),new T.MeshBasicMaterial({color}));q.position.set(x,2,z);s.add(q);}
window.__P19Synthetic=()=>r.render(s,c);window.__P19Synthetic();'''
 files={"/":b'<html><body style="margin:0"><script type="module" src="/scene.js"></script></body></html>',"/scene.js":js,"/three.module.js":instrument(vendor)}
 with sync_playwright() as pw:
  s,b,p,es=open_page(pw,files,"synthetic")
  try:z,_,n=take(p,"synthetic",0,depth=True);dep,hit=metric(z);arr,st=control(dep,hit,"fun")
  finally:b.close();s.close()
 l=hit[:,:W7//2];r=hit[:,W7//2:];d1=float(np.median(dep[:,:W7//2][l]));d2=float(np.median(dep[:,W7//2:][r]));a1=float(np.median(arr[:,:W7//2,0][l]));a2=float(np.median(arr[:,W7//2:,0][r]))
 assert abs(d1-7.5)<.01 and abs(d2-11.5)<.01 and a1>a2+80,(d1,d2,a1,a2)
 p=X/"artifacts/figures/depth_polarity_p19.png";Image.fromarray(arr).save(p)
 write(X/"reports/p19_depth_polarity.json",{"status":"PASS","at":now(),"old_p7_calibration":old,"hook_known_depths":[7.5,11.5],"hook_measured_depths":[d1,d2],"hook_near_far_brightness":[a1,a2],"exact_p7_control":True,"gpu_visible":"","calibration_image":{"path":str(p),"sha256":sha(p)}})
 print("P19 DEPTH POLARITY PASS",d1,d2,a1,a2,flush=True)
def render(item):
 c,arm=item;pid=c["id"];code=c["coding"][arm];d=X/"artifacts/depth"/arm/pid;d.mkdir(parents=True,exist_ok=True);rp=d/"receipt.json"
 if load(rp).get("status")=="PASS":
  z=read(rp);assert sha(z["depth"]["path"])==z["depth"]["sha256"] and z["frozen_proxy_sha256"]==code["proxy"]["sha256"];return z
 t=time.perf_counter();r={"status":"FAIL","pilot":pid,"arm":arm,"at":now(),"frozen_proxy_sha256":code["proxy"]["sha256"],"policy":"P7 exact camera view-Z raster / framewise 2nd–85th percentile (near white) / 81 continuous samples 0..123/24 / 832x480@16; capture actual rendered scene and camera; no RGB monocular depth estimator"}
 proc=None
 try:
  assert sha(code["proxy"]["path"])==code["proxy"]["sha256"]
  fs,ir,vh,ih=files_for(c,arm);r.update(original_three_sha256=vh,in_memory_instrumented_three_sha256=ih,source_hash=code.get("source_sha256",(code.get("fitted_ir") or {}).get("sha256")))
  frozen=frames(code["proxy"]["path"],list(PROBE));assert len(frozen)==5
  stats=[];qa=[];depthpics={};rgbpics={}
  proc,tmp=encode(d,"fun")
  with sync_playwright() as pw:
   s,b,p,errors=open_page(pw,fs,arm,ir)
   try:
    # Original render equivalence against the actual historical encoded
    # source; depth-only pass must not change captured RGB.
    for k,f in enumerate(PROBE):
     _,rgb0,_=take(p,arm,f,rgb=True)
     _,rgb1,_=take(p,arm,f,depth=True,rgb=True)
     assert rgb0.shape==rgb1.shape==frozen[k].shape==(544,960,3)
     hook_mae=float(np.abs(rgb0.astype(np.float32)-rgb1).mean());enc_mae=float(np.abs(rgb0.astype(np.float32)-frozen[k]).mean())
     qa.append({"frame":f,"rgb_difference_with_measurement_mae":hook_mae,"historical_encoded_rgb_mae":enc_mae,"historical_abs_le_16_fraction":float((np.abs(rgb0.astype(np.float32)-frozen[k])<=16).mean())})
     if f in (0,62,123):rgbpics[f]=Image.fromarray(frozen[k])
    assert max(q["rgb_difference_with_measurement_mae"] for q in qa)<=.2,qa
    assert max(q["historical_encoded_rgb_mae"] for q in qa)<=7 and np.mean([q["historical_encoded_rgb_mae"] for q in qa])<=5,qa
    for i in range(N7):
     z,_,n=take(p,arm,123*i/(N7-1),depth=True)
     dep,hit=metric(z);a,st=control(dep,hit,"fun");st.update(frame=i,source_time=123*i/(N7-1)/24,capture_count=n,camera_matrix=z["cameraMatrix"],projection=z["projection"]);stats.append(st)
     proc.stdin.write(a.tobytes())
     if i in (0,40,80):depthpics[i]=Image.fromarray(a)
    assert not errors,errors
   finally:b.close();s.close()
  proc.stdin.close();assert proc.wait(timeout=120)==0;dest=d/"fun_depth.mp4";tmp.replace(dest);v=probe(dest)
  assert (v["width"],v["height"],v["frames"],v["fps"])==(W7,H7,N7,float(F7))
  assert min(x["foreground_fraction"] for x in stats)>0 and max(x["gray_std"] for x in stats)>8
  im=Image.new("RGB",(1000,400),"white");dr=ImageDraw.Draw(im);dr.text((8,5),pid+" | "+arm+" | frozen RGB (top), measured geometric depth (bottom)",fill="black")
  for k,(f,i) in enumerate(zip((0,62,123),(0,40,80))):
   a=rgbpics[f];a.thumbnail((320,180));im.paste(a,(5+k*332,25));a=depthpics[i];a.thumbnail((320,180));im.paste(a,(5+k*332,215))
  im.save(d/"preview.png");r.update(status="PASS",depth=v,statistics=stats,rgb_parity=qa,preview={"path":str(d/"preview.png"),"sha256":sha(d/"preview.png")})
 except Exception as e:r["error"]=err(e);print(r["error"]["traceback"],flush=True)
 finally:
  if proc and proc.poll() is None:proc.terminate();proc.wait()
  r.update(wall_seconds=time.perf_counter()-t,finished_at=now());write(rp,r);print("DEPTH",arm,pid,r["status"],r.get("error",{}).get("message","")[:180],flush=True)
 return r
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";m=verify()
 if not (X/"reports/p19_depth_polarity.json").exists():synthetic()
 items=[(c,a) for c in m["holdout"] for a in ("cvm","bam") if c["coding"][a]["status"]=="PASS"]
 assert len(items)==21
 with cf.ThreadPoolExecutor(max_workers=3) as pool:rs=list(pool.map(render,items))
 ok=all(q["status"]=="PASS" for q in rs)
 write(X/"reports/depth_done.json",{"status":"PASS" if ok else "FAIL","at":now(),"planned":21,"passed":sum(q["status"]=="PASS" for q in rs),"receipts":[{"pilot":q["pilot"],"arm":q["arm"],"status":q["status"],"path":str(X/"artifacts/depth"/q["arm"]/q["pilot"]/"receipt.json"),"error":q.get("error")} for q in rs],"no_gpu":True,"no_new_coding":True})
 print("P19 DEPTH DONE",sum(q["status"]=="PASS" for q in rs),"/21",flush=True);return int(not ok)
if __name__=="__main__":raise SystemExit(main())
