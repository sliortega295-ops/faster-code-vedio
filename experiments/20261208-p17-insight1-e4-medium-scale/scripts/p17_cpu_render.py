"""CPU SwiftShader renderer; exact frozen IR + scene-neutral visual overlay.
All 124 RGB frames timed, then a separate all-frame mask/pose audit; no GPU."""
from common import *
import argparse,base64,threading,secrets,io,random,statistics,fcntl
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np
SAMPLES=[0,18,35,53,70,88,105,123]
THRESH={"pbr_fg_abs_luma":.5,"changed_pixels_min":64,"shadow_dark_delta_luma":4.,"texture_fg_abs_rgb":.3,"texture_bg_abs_rgb":.3,"off_region_max_abs_rgb":.05,"contrast_ratio_max":.65}
class Server:
 def __init__(self):
  context=self;self.token=secrets.token_urlsafe(24)
  self.module=(X/"scripts/bam4d_v42_runtime.js").read_bytes()+b"\n"+(X/"scripts/p17_visual_extension.js").read_bytes()
  files={"/":(b'<html><body style="margin:0"><canvas></canvas><script type="module" src="/runtime.js"></script></body></html>',"text/html"),"/runtime.js":(self.module,"text/javascript"),"/three.module.js":((X/"artifacts/vendor/three.module.js").read_bytes(),"text/javascript")}
  class H(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_GET(self):
    if self.headers.get("X-P17-Token")!=context.token or self.path not in files:self.send_error(403);return
    d,t=files[self.path];self.send_response(200);self.send_header("Content-Type",t);self.send_header("Content-Length",str(len(d)));self.end_headers();self.wfile.write(d)
  self.s=ThreadingHTTPServer(("127.0.0.1",0),H);self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start();self.origin=f"http://127.0.0.1:{self.s.server_port}"
 def close(self):self.s.shutdown();self.s.server_close();self.t.join()
def browser(pw,server):
 b=pw.chromium.launch(args=["--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking","--disable-gpu-shader-disk-cache","--renderer-process-limit=1"])
 p=b.new_page(viewport={"width":W,"height":H},device_scale_factor=1,extra_http_headers={"X-P17-Token":server.token})
 errors=[];p.on("pageerror",lambda e:errors.append(str(e)));p.route("**/*",lambda z:z.continue_() if z.request.url.startswith(server.origin+"/") else z.abort())
 p.goto(server.origin+"/",wait_until="load",timeout=120000);p.wait_for_function("()=>!!window.P17",timeout=120000)
 return b,p,errors
def png_write(p,s):p.write_bytes(base64.b64decode(s,validate=True))
def region_erode(a):
 # +/- two full-resolution pixel boundary exclusion, no dependency on OpenCV.
 x=a.copy()
 for i in (-2,-1,1,2):
  x &= np.roll(a,i,axis=0)&np.roll(a,i,axis=1)
 x[:2]=False;x[-2:]=False;x[:,:2]=False;x[:,-2:]=False
 return x
def sample_arr(d,f):
 x=np.array(Image.open(d/f"rgb_{f:03d}.png").convert("RGB"),np.float32)
 return x
def mask_arr(d,f):
 a=np.array(Image.open(d/f"id_{f:03d}.png").convert("RGB"),np.int32)
 return a[:,:,0]+256*a[:,:,1]+65536*a[:,:,2]
def edge_contrast(x,ids,fgids):
 # Sample exact ID boundaries 2 half-resolution cells apart, inset so
 # multisampled boundary pixels are not confused with contrast.
 a=x[1::2,1::2,:];vals=[];inter=[]
 for ax in (0,1):
  take=lambda z,b,e: z[b:e] if ax==0 else z[:,b:e]
  il,ir=take(ids,0,-3),take(ids,3,None)
  ia,ib=take(ids,1,-2),take(ids,2,-1)
  fa=np.isin(il,fgids);fb=np.isin(ir,fgids)
  ok=(il!=ir)&(il==ia)&(ir==ib)
  dist=np.linalg.norm(take(a,0,-3)-take(a,3,None),axis=2)
  vals.extend(dist[ok&(fa!=fb)].tolist());inter.extend(dist[ok&fa&fb].tolist())
 return vals,inter
def manipulation(folder,init,arms):
 by={a["name"]:[] for a in arms};fgids=[x["id"] for x in init["ids"] if x["role"] in ("hero","group_part")]
 assert fgids
 accumulate={a["name"]:{"fg_abs_sum":0.,"fg_luma_abs_sum":0.,"fg_px":0,"bg_abs_sum":0.,"bg_px":0,"bg_changed":0,"fg_changed":0,"dark_px":0,"dark_luma_sum":0.,"nonbg_px":0,"edge":[],"inter":[],"fg_vs_A3_abs_sum":0.,"bg_vs_A3_abs_sum":0.,"bg_vs_A3_changed":0,"fg_vs_A3_changed":0,"bg_vs_A3_sq_sum":0.} for a in arms}
 for f in SAMPLES:
  ids=mask_arr(folder/"A0_base",f);fg=region_erode(np.isin(np.repeat(np.repeat(ids,2,0),2,1),fgids));bg=region_erode(np.isin(np.repeat(np.repeat(ids,2,0),2,1),[0,65534]))
  anygeom=region_erode((np.repeat(np.repeat(ids,2,0),2,1)!=0))
  assert fg.any() and bg.any(),(folder.name,f,"visible fg/bg")
  b=sample_arr(folder/"A0_base",f);a3=sample_arr(folder/"A3_tex_fg",f)
  luma=np.array([.2126,.7152,.0722],np.float32);bl=b@luma
  for a in arms:
   k=a["name"];x=sample_arr(folder/k,f);z=accumulate[k];d=np.abs(x-b).mean(2);d3=np.abs(x-a3).mean(2);ld=(x@luma)-bl
   e,i=edge_contrast(x,ids,fgids);z["edge"].extend(e);z["inter"].extend(i)
   z["fg_abs_sum"]+=float(d[fg].sum());z["fg_luma_abs_sum"]+=float(np.abs(ld[fg]).sum());z["fg_px"]+=int(fg.sum())
   z["bg_abs_sum"]+=float(d[bg].sum());z["bg_px"]+=int(bg.sum());z["bg_changed"]+=int((d[bg]>2).sum());z["fg_changed"]+=int((d[fg]>2).sum())
   z["dark_px"]+=int((ld[anygeom]<-THRESH["shadow_dark_delta_luma"]).sum());z["dark_luma_sum"]+=float(np.maximum(-ld[anygeom],0).sum());z["nonbg_px"]+=int(anygeom.sum())
   z["fg_vs_A3_abs_sum"]+=float(d3[fg].sum());z["bg_vs_A3_abs_sum"]+=float(d3[bg].sum());z["bg_vs_A3_changed"]+=int((d3[bg]>2).sum());z["fg_vs_A3_changed"]+=int((d3[fg]>2).sum());z["bg_vs_A3_sq_sum"]+=float((d3[bg]**2).sum())
 stats={}
 for a in arms:
  k=a["name"];z=accumulate[k]
  stats[k]={"fg_mean_abs_rgb_delta":z["fg_abs_sum"]/z["fg_px"],"fg_mean_abs_luma_delta":z["fg_luma_abs_sum"]/z["fg_px"],"bg_mean_abs_rgb_delta":z["bg_abs_sum"]/z["bg_px"],"fg_pixels":z["fg_px"],"bg_pixels":z["bg_px"],"fg_changed_pixels":z["fg_changed"],"bg_changed_pixels":z["bg_changed"],"shadow_darkened_pixels_4luma":z["dark_px"],"mean_shadow_luma_darkening":z["dark_luma_sum"]/max(z["nonbg_px"],1),"edge_contrast_mean_l2":float(np.mean(z["edge"])) if z["edge"] else None,"edge_samples":len(z["edge"]),"interobject_edge_mean_l2":float(np.mean(z["inter"])) if z["inter"] else None,"interobject_edge_samples":len(z["inter"]),"fg_abs_rgb_delta_vs_A3":z["fg_vs_A3_abs_sum"]/z["fg_px"],"bg_abs_rgb_delta_vs_A3":z["bg_vs_A3_abs_sum"]/z["bg_px"],"bg_rmse_vs_A3":(z["bg_vs_A3_sq_sum"]/z["bg_px"])**.5,"bg_changed_pixels_vs_A3":z["bg_vs_A3_changed"],"fg_changed_pixels_vs_A3":z["fg_vs_A3_changed"]}
 b=stats["A0_base"];p=stats["A1_pbr"];sh=stats["A2_shadow2048"];tf=stats["A3_tex_fg"];ta=stats["A4_tex_full"];lc=stats["A5_low_contrast"];heavy=stats["A6_heavy_keep20"]
 def ratio(k):
  return lc[k]/b[k] if b[k] is not None and b[k]>1e-6 and lc[k] is not None else None
 sr=ratio("edge_contrast_mean_l2");ir=ratio("interobject_edge_mean_l2")
 tests={"pbr_visible_luminance_change":p["fg_mean_abs_luma_delta"]>=THRESH["pbr_fg_abs_luma"] and p["fg_changed_pixels"]>=THRESH["changed_pixels_min"],
   "shadows_visible_darkening":sh["shadow_darkened_pixels_4luma"]>=THRESH["changed_pixels_min"] and sh["mean_shadow_luma_darkening"]>0,
   "foreground_texture_visible":tf["fg_mean_abs_rgb_delta"]>=THRESH["texture_fg_abs_rgb"] and tf["fg_changed_pixels"]>=THRESH["changed_pixels_min"],
   "foreground_texture_not_on_background":tf["bg_mean_abs_rgb_delta"]<=THRESH["off_region_max_abs_rgb"],
   "full_texture_adds_background":ta["bg_abs_rgb_delta_vs_A3"]>=THRESH["texture_bg_abs_rgb"] and ta["bg_changed_pixels_vs_A3"]>=THRESH["changed_pixels_min"],
   "full_texture_preserves_foreground_treatment":ta["fg_abs_rgb_delta_vs_A3"]<=THRESH["off_region_max_abs_rgb"],
   "low_contrast_silhouette_drop":sr is not None and sr<=THRESH["contrast_ratio_max"],
   "low_contrast_interobject_drop_if_adjacent":ir is None or ir<=THRESH["contrast_ratio_max"],
   "heavy_visible_change":heavy["fg_mean_abs_luma_delta"]>=THRESH["pbr_fg_abs_luma"] and heavy["fg_changed_pixels"]>=THRESH["changed_pixels_min"]}
 return {"status":"PASS" if all(tests.values()) else "FAIL","thresholds":THRESH,"pixel_tests":tests,"stats":stats,"silhouette_contrast_ratio_A5_A0":sr,"interobject_contrast_ratio_A5_A0":ir,"samples":SAMPLES,"metric":"Uncompressed RGB on exact shared half-resolution ID masks expanded to full resolution; two-pixel erosion for region isolation; edge color L2 across interior sampled IDs. No H3 observations."}
def flags_ok(a,z,init):
 f=z["flags"];cnt=sum(1 for _ in init["ids"]) # count materials via flag count; mesh count recorded
 return (f["material"]==("MeshStandardMaterial" if a["pbr"] else "MeshLambertMaterial") and f["shadow"]==a["shadow2048"] and f["env"]==a["pbr"] and f["background_texture"]==a["tex_bg"] and f["ground_texture"]==(a["tex_bg"] and init["floor"]) and bool(f["foreground_texture_count"])==a["tex_fg"] and f["low_contrast"]==a["low_contrast"] and (not a["shadow2048"] or f["shadow_map_size"]==[2048,2048]))
def render_scene(row,arms,folder,smoke):
 folder.mkdir(parents=True,exist_ok=True);start=time.perf_counter();server=Server();records={};init=None;z={}
 try:
  with sync_playwright() as pw:
   t=time.perf_counter();b,pg,errors=browser(pw,server)
   try:
    assert sha(row["fitted_ir"]["path"])==row["fitted_ir"]["sha256"]
    co=pg.evaluate("i=>window.BAM.compile(i)",read(row["fitted_ir"]["path"]));assert co["ok"],co
    init=pg.evaluate("()=>window.P17.init()");assert "swiftshader" in init["renderer"].lower(),init["renderer"]
    browser_compile_s=time.perf_counter()-t
    write(folder/"init.json",{"status":"PASS","compile":co,"runtime":init,"browser_compile_s":browser_compile_s,"runtime_sha256":hashlib.sha256(server.module).hexdigest(),"cpu_affinity":sorted(os.sched_getaffinity(0))})
    # Fixed counterbalanced arm order, independent of outcomes. Reuse scene
    # objects/camera. Mask pass and warm-up are separately timed.
    order=list(arms);random.Random(20261208+int(hashlib.sha256(row["id"].encode()).hexdigest()[:8],16)).shuffle(order)
    seq=SAMPLES if smoke else list(range(FRAMES))
    ref_pose=None;ref_masks=None
    for a in order:
     k=a["name"];d=folder/k;d.mkdir(parents=True,exist_ok=True);st=time.perf_counter()
     flags=pg.evaluate("a=>window.P17.configure(a)",a);assert flags["geometry"]==init["geometry"] and flags["ir"]==init["ir"] and flags_ok(a,flags,init),(k,flags)
     # Same two warm frames for all arms, including shader/PMREM setup.
     warm=pg.evaluate("()=>window.P17.rgb([0,62,0])");assert warm[0]["png"]==warm[2]["png"]
     setup=time.perf_counter()-st;pr=None;pose={};rgb_ms=0.;capture_s=0.;enc_wait=0.;tim=time.perf_counter()
     try:
      if not smoke:
       tmp=d/"proxy.partial.mp4";dest=d/"proxy.mp4"
       pr=subprocess.Popen([str(D/"tools/bin/ffmpeg"),"-v","error","-nostdin","-y","-f","image2pipe","-vcodec","png","-framerate","24","-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2","-crf","19",str(tmp)],stdin=subprocess.PIPE)
      for o in range(0,len(seq),8):
       tt=time.perf_counter();batch=pg.evaluate("i=>window.P17.rgb(i)",seq[o:o+8]);capture_s+=time.perf_counter()-tt
       for q in batch:
        raw=base64.b64decode(q["png"],validate=True);f=q["f"];pose[str(f)]=q["pose"];rgb_ms+=q["rgb_ms"]
        if f in SAMPLES:(d/f"rgb_{f:03d}.png").write_bytes(raw)
        if pr:pr.stdin.write(raw)
      if pr:
       tt=time.perf_counter();pr.stdin.close();assert pr.wait(timeout=180)==0;enc_wait=time.perf_counter()-tt
      wall=time.perf_counter()-tim
      video=None
      if not smoke:
       from cvm import check_video
       check_video(tmp);tmp.replace(dest);video=probe(dest);check_shape(video);assert video["audio_streams"]==0
     finally:
      if pr and pr.poll() is None:pr.terminate();pr.wait()
     # Separate audit pass; no ID rendering cost credited to RGB time.
     mm=time.perf_counter();masks={};mp={}
     for o in range(0,len(seq),16):
      for q in pg.evaluate("v=>window.P17.masks(v[0],v[1])",[seq[o:o+16],SAMPLES]):
       f=q["f"];masks[str(f)]=q["hash"];mp[str(f)]=q["pose"]
       if q["png"]:png_write(d/f"id_{f:03d}.png",q["png"])
     assert pose==mp,(k,"RGB vs ID pose")
     if ref_pose is None:ref_pose=pose;ref_masks=masks
     assert pose==ref_pose and masks==ref_masks,(row["id"],k,"cross-arm pose or exact ID bytes differ")
     assert pg.evaluate("()=>window.P17.geometry()")==init["geometry"]
     r={"status":"PASS","task":row["id"],"arm":k,"keep":a["keep"],"flags":flags["flags"],"compiled_ir_sha256":row["fitted_ir"]["sha256"],"geometry_sha256":init["geometry"],"frozen_ir_runtime_digest":init["ir"],"frame_pose_sha256":pose,"frame_id_buffer_sha256":masks,"id_mask_dimensions":[W//2,H//2],"all_frame_pose_and_mask_equal":True,"frames":len(seq),"setup_warm_seconds":setup,"render_capture_encode_seconds":wall,"browser_render_gpu_finish_measure_seconds":rgb_ms/1000,"browser_capture_rpc_seconds":capture_s,"encode_drain_seconds":enc_wait,"id_audit_seconds":time.perf_counter()-mm,"video":video,"uncompressed_samples":{str(f):{"rgb":{"path":str(d/f"rgb_{f:03d}.png"),"sha256":sha(d/f"rgb_{f:03d}.png")},"id":{"path":str(d/f"id_{f:03d}.png"),"sha256":sha(d/f"id_{f:03d}.png")}} for f in SAMPLES}}
     write(d/"render.json",r);records[k]=r;assert not errors,errors
     print(now(),row["id"],k,"CPU_RENDER_PASS",round(wall,2),"mask_audit",round(r["id_audit_seconds"],2),flush=True)
   finally:b.close()
  # Every sample rechecked with exact byte hashes and actual requested pixels.
  q=manipulation(folder,init,arms)
  z={**q,"task":row["id"],"smoke":smoke,"render_order":[a["name"] for a in order],"all_7_geometry_equal":True,"all_7_id_masks_equal":True,"all_7_pose_camera_equal":True,"all_frame_count":len(seq),"init":init,"receipts":{k:{"path":str(folder/k/"render.json"),"sha256":sha(folder/k/"render.json")} for k in records},"wall_seconds":time.perf_counter()-start}
 except BaseException as e:
  z={"status":"FAIL","task":row["id"],"smoke":smoke,"error":err(e),"completed_arms":list(records),"wall_seconds":time.perf_counter()-start};print(z["error"]["traceback"],flush=True)
 finally:server.close()
 write(folder/"scene_audit.json",z);print(now(),row["id"],"CPU_SCENE",z["status"],z.get("pixel_tests"),flush=True)
 return z
def main():
 p=argparse.ArgumentParser();p.add_argument("--scene",required=True);p.add_argument("--smoke",action="store_true");p.add_argument("--root",default=None);a=p.parse_args()
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=read(X/"configs/p17_scenes_manifest.json");row=next(r for r in m["rows"] if r["id"]==a.scene)
 folder=X/"artifacts"/(a.root or ("cpu_smoke" if a.smoke else "proxy_manipulation"))/row["id"]
 z=load(folder/"scene_audit.json")
 if z.get("status")=="PASS" and z["smoke"]==a.smoke:
  for k,v in z["receipts"].items():
   assert sha(v["path"])==v["sha256"]
   rec=read(v["path"])
   if rec.get("video"):assert sha(rec["video"]["path"])==rec["video"]["sha256"]
  print("P17 reusing valid CPU receipt",row["id"],flush=True);return 0
 return int(render_scene(row,m["arms"],folder,a.smoke)["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
