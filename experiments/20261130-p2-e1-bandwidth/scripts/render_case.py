from common import *
from refine_micro_mask import protect_composite_groups
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,unquote,parse_qs
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw,ImageOps
import io,shutil,threading,mimetypes,secrets,math,statistics,argparse
from cvm import WIDTH,HEIGHT,FPS,FRAMES,check_video
SHIM=(X/"scripts/render_runtime.js").read_bytes()
SUFFIX={".html",".js",".mjs",".css",".json",".glsl",".wgsl"}
class SceneServer:
    def __init__(self,scene):
        self.scene=scene.resolve();self.token=secrets.token_urlsafe(24);ctx=self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.headers.get("X-Render-Token")!=ctx.token:self.send_error(403);return
                u=urlsplit(self.path);name=unquote(u.path).lstrip("/") or "case/index.html"
                path=(ctx.scene/name).resolve()
                if not any(path.is_relative_to(ctx.scene/d) for d in ("case","vendor")) or path.suffix not in SUFFIX or not path.is_file():
                    self.send_error(404);return
                raw=path.read_bytes()
                if path==ctx.scene/"vendor/three.module.js" and parse_qs(u.query).get("e1_original")!=["1"]:raw=SHIM
                typ="text/javascript" if path.suffix in {".js",".mjs"} else mimetypes.guess_type(str(path))[0] or "text/plain"
                self.send_response(200);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
            def log_message(self,*args):pass
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.origin=f"http://127.0.0.1:{self.server.server_port}"
    def close(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
def open_page(pw,server):
    browser=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
    page=browser.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-Render-Token":server.token})
    page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(server.origin+"/") else route.abort())
    errs=[];page.on("pageerror",lambda e:errs.append(str(e)))
    page.goto(server.origin+"/case/index.html",wait_until="networkidle",timeout=120000)
    page.wait_for_function("()=>typeof window.reconstruction?.seek==='function' && typeof window.reconstruction?.pause==='function' && !!window.__E1",timeout=120000)
    if errs:raise RuntimeError("; ".join(errs))
    page.evaluate("window.reconstruction.pause()")
    canvas=page.locator("canvas")
    if canvas.count()!=1:raise ValueError("Expected exactly one canvas")
    return browser,page,canvas,errs
def stage(case,kind):
    scene=X/"artifacts/scenes"/kind/case;scene.mkdir(parents=True,exist_ok=True)
    if kind=="A":
        src=DATA/"Programs"/case
        if not (scene/"case").exists():shutil.copytree(src,scene/"case")
        assert all(sha(p)==sha(scene/"case"/p.relative_to(src)) for p in src.rglob("*") if p.is_file())
    else:assert (scene/"case/index.html").is_file()
    if not (scene/"vendor").exists():shutil.copytree(DATA/"Programs/shared",scene/"vendor")
    assert all(sha(p)==sha(scene/"vendor"/p.relative_to(DATA/"Programs/shared")) for p in (DATA/"Programs/shared").rglob("*") if p.is_file())
    if not (scene/"shared").exists():(scene/"shared").symlink_to("vendor",target_is_directory=True)
    return scene
def inventory(case,scene):
    path=X/"artifacts/proxies/A"/case/"inventory.json"
    if path.exists():return read(path)
    start=time.perf_counter();s=SceneServer(scene)
    try:
        with sync_playwright() as pw:
            browser,page,canvas,errs=open_page(pw,s)
            data=page.evaluate("""async ({n,fps})=>{
                window.__E1.beginInventory();
                for(let i=0;i<n;i++)await window.reconstruction.seek(i/fps);
                const r=window.__E1.getInventory();window.__E1.end();return r
            }""",{"n":FRAMES,"fps":FPS})
            if errs:raise RuntimeError("; ".join(errs))
            browser.close()
    finally:s.close()
    assert data["frames"]>=FRAMES and math.isfinite(data["scene_bbox"]["diagonal"]) and data["scene_bbox"]["diagonal"]>0
    visible=[r for r in data["objects"] if r["is_mesh"] and r["visible_frames"]>0 and not r["shadow_decal"]]
    protected=set()
    # Keep independently moving or event-changing meshes; retain largest visible
    # primary mesh from each independently moving group without retaining all bolts.
    for r in visible:
        if r["local_dynamic"] or r["visibility_dynamic"] or r["color_dynamic"] or r["instance_dynamic"]:protected.add(r["path"])
    for r in data["objects"]:
        if r["is_mesh"] or not (r["local_dynamic"] or r["visibility_dynamic"]):continue
        desc=[v for v in visible if v["path"].startswith(r["path"]+".")]
        if desc:protected.add(max(desc,key=lambda v:v["world_diag_max"])["path"])
    threshold=.025*data["scene_bbox"]["diagonal"];hide=[];reasons={}
    for v in visible:
        p=v["path"]
        if p in protected:continue
        # Small physical extent AND small maximum projected footprint; preserve
        # large-in-view details even in a large room. Dense static instanced
        # micro-detail clusters are evaluated by their per-instance extent.
        micro=(v["world_diag_max"]<threshold and v["projected_px_max"]<48)
        inst=(v["instance_count"]>=64 and v["instance_geom_diag_max"]<threshold and not v["world_dynamic"] and not v["instance_dynamic"])
        if micro or inst:hide.append(p);reasons[p]="static repeated micro instances" if inst else "small world bbox and low projected salience"
    data.update(case=case,hide_paths=hide,protected_paths=sorted(protected),hide_reasons=reasons,world_diag_threshold=threshold,
                projected_threshold_px=48,inventory_seconds=time.perf_counter()-start,visible_mesh_count=len(visible),
                policy="2.5% world scene diagonal + max projected footprint<48px, except independent motion/color/visibility and largest primary mesh per moving group; static dense instanced microdetail per-instance size")
    data=protect_composite_groups(data);hide=data['hide_paths'];protected=data['protected_paths']
    write(path,data)
    print(case,"inventory",len(visible),"protected",len(protected),"hidden",len(hide),"scene_diag",data["scene_bbox"]["diagonal"],flush=True)
    return data
def aggregate(rows):
    res={}
    for section in ("before","after","draw"):
        keys=rows[0][section].keys();res[section]={}
        for key in keys:
            vals=[r[section][key] for r in rows];res[section][key]={"min":min(vals),"mean":statistics.mean(vals),"max":max(vals)}
    for key in ("render_submit_ms","capture_wall_seconds","hidden_micro","hidden_shadow_decals","box_meshes"):
        vals=[r[key] for r in rows];res[key]={"min":min(vals),"mean":statistics.mean(vals),"max":max(vals),"sum":sum(vals)}
    return res
def make_sheet(raws,out):
    im=Image.new("RGB",(320*len(raws),200),"white");draw=ImageDraw.Draw(im)
    for i,(t,raw) in enumerate(raws):
        with Image.open(io.BytesIO(raw)) as frame:th=ImageOps.contain(frame.convert("RGB"),(320,180))
        im.paste(th,(320*i+(320-th.width)//2,20));draw.text((320*i+4,3),f"{t:.3f}s",fill="black")
    im.save(out)
def render(case,kind,scene,level,hide):
    folder=X/"artifacts/proxies"/kind/case/(f"L{level}" if kind=="A" else "")
    folder.mkdir(parents=True,exist_ok=True);receipt=folder/"render.json"
    if receipt.exists() and read(receipt).get("status")=="PASS":return read(receipt)
    r={"case":case,"kind":kind,"level":f"L{level}" if kind=="A" else None,"status":"FAIL","started_at":now(),"scene":str(scene)}
    output=folder/("rerender.mp4" if kind=="A" and level==0 else "proxy.mp4")
    tmp=folder/"render.partial.mp4";rows=[];cam=[];targets=[];raws=[]
    start=time.perf_counter();server=SceneServer(scene)
    proc=None
    try:
        with sync_playwright() as pw:
            ts=time.perf_counter();browser,page,canvas,errs=open_page(pw,server)
            page.evaluate("({level,hide})=>window.__E1.beginRender(level,hide)",{"level":level,"hide":hide})
            r["setup_seconds"]=time.perf_counter()-ts
            def capture(i):
                t=time.perf_counter()
                page.evaluate("async t=>{await window.reconstruction.seek(t)}",i/FPS)
                if errs:raise RuntimeError("; ".join(errs))
                data=page.evaluate("""()=>({stats:window.__E1.last,camera:typeof window.reconstruction.getCameraState==='function'?window.reconstruction.getCameraState():null,target:typeof window.reconstruction.getTargetState==='function'?window.reconstruction.getTargetState():null})""")
                if not data["stats"] or not data["stats"]["restore_pose_ok"]:raise ValueError("Runtime hook missing or failed to restore original pose")
                raw=canvas.screenshot(timeout=120000)
                with Image.open(io.BytesIO(raw)) as im:
                    if im.size!=(WIDTH,HEIGHT):raise ValueError(f"Unexpected canvas size {im.size}")
                data["stats"]["capture_wall_seconds"]=time.perf_counter()-t
                return raw,data
            tq=time.perf_counter();first,_=capture(0);capture(FRAMES-1);again,_=capture(0)
            if first!=again:raise ValueError("seek nondeterminism: first and out-of-order repeated first PNG differ")
            r["qa_seconds"]=time.perf_counter()-tq
            # Only actual 124-frame rendering+encoding window is used for relative speed.
            t0=time.perf_counter()
            proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-vcodec","png","-framerate",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","1",str(tmp)],stdin=subprocess.PIPE)
            idx=set(round((FRAMES-1)*f) for f in (0,.25,.5,.75,1))
            for i in range(FRAMES):
                raw,d=capture(i);proc.stdin.write(raw);row=d["stats"];row["frame"]=i;rows.append(row)
                cam.append({"frame":i,"time":i/FPS,"camera":d["camera"],"camera_hash":row["camera_hash"],"pose_hash":row["pose_hash"]})
                if d["target"] is not None:targets.append(d["target"])
                if i in idx:raws.append((i/FPS,raw))
                if i==0 and kind=="B":
                    ref=X/"artifacts/proxies/B/reference.png"
                    # The target is offscreen and first frame is identical across all bins.
                    if ref.exists():
                        if ref.read_bytes()!=raw:raise ValueError("B first-frame no-leak reference drift")
                    else:
                        temp=ref.with_name(f"reference-{os.getpid()}.partial")
                        temp.write_bytes(raw);temp.replace(ref)
                if (i+1)%31==0:print(kind,case,level,"frame",i+1,flush=True)
            proc.stdin.close();assert proc.wait()==0,"ffmpeg encoding failed"
            r["render_wall_seconds"]=time.perf_counter()-t0
            page.evaluate("window.__E1.end()");browser.close()
        check_video(tmp)
        if kind=="A" and level>0:
            base=read(X/"artifacts/proxies/A"/case/"L0/pose_camera.json")
            # All original transforms, visibility and camera world+projection matrices
            # must match bit-for-bit after 1e-6 numeric quantization.
            if cam!=base:
                mismatch=[i for i,(a,b) in enumerate(zip(cam,base)) if a!=b]
                raise ValueError(f"Original camera/scene pose changed vs L0 in frames {mismatch[:12]}")
            r["canonical_pose_camera_match"]="PASS"
        else:r["canonical_pose_camera_match"]="L0" if kind=="A" else "synthetic"
        tmp.replace(output);r["video"]=probe(output);r["stats"]=aggregate(rows)
        write(folder/"frame_stats.json",rows);write(folder/"pose_camera.json",cam)
        if targets:
            assert len(targets)==FRAMES;write(folder/"target_trajectory.json",targets)
        make_sheet(raws,folder/"preview.png")
        r["status"]="PASS";r["check_video"]="PASS";r["restore_pose_pass_frames"]=sum(z["restore_pose_ok"] for z in rows)
        print(kind,case,level,"PASS",r["render_wall_seconds"],r["stats"]["after"],flush=True)
    except Exception as e:
        r["error"]=record_error(e);print(r["error"]["traceback"],flush=True)
        if rows:write(folder/"partial_frame_stats.json",rows)
    finally:
        if proc and proc.poll() is None:
            proc.terminate();proc.wait()
        server.close();r["total_seconds"]=time.perf_counter()-start;r["finished_at"]=now();write(receipt,r)
    return r
def main():
    p=argparse.ArgumentParser();p.add_argument("--kind",choices=["A","B"],required=True);p.add_argument("--case",required=True);p.add_argument("--level",type=int,choices=range(4))
    a=p.parse_args();scene=stage(a.case,a.kind)
    if a.kind=="A":
        inv=inventory(a.case,scene)
        levels=list(range(4)) if a.level is None else [a.level]
        for level in levels:
            result=render(a.case,"A",scene,level,inv["hide_paths"])
            if result["status"]!="PASS":return 1
    else:
        if render(a.case,"B",scene,0,[])["status"]!="PASS":return 1
    return 0
if __name__=="__main__":raise SystemExit(main())

