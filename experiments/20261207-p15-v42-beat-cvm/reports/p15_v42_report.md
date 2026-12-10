# P15 — BAM-4D v4.2: Dev-20 matched standalone and full integrated system
Stage PASS; actual generation/assessment completeness and target achievement are distinct.
## 1. Frozen protocol / source admission
- All 20 are the established Dev-20 prompts, no new holdout. The 9 mandatory CPU invariants passed. v4.2 compiler, runtime, prompts and all selected states were SHA-frozen before H3; see v42_frozen_manifest.json.
- Only 20 standalone plus the 17 actually escalated integrated tasks need new H3 videos (same seed42/20-step/keep5); no successful historical arm regenerated. The two v4.2 arms share precisely the same new coding receipt/IR/proxy/prompt.
- P13 R4_fjk8j2_gate is frozen: 3 PASS (reuse Pure20; deployment 22 NFE), 17 FAIL (10-NFE Fork preview + 20-NFE ref; 30 NFE). Fourteen escalated tasks reuse existing exact P13 PNGs. Three PhyGen escalations had no prior PNG; P15 deterministically derived it from the SHA-sealed P13 Fork preview. A separate CPU byte-equality replay proved the frozen mosaic transform. No oracle-score routing or reference image exposed to coding.
- PASS uses the original frozen Pure20 equivalent output and P13's reported route timing/NFE, not a freshly measured per-task resumed execution. P13 established bit equality on its calibration case. Missing Pure appearance was filled on the exact historical video only, never via new generation.
## 2. Phase 1 — fresh B4 coding and independent proxy survey
| Group | Delivered | Dual | Full gate | Blind mean (n) | Strict blind | Known coding tokens | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|
| All20 | 20/20 | 14/20 | 9/20 | 0.625 (20) | 6/20 | 41307 | 792.2 |
| Medium | 12/12 | 10/12 | 7/12 | 0.708 (12) | 5/12 | 33304 | 569.8 |
| Hard | 8/8 | 4/8 | 2/8 | 0.500 (8) | 1/8 | 53310 | 1125.8 |
| spatial | 4/4 | 4/4 | 3/4 | 0.792 (4) | 2/4 | 30319 | 492.7 |
| motion | 4/4 | 2/4 | 2/4 | 0.708 (4) | 1/4 | 33367 | 619.3 |
| count | 4/4 | 4/4 | 2/4 | 0.625 (4) | 2/4 | 36227 | 597.5 |
| VGIF | 4/4 | 0/4 | 0/4 | 0.396 (4) | 0/4 | 65781 | 1401.7 |
| PhyGen | 4/4 | 4/4 | 2/4 | 0.604 (4) | 1/4 | 40839 | 849.9 |
- Uniform final compiler replay: 19 exact valid proxy/IR states retained; 1 previously unexecutable states recovered from completed states; 0 remaining. The optional unsubstantiated exit flag denies any border exemption rather than rejecting geometry. No new B4 candidate draw.

See phase1_proxy_audit_v42.md and phase1_manual_qa.md. All executable proxies, including soft-gate failures, remain in the fixed comparison.
## 3. Standalone v4.2 and full integrated results
| Cohort | Method | Delivered | Valid task mean (n) | All-delivery mean | Strict | Cal (n) | Independent box (n) | VLM (n) | App (n) | Nat /4 (n) | Mean total DiT NFE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | 12/12 | 0.291 (12) | 0.291 | 3/12 | 0.348 (10) | 0.291 (12) | 0.750 (12) | 0.964 (12) | 3.917 (12) | 20.0 |
| Medium | BAM v3.2 + Full20 | 12/12 | 0.561 (12) | 0.561 | 7/12 | 0.659 (10) | 0.561 (12) | 0.719 (12) | 0.682 (12) | 2.583 (12) | 40.0 |
| Medium | CVM-Qwen + Full20 | 11/12 | 0.698 (11) | 0.640 | 8/12 | 0.720 (10) | 0.698 (11) | 0.773 (11) | 0.466 (11) | 1.727 (11) | 38.3 |
| Medium | BAM v4.1-norm + Full20 | 12/12 | 0.616 (12) | 0.616 | 6/12 | 0.672 (11) | 0.616 (12) | 0.672 (12) | 0.682 (12) | 2.583 (12) | 40.0 |
| Medium | BAM v4.2 + Full20 | 12/12 | 0.714 (12) | 0.714 | 11/12 | 0.714 (12) | 0.714 (12) | 0.771 (12) | 0.562 (12) | 1.917 (12) | 40.0 |
| Medium | Full System: Fork@8+2 + v4.2 + Draft | 12/12 | 0.412 (12) | 0.412 | 6/12 | 0.411 (12) | 0.412 (12) | 0.797 (12) | 0.641 (12) | 2.333 (12) | 28.7 |
| Spatial | Pure H3 | 4/4 | 0.630 (4) | 0.630 | 3/4 | 0.627 (4) | 0.629 (4) | 0.844 (4) | 0.969 (4) | 4.000 (4) | 20.0 |
| Spatial | BAM v3.2 + Full20 | 4/4 | 0.836 (4) | 0.836 | 4/4 | 0.836 (4) | 0.835 (4) | 0.688 (4) | 0.578 (4) | 2.250 (4) | 40.0 |
| Spatial | CVM-Qwen + Full20 | 4/4 | 0.995 (4) | 0.995 | 4/4 | 0.992 (4) | 0.995 (4) | 0.703 (4) | 0.297 (4) | 1.000 (4) | 40.0 |
| Spatial | BAM v4.1-norm + Full20 | 4/4 | 0.856 (4) | 0.856 | 3/4 | 0.856 (4) | 0.856 (4) | 0.484 (4) | 0.469 (4) | 1.750 (4) | 40.0 |
| Spatial | BAM v4.2 + Full20 | 4/4 | 0.969 (4) | 0.969 | 4/4 | 0.969 (4) | 0.969 (4) | 0.734 (4) | 0.422 (4) | 1.250 (4) | 40.0 |
| Spatial | Full System: Fork@8+2 + v4.2 + Draft | 4/4 | 0.773 (4) | 0.773 | 3/4 | 0.770 (4) | 0.773 (4) | 0.812 (4) | 0.797 (4) | 3.000 (4) | 26.0 |
| Motion | Pure H3 | 4/4 | 0.000 (4) | 0.000 | 0/4 | 0.000 (2) | 0.000 (4) | 0.688 (4) | 0.953 (4) | 3.750 (4) | 20.0 |
| Motion | BAM v3.2 + Full20 | 4/4 | 0.175 (4) | 0.175 | 1/4 | 0.282 (2) | 0.175 (4) | 0.547 (4) | 0.531 (4) | 1.750 (4) | 40.0 |
| Motion | CVM-Qwen + Full20 | 4/4 | 0.572 (4) | 0.572 | 3/4 | 0.608 (3) | 0.572 (4) | 1.000 (4) | 0.438 (4) | 1.500 (4) | 40.0 |
| Motion | BAM v4.1-norm + Full20 | 4/4 | 0.462 (4) | 0.462 | 3/4 | 0.616 (3) | 0.462 (4) | 0.812 (4) | 0.859 (4) | 3.250 (4) | 40.0 |
| Motion | BAM v4.2 + Full20 | 4/4 | 0.391 (4) | 0.391 | 4/4 | 0.391 (4) | 0.391 (4) | 0.812 (4) | 0.703 (4) | 2.500 (4) | 40.0 |
| Motion | Full System: Fork@8+2 + v4.2 + Draft | 4/4 | 0.150 (4) | 0.150 | 3/4 | 0.151 (4) | 0.150 (4) | 0.812 (4) | 0.500 (4) | 1.750 (4) | 30.0 |
| Count | Pure H3 | 4/4 | 0.242 (4) | 0.242 | 0/4 | 0.242 (4) | 0.242 (4) | 0.719 (4) | 0.969 (4) | 4.000 (4) | 20.0 |
| Count | BAM v3.2 + Full20 | 4/4 | 0.672 (4) | 0.672 | 2/4 | 0.672 (4) | 0.672 (4) | 0.922 (4) | 0.938 (4) | 3.750 (4) | 40.0 |
| Count | CVM-Qwen + Full20 | 3/4 | 0.469 (3) | 0.352 | 1/4 | 0.469 (3) | 0.469 (3) | 0.562 (3) | 0.729 (3) | 3.000 (3) | 35.0 |
| Count | BAM v4.1-norm + Full20 | 4/4 | 0.531 (4) | 0.531 | 0/4 | 0.531 (4) | 0.531 (4) | 0.719 (4) | 0.719 (4) | 2.750 (4) | 40.0 |
| Count | BAM v4.2 + Full20 | 4/4 | 0.781 (4) | 0.781 | 3/4 | 0.781 (4) | 0.781 (4) | 0.766 (4) | 0.562 (4) | 2.000 (4) | 40.0 |
| Count | Full System: Fork@8+2 + v4.2 + Draft | 4/4 | 0.312 (4) | 0.312 | 0/4 | 0.312 (4) | 0.312 (4) | 0.766 (4) | 0.625 (4) | 2.250 (4) | 30.0 |
| Hard | Pure H3 | 8/8 | 0.512 (8) | 0.512 | 0/8 | NA (0) | NA (0) | 0.512 (8) | 0.844 (8) | 3.125 (8) | 20.0 |
| Hard | BAM v3.2 + Full20 | 8/8 | 0.423 (8) | 0.423 | 0/8 | NA (0) | NA (0) | 0.423 (8) | 0.789 (8) | 3.125 (8) | 40.0 |
| Hard | BAM v4.1-norm + Full20 | 8/8 | 0.451 (8) | 0.451 | 0/8 | NA (0) | NA (0) | 0.451 (8) | 0.820 (8) | 3.000 (8) | 40.0 |
| Hard | BAM v4.2 + Full20 | 8/8 | 0.463 (8) | 0.463 | 0/8 | NA (0) | NA (0) | 0.463 (8) | 0.695 (8) | 2.625 (8) | 40.0 |
| Hard | Full System: Fork@8+2 + v4.2 + Draft | 8/8 | 0.512 (8) | 0.512 | 0/8 | NA (0) | NA (0) | 0.512 (8) | 0.711 (8) | 2.875 (8) | 29.0 |
| VGIF | Pure H3 | 4/4 | 0.691 (4) | 0.691 | 0/4 | NA (0) | NA (0) | 0.691 (4) | 0.859 (4) | 3.250 (4) | 20.0 |
| VGIF | BAM v3.2 + Full20 | 4/4 | 0.597 (4) | 0.597 | 0/4 | NA (0) | NA (0) | 0.597 (4) | 0.859 (4) | 3.500 (4) | 40.0 |
| VGIF | BAM v4.1-norm + Full20 | 4/4 | 0.568 (4) | 0.568 | 0/4 | NA (0) | NA (0) | 0.568 (4) | 0.906 (4) | 3.500 (4) | 40.0 |
| VGIF | BAM v4.2 + Full20 | 4/4 | 0.676 (4) | 0.676 | 0/4 | NA (0) | NA (0) | 0.676 (4) | 0.906 (4) | 3.500 (4) | 40.0 |
| VGIF | Full System: Fork@8+2 + v4.2 + Draft | 4/4 | 0.608 (4) | 0.608 | 0/4 | NA (0) | NA (0) | 0.608 (4) | 0.875 (4) | 3.500 (4) | 30.0 |
| PhyGen | Pure H3 | 4/4 | 0.333 (4) | 0.333 | 0/4 | NA (0) | NA (0) | 0.333 (4) | 0.828 (4) | 3.000 (4) | 20.0 |
| PhyGen | BAM v3.2 + Full20 | 4/4 | 0.250 (4) | 0.250 | 0/4 | NA (0) | NA (0) | 0.250 (4) | 0.719 (4) | 2.750 (4) | 40.0 |
| PhyGen | BAM v4.1-norm + Full20 | 4/4 | 0.333 (4) | 0.333 | 0/4 | NA (0) | NA (0) | 0.333 (4) | 0.734 (4) | 2.500 (4) | 40.0 |
| PhyGen | BAM v4.2 + Full20 | 4/4 | 0.250 (4) | 0.250 | 0/4 | NA (0) | NA (0) | 0.250 (4) | 0.484 (4) | 1.750 (4) | 40.0 |
| PhyGen | Full System: Fork@8+2 + v4.2 + Draft | 4/4 | 0.417 (4) | 0.417 | 0/4 | NA (0) | NA (0) | 0.417 (4) | 0.547 (4) | 2.250 (4) | 28.0 |
| All20 | Pure H3 | 20/20 | 0.379 (20) | 0.379 | 3/20 | 0.348 (10) | 0.291 (12) | 0.655 (20) | 0.916 (20) | 3.600 (20) | 20.0 |
| All20 | BAM v3.2 + Full20 | 20/20 | 0.506 (20) | 0.506 | 7/20 | 0.659 (10) | 0.561 (12) | 0.601 (20) | 0.725 (20) | 2.800 (20) | 40.0 |
| All20 | BAM v4.1-norm + Full20 | 20/20 | 0.550 (20) | 0.550 | 6/20 | 0.672 (11) | 0.616 (12) | 0.583 (20) | 0.738 (20) | 2.750 (20) | 40.0 |
| All20 | BAM v4.2 + Full20 | 20/20 | 0.614 (20) | 0.614 | 11/20 | 0.714 (12) | 0.714 (12) | 0.648 (20) | 0.616 (20) | 2.200 (20) | 40.0 |
| All20 | Full System: Fork@8+2 + v4.2 + Draft | 20/20 | 0.452 (20) | 0.452 | 6/20 | 0.411 (12) | 0.412 (12) | 0.683 (20) | 0.669 (20) | 2.550 (20) | 28.8 |

All20 is a descriptive equal-task average across distinct normalized Medium and Hard protocols, not a new unified benchmark. CVM has no eight-task Hard arm; All20 CVM comparison is unavailable rather than padded with fictitious zeros.
## 4. Paired bootstrap (10,000 draws over tasks; valid-pair metrics and explicit zero-on-failure delivery metrics)
| Cohort | Base | New arm | Metric | n | Base | New | Δ | 95% CI | W/T/L |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | BAM v4.2 + Full20 | original_score | 12 | 0.291 | 0.714 | 0.423 | [0.221,0.634] | 10/0/2 |
| Medium | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 12 | 0.291 | 0.714 | 0.423 | [0.221,0.634] | 10/0/2 |
| Medium | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 12 | 0.250 | 0.917 | 0.667 | [0.417,0.917] | 8/4/0 |
| Medium | Pure H3 | BAM v4.2 + Full20 | appearance | 12 | 0.964 | 0.562 | -0.401 | [-0.552,-0.250] | 0/2/10 |
| Medium | Pure H3 | BAM v4.2 + Full20 | naturalness | 12 | 3.917 | 1.917 | -2.000 | [-2.667,-1.333] | 0/2/10 |
| Medium | Pure H3 | BAM v4.2 + Full20 | calibrated_score | 10 | 0.348 | 0.725 | 0.377 | [0.165,0.603] | 8/0/2 |
| Medium | Pure H3 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.291 | 0.714 | 0.423 | [0.221,0.634] | 10/0/2 |
| Medium | Pure H3 | BAM v4.2 + Full20 | vlm_score | 12 | 0.750 | 0.771 | 0.021 | [-0.130,0.193] | 3/5/4 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 12 | 0.291 | 0.412 | 0.121 | [0.003,0.250] | 6/4/2 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 12 | 0.291 | 0.412 | 0.121 | [0.003,0.250] | 6/4/2 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 12 | 0.250 | 0.500 | 0.250 | [0.000,0.500] | 3/9/0 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 12 | 0.964 | 0.641 | -0.323 | [-0.469,-0.182] | 0/3/9 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 12 | 3.917 | 2.333 | -1.583 | [-2.250,-0.917] | 0/3/9 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 10 | 0.348 | 0.465 | 0.118 | [-0.019,0.268] | 5/3/2 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.291 | 0.412 | 0.121 | [0.003,0.250] | 6/4/2 |
| Medium | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 12 | 0.750 | 0.797 | 0.047 | [-0.068,0.193] | 2/7/3 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 12 | 0.561 | 0.714 | 0.153 | [0.046,0.277] | 9/1/2 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 12 | 0.561 | 0.714 | 0.153 | [0.046,0.277] | 9/1/2 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 12 | 0.583 | 0.917 | 0.333 | [0.083,0.583] | 4/8/0 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 12 | 0.682 | 0.562 | -0.120 | [-0.349,0.130] | 3/1/8 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 12 | 2.583 | 1.917 | -0.667 | [-1.667,0.417] | 3/2/7 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | calibrated_score | 10 | 0.659 | 0.821 | 0.162 | [0.036,0.307] | 7/1/2 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.561 | 0.714 | 0.153 | [0.046,0.277] | 9/1/2 |
| Medium | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 12 | 0.719 | 0.771 | 0.052 | [-0.125,0.245] | 4/4/4 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 12 | 0.561 | 0.412 | -0.149 | [-0.396,0.089] | 5/1/6 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 12 | 0.561 | 0.412 | -0.149 | [-0.396,0.089] | 5/1/6 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 12 | 0.583 | 0.500 | -0.083 | [-0.500,0.333] | 3/5/4 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 12 | 0.682 | 0.641 | -0.042 | [-0.276,0.229] | 3/2/7 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 12 | 2.583 | 2.333 | -0.250 | [-1.333,0.917] | 3/3/6 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 10 | 0.659 | 0.457 | -0.203 | [-0.484,0.067] | 3/1/6 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.561 | 0.412 | -0.149 | [-0.396,0.089] | 5/1/6 |
| Medium | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 12 | 0.719 | 0.797 | 0.078 | [-0.094,0.260] | 4/4/4 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | original_score | 11 | 0.698 | 0.711 | 0.013 | [-0.233,0.279] | 2/2/7 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 12 | 0.640 | 0.714 | 0.074 | [-0.176,0.337] | 3/2/7 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 12 | 0.667 | 0.917 | 0.250 | [0.000,0.500] | 3/9/0 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | appearance | 11 | 0.466 | 0.523 | 0.057 | [-0.131,0.250] | 6/1/4 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | naturalness | 11 | 1.727 | 1.727 | 0.000 | [-0.818,0.818] | 4/3/4 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | calibrated_score | 10 | 0.720 | 0.750 | 0.030 | [-0.240,0.319] | 2/2/6 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | independent_box_score | 11 | 0.698 | 0.711 | 0.013 | [-0.233,0.279] | 2/2/7 |
| Medium | CVM-Qwen + Full20 | BAM v4.2 + Full20 | vlm_score | 11 | 0.773 | 0.750 | -0.023 | [-0.233,0.176] | 4/3/4 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 11 | 0.698 | 0.398 | -0.299 | [-0.468,-0.148] | 0/2/9 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 12 | 0.640 | 0.412 | -0.228 | [-0.425,-0.024] | 1/2/9 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 12 | 0.667 | 0.500 | -0.167 | [-0.500,0.167] | 1/8/3 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 11 | 0.466 | 0.608 | 0.142 | [-0.068,0.392] | 6/3/2 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 11 | 1.727 | 2.182 | 0.455 | [-0.545,1.545] | 4/5/2 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 10 | 0.720 | 0.409 | -0.311 | [-0.493,-0.143] | 0/2/8 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 11 | 0.698 | 0.398 | -0.299 | [-0.468,-0.148] | 0/2/9 |
| Medium | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 11 | 0.773 | 0.818 | 0.045 | [-0.159,0.233] | 4/4/3 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 12 | 0.616 | 0.714 | 0.098 | [-0.061,0.264] | 8/0/4 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 12 | 0.616 | 0.714 | 0.098 | [-0.061,0.264] | 8/0/4 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 12 | 0.500 | 0.917 | 0.417 | [0.167,0.667] | 5/7/0 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 12 | 0.682 | 0.562 | -0.120 | [-0.229,-0.005] | 2/3/7 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 12 | 2.583 | 1.917 | -0.667 | [-1.167,-0.167] | 1/4/7 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | calibrated_score | 11 | 0.672 | 0.776 | 0.104 | [-0.072,0.288] | 7/0/4 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.616 | 0.714 | 0.098 | [-0.061,0.264] | 8/0/4 |
| Medium | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 12 | 0.672 | 0.771 | 0.099 | [-0.016,0.224] | 5/6/1 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 12 | 0.616 | 0.412 | -0.204 | [-0.390,-0.023] | 3/2/7 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 12 | 0.616 | 0.412 | -0.204 | [-0.390,-0.023] | 3/2/7 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 12 | 0.500 | 0.500 | 0.000 | [-0.333,0.333] | 2/8/2 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 12 | 0.682 | 0.641 | -0.042 | [-0.240,0.182] | 4/2/6 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 12 | 2.583 | 2.333 | -0.250 | [-1.083,0.667] | 3/3/6 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 11 | 0.672 | 0.441 | -0.232 | [-0.427,-0.036] | 2/2/7 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.616 | 0.412 | -0.204 | [-0.390,-0.023] | 3/2/7 |
| Medium | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 12 | 0.672 | 0.797 | 0.125 | [-0.042,0.286] | 5/4/3 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 12 | 0.714 | 0.412 | -0.302 | [-0.523,-0.108] | 3/1/8 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 12 | 0.714 | 0.412 | -0.302 | [-0.523,-0.108] | 3/1/8 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 12 | 0.917 | 0.500 | -0.417 | [-0.667,-0.167] | 0/7/5 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 12 | 0.562 | 0.641 | 0.078 | [-0.094,0.250] | 4/6/2 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 12 | 1.917 | 2.333 | 0.417 | [-0.333,1.167] | 4/6/2 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 12 | 0.714 | 0.411 | -0.303 | [-0.524,-0.109] | 3/1/8 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.714 | 0.412 | -0.302 | [-0.523,-0.108] | 3/1/8 |
| Medium | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 12 | 0.771 | 0.797 | 0.026 | [-0.089,0.130] | 4/6/2 |
| Hard | Pure H3 | BAM v4.2 + Full20 | original_score | 8 | 0.512 | 0.463 | -0.049 | [-0.147,0.038] | 1/3/4 |
| Hard | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 8 | 0.512 | 0.463 | -0.049 | [-0.147,0.038] | 1/3/4 |
| Hard | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | Pure H3 | BAM v4.2 + Full20 | appearance | 8 | 0.844 | 0.695 | -0.148 | [-0.359,0.023] | 1/4/3 |
| Hard | Pure H3 | BAM v4.2 + Full20 | naturalness | 8 | 3.125 | 2.625 | -0.500 | [-1.375,0.250] | 1/4/3 |
| Hard | Pure H3 | BAM v4.2 + Full20 | vlm_score | 8 | 0.512 | 0.463 | -0.049 | [-0.147,0.038] | 1/3/4 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 8 | 0.512 | 0.512 | -0.000 | [-0.121,0.123] | 2/3/3 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 8 | 0.512 | 0.512 | -0.000 | [-0.121,0.123] | 2/3/3 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 8 | 0.844 | 0.711 | -0.133 | [-0.328,0.031] | 1/3/4 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 8 | 3.125 | 2.875 | -0.250 | [-0.875,0.250] | 1/5/2 |
| Hard | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 8 | 0.512 | 0.512 | -0.000 | [-0.121,0.123] | 2/3/3 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 8 | 0.423 | 0.463 | 0.039 | [-0.038,0.131] | 2/4/2 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 8 | 0.423 | 0.463 | 0.039 | [-0.038,0.131] | 2/4/2 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 8 | 0.789 | 0.695 | -0.094 | [-0.328,0.141] | 2/2/4 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 8 | 3.125 | 2.625 | -0.500 | [-1.375,0.375] | 1/3/4 |
| Hard | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 8 | 0.423 | 0.463 | 0.039 | [-0.038,0.131] | 2/4/2 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 8 | 0.423 | 0.512 | 0.089 | [-0.017,0.205] | 3/2/3 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 8 | 0.423 | 0.512 | 0.089 | [-0.017,0.205] | 3/2/3 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 8 | 0.789 | 0.711 | -0.078 | [-0.281,0.109] | 2/3/3 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 8 | 3.125 | 2.875 | -0.250 | [-0.875,0.375] | 2/3/3 |
| Hard | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 8 | 0.423 | 0.512 | 0.089 | [-0.017,0.205] | 3/2/3 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 8 | 0.451 | 0.463 | 0.012 | [-0.101,0.120] | 2/4/2 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 8 | 0.451 | 0.463 | 0.012 | [-0.101,0.120] | 2/4/2 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 8 | 0.820 | 0.695 | -0.125 | [-0.383,0.102] | 2/2/4 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 8 | 3.000 | 2.625 | -0.375 | [-1.500,0.625] | 2/3/3 |
| Hard | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 8 | 0.451 | 0.463 | 0.012 | [-0.101,0.120] | 2/4/2 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 8 | 0.451 | 0.512 | 0.062 | [-0.006,0.150] | 3/3/2 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 8 | 0.451 | 0.512 | 0.062 | [-0.006,0.150] | 3/3/2 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 8 | 0.820 | 0.711 | -0.109 | [-0.344,0.102] | 2/2/4 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 8 | 3.000 | 2.875 | -0.125 | [-1.000,0.750] | 2/4/2 |
| Hard | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 8 | 0.451 | 0.512 | 0.062 | [-0.006,0.150] | 3/3/2 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 8 | 0.463 | 0.512 | 0.049 | [-0.075,0.175] | 4/2/2 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 8 | 0.463 | 0.512 | 0.049 | [-0.075,0.175] | 4/2/2 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 8 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/8/0 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 8 | 0.695 | 0.711 | 0.016 | [-0.078,0.102] | 3/3/2 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 8 | 2.625 | 2.875 | 0.250 | [-0.250,0.750] | 3/4/1 |
| Hard | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 8 | 0.463 | 0.512 | 0.049 | [-0.075,0.175] | 4/2/2 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | original_score | 4 | 0.630 | 0.969 | 0.339 | [0.055,0.624] | 3/0/1 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.630 | 0.969 | 0.339 | [0.055,0.624] | 3/0/1 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | appearance | 4 | 0.969 | 0.422 | -0.547 | [-0.609,-0.469] | 0/0/4 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | naturalness | 4 | 4.000 | 1.250 | -2.750 | [-3.000,-2.250] | 0/0/4 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.627 | 0.969 | 0.342 | [0.061,0.624] | 3/0/1 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.629 | 0.969 | 0.340 | [0.055,0.625] | 3/0/1 |
| Spatial | Pure H3 | BAM v4.2 + Full20 | vlm_score | 4 | 0.844 | 0.734 | -0.109 | [-0.281,0.000] | 0/2/2 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.630 | 0.773 | 0.143 | [0.000,0.364] | 2/2/0 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.630 | 0.773 | 0.143 | [0.000,0.364] | 2/2/0 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.750 | 0.750 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.969 | 0.797 | -0.172 | [-0.422,0.000] | 0/2/2 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 4.000 | 3.000 | -1.000 | [-2.250,0.000] | 0/2/2 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.627 | 0.770 | 0.143 | [0.000,0.364] | 2/2/0 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.629 | 0.773 | 0.144 | [0.000,0.366] | 2/2/0 |
| Spatial | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.844 | 0.812 | -0.031 | [-0.094,0.000] | 0/3/1 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.836 | 0.969 | 0.134 | [-0.059,0.466] | 2/0/2 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.836 | 0.969 | 0.134 | [-0.059,0.466] | 2/0/2 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.578 | 0.422 | -0.156 | [-0.500,0.219] | 1/0/3 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 2.250 | 1.250 | -1.000 | [-2.500,0.500] | 1/1/2 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.836 | 0.969 | 0.134 | [-0.059,0.466] | 2/0/2 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.835 | 0.969 | 0.135 | [-0.059,0.469] | 2/0/2 |
| Spatial | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.688 | 0.734 | 0.047 | [-0.266,0.375] | 2/1/1 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.836 | 0.773 | -0.063 | [-0.551,0.448] | 1/0/3 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.836 | 0.773 | -0.063 | [-0.551,0.448] | 1/0/3 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 1.000 | 0.750 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.578 | 0.797 | 0.219 | [-0.312,0.750] | 2/1/1 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.250 | 3.000 | 0.750 | [-1.750,3.000] | 2/1/1 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.836 | 0.770 | -0.065 | [-0.553,0.448] | 1/0/3 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.835 | 0.773 | -0.062 | [-0.551,0.451] | 1/0/3 |
| Spatial | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.688 | 0.812 | 0.125 | [-0.062,0.375] | 2/1/1 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.995 | 0.969 | -0.026 | [-0.062,-0.002] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.995 | 0.969 | -0.026 | [-0.062,-0.002] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.297 | 0.422 | 0.125 | [-0.156,0.438] | 3/0/1 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 1.000 | 1.250 | 0.250 | [-0.750,1.500] | 1/2/1 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.992 | 0.969 | -0.022 | [-0.062,-0.001] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.995 | 0.969 | -0.026 | [-0.062,-0.002] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.703 | 0.734 | 0.031 | [-0.219,0.281] | 2/0/2 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.995 | 0.773 | -0.222 | [-0.536,-0.032] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.995 | 0.773 | -0.222 | [-0.536,-0.032] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 1.000 | 0.750 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.297 | 0.797 | 0.500 | [0.156,0.844] | 4/0/0 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.000 | 3.000 | 2.000 | [0.500,3.500] | 3/1/0 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.992 | 0.770 | -0.221 | [-0.529,-0.032] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.995 | 0.773 | -0.222 | [-0.536,-0.032] | 0/1/3 |
| Spatial | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.703 | 0.812 | 0.109 | [-0.031,0.281] | 2/1/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.856 | 0.969 | 0.114 | [-0.061,0.401] | 3/0/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.856 | 0.969 | 0.114 | [-0.061,0.401] | 3/0/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.469 | 0.422 | -0.047 | [-0.328,0.188] | 1/2/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 1.750 | 1.250 | -0.500 | [-1.500,0.000] | 0/3/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.856 | 0.969 | 0.114 | [-0.061,0.401] | 3/0/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.856 | 0.969 | 0.114 | [-0.061,0.401] | 3/0/1 |
| Spatial | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.484 | 0.734 | 0.250 | [0.031,0.469] | 3/1/0 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.856 | 0.773 | -0.083 | [-0.506,0.289] | 2/0/2 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.856 | 0.773 | -0.083 | [-0.506,0.289] | 2/0/2 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.750 | 0.750 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.469 | 0.797 | 0.328 | [0.000,0.656] | 2/2/0 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.750 | 3.000 | 1.250 | [0.000,2.500] | 2/2/0 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.856 | 0.770 | -0.086 | [-0.506,0.287] | 2/0/2 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.856 | 0.773 | -0.083 | [-0.506,0.289] | 2/0/2 |
| Spatial | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.484 | 0.812 | 0.328 | [0.016,0.531] | 3/0/1 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.969 | 0.773 | -0.196 | [-0.506,0.008] | 1/1/2 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.969 | 0.773 | -0.196 | [-0.506,0.008] | 1/1/2 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 1.000 | 0.750 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.422 | 0.797 | 0.375 | [0.125,0.531] | 3/1/0 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.250 | 3.000 | 1.750 | [0.500,2.750] | 3/1/0 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.969 | 0.770 | -0.199 | [-0.506,0.003] | 1/1/2 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.969 | 0.773 | -0.196 | [-0.506,0.008] | 1/1/2 |
| Spatial | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.734 | 0.812 | 0.078 | [-0.078,0.281] | 2/1/1 |
| Motion | Pure H3 | BAM v4.2 + Full20 | original_score | 4 | 0.000 | 0.391 | 0.391 | [0.105,0.802] | 4/0/0 |
| Motion | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.000 | 0.391 | 0.391 | [0.105,0.802] | 4/0/0 |
| Motion | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 1.000 | 1.000 | [1.000,1.000] | 4/0/0 |
| Motion | Pure H3 | BAM v4.2 + Full20 | appearance | 4 | 0.953 | 0.703 | -0.250 | [-0.547,-0.047] | 0/1/3 |
| Motion | Pure H3 | BAM v4.2 + Full20 | naturalness | 4 | 3.750 | 2.500 | -1.250 | [-2.500,-0.250] | 0/1/3 |
| Motion | Pure H3 | BAM v4.2 + Full20 | calibrated_score | 2 | 0.000 | 0.121 | 0.121 | [0.033,0.209] | 2/0/0 |
| Motion | Pure H3 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.000 | 0.391 | 0.391 | [0.105,0.802] | 4/0/0 |
| Motion | Pure H3 | BAM v4.2 + Full20 | vlm_score | 4 | 0.688 | 0.812 | 0.125 | [0.000,0.375] | 1/3/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.000 | 0.150 | 0.150 | [0.042,0.258] | 3/1/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.000 | 0.150 | 0.150 | [0.042,0.258] | 3/1/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.750 | 0.750 | [0.250,1.000] | 3/1/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.953 | 0.500 | -0.453 | [-0.688,-0.219] | 0/0/4 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.750 | 1.750 | -2.000 | [-3.000,-1.000] | 0/0/4 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 2 | 0.000 | 0.161 | 0.161 | [0.085,0.237] | 2/0/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.000 | 0.150 | 0.150 | [0.042,0.258] | 3/1/0 |
| Motion | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.688 | 0.812 | 0.125 | [0.000,0.375] | 1/3/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.175 | 0.391 | 0.216 | [0.071,0.408] | 4/0/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.175 | 0.391 | 0.216 | [0.071,0.408] | 4/0/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.250 | 1.000 | 0.750 | [0.250,1.000] | 3/1/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.531 | 0.703 | 0.172 | [-0.219,0.562] | 2/0/2 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 1.750 | 2.500 | 0.750 | [-1.000,2.500] | 2/0/2 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | calibrated_score | 2 | 0.282 | 0.605 | 0.323 | [0.152,0.494] | 2/0/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.175 | 0.391 | 0.216 | [0.071,0.408] | 4/0/0 |
| Motion | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.547 | 0.812 | 0.266 | [-0.062,0.594] | 2/1/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.175 | 0.150 | -0.025 | [-0.344,0.161] | 3/0/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.175 | 0.150 | -0.025 | [-0.344,0.161] | 3/0/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.250 | 0.750 | 0.500 | [-0.500,1.000] | 3/0/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.531 | 0.500 | -0.031 | [-0.234,0.328] | 1/0/3 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.750 | 1.750 | 0.000 | [-1.000,1.250] | 1/1/2 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 2 | 0.282 | 0.119 | -0.163 | [-0.505,0.179] | 1/0/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.175 | 0.150 | -0.025 | [-0.344,0.161] | 3/0/1 |
| Motion | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.547 | 0.812 | 0.266 | [-0.062,0.594] | 2/1/1 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.572 | 0.391 | -0.181 | [-0.685,0.302] | 1/0/3 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.572 | 0.391 | -0.181 | [-0.685,0.302] | 1/0/3 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.438 | 0.703 | 0.266 | [0.062,0.484] | 3/1/0 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 1.500 | 2.500 | 1.000 | [0.250,1.750] | 3/1/0 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | calibrated_score | 3 | 0.608 | 0.414 | -0.194 | [-0.867,0.463] | 1/0/2 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.572 | 0.391 | -0.181 | [-0.685,0.302] | 1/0/3 |
| Motion | CVM-Qwen + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 1.000 | 0.812 | -0.188 | [-0.562,0.000] | 0/3/1 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.572 | 0.150 | -0.422 | [-0.676,-0.168] | 0/0/4 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.572 | 0.150 | -0.422 | [-0.676,-0.168] | 0/0/4 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.750 | 0.750 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.438 | 0.500 | 0.062 | [0.000,0.188] | 1/3/0 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.500 | 1.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 3 | 0.608 | 0.108 | -0.501 | [-0.815,-0.151] | 0/0/3 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.572 | 0.150 | -0.422 | [-0.676,-0.168] | 0/0/4 |
| Motion | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 1.000 | 0.812 | -0.188 | [-0.562,0.000] | 0/3/1 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.462 | 0.391 | -0.071 | [-0.264,0.123] | 2/0/2 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.462 | 0.391 | -0.071 | [-0.264,0.123] | 2/0/2 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.859 | 0.703 | -0.156 | [-0.234,-0.047] | 0/1/3 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 3.250 | 2.500 | -0.750 | [-1.000,-0.250] | 0/1/3 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | calibrated_score | 3 | 0.616 | 0.511 | -0.105 | [-0.313,0.212] | 1/0/2 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.462 | 0.391 | -0.071 | [-0.264,0.123] | 2/0/2 |
| Motion | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.812 | 0.812 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.462 | 0.150 | -0.312 | [-0.638,-0.025] | 1/0/3 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.462 | 0.150 | -0.312 | [-0.638,-0.025] | 1/0/3 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.750 | 0.750 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.859 | 0.500 | -0.359 | [-0.500,-0.219] | 0/0/4 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.250 | 1.750 | -1.500 | [-2.000,-1.000] | 0/0/4 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 3 | 0.616 | 0.172 | -0.444 | [-0.787,-0.188] | 0/0/3 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.462 | 0.150 | -0.312 | [-0.638,-0.025] | 1/0/3 |
| Motion | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.812 | 0.812 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.391 | 0.150 | -0.241 | [-0.743,0.040] | 2/0/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.391 | 0.150 | -0.241 | [-0.743,0.040] | 2/0/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 1.000 | 0.750 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.703 | 0.500 | -0.203 | [-0.422,0.000] | 0/2/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.500 | 1.750 | -0.750 | [-1.500,0.000] | 0/2/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.391 | 0.151 | -0.241 | [-0.742,0.040] | 2/0/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.391 | 0.150 | -0.241 | [-0.743,0.040] | 2/0/2 |
| Motion | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.812 | 0.812 | 0.000 | [0.000,0.000] | 0/4/0 |
| Count | Pure H3 | BAM v4.2 + Full20 | original_score | 4 | 0.242 | 0.781 | 0.539 | [0.141,0.875] | 3/0/1 |
| Count | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.242 | 0.781 | 0.539 | [0.141,0.875] | 3/0/1 |
| Count | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.750 | 0.750 | [0.250,1.000] | 3/1/0 |
| Count | Pure H3 | BAM v4.2 + Full20 | appearance | 4 | 0.969 | 0.562 | -0.406 | [-0.750,-0.094] | 0/1/3 |
| Count | Pure H3 | BAM v4.2 + Full20 | naturalness | 4 | 4.000 | 2.000 | -2.000 | [-3.500,-0.500] | 0/1/3 |
| Count | Pure H3 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.242 | 0.781 | 0.539 | [0.141,0.875] | 3/0/1 |
| Count | Pure H3 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.242 | 0.781 | 0.539 | [0.141,0.875] | 3/0/1 |
| Count | Pure H3 | BAM v4.2 + Full20 | vlm_score | 4 | 0.719 | 0.766 | 0.047 | [-0.312,0.406] | 2/0/2 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.242 | 0.312 | 0.070 | [-0.188,0.414] | 1/1/2 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.242 | 0.312 | 0.070 | [-0.188,0.414] | 1/1/2 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.969 | 0.625 | -0.344 | [-0.562,-0.094] | 0/1/3 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 4.000 | 2.250 | -1.750 | [-2.750,-0.500] | 0/1/3 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.242 | 0.312 | 0.070 | [-0.188,0.414] | 1/1/2 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.242 | 0.312 | 0.070 | [-0.188,0.414] | 1/1/2 |
| Count | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.719 | 0.766 | 0.047 | [-0.188,0.375] | 1/1/2 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.672 | 0.781 | 0.109 | [0.016,0.203] | 3/1/0 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.672 | 0.781 | 0.109 | [0.016,0.203] | 3/1/0 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.500 | 0.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.938 | 0.562 | -0.375 | [-0.656,-0.094] | 0/1/3 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 3.750 | 2.000 | -1.750 | [-2.750,-0.500] | 0/1/3 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.672 | 0.781 | 0.109 | [0.016,0.203] | 3/1/0 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.672 | 0.781 | 0.109 | [0.016,0.203] | 3/1/0 |
| Count | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.922 | 0.766 | -0.156 | [-0.312,0.000] | 0/2/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.672 | 0.312 | -0.359 | [-0.750,0.016] | 1/1/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.672 | 0.312 | -0.359 | [-0.750,0.016] | 1/1/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.500 | 0.000 | -0.500 | [-1.000,0.000] | 0/2/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.938 | 0.625 | -0.312 | [-0.469,-0.094] | 0/1/3 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.750 | 2.250 | -1.500 | [-2.000,-0.500] | 0/1/3 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.672 | 0.312 | -0.359 | [-0.750,0.016] | 1/1/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.672 | 0.312 | -0.359 | [-0.750,0.016] | 1/1/2 |
| Count | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.922 | 0.766 | -0.156 | [-0.328,0.000] | 0/2/2 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | original_score | 3 | 0.469 | 0.792 | 0.323 | [-0.031,1.000] | 1/1/1 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.352 | 0.781 | 0.430 | [-0.016,0.875] | 2/1/1 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.250 | 0.750 | 0.500 | [0.000,1.000] | 2/2/0 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | appearance | 3 | 0.729 | 0.417 | -0.312 | [-0.375,-0.188] | 0/0/3 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | naturalness | 3 | 3.000 | 1.333 | -1.667 | [-2.000,-1.000] | 0/0/3 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | calibrated_score | 3 | 0.469 | 0.792 | 0.323 | [-0.031,1.000] | 1/1/1 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | independent_box_score | 3 | 0.469 | 0.792 | 0.323 | [-0.031,1.000] | 1/1/1 |
| Count | CVM-Qwen + Full20 | BAM v4.2 + Full20 | vlm_score | 3 | 0.562 | 0.688 | 0.125 | [-0.312,0.562] | 2/0/1 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 3 | 0.469 | 0.229 | -0.240 | [-0.500,0.000] | 0/1/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.352 | 0.312 | -0.039 | [-0.375,0.367] | 1/1/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.250 | 0.000 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 3 | 0.729 | 0.500 | -0.229 | [-0.375,0.062] | 1/0/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 3 | 3.000 | 1.667 | -1.333 | [-2.000,0.000] | 0/1/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 3 | 0.469 | 0.229 | -0.240 | [-0.500,0.000] | 0/1/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 3 | 0.469 | 0.229 | -0.240 | [-0.500,0.000] | 0/1/2 |
| Count | CVM-Qwen + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 3 | 0.562 | 0.833 | 0.271 | [-0.188,0.562] | 2/0/1 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.531 | 0.781 | 0.250 | [-0.062,0.531] | 3/0/1 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.531 | 0.781 | 0.250 | [-0.062,0.531] | 3/0/1 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.750 | 0.750 | [0.250,1.000] | 3/1/0 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.719 | 0.562 | -0.156 | [-0.328,0.078] | 1/0/3 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 2.750 | 2.000 | -0.750 | [-1.750,0.500] | 1/0/3 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | calibrated_score | 4 | 0.531 | 0.781 | 0.250 | [-0.062,0.531] | 3/0/1 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | independent_box_score | 4 | 0.531 | 0.781 | 0.250 | [-0.062,0.531] | 3/0/1 |
| Count | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.719 | 0.766 | 0.047 | [-0.172,0.281] | 2/1/1 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.531 | 0.312 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.531 | 0.312 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.719 | 0.625 | -0.094 | [-0.312,0.125] | 2/0/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.750 | 2.250 | -0.500 | [-1.500,0.500] | 1/1/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.531 | 0.312 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.531 | 0.312 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Count | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.719 | 0.766 | 0.047 | [-0.281,0.375] | 2/0/2 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.781 | 0.312 | -0.469 | [-0.797,-0.188] | 0/0/4 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.781 | 0.312 | -0.469 | [-0.797,-0.188] | 0/0/4 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.750 | 0.000 | -0.750 | [-1.000,-0.250] | 0/1/3 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.562 | 0.625 | 0.062 | [0.000,0.188] | 1/3/0 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.000 | 2.250 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 4 | 0.781 | 0.312 | -0.469 | [-0.797,-0.188] | 0/0/4 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 4 | 0.781 | 0.312 | -0.469 | [-0.797,-0.188] | 0/0/4 |
| Count | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.766 | 0.766 | 0.000 | [-0.297,0.234] | 2/1/1 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | original_score | 4 | 0.691 | 0.676 | -0.015 | [-0.100,0.105] | 1/0/3 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.691 | 0.676 | -0.015 | [-0.100,0.105] | 1/0/3 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | appearance | 4 | 0.859 | 0.906 | 0.047 | [0.000,0.141] | 1/3/0 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | naturalness | 4 | 3.250 | 3.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| VGIF | Pure H3 | BAM v4.2 + Full20 | vlm_score | 4 | 0.691 | 0.676 | -0.015 | [-0.100,0.105] | 1/0/3 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.691 | 0.608 | -0.084 | [-0.258,0.086] | 1/0/3 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.691 | 0.608 | -0.084 | [-0.258,0.086] | 1/0/3 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.859 | 0.875 | 0.016 | [-0.062,0.125] | 1/1/2 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.250 | 3.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| VGIF | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.691 | 0.608 | -0.084 | [-0.258,0.086] | 1/0/3 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.597 | 0.676 | 0.079 | [-0.083,0.241] | 2/0/2 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.597 | 0.676 | 0.079 | [-0.083,0.241] | 2/0/2 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.859 | 0.906 | 0.047 | [-0.188,0.375] | 1/1/2 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-1.000,1.250] | 1/1/2 |
| VGIF | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.597 | 0.676 | 0.079 | [-0.083,0.241] | 2/0/2 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.597 | 0.608 | 0.011 | [-0.081,0.138] | 1/0/3 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.597 | 0.608 | 0.011 | [-0.081,0.138] | 1/0/3 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.859 | 0.875 | 0.016 | [-0.188,0.234] | 1/2/1 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| VGIF | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.597 | 0.608 | 0.011 | [-0.081,0.138] | 1/0/3 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.568 | 0.676 | 0.108 | [-0.012,0.229] | 2/1/1 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.568 | 0.676 | 0.108 | [-0.012,0.229] | 2/1/1 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.906 | 0.906 | 0.000 | [-0.141,0.141] | 1/2/1 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| VGIF | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.568 | 0.676 | 0.108 | [-0.012,0.229] | 2/1/1 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.568 | 0.608 | 0.040 | [-0.021,0.122] | 2/0/2 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.568 | 0.608 | 0.040 | [-0.021,0.122] | 2/0/2 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.906 | 0.875 | -0.031 | [-0.062,0.000] | 0/2/2 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.568 | 0.608 | 0.040 | [-0.021,0.122] | 2/0/2 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.676 | 0.608 | -0.068 | [-0.215,0.021] | 2/0/2 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.676 | 0.608 | -0.068 | [-0.215,0.021] | 2/0/2 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.906 | 0.875 | -0.031 | [-0.188,0.125] | 1/1/2 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| VGIF | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.676 | 0.608 | -0.068 | [-0.215,0.021] | 2/0/2 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | original_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | appearance | 4 | 0.828 | 0.484 | -0.344 | [-0.594,-0.094] | 0/1/3 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | naturalness | 4 | 3.000 | 1.750 | -1.250 | [-2.500,-0.250] | 0/1/3 |
| PhyGen | Pure H3 | BAM v4.2 + Full20 | vlm_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.828 | 0.547 | -0.281 | [-0.562,0.000] | 0/2/2 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 3.000 | 2.250 | -0.750 | [-1.500,0.000] | 0/2/2 |
| PhyGen | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.250 | 0.250 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.250 | 0.250 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.719 | 0.484 | -0.234 | [-0.516,0.031] | 1/1/2 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 2.750 | 1.750 | -1.000 | [-2.250,0.000] | 0/2/2 |
| PhyGen | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.250 | 0.250 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.719 | 0.547 | -0.172 | [-0.469,0.125] | 1/1/2 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.750 | 2.250 | -0.500 | [-1.500,0.500] | 1/1/2 |
| PhyGen | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 4 | 0.734 | 0.484 | -0.250 | [-0.656,0.156] | 1/0/3 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 4 | 2.500 | 1.750 | -0.750 | [-2.500,1.000] | 1/1/2 |
| PhyGen | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 4 | 0.333 | 0.250 | -0.083 | [-0.250,0.000] | 0/3/1 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.734 | 0.547 | -0.188 | [-0.625,0.250] | 2/0/2 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 2.500 | 2.250 | -0.250 | [-2.000,1.500] | 2/0/2 |
| PhyGen | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.333 | 0.417 | 0.083 | [0.000,0.250] | 1/3/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 4 | 0.000 | 0.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 4 | 0.484 | 0.547 | 0.062 | [0.000,0.141] | 2/2/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 4 | 1.750 | 2.250 | 0.500 | [0.000,1.000] | 2/2/0 |
| PhyGen | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 4 | 0.250 | 0.417 | 0.167 | [0.000,0.333] | 2/2/0 |
| All20 | Pure H3 | BAM v4.2 + Full20 | original_score | 20 | 0.379 | 0.614 | 0.234 | [0.078,0.406] | 11/3/6 |
| All20 | Pure H3 | BAM v4.2 + Full20 | delivery_adjusted_score | 20 | 0.379 | 0.614 | 0.234 | [0.078,0.406] | 11/3/6 |
| All20 | Pure H3 | BAM v4.2 + Full20 | delivery_strict_pass | 20 | 0.150 | 0.550 | 0.400 | [0.200,0.600] | 8/12/0 |
| All20 | Pure H3 | BAM v4.2 + Full20 | appearance | 20 | 0.916 | 0.616 | -0.300 | [-0.428,-0.169] | 1/6/13 |
| All20 | Pure H3 | BAM v4.2 + Full20 | naturalness | 20 | 3.600 | 2.200 | -1.400 | [-2.000,-0.800] | 1/6/13 |
| All20 | Pure H3 | BAM v4.2 + Full20 | calibrated_score | 10 | 0.348 | 0.725 | 0.377 | [0.165,0.603] | 8/0/2 |
| All20 | Pure H3 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.291 | 0.714 | 0.423 | [0.221,0.634] | 10/0/2 |
| All20 | Pure H3 | BAM v4.2 + Full20 | vlm_score | 20 | 0.655 | 0.648 | -0.007 | [-0.105,0.099] | 4/8/8 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 20 | 0.379 | 0.452 | 0.073 | [-0.017,0.171] | 8/7/5 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 20 | 0.379 | 0.452 | 0.073 | [-0.017,0.171] | 8/7/5 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 20 | 0.150 | 0.300 | 0.150 | [0.000,0.300] | 3/17/0 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 20 | 0.916 | 0.669 | -0.247 | [-0.369,-0.128] | 1/6/13 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 20 | 3.600 | 2.550 | -1.050 | [-1.600,-0.500] | 1/8/11 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 10 | 0.348 | 0.465 | 0.118 | [-0.019,0.268] | 5/3/2 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.291 | 0.412 | 0.121 | [0.003,0.250] | 6/4/2 |
| All20 | Pure H3 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 20 | 0.655 | 0.683 | 0.028 | [-0.058,0.124] | 4/10/6 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | original_score | 20 | 0.506 | 0.614 | 0.108 | [0.031,0.196] | 11/5/4 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 20 | 0.506 | 0.614 | 0.108 | [0.031,0.196] | 11/5/4 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 20 | 0.350 | 0.550 | 0.200 | [0.050,0.400] | 4/16/0 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | appearance | 20 | 0.725 | 0.616 | -0.109 | [-0.272,0.069] | 5/3/12 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | naturalness | 20 | 2.800 | 2.200 | -0.600 | [-1.300,0.150] | 4/5/11 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | calibrated_score | 10 | 0.659 | 0.821 | 0.162 | [0.036,0.307] | 7/1/2 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.561 | 0.714 | 0.153 | [0.046,0.277] | 9/1/2 |
| All20 | BAM v3.2 + Full20 | BAM v4.2 + Full20 | vlm_score | 20 | 0.601 | 0.648 | 0.047 | [-0.064,0.167] | 6/8/6 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 20 | 0.506 | 0.452 | -0.054 | [-0.222,0.097] | 8/3/9 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 20 | 0.506 | 0.452 | -0.054 | [-0.222,0.097] | 8/3/9 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 20 | 0.350 | 0.300 | -0.050 | [-0.300,0.200] | 3/13/4 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 20 | 0.725 | 0.669 | -0.056 | [-0.219,0.125] | 5/5/10 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 20 | 2.800 | 2.550 | -0.250 | [-0.950,0.500] | 5/6/9 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 10 | 0.659 | 0.457 | -0.203 | [-0.484,0.067] | 3/1/6 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.561 | 0.412 | -0.149 | [-0.396,0.089] | 5/1/6 |
| All20 | BAM v3.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 20 | 0.601 | 0.683 | 0.082 | [-0.029,0.199] | 7/6/7 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | original_score | 20 | 0.550 | 0.614 | 0.064 | [-0.043,0.180] | 10/4/6 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_adjusted_score | 20 | 0.550 | 0.614 | 0.064 | [-0.043,0.180] | 10/4/6 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | delivery_strict_pass | 20 | 0.300 | 0.550 | 0.250 | [0.050,0.450] | 5/15/0 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | appearance | 20 | 0.738 | 0.616 | -0.122 | [-0.244,-0.006] | 4/5/11 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | naturalness | 20 | 2.750 | 2.200 | -0.550 | [-1.050,-0.050] | 3/7/10 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | calibrated_score | 11 | 0.672 | 0.776 | 0.104 | [-0.072,0.288] | 7/0/4 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | independent_box_score | 12 | 0.616 | 0.714 | 0.098 | [-0.061,0.264] | 8/0/4 |
| All20 | BAM v4.1-norm + Full20 | BAM v4.2 + Full20 | vlm_score | 20 | 0.583 | 0.648 | 0.064 | [-0.017,0.152] | 7/10/3 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 20 | 0.550 | 0.452 | -0.098 | [-0.237,0.027] | 6/5/9 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 20 | 0.550 | 0.452 | -0.098 | [-0.237,0.027] | 6/5/9 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 20 | 0.300 | 0.300 | 0.000 | [-0.200,0.200] | 2/16/2 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 20 | 0.738 | 0.669 | -0.069 | [-0.222,0.097] | 6/4/10 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 20 | 2.750 | 2.550 | -0.200 | [-0.800,0.450] | 5/7/8 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 11 | 0.672 | 0.441 | -0.232 | [-0.427,-0.036] | 2/2/7 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.616 | 0.412 | -0.204 | [-0.390,-0.023] | 3/2/7 |
| All20 | BAM v4.1-norm + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 20 | 0.583 | 0.683 | 0.100 | [-0.004,0.208] | 8/7/5 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | original_score | 20 | 0.614 | 0.452 | -0.162 | [-0.330,-0.015] | 7/3/10 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_adjusted_score | 20 | 0.614 | 0.452 | -0.162 | [-0.330,-0.015] | 7/3/10 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | delivery_strict_pass | 20 | 0.550 | 0.300 | -0.250 | [-0.450,-0.100] | 0/15/5 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | appearance | 20 | 0.616 | 0.669 | 0.053 | [-0.062,0.166] | 7/9/4 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | naturalness | 20 | 2.200 | 2.550 | 0.350 | [-0.150,0.850] | 7/10/3 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | calibrated_score | 12 | 0.714 | 0.411 | -0.303 | [-0.524,-0.109] | 3/1/8 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | independent_box_score | 12 | 0.714 | 0.412 | -0.302 | [-0.523,-0.108] | 3/1/8 |
| All20 | BAM v4.2 + Full20 | Full System: Fork@8+2 + v4.2 + Draft | vlm_score | 20 | 0.648 | 0.683 | 0.035 | [-0.052,0.120] | 8/8/4 |
## 5. Explicit target verdict
- Standalone all12 0.714 vs CVM 0.640; common valid-11 0.711 vs 0.698. User's strict rounded point thresholds >.640 and >.698: **True**.
- Common appearance 0.523 vs 0.466; >.466 requirement **True**, .75 aspiration False. Coding compression on known billed usage 14.69× (unknown core-usage calls: 0; >10× confirmed: True). Full beat-CVM conjunctive point target **True**. Bootstrap intervals are separate; no claim of statistical decisiveness if a paired interval includes zero.
- Hard: Pure 0.512, v4.1 0.451, standalone 0.463, integrated 0.512. Standalone/integrated exceed Pure: False/False.
## 6. Cost / NFE / timing
| Cohort | Method | Mean coding tokens (n) | Input | Cache | Output | Reasoning | Coding wall s | CPU proxy s | First round s | Gate s | H3 s | Recorded service s | NFE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | 0 (12) | NA | NA | NA | NA | 0.0 | NA | NA | NA | 108.6 | 108.6 | 20.0 |
| Medium | BAM v3.2 + Full20 | 27986 (12) | 9518 | 0 | 18468 | 13928 | 462.6 | 16.9 | NA | NA | 293.7 | 866.3 | 40.0 |
| Medium | CVM-Qwen + Full20 | 489131 (12) | 459538 | 0 | 29593 | 6737 | 1799.2 | 85.6 | NA | NA | 284.8 | 1946.7 | 38.3 |
| Medium | BAM v4.1-norm + Full20 | 35713 (12) | 14690 | 0 | 21023 | 13223 | 864.3 | 22.9 | NA | NA | 291.5 | 1264.4 | 40.0 |
| Medium | BAM v4.2 + Full20 | 33304 (12) | 14522 | 0 | 18782 | 12582 | 570.3 | 9.5 | 108.6 | 0.0 | 329.9 | 1008.8 | 40.0 |
| Medium | Full System: Fork@8+2 + v4.2 + Draft | 28243 (12) | 12311 | 0 | 15932 | 11433 | 489.4 | 7.6 | 57.3 | 5.9 | 326.2 | 824.8 | 28.7 |
| Hard | Pure H3 | 0 (8) | NA | NA | NA | NA | 0.0 | NA | NA | NA | 108.6 | 108.6 | 20.0 |
| Hard | BAM v3.2 + Full20 | 61625 (8) | 13779 | 0 | 47846 | 38010 | 1280.1 | 15.0 | NA | NA | 292.6 | 1678.0 | 40.0 |
| Hard | BAM v4.1-norm + Full20 | 53601 (8) | 17056 | 0 | 36545 | 17603 | 1267.8 | 22.4 | NA | NA | 288.0 | 1664.4 | 40.0 |
| Hard | BAM v4.2 + Full20 | 53310 (8) | 16833 | 0 | 36477 | 20246 | 1125.8 | 10.7 | 108.6 | 0.0 | 327.4 | 1561.9 | 40.0 |
| Hard | Full System: Fork@8+2 + v4.2 + Draft | 50038 (8) | 15110 | 0 | 34928 | 19037 | 1072.4 | 9.6 | 55.0 | 6.6 | 340.2 | 1432.1 | 29.0 |
| All20 | Pure H3 | 0 (20) | NA | NA | NA | NA | 0.0 | NA | NA | NA | 108.6 | 108.6 | 20.0 |
| All20 | BAM v3.2 + Full20 | 41442 (20) | 11223 | 0 | 30219 | 23561 | 789.6 | 16.1 | NA | NA | 293.3 | 1191.0 | 40.0 |
| All20 | BAM v4.1-norm + Full20 | 42868 (20) | 15636 | 0 | 27232 | 14975 | 1025.7 | 22.7 | NA | NA | 290.1 | 1424.4 | 40.0 |
| All20 | BAM v4.2 + Full20 | 41307 (20) | 15447 | 0 | 25860 | 15647 | 792.5 | 9.9 | 108.6 | 0.0 | 328.9 | 1230.0 | 40.0 |
| All20 | Full System: Fork@8+2 + v4.2 + Draft | 36961 (20) | 13431 | 0 | 23530 | 14475 | 722.6 | 8.4 | 56.4 | 6.2 | 332.0 | 1067.7 | 28.8 |
- Coding is performed once per prompt physically in P15; the separate deployment cost models bill its full B4/repair/audit cost for each hypothetical code-guided arm, and zero for integrated PASS. All returned provider usage, including rejected/aborted attempts, is retained. Missing interrupted usage remains a lower bound. Cached input and reasoning are subsets, not added a second time.
- Standalone counts 40 NFE for full20 source + output; integrated uses frozen P13 R4 policy (22/30 if delivered). Actual P15 new H3 generation count and modeled deployment NFE are different. P13 first-round timings exclude cold load/one-time movement per its own receipts; the mixed resident timings are not a simultaneous latency benchmark.
### Matched delivered CVM Medium cost pairs
| New arm | Metric | n | CVM | New | Ratio |
|---|---|---:|---:|---:|---:|
| BAM v4.2 + Full20 | coding_tokens | 11 | 487946.0 | 32418.5 | 15.05× |
| BAM v4.2 + Full20 | coding_wall_s | 11 | 1553.1 | 559.8 | 2.77× |
| BAM v4.2 + Full20 | proxy_cpu_wall_s | 11 | 88.1 | 9.4 | 9.35× |
| BAM v4.2 + Full20 | h3_service_s | 11 | 284.8 | 329.1 | 0.87× |
| BAM v4.2 + Full20 | service_sum_s | 11 | 1946.7 | 997.7 | 1.95× |
| BAM v4.2 + Full20 | total_dit_nfe | 11 | 40.0 | 40.0 | 1.00× |
| Full System: Fork@8+2 + v4.2 + Draft | coding_tokens | 11 | 487946.0 | 26896.9 | 18.14× |
| Full System: Fork@8+2 + v4.2 + Draft | coding_wall_s | 11 | 1553.1 | 471.5 | 3.29× |
| Full System: Fork@8+2 + v4.2 + Draft | proxy_cpu_wall_s | 11 | 88.1 | 7.3 | 12.00× |
| Full System: Fork@8+2 + v4.2 + Draft | h3_service_s | 9 | 285.3 | 325.7 | 0.88× |
| Full System: Fork@8+2 + v4.2 + Draft | service_sum_s | 11 | 1946.7 | 802.4 | 2.43× |
| Full System: Fork@8+2 + v4.2 + Draft | total_dit_nfe | 11 | 40.0 | 28.5 | 1.40× |
## 7. Per-task actual evidence
### tc_spatial_0006 (Spatial)
- Route PASS_REUSE_PURE; pure 0.935; v4.1 1.000; full 0.919, routed 0.935; full/routed app 0.438/1.000.
- Proxy dual=True, gate=True, blind: The scene correctly includes the required entities: a person (photographer), a tripod (represented by three legs and a camera head), and a tree. The spatial arrangement is accurate, with the photographer and tripod positioned to the left of the tree. However, the action of 'setting up' is not depicted; the figures and objects remain completely static across all frames, showing no movement or procedural change.. Border: [{"id": "photographer", "f": 48, "border_margin": 0.20266020769882426, "bbox_px": [194.5537993908713, 207.7069868686052, 281.8674774809459, 429.56902141066416], "want": 0.08}, {"id": "tripod", "f": 0, "border_margin": 0.18782558356698353, "bbox_px": [342.978035218841, 260.9737150749867, 504.4712714593041, 441.82288253956096], "want": 0.08}, {"id": "tree", "f": 0, "border_margin": 0.11999999999999995, "bbox_px": [573.6976577907609, 107.03945508691496, 765.4462006091287, 478.72], "want": 0.08}].
- Full final evidence: {"failure_diff": "photographer detected in 16/16 frames; tree in 16/16. The required relation (photographer left tree) is visually detected in only 14/16 frames.", "strict_frame_fraction": 0.875, "detected_frames": {"photographer": 16, "tree": 16}}; blind Visible frames show a red-suited photographer on the left of a stylized tree, actively adjusting a camera mounted on a tripod in a desert setting. Subject, count, and spatial relationship (photographer left of tree) are consistent and stable across all frames. The action is continuous and coherent, though the 'setting up' motion is subtle and repetitive rather than a clear multi-step assembly, which slightly limits action_time. No contradictions or missing essential elements..
- Routed evidence: null; blind None.
### tc_spatial_0018 (Spatial)
- Route PASS_REUSE_PURE; pure 0.870; v4.1 0.463; full 0.997, routed 0.870; full/routed app 0.562/1.000.
- Proxy dual=True, gate=True, blind: Content: A red dog and a green human figure are present, but the human is a full-sized adult, not a toddler, and the background is a generic grid rather than a park. Layout: The human is correctly positioned to the right of the dog, and the camera angle is consistent. Action: The dog's legs move in a walking cycle, but the human figure remains largely static with minimal leg movement, failing to clearly depict walking.. Border: [{"id": "dog", "f": 0, "border_margin": 0.11999999999999988, "bbox_px": [115.19999999999989, 262.15505964133075, 288.6779275773709, 391.9968264986447], "want": 0.08}, {"id": "toddler", "f": 120, "border_margin": 0.17516948751977518, "bbox_px": [716.0692982507751, 171.0385819225017, 791.8372919810158, 330.7057310922829], "want": 0.08}].
- Full final evidence: {"failure_diff": "toddler detected in 16/16 frames; dog in 16/16. The required relation (toddler right dog) is visually detected in only 16/16 frames.", "strict_frame_fraction": 1.0, "detected_frames": {"toddler": 16, "dog": 16}}; blind The video shows a toddler and a dog walking in a park, but the dog is on the left of the toddler, not the right as specified. The dog is also unnaturally red, which is a significant visual inaccuracy. The walking action and park setting are present and consistent..
- Routed evidence: null; blind None.
### tc_spatial_0032 (Spatial)
- Route FAIL_CODE; pure 0.515; v4.1 0.999; full 1.000, routed 1.000; full/routed app 0.375/0.375.
- Proxy dual=True, gate=False, blind: The video clearly shows the requested entities: a red hot air balloon (represented by a red sphere and brown basket) and a green sheep. The spatial arrangement is correct, with the balloon floating in the air above the sheep on the ground. The action of the balloon floating is depicted by its gentle vertical movement across the frames. All elements are unambiguous and consistent with the prompt.. Border: [{"id": "balloon", "f": 31, "border_margin": 0.11999999999999995, "bbox_px": [432.656251753246, 65.27999999999997, 527.3437482467539, 268.62482620074474], "want": 0.08}, {"id": "sheep", "f": 0, "border_margin": 0.12508868061023992, "bbox_px": [449.0624821208134, 422.5625134855046, 512.0861136115511, 475.9517577480295], "want": 0.08}].
- Full final evidence: {"failure_diff": "hot air balloon detected in 16/16 frames; sheep in 16/16. The required relation (hot air balloon above sheep) is visually detected in only 16/16 frames.", "strict_frame_fraction": 1.0, "detected_frames": {"hot air balloon": 16, "sheep": 16}}; blind The video clearly shows a red hot air balloon floating in the sky above a single green sheep standing on a flat, light-colored ground. The subjects, counts, and attributes match the prompt exactly. The spatial composition is consistent throughout, with the balloon positioned centrally above the sheep. The action of the balloon floating is depicted with subtle, natural movement and a visible burner flame, satisfying the temporal aspect. The visual quality is stable, though the sheep appears somewhat stylized or low-resolution, which is a minor issue..
- Routed evidence: {"failure_diff": "hot air balloon detected in 16/16 frames; sheep in 16/16. The required relation (hot air balloon above sheep) is visually detected in only 16/16 frames.", "strict_frame_fraction": 1.0, "detected_frames": {"hot air balloon": 16, "sheep": 16}}; blind The video clearly shows a red hot air balloon floating in the sky above a single green sheep standing on a flat, light-colored ground. The subjects, counts, and attributes match the prompt exactly. The spatial composition is stable and consistent across all frames, with the balloon positioned centrally above the sheep. The action of the balloon floating is depicted with subtle, natural movement and a flickering burner light, satisfying the temporal aspect. The visual coherence is high, though the sheep appears somewhat static and stylized, which is a minor issue..
### tc_spatial_0103 (Spatial)
- Route FAIL_CODE; pure 0.200; v4.1 0.962; full 0.963, routed 0.287; full/routed app 0.312/0.812.
- Proxy dual=True, gate=True, blind: The video clearly shows the requested entities: a hot air balloon (red sphere with a brown basket) and a sheep (green figure with legs). The spatial arrangement is correct, with the balloon positioned directly underneath the sheep. The action of 'floating' is depicted by the static, suspended positioning of both objects in the air, which is consistent with the prompt.. Border: [{"id": "balloon", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [352.4297394932986, 188.1706805861109, 607.5702605067015, 478.7199999999999], "want": 0.08}, {"id": "sheep", "f": 0, "border_margin": 0.14553489016502547, "bbox_px": [421.58132134365405, 79.17098024977385, 541.8219401022504, 191.75430456704288], "want": 0.08}].
- Full final evidence: {"failure_diff": "hot air balloon detected in 16/16 frames; sheep in 16/16. The required relation (hot air balloon below sheep) is visually detected in only 15/16 frames.", "strict_frame_fraction": 0.9375, "detected_frames": {"hot air balloon": 16, "sheep": 16}}; blind The video shows a red hot air balloon and a green sheep, but the sheep is positioned above the balloon and drifts to the upper right, not under it. The prompt's essential spatial requirement (balloon under a sheep) is contradicted. The sheep's appearance is also unnatural (bright green, cutout look), and there is no meaningful floating motion or interaction..
- Routed evidence: {"failure_diff": "hot air balloon detected in 16/16 frames; sheep in 4/16. The required relation (hot air balloon below sheep) is visually detected in only 1/16 frames.", "strict_frame_fraction": 0.0625, "detected_frames": {"hot air balloon": 16, "sheep": 4}}; blind The video shows two hot air balloons (one red, one green) floating in a plain sky. The explicit prompt requirement of a 'sheep' is completely absent in every frame. While the balloons are present and drift slowly, the core subject of the prompt is missing, constituting a critical mismatch..
### tc_motion_0113 (Motion)
- Route FAIL_CODE; pure 0.000; v4.1 0.000; full 0.033, routed 0.085; full/routed app 0.812/0.812.
- Proxy dual=True, gate=True, blind: The scene correctly features a suitcase with wheels and a polished floor (content). The camera angle and spatial arrangement are consistent and clear (layout). However, while the suitcase moves left, the wheels are static black circles with no visible rotation or spinning motion, failing to depict the requested action (action).. Border: [{"id": "suitcase", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [710.8512185856627, 222.38273308001675, 844.7999999999998, 352.08522735499434], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 115, "delta": [-318.93408203125, -4.711334228515625]}, "objects": [{"object": "suitcase", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-28.1561279296875, -8.701858520507812], "signed_fraction": 0.03289267281505549, "strict_correct": true, "score": 0.03289267281505549, "tracks": {"sampled": 128, "visible": 127, "delta": [-347.0902099609375, -13.413192749023438]}}]}; blind The video shows a single red suitcase rolling left across a polished floor. The wheels are visible and appear to be spinning as the suitcase moves. The camera remains static, and the lighting and reflections on the floor are consistent throughout the sequence. All elements of the prompt are present and correctly depicted..
- Routed evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 43, "delta": [-487.19464111328125, -17.86944580078125]}, "objects": [{"object": "suitcase", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-72.58685302734375, 8.328163146972656], "signed_fraction": 0.08479772549923335, "strict_correct": true, "score": 0.08479772549923335, "tracks": {"sampled": 128, "visible": 110, "delta": [-559.781494140625, -9.541282653808594]}}]}; blind The video shows a single red suitcase moving from the right side of the frame to the left across a polished, reflective floor. The background elements (wall, pillar, electrical outlet) shift to the right, confirming the leftward motion. The suitcase maintains a consistent upright rolling posture with visible wheels throughout the sequence, and the lighting and reflections remain stable, indicating high visual coherence. All explicit requirements of the prompt are met..
### tc_motion_0163 (Motion)
- Route FAIL_CODE; pure 0.000; v4.1 0.788; full 1.000, routed 0.000; full/routed app 0.812/0.562.
- Proxy dual=False, gate=False, blind: The sketch shows a red sphere and a green flat plane, but the prompt specifies a 'tennis ball' (typically yellow/green) and a 'clay court' (typically orange/red). The colors are contradictory to the requested entities. The layout is clear with a static camera. The action sequence correctly shows the ball dropping from a high position, landing on the plane, and coming to rest, matching the prompt's description.. Border: [{"id": "ball", "f": 0, "border_margin": 0.21865720070656508, "bbox_px": [461.759999728203, 118.9495171843714, 498.2400002717973, 152.69549818348506], "want": 0.08}, {"id": "court", "f": 0, "border_margin": 0.11999999999999993, "bbox_px": [115.20000000000026, 371.7416181860582, 844.8000000000001, 473.28231264652203], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 70, "delta": [22.085220336914062, -269.98358154296875]}, "objects": [{"object": "tennis ball", "required_direction": "down", "tracking_valid": true, "net_xy_px": [-0.3839263916015625, 480.0902404785156], "signed_fraction": 1.0001880009969075, "strict_correct": true, "score": 1.0, "tracks": {"sampled": 128, "visible": 103, "delta": [21.7012939453125, 210.10665893554688]}}]}; blind The video shows a single yellow tennis ball starting high in the air (Frame 0) and moving downward to land on the reddish-brown clay court surface (Frame 32 onwards). The ball remains on the court for the rest of the sequence. The subjects, setting, and action fully match the prompt..
- Routed evidence: {"failure_diff": "tennis ball: insufficient visible foreground/background tracks for the requested down motion.", "direction_correct_fraction": 0.0, "background_tracks": {"sampled": 384, "visible": 237, "delta": [0.1993408203125, 0.09552001953125]}, "objects": [{"object": "tennis ball", "required_direction": "down", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {}}]}; blind Visible frames show a single orange tennis ball on a clay court. The ball appears in the upper left (Frame 16), descends along a consistent trajectory (Frames 24-57), makes contact with the court surface (Frames 65-73), and then comes to rest on the clay (Frames 82-123). The scene, subject, and action fully align with the prompt..
### tc_motion_0007 (Motion)
- Route FAIL_CODE; pure 0.000; v4.1 0.635; full 0.323, routed 0.279; full/routed app 0.875/0.312.
- Proxy dual=True, gate=True, blind: The video clearly shows a red ball and a green puppy-like figure. The ball moves consistently from right to left, while the puppy moves from left to right, perfectly matching the prompt's description of their actions and directions.. Border: [{"id": "ball", "f": 123, "border_margin": 0.12000000000000016, "bbox_px": [115.20000000000016, 229.48934145809466, 187.09585192087073, 297.3449868805343], "want": 0.08}, {"id": "puppy", "f": 123, "border_margin": 0.12000000000000005, "bbox_px": [761.2247061402852, 258.06335961867194, 844.8, 326.9634338478291], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 70, "delta": [63.261131286621094, 0.7031650543212891]}, "objects": [{"object": "ball", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-322.3084945678711, -2.297769546508789], "signed_fraction": 0.37652861514938213, "strict_correct": true, "score": 0.37652861514938213, "tracks": {"sampled": 128, "visible": 125, "delta": [-259.04736328125, -1.5946044921875]}}, {"object": "puppy", "required_direction": "right", "tracking_valid": true, "net_xy_px": [230.44937896728516, -1.3052082061767578], "signed_fraction": 0.26921656421411816, "strict_correct": true, "score": 0.26921656421411816, "tracks": {"sampled": 128, "visible": 14, "delta": [293.71051025390625, -0.6020431518554688]}}]}; blind Visible frames show a red ball moving leftward and a green puppy figure moving rightward across the floor, with consistent identity, stable lighting, and no contradictions to the prompt..
- Routed evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 262, "delta": [0.2942657470703125, 0.029083251953125]}, "objects": [{"object": "ball", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-248.38441467285156, 0.5703887939453125], "signed_fraction": 0.29016870872996675, "strict_correct": true, "score": 0.29016870872996675, "tracks": {"sampled": 128, "visible": 124, "delta": [-248.09014892578125, 0.5994720458984375]}}, {"object": "puppy", "required_direction": "right", "tracking_valid": true, "net_xy_px": [229.66648864746094, 0.8687286376953125], "signed_fraction": 0.2683019727189964, "strict_correct": true, "score": 0.2683019727189964, "tracks": {"sampled": 128, "visible": 117, "delta": [229.96075439453125, 0.8978118896484375]}}]}; blind Visible frames show a red ball moving left and a green puppy moving right across a consistent white surface. Subjects, counts, colors, and directional motion match the prompt. Spatial composition and identity remain stable, and the temporal sequence is smooth and natural..
### tc_motion_0194 (Motion)
- Route FAIL_CODE; pure 0.000; v4.1 0.425; full 0.209, routed 0.237; full/routed app 0.312/0.312.
- Proxy dual=False, gate=False, blind: Content: A crane and a blue cylinder (vase) are present, but the 'statue' is a black human figure and the 'pedestal' is a green box; the statue is not on the pedestal. Layout: The scene uses a static side-view camera with objects arranged on a grid floor. Action: The sequence shows the black figure moving from a floating position to standing on the green box. There is no visual evidence of the statue being lowered by the crane or the vase being lifted; the crane and vase remain static.. Border: [{"id": "crane", "f": 0, "border_margin": 0.1200000000000001, "bbox_px": [115.2000000000001, 99.93050478505857, 397.71443627780343, 435.94841186553333], "want": 0.08}, {"id": "statue", "f": 0, "border_margin": 0.20241244711219558, "bbox_px": [467.3537706920961, 110.1123712290344, 530.1690181898921, 261.8670524255535], "want": 0.08}, {"id": "pedestal", "f": 0, "border_margin": 0.19039764530605807, "bbox_px": [445.19675657904355, 362.3710039455378, 552.3260323029447, 440.4236809535044], "want": 0.08}, {"id": "vase", "f": 0, "border_margin": 0.13269988871390329, "bbox_px": [771.3435533525951, 355.7531292592733, 832.6081068346529, 450.9434946930824], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 255, "delta": [-0.4286956787109375, 0.012481689453125]}, "objects": [{"object": "statue", "required_direction": "down", "tracking_valid": true, "net_xy_px": [0.4667510986328125, 73.9770278930664], "signed_fraction": 0.154118808110555, "strict_correct": true, "score": 0.154118808110555, "tracks": {"sampled": 128, "visible": 128, "delta": [0.038055419921875, 73.98950958251953]}}, {"object": "ceramic vase", "required_direction": "up", "tracking_valid": true, "net_xy_px": [0.5321197509765625, -127.06119537353516], "signed_fraction": 0.2647108236948649, "strict_correct": true, "score": 0.2647108236948649, "tracks": {"sampled": 128, "visible": 128, "delta": [0.103424072265625, -127.04871368408203]}}]}; blind The video shows the opposite of the prompt. The black statue is lowered by the crane and lands on the green pedestal, while the blue ceramic vase is lifted upwards off the ground. The prompt required the statue to be lowered from the pedestal and the vase to be lifted, which is not what happens. The scene is visually stable and the objects are clearly identifiable, but the core actions are reversed..
- Routed evidence: {"failure_diff": "", "direction_correct_fraction": 1.0, "background_tracks": {"sampled": 384, "visible": 310, "delta": [-0.0154266357421875, 0.0330047607421875]}, "objects": [{"object": "statue", "required_direction": "down", "tracking_valid": true, "net_xy_px": [0.22454833984375, 100.81529998779297], "signed_fraction": 0.21003187497456868, "strict_correct": true, "score": 0.21003187497456868, "tracks": {"sampled": 128, "visible": 128, "delta": [0.2091217041015625, 100.84830474853516]}}, {"object": "ceramic vase", "required_direction": "up", "tracking_valid": true, "net_xy_px": [0.1728668212890625, -126.9100570678711], "signed_fraction": 0.26439595222473145, "strict_correct": true, "score": 0.26439595222473145, "tracks": {"sampled": 128, "visible": 128, "delta": [0.157440185546875, -126.8770523071289]}}]}; blind The video shows the opposite of the prompt. The black statue is lowered by the crane and placed onto the green pedestal, while the blue ceramic vase is lifted upwards and floats in the air. The prompt required the statue to be lowered from the pedestal and the vase to be lifted, which is not what happens. The subjects (statue, vase, crane, pedestal) are present and visually coherent, but the core actions and their relationship to the pedestal are reversed..
### tc_count_0074 (Count)
- Route FAIL_CODE; pure 0.000; v4.1 0.438; full 1.000, routed 0.000; full/routed app 0.562/0.562.
- Proxy dual=True, gate=False, blind: The sketch clearly shows three distinct airplanes (red, blue, gray) against a sky background. The planes are arranged in a formation and move consistently from left to right across the frames, accurately depicting the action of flying across the sky.. Border: [{"id": "a", "f": 0, "border_margin": 0.13795030682123616, "bbox_px": [132.43229454838672, 252.8140297685103, 238.43841456559406, 296.236767691684], "want": 0.08}, {"id": "b", "f": 123, "border_margin": 0.12000000000000016, "bbox_px": [738.7938799827925, 185.15993383806486, 844.7999999999998, 228.5826717612386], "want": 0.08}, {"id": "c", "f": 123, "border_margin": 0.19802298532766754, "bbox_px": [663.8918140682317, 340.22921689231896, 769.8979340854391, 383.6519548154927], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind Visible evidence shows exactly three airplanes (red, blue, white) flying across a gray sky throughout the sequence. Their relative positions and identities remain consistent, and they move steadily across the frame, fully satisfying the prompt..
- Routed evidence: {"failure_diff": "airplane: asked 3, detector median 4, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind The video consistently shows exactly three airplanes (two blue, one red, one white/grey) flying across a grey sky. The subjects maintain their relative formation and identity throughout the sequence, moving steadily from left to right. The motion is smooth and temporally stable, fully satisfying the prompt's requirements..
### tc_count_0109 (Count)
- Route FAIL_CODE; pure 0.000; v4.1 0.562; full 0.750, routed 0.562; full/routed app 1.000/1.000.
- Proxy dual=True, gate=True, blind: Content: Four distinct figures and a large red canvas are present, but no paint, brushes, or painting tools are visible. Layout: The figures are arranged around the canvas in a clear, unambiguous spatial relationship suitable for a group activity. Action: The figures are mostly static with only minor, repetitive arm swaying; there is no visible motion of applying paint to the canvas, making the 'painting' action largely absent.. Border: [{"id": "canvas", "f": 0, "border_margin": 0.20751478787801397, "bbox_px": [267.31973729325443, 320.39252949085295, 760.7858036371066, 412.55286028605957], "want": 0.08}, {"id": "g1", "f": 72, "border_margin": 0.12000000000000023, "bbox_px": [115.20000000000022, 157.72691690352337, 201.93347962710916, 390.0088169293141], "want": 0.08}, {"id": "g2", "f": 101, "border_margin": 0.2535461029082196, "bbox_px": [277.1675139416012, 173.26115502261194, 364.9019784292355, 406.07092001792853], "want": 0.08}, {"id": "g3", "f": 92, "border_margin": 0.21940807983032884, "bbox_px": [453.0263953231572, 192.51881971738692, 535.0413387021817, 424.6420045723011], "want": 0.08}, {"id": "g4", "f": 108, "border_margin": 0.20576466240565783, "bbox_px": [632.5452020710843, 199.251290466432, 720.3043548885297, 432.06402365132215], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "strict_frame_fraction": 0.75}; blind Visible frames consistently show four girls (pink, green, blue, black tops) kneeling around a single large white canvas, each holding a brush and applying paint. The camera slowly pulls back, revealing the room, but the subjects, their positions, and the shared canvas remain stable and coherent. All explicit prompt elements (four girls, painting, large canvas, together) are present and verified..
- Routed evidence: {"failure_diff": "girl: asked 4, detector median 4, exact in 9/16 frames", "strict_frame_fraction": 0.5625}; blind The video shows four girls painting, but they are working on separate small canvases and palettes, not a single large canvas together. The 'large canvas' is a red board that is later lifted and is not the surface being painted on by the group. The core requirement of painting one large canvas together is not met..
### tc_count_0190 (Count)
- Route FAIL_CODE; pure 0.531; v4.1 0.500; full 1.000, routed 0.500; full/routed app 0.562/0.562.
- Proxy dual=True, gate=True, blind: The sketch correctly includes two diamond-shaped kites and one spherical balloon (content). The objects are positioned in the upper half of the frame to suggest a sky setting, though they are arranged in a somewhat rigid horizontal line rather than a natural scattered formation (layout). The sequence shows the balloon drifting horizontally from left to right, which aligns with the prompt, while the kites remain static, failing to depict the 'soaring' motion (action).. Border: [{"id": "kite1", "f": 120, "border_margin": 0.12, "bbox_px": [237.14701774753667, 65.28, 341.5969827206396, 219.254540547459], "want": 0.08}, {"id": "kite2", "f": 0, "border_margin": 0.13686803540003845, "bbox_px": [611.136294102833, 315.56924819492, 715.5862590759359, 469.5437887423791], "want": 0.08}, {"id": "balloon", "f": 120, "border_margin": 0.2420854061592352, "bbox_px": [667.1332545347716, 235.57482649195842, 727.5980100871342, 349.48010729120625], "want": 0.08}].
- Full final evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind The video shows only one kite (the green diamond shape) and one balloon (the teal sphere). The prompt explicitly requires 'Two kites', which is absent. The single kite and balloon do drift in the sky, but the count of kites is incorrect..
- Routed evidence: {"failure_diff": "balloon: asked 1, detector median 2, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind The video consistently shows exactly two kites (a green/red one and a teal one) and one balloon drifting in the sky. The subjects maintain their identity and relative positions throughout the sequence, and the subtle movement of the balloon and kites aligns with the prompt's description of drifting in the breeze. No contradictions or missing elements were observed..
### tc_count_0170 (Count)
- Route FAIL_CODE; pure 0.438; v4.1 0.625; full 0.375, routed 0.188; full/routed app 0.125/0.375.
- Proxy dual=True, gate=False, blind: Content: Only one chair and one person are visible; the required two chairs and three people are missing. Layout: The single chair and person are not arranged 'around' the campfire in a coherent grouping. Action: The scene is static; no roasting motion or interaction with the fire is depicted.. Border: [{"id": "fire", "f": 0, "border_margin": 0.1726626756911168, "bbox_px": [399.2176781268557, 215.86877654194473, 562.7998997358852, 450.07150442403247], "want": 0.08}, {"id": "chairs", "f": 0, "border_margin": 0.11999999999999988, "bbox_px": [115.19999999999989, 237.0012172638407, 257.1302642335258, 437.6857044029227], "want": 0.08}, {"id": "people", "f": 0, "border_margin": 0.12045360043358322, "bbox_px": [731.5282360914506, 106.59199023052169, 844.3645435837601, 462.98755930814104], "want": 0.08}, {"id": "marsh1", "f": 0, "border_margin": 0.28529863167346753, "bbox_px": [638.5257603113961, 216.9722576556602, 686.1133135934712, 277.9791346521821], "want": 0.08}, {"id": "marsh2", "f": 0, "border_margin": 0.3210219424909914, "bbox_px": [604.2313819265731, 228.53700921967967, 651.8189352086482, 289.5438862162016], "want": 0.08}, {"id": "marsh3", "f": 0, "border_margin": 0.3500703180223912, "bbox_px": [576.3449414164294, 240.8709560015055, 623.9324946985045, 301.8778329980274], "want": 0.08}].
- Full final evidence: {"failure_diff": "person: asked 3, detector median 2, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind The video shows only two people and two chairs around a campfire, not the three people required by the prompt. The roasting action is present, but the explicit count of people is wrong..
- Routed evidence: {"failure_diff": "chair: asked 2, detector median 1, exact in 6/16 frames; person: asked 3, detector median 1, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind The video shows only two blue figures on two red chairs roasting two marshmallows (one yellow, one black) over a stylized fire. The prompt explicitly requires three people, which is absent. The two-chair and campfire elements are present and stable, and the roasting action is visible, but the headcount is wrong..
### vg_sample_0141 (VGIF)
- Route FAIL_CODE; pure 0.817; v4.1 0.758; full 0.733, routed 0.742; full/routed app 0.812/1.000.
- Proxy dual=False, gate=False, blind: Content: The scene includes the required entities (sneakers, stylist, ribbon, softbox, wall, pedestal), but the sneakers are represented by ambiguous gray blocks rather than recognizable shoe shapes, and the 'matte white' color is not clearly depicted. Layout: The spatial arrangement is correct with the softbox in the background, the stylist in the midground, and the pedestal with sneakers in the foreground. Action: The sequence shows the stylist moving the ribbon and the pedestal rotating, but the specific causal actions described in the prompt (ribbon tightening causing the tongue to settle, and the subsequent speeding up of the pedestal rotation) are not visually distinct or clearly depicted. The motion appears generic rather than following the specific procedural logic requested.. Border: [{"id": "softbox", "f": 0, "border_margin": 0.1199999999999999, "bbox_px": [292.4817051342644, 65.27999999999994, 747.4870170721925, 164.36251318945784], "want": 0.08}, {"id": "stylist", "f": 0, "border_margin": 0.18833337426644411, "bbox_px": [489.49670864987445, 235.51993607347353, 553.3614336068027, 441.5466443990544], "want": 0.08}, {"id": "pedestal", "f": 36, "border_margin": 0.1424676291643656, "bbox_px": [343.9508206162277, 350.2468922202958, 494.0949107813201, 466.4976097345851], "want": 0.08}, {"id": "sneakers", "f": 44, "border_margin": 0.30879985369908924, "bbox_px": [360.16537090205907, 330.70822149591686, 430.31078385927043, 376.01287958769547], "want": 0.08}, {"id": "ribbon", "f": 60, "border_margin": 0.2855308123408643, "bbox_px": [274.1095798472297, 344.13581489111465, 304.7144486827162, 354.666938921945], "want": 0.08}].
- Full final evidence: {"failure_tags": {"physical_causal": 1}, "objective": 0.8666666666666667, "raw_correct": 13, "dependency_correct": 13, "question_count": 15}; blind None.
- Routed evidence: {"failure_tags": {"action_state_other": 1}, "objective": 0.7333333333333333, "raw_correct": 13, "dependency_correct": 11, "question_count": 15}; blind None.
### vg_sample_0167 (VGIF)
- Route FAIL_CODE; pure 0.787; v4.1 0.493; full 0.757, routed 0.468; full/routed app 1.000/1.000.
- Proxy dual=False, gate=False, blind: Content: Laundry lines, a cart, a menu board, a barista, and a wind chime are present, but the red cup, saucer, and foam rosette are missing. Layout: The camera starts behind the laundry and glides forward, but the spatial arrangement is sparse and lacks the depth of a narrow alley. Action: The barista remains static; there is no visible grinding, pouring, or the cup landing to trigger the chime.. Border: [{"id": "barista", "f": 123, "border_margin": 0.3286221640260553, "bbox_px": [556.0331405660237, 276.93184322133874, 604.162040686913, 365.2295427698259], "want": 0.08}, {"id": "grinder", "f": 123, "border_margin": 0.40745458983750993, "bbox_px": [539.4636394071446, 290.9214128689581, 562.4001318181497, 322.3447031283946], "want": 0.08}, {"id": "cup", "f": 123, "border_margin": 0.3953244839689347, "bbox_px": [562.818923165255, 300.28232020919467, 580.4884953898227, 319.18457560590105], "want": 0.08}, {"id": "saucer", "f": 123, "border_margin": 0.3908383719013918, "bbox_px": [557.7698877659432, 313.3871085224599, 584.7951629746639, 324.1242951570949], "want": 0.08}, {"id": "chime", "f": 123, "border_margin": 0.31171488812490344, "bbox_px": [635.9574968845839, 196.95700910066643, 660.7537074000927, 234.2126701310572], "want": 0.08}, {"id": "laundry", "f": 123, "border_margin": 0.1200000000000005, "bbox_px": [119.98740889893406, 65.28000000000027, 515.4187969269889, 207.7304341429367], "want": 0.08}, {"id": "cart", "f": 123, "border_margin": 0.166886214764844, "bbox_px": [297.41682361318675, 345.61078509288154, 410.1020942881177, 453.21389916792486], "want": 0.08}, {"id": "board", "f": 123, "border_margin": 0.21245398020555312, "bbox_px": [490.9203152237347, 297.910234816454, 577.0672325982366, 428.4250347681791], "want": 0.08}].
- Full final evidence: {"failure_tags": {"camera_view": 1, "action_state_other": 1}, "objective": 0.7647058823529411, "raw_correct": 13, "dependency_correct": 13, "question_count": 17}; blind None.
- Routed evidence: {"failure_tags": {"camera_view": 1}, "objective": 0.23529411764705882, "raw_correct": 14, "dependency_correct": 4, "question_count": 17}; blind None.
### vg_sample_0161 (VGIF)
- Route FAIL_CODE; pure 0.504; v4.1 0.479; full 0.671, routed 0.646; full/routed app 1.000/0.750.
- Proxy dual=False, gate=False, blind: Content: Only a red figure, a yellow figure, a blue pillar, and two door panels are present; the required mirrored reflection, neon vest, suitcase, phone, QR code, and glowing floor indicator are absent. Layout: The camera is a static side view of a flat scene; there is no mirrored pillar or reflection framing the courier as requested. Action: The red figure moves toward the pillar and the doors slide shut, but there is no visible phone-raising, scanning, or panel-glow sequence.. Border: [{"id": "pillar", "f": 91, "border_margin": 0.18559622787888969, "bbox_px": [481.07820402999243, 100.964347966116, 572.3389683971548, 404.1872708146038], "want": 0.08}, {"id": "courier", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [115.20000000000016, 224.92905860095846, 177.39444184469548, 433.352579089129], "want": 0.08}, {"id": "woman", "f": 0, "border_margin": 0.17236860827558623, "bbox_px": [683.1766245702245, 253.65649233518928, 739.7744976099889, 450.2314770980811], "want": 0.08}, {"id": "door_l", "f": 0, "border_margin": 0.24858008868060827, "bbox_px": [415.8661064741599, 135.2275682422509, 456.9117510434536, 401.4944860157343], "want": 0.08}, {"id": "door_r", "f": 0, "border_margin": 0.24694298677350487, "bbox_px": [596.5055231803527, 143.39609742172988, 637.5511677496465, 409.66301519521335], "want": 0.08}].
- Full final evidence: {"failure_tags": {"camera_view": 2}, "objective": 0.6428571428571429, "raw_correct": 9, "dependency_correct": 9, "question_count": 14}; blind None.
- Routed evidence: {"failure_tags": {"action_state_other": 1}, "objective": 0.6428571428571429, "raw_correct": 9, "dependency_correct": 9, "question_count": 14}; blind None.
### vg_sample_0085 (VGIF)
- Route FAIL_CODE; pure 0.658; v4.1 0.542; full 0.542, routed 0.575; full/routed app 0.812/0.750.
- Proxy dual=False, gate=False, blind: Content: The scene includes the ramp, ball, dumbbell, bottles, and bench, but the 'phone' is missing (only a small brown block is visible on the bench), and the ball is teal, not black. Layout: The camera is low and tracks the action horizontally, but the 'mirrored wall' is not depicted (just a plain tiled wall). Action: The chain reaction is shown (ball hits dumbbell, dumbbell hits bottles, bottles fall), but the final action of the phone sliding and the screen lighting up is absent.. Border: [{"id": "ball", "f": 1, "border_margin": 0.14283209761327129, "bbox_px": [137.11881370874045, 215.55046178264905, 175.1381761663516, 251.96123336663504], "want": 0.08}, {"id": "ramp", "f": 0, "border_margin": 0.12088049153639892, "bbox_px": [116.04527187494296, 279.5137558366132, 188.62406722924356, 295.3497297366082], "want": 0.08}, {"id": "dumbbell", "f": 84, "border_margin": 0.27194676772584664, "bbox_px": [646.3303418451783, 282.85965163127855, 698.9311029831872, 317.3895907119179], "want": 0.08}, {"id": "phone", "f": 123, "border_margin": 0.1617927147015494, "bbox_px": [790.3245563156559, 309.73227334291823, 804.6789938865126, 313.67986664740926], "want": 0.08}, {"id": "bench", "f": 0, "border_margin": 0.12000000000000005, "bbox_px": [728.9069791478114, 306.9035796200218, 844.8, 325.34589170078414], "want": 0.08}, {"id": "b1", "f": 71, "border_margin": 0.41092337873148793, "bbox_px": [539.1263990369854, 294.70077397288446, 565.5135564177716, 310.9030723731464], "want": 0.08}, {"id": "b2", "f": 78, "border_margin": 0.3656474005224966, "bbox_px": [582.5882471212984, 296.18919829741725, 608.9784954984033, 312.86856046892507], "want": 0.08}, {"id": "b3", "f": 85, "border_margin": 0.32033016003114895, "bbox_px": [626.1027161382891, 297.6878970719277, 652.483046370097, 314.8358398131313], "want": 0.08}, {"id": "b4", "f": 92, "border_margin": 0.27491794312037016, "bbox_px": [669.721366288699, 299.19945584042034, 696.0787746044447, 316.80724220512485], "want": 0.08}, {"id": "b5", "f": 100, "border_margin": 0.22938492880695022, "bbox_px": [713.4194094286471, 303.06687880088276, 739.7904683453278, 318.7838885667969], "want": 0.08}].
- Full final evidence: {"failure_tags": {"layout": 1}, "objective": 0.3333333333333333, "raw_correct": 10, "dependency_correct": 5, "question_count": 15}; blind None.
- Routed evidence: {"failure_tags": {"physical_causal": 1}, "objective": 0.6, "raw_correct": 12, "dependency_correct": 9, "question_count": 15}; blind None.
### phy_004 (PhyGen)
- Route FAIL_CODE; pure 0.333; v4.1 0.333; full 0.333, routed 0.667; full/routed app 0.312/0.375.
- Proxy dual=True, gate=True, blind: Content: A single green blob is present, but it lacks the specific 'honey' entity (color/texture) and the 'space station' context, making it a poor match for the requested entities. Layout: The object is centered in a void, which is a neutral but acceptable arrangement for a single object, though it lacks any environmental context. Action: The sequence shows the blob growing larger, which loosely aligns with 'spreading', but it completely fails to depict the 'squeeze' or 'release' action, as there is no source or motion of release visible.. Border: [{"id": "honey", "f": 123, "border_margin": 0.12000000000000016, "bbox_px": [276.3580543472881, 65.28000000000009, 683.6419456527119, 478.7199999999999], "want": 0.08}].
- Full final evidence: {"failure_tags": {"physical_key_phenomenon": 1, "physical_causal_order": 1}, "raw_mean_0_3": 1.3333333333333333, "single": 1, "multi": 0, "video_choice": {"choice": 4, "reason": "The honey spreads radially and symmetrically in all directions from the release point, with smooth, consistent outward drift and no downward falling or pooling, matching microgravity behavior with no irregularities."}}; blind None.
- Routed evidence: {"failure_tags": {"physical_key_phenomenon": 1, "physical_causal_order": 1}, "raw_mean_0_3": 1.6666666666666667, "single": 1, "multi": 1, "video_choice": {"choice": 4, "reason": "The honey remains centered with no downward fall, expanding radially into a smooth, symmetric crown of lobes that grow steadily and evenly over time, consistent with microgravity and free of erratic or gravity-driven motion."}}; blind None.
### phy_026 (PhyGen)
- Route FAIL_CODE; pure 0.333; v4.1 0.333; full 0.000, routed 0.333; full/routed app 0.188/0.188.
- Proxy dual=True, gate=False, blind: The sketch clearly depicts a red ball and a ground surface, matching the requested entities. The camera angle is consistent and appropriate for viewing the bounce. The sequence shows the ball falling, deforming (squashing) upon impact, and rebounding, which correctly captures the dynamic interaction. However, the ball remains a perfect sphere in flight and lacks any visual cues for 'vibrancy' or 'forceful' throwing (like motion blur or a throwing hand), resulting in a slight deduction for content and action completeness.. Border: [{"id": "ball", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [433.66600997408085, 65.28000000000009, 526.3339900259191, 151.00291248511755], "want": 0.08}].
- Full final evidence: {"failure_tags": {"physical_key_phenomenon": 1, "physical_causal_order": 1, "physical_naturalness": 1}, "raw_mean_0_3": 0.3333333333333333, "single": 0, "multi": 0, "video_choice": {"choice": 2, "reason": "The red ball falls from the top and then remains at a fixed mid-frame height with a shadow beneath it; it never rebounds upward, a clear deviation from the expected elastic bounce."}}; blind None.
- Routed evidence: {"failure_tags": {"physical_causal_order": 1, "physical_naturalness": 1}, "raw_mean_0_3": 1.0, "single": 2, "multi": 0, "video_choice": {"choice": 2, "reason": "The red ball descends from the top and then hovers/stops in mid-air without any visible ground impact or upward rebound, a clear deviation from expected elastic bounce; the scene also shows large-scale pixelation distortions."}}; blind None.
### phy_133 (PhyGen)
- Route FAIL_CODE; pure 0.000; v4.1 0.000; full 0.000, routed 0.000; full/routed app 0.812/0.812.
- Proxy dual=True, gate=False, blind: The scene includes a bottle-like primitive and a solid block, but the bottle lacks distinct 'glass' or 'delicate' features (e.g., transparency, thin neck) and the block is a simple cube rather than a 'rugged rock'. The camera remains static, providing a clear view of the interaction. The sequence shows the bottle moving toward the block and colliding, but the motion appears slow and lacks the 'significant force' or dynamic impact (like shattering) described in the prompt.. Border: [{"id": "bottle", "f": 29, "border_margin": 0.15750475542062936, "bbox_px": [336.69043124527013, 85.68258694882238, 548.159956190851, 313.1988484879815], "want": 0.08}, {"id": "rock", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [486.58049997021214, 156.62894873500682, 834.7666062073502, 478.7199999999999], "want": 0.08}].
- Full final evidence: {"failure_tags": {"physical_key_phenomenon": 1, "physical_causal_order": 1, "physical_naturalness": 1}, "raw_mean_0_3": 0.0, "single": 0, "multi": 0, "video_choice": {"choice": 1, "reason": "The bottle stays fully intact through contact with the rock (frames 34-59) and then moves away whole, with no fragments or breakage visible, defying the expected shattering."}}; blind None.
- Routed evidence: {"failure_tags": {"physical_key_phenomenon": 1, "physical_causal_order": 1, "physical_naturalness": 1}, "raw_mean_0_3": 0.3333333333333333, "single": 1, "multi": 0, "video_choice": {"choice": 1, "reason": "Across all frames the bottle stays whole through contact with the rock (frames 34-49) and afterward (54-123); no shattering or fragments appear, so it bounces/rests intact, defying the expected glass-on-stone breakage."}}; blind None.
### phy_008 (PhyGen)
- Route PASS_REUSE_PURE; pure 0.667; v4.1 0.667; full 0.667, routed 0.667; full/routed app 0.625/0.812.
- Proxy dual=True, gate=True, blind: The scene includes a red ball and a green bucket, but the bucket is empty (no water is visible), contradicting the prompt. The camera angle and object arrangement are consistent and clear. The ball descends and enters the bucket, but it lands on the bottom/inside rather than floating on a water surface, so the action is only partially correct.. Border: [{"id": "ball", "f": 0, "border_margin": 0.12967446559487666, "bbox_px": [444.28281937162365, 70.5429092836129, 515.7171806283765, 136.62357161182365], "want": 0.08}, {"id": "bucket", "f": 0, "border_margin": 0.12000000000000016, "bbox_px": [406.4672555355984, 316.9928809093341, 553.5327444644017, 478.7199999999999], "want": 0.08}].
- Full final evidence: {"failure_tags": {"physical_causal_order": 1}, "raw_mean_0_3": 1.6666666666666667, "single": 3, "multi": 0, "video_choice": {"choice": 3, "reason": "The ball never sinks; it stays on the water surface, but on impact it briefly dips and produces visible splashes/ripples (frames 59-103), i.e., slight irregular movements rather than a perfectly calm, motionless float."}}; blind None.
- Routed evidence: null; blind None.
## 8. Limitations / reproducibility
- 827 historical file hashes PASS; v4.2 freeze verified. Cleanup PASS; all own processes gone True; foreign never signaled True.
- Dev20 is the same known development cohort at one seed, not independent generalization. Neither the CPU floor-corner result nor the 8% proxy border implies a guaranteed H3/CoTracker pass. Frozen official adapted Hard rubrics are not the original external ensemble. Calibrated abstentions remain NA.
Do not select/retune v4.2 based on these final scores; P16 must use its exact frozen source on a genuinely untouched holdout.
- All six ever-leased devices individually have independent phase-release 0 MiB / 0% / zero-app proof: True. Final foreign reoccupation is explicitly retained in cleanup.json; follow-up own live/process/apps are 0/0. See release_zero_evidence.json. GPU 0/6 never leased.

## 9. Additional read-only count identity sensitivity (not the frozen primary metric)
Score-free visual inspection showed an apparent single balloon simultaneously labeled as kite in the Full20 count0190 video. On all four count tasks and all six arms, we ran the same CPU-only greedy overlapping-box suppression at IoU>=.5 across labels, using the original detections. No score/receipt was modified. Confidence need not be calibrated across classes; this is sensitivity, not substitute ground truth.
| Medium arm | All12 sensitivity | Valid mean (n) | Strict |
|---|---:|---:|---:|
| Pure H3 | 0.299 | 0.299 (12) | 3/12 |
| BAM v3.2 + Full20 | 0.569 | 0.569 (12) | 7/12 |
| CVM-Qwen + Full20 | 0.624 | 0.681 (11) | 7/12 |
| BAM v4.1-norm + Full20 | 0.616 | 0.616 (12) | 6/12 |
| BAM v4.2 + Full20 | 0.667 | 0.667 (12) | 10/12 |
| Full System: Fork@8+2 + v4.2 + Draft | 0.446 | 0.446 (12) | 7/12 |
- Common valid-11: CVM 0.681, v4.2 0.660, Δ -0.021, 95% CI [-0.27659096883229384, 0.25698666531085096]. All12 delivery Δ 0.043, 95% CI [-0.2171331729844052, 0.32150074656931377]. Thus the original point-score target and robustness conclusion must be separated.
- Exact detector overlay: artifacts/figures/p15_count0190_box_overlap.png; all per-frame conflicts and six-arm results: reports/p15_crosslabel_count_sensitivity.json.

## 10. Actual downstream visual inspection
# P15 — actual downstream visual / quantitative failure diagnosis
- Score-free visual observation sheet: Actual encoded frames 0,62,123 for all 20 proxies, standalone and routed videos. Observations made without reading new evaluator scores; indicative visual notes only, not ground truth or score substitution.; observation timestamp 2026-12-07T18:20:12.267511+00:00. No new generation or selection. These observations are paired here with the frozen objective and independent VLM results.
## What improved vs what remains
1. **Geometry delivery and count/framing are improved but not solved.** CPU mandatory invariants all pass; all 20 executable proxies have measured foreground border minima >=12% in their validated trajectories. Final Medium standalone score 0.714, strict 11/12. tc_count_0074 now really has three distinct airplanes in the matched Full20 output, and tc_spatial_0032 shows a separately detectable sheep, with 16/16 correct original relation. The H3 final-stage camera is not bounded by the proxy validator: some final frames still zoom/crop actors.
2. **Background track availability is not correct net motion.** tc_motion_0113 v4.1's 3/384 valid background tracks have become 115/384 at matched Full20 and 43/384 at Draft; both pass the original direction verdict and are tracking-valid. But the foreground/background x displacements are -347.1/-318.9px (net -28.2px) and -559.8/-487.2px (net -72.6px), respectively. Hence scores 0.033/0.085, still much lower than CVM. A real downstream camera/scene drift and magnitude defect remains, not a missing-track zero. tc_motion_0194 has visible up/down motion after H3 but weak causal connection to crane.
3. **Same 4D proxy, different Draft-Mosaic conditioning, different outcomes.** tc_spatial_0103 Full20=0.963, Draft=0.287; the sheep is detected in 4/16 Draft frames, consistent with the sampled green-balloon identity replacement. tc_count_0074 Full20=1.000, Draft=0.000 (four detected aircraft across all 16 frames). tc_motion_0163 Draft has insufficient foreground/background tracking evidence: tennis ball: insufficient visible foreground/background tracks for the requested down motion.. These are paired, same seed/same proxy/input text, not model resampling.
4. **Count identity metric disagreement is material.** tc_count_0190 Full20 and CVM each label the same balloon as a kite and a balloon at near-unity IoU throughout 16/16 frames. Draft appears to preserve two kites + one balloon but has a reverse cross-label duplicate. The frozen primary metrics remain unchanged; separate class-agnostic IoU>=.5 sensitivity across all four count tasks and all six arms gives v4.2/CVM common-11 0.660/0.681, all12 0.667/0.624. This reverses the very small common-11 point advantage. See exact detection overlay and per-frame ledger. Highest-confidence class assignment is not ground truth.
5. **Actual appearance is mixed, not restored to the .75 target.** Matched Full20 Medium appearance 0.562, common-CVM 0.523 vs CVM 0.466; old v4.1 medium 0.682. Explicit colors, clean floor and wider proxy borders do not guarantee photorealism. Some final videos inherit arbitrary vivid proxy material (red dog, green puppy), and phy_004/phy_026 visibly inherit the shuffled style-reference patch grid itself. The visual reference is not a guaranteed style-only channel. Successful photorealistic indoor/advertising cases coexist with these failures.
6. **Strict routing and continuous quality are distinct.** Frozen P13 R4 routed only 3/20 PASS, including phy_008 (the only Hard PASS and a false accept under frozen strict truth). All four VGIF Pure clips had strict FAIL, even two high continuous scores; the router therefore escalated them. This is not a binary-gate false reject, but is often a poor continuous-quality decision. Hard standalone 0.463; full integrated 0.512; Pure 0.512. Any recommendation to change route utility or reference conditioning is a future experiment, not a P15 rerun.
7. **Scope and limitations.** This is a single seed, known Dev-20. We did not read new holdout prompts. Actual proxy/core/recorded service timings depend on shared-server load and historical conditions; do not label timing or a point-score win statistically decisive. Preserve all failed gates/cases and the two distinct arms.
## All 20 paired visual observations and measured scores
| Task | Pure task | CVM | v4.1 | Full20 v4.2 | Integrated | App Full/Draft | Route | Score-free visual diagnosis |
|---|---:|---:|---:|---:|---:|---:|---|---|
| tc_spatial_0006 | 0.935 | 1.000 | 1.000 | 0.919 | 0.935 | 0.438/1.000 | PASS_REUSE_PURE | Standalone keeps person/tripod left of tree but has red mannequin and exaggerated tree; routed PASS keeps more photographic Pure scene. Proxy geometry does not prevent stylization. |
| tc_spatial_0018 | 0.870 | 1.000 | 0.463 | 0.997 | 0.870 | 0.562/1.000 | PASS_REUSE_PURE | Standalone restores a recognizable toddler and dog on the path, but dog is implausibly bright red and may approach left edge. Routed native photo-like toddler and natural dog. |
| tc_spatial_0032 | 0.515 | 1.000 | 0.999 | 1.000 | 1.000 | 0.375/0.375 | FAIL_CODE | Both new arms show a separate tiny sheep below red hot-air balloon (not an obvious duplicate balloon in these frames). Sheep is very small; neutral studio and finite floor still look synthetic. Possible detector/identity-resolution risk. |
| tc_spatial_0103 | 0.200 | 0.980 | 0.962 | 0.963 | 0.287 | 0.312/0.812 | FAIL_CODE | Standalone f0/f62/f123 shows recognizable sheep and balloon, with displacement; routed f0/f62/f123 turns the sheep into a green balloon-like object. Both use an identical good 2-actor proxy, so this is a downstream/reference-dependent identity difference, not different coding. |
| tc_motion_0113 | 0.000 | 0.899 | 0.000 | 0.033 | 0.085 | 0.812/0.812 | FAIL_CODE | Both new videos visibly translate suitcase left. Standalone has a lying suitcase and polished surface; routed has upright suitcase plus wall/door edges and obvious reference features. Wheel spin/CoTracker validity needs actual metric. |
| tc_motion_0163 | 0.000 | 0.537 | 0.788 | 1.000 | 0.000 | 0.812/0.562 | FAIL_CODE | Standalone makes photographic tennis ball and clay court, but camera zoom makes the ball large at end; routed ball is tiny/red with substantial empty court and not obvious in frame 0. Proxy size/landing weaknesses can contribute. |
| tc_motion_0007 | 0.000 | 0.464 | 0.635 | 0.323 | 0.279 | 0.875/0.312 | FAIL_CODE | Both arms preserve opposite horizontal motion; standalone has large green toy-like dog and red ball on photographic floor; routed has much smaller bright green dog and red ball on blank polished gray surface. Both appearances retain proxy color. |
| tc_motion_0194 | 0.000 | 0.389 | 0.425 | 0.209 | 0.237 | 0.312/0.312 | FAIL_CODE | Both output arms show a descending statue and an upward vase despite near-static proxy vase; crane hook is apart from statue and background/model is still toy-like. Three sampled frames do not establish exact causal contact. |
| tc_count_0074 | 0.000 | 0.000 | 0.438 | 1.000 | 0.000 | 0.562/0.562 | FAIL_CODE | Standalone clearly shows three aircraft in all three sampled frames. Routed shows an apparent extra blue aircraft (four total) and edge-near final aircraft, despite same 3-aircraft proxy. Important rendering/style-dependent quantity failure. |
| tc_count_0109 | 0.000 | NA | 0.562 | 0.750 | 0.562 | 1.000/1.000 | FAIL_CODE | Both restore actual paintbrushes, girls, and realistic interior from abstract proxy. Camera moves close so subjects are partially outside view; large upright red canvas obscures girls late, especially routed. Count stability needs detector time series. |
| tc_count_0190 | 0.531 | 1.000 | 0.500 | 1.000 | 0.500 | 0.562/0.562 | FAIL_CODE | Standalone shows one recognizable kite and one round balloon at sampled frames; routed shows two diamond kites and an additional small round balloon, matching requested types/count visually. Style reference difference appears material to object retention. |
| tc_count_0170 | 0.438 | 0.406 | 0.625 | 0.375 | 0.188 | 0.125/0.375 | FAIL_CODE | Both produce stylized turquoise humans/red chairs and unnatural green/orange flames, only two people recognizable when zoomed out. Proxy already lacks the required distinct three people/2 chairs. This is not simply background color or detector noise. |
| vg_sample_0141 | 0.817 | NA | 0.758 | 0.733 | 0.742 | 0.812/1.000 | FAIL_CODE | Both arms reconstruct photorealistic sneakers, stylist hands, ribbon and studio light from sparse proxy. Fine details, lacing choreography, and strict sequence still need VGIF rubric. Routed draft does not visually destroy the product look. |
| vg_sample_0167 | 0.787 | NA | 0.493 | 0.757 | 0.468 | 1.000/1.000 | FAIL_CODE | Both arms reconstruct cinematic laundry/alley, cafe and red coffee cup with latte art. The weak proxy did not constrain detailed identities; H3 text/style prior supplies them. Actual continuous sequence/QA may still fail. |
| vg_sample_0161 | 0.504 | NA | 0.479 | 0.671 | 0.646 | 1.000/0.750 | FAIL_CODE | Both render plausible elevator lobby, courier, woman/luggage and phone/QR details absent from proxy. Relative action order and mirrored reflection fidelity require official adapted evaluation. |
| vg_sample_0085 | 0.658 | NA | 0.542 | 0.542 | 0.575 | 0.812/0.750 | FAIL_CODE | Both produce natural gym, bowling ball/ramp, bottles and final smartphone; ball color/identity changes and some chain interactions are unclear. Need event dependency evaluation, not infer from three frames. |
| phy_004 | 0.333 | NA | 0.333 | 0.333 | 0.667 | 0.312/0.375 | FAIL_CODE | Both render striking goldish liquid with conspicuous mosaic/checkerboard background copied from reference pixels. The honey looks like a connected sheet/blob, not separated rounded floating droplets. Style-only spatial-pattern leakage + proxy physical under-specification. |
| phy_026 | 0.333 | NA | 0.333 | 0.000 | 0.333 | 0.188/0.188 | FAIL_CODE | Both show large copied mosaic tiles as the whole background rather than an ordinary ground/sky scene. Red ball visible mid/late, standalone may show overlapping yellow/second shape; sustained deformation/rebound not demonstrated. Severe reference-pattern leakage. |
| phy_133 | 0.000 | NA | 0.000 | 0.000 | 0.000 | 0.812/0.812 | FAIL_CODE | Both show photographic bottle/rock but bottle remains intact in sampled frames, then late close-up. No visible fragmentation. Proxy lacks explicit visible fracture, color/style alone cannot fix. |
| phy_008 | 0.667 | NA | 0.667 | 0.667 | 0.667 | 0.625/0.812 | PASS_REUSE_PURE | Standalone shows basket/bucket and ball centered at top (but red, studio style and water unclear). Routed PASS reuses Pure close-up yellow tennis ball on water with bucket context largely absent. Retain this frozen online route rather than oracle repair. |

## Decision
Keep the source frozen for future holdout measurement; the original primary metric point target and cost can pass without proving robust superiority. Do not use posthoc sensitivity or final evaluation to alter the selected v4.2 proxies or P13 route decisions. The complete standalone and integrated comparisons are separate. No Stage P16 launched.

