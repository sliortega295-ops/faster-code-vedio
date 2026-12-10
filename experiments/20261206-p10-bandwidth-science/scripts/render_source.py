"""CPU SwiftShader-only source generation and full geometry-mask evidence."""
from common import *
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs,unquote
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageOps
import numpy as np,io,base64,threading,secrets,mimetypes,statistics,math,argparse,concurrent.futures as cf
PROGS=DATA/"Programs"
SHIM=(X/"scripts/runtime.js").read_bytes()
SYN=(X/"scripts/synthetic.js").read_bytes()
HTML=b'<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0}canvas{display:block}</style></head><body><canvas></canvas><script type="module" src="./synthetic.js"></script></body></html>'
class Server:
 def __init__(self,b,s):
  self.token=secrets.token_urlsafe(24);self.b=b;self.s=s;ctx=self
  class Handler(BaseHTTPRequestHandler):
   def do_GET(self):
    if self.headers.get("X-P10-Token")!=ctx.token:self.send_error(403);return
    u=urlsplit(self.path);p=unquote(u.path)
    if p=="/shared/three.module.js" and parse_qs(u.query).get("p10_original")!=["1"]:raw=SHIM;typ="text/javascript"
    elif p.startswith("/shared/"):
     base=(PROGS/"shared").resolve();q=(base/p[len("/shared/"):]).resolve()
     if not q.is_relative_to(base) or not q.is_file():self.send_error(404);return
     raw=q.read_bytes();typ="text/javascript" if q.suffix in (".js",".mjs") else mimetypes.guess_type(str(q))[0] or "application/octet-stream"
    elif p.startswith("/case/") and b["scene_kind"]=="cvb":
     base=(PROGS/b["scene"]).resolve();q=(base/p[len("/case/"):]).resolve()
     if not q.is_relative_to(base) or not q.is_file():self.send_error(404);return
     raw=q.read_bytes();typ="text/javascript" if q.suffix in (".js",".mjs") else mimetypes.guess_type(str(q))[0] or "application/octet-stream"
    elif b["scene_kind"]=="synthetic" and p in ("/case/index.html","/case/synthetic.js","/case/config.json"):
     if p.endswith(".html"):raw=HTML;typ="text/html"
     elif p.endswith(".js"):raw=SYN;typ="text/javascript"
     else:raw=json.dumps({"block":b,"params":s["params"]}).encode();typ="application/json"
    else:self.send_error(404);return
    self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
   def log_message(self,*args):pass
  self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.server.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.server.server_port}"
 def close(self):self.server.shutdown();self.server.server_close();self.th.join()
def open_browser(pw,srv,block,source):
 b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--renderer-process-limit=1","--disable-gpu-shader-disk-cache"])
 p=b.new_page(viewport={"width":W,"height":H},device_scale_factor=1,extra_http_headers={"X-P10-Token":srv.token})
 p.route("**/*",lambda route:route.continue_() if route.request.url.startswith(srv.origin+"/") else route.abort())
 errs=[];p.on("pageerror",lambda e:errs.append(str(e)))
 p.on("console",lambda msg: errs.append(msg.text) if msg.type=="error" and ("Shader Error" in msg.text or "VALIDATE_STATUS" in msg.text) else None)
 p.goto(srv.origin+"/case/index.html",wait_until="networkidle",timeout=180000)
 p.wait_for_function("()=>typeof window.reconstruction?.seek==='function' && typeof window.reconstruction?.pause==='function' && !!window.__P10",timeout=180000)
 p.evaluate("window.reconstruction.pause()")
 p.evaluate("cfg=>window.__P10.begin(cfg)",{"block":block,"params":source["params"]})
 if errs:raise RuntimeError("; ".join(errs))
 return b,p,errs
def decodepng(s):return np.asarray(Image.open(io.BytesIO(base64.b64decode(s))).convert("RGB"))
def mask_ids(rgb):return rgb[:,:,0].astype(np.int32)+(rgb[:,:,1].astype(np.int32)<<8)+(rgb[:,:,2].astype(np.int32)<<16)
def capture(page,i):
 z=page.evaluate("""async i=>{await window.reconstruction.seek(i/24); const o=window.__P10,gl=o.renderer.getContext(),g=gl.getExtension('WEBGL_debug_renderer_info');return {...o.last,target:window.reconstruction.getTargetState?.()||null,gl:g?gl.getParameter(g.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)}}""",i)
 if "swiftshader" not in z["gl"].lower():raise RuntimeError("CPU renderer not SwiftShader: "+z["gl"])
 if not z["restore_ok"]:raise RuntimeError("intervention mutated source pose/camera")
 return z
def bbox(m):
 yy,xx=np.nonzero(m)
 if not len(xx):return None
 return [int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1]
def erode(m,n=3):
 a=m.copy()
 for k in range(n):
  b=a.copy();b[1:] &= a[:-1];b[:-1]&=a[1:];b[:,1:]&=a[:,:-1];b[:,:-1]&=a[:,1:];b[[0,-1],:]=False;b[:,[0,-1]]=False;a=b
 return a
SAMPLE=[0,31,62,93,123]
def inventory(block):
 assert block["probe"]=="E2" and block["scene_kind"]=="cvb"
 out=X/"artifacts/inventory"/block["id"];out.mkdir(parents=True,exist_ok=True)
 if (out/"inventory.json").exists():return read(out/"inventory.json")
 s={"params":{}}
 server=Server(block,s)
 try:
  with sync_playwright() as pw:
   br,page,errs=open_browser(pw,server,block,s)
   rows=[];ims=[];ids=[];meta={}
   for i in SAMPLE:
    z=capture(page,i);m=page.evaluate("window.__P10.mask(true)");v=mask_ids(decodepng(m["mask"]));ids.append(v);im=decodepng(z["rgb"]);ims.append(im)
    for a in m["meta"]:meta[a["id"]]=a
    rows.append(z["state"])
   if errs:raise RuntimeError("; ".join(errs))
   br.close()
 finally:server.close()
 ranks=[]
 for mid,a in meta.items():
  if a["transparent"] or a["instanced"]:continue
  vals=[]
  for v in ids:
   m=(v==mid);bb=bbox(m);area=int(m.sum())
   if bb is None:vals.append([0,0,0,0]);continue
   # Long horizontal contiguous surface support, not just a large enclosing bbox.
   crop=m[bb[1]:bb[3],bb[0]:bb[2]];rowruns=int(np.max(crop.sum(axis=1)))
   vals.append([area,bb[2]-bb[0],bb[3]-bb[1],rowruns])
  good=[v for v in vals if v[0]>=1500 and v[1]>=128 and v[2]>=22 and v[3]>=110 and v[0]<.83*W*H]
  if len(good)<3:continue
  rank=(len(good),statistics.median(v[0] for v in good),statistics.median(v[3] for v in good))
  ranks.append(dict(**a,samples=vals,valid_samples=len(good),rank=list(rank)))
 ranks.sort(key=lambda a:tuple(a["rank"]),reverse=True)
 # Store candidate highlight thumbnails. Selection uses source visibility only.
 for n,c in enumerate(ranks[:8]):
  tile=Image.new("RGB",(320*5,198),"#f1f3f5");d=ImageDraw.Draw(tile)
  for k,(im,v) in enumerate(zip(ims,ids)):
   a=im.copy();mask=v==c["id"];a[mask]=(.55*a[mask]+.45*np.array([250,40,140])).astype(np.uint8)
   tile.paste(Image.fromarray(a).resize((320,181)),(320*k,17))
  d.text((5,1),f'{block["scene"]}: rank {n+1} {c["path"]} | {c["name"][:40]} | {c["type"]}',fill="black")
  tile.save(out/f"candidate_{n+1:02d}.png")
 r=dict(block=block["id"],scene=block["scene"],status="PASS" if ranks else "FAIL",candidates=ranks[:30],samples=SAMPLE,selection_policy="opaque noninstanced mesh with >=3 of 5 samples, interior horizontal support and adequate region; rank by coverage/area; CPU only")
 write(out/"inventory.json",r);print(block["id"],block["scene"],"eligible",len(ranks),flush=True);return r
def source_path(s):return X/"artifacts/sources"/s["id"]
def make_sheet(ims,path,caption):
 tile=Image.new("RGB",(320*len(ims),205),"#edf2f5");d=ImageDraw.Draw(tile);d.text((7,3),caption,fill="#27384a")
 for k,(i,raw) in enumerate(ims):
  tile.paste(Image.open(io.BytesIO(raw)).convert("RGB").resize((320,181)),(320*k,20));d.text((320*k+5,184),str(i),fill="white")
 tile.save(path)
def render(block,s,*,smoke=False,ambient_only=False):
 out=source_path(s);out.mkdir(parents=True,exist_ok=True)
 receipt=out/("smoke.json" if smoke else "render.json")
 if not smoke and receipt.exists() and read(receipt).get("status")=="PASS":return read(receipt)
 r=dict(id=s["id"],block=block["id"],probe=block["probe"],part=block["part"],status="FAIL",at=now(),params=s["params"],scene=block["scene"],scene_kind=block["scene_kind"])
 if os.environ.get("CUDA_VISIBLE_DEVICES","")!="":raise RuntimeError("CPU phase CUDA_VISIBLE_DEVICES must be empty")
 server=Server(block,s);rows=[];masks=[];previews=[];rgb_secs=0;mask_secs=0;enc=None;tmp=out/"proxy.partial.mp4";t0=time.perf_counter()
 try:
  with sync_playwright() as pw:
   browser,page,errs=open_browser(pw,server,block,s)
   if not smoke:
    enc=subprocess.Popen([str(D/"tools/bin/ffmpeg"),"-v","error","-y","-f","image2pipe","-vcodec","png","-framerate","24","-i","pipe:0","-an","-c:v","libx264","-preset","veryfast","-crf","12","-pix_fmt","yuv420p","-threads","2",str(tmp)],stdin=subprocess.PIPE)
   for i in (SAMPLE if smoke else range(N)):
    t=time.perf_counter();z=capture(page,i);raw=base64.b64decode(z.pop("rgb"))
    if enc:enc.stdin.write(raw)
    rgb_secs+=time.perf_counter()-t
    if i in SAMPLE:previews.append((i,raw))
    t=time.perf_counter();m=page.evaluate("window.__P10.mask(false)");rgb=decodepng(m["mask"]);a=mask_ids(rgb)
    mask_secs+=time.perf_counter()-t
    msk=(a!=0) if block["probe"]=="E4" else (a==1)
    masks.append(msk);z.update(frame=i,id_mask_sha256=hashlib.sha256(rgb.tobytes()).hexdigest(),target_area=int(msk.sum()),target_bbox=bbox(msk))
    rows.append(z)
    if errs:raise RuntimeError("; ".join(errs))
    if not smoke and (i+1)%31==0:print(s["id"],i+1,flush=True)
   if enc:
    t=time.perf_counter();enc.stdin.close();rc=enc.wait();rgb_secs+=time.perf_counter()-t
    if rc:raise RuntimeError("ffmpeg failed")
   browser.close()
  r.update(rgb_render_capture_encode_service_s=rgb_secs,mask_audit_service_s=mask_secs,wall_s=time.perf_counter()-t0,gl=rows[0]["gl"],frames=len(rows))
  if not smoke:
   check_shape(probe(tmp));tmp.replace(out/"proxy.mp4");r["video"]=probe(out/"proxy.mp4")
   np.savez_compressed(out/"target_masks.npz",mask=np.array(masks,dtype=bool))
   write(out/"frames.json",rows)
  else:
   np.savez_compressed(out/"smoke_masks.npz",mask=np.array(masks,dtype=bool));write(out/"smoke_frames.json",rows)
   for i,raw in previews:(out/f"smoke_f{i:03d}.png").write_bytes(raw)
  make_sheet(previews,out/("smoke_preview.png" if smoke else "preview.png"),s["id"]);r["status"]="PASS"
 except BaseException as e:
  r["error"]=err(e);print(s["id"],r["error"]["traceback"],flush=True)
 finally:
  if enc and enc.poll() is None:enc.terminate();enc.wait()
  server.close();r["finished_at"]=now();write(receipt,r)
 print(s["id"],r["status"],"rgb",round(rgb_secs,2),flush=True)
 return r
def worker(arg):
 b,s,smoke=arg
 return render(b,s,smoke=smoke)
def invworker(b):return inventory(b)
def main():
 a=argparse.ArgumentParser();a.add_argument("--manifest",default=str(X/"configs/design.json"));a.add_argument("--inventory",action="store_true");a.add_argument("--smoke",action="store_true");a.add_argument("--blocks",nargs="*");a.add_argument("--sources",nargs="*");a.add_argument("--workers",type=int,default=6);a.add_argument("--part",type=int,default=1);o=a.parse_args()
 m=read(o.manifest);blocks={b["id"]:b for b in m["blocks"]};assert not os.environ.get("CUDA_VISIBLE_DEVICES")
 if o.inventory:
  bs=[b for b in blocks.values() if b["probe"]=="E2" and b["scene_kind"]=="cvb" and (not o.blocks or b["id"] in o.blocks)]
  with cf.ProcessPoolExecutor(max_workers=o.workers) as ex:rs=list(ex.map(invworker,bs))
 else:
  ss=[s for s in m["sources"] if s["part"]==o.part and (not o.blocks or s["block"] in o.blocks) and (not o.sources or s["id"] in o.sources)]
  assert ss
  with cf.ProcessPoolExecutor(max_workers=o.workers) as ex:rs=list(ex.map(worker,[(blocks[s["block"]],s,o.smoke) for s in ss]))
 print("CPU render results",len(rs),sum(r["status"]=="PASS" for r in rs),flush=True)
 return int(any(r["status"]!="PASS" for r in rs))
if __name__=="__main__":raise SystemExit(main())
