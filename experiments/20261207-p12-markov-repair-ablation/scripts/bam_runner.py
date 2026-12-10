"""Trusted headless runtime for BAM-4D JSON: no agent-generated JS is executed."""
from common import *
import argparse,base64,io,threading,secrets,math,collections
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageOps
from tokenizers import Tokenizer

INDEX=b'<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0"><canvas></canvas><script type="module" src="/bam4d.js"></script></body></html>'
T=FRAMES/FPS
TOKENIZER=None
def tok(text):
 global TOKENIZER
 if TOKENIZER is None:TOKENIZER=Tokenizer.from_file(str(D/"models/Qwen3.8-27B/tokenizer.json"))
 return len(TOKENIZER.encode(text,add_special_tokens=False).ids)
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def diagnostics(issues):
 # Keep worst assertion example / kind; no passed history or visual reasoning transcript.
 out=[];seen=set()
 for q in issues:
  k=q.get("code","error")
  tag=(k,q.get("path"),q.get("id"),q.get("event"))
  if tag in seen:continue
  seen.add(tag)
  row={k:v for k,v in q.items() if k in ("code","path","id","ids","event","f","d","want","occ","bottom","ground","top","margin","support","ratio","frames","longest","valid","subjects","reason","message","type","targets","role","group_id","member_count","depth","min_edge","visible_frames")}
  # Preserve compact repairable structure, with generic error truncation.
  for a in ("message","reason"):
   if isinstance(row.get(a),str):row[a]=row[a][:100]
  candidate={"errors":out+[row],"omitted":max(0,len(issues)-len(out)-1)}
  if tok(compact(candidate))>=300:continue
  out.append(row)
  if len(out)>=8:break
 result={"errors":out,"omitted":max(0,len(issues)-len(out))}
 assert tok(compact(result))<300
 return result,tok(compact(result))
class Server:
 def __init__(self):
  self.token=secrets.token_urlsafe(24);ctx=self
  files={"/":(INDEX,"text/html"),"/index.html":(INDEX,"text/html"),"/bam4d.js":((X/"scripts/bam4d.js").read_bytes(),"text/javascript"),
    "/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
  class H(BaseHTTPRequestHandler):
   def log_message(self,*a):pass
   def do_GET(self):
    if self.headers.get("X-BAM-Token")!=ctx.token:self.send_error(403);return
    if self.path not in files:self.send_error(404);return
    data,typ=files[self.path];self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
  self.s=ThreadingHTTPServer(("127.0.0.1",0),H)
  self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start()
  self.origin=f"http://127.0.0.1:{self.s.server_port}"
 def close(self):
  self.s.shutdown();self.s.server_close();self.th.join()
def sheet(raws,path):
 out=Image.new("RGB",(640,388),"white");d=ImageDraw.Draw(out)
 for idx,(frame,raw) in enumerate(raws):
  im=Image.open(io.BytesIO(raw)).convert("RGB");im.thumbnail((320,180))
  x=(idx%2)*320;y=(idx//2)*194
  out.paste(im,(x+(320-im.width)//2,y+14));d.text((x+4,y),f"t={frame/FPS:.3f}s (frame {frame})",fill="black")
 out.save(path)
def render_frames(page,indices):
 return [base64.b64decode(x,validate=True) for x in page.evaluate("idx=>window.BAM.frames(idx)",indices)]
def video(page,folder):
 ff=D/"tools/bin/ffmpeg";tmp=folder/"proxy.partial.mp4";dest=folder/"proxy.mp4"
 idx=[0,41,82,123];preview=[]
 # Deterministic out-of-order render equality.
 a=render_frames(page,[0,123,0]);assert a[0]==a[2],"seek is not stateless"
 t=time.perf_counter();p=subprocess.Popen([str(ff),"-v","error","-y","-f","image2pipe","-vcodec","png","-framerate",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2","-crf","19",str(tmp)],stdin=subprocess.PIPE)
 try:
  for st in range(0,FRAMES,8):
   inds=list(range(st,min(st+8,FRAMES)))
   for f,raw in zip(inds,render_frames(page,inds)):
    if f in idx:preview.append((f,raw))
    p.stdin.write(raw)
  p.stdin.close();assert p.wait()==0
 except BaseException:
  if p.poll() is None:p.terminate();p.wait(timeout=15)
  raise
 sec=time.perf_counter()-t
 from cvm import check_video
 check_video(tmp);tmp.replace(dest);v=probe(dest)
 assert (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(WIDTH,HEIGHT,FRAMES,float(FPS),0)
 cover=folder/"cover.png"
 subprocess.run([str(ff),"-v","error","-y","-i",str(dest),"-frames:v","1",str(cover)],check=True)
 sheet(preview,folder/"preview.png")
 return {"status":"PASS","render_seconds":sec,"proxy":v,"cover":{"path":str(cover),"sha256":sha(cover)},"preview":{"path":str(folder/"preview.png"),"sha256":sha(folder/"preview.png")},"deterministic_seek":True,"check_video":"PASS"}
def main():
 p=argparse.ArgumentParser();p.add_argument("--ir",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
 p.add_argument("--mode",choices=("validate","render"),default="validate");p.add_argument("--ruler2",type=int,choices=(0,1),default=1);p.add_argument("--preview",action="store_true")
 a=p.parse_args();folder=a.out.resolve();folder.mkdir(parents=True,exist_ok=True);start=time.perf_counter()
 receipt={"status":"FAIL","mode":a.mode,"started_at":now(),"ir_sha256":sha(a.ir),"ruler2_enabled":bool(a.ruler2)}
 server=None
 try:
  ir=read(a.ir);receipt["ir_tokens"]=tok(compact(ir))
  server=Server()
  with sync_playwright() as pw:
   b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
   page=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-BAM-Token":server.token})
   page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(server.origin+"/") else r.abort())
   errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
   page.goto(server.origin+"/",wait_until="load",timeout=120000)
   page.wait_for_function("()=>!!window.BAM",timeout=120000)
   z=page.evaluate("ir=>window.BAM.compile(ir)",ir);receipt["compile"]=z
   if not z["ok"]:
    receipt["gate_pass"]=False;receipt["diagnostics"],receipt["diagnostic_tokens"]=diagnostics(z["errors"])
    receipt["status"]="INVALID_IR"
   else:
    if a.mode=="validate":
     world=page.evaluate("window.BAM.world()");receipt["world"]={k:v for k,v in world.items() if k!="assertions"}
     write(folder/"world_full.json",world)
     projection=None
     if a.ruler2:
      projection=page.evaluate("window.BAM.projection()");receipt["projection"]={k:v for k,v in projection.items() if k not in ("frames","assertions")}
      write(folder/"projection_full.json",projection)
     issues=world["errors"]+(projection["errors"] if projection else [])
     receipt["gate_pass"]=world["pass"] and (projection is None or projection["pass"])
     receipt["diagnostics"],receipt["diagnostic_tokens"]=diagnostics(issues)
     receipt["status"]="PASS"
     if a.preview and receipt["gate_pass"]:
      inds=[0,41,82,123];raw=render_frames(page,inds);sheet(list(zip(inds,raw)),folder/"preview.png")
      receipt["preview"]={"path":str(folder/"preview.png"),"sha256":sha(folder/"preview.png")}
    else:
     # Contact triggers are deterministic and must be initialized for a fresh renderer.
     world=page.evaluate("window.BAM.world()");receipt["world_seconds_render_setup"]=world["wall_seconds"]
     receipt.update(video(page,folder))
    if errors:raise RuntimeError("Browser errors: "+"; ".join(errors)[:800])
   b.close()
 except Exception as e:
  receipt["status"]="FAIL";receipt["error"]=err(e)
 finally:
  if server:server.close()
  receipt.update(finished_at=now(),wall_seconds=time.perf_counter()-start)
  write(folder/("validation.json" if a.mode=="validate" else "render.json"),receipt)
 print(json.dumps({k:receipt.get(k) for k in ("status","gate_pass","wall_seconds","ir_tokens","diagnostic_tokens","error")},ensure_ascii=False),flush=True)
 return 0 if receipt["status"] in ("PASS","INVALID_IR") else 1
if __name__=="__main__":raise SystemExit(main())
