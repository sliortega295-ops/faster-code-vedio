"""Render only inside the pre-established Landlock/seccomp CVM sandbox.
The host never executes generated JS directly. No GPU use or external inputs.
"""
from common import *
import shutil,signal
from cvm import check_video
def render(source,folder):
    folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=True);w=folder/"workspace";w.mkdir(exist_ok=True)
    for n in ("case","vendor"):(w/n).mkdir(exist_ok=True)
    (w/"case/index.html").write_text('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0"><script type="module" src="./main.js"></script></body></html>')
    (w/"case/main.js").write_text(source)
    shutil.copyfile(X/"artifacts/vendor/three.module.js",w/"vendor/three.module.js")
    write(w/"settings.json",dict(width=960,height=544,fps=24,frames=124))
    cmd=[sys.executable,str(X/"scripts/restricted_exec.py"),"--workspace",str(w),"--mode","cvm","--",sys.executable,str(X/"scripts/cvm_render_guard.py"),"video","--scene",str(w)]
    t=time.perf_counter();r={"status":"FAIL","started_at":now(),"source_sha256":sha(w/"case/main.js"),"compile_ok":False}
    try:
        with (folder/"render.log").open("w") as f:
            p=subprocess.Popen(cmd,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
            try:rc=p.wait(timeout=360)
            except subprocess.TimeoutExpired:
                from gpu_helpers import stop_child
                stop_child(p);raise RuntimeError("sandbox render timeout")
        if rc!=0:raise RuntimeError("sandbox renderer exit "+str(rc))
        out=w/"case/reconstruction.mp4";check_video(out);r["compile_ok"]=True
        dst=folder/"proxy.mp4";shutil.copyfile(out,dst)
        r.update(status="PASS",proxy=probe(dst),preview={"path":str(w/"preview.png"),"sha256":sha(w/"preview.png")})
    except Exception as e:r["error"]=err(e)
    r.update(wall_seconds=time.perf_counter()-t,finished_at=now(),dual_ruler=None,dual_ruler_reason="raw procedural code has no declared IR entities/events; not applicable")
    write(folder/"render.json",r);return r
if __name__=="__main__":
    import sys,argparse
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    z=render(a.source.read_text(),a.out);print(z["status"],z.get("error"),flush=True);raise SystemExit(int(z["status"]!="PASS"))
else:import sys
