# Stage P13 — Insight 3 medium-scale validation
Sealed 2026-12-07T12:14:54.894579+00:00 UTC; **PASS**.
## Frozen cohort and method
- 28 routing prompts (8 Easy, 12 Medium, 8 Hard), 16 strictly paired P8 downstream cases (12 Medium + 4 VGIF). Exact P5 Pure20 bytes and verdicts reused for 24; new Easy native20 generated once. New Easy IDs: cvb_scene_world_editing_01_a, cvb_product_cinematography_01, cvb_architectural_cinematics_01, cvb_product_cinematography_02. These are new-to-P5, not globally unseen. Two product prompts refer to supplied video timing; no reference media is supplied and only textual constraints are assessed. The chair variant shares a scene family with P5. Do not interpret the new Easy labels as an independent generalization benchmark.
- 18 P11 previews reused by verified prompt, noise, scheduler and video hashes; 66 new previews generated with shared native prefix and resident workers. Exact native t2va (not ref2va keep=0); one new Easy also proves exact k=8 resume at latent and pre-encode RGB. P11's historical H264 pixel equality remained unproven; accepted prior parity was raw RGB/latent plus same-raw codec null.
- Online Qwen Gate sees only original prompt and 8 candidate frames; no benchmark questions, rubric keys or final scores. Prompt-only router receives text only. Pure20 Gate is an oracle *input* ceiling, not ground truth. R5: decision is exactly R3, fork generated only on referral; no second gate or free accuracy improvement. All R2 PASS paths require fresh 20-step output (8+20 NFE).
- Part B: exact P8 proxy, render prompt, seed42, 20 steps, 5 proxy steps and style retained all 20; same 15×12 shuffle (seed42), Gaussian blur2.5, source frame62; only source video changed. Reproduced all original P8 mosaics byte-for-byte before generation.
## Part A — 28-task routing
P/F = direct accept / need code; independent true verdict = P5 original non-VLM for Medium, frozen official protocol for Hard, frozen P5 prompt-only final rubric for Easy. Technical missing is ?; fail-closed sensitivity separately in JSON.
| Task | Tier | Pure20 truth / score | Prompt-only | Direct8 | x0@8 | Fork@8+2 | Adaptive | Pure20 gate | Adaptive NFE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cvb_gaming_01 | Easy | P / 1.000 | P | F | F | F | F | P | 10 |
| cvb_scene_world_editing_01_b | Easy | P / 1.000 | P | P | P | P | P | P | 20 |
| cvb_physical_grounding_02 | Easy | F / 0.562 | F | F | F | F | F | F | 10 |
| cvb_architectural_cinematics_02 | Easy | P / 1.000 | F | F | F | P | F | P | 10 |
| tc_spatial_0006 | Medium | P / 0.935 | P | P | P | P | P | P | 20 |
| tc_spatial_0018 | Medium | P / 0.870 | P | P | F | P | F | P | 10 |
| tc_spatial_0032 | Medium | P / 0.515 | P | P | F | F | F | F | 10 |
| tc_spatial_0103 | Medium | F / 0.200 | F | F | F | F | F | F | 10 |
| tc_motion_0113 | Medium | F / 0.000 | P | F | F | F | F | F | 10 |
| tc_motion_0163 | Medium | F / 0.000 | P | P | F | F | F | F | 10 |
| tc_motion_0007 | Medium | F / 0.000 | P | F | F | F | F | F | 10 |
| tc_motion_0194 | Medium | F / 0.000 | F | F | F | F | F | F | 10 |
| tc_count_0074 | Medium | F / 0.000 | P | F | F | F | F | F | 10 |
| tc_count_0109 | Medium | F / 0.000 | P | P | F | F | F | F | 10 |
| tc_count_0190 | Medium | F / 0.531 | P | F | F | F | F | P | 10 |
| tc_count_0170 | Medium | F / 0.438 | F | F | F | F | F | F | 10 |
| vg_sample_0141 | Hard | F / 0.817 | F | F | F | F | F | F | 10 |
| vg_sample_0167 | Hard | F / 0.787 | F | F | F | F | F | F | 10 |
| vg_sample_0161 | Hard | F / 0.504 | F | F | F | F | F | F | 10 |
| vg_sample_0085 | Hard | F / 0.658 | F | F | F | F | F | F | 10 |
| phy_004 | Hard | F / 0.333 | P | F | F | F | F | F | 10 |
| phy_026 | Hard | F / 0.333 | P | F | F | F | F | F | 10 |
| phy_133 | Hard | F / 0.000 | P | F | F | F | F | F | 10 |
| phy_008 | Hard | F / 0.667 | F | P | F | P | F | F | 10 |
| cvb_scene_world_editing_01_a | Easy | P / 1.000 | P | P | P | P | P | P | 20 |
| cvb_product_cinematography_01 | Easy | P / 1.000 | F | P | P | P | P | P | 20 |
| cvb_architectural_cinematics_01 | Easy | P / 0.875 | F | P | F | P | F | F | 10 |
| cvb_product_cinematography_02 | Easy | P / 1.000 | F | P | P | P | P | P | 20 |
### Router aggregate (all and strata)
Accuracy/F1/FPR/FNR are on valid verdicts; denominators and TP/FP/TN/FN explicit. AUC uses gate structural score (text router binary rank); Spearman versus normalized frozen scores is descriptive across heterogeneous benchmarks. First-round core seconds are receipt-derived: old P5 native pipeline+encode, P11/new preview measured denoise+decode+encode/setup; not a simultaneous counterfactual timing. Gate overhead separate. Total NFE adds 20 only on NEED_CODE, conditional on running a downstream 20-step generator.
| Tier | Router | n | TP/FP/TN/FN | Acc | F1 | FPR | FNR | AUC | ρ | Mean first NFE | Core s | Gate s | Total NFE incl. ref |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All28 | Prompt-only | 28/28 | 6/9/9/4 | 0.536 | 0.480 | 50.0% | 40.0% | 0.550 | -0.260 | 10.7 | 45.9 | 5.8 | 20.0 |
| All28 | Direct8 | 28/28 | 8/3/15/2 | 0.821 | 0.762 | 16.7% | 20.0% | 0.894 | 0.562 | 15.9 | 74.0 | 5.5 | 28.0 |
| All28 | x0@8 | 28/28 | 5/0/18/5 | 0.821 | 0.667 | 0.0% | 50.0% | 0.744 | 0.643 | 10.1 | 51.0 | 6.2 | 26.6 |
| All28 | Fork@8+2 | 28/28 | 8/1/17/2 | 0.893 | 0.842 | 5.6% | 20.0% | 0.917 | 0.831 | 13.9 | 66.2 | 5.7 | 27.4 |
| All28 | Adaptive | 28/28 | 5/0/18/5 | 0.821 | 0.667 | 0.0% | 50.0% | 0.744 | 0.643 | 11.8 | 65.6 | 6.2 | 28.2 |
| All28 | Pure20 oracle | 28/28 | 8/1/17/2 | 0.893 | 0.842 | 5.6% | 20.0% | 0.914 | 0.809 | 20.0 | 85.5 | 5.4 | 33.6 |
| Easy | Prompt-only | 8/8 | 3/0/1/4 | 0.500 | 0.600 | 0.0% | 57.1% | 0.714 | 0.443 | 7.5 | 32.6 | 7.2 | 20.0 |
| Easy | Direct8 | 8/8 | 5/0/1/2 | 0.750 | 0.833 | 0.0% | 28.6% | 1.000 | 0.378 | 20.5 | 95.9 | 4.3 | 28.0 |
| Easy | x0@8 | 8/8 | 4/0/1/3 | 0.625 | 0.727 | 0.0% | 42.9% | 0.786 | 0.571 | 14.0 | 69.7 | 5.3 | 24.0 |
| Easy | Fork@8+2 | 8/8 | 6/0/1/1 | 0.875 | 0.923 | 0.0% | 14.3% | 1.000 | 0.500 | 19.0 | 90.8 | 4.6 | 24.0 |
| Easy | Adaptive | 8/8 | 4/0/1/3 | 0.625 | 0.727 | 0.0% | 42.9% | 0.786 | 0.571 | 15.0 | 78.6 | 5.3 | 25.0 |
| Easy | Pure20 oracle | 8/8 | 6/0/1/1 | 0.875 | 0.923 | 0.0% | 14.3% | 1.000 | 1.000 | 20.0 | 86.6 | 4.3 | 25.0 |
| Medium | Prompt-only | 12/12 | 3/6/3/0 | 0.500 | 0.500 | 66.7% | 0.0% | 0.667 | 0.060 | 15.0 | 63.9 | 4.9 | 20.0 |
| Medium | Direct8 | 12/12 | 3/2/7/0 | 0.833 | 0.750 | 22.2% | 0.0% | 0.889 | 0.333 | 16.3 | 75.3 | 5.9 | 28.0 |
| Medium | x0@8 | 12/12 | 1/0/9/2 | 0.833 | 0.500 | 0.0% | 66.7% | 0.574 | 0.222 | 9.0 | 45.3 | 6.3 | 27.3 |
| Medium | Fork@8+2 | 12/12 | 2/0/9/1 | 0.917 | 0.800 | 0.0% | 33.3% | 0.889 | 0.610 | 12.0 | 57.3 | 5.9 | 28.7 |
| Medium | Adaptive | 12/12 | 1/0/9/2 | 0.833 | 0.500 | 0.0% | 66.7% | 0.574 | 0.222 | 10.8 | 61.5 | 6.3 | 29.2 |
| Medium | Pure20 oracle | 12/12 | 2/1/8/1 | 0.833 | 0.667 | 11.1% | 33.3% | 0.815 | 0.663 | 20.0 | 85.1 | 5.2 | 35.0 |
| Hard | Prompt-only | 8/8 | 0/3/5/0 | 0.625 | 0.000 | 37.5% | NA | NA | -0.850 | 7.5 | 32.0 | 5.9 | 20.0 |
| Hard | Direct8 | 8/8 | 0/1/7/0 | 0.875 | 0.000 | 12.5% | NA | NA | 0.486 | 10.5 | 50.4 | 6.0 | 28.0 |
| Hard | x0@8 | 8/8 | 0/0/8/0 | 1.000 | NA | 0.0% | NA | NA | 0.581 | 8.0 | 40.8 | 7.0 | 28.0 |
| Hard | Fork@8+2 | 8/8 | 0/1/7/0 | 0.875 | 0.000 | 12.5% | NA | NA | 0.401 | 11.5 | 55.0 | 6.6 | 29.0 |
| Hard | Adaptive | 8/8 | 0/0/8/0 | 1.000 | NA | 0.0% | NA | NA | 0.581 | 10.0 | 58.7 | 7.0 | 30.0 |
| Hard | Pure20 oracle | 8/8 | 0/0/8/0 | 1.000 | NA | 0.0% | NA | NA | 0.253 | 20.0 | 85.0 | 7.0 | 40.0 |
### Measured standalone preview core timing
| Preview | NFE | n / reused P11 | Mean denoise s | Mean decode+encode s | Mean core s | Fresh-only core s |
|---|---:|---:|---:|---:|---:|---:|
| x0_k8 | 8 | 28/6 | 30.4 | 10.6 | 41.0 | 40.9 |
| fj_k8_j2 | 10 | 28/6 | 38.0 | 10.4 | 48.4 | 48.4 |
| direct_8step_s12 | 8 | 28/6 | 30.4 | 10.0 | 40.4 | 40.5 |
- 15 original non-VLM preview receipts reused by exact P11 video hash and frozen evaluator sources; remaining preview/draft detector receipts are fresh. Native/ref worker load, device movement, batch sizes and actual wall times recorded separately in resident_workers. Preview core excludes one-time transfer and load. Research generation shares the native prefix; policy NFEs are standalone conditional counts.
- Engineering recovery: native token-tags device placement mismatch before the first DiT NFE was fixed to match P5/P11 CPU tags. All 42 historical committed receipts retained; 0 new scientific outputs existed before safe owned-worker cleanup/restart. Initial cleanup PASS. Driver-query timing amendment preserves strict zero admission and real foreign PID immediate yield.
### Pure20 Gate decomposition
| Preview | Same verdict as Pure20 | Both correct | Preview wrong / Pure20 correct | Preview correct / Pure20 wrong | Both wrong |
|---|---:|---:|---:|---:|---:|
| Direct8 | 20 | 20 | 5 | 3 | 0 |
| x0@8 | 24 | 22 | 3 | 1 | 2 |
| Fork@8+2 | 24 | 23 | 2 | 2 | 1 |
### Non-VLM trajectory fidelity (Medium 12)
| Task | Pure20 score/verdict | x0@8 | Fork@8+2 | Direct8 |
|---|---:|---:|---:|---:|
| tc_spatial_0006 | 0.935/P | 0.944/P | 0.941/P | 0.890/P |
| tc_spatial_0018 | 0.870/P | 0.813/P | 0.862/P | 0.703/F |
| tc_spatial_0032 | 0.515/P | 0.403/F | 0.403/F | 0.764/P |
| tc_spatial_0103 | 0.200/F | 0.213/F | 0.200/F | 0.400/F |
| tc_motion_0113 | 0.000/F | 0.005/F | 0.004/F | 0.000/F |
| tc_motion_0163 | 0.000/F | 0.000/F | 0.000/F | 0.000/F |
| tc_motion_0007 | 0.000/F | 0.000/F | 0.000/F | 0.000/F |
| tc_motion_0194 | 0.000/F | 0.000/F | 0.000/F | 0.031/F |
| tc_count_0074 | 0.000/F | 0.312/F | 0.000/F | 0.000/F |
| tc_count_0109 | 0.000/F | 0.000/F | 0.000/F | 1.000/P |
| tc_count_0190 | 0.531/F | 0.688/F | 0.375/F | 0.531/F |
| tc_count_0170 | 0.438/F | 0.531/F | 0.469/F | 0.750/F |
| Preview | Spearman ρ | Exact verdict agreement | FP | FN |
|---|---:|---:|---:|---:|
| x0_k8 | 0.910 | 11/12 | 0 | 1 |
| fj_k8_j2 | 0.940 | 11/12 | 0 | 1 |
| direct_8step_s12 | 0.619 | 10/12 | 1 | 1 |
## Part B — 16 paired Full20 vs Draft-Mosaic
Original/calibrated/independent spatial-box/independent blind VLM/appearance/naturalness shown Full→Draft. Calibrated invalid tracks remain NA. Spatial sensitivity requires distinct cross-label IoU<0.5; other categories unchanged (reported separately from frozen primary). VGIF uses original official adapted score, not the Medium detector.
| Case | Original task | Strict | Calibrated | Independent box | Blind VLM / VGIF | Appearance | Naturalness /4 | First-round core saved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| tc_spatial_0006 | 1.000→1.000 | P→P | 1.000→1.000 | 1.000→1.000 | 0.875→0.562 | 0.000→0.062 | 0.000→0.000 | 36.4s (42.9%) |
| tc_spatial_0018 | 0.977→0.966 | P→P | 0.977→0.966 | 0.977→0.966 | 1.000→1.000 | 1.000→1.000 | 4.000→4.000 | 37.8s (44.5%) |
| tc_spatial_0032 | 0.367→0.405 | P→P | 0.367→0.405 | 0.363→0.400 | 0.438→0.438 | 0.938→0.938 | 4.000→4.000 | 38.0s (44.6%) |
| tc_spatial_0103 | 1.000→1.000 | P→P | 1.000→1.000 | 1.000→1.000 | 0.438→1.000 | 0.375→0.375 | 1.000→1.000 | 36.3s (42.9%) |
| tc_motion_0113 | 0.000→0.000 | F→F | NA→0.000 | 0.000→0.000 | 0.375→0.500 | 1.000→1.000 | 4.000→4.000 | 37.2s (43.7%) |
| tc_motion_0163 | 0.506→0.508 | P→P | 0.506→0.508 | 0.506→0.508 | 0.438→0.625 | 0.062→0.125 | 0.000→0.000 | 36.3s (42.8%) |
| tc_motion_0007 | 0.138→0.134 | F→F | NA→NA | 0.138→0.134 | 1.000→1.000 | 0.500→0.500 | 1.000→1.000 | 37.4s (43.3%) |
| tc_motion_0194 | 0.058→0.067 | F→F | 0.058→0.067 | 0.058→0.067 | 0.375→0.312 | 0.562→0.562 | 2.000→2.000 | 37.4s (44.6%) |
| tc_count_0074 | 1.000→1.000 | P→P | 1.000→1.000 | 1.000→1.000 | 1.000→1.000 | 0.938→0.938 | 4.000→4.000 | 41.1s (46.8%) |
| tc_count_0109 | 0.562→0.375 | F→F | 0.562→0.375 | 0.562→0.375 | 1.000→1.000 | 1.000→0.812 | 4.000→3.000 | 34.8s (41.4%) |
| tc_count_0190 | 0.969→0.844 | P→F | 0.969→0.844 | 0.969→0.844 | 1.000→1.000 | 0.938→0.938 | 4.000→4.000 | 34.3s (40.9%) |
| tc_count_0170 | 0.156→0.531 | F→F | 0.156→0.531 | 0.156→0.531 | 0.688→0.688 | 0.875→0.875 | 3.000→3.000 | 35.5s (41.9%) |
| vg_sample_0141 | 0.767→0.733 | F→F | NA→NA | NA→NA | 0.767→0.733 | 1.000→1.000 | 4.000→4.000 | 36.8s (43.5%) |
| vg_sample_0167 | 0.493→0.468 | F→F | NA→NA | NA→NA | 0.493→0.468 | 1.000→1.000 | 4.000→4.000 | 36.2s (42.5%) |
| vg_sample_0161 | 0.454→0.707 | F→F | NA→NA | NA→NA | 0.454→0.707 | 0.438→0.438 | 2.000→2.000 | 38.8s (45.1%) |
| vg_sample_0085 | 0.675→0.708 | F→F | NA→NA | NA→NA | 0.675→0.708 | 1.000→1.000 | 4.000→4.000 | 36.0s (42.4%) |
### Paired bootstrap 95% CI (task-level, 10,000 resamples, seed42)
| Cohort | Metric | n | Full | Draft | Δ (Draft−Full) | 95% CI | W/T/L |
|---|---|---:|---:|---:|---:|---:|---:|
| Medium | original_score | 12 | 0.561 | 0.569 | 0.008 | [-0.054, 0.086] | 4/4/4 |
| Medium | calibrated_score | 10 | 0.659 | 0.670 | 0.010 | [-0.064, 0.104] | 4/3/3 |
| Medium | independent_box_score | 12 | 0.561 | 0.569 | 0.008 | [-0.054, 0.086] | 4/4/4 |
| Medium | vlm_score | 12 | 0.719 | 0.760 | 0.042 | [-0.057, 0.161] | 3/7/2 |
| Medium | appearance | 12 | 0.682 | 0.677 | -0.005 | [-0.042, 0.021] | 2/9/1 |
| Medium | naturalness | 12 | 2.583 | 2.500 | -0.083 | [-0.250, 0.000] | 0/11/1 |
- Medium strict_pass: 7/12 known → 6/12 known (planned n=12).
- Medium calibrated_pass: 7/10 known → 6/11 known (planned n=12).
- Medium independent_box_pass: 6/12 known → 5/12 known (planned n=12).
- Medium: Full20→Draft10 exact 50% NFE reduction; measured first-round core difference 36.9s (43.4%); adaptive failed route additionally decodes x0, remaining saving 26.6s (31.2%).
| VGIF | original_score | 4 | 0.597 | 0.654 | 0.057 | [-0.029, 0.184] | 2/0/2 |
| VGIF | calibrated_score | 0 | NA | NA | NA | NA | 0/0/0 |
| VGIF | independent_box_score | 0 | NA | NA | NA | NA | 0/0/0 |
| VGIF | vlm_score | 4 | 0.597 | 0.654 | 0.057 | [-0.029, 0.184] | 2/0/2 |
| VGIF | appearance | 4 | 0.859 | 0.859 | 0.000 | [0.000, 0.000] | 0/4/0 |
| VGIF | naturalness | 4 | 3.500 | 3.500 | 0.000 | [0.000, 0.000] | 0/4/0 |
- VGIF strict_pass: 0/4 known → 0/4 known (planned n=4).
- VGIF calibrated_pass: 0/0 known → 0/0 known (planned n=4).
- VGIF independent_box_pass: 0/0 known → 0/0 known (planned n=4).
- VGIF: Full20→Draft10 exact 50% NFE reduction; measured first-round core difference 36.9s (43.4%); adaptive failed route additionally decodes x0, remaining saving 26.6s (31.3%).
| All16 | appearance | 16 | 0.727 | 0.723 | -0.004 | [-0.031, 0.016] | 2/13/1 |
| All16 | naturalness | 16 | 2.812 | 2.750 | -0.062 | [-0.188, 0.000] | 0/15/1 |
- All16 strict_pass: 7/16 known → 6/16 known (planned n=16).
- All16 calibrated_pass: 7/10 known → 6/11 known (planned n=16).
- All16 independent_box_pass: 6/12 known → 5/12 known (planned n=16).
- All16: Full20→Draft10 exact 50% NFE reduction; measured first-round core difference 36.9s (43.4%); adaptive failed route additionally decodes x0, remaining saving 26.6s (31.2%).
- Actual committed research compute, distinct from policy expectations: native prefix 224 NFE + fork/direct 220 + k8 parity proof 12 = 456 NFE; downstream 320 NFE. Gate requests audited: 140/140 valid.
## Decision for the paper
- Prompt-only prediction: 15/28 correct; 9 false accepts among 18 failing Pure20 cases. Text difficulty alone is not a reliable substitute for observing a video draft.
- Fork@8+2 gate: 25/28 correct, 1 false accepts and 2 false rejects; Pure20 Gate: 25/28, 1 FP and 2 FN. Fork first-round mean NFE=13.86 (30.7% fewer than full20), measured resident core saving=22.5%. Prefer Fork@8+2 as the balanced operating point for this cohort; matching aggregate accuracy does not establish per-case equivalence.
- x0-first adaptive uses R3 decisions, not R4 decisions: its FP=0, FN=5. It spends 11.79 first-round NFE on average (41.1% savings) but its extra code referrals matter. With 20-step downstream rendering on each referral, adaptive mean total H3 NFE=28.21 vs fork=27.43. This is a conditional accounting, not measured end-to-end latency.
- All16 forced draft pairs: first-round Draft10 reduces NFE by exactly 50%; receipt-derived core time saved=36.90s (43.4%). With the extra x0 decode in adaptive failure paths, measured-component saving=26.57s (31.2%), before Gate latency.
- Medium original_score (n=12): 0.5610 → 0.5692, paired Δ=0.0082, 95% bootstrap CI [-0.0540, 0.0863].
- Medium calibrated_score (n=10): 0.6595 → 0.6696, paired Δ=0.0101, 95% bootstrap CI [-0.0642, 0.1037].
- VGIF original_score (n=4): 0.5970 → 0.6541, paired Δ=0.0571, 95% bootstrap CI [-0.0292, 0.1839].
- All16 appearance (n=16): 0.7266 → 0.7227, paired Δ=-0.0039, 95% bootstrap CI [-0.0312, 0.0156].
- All16 naturalness (n=16): 2.8125 → 2.7500, paired Δ=-0.0625, 95% bootstrap CI [-0.1875, 0.0000].
- Medium strict passes: 7/12 → 6/12. Draft-Mosaic is a lower-compute style source with measured quality changes, not a proof of lossless quality; no predeclared noninferiority margin, one seed, and only four VGIF pairs.
## Interpretation / limitations
- Routing accuracy must be interpreted with false accepts, not class imbalance. Hard may have no true passes, so FNR/F1/AUC may be undefined. Pure20 Gate is imperfect. Cross-tier Spearman is descriptive, not a common dimension across benchmarks.
- NFE is exact for the defined policies; resident compute uses measured component receipts from different runs, not a paired same-run 20-step rerender of old baselines. Model movement/initialization and evaluation are separate; expected first round is not total end-to-end latency. The adaptive branch retains gate decode overhead; downstream policy on 16 forced pairs is distinct from actual gate decisions.
- Only 16 paired downstream tasks, 4 VGIF; CI is descriptive. No threshold tuning, no benchmark answers fed to Gate, no post-hoc case selection. Pure20 Easy truth and independent Gate share Qwen family and visual evidence; not a second human evaluator. All failures and missing/abstaining calibrated values preserved.
## Reproducibility
- Input hash integrity: PASS (436 historical files). k8 parity: PASS. Cleanup: PASS; all own gone=True; foreign PIDs never signaled=True.
- All new generation receipts: reports/runs; resident queue timing: reports/workers. Raw evaluator receipts: reports/objective, objective_calibrated, evaluation, style_eval, online_gate. Full CSVs and figures accompany JSON.
