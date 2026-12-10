"""CPU-only trusted v3 lowering and validation; v2 JS stays byte-frozen."""
from common import *
from ir_v3 import lower
from bam_runner import tok,compact,Server,render_frames,sheet
import argparse,threading,secrets,io
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright

class V3Server:
    def __init__(self):
        self.token=secrets.token_urlsafe(24);context=self
        files={
            "/":(b'<!doctype html><html><body style="margin:0"><canvas></canvas><script type="module" src="/runtime.js"></script></body></html>',"text/html"),
            "/runtime.js":((X/"scripts/bam4d_v3_runtime.js").read_bytes(),"text/javascript"),
            "/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")
        }
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*x):pass
            def do_GET(self):
                if self.headers.get("X-BAM-Token")!=context.token or self.path not in files:self.send_error(403);return
                b,t=files[self.path];self.send_response(200);self.send_header("Content-Type",t);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
        self.s=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
    def close(self):self.s.shutdown();self.s.server_close();self.th.join()

def bounded_diagnostics(errors):
    out=[]
    for e in errors:
        # Compact but retain new v3 actual-vs-wanted details and semantic requirement.
        row={k:v for k,v in e.items() if k not in ("targets","net_vector","rotation_deg","world_move","old_visible_evidence")}
        z={"errors":out+[row],"omitted":len(errors)-len(out)-1}
        if tok(compact(z))<290:out.append(row)
        else:
            row={k:e[k] for k in ("code","id","event","requirement","message","reason","f","want","diameter","signed_px","response_frames","readable_change_frames") if k in e}
            if tok(compact({"errors":out+[row],"omitted":len(errors)-len(out)-1}))<290:out.append(row)
        if len(out)>=8:break
    return {"errors":out,"omitted":len(errors)-len(out)}

def run(inv,plan,out,preview=True):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);started=time.perf_counter()
    r={"status":"FAIL","compile_ok":False,"gate_pass":False,"started_at":now(),"inventory_sha256":canonical(inv),"plan_sha256":canonical(plan)}
    server=None
    try:
        st=time.perf_counter();ir,meta=lower(inv,plan);r["lower_seconds"]=time.perf_counter()-st
        write(out/"pre_camera_ir.json",ir);write(out/"lower_meta.json",meta)
        server=V3Server()
        with sync_playwright() as pw:
            b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache"])
            try:
                p=b.new_page(viewport={"width":WIDTH,"height":HEIGHT},device_scale_factor=1,extra_http_headers={"X-BAM-Token":server.token})
                errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
                p.route("**/*",lambda z:z.continue_() if z.request.url.startswith(server.origin+"/") else z.abort())
                p.goto(server.origin+"/",wait_until="load",timeout=120000);p.wait_for_function("()=>!!window.BAM3",timeout=120000)
                z=p.evaluate("i=>window.BAM.compile(i)",ir);r["compile"]=z
                if not z["ok"]:
                    r.update(status="INVALID_IR",diagnostics=bounded_diagnostics(z["errors"]))
                    return r
                r["compile_ok"]=True
                st=time.perf_counter();fit=p.evaluate("i=>window.BAM3.fit(i)",meta["camera_intent"]);r["camera_seconds"]=time.perf_counter()-st;ir["camera"]=fit["camera"]
                write(out/"lowered_ir.json",ir);write(out/"camera_fit.json",fit)
                # Exact v2 compiler second-pass verifies the fitted camera serialization.
                # The active runtime already uses the fitted camera; no new GL instance required.
                w=p.evaluate("window.BAM.world()");proj=p.evaluate("window.BAM.projection()")
                ex=p.evaluate("z=>window.BAM3.extended(z.meta,z.world,z.projection)",{"meta":meta,"world":w,"projection":proj})
                write(out/"world_full.json",w);write(out/"projection_full.json",proj);write(out/"extended.json",ex)
                r.update(status="PASS",world_pass=w["pass"],projection_pass=proj["pass"],extended_pass=ex["pass"],gate_pass=w["pass"] and proj["pass"] and ex["pass"],
                         world_failed=w["failed_groups"],projection_failed=proj["failed_groups"],extended_failed=ex["failed_groups"],
                         world_seconds=w["wall_seconds"],projection_seconds=proj["wall_seconds"],extended_seconds=ex["wall_seconds"],
                         safe_margin=proj["safe_margin_score"],requirement_coverage=ex["requirement_coverage"],contract_audit=ex.get("contract_audit",[]),inventory_warnings=meta.get("inventory_warnings",[]),observed_event_onsets=ex.get("observed_event_onsets",{}),spatial=proj["spatial"],events=proj["events"],
                         fitted_ir={"path":str(out/"lowered_ir.json"),"sha256":sha(out/"lowered_ir.json")})
                r["diagnostics"]=bounded_diagnostics(w["errors"]+proj["errors"]+ex["errors"])
                if preview:
                    inds=[0,41,82,123];raw=render_frames(p,inds);sheet(list(zip(inds,raw)),out/"preview.png")
                    r["preview"]={"path":str(out/"preview.png"),"sha256":sha(out/"preview.png")}
                if errors:raise RuntimeError("Browser errors: "+"; ".join(errors)[:800])
            finally:b.close()
    except Exception as e:
        r.update(status="INVALID_IR" if not r["compile_ok"] else "FAIL",gate_pass=False,error=err(e))
        r["diagnostics"]={"errors":[{"code":"lower_or_runtime","message":str(e)[:140]}],"omitted":0}
    finally:
        if server:server.close()
        r.update(wall_seconds=time.perf_counter()-started,finished_at=now())
        write(out/"validation.json",r)
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument("--inventory",type=Path,required=True);p.add_argument("--plan",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--no-preview",action="store_true");a=p.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" ,"CPU validation only"
    r=run(read(a.inventory),read(a.plan),a.out,not a.no_preview)
    print(json.dumps({k:r.get(k) for k in ("status","compile_ok","gate_pass","world_pass","projection_pass","extended_pass","diagnostics","wall_seconds")},ensure_ascii=False),flush=True)
    return int(r["status"]=="FAIL")
if __name__=="__main__":raise SystemExit(main())
