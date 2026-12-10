"""CPU-only receipt replay and approximate RGB contrast measurements.
No model/renderer invocation. Frozen official scores are never overwritten.
"""
from pathlib import Path
import json,csv,statistics,collections,math
import numpy as np
from PIL import Image

A=Path(__file__).resolve().parents[1];R=A/"reports"
def read(p):return json.loads(Path(p).read_text())
def write(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
def avg(v):return statistics.mean(v) if v else None
def iou(a,b):
    a=np.asarray(a);b=np.asarray(b);wh=np.maximum(0,np.minimum(a[2:],b[2:])-np.maximum(a[:2],b[:2]));it=float(wh.prod())
    return it/max(1e-12,float(np.maximum(0,a[2:]-a[:2]).prod()+np.maximum(0,b[2:]-b[:2]).prod()-it))
def center(b):return (np.asarray(b[:2])+np.asarray(b[2:]))/2
def relation(a,b,w,h):
    dx,dy=(center(a)-center(b))/np.array([w,h])
    return ("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
def spatial_diag(r,relation_name="above"):
    w,h=r["shape"][2],r["shape"][1];rows=[]
    for i,f in enumerate(r["frames"]):
        labels=list(f["boxes"]);a,b=labels
        all_pairs=[(x,y,iou(x["box"],y["box"])) for x in f["boxes"][a] for y in f["boxes"][b]]
        good=[(x,y,v) for x,y,v in all_pairs if relation(x["box"],y["box"],w,h)==relation_name]
        best=f.get("best_pair");overlap=iou(best[0]["box"],best[1]["box"]) if best else None
        rows.append({"sample":i,"source_frame":r["sample_indices"][i],"label_counts":{a:len(f["boxes"][a]),b:len(f["boxes"][b])},"original_relation_correct":f["relation_correct"],"original_score":f["score"],"best_pair_iou":overlap,"independent_relation_iou_lt_0_5":any(v<.5 for x,y,v in good),"max_cross_label_iou":max([v for x,y,v in all_pairs],default=None)})
    pair_iou=[f["best_pair_iou"] for f in rows if f["best_pair_iou"] is not None]
    return {"frames":rows,"original_relation_frames":sum(f["original_relation_correct"] for f in rows),"independent_relation_frames_iou_lt_0_5":sum(f["independent_relation_iou_lt_0_5"] for f in rows),"best_pair_overlap_ge_0_5":sum(x>=.5 for x in pair_iou),"median_best_pair_iou":statistics.median(pair_iou) if pair_iou else None,"cross_label_overlap_ge_0_5_frames":sum(f["max_cross_label_iou"] is not None and f["max_cross_label_iou"]>=.5 for f in rows),"n":len(rows)}
def count_diag(r,expected):
    rows=[]
    for i,f in enumerate(r["frames"]):
        duplicate={}
        for k,b in f["boxes"].items():
            duplicate[k]=max([iou(x["box"],y["box"]) for u,x in enumerate(b) for y in b[u+1:]],default=0.)
        rows.append({"sample":i,"source_frame":r["sample_indices"][i],"actual":f["actual"],"score":f["score"],"all_correct":f["all_correct"],"max_within_label_iou":duplicate})
    return {"frames":rows,"n":len(rows),"exact_frames":{k:sum(r["actual"].get(k)==v for r in rows) for k,v in expected.items()},"all_exact_frames":sum(f["all_correct"] for f in rows),"counts_histogram":{k:dict(collections.Counter(str(r["actual"].get(k)) for r in rows)) for k in expected},"expected":expected}
PALETTE={"black":[36,44,52],"red":[228,44,52],"white":[244,244,244],"cyan":[20,204,228],"green":[36,180,76],"purple":[124,68,196],"yellow":[252,212,60]}
BG=np.array([212,180,132.]);LUMA=np.array([.2126,.7152,.0722])
def pixel_array(a,i):return np.asarray(Image.open(A/a["proxy_frames"]["frame_prefix"]/f"f{i:03d}.png").convert("RGB"),dtype=np.float32)
def binary_erosion(mask,iterations):
    q=mask.copy()
    for _ in range(iterations):
        z=np.pad(q,1,constant_values=False)
        q=z[1:-1,1:-1]&z[0:-2,1:-1]&z[2:,1:-1]&z[1:-1,0:-2]&z[1:-1,2:]
    return q
def nearest_background(mask,y,x,radius=12):
    H,W=mask.shape;un=np.ones(len(y),dtype=bool);ry=np.zeros(len(y),dtype=int);rx=np.zeros(len(y),dtype=int)
    offsets=sorted((dy*dy+dx*dx,dy,dx) for dy in range(-radius,radius+1) for dx in range(-radius,radius+1) if dy*dy+dx*dx<=radius*radius)
    for _,dy,dx in offsets:
        ii=np.flatnonzero(un)
        if not len(ii):break
        yy=y[ii]+dy;xx=x[ii]+dx;valid=(yy>=0)&(yy<H)&(xx>=0)&(xx<W)
        ii=ii[valid];yy=yy[valid];xx=xx[valid]
        good=mask[yy,xx];ii=ii[good];ry[ii]=yy[good];rx[ii]=xx[good];un[ii]=False
    return ~un,ry,rx
def contrast_one(old,new,mask):
    # Fixed old-frame RGB-derived interior mask used on both decoded videos.
    # Only boundaries facing the original tan background; no learned detection.
    inner=binary_erosion(mask,iterations=2)
    boundary=inner & ~binary_erosion(mask,iterations=5)
    outside=np.linalg.norm(old-BG,axis=2)<24
    y,x=np.nonzero(boundary)
    good,ry,rx=nearest_background(outside,y,x)
    y,x,refy,refx=y[good],x[good],ry[good],rx[good]
    if len(y)<20:return None
    def met(a):
        p=a[y,x];q=a[refy,refx];diff=p-q
        return {"median_rgb_l2":float(np.median(np.linalg.norm(diff,axis=1))),"median_luma_abs":float(np.median(np.abs(diff@LUMA))),"median_foreground_chroma":float(np.median(np.ptp(p,axis=1)))}
    return {"n_edge_pairs":len(y),"old":met(old),"new":met(new)}
def contrast(c):
    a=c["methods"]["v3"];b=c["methods"]["v32_final"];assert c["rgb_qa"]["qa"]["all_124_id_mask_equal"] and c["rgb_qa"]["qa"]["all_124_pose_equal"]
    ir=read(A/next(x["local"] for x in a["source_files"] if x["local"].endswith("ir.json")))
    cols=list(dict.fromkeys(o["color_id"] for o in ir["objects"] if o["color_id"] in PALETTE))
    out=[];centers=[]
    for i in a["proxy_frames"]["indices"]:
        old,new=pixel_array(a,i),pixel_array(b,i)
        for name in ["all_foreground",*cols]:
            mask=np.linalg.norm(old-BG,axis=2)>35 if name=="all_foreground" else np.linalg.norm(old-np.array(PALETTE[name]),axis=2)<32
            v=contrast_one(old,new,mask)
            if v:out.append({"frame":i,"color_mask":name,**v})
        if c["pilot"]=="tc_motion_0113":
            y,x=np.nonzero(np.linalg.norm(old-np.array(PALETTE["red"]),axis=2)<32)
            centers.append({"frame":i,"x_px":float(x.mean()),"y_px":float(y.mean()),"mask_pixels":len(x)})
    groups=[]
    for name in ["all_foreground",*cols]:
        rr=[q for q in out if q["color_mask"]==name]
        if not rr:continue
        row={"mask":name,"frames":len(rr)}
        for k in ("median_rgb_l2","median_luma_abs","median_foreground_chroma"):
            for t in ("old","new"):row[t+"_"+k]=statistics.median(q[t][k] for q in rr)
        groups.append(row)
    return {"method":"same-coordinate approximate masks from original decoded RGB color (not exact ID masks), erosion 2, boundary interior band 2–5 px, nearest tan-background pixel within 12 px; medians across available sampled frames; contrast in 8-bit RGB and Rec.709 luma units","summary":groups,"per_frame":out,"proxy_red_centers":centers}
def main():
    cases=read(A/"artifacts/evidence/four_cases.json")["cases"];rows=[]
    for c in cases:
        pid=c["pilot"];a=c["methods"];ir=read(A/next(x["local"] for x in a["v3"]["source_files"] if x["local"].endswith("ir.json")));v=a["v3"]["selected_validation"]
        metrics={}
        for m,z in a.items():
            e=z["metrics"].get("objective");cal=z["metrics"].get("objective_calibrated")
            q={"objective":z["row"].get("original_score"),"calibrated":z["row"].get("calibrated_score"),"vlm":z["row"].get("vlm_score"),"appearance":z["row"].get("style_score"),"status":z["run_status"],"strict":z["row"].get("strict_pass")}
            if e:
                o=e["receipt"]["result"];q["failure_diff"]=o.get("failure_diff");q["strict"]=o.get("strict_pass")
                if pid.startswith("tc_spatial"):q["spatial"]=spatial_diag(o)
                if pid.startswith("tc_count"):
                    expected={"chair":2,"person":3} if pid=="tc_count_0170" else {"girl":4}
                    q["counts"]=count_diag(o,expected)
                    if cal:q["calibrated_counts"]=count_diag(cal["receipt"]["result"],expected)
                if pid.startswith("tc_motion"):
                    q["motion"]={k:o.get(k) for k in ("objects","background_tracks","first_frame_boxes","shape","direction_correct_fraction")}
                    if cal:q["cal_motion"]={k:cal["receipt"]["result"].get(k) for k in ("objects","background_tracks","tracking_valid","score")}
            metrics[m]=q
        same_ref="v3_style" in a and a["v3_style"]["style_reference"]["sha256"]==a["v32_final"]["style_reference"]["sha256"]
        rows.append({"pilot":pid,"prompt":c["prompt"],"metrics":metrics,"ir_sha256":a["v3"]["final_ir"]["sha256"],"same_ir_v3_v32":a["v3"]["final_ir"]["sha256"]==a["v32_final"]["final_ir"]["sha256"],"matched_mosaic_control":same_ref,"id_masks_all_frames_equal":c["rgb_qa"]["qa"]["all_124_id_mask_equal"],"geometry_and_camera_equal":c["rgb_qa"]["qa"]["all_124_pose_equal"],"ir_object_records":ir["objects"],"ir_camera":ir["camera"],"ir_events":ir["events"],"gate":{k:v.get(k) for k in ("gate_pass","world_pass","projection_pass","extended_pass","diagnostics","inventory_warnings","spatial","events","requirement_coverage")},"proxy_contrast":contrast(c)})
    write(R/"four_case_numeric_evidence.json",{"status":"PASS","scope":"offline analysis of frozen receipts and extracted RGB, not a new benchmark run or score replacement","cases":rows})
    for r in rows:
        print("\n",r["pilot"],r["prompt"],"same_ref",r["matched_mosaic_control"])
        for m,q in r["metrics"].items():
            if "spatial" in q:print(m,{k:v for k,v in q["spatial"].items() if k!="frames"})
            elif "counts" in q:print(m,q["counts"]["exact_frames"],q["counts"]["counts_histogram"])
            elif "motion" in q:print(m,q["motion"]["objects"],q["motion"]["background_tracks"])
        print("contrast")
        for q in r["proxy_contrast"]["summary"]:print(q["mask"],round(q["old_median_rgb_l2"],1),round(q["new_median_rgb_l2"],1),"chroma",round(q["old_median_foreground_chroma"],1),round(q["new_median_foreground_chroma"],1))
        if r["proxy_contrast"]["proxy_red_centers"]:print("red centers",[round(q["x_px"],1) for q in r["proxy_contrast"]["proxy_red_centers"]])
if __name__=="__main__":main()
