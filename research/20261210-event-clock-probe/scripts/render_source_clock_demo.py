#!/usr/bin/env python3
"""Fresh CPU-only source-time manipulation test on four already-seen P10 programs.

The only JS adapter changes discrete seek to continuous source time and checks
event intervals in frame-bin coordinates. Native uniform samples must match the
original scene exactly. All artifacts are new. No diffusion inference.
"""
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from fractions import Fraction
import argparse, base64, hashlib, json, os, subprocess, threading, time, io
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from event_clock import Event, allocate

os.environ["CUDA_VISIBLE_DEVICES"]=""
os.environ["HF_HUB_OFFLINE"]="1"
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parent.parent
P10=REPO/"experiments/20261206-p10-bandwidth-science"
N=124
FPS=24
OLD_SEEK="let i=Math.max(0,Math.min(N-1,Math.round(t*FPS)));"
NEW_SEEK="let tick=t*FPS; let i=Math.max(0,Math.min(N-1,tick-.5));"
OLD_EVENT="p.duration>0&&i>=b.event_start&&i<b.event_start+p.duration"
NEW_EVENT="p.duration>0&&tick>=b.event_start&&tick<b.event_start+p.duration"

def sha(b):return hashlib.sha256(b).hexdigest()
def render_frames(page,ticks):
    result=[]
    for start in range(0,len(ticks),8):
        chunk=page.evaluate("""xs=>xs.map(x=>{window.reconstruction.seek(x/24);return {state:window.reconstruction.getTargetState(),png:document.querySelector('canvas').toDataURL('image/png').split(',')[1]}})""",[float(x) for x in ticks[start:start+8]])
        result.extend((r["state"],base64.b64decode(r["png"],validate=True)) for r in chunk)
    return result

def encode(frames,p):
    cmd=["ffmpeg","-v","error","-y","-f","image2pipe","-vcodec","png","-framerate","24","-i","pipe:0","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-threads","2",str(p)]
    subprocess.run(cmd,input=b"".join(v[1] for v in frames),check=True,timeout=120)
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(p)]))["streams"][0]
    assert (meta["width"],meta["height"],int(meta["nb_frames"]),meta["r_frame_rate"])==(960,544,124,"24/1")
    return {"file":p.name,"sha256":sha(p.read_bytes()),"frames":124,"fps":24}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--p10",type=Path,default=P10)
    parser.add_argument("--repo",type=Path,default=REPO)
    parser.add_argument("--out",type=Path,default=ROOT/"artifacts/source_clock_demo")
    a=parser.parse_args()
    raw=(a.p10/"scripts/synthetic.js").read_bytes();old=raw.decode()
    assert old.count(OLD_SEEK)==old.count(OLD_EVENT)==1
    new=old.replace(OLD_SEEK,NEW_SEEK).replace(OLD_EVENT,NEW_EVENT)
    three=(a.repo/"third_party/three.module.js").read_bytes()
    manifest=json.loads((a.p10/"configs/p10_manifest.json").read_text())
    blocks=sorted([b for b in manifest["blocks"] if b["probe"]=="E1" and b["part"]==1],key=lambda b:b["id"])
    by={}
    for b in blocks:by.setdefault(b["event_type"],b)
    assert set(by)=={"lift","occlude","color","shift"}
    cohort=list(by.values())
    out=a.out
    out.mkdir(parents=True,exist_ok=True)
    config={}
    files={"/case/original.js":(raw,"text/javascript"),"/case/clock.js":(new.encode(),"text/javascript"),"/shared/three.module.js":(three,"text/javascript")}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in files:body,typ=files[self.path]
            elif self.path=="/case/config.json":body,typ=json.dumps(config).encode(),"application/json"
            elif self.path in ("/case/original.html","/case/clock.html"):
                js=self.path.replace(".html",".js").split("/")[-1]
                body,typ=f'<!doctype html><html><body style="margin:0"><canvas></canvas><script type="module" src="./{js}"></script></body></html>'.encode(),"text/html"
            else:self.send_error(404);return
            self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(body)
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
    origin=f"http://127.0.0.1:{server.server_port}"
    rows=[];starttime=time.monotonic()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
            try:
                page=browser.new_page(viewport={"width":960,"height":544})
                page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
                errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
                for b in cohort:
                    config.clear();config.update(block=b,params={"diameter":96,"duration":2})
                    event=Event(b["event_start"],b["event_start"]+2,16,b["event_type"])
                    clock=allocate(N,N,[event]);inverse=clock.render_indices_for_output_frames()
                    page.goto(origin+"/case/original.html",wait_until="load",timeout=120000)
                    page.wait_for_function("()=>!!window.reconstruction")
                    backend=page.evaluate("""()=>{const gl=document.querySelector('canvas').getContext('webgl2');const e=gl.getExtension('WEBGL_debug_renderer_info');return gl.getParameter(e.UNMASKED_RENDERER_WEBGL)}""")
                    assert "SwiftShader" in backend
                    original=render_frames(page,list(range(N)))
                    page.goto(origin+"/case/clock.html",wait_until="load",timeout=120000)
                    page.wait_for_function("()=>!!window.reconstruction")
                    uniform=render_frames(page,[Fraction(2*i+1,2) for i in range(N)])
                    if errors:raise RuntimeError(errors)
                    verify=sum(a[1]==b_[1] for a,b_ in zip(original,uniform))
                    assert verify==N,"Uniform continuous-time adapter differs in pixels"
                    warped=render_frames(page,clock.source_times_for_render_frames())
                    restored=[warped[i] for i in inverse]
                    events=lambda frames:[i for i,(s,_) in enumerate(frames) if s["event"]]
                    orig_event=events(original);warp_event=events(warped);res_event=events(restored)
                    assert orig_event==list(range(event.start,event.end))==res_event and len(warp_event)==16
                    err=np.array([np.linalg.norm(np.array(x[0]["expected_center"])-y[0]["expected_center"]) for x,y in zip(original,restored)])
                    dest=out/b["id"];dest.mkdir(exist_ok=True)
                    videos={n:encode(f,dest/(n+".mp4")) for n,f in (("uniform",original),("warped",warped),("restored",restored))}
                    # Actual native rendered frames, not imagined H3 output.
                    labels=[("Uniform input",original,event.start),("Computational clock",warped,warp_event[0]+8),("Restored output clock",restored,event.start)]
                    cell_w,cell_h=310,176
                    tile=Image.new("RGB",(3*cell_w,cell_h+36),"#eef2f6");draw=ImageDraw.Draw(tile)
                    for j,(label,frames,i) in enumerate(labels):
                        tile.paste(Image.open(io.BytesIO(frames[i][1])).convert("RGB").resize((cell_w,cell_h)),(j*cell_w,30))
                        draw.text((j*cell_w+5,6),f"{label} | f{i}",fill="#172b38")
                    tile.save(dest/"source_frame_grid.png")
                    row=dict(block=b["id"],event_type=b["event_type"],source_edges=clock.source_edges,render_edges=clock.render_edges,
                             native_uniform_byte_identical_frames=verify,original_event_indices=orig_event,
                             stretched_event_indices=warp_event,restored_event_indices=res_event,
                             restored_screen_center_rmse_px=float(np.sqrt(np.mean(err**2))),restored_screen_center_max_error_px=float(err.max()),
                             videos=videos,backend=backend,status="PASS")
                    rows.append(row);print(b["id"],b["event_type"],verify,len(warp_event),row["restored_screen_center_rmse_px"],flush=True)
            finally:
                browser.close()
    finally:
        server.shutdown();server.server_close();th.join()
    report=dict(status="PASS_CPU_SOURCE_CLOCK_RENDER",historical_source_sha256=sha(raw),continuous_adapter_sha256=sha(new.encode()),
                three_sha256=sha(three),scenes=len(rows),native_uniform_exact_frames=sum(x["native_uniform_byte_identical_frames"] for x in rows),
                fresh_cpu_proxy_source_videos=3*len(rows),diffusion_runs=0,gpu_tasks=0,wall_seconds=time.monotonic()-starttime,
                limitations=["Already-seen P10 synthetic sources, no independent generalization test.",
                             "Roundtrip verifies executed source event flags and sampled screen centers, not generated-video behavior.",
                             "Nearest frame-center demapping is lossy for compressed segments; no motion/audiovisual quality claim."],rows=rows)
    (out/"source_clock_receipt.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report["status"],report["native_uniform_exact_frames"],"uniform parity frames",flush=True)

if __name__=="__main__":main()
