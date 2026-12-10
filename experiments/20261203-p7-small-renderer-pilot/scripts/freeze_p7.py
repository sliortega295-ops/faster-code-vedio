"""Freeze the same eight P6.5 style-pair prompts and exact B4 inputs."""
from common import *
import collections
P65=D/"experiments/20261202-p6_5-qwen-ir-v3_1"
def main():
    dest=X/"configs/p7_manifest.json"
    if dest.exists():return read(dest)
    s=read(P65/"reports/p6_5_summary.json");m=read(P65/"configs/p6_manifest.json");a=read(P65/"reports/phase2_admission.json")
    assert s["status"]=="COMPLETE" and s["phase2_verification"]["delivered"]==28
    assert sha(P65/"reports/phase2_gate.json")==a["original_gate_sha256"]
    src={r["id"]:r for r in m["rows"]};rows=[]
    for c in m["style_cases"]:
        pid=c["pilot"];r=src[pid];cp=P65/"reports/coding"/f"p6__v3_best4__{pid}.json";code=read(cp)
        assert code["status"]=="PASS"
        for key in ("final_ir","proxy","cover","render_prompt"):
            v=code[key];assert sha(v["path"])==v["sha256"],key
        old=Path(r["prompt_path"]);assert sha(old)==r["prompt_sha256"]
        prompt=X/"configs/prompts"/(pid+".txt");prompt.parent.mkdir(parents=True,exist_ok=True);prompt.write_bytes(old.read_bytes())
        style=read(P65/"artifacts/style_ref"/pid/"style_receipt.json")["style_image"];assert sha(style["path"])==style["sha256"]
        baselines=[v for v in s["phase2_rows"] if v["pilot"]==pid and v["method"] in ("pure","v3","v3_style")]
        assert len(baselines)==3 and all(v["generation_status"]=="PASS" and sha(v["video"]["path"])==v["video"]["sha256"] for v in baselines)
        rows.append({"id":pid,"difficulty":r["difficulty"],"benchmark":r["benchmark"],"category":c["category"],"prompt":r["prompt"],"prompt_path":str(prompt),"prompt_sha256":r["prompt_sha256"],"coding_receipt":{"path":str(cp),"sha256":sha(cp)},"ir":code["final_ir"],"proxy":code["proxy"],"cover":code["cover"],"render_prompt":code["render_prompt"],"style":style,"frozen_h3":baselines})
    assert len(rows)==8 and collections.Counter(r["difficulty"] for r in rows)=={"Medium":4,"Hard":4}
    # Existing EdenLive trials were on CVB and E0, not these 8. Record exact
    # filename inventory and add same-proxy missing comparisons after priorities.
    detected=[]
    for p in (D/"experiments").glob("*/reports/runs/*eden*.json"):
        if any(r["id"] in p.name for r in rows):detected.append(str(p))
    assert not detected,"same-case EdenLive receipt needs exact input-provenance review"
    proto={"seed":42,"wan_width":832,"wan_height":480,"wan_frames":81,"wan_fps":16,
        "native_time_mapping":"uniform source timeline 0..123/24 inclusive sampled to 81 frames; output 16fps, ~5s; same fixed 832x480 target for three small-model families",
        "arms":[{"id":"fun_depth","model":"Wan2.1-Fun-1.3B-Control V1.0","steps":50,"guidance":6.0,"condition":"rendered metric-Z, percentile 2/85 inversion (Fun official Zoe convention)"},
                {"id":"vace_depth","model":"Wan2.1-VACE-1.3B-diffusers","steps":50,"guidance":5.0,"condition":"rendered inverse-Z minmax; official black conditioning mask, no reference image"},
                {"id":"vace_style","model":"Wan2.1-VACE-1.3B-diffusers","steps":50,"guidance":5.0,"condition":"same depth+black mask, plus exact frozen P6.5 style-only mosaic; prompt style-only guidance"},
                {"id":"sdedit","model":"read-only Wan2.1-T2V-1.3B-Diffusers","steps":50,"guidance":6.0,"strength":.7,"condition":"input frozen RGB proxy, SDEdit interpolation via native WanVideoToVideoPipeline"},
                {"id":"edenlive","model":"EdenLive 5B","steps":4,"condition":"same B4 RGB proxy and deterministic proxy first frame via validated native adapter; no external ref"}],
        "smoke":rows[0]["id"],"smoke_policy":"Fun first; all arms must deliver nonblank playable native MP4 for same predeclared case before expanding each arm. Failed technical attempts retained; no score-selected sampling or hyperparameters.",
        "evaluation":"frozen P5/P6.5 original Medium detector, NMS=.5 calibrated cross-label tracking, independent prompt-only VLM, Hard VGIF/PhyGen adapter, same blind appearance rubric; native sampled frames; H3 scores reused by exact receipt",
        "permanent_excluded_gpu":[6],"gpu_admission":"0MiB,0% util,no compute apps in two snapshots plus worker preflight; yield only own group upon foreign context"}
    z={"stage":"P7","frozen_at":now(),"rows":rows,"protocol":proto,"p65_summary_sha256":sha(P65/"reports/p6_5_summary.json"),"p65_manifest_sha256":sha(P65/"configs/p6_manifest.json"),"same_case_edenlive_existing":detected,"edenlive_missing_comparison_added":True}
    write(dest,z);print("frozen",len(rows),"P6.5 cases; no same-case EdenLive found; adding 8 matched EdenLive comparisons",flush=True);return z
if __name__=="__main__":main()
