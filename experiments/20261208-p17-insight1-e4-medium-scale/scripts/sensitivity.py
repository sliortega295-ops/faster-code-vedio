"""Read-only diagnostic NMS and identity audit on stored original detector boxes.
No new scores are substituted for original P5 reports.
"""
from common import *
import statistics
def iou(a,b):
    area=lambda x:max(0,x[2]-x[0])*max(0,x[3]-x[1])
    ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
    return ov/max(1e-18,area(a)+area(b)-ov)
def nms(boxes,t=.5):
    out=[]
    for b in sorted(boxes,key=lambda q:-q["confidence"]):
        if all(iou(b["box"],x["box"])<=t for x in out):out.append(b)
    return out
def count_replay(z,entry,t=.5):
    goals=dict(zip([x.strip() for x in entry["objects"].split(",")],[int(x.strip()) for x in entry["numbers"].split(",")]))
    frames=[]
    for f,r in zip(z["sample_indices"],z["frames"]):
        n={k:len(nms(r["boxes"][k],t)) for k in goals};q=[n[k]==v for k,v in goals.items()]
        frames.append(dict(frame=f,counts=n,all_correct=all(q),score=sum(q)/len(q)))
    good=sum(r["all_correct"] for r in frames)
    return dict(score=statistics.mean(r["score"] for r in frames),strict_pass=good>=12,correct_frames=good,frames=frames,threshold=t)
def motion_identity(z):
    tops=[(k,max(v,key=lambda q:q["confidence"])["box"]) for k,v in z["first_frame_boxes"].items() if v]
    ov=iou(tops[0][1],tops[1][1]) if len(tops)>1 else None
    missing=[k for k,v in z["first_frame_boxes"].items() if not v]
    invalid=[r["object"] for r in z["objects"] if not r.get("tracking_valid")]
    bad=bool(missing or invalid or ov is not None and ov>.5)
    return dict(top_box_iou=ov,missing_first_frame=missing,invalid_track=invalid,identity_valid=not bad,
                diagnostic_score=None if bad else z["score"],diagnostic_pass=None if bad else z["strict_pass"],
                note="same/overlapping identity or untrackable target; abstain rather than infer opposite motion" if bad else "original tracks independent by this limited check")
def p5_tail():
    stage=D/"experiments/20261201-p5-video-first-holdout";summ=stage/"reports/p5_summary.json";rp=stage/"reports/p5_report.md";s=read(summ)
    assert not any(r["generation_status"]=="PENDING" for r in s["rows"]),"P5 generation not sealed"
    assert all(r.get("vlm_status")=="PASS" and (r["difficulty"]!="Medium" or r.get("objective_status")=="PASS") for r in s["rows"] if r["generation_status"]=="PASS"),"P5 delivered products still lack evaluation"
    original_hash=sha(summ);m=read(stage/"configs/p5_manifest.json");pilot={r["id"]:r for r in m["rows"]}
    out={"at":now(),"source_summary_sha256":original_hash,"scope":"offline sensitivity; no main-score changes","nms":[],"motion":[]}
    for r in s["rows"]:
        if r.get("objective_status")!="PASS" or r.get("reused_pure"):continue
        p=pilot[r["pilot"]];z=read(r["objective_receipt"])["result"]
        if p["category"]=="generative_numeracy":
            e=read(p["entry_path"]);out["nms"].append(dict(id=r["id"],pilot=r["pilot"],method=r["method"],backbone=r["backbone"],original_score=z["score"],original_pass=z["strict_pass"],replays=[count_replay(z,e,t) for t in (.9,.7,.5)]))
        if p["category"]=="motion_binding":
            out["motion"].append(dict(id=r["id"],pilot=r["pilot"],method=r["method"],backbone=r["backbone"],score=z["score"],strict=z["strict_pass"],**motion_identity(z)))
    write(stage/"reports/p5_offline_sensitivity.json",out)
    lines=["## 附录：冻结结果后的离线检测敏感性核验","",
           f"- 原始 summary SHA-256: `{original_hash}`。以下独立审计不替换主矩阵；0.5 是对已存 .9-NMS 检测框的二次去重敏感性，不是重新运行 DINO。",
           "", "| 数量题 / 方法 | 原分 | 原严格 | IoU=.5 分 | IoU=.5 严格 | 正确帧 .5 |","|---|---:|---|---:|---|---:|"]
    for a in out["nms"]:
        b=a["replays"][-1];lines.append(f"| {a['pilot']} / {a['method']}-{a['backbone']} | {a['original_score']:.3f} | {a['original_pass']} | {b['score']:.3f} | {b['strict_pass']} | {b['correct_frames']}/16 |")
    lines+=["","### 运动身份敏感性（不改判）","| 题目 / 方法 | 首框跨类 IoU | 首帧缺失 | 原分 | 身份审计 |","|---|---:|---|---:|---|"]
    for a in out["motion"]:
        ov=a["top_box_iou"];ovstr="—" if ov is None else f"{ov:.3f}"
        lines.append(f"| {a['pilot']} / {a['method']}-{a['backbone']} | {ovstr} | {','.join(a['missing_first_frame']) or '无'} | {a['score']:.3f} | {'有效' if a['identity_valid'] else '不可确证（不重新赋分）'} |")
    lines+=["","原冻结指标、Gate 决策及所有生成/评测回执保持不变。跨类别匹配和重新检测将在独立 P6 校准口径评估。",""]
    section="\n".join(lines)
    (stage/"reports/p5_offline_sensitivity.md").write_text(section)
    marker="\n<!-- P6_P5_SENSITIVITY_BEGIN -->\n";end="<!-- P6_P5_SENSITIVITY_END -->\n"
    old=rp.read_text()
    body=old.split(marker,1)[0]
    if marker not in old:
        original=stage/"reports/p5_report_pre_sensitivity.md"
        if not original.exists():original.write_text(old)
    new=body.rstrip()+"\n"+marker+section+"\n"+end
    tmp=rp.with_suffix(".md.p6partial");tmp.write_text(new);tmp.replace(rp)
    assert sha(summ)==original_hash
    write(X/"reports/p5_tail_done.json",{"status":"PASS","at":now(),"original_summary_sha256":original_hash,"p5_report":str(rp),"sensitivity":str(stage/"reports/p5_offline_sensitivity.json"),"report_sha256":sha(rp),"original_counts":s["logical_status"]})
    return out
if __name__=="__main__":p5_tail()
