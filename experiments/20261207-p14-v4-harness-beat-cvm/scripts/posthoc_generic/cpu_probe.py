"""CPU-only regression tests of isolated candidate; no P14 benchmark arm rerun."""
from common import *
import base64,copy,hashlib,threading,io
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from ir_v4_norm import lower as frozen_lower
from candidate import lower,temporal,plane_axis,CompilerError
from v4_runner import browser
HERE=Path(__file__).parent
OUT=X/"reports/posthoc_generic_cpu"
FIG=X/"artifacts/figures/posthoc_generic_cpu"
def runtime_source():
    a=(X/"scripts/bam4d_v4_runtime.js").read_text()
    old='if(type==="plane"){g=new THREE.PlaneGeometry(1,1);g.rotateX(-Math.PI/2);}'
    new="""if(type==="plane"){
    // Size is always [width,height,depth]. The narrow unique axis is normal.
    const d=[x,y,z],a=[0,1,2].sort((i,j)=>d[i]-d[j]);
    if(d[a[0]]>0.2*d[a[1]])throw Error("ambiguous_planarity: declare a unique thin normal axis");
    if(a[0]===2)g=new THREE.PlaneGeometry(x,y);
    else if(a[0]===1){g=new THREE.PlaneGeometry(x,z);g.rotateX(-Math.PI/2);}
    else {g=new THREE.PlaneGeometry(z,y);g.rotateY(Math.PI/2);}
    g.computeBoundingBox();return g;
  }"""
    assert a.count(old)==1
    b=a.replace(old,new)
    old='''const ftex=tex.clone();ftex.needsUpdate=true;const repeats=clamp(2000/Math.max(.7,scale*.8),1,1000);ftex.repeat.set(repeats,repeats);'''
    assert b.count(old)==1;b=b.replace(old,'// Ambient floor stays neutral: no screen-dominating periodic map.')
    old='map:ftex,side:THREE.DoubleSide'
    assert b.count(old)==1;b=b.replace(old,'side:THREE.DoubleSide')
    probe="""
window.P14Probe={
 bounds:s=>geometry("plane",s).boundingBox.getSize(new THREE.Vector3()).toArray(),
 mask:()=>Array.from(v4Mask(0)),
 frame:()=>v4Render(0).png
};
"""
    (HERE/"bam4d_candidate.js").write_text(b)
    return a+probe,b+probe
class Server:
    def __init__(self,code):
        self.token="p14-cpu-only";context=self
        files={"/":(b'<!doctype html><html><body style="margin:0"><canvas></canvas><script type="module" src="/runtime.js"></script></body></html>',"text/html"),
               "/runtime.js":(code.encode(),"text/javascript"),"/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                if self.headers.get("X-BAM-Token")!=context.token or self.path not in files:self.send_error(403);return
                b,t=files[self.path];self.send_response(200);self.send_header("Content-Type",t);self.end_headers();self.wfile.write(b)
        self.s=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.th=threading.Thread(target=self.s.serve_forever,daemon=True);self.th.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
    def close(self):self.s.shutdown();self.s.server_close();self.th.join()
def sample_case():
    iv={"entities":[{"id":"a","label":"test object A","role":"hero","shape":"sphere","size":[1,1,1],"color":"red"},{"id":"b","label":"test object B","role":"hero","shape":"box","size":[.8,1.2,.8],"color":"blue"}],"requirements":[{"id":"hold","kind":"hold","subjects":["a","b"],"description":"hold both distinct objects"}]}
    pl={"placements":[{"id":"a","pos":[-1,.5,0],"support":"ground"},{"id":"b","pos":[1,.6,0],"support":"ground"}],"tracks":[],"layout":[],"events":[{"id":"hold","kind":"hold","subjects":["a","b"],"requirement":"hold","start":0,"end":5.16,"after":"none"}],"environment":{"ground":True,"ground_color":"tan","background":"gray"},"camera":{"intent":"fixed","view":"three_quarter"}}
    return iv,pl
def compile_render(code,ir,label):
    s=Server(code)
    try:
        with sync_playwright() as pw:
            b,p,es=browser(pw,s)
            try:
                bounds=[]
                for dims in ([3,2,.05],[3,.05,2],[.05,2,3],[1,1,1]):
                    try:bounds.append({"size":dims,"extent":p.evaluate("s=>P14Probe.bounds(s)",dims)})
                    except Exception as ex:bounds.append({"size":dims,"error":str(ex)[:200]})
                c=p.evaluate("ir=>BAM.compile(ir)",ir);assert c["ok"],c
                p.evaluate("BAM4.initEvents()")
                raw=base64.b64decode(p.evaluate("P14Probe.frame()"));(FIG/(label+".png")).write_bytes(raw)
                mask=np.asarray(p.evaluate("P14Probe.mask()"),dtype=np.uint8).reshape(HEIGHT//2,WIDTH//2,4)
                # Color-ID readPixels is bottom-up. Screenshot is top-down.
                im=np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
                assert not es,es
                return bounds,im,mask
            finally:b.close()
    finally:s.close()
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    OUT.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
    iv,pl=sample_case();a,meta=frozen_lower(iv,pl)
    b,m=lower(iv,pl);assert "after" not in m["events"][0] and m["prospective_contract_audit"]
    # A legitimate event really named "none" must not be erased.
    q=copy.deepcopy(pl);q["events"].append({**q["events"][0],"id":"none"});c,_=temporal(q,iv);assert c["events"][0]["after"]=="none"
    tests=[{"name":"optional_after_sentinel","status":"PASS","original_after":meta["events"][0]["after"],"normalized_changes":m["prospective_contract_audit"],"real_event_id_preserved":True}]
    ghost=copy.deepcopy(iv);ghost["entities"].append({"id":"unused","label":"unused template-shaped body","role":"hero","shape":"box","size":[1,1,1]})
    old,_=frozen_lower(ghost,pl);assert any(x["id"]=="unused" for x in old["objects"])
    try:lower(ghost,pl);raise AssertionError("unbound actor not rejected")
    except CompilerError as e:
        assert e.diagnostic["code"]=="unbound_foreground_actor";tests.append({"name":"unbound_foreground_diagnostic","status":"PASS","old_rendered_extra_actor":True,"candidate_error":e.diagnostic})
    amb=copy.deepcopy(iv);amb["entities"][0]["shape"]="plane"
    try:lower(amb,pl);raise AssertionError("ambiguous plane accepted")
    except CompilerError as e:
        assert e.diagnostic["code"]=="ambiguous_planarity";tests.append({"name":"ambiguous_surface_rejected","status":"PASS","candidate_error":e.diagnostic})
    enc=copy.deepcopy(iv);enc["entities"][0].update(shape="container",size=[2,2,2]);enc["entities"][1].update(shape="sphere",size=[.3,.3,.3])
    ep=copy.deepcopy(pl);ep["placements"]=[{"id":"a","pos":[0,1,0],"support":"ground"},{"id":"b","pos":[0,1,0],"support":"free"}]
    old,_=frozen_lower(enc,ep);before=[x["pos"] for x in old["objects"]]
    try:lower(enc,ep);raise AssertionError("destructive containment not reported")
    except CompilerError as e:
        assert e.diagnostic["code"]=="ambiguous_containment_changed";ep["placements"][1]["inside"]="a";after,_=lower(enc,ep);ap=[x["pos"] for x in after["objects"]];assert abs(ap[0][0]-ap[1][0])<1.e-6
        tests.append({"name":"containment_preservation_contract","status":"PASS","old_lowered_positions":before,"candidate_error":e.diagnostic,"explicit_inside_positions":ap})
    # Fixed synthetic camera and identical geometry. Compare actual CPU WebGL
    # renders/masks, not synthetic pixel arrays.
    a["camera"]={"mode":"orthographic","pos":[0,3,7],"target":[0,.55,0],"span":4}
    src,fix=runtime_source();bo,r0,m0=compile_render(src,a,"measured_runtime");bn,r1,m1=compile_render(fix,a,"candidate_runtime")
    assert np.allclose(bn[0]["extent"],[3,2,0],atol=1e-6) and np.allclose(bn[1]["extent"],[3,0,2],atol=1e-6) and np.allclose(bn[2]["extent"],[0,2,3],atol=1e-6) and "error" in bn[3]
    assert bo[0]["extent"][1]<1e-6
    tests.append({"name":"actual_threejs_plane_extent","status":"PASS","old":bo,"candidate":bn})
    assert np.array_equal(m0,m1)
    fg=np.repeat(np.repeat(np.any(m0[::-1,:,:3]!=0,axis=2),2,axis=0),2,axis=1)
    fg[1:-1,1:-1]&=fg[:-2,1:-1]&fg[2:,1:-1]&fg[1:-1,:-2]&fg[1:-1,2:]
    bg=~fg;bg[:HEIGHT//2]=False
    mask=bg[:,1:]&bg[:,:-1]
    def variation(r):return float(np.abs(np.diff(r.astype(float),axis=1))[mask].mean())
    d0,d1=variation(r0),variation(r1);fr=float(np.abs(r0.astype(float)-r1.astype(float))[fg].mean())
    assert d1<d0 and fr<3.0
    tests.append({"name":"actual_rgb_background_texture_reduction","status":"PASS","rgb_horizontal_bg_variation_before":d0,"rgb_horizontal_bg_variation_after":d1,"foreground_mean_absolute_rgb_change":fr,"full_id_mask_sha256":hashlib.sha256(m0.tobytes()).hexdigest(),"id_mask_byte_equal":True,"same_camera_and_geometry":True})
    write(OUT/"receipt.json",{"status":"PASS","gpu_used":False,"scope":"prospective isolated generic compiler/runtime; NOT used for measured P14 videos/scores","tests":tests,"candidate_runtime_sha256":sha(HERE/"bam4d_candidate.js"),"candidate_compiler_sha256":sha(HERE/"candidate.py"),"at":now()})
    print("POSTHOC CPU",[(t["name"],t["status"]) for t in tests],flush=True)
if __name__=="__main__":main()
