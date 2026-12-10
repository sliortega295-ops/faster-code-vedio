"""Read-only freeze of the exact P6.5 sample_00 input bytes."""
from common import *
from collections import Counter
from pathlib import Path
import importlib.metadata,sys
P65=D/"experiments/20261202-p6_5-qwen-ir-v3_1"
SOURCES=("common.py","p4_env.sh","ir_v3.py","p6_runner.py","bam_runner.py","bam_schema.py","bam4d.js","bam4d_v3_runtime.js","v3_runtime_extension.js","p6_prompts.py","p6_proxy_review.py","coding_model.py")
ARMS=["A1_stateful_vlm","A2_stateless_vlm","A3_stateful_sym","A4_stateless_sym","A5_stateless_hier"]
def freeze():
    m=read(P65/"configs/p6_manifest.json")
    rows=[r for r in m["rows"] if r["difficulty"] in ("Medium","Hard")]
    assert len(rows)==20 and Counter(r["benchmark"] for r in rows)=={"T2V-CompBench":12,"VGIF":4,"PhyGen":4}
    files={}
    def add(p):
        p=Path(p);assert p.is_file(),p
        h=sha(p);files[str(p)]={"sha256":h,"bytes":p.stat().st_size};return h
    add(P65/"configs/p6_manifest.json")
    for name in SOURCES:
        p=P65/"scripts"/name;assert add(p)==sha(X/"scripts"/name),name
    p=P65/"artifacts/vendor/three.module.js";assert add(p)==sha(X/"artifacts/vendor/three.module.js")
    add(D/"scripts/activate.sh")
    for p in sorted((D/"models/Qwen3.8-27B").glob("*")):
        if p.is_file() and p.suffix!=".safetensors":add(p)
    model_shards=[{"path":str(p),"bytes":p.stat().st_size,"mtime_ns":p.stat().st_mtime_ns} for p in sorted((D/"models/Qwen3.8-27B").glob("*.safetensors"))]
    # P6.5 frozen source bytes, not its prior best-of-four selection or answers.
    out=[]
    for row in rows:
        pid=row["id"];root=P65/"artifacts/coding"/f"p6__v3_candidates__{pid}"/"sample_00"
        vp=root/"validation_0/validation.json";inv=read(root/"inventory.json");plan=read(root/"plan.json");v=read(vp)
        for p in (root/"inventory.json",root/"plan.json",*sorted((root/"validation_0").rglob("*"))):
            if p.is_file():add(p)
        pp=Path(row["prompt_path"]);assert add(pp)==row["prompt_sha256"]
        assert pp.read_text().strip()==row["prompt"].strip(),pid
        assert canonical(inv)==v["inventory_sha256"] and canonical(plan)==v["plan_sha256"],pid
        for k in ("preview","fitted_ir"):
            if v.get(k):assert add(v[k]["path"])==v[k]["sha256"],(pid,k)
        assert bool(v.get("preview"))==(pid!="phy_026"),pid
        out.append({k:row[k] for k in ("id","difficulty","benchmark","prompt","prompt_path","prompt_sha256","stratum","category") if k in row}|{"source_dir":str(root),"inventory_sha256":files[str(root/"inventory.json")]["sha256"],"plan_sha256":files[str(root/"plan.json")]["sha256"],"validation_sha256":files[str(vp)]["sha256"],"initial_compile":bool(v.get("compile_ok") and v.get("status")=="PASS")})
    m={"stage":"P12","frozen_at":now(),"rows":out,"arms":ARMS,"seed":42,"temperature":.5,"reasoning_effort":"low","max_rounds":3,"max_tokens":16000,"review_frames":[0,18,35,53,70,88,105,123],"blind_strict_pass":"content >= 3 AND layout >= 3 AND action >= 3 (pre-registered P12; original rubric scores unchanged)","visual_sample_ids":["tc_spatial_0018","tc_motion_0113","tc_count_0109","vg_sample_0085","phy_026","phy_008"],"selection":{"A1_A2":"last executable committed state; never use symbolic scores to select or stop","A3_A4":"best frozen symbolic rank among visited executable rounds (same within pair; P6.5 convention); retain last executable state for sensitivity","A5":"symbolic phase same A4 selection before audit; visual repair accepted on successful compile; no second audit","all":"rejected invalid patch never mismatches plan, diagnostics, and preview; explicit current error feedback; no hidden resampling"},"files":{"frozen_input_count":len(files),"sha256_receipt":"configs/read_only_sha256.json"},"qwen_model_shards_stat":model_shards,"no_h3":True,"smoke_task":"tc_spatial_0018"}
    write(X/"configs/read_only_sha256.json",{"status":"PASS","frozen_at":now(),"files":files})
    write(X/"configs/p12_manifest.json",m)
    print(f"FROZEN {len(out)} tasks, {len(files)} hashed files, frozen runtime byte-identical",flush=True)
def verify():
    a=read(X/"configs/read_only_sha256.json")
    bad=[p for p,r in a["files"].items() if not Path(p).is_file() or sha(p)!=r["sha256"]]
    m=read(X/"configs/p12_manifest.json")
    stat_bad=[r["path"] for r in m["qwen_model_shards_stat"] if not Path(r["path"]).is_file() or Path(r["path"]).stat().st_size!=r["bytes"] or Path(r["path"]).stat().st_mtime_ns!=r["mtime_ns"]]
    copy_bad=[name for name in SOURCES if sha(X/"scripts"/name)!=a["files"][str(P65/"scripts"/name)]["sha256"]]
    if sha(X/"artifacts/vendor/three.module.js")!=a["files"][str(P65/"artifacts/vendor/three.module.js")]["sha256"]:copy_bad.append("three.module.js")
    z={"status":"PASS" if not (bad or stat_bad or copy_bad) else "FAIL","at":now(),"count":len(a["files"]),"changed_historical_inputs":bad,"changed_model_shard_stats":stat_bad,"changed_runtime_copies":copy_bad};write(X/"reports/input_integrity_final.json",z);return z
if __name__=="__main__":
    if "--verify" in sys.argv:print(verify())
    else:freeze()
