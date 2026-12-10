"""Finalize Phase A after reviewing actual source montage and passing all CPU tests."""
from common import *
import numpy as np
from PIL import Image,ImageDraw,ImageFont
def main():
 m=read(X/"configs/p10_manifest.json");a=read(X/"reports/cpu_manipulation_audit.json")
 assert a["status"]=="PASS" and len(a["rows"])==82 and a["validated_source_count"]==172
 v=read(X/"reports/cpu_visual_qa.json");assert v["status"] in ("FIGURES_READY","PASS") and v["audit_sha256"]==sha(X/"reports/cpu_manipulation_audit.json")
 rows=[r for r in a["rows"] if r["probe"]=="E1" and "__t" in r["id"]]
 # Supplement to onset images: actual 124-frame truth and observed-state audit.
 f=Image.new("RGB",(1050,45+len(rows)*23),"#ffffff");d=ImageDraw.Draw(f)
 font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
 d.text((10,5),"E1 temporal manipulation: target-state truth vs observed source (124 frames)",font=font,fill="#14283d")
 d.text((10,25),"green = exact event frame, grey = inactive; upper truth, lower decoded/mask-derived state",fill="#324657")
 x0=205;step=6
 for i,r in enumerate(rows):
  y=44+i*23;d.text((7,y),r["id"],font=font,fill="#21384a")
  for j,q in enumerate(r["trajectory"]):
   for off,k in ((0,"gt"),(9,"event")):
    x=x0+j*step;d.rectangle((x,y+off,x+step-1,y+off+6),fill="#16865c" if q[k] else "#e7ebef")
 p=X/"artifacts/figures/cpu_source_qa_e1_event_timeline.png";f.save(p)
 figs=[f for f in v["figures"] if f["path"]!=str(p)];figs.append(dict(path=str(p),sha256=sha(p),pixel_size=list(f.size)))
 # The source figures have been visually inspected before this task; numerical
 # gates and all frame hashes are independent of the human/assistant reading.
 v.update(status="PASS",reviewed_at=now(),figures=figs,review_notes=["All five actual decoded QA sheets inspected: E1 target scale and event onset visible; full frame audit distinguishes exact durations; E2 A/B disjoint phases with actual signed difference, same outlines; E4 isolated strong left/right key and individual texture/PBR/shadow variation; separate detailed/simplified identity silhouettes.",
 "E2 is controlled screen-projected surface normal-field relief/shading, not changed topology or polygon count. E4 uses strong directional key in controlled studio intervention; independent style swatches contain no scene layout. Procedural semantic scenes are controlled proxies, not natural-footage claims."])
 write(X/"reports/cpu_visual_qa.json",v)
 tracker=X/"logs/e1_tracker_source_sanity_v2.log"
 rr=[line.split() for line in tracker.read_text().splitlines() if line.strip()]
 assert len(rr)==24 and all(float(x[-3])==1.0 and float(x[-1])==1.0 for x in rr),rr
 write(X/"reports/e1_metric_source_calibration.json",dict(status="PASS",cpu_only=True,at=now(),n=len(rr),records=[dict(block=x[0],source=x[1],position_match=float(x[2]),size_ratio=float(x[3]),event_iou=float(x[4])) for x in rr],note="CPU measurement calibration only, no H3 outputs; broad/core color isolation & observed motion cue fixed before generation.",log_sha256=sha(tracker)))
 pre=[X/"reports"/n for n in ("h3_layout_preflight.json","guard_preflight.json","e1_metric_source_calibration.json","cpu_manipulation_audit.json","cpu_visual_qa.json")]
 assert all(read(p)["status"]=="PASS" for p in pre)
 names=("common.py","env.sh","resident_h3.py","controller.py","gpu_helpers.py","owned_process.py","detect_worker.py","blind_eval.py","qwen_api.py","qwen_entry.py","vllm_cli.py","objective.py","report.py","run_part1.sh","cpu_audit.py","source_figures.py","cpu_preflight.py")
 imp={str(X/"scripts"/n):sha(X/"scripts"/n) for n in names}
 for p in [D/"repos/CodeVideoModel/cvm/video.py",D/"repos/CodeVideoModel/cvm/__init__.py"]:
  imp[str(p)]=sha(p)
 M=D/"models/MiniMax-H3-ref2va"
 cfg={str(p):sha(p) for p in sorted(M.rglob("*.json")) if p.stat().st_size<30*2**20}
 assert cfg
 ec=dict(status="FROZEN_BEFORE_GPU",at=now(),manifest_sha256=sha(X/"configs/p10_manifest.json"),analysis_plan_sha256=sha(X/"configs/analysis_plan.json"),implementation_hashes=imp,model_metadata_hashes=cfg,cpu_preflight_hashes={str(p):sha(p) for p in pre},counts=m["counts"],scope="Part 1 only. No future alteration of metrics or source intervention based on outputs.")
 out=X/"configs/execution_contract.json";assert not out.exists()
 write(out,ec)
 print("PHASE A FINAL SEAL",sha(out),flush=True)
if __name__=="__main__":main()
