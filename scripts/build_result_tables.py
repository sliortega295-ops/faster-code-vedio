#!/usr/bin/env python3
"""Recalculate/check the main release tables from sealed P17–P19 evidence.
No inference, no rescoring, no GPU. Missing deliveries remain in the denominator.
"""
import csv
import json
import math
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]
EXP=ROOT/"experiments"
def stage(n):
    return next(EXP.glob(f"*-p{n}-*"))
def load(n,name):
    return json.loads((stage(n)/"reports"/name).read_text())
def csvrows(n,name):
    with (stage(n)/"reports"/name).open() as f:
        return list(csv.DictReader(f))
def table_csv(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (ROOT/"results"/path).open("w",newline="") as f:
        w=csv.DictWriter(f,keys)
        w.writeheader();w.writerows(rows)
def f(x,n=3):
    return f"{x:.{n}f}" if x is not None else "NA"
def signed(x):return f"{x:+.3f}"
def interval(x):return "["+", ".join(map(signed,x))+"]"
def name(a):return {"pure":"Pure H3", "cvm":"CVM-Qwen + Full20", "bam":"BAM v4.2 + Full20", "full_system":"Routed BAM (Draft)"}[a]
def valid(rows,col):return [float(r[col]) for r in rows if r.get(col) not in ("",None)]
def mean(xs):return statistics.mean(xs) if xs else None
def check(g,rows,score="delivery_adjusted_score"):
    assert len(rows)==g["n"]
    delivered=sum(x["generation_status"]=="PASS" for x in rows)
    assert delivered==g["delivered"],(delivered,g["delivered"])
    assert math.isclose(mean(valid(rows,score)),g.get("delivery_adjusted_score",g.get("objective")),abs_tol=1e-9)
    strict=sum(x["strict_pass"].lower() in ("true","1") and x["generation_status"]=="PASS" for x in rows)
    assert strict==g.get("strict_pass",g.get("strict")),(strict,g.get("strict_pass",g.get("strict")))
    return delivered

def main():
    a=load(18,"p18_summary.json"); c=load(19,"p19_summary.json"); b=load(17,"p17_summary.json")
    r18=csvrows(18,"p18_per_task_seed.csv"); r19=csvrows(19,"p19_per_task.csv")
    master=[]
    for scope in ("Full32","Medium24","Dev12","Holdout12","Hard8","VGIF","PhyGen","Spatial","Motion","Count"):
        for arm,g in a["master"][scope].items():
            rows=[x for x in r18 if x["seed"]=="42" and x["arm"]==arm]
            if scope=="Medium24":rows=[x for x in rows if x["difficulty"]=="Medium"]
            elif scope in ("Dev12","Holdout12","Hard8"):rows=[x for x in rows if x["cohort"]=={"Dev12":"Dev","Holdout12":"Holdout","Hard8":"Hard"}[scope]]
            elif scope!="Full32":rows=[x for x in rows if x["group"]==scope]
            check(g,rows)
            master.append({"scope":scope,"arm":arm,**{k:g.get(k) for k in ("n","delivered","valid_score_n","delivery_adjusted_score","valid_score_mean","strict_pass","appearance_mean","appearance_n","naturalness_mean","coding_tokens_mean","token_input_mean","token_output_mean","token_reasoning_mean","token_cached_mean","unknown_usage_calls_reported_sum","service_sum_s_mean")}})
    table_csv("main_32.csv",master)
    robust=[]
    for scope in ("all12","common9"):
        for seed,ms in a["robustness"][scope]["per_seed"].items():
            for arm,g in ms.items():
                if scope=="all12":
                    rows=[x for x in r18 if x["seed"]==seed and x["cohort"]=="Holdout" and x["arm"]==arm]
                    check(g,rows)
                robust.append({"scope":scope,"seed":seed,"arm":arm,"delivered":g["delivered"],"n":g["n"],"objective":g["delivery_adjusted_score"],"strict":g["strict_pass"],"appearance":g["appearance_mean"]})
        for arm,g in a["robustness"][scope]["pooled"].items():
            ss=g["seed_statistics"]["objective"]
            robust.append({"scope":scope,"seed":"pooled","arm":arm,"delivered":g["delivered"],"n":g["n"],"objective":ss["mean"],"objective_seed_std":ss["sample_std"],"strict":g["strict_pass"],"appearance":g["appearance_mean"],"task_cluster_ci_low":ss["task_cluster_ci95"][0],"task_cluster_ci_high":ss["task_cluster_ci95"][1]})
    table_csv("holdout_3seed.csv",robust)
    xrenderer=[]
    for scope in ("all12","common9"):
        for renderer,ms in c["holdout"][scope]["groups"].items():
            for arm,g in ms.items():
                if scope=="all12":
                    rr=[x for x in r19 if x["renderer"]==renderer and x["experiment"]=="holdout" and x["arm"]==arm]
                    check(g,rr,"objective_delivery_adjusted")
                xrenderer.append({"scope":scope,"renderer":renderer,"arm":arm,**{k:g.get(k) for k in ("n","delivered","valid_n","objective","valid_mean","strict","appearance_mean","appearance_n","naturalness_mean","vlm_score_mean","coding_tokens_mean","renderer_inference_s_mean","renderer_service_s_mean","peak_allocated_mib_mean","depth_cpu_s_mean","unknown_core_usage_calls_reported")}})
    table_csv("cross_renderer.csv",xrenderer)
    ablation=[]
    for arm,v in b["groups"]["All"].items():
        ablation.append({"renderer":"h3","arm":arm,"n":v["planned"],"objective":v["original_score"]["mean"],"strict":v["strict_pass_count"],"appearance":v["appearance"]["mean"],"naturalness":v["naturalness"]["mean"],"cpu_seconds":v["cpu_seconds"]["mean"],"cpu_ratio_vs_A0":v["cpu_ratio_vs_A0"]["mean"]})
    for arm,v in c["ablation"]["groups"]["eden"].items():
        ablation.append({"renderer":"eden","arm":arm,"n":v["n"],"objective":v["objective"],"strict":v["strict"],"appearance":v["appearance_mean"],"naturalness":v["naturalness_mean"],"cpu_seconds":v["cpu_seconds_mean"],"cpu_ratio_vs_A0":v["cpu_ratio_vs_A0_mean"]})
    table_csv("rendering_ablation.csv",ablation)
    lines=["# Results and evidence index","",
           "Generated by `python scripts/build_result_tables.py` from sealed summary JSONs and the matching per-task CSVs. This script checks the primary delivery, objective and strict-pass counts against the underlying records. All higher-is-better task scores are normalized to [0,1]. Apparent quality is reported separately. No results are rescored.",
           "", "## 1. Main benchmark — P18, seed 42", "",
           "24 Medium compositional prompts (12 Dev, 12 untouched Holdout) and 8 Hard prompts (VGIF 4, PhyGen 4). Medium uses the frozen DINO/SAM/CoTracker score; Hard uses its original adapted task protocol. The Full32 mean is descriptive across different metrics, not a single standardized metric. Non-deliveries count as zero for all-task scores; valid-only and appearance means use their own available denominator.",
           "", "| Cohort | Method | Delivery | All-task score | Valid score | Strict passes | Mean known coding tokens | Appearance | Naturalness /4 | Mean service s |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for z in master:
        if z["scope"] not in ("Full32","Medium24","Dev12","Holdout12","Hard8","VGIF","PhyGen"):continue
        lines.append(f'| {z["scope"]} | {name(z["arm"])} | {z["delivered"]}/{z["n"]} | {f(z["delivery_adjusted_score"])} | {f(z["valid_score_mean"])} | {z["strict_pass"]}/{z["n"]} | {f(z["coding_tokens_mean"]/1000,1)}K | {f(z["appearance_mean"])} | {f(z["naturalness_mean"],2)} | {f(z["service_sum_s_mean"],1)} |')
    lines += ["",f"Known Full32 coding-token compression: **{a['known_token_compression_full32']:.2f}×** (CVM/BAM). This is not end-to-end speedup; service time includes its own measured components. Pure H3 is faster and more photorealistic on many tasks; the Hard/PhyGen score remains a weakness for standalone BAM.", "",
               "## 2. Unseen Holdout-12: three downstream seeds, P18", "",
               "All prompts and coded proxies are frozen across seeds; only downstream generation changes and each seed gets its matching Pure-derived Full20 mosaic. CVM's three coding non-deliveries persist across seeds. The pooled interval treats the task, with all three seeds, as one bootstrap cluster.",
               "", "| Scope | Method | Seed 42 | Seed 1024 | Seed 2027 | Mean ± seed SD | Strict / task-seed slots |",
               "|---|---|---:|---:|---:|---:|---:|"]
    for scope in ("all12","common9"):
        for arm,g in a["robustness"][scope]["pooled"].items():
            s=g["seed_statistics"]["objective"]
            lines.append(f'| {scope} | {name(arm)} | {" | ".join(f(v) for v in s["per_seed"])} | {f(s["mean"])} ± {f(s["sample_std"])} | {g["strict_pass"]}/{g["n"]} |')
    lines.extend(["","| Scope | Contrast (BAM − baseline) | Mean Δ | Task-clustered 95% CI |","|---|---|---:|---:|"])
    for scope in ("all12","common9"):
        for arm in ("cvm","pure"):
            p=a["robustness"][scope]["paired"][arm+"_to_bam"]["objective"]
            lines.append(f"| {scope} | BAM − {name(arm)} | {signed(p['delta'])} | {interval(p['ci95'])} |")
    lines += ["", "BAM beats CVM on all three seed point estimates; the all-12 aggregate interval excludes zero. The common-9 CVM interval includes zero. Pure H3 has a higher all-12 point score at seed 2027. These are not universal dominance claims.",
              "", "## 3. Cross-renderer Holdout-12 — P19, no new coding", "",
              "Wan: native no-control vs depth-controlled, same Fun checkpoint and matched noise. Eden: RGB and first-frame conditioning required by the frozen checkpoint; no Pure T2V arm. H3 is the existing P16 Full20-mosaic comparison. Renderer settings and conditioning are native to each model: cross-renderer absolute latencies and appearances are descriptive.",
              "", "| Scope | Renderer | Arm | Delivery | Objective | Strict | Appearance | Blind task VLM |",
              "|---|---|---|---:|---:|---:|---:|---:|"]
    for z in xrenderer:
        lines.append(f'| {z["scope"]} | {z["renderer"]} | {z["arm"]} | {z["delivered"]}/{z["n"]} | {f(z["objective"])} | {z["strict"]}/{z["n"]} | {f(z["appearance_mean"])} | {f(z["vlm_score_mean"])} |')
    lines+=["","| Scope | Renderer | BAM − CVM objective | Paired 95% CI |","|---|---|---:|---:|"]
    for scope in ("all12","common9"):
        for ren,g in c["holdout"][scope]["paired"].items():
            t=g["cvm_to_bam"]["objective"]
            lines.append(f'| {scope} | {ren} | {signed(t["delta"])} | {interval(t["ci95"])} |')
    lines+=["","The strongest result is reuse of the same compact geometry/motion control across independent renderers, not universal photographic quality. Eden shows very high RGB proxy carryover (near-copy) and weak naturalness; its common-9 VLM semantic scores are lower for BAM than CVM. All common-9 objective difference intervals include zero.",
             "", "## 4. Controlled visual fidelity — P17 and P19", "",
             "Same 12 geometries, cameras, trajectories and seeds across arms. The A6 arm changes both visual fidelity and conditioning depth, so it is a compound intervention (not a single-factor effect).",
             "", "| Renderer | Arm | Objective | Strict | Appearance | Naturalness /4 | CPU s | Mean paired CPU ratio |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for z in ablation:
        lines.append(f'| {z["renderer"]} | {z["arm"]} | {f(z["objective"])} | {z["strict"]}/{z["n"]} | {f(z["appearance"])} | {f(z["naturalness"],2)} | {f(z["cpu_seconds"],2)} | {f(z["cpu_ratio_vs_A0"],2)}× |')
    lines+=["","PBR and 2048px shadows double CPU cost, without a reliable paired structural gain in either renderer. This does not establish equivalence or a universal zero effect. See the stage-specific paired CIs; do not pool P10, P17 and P19 as independent scenes.",
             "", "## 5. Mechanism evidence and negative results", "",
             "- P10: 512 generated videos, Part 1 completed; preregistered Part 2 gate **HOLD**. Evidence supports scene-dependent bandwidth behavior, not a universal hard pixel/frequency law. Identity-critical details and registration failures are retained.",
             "- P12: 20 tasks × 5 repair policies and shared round-0. Stateless requests reduce memory growth and average input tokens; total-token benefit is modest and latency did not improve. The original hierarchical visual repair arm did not improve quality; later guarded inventory/plan repair is a different implementation.",
             "- P13: Fork@8+2 gate 25/28 correct vs prompt-only 15/28; 1 false accept, 2 false rejects. Mean first-round NFE 13.86 rather than 20. Draft-Mosaic is not assumed lossless: forced Draft-Mosaic pairs show mixed results, and no predeclared noninferiority margin.",
             "- P15/P16: v4.2 is frozen before holdout sampling. Medium generalization improves delivery and coding efficiency; Hard physics remains unresolved.",
             "- P18: seed comparison freezes coding. It does not estimate variability of coding-model sampling.",
             "", "## 6. Primary reports"]
    for n,fn,desc in [(10,"p10_part1_report.md","Bandwidth probes"),(12,"p12_ablation_report.md","Stateless/hierarchical repair ablation"),(13,"p13_insight3_report.md","Early routing and draft mosaic"),(15,"p15_v42_report.md","Dev20 and frozen v4.2"),(16,"p16_holdout_report.md","Unseen Holdout-12"),(17,"p17_insight1_report.md","Controlled visual fidelity"),(18,"p18_report.md","Complete main and 3-seed robustness"),(19,"p19_cross_renderer_report.md","Wan/Eden cross-renderer results")]:
        lines.append(f"- [P{n} — {desc}](../experiments/{stage(n).name}/reports/{fn})")
    (ROOT/"docs/RESULTS.md").write_text("\n".join(lines)+"\n")
    print("PASS: primary P18/P19 summary counts and scores match per-task CSV rows")
    print("Updated results/main_32.csv, holdout_3seed.csv, cross_renderer.csv, rendering_ablation.csv and docs/RESULTS.md")

if __name__=="__main__":
    main()
