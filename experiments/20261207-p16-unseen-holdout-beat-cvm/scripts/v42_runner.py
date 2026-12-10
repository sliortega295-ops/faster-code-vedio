"""CPU-only v4 validation, preview and proxy rendering. Zero executable model code."""
from common import *
from ir_v42 import lower,CompilerError
from bam_runner import tok,compact,sheet
import argparse,threading,secrets,io,base64
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright

class V4Server:
    def __init__(self):
        self.token=secrets.token_urlsafe(24);context=self
        files={"/":(b'<!doctype html><html><body style="margin:0"><canvas></canvas><script type="module" src="/runtime.js"></script></body></html>',"text/html"),
          "/runtime.js":((X/"scripts/bam4d_v42_runtime.js").read_bytes(),"text/javascript"),"/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*x):pass
            def do_GET(self):
                if self.headers.get("X-BAM-Token")!=context.token or self.path not in files:self.send_error(403);return
                b,t=files[self.path];self.send_response(200);self.send_header("Content-Type",t);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
        self.s=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
    def close(self):self.s.shutdown();self.s.server_close();self.th.join()

def browser(pw,server):
    b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
    p=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-BAM-Token":server.token})
    errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
    p.route("**/*",lambda z:z.continue_() if z.request.url.startswith(server.origin+"/") else z.abort())
    p.goto(server.origin+"/",wait_until="load",timeout=120000);p.wait_for_function("()=>!!window.BAM4",timeout=120000)
    return b,p,errors

def diag(errors):
    # Make the hard compiler, direction and actual visibility evidence first.
    def pri(e):
        code=e.get("code","")
        return 0 if code.startswith(("unknown","reserved","lower","compile","directional_screen","event_signal")) else 1 if code.startswith(("diameter","occlusion","layout","event","framing48","contrast","rgb_contrast")) else 2
    errors=sorted(errors,key=pri);out=[]
    keep={"code","id","ids","subjects","event","requirement","message","reason","f","want","diameter","d","signed_px","raw_signed_px","direction","response_frames","readable_change_frames","occ","ratio","top","bottom","template","members","part","valid_parts","match_fraction","median_rgb_l2","border_margin","bbox_px","distance","size"}
    for e in errors:
        row={k:v for k,v in e.items() if k in keep}
        for k in ("message","reason","want"):
            if isinstance(row.get(k),str):row[k]=row[k][:160]
        z={"errors":out+[row],"omitted":max(0,len(errors)-len(out)-1)}
        if tok(compact(z))<290:out.append(row)
        if len(out)>=8:break
    z={"errors":out,"omitted":len(errors)-len(out)}
    assert tok(compact(z))<300
    return z

def qa_preview(p,out,frames=(0,41,82,123)):
    a=p.evaluate("x=>window.BAM4.qa(x)",list(frames));qa=[z["qa"] for z in a]
    assert all(z["pose_equal"] and z["id_mask_equal"] for z in qa)
    sheet([(f,base64.b64decode(z["png"],validate=True)) for f,z in zip(frames,a)],out/"preview.png")
    # Full RGB, independently measured (not the nominal color palette).
    # Use median across observable samples; lack of a foreground/background
    # boundary is unmeasured rather than automatically failing.
    by={}
    for z in qa:
        for c in z["contrast"]:
            by.setdefault(c["id"],[]).append(c["median_rgb_l2"])
    import statistics
    contrast=[{"id":k,"median_rgb_l2":statistics.median(v),"sampled_frames":len(v)} for k,v in by.items()]
    issues=[dict(code="rgb_contrast:"+z["id"],**z,want=55,reason="actual RGB edge contrast; preserve a distinguishable foreground silhouette") for z in contrast if z["median_rgb_l2"]<55]
    result={"all_pose_equal":True,"all_id_mask_equal":True,"frames":qa,"actual_rgb_contrast":contrast,"contrast_issues":issues,"mode":"unchanged Color-ID + neutral finite ground reference + foreground-only Lambert procedural texture/no shadows/PBR"}
    write(out/"rgb_qa.json",result)
    return result,issues

def run(inv,plan,out,preview=True):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);started=time.perf_counter()
    r={"status":"FAIL","compile_ok":False,"gate_pass":False,"started_at":now(),"inventory_sha256":canonical(inv),"plan_sha256":canonical(plan)}
    server=None
    try:
        st=time.perf_counter();ir,meta=lower(inv,plan);r["lower_seconds"]=time.perf_counter()-st
        write(out/"pre_camera_ir.json",ir);write(out/"lower_meta.json",meta)
        server=V4Server()
        with sync_playwright() as pw:
            b,p,errors=browser(pw,server)
            try:
                z=p.evaluate("i=>window.BAM.compile(i)",ir);r["compile"]=z
                if not z["ok"]:
                    r.update(status="INVALID_IR",diagnostics=diag(z["errors"]));return r
                r["compile_ok"]=True
                st=time.perf_counter();fit=p.evaluate("i=>window.BAM4.fit(i)",meta["camera_intent"]);r["camera_seconds"]=time.perf_counter()-st;ir["camera"]=fit["camera"]
                write(out/"lowered_ir.json",ir);write(out/"camera_fit.json",fit)
                w=p.evaluate("window.BAM.world()");proj=p.evaluate("window.BAM.projection()")
                ex=p.evaluate("z=>window.BAM4.extended(z.meta,z.world,z.projection)",{"meta":meta,"world":w,"projection":proj})
                write(out/"world_full.json",w);write(out/"projection_full.json",proj);write(out/"extended.json",ex)
                qa=None;rgbissues=[]
                if preview:qa,rgbissues=qa_preview(p,out)
                r.update(status="PASS",world_pass=w["pass"],projection_pass=proj["pass"],dual_pass=w["pass"] and proj["pass"],extended_pass=ex["pass"],rgb_contrast_pass=not rgbissues if preview else None,
                    gate_pass=w["pass"] and proj["pass"] and ex["pass"] and not rgbissues,world_failed=w["failed_groups"],projection_failed=proj["failed_groups"],extended_failed=ex["failed_groups"],rgb_failed=len(rgbissues),world_seconds=w["wall_seconds"],projection_seconds=proj["wall_seconds"],extended_seconds=ex["wall_seconds"],safe_margin=proj["safe_margin_score"],requirement_coverage=ex["requirement_coverage"],contract_audit=ex.get("contract_audit",[]),inventory_warnings=meta.get("inventory_warnings",[]),
                    observed_event_onsets=ex.get("observed_event_onsets",{}),border_margins=ex.get("border_margins",[]),environment_audit=meta.get("environment_audit"),spatial=proj["spatial"],events=proj["events"],camera_fit=fit,directional_measures=[m for m in ex["measures"] if "direction_min_px" in m],fitted_ir={"path":str(out/"lowered_ir.json"),"sha256":sha(out/"lowered_ir.json")},rgb_qa={"path":str(out/"rgb_qa.json"),"sha256":sha(out/"rgb_qa.json")} if qa else None)
                r["diagnostics"]=diag(w["errors"]+proj["errors"]+ex["errors"]+rgbissues)
                if preview:r["preview"]={"path":str(out/"preview.png"),"sha256":sha(out/"preview.png")}
                if errors:raise RuntimeError("Browser errors: "+"; ".join(errors)[:800])
            finally:b.close()
    except Exception as e:
        data_invalid=isinstance(e,CompilerError) or "no visible primary geometry to frame" in str(e)
        r.update(status="INVALID_IR" if not r["compile_ok"] or data_invalid else "FAIL",gate_pass=False,error=err(e))
        if data_invalid:r["compile_ok"]=False
        q=e.diagnostic if isinstance(e,CompilerError) else {"code":"lower_or_runtime","message":str(e)[:200]}
        r["diagnostics"]=diag([q])
    finally:
        if server:server.close()
        r.update(wall_seconds=time.perf_counter()-started,finished_at=now());write(out/"validation.json",r)
    return r

def render(ir_path,out,mode):
    ir_path=Path(ir_path);out=Path(out);out.mkdir(parents=True,exist_ok=True);start=time.perf_counter();server=None;pr=None
    z={"status":"FAIL","ir_sha256":sha(ir_path),"started_at":now()}
    try:
        server=V4Server()
        with sync_playwright() as pw:
            b,p,errs=browser(pw,server)
            try:
                comp=p.evaluate("i=>window.BAM.compile(i)",read(ir_path));assert comp["ok"],comp
                p.evaluate("window.BAM4.initEvents()")
                a=p.evaluate("idx=>window.BAM4.frames(idx)",[0,123,0]);assert a[0]==a[2],"nonstateless seek"
                if mode=="review":
                    indices=[0,18,35,53,70,88,105,123];raw=p.evaluate("idx=>window.BAM4.frames(idx)",indices);rs=[]
                    for f,png in zip(indices,raw):
                        a=out/f"f{f:03d}.png";a.write_bytes(base64.b64decode(png,validate=True));rs.append({"frame":f,"path":str(a),"sha256":sha(a)})
                    z.update(status="PASS",frames=rs,fitted_ir_sha256=sha(ir_path),deterministic_seek=True)
                else:
                    tmp=out/"proxy.partial.mp4";dest=out/"proxy.mp4"
                    t=time.perf_counter();pr=subprocess.Popen([str(D/"tools/bin/ffmpeg"),"-v","error","-y","-f","image2pipe","-vcodec","png","-framerate","24","-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2","-crf","19",str(tmp)],stdin=subprocess.PIPE)
                    for st in range(0,FRAMES,8):
                        for png in p.evaluate("idx=>window.BAM4.frames(idx)",list(range(st,min(st+8,FRAMES)))):pr.stdin.write(base64.b64decode(png,validate=True))
                    pr.stdin.close();assert pr.wait(timeout=120)==0;z["render_seconds"]=time.perf_counter()-t
                    from cvm import check_video
                    check_video(tmp);tmp.replace(dest);v=probe(dest);check_shape(v);assert v["audio_streams"]==0
                    z.update(status="PASS",proxy=v,check_video="PASS",deterministic_seek=True)
                assert not errs,errs
            finally:b.close()
    except Exception as e:z.update(status="FAIL",error=err(e));print(z["error"]["traceback"],flush=True)
    finally:
        if pr and pr.poll() is None:pr.terminate();pr.wait()
        if server:server.close()
        z.update(wall_seconds=time.perf_counter()-start,finished_at=now());write(out/"render.json",z)
    return z

def main():
    a=argparse.ArgumentParser();a.add_argument("--inventory",type=Path);a.add_argument("--plan",type=Path);a.add_argument("--ir",type=Path);a.add_argument("--out",type=Path,required=True);a.add_argument("--mode",choices=("validate","review","render"),default="validate");a.add_argument("--no-preview",action="store_true");a=a.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" ,"CPU only"
    z=run(read(a.inventory),read(a.plan),a.out,not a.no_preview) if a.mode=="validate" else render(a.ir,a.out,a.mode)
    print(json.dumps({k:z.get(k) for k in ("status","compile_ok","gate_pass","world_pass","projection_pass","extended_pass","diagnostics","wall_seconds","error")},ensure_ascii=False),flush=True)
    return int(z["status"]=="FAIL")
if __name__=="__main__":raise SystemExit(main())
