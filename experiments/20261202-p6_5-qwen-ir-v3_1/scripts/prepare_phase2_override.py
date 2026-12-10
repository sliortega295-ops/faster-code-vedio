"""Explicit user-authorized admission exception; frozen Phase1 gate untouched.
Job construction is copied verbatim from the frozen prepare_phase2.py."""
from common import *
from prepare_phase2 import style_ref
def main():
    # The original scientific gate is immutable. The user-authorized admission
    # receipt is separate from it, and explicitly keeps HELD as HELD.
    admit=read(X/"reports/phase2_admission.json")
    assert admit["status"]=="AUTHORIZED_OVERRIDE" and admit["admitted"]
    assert sha(X/"reports/phase2_gate.json")==admit["original_gate_sha256"]
    assert read(X/"reports/phase2_gate.json")["status"]=="HELD"
    if (X/"configs/render_jobs.json").exists():
        jobs=read(X/"configs/render_jobs.json")
        assert len(jobs)==28 and sum(j["method"]=="v3" for j in jobs)==20 and sum(j["method"]=="v3_style" for j in jobs)==8
        assert (X/"configs/calibrated_jobs.json").exists()
        return 0
    m=read(X/"configs/p6_manifest.json");styles={r["pilot"]:r for r in m["style_cases"]};jobs=[]
    for r in m["rows"]:
        if r["source_stage"]!="P5":continue
        pid=r["id"];coding=X/"reports/coding"/f"p6__v3_best4__{pid}.json";c=read(coding)
        for variant in ("v3","v3_style") if pid in styles else ("v3",):
            jid=f"p6__{variant}__qwen__{pid}";out=X/"artifacts/videos"/jid/"candidate.mp4";rp=X/"reports/runs"/(jid+".json")
            j={"id":jid,"pilot":pid,"type":"ref","method":variant,"backbone":"qwen","difficulty":r["difficulty"],"benchmark":r["benchmark"],
               "prompt_path":r["prompt_path"],"prompt_sha256":r["prompt_sha256"],"seed":42,"steps":20,"keep":5,"coding_receipt":str(coding),"output":str(out),"receipt":str(rp)}
            if variant=="v3_style" and c["status"]=="PASS":
                z=style_ref(styles[pid]);j["style_ref"]=z["style_image"]
            if c["status"]!="PASS":write(rp,dict(id=jid,status="SKIP",reason="no executable v3 proxy"))
            jobs.append(j)
    assert len(jobs)==28 and sum(j["method"]=="v3" for j in jobs)==20 and sum(j["method"]=="v3_style" for j in jobs)==8
    write(X/"configs/render_jobs.json",jobs)
    # Calibrated measurement on every already delivered original-baseline Medium
    # video and every new P6 Medium video. Baseline originals remain untouched.
    ps=read(D/"experiments/20261201-p5-video-first-holdout/reports/p5_summary.json")
    cal=[]
    for r in ps["rows"]:
        if r["difficulty"]=="Medium" and r["method"] in ("pure","direct") and r["generation_status"]=="PASS":
            cal.append({"id":r["id"],"pilot":r["pilot"],"video":r["video"],"source":"P5"})
    for j in jobs:
        if j["difficulty"]=="Medium":cal.append({"id":j["id"],"pilot":j["pilot"],"run_receipt":j["receipt"],"source":"P6"})
    write(X/"configs/calibrated_jobs.json",cal)
    print("prepared",len(jobs),"H3 jobs",len(cal),"objective comparisons")
    return 0
if __name__=="__main__":raise SystemExit(main())
