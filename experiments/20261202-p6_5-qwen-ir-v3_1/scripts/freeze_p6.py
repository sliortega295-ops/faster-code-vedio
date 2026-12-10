"""Freeze selection and protocol before any P6 model request; do not alter source stages."""
from common import *
import collections
P5=D/"experiments/20261201-p5-video-first-holdout";P45=D/"experiments/20261201-p4_5-bam4d-v2";P3=D/"experiments/20261130-p3-baselines-e0"
E0=("vg_sample_0166","vg_sample_0082","phy_028","phy_131")
def freeze():
    dest=X/"configs/p6_manifest.json"
    if dest.exists():
        z=read(dest);assert len(z["rows"])==24;assert all(sha(r["prompt_path"])==r["prompt_sha256"] for r in z["rows"]);return z
    p5=read(P5/"configs/p5_manifest.json");p3=read(P3/"configs/pilot_20_manifest.json")
    history=read(P5/"reports/p5_summary.json")
    pures={r["pilot"]:r for r in history["rows"] if r["method"]=="pure"}
    rows=[]
    for base,source in [(r,"P5") for r in p5["rows"] if r["difficulty"] in ("Medium","Hard")]+[(r,"P3_E0") for r in p3["rows"] if r["id"] in E0]:
        r={**base};pid=r["id"];old=Path(r["prompt_path"]);assert sha(old)==r["prompt_sha256"]
        p=X/"configs/prompts"/(pid+".txt");p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(old.read_bytes())
        r.update(source_stage=source,original_prompt_path=str(old),prompt_path=str(p),difficulty=r.get("difficulty") if source=="P5" else "E0")
        if source=="P5":
            v2=P5/"reports/coding"/f"p5__direct__qwen__{pid}.json"
        else:v2=P45/"reports/coding"/f"p45__full__qwen__{pid}.json"
        assert v2.is_file(),v2;r["v2_receipt"]=str(v2);r["v2_receipt_sha256"]=sha(v2)
        rows.append(r)
    assert len(rows)==24 and len({r["id"] for r in rows})==24
    assert collections.Counter(r["difficulty"] for r in rows)=={"Medium":12,"Hard":8,"E0":4}
    # No v3 outcomes exist yet. Choose one known failed Pure per predeclared category.
    style=[]
    for cat in ("spatial_relationships","motion_binding","generative_numeracy","VGIF","PhyGen"):
        eligible=[r for r in rows if r["source_stage"]=="P5" and (r.get("category")==cat or r["benchmark"]==cat) and not pures[r["id"]]["strict_pass"]]
        assert eligible,cat
        r=sorted(eligible,key=lambda x:(x.get("selection_rank",100000),x["id"]))[0]
        v=pures[r["id"]]["video"];assert sha(v["path"])==v["sha256"]
        style.append({"pilot":r["id"],"category":cat,"pure_video":v})
    # Explicit supplemental v2 no-cut-only arm isolates the incremental two-shot contribution.
    protocol={
      "arms":["raw_one_shot","v2_frozen","v2_nocut","v2_nocut_2shot","v3_n1","v3_best4"],
      "v3_samples":[42,43,44,45],"stage1_and_stage2_are_independent_per_candidate":True,
      "n1_shared_initial_candidate":0,"repair_calls_max_per_selected_candidate":1,
      "reasoning":"native medium initial, native low repair; no thinking_token_budget; transport max_tokens within 65536 context",
      "v2_nocut":"same frozen v2 grammar and 3-repair driver, remove artificial reasoning cut; v2_nocut_2shot adds two predeclared synthetic examples only",
      "raw":"one model call; no IR, no repair; compile/render and common prompt-only proxy review; IR-specific dual rule N/A",
      "primary_compile":"initial complete valid geometry before repair; N4 selects from 4 independently sampled full two-stage drafts",
      "primary_acceptance":"world + original projection + v3 extension, including requirements and 48px; denominator all24",
      "phase2_gate":{"min_initial_compile_rate":.8,"min_final_accept_rate":.8,"require_24_and_P5_20_subset":True,"selected_arm":"v3_best4","no_h3_before_gate":True},
      "phase2":"all 20 P5 prompts; executable proxies rendered, non-accepted marked, missing remains failure/NA; original and diagnostic objective scores separate",
      "style_reference":"deterministic local crop mosaic from known failed Pure generated frame, shuffle tile layout and blur, no target frame / official reference / external image model",
      "evaluation":"frozen P5 original VLM, original detector; diagnostic .5 NMS on saved boxes and cross-label identity audit; no metric replacement",
      "holdout_boundary":"P5 Medium/Hard and P3 E0 are frozen comparison set now used for v3 development; not a fresh blind generalization claim",
      "external_comparison":"VideoRSI 45 rounds/220K tokens user-provided reference only; not measured or same-task evidence"
    }
    z={"stage":"P6","frozen_at":now(),"rows":rows,"style_cases":style,"protocol":protocol,"source_manifest_sha256":{"P5":sha(P5/"configs/p5_manifest.json"),"P3":sha(P3/"configs/pilot_20_manifest.json")}}
    write(dest,z);print("frozen",len(rows),"style",[(a["pilot"],a["category"]) for a in style]);return z
if __name__=="__main__":freeze()
