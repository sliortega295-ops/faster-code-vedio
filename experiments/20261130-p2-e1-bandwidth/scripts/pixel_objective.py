"""Frozen E1-B CPU-only target detector; no VLM scores or generated previews used to tune it."""
from common import *
from p2_jobs import specs,current
import numpy as np
from scipy import ndimage
import argparse,math,statistics
POLICY={
 "color_masks":{"magenta_hue_deg":[274,358],"cyan_hue_deg":[150,210],"minimum_saturation":0.35,"minimum_value":70/255},
 "component":"largest 8-connected component per color; minimum area=max(4 px, 2% of expected disk area as mapped to native output)",
 "position_tolerance":"max(12 source px, 0.75 expected projected source diameter) in output pixels after isotropic-equivalent crop/resize",
 "normalization":"centers use output/crop geometry; diameters use sqrt(sx*sy) scaling and equivalent diameter from connected-component area",
 "tracking_denominator":"only output frames where source target is fully visible in the model output viewport after crop/resize",
 "temporal_event":"cyan component whose centroid is within position tolerance; event IoU = intersection/union of matched frame-index sets over fully visible window; precision includes cyan positives outside GT event",
 "spatial_pass":{"color_presence_gte":0.8,"position_match_gte":0.7,"median_diameter_ratio_inclusive":[0.5,2.0]},
 "temporal_pass":{"event_recall_gte":0.5,"event_precision_gte":0.5,"event_iou_gte":0.3,"position_match_gte":0.7}
}
STRUCT=np.ones((3,3),dtype=np.uint8)
def frames(path,w,h,n):
    exe=D/"tools/bin/ffmpeg"
    p=subprocess.Popen([str(exe),"-nostdin","-v","error","-threads","2","-i",str(path),"-map","0:v:0","-an","-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],stdout=subprocess.PIPE)
    try:
        for i in range(n):
            raw=p.stdout.read(w*h*3)
            if len(raw)!=w*h*3:raise RuntimeError(f"{path}: truncated at frame {i}, bytes={len(raw)}")
            yield np.frombuffer(raw,dtype=np.uint8).reshape(h,w,3)
        assert not p.stdout.read(1),f"{path}: more than {n} frames"
        assert p.wait()==0
    finally:
        if p.poll() is None:p.terminate();p.wait()
def hsv_masks(rgb):
    z=rgb.astype(np.float32)
    mx=z.max(axis=-1);mn=z.min(axis=-1);delta=mx-mn
    sel=(mx>=70)&(delta>=mx*.35)
    h=np.zeros(mx.shape,dtype=np.float32)
    # Restrict division to sufficiently saturated pixels.
    r,g,b=z[...,0],z[...,1],z[...,2]
    red=sel&(mx==r);green=sel&~red&(mx==g);blue=sel&~red&~green
    h[red]=(60*(g[red]-b[red])/delta[red])%360
    h[green]=60*(b[green]-r[green])/delta[green]+120
    h[blue]=60*(r[blue]-g[blue])/delta[blue]+240
    return {"magenta":sel&(h>=274)&(h<=358),"cyan":sel&(h>=150)&(h<=210)}
def component(mask,min_area):
    if np.count_nonzero(mask)<min_area:return None
    l,n=ndimage.label(mask,structure=STRUCT)
    if not n:return None
    areas=np.bincount(l.ravel());areas[0]=0;k=int(areas.argmax());a=int(areas[k])
    if a<min_area:return None
    y,x=ndimage.center_of_mass(mask,l,k)
    return {"area_px":a,"center_x":float(x)+.5,"center_y":float(y)+.5,"equivalent_diameter":math.sqrt(4*a/math.pi)}
def div(n,d):return float(n/d) if d else 0.0
def me(v):return statistics.median(v) if v else None
def measure(path,metadata,trajectory,sweep,indices=None,crop=None):
    w,h,n=metadata["width"],metadata["height"],metadata["frames"]
    if indices is None:indices=list(range(n))
    if crop is None:crop=[0,0,960,544]
    assert len(indices)==n
    l,t,r,b=crop;sx=w/(r-l);sy=h/(b-t);scale=math.sqrt(sx*sy)
    out=[]
    for i,(fr,k) in enumerate(zip(frames(path,w,h,n),indices)):
        gt=trajectory[k];px=(gt["center_x"]-l)*sx;py=(gt["center_y"]-t)*sy;dx=gt["diameter_px"]*sx;dy=gt["diameter_px"]*sy;d=gt["diameter_px"]*scale
        visible=px>=dx/2 and px<=w-dx/2 and py>=dy/2 and py<=h-dy/2
        tol=max(12,.75*gt["diameter_px"])*scale;minarea=max(4,.02*math.pi*(d/2)**2)
        comp={c:component(mask,minarea) for c,mask in hsv_masks(fr).items()}
        for v in comp.values():
            if v is None:continue
            v["position_error_px"]=math.hypot(v["center_x"]-px,v["center_y"]-py)
            v["position_error_source_px"]=v["position_error_px"]/scale
            v["matches_position"]=v["position_error_px"]<=tol
            v["diameter_ratio"]=v["equivalent_diameter"]/d
        expected=comp[gt["expected_color"]]
        if sweep=="temporal":
            detected=max((v for v in comp.values() if v is not None),key=lambda v:v["area_px"],default=None)
        else:detected=comp["magenta"]
        out.append({"output_frame":i,"source_frame":k,"time_s":k/24,"evaluation_window":visible,
                    "expected_center":[px,py],"expected_source_diameter_px":gt["diameter_px"],
                    "expected_output_diameter_px":d,"expected_color":gt["expected_color"],"expected_event":gt["event"],
                    "expected_color_present":expected is not None,"tracking_color_present":detected is not None,
                    "target_position_matched":bool(detected and detected["matches_position"]),
                    "target_diameter_ratio":detected["diameter_ratio"] if detected else None,
                    "target_error_source_px":detected["position_error_source_px"] if detected else None,
                    "cyan_position_matched":bool(comp["cyan"] and comp["cyan"]["matches_position"]),
                    "components":comp})
    assert len(out)==n,"Frame count mismatch"
    act=[f for f in out if f["evaluation_window"]]
    assert act
    tr=div(sum(f["target_position_matched"] for f in act),len(act));presence=div(sum(f["tracking_color_present"] for f in act),len(act))
    ratios=[f["target_diameter_ratio"] for f in act if f["target_diameter_ratio"] is not None]
    err=[f["target_error_source_px"] for f in act if f["target_error_source_px"] is not None]
    ratio=me(ratios)
    gt={f["source_frame"] for f in act if f["expected_event"]}
    pred={f["source_frame"] for f in act if f["cyan_position_matched"]}
    tp=len(gt&pred)
    recall=div(tp,len(gt));precision=div(tp,len(pred));iou=div(tp,len(gt|pred))
    passed=(presence>=.8 and tr>=.7 and ratio is not None and .5<=ratio<=2.0) if sweep=="spatial" else (recall>=.5 and precision>=.5 and iou>=.3 and tr>=.7)
    result={"status":"PASS","sweep":sweep,"rule_pass":passed,"policy":POLICY,"video_path":str(path),"video_sha256":metadata["sha256"],
            "source_frame_indices":indices,"crop_box":crop,"output_size":[w,h],"output_scale_xy":[sx,sy],
            "output_frames":n,"active_frames":len(act),"tracking_color_presence_rate":presence,"position_match_rate":tr,
            "expected_color_presence_rate":div(sum(f["expected_color_present"] for f in act),len(act)),
            "median_diameter_ratio":ratio,"median_detected_diameter_source_px":ratio*trajectory[0]["diameter_px"] if ratio is not None else None,
            "median_position_error_source_px":me(err),"event":{"gt_frames":sorted(gt),"detected_frames":sorted(pred),
              "gt_duration_frames":len(gt),"detected_duration_frames":len(pred),"recall":recall,"precision":precision,"iou":iou,
              "gt_onset":min(gt) if gt else None,"detected_onset":min(pred) if pred else None,
              "onset_error_frames":min(pred)-min(gt) if gt and pred else None,
              "global_cyan_component_frames":sum(f["components"]["cyan"] is not None for f in out)}}
    return result,out
def measure_one(case,run=None):
    folder=X/"artifacts/proxies/B"/case;meta=read(folder/"render.json")
    path=folder/"proxy.mp4";assert meta["status"]=="PASS"
    trajectory=read(folder/"target_trajectory.json");assert len(trajectory)==124
    suffix="proxy" if run is None else run["id"];sweep=case.split("_")[0]
    out=X/"artifacts/objective"/suffix if run is not None else X/"artifacts/objective/source"/case
    out.mkdir(parents=True,exist_ok=True)
    receipt=out/"objective.json";video=meta["video"] if run is None else run["worker"]["video"]
    if receipt.exists() and read(receipt).get("status")=="PASS" and read(receipt).get("video_sha256")==video["sha256"]:
        return read(receipt)
    indices=crop=None
    if run is not None:
        path=Path(video["path"])
        if run["type"]=="edenlive":
            i=run["worker"]["input_metadata"]["input"];indices=i["source_frame_indices"];crop=i["spatial_transform"]["crop_box"]
    assert sha(path)==video["sha256"]
    z,rows=measure(path,video,trajectory,sweep,indices,crop)
    z.update(case=case,id=suffix,model=run["type"] if run else "proxy",parameter=trajectory[0]["diameter_px"] if sweep=="spatial" else sum(f["event"] for f in trajectory),trajectory_sha256=sha(folder/"target_trajectory.json"),created_at=now(),frame_table=str(out/"frames.json"))
    if run is not None and run["type"]=="edenlive":
        z["eden_sampled_source_frames"]=indices[::4]
        z["eden_sampled_event_frames"]=[i for i in indices[::4] if trajectory[i]["event"]]
    write(out/"frames.json",rows);write(receipt,z)
    print(now(),suffix,z["rule_pass"],round(z["tracking_color_presence_rate"],3),round(z["position_match_rate"],3),z["median_diameter_ratio"],z["event"]["recall"],z["event"]["precision"],z["event"]["iou"],flush=True)
    return z
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-only",action="store_true");p.add_argument("--follow",action="store_true");a=p.parse_args()
    write(X/"configs/pixel_objective_policy.json",POLICY)
    bins=read(X/"configs/synthetic_cases.json")
    while True:
        source=[]
        for c in bins:
            f=X/"artifacts/proxies/B"/c["case"]/"render.json"
            if f.exists() and read(f).get("status")=="PASS":source.append(measure_one(c["case"]))
        bad=[z["case"] for z in source if not z["rule_pass"]]
        if bad:raise RuntimeError("Source synthetic detector sanity failed: "+str(bad))
        candidates=[]
        if not a.source_only:
            for j in specs():
                if not j["experiment"].startswith("B"):continue
                r=current(j)
                if r["status"]=="PASS":candidates.append(measure_one(j["case"],r))
        write(X/"reports/objective_progress.json",{"at":now(),"source_count":len(source),"source_pass":not bad,"candidate_count":len(candidates),"source":source,"candidates":candidates})
        if len(source)==9 and (a.source_only or len(candidates)==18):break
        if not a.follow:break
        marker=X/"reports/generation_done.json"
        if marker.exists() and read(marker).get("done") and not a.source_only:break
        time.sleep(30)
if __name__=="__main__":main()
