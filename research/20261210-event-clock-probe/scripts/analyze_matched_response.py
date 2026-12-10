#!/usr/bin/env python3
"""Audit paired P17/P19 receipts, without rerendering or fitting a new model."""
import argparse
import collections
import csv
import hashlib
import itertools
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
P17 = "20261208-p17-insight1-e4-medium-scale/reports/p17_summary.json"
P19 = "20261208-p19-cross-renderer-generality/reports/p19_summary.json"
METRICS = ("original_score", "calibrated_score", "independent_box_score",
           "strict_pass", "vlm_score", "appearance", "naturalness")
ARMS = ("A0_base", "A1_pbr", "A2_shadow2048", "A3_tex_fg")
SENS = ARMS + ("A5_low_contrast",)
STACKS = ("h3", "eden")
N_BOOT = 10_000
SEED = 20261210
TOL = 1e-8


def read(p):
    b = p.read_bytes()
    return json.loads(b), hashlib.sha256(b).hexdigest()


def compare(a, b):
    return (int(a - b > TOL) - int(b - a > TOL))


def boot(d, ix):
    d = np.asarray(d, dtype=np.float64)
    assert np.isfinite(d).all()
    ci = np.quantile(d[ix].mean(axis=1), [.025, .975])
    return {"delta": float(d.mean()), "ci95": ci.tolist(),
            "wins": int((d > TOL).sum()), "ties": int((abs(d) <= TOL).sum()),
            "losses": int((d < -TOL).sum())}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", type=pathlib.Path, default=ROOT.parent.parent/'experiments')
    p.add_argument("--out", type=pathlib.Path, default=ROOT / "reports")
    args = p.parse_args()
    a, ha = read(args.project / P17)
    b, hb = read(args.project / P19)
    assert a["status"] == b["status"] == "PASS"
    assert a["cpu_gate"]["all_7_per_scene_pose_id_geometry_equal"]
    assert b["freeze"]["p17_geometry_id_pose_verified"]
    lookup = {r["task"]: r for r in a["rows"]}
    assert len(lookup) == len(b["ablation_rows"]) == 12
    rows = []
    for r in b["ablation_rows"]:
        task, group = r["task"], r["group"]
        p17 = lookup[task]
        assert (r["prompt"], r["group"]) == (p17["prompt"], p17["group"])
        for arm in SENS:
            x, y = (r["methods"][stack+"_"+arm] for stack in STACKS)
            hist = p17["arms"][arm]
            assert x["generation_status"] == y["generation_status"] == hist["generation_status"] == "PASS"
            assert x["seed"] == y["seed"] == 42 and x["keep"] == 5
            assert x["proxy"]["sha256"] == y["proxy"]["sha256"] == hist["proxy"]["sha256"]
            assert x["video"]["sha256"] == hist["video"]["sha256"]
            assert x["fitted_ir_sha256"] == p17["arms"]["A0_base"]["fitted_ir_sha256"]
            assert x["reference_sha256"] == p17["arms"]["A0_base"]["reference_sha256"]
            assert x["render_prompt_sha256"] == p17["arms"]["A0_base"]["render_prompt_sha256"]
            for m in METRICS:
                assert x[m] == hist[m]
            for stack, row in zip(STACKS, (x, y)):
                rows.append({
                    "task": task, "group": group, "cohort": r["cohort"],
                    "stack": stack, "arm": arm, "proxy_sha256": row["proxy"]["sha256"],
                    **{m: float(row[m]) for m in METRICS},
                    "cpu_seconds": float(row["cpu_seconds"]),
                    "renderer_inference_seconds": float(row["renderer_inference_s"]),
                })
    tasks = [r["task"] for r in b["ablation_rows"]]
    groups = [r["group"] for r in b["ablation_rows"]]
    value = {(r["task"], r["stack"], r["arm"]): r for r in rows}
    ix = np.random.default_rng(SEED).integers(0, len(tasks), (N_BOOT, len(tasks)))

    def vals(stack, arm, metric):
        return np.array([value[t, stack, arm][metric] for t in tasks])

    def summarize(arms):
        matrices, policies, pairwise = {}, {}, {}
        for stack in STACKS:
            mat = {m: np.stack([vals(stack, arm, m) for arm in arms], axis=1) for m in METRICS+("cpu_seconds","renderer_inference_seconds")}
            matrices[stack] = mat
            # Oracle uses task outcomes: this is strictly a headroom estimate.
            policies[stack] = {}
        for stack in STACKS:
            mat = matrices[stack]
            score = mat["original_score"]
            other = matrices[STACKS[1 - STACKS.index(stack)]]["original_score"]
            choices = {}
            choices["baseline_A0"] = np.zeros(len(tasks), dtype=int)
            choices["posthoc_fixed_best"] = np.full(len(tasks), np.argmax(score.mean(0)), dtype=int)
            choices["posthoc_scene_oracle"] = score.argmax(1)
            for name, source, per_group in (
                    ("loo_same_stack_fixed", score, False),
                    ("loo_same_stack_group", score, True),
                    ("loo_other_stack_fixed", other, False),
                    ("loo_other_stack_group", other, True)):
                selections = []
                for i in range(len(tasks)):
                    train = [j for j in range(len(tasks)) if i != j and (not per_group or groups[i] == groups[j])]
                    assert len(train) == (3 if per_group else 11)
                    selections.append(int(np.argmax(source[train].mean(0))))
                choices[name] = np.array(selections)
            for label, ch in choices.items():
                outputs = {m: mat[m][np.arange(len(tasks)), ch] for m in mat}
                policies[stack][label] = {
                    "arm_counts": dict(collections.Counter(arms[a] for a in ch)),
                    "selections": dict(zip(tasks, [arms[a] for a in ch])),
                    "mean": {m: float(z.mean()) for m,z in outputs.items()},
                    "vs_A0": {m: boot(z-mat[m][:,0], ix) for m,z in outputs.items()}
                }
            policies[stack]["group_vs_fixed_loo"] = {
                m: boot(mat[m][np.arange(len(tasks)),choices["loo_same_stack_group"]] -
                        mat[m][np.arange(len(tasks)),choices["loo_same_stack_fixed"]], ix) for m in mat}
        for m in METRICS:
            ds = []
            a0 = matrices["h3"][m]
            b0 = matrices["eden"][m]
            for i, t in enumerate(tasks):
                for j,k in itertools.combinations(range(len(arms)), 2):
                    x, y = compare(a0[i,j],a0[i,k]), compare(b0[i,j],b0[i,k])
                    ds.append((x,y,t,arms[j],arms[k]))
            cnt = collections.Counter("opposite" if x*y==-1 else
                  "same_strict" if x*y==1 else "both_tie" if x==y else "one_tie"
                  for x,y,*_ in ds)
            pairwise[m] = {**cnt, "total": len(ds),
                "opposite_examples": [{"task": t,"arms":[j,k],"sign_h3":x,"sign_eden":y}
                                      for x,y,t,j,k in ds if x*y==-1]}
        return {
            "arms": list(arms),
            "arm_means": {s:{arm:{m:float(z[:,j].mean()) for m,z in matrices[s].items()}
                           for j,arm in enumerate(arms)} for s in STACKS},
            "paired_vs_A0": {s:{arm:{m:boot(z[:,j]-z[:,0],ix) for m,z in matrices[s].items()}
                              for j,arm in enumerate(arms) if j} for s in STACKS},
            "cross_stack_pairwise_signs": pairwise,
            "policies": policies
        }

    result = {
        "status": "PASS_HISTORICAL_CPU_REANALYSIS",
        "inputs": {P17: ha, P19: hb},
        "num_scenes": 12, "num_source_variants_verified": 60, "num_existing_outputs": 120,
        "new_renders": 0, "new_model_calls": 0, "new_gpu_tasks": 0,
        "proxy_sha_match": True, "pose_id_geometry_receipts_verified": True,
        "protocol": json.loads((ROOT/"configs/discovery_protocol.json").read_text()),
        "primary": summarize(ARMS), "contrast_sensitivity": summarize(SENS),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"matched_response_audit.json").write_text(json.dumps(result,indent=2)+"\n")
    with (args.out/"matched_response_per_scene.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    print(result["status"], len(rows), "matched historical outputs")
    for name in ("primary","contrast_sensitivity"):
        out = result[name]
        print("\n",name)
        for s in STACKS:
            print(s,[(k,round(v["original_score"],4),round(v["appearance"],4),round(v["vlm_score"],4)) for k,v in out["arm_means"][s].items()])
            print(s,"policies",[(k,round(v["mean"]["original_score"],4),v["arm_counts"]) for k,v in out["policies"][s].items() if "mean" in v])
        print("signs", {m:{k:v for k,v in out["cross_stack_pairwise_signs"][m].items() if k!="opposite_examples"} for m in ("original_score","vlm_score","appearance")})

if __name__ == "__main__":
    main()
