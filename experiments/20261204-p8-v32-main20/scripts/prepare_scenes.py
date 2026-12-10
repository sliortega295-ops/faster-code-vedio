"""Freeze all 20 original IRs, old scores, and controller-independent selection rule."""
from common import *
import shutil
P65=X.parent/"20261202-p6_5-qwen-ir-v3_1";P5=X.parent/"20261201-p5-video-first-holdout";P75=X.parent/"20261204-p7_5-h3-fullframe-ref"
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    summ=P65/"reports/p6_5_summary.json";s=read(summ);assert s["status"]=="COMPLETE"
    jobs=[j for j in read(P65/"configs/render_jobs.json") if j["method"]=="v3"];assert len(jobs)==20
    pri={(r["pilot"],r["method"]):r for r in s["phase2_rows"]}
    rows=[];hashes={str(summ):sha(summ)};old=[]
    for j in jobs:
        pid=j["pilot"];f=Path(j["coding_receipt"]);c=read(f);assert c["status"]=="PASS" and c["proxy"]["sha256"]==sha(c["proxy"]["path"]) and c["final_ir"]["sha256"]==sha(c["final_ir"]["path"])
        for v in (c["final_ir"],c["proxy"],c["render_prompt"]):assert sha(v["path"])==v["sha256"];hashes[v["path"]]=v["sha256"]
        hashes[str(f)]=sha(f);assert sha(j["prompt_path"])==j["prompt_sha256"];hashes[j["prompt_path"]]=j["prompt_sha256"]
        pure=pri[(pid,"pure")]["video"];assert sha(pure["path"])==pure["sha256"];hashes[pure["path"]]=pure["sha256"]
        rows.append({"pilot":pid,"difficulty":j["difficulty"],"benchmark":j["benchmark"],"job":j,"coding_receipt":str(f),"coding_receipt_sha256":sha(f),"ir":c["final_ir"],"old_proxy":c["proxy"],"render_prompt":c["render_prompt"],"pure_video":pure})
        for meth in ("pure","v2_qwen","v2_closed","v3","v3_style"):
            if (pid,meth) not in pri:continue
            r=pri[(pid,meth)]
            if r.get("video"):
                v=r["video"];assert sha(v["path"])==v["sha256"];hashes[v["path"]]=v["sha256"]
            old.append(r)
    assert sum(r["difficulty"]=="Medium" for r in rows)==12
    route=P65/"configs/route_gate_manifest.json";hashes[str(route)]=sha(route);rt=read(route);assert sha(P5/"reports/p5_summary.json")==rt["source_p5_summary_sha256"];hashes[str(P5/"reports/p5_summary.json")]=rt["source_p5_summary_sha256"]
    for r in rt["rows"]:assert sha(r["gate_source"])==r["gate_sha256"];hashes[r["gate_source"]]=r["gate_sha256"]
    write(X/"configs/scene_manifest.json",{"status":"FROZEN","at":now(),"rows":rows,"source_hashes":hashes})
    write(X/"configs/old_main_rows.json",old);shutil.copyfile(route,X/"configs/route_gate_manifest.json")
    pol={"status":"FROZEN_BEFORE_P75_COMPLETION","at":now(),"selection":"Choose full-frame only if complete P7.5 paired evidence preserves both tier task means (no more than 0.05 drop versus mosaic), loses no strict-pass count on Medium or Hard, and improves appearance mean (All8); otherwise choose mosaic. If calibrated Medium paired delta exists, require >=-0.05 as well. NA excluded only in matched pairs, incomplete P7.5 blocks selection.","margin":0.05,"source_stage":str(P75),"choices":["mosaic","fullframe"],"note":"One global policy for all 20; no per-case oracle selection."}
    write(X/"configs/style_selection_policy.json",pol);print("FROZEN20",len(rows),len(old),len(hashes),flush=True)
if __name__=="__main__":main()
