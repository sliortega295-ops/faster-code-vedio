# P16 — Unseen Holdout-12: frozen BAM-4D v4.2 vs frozen CVM-Qwen
Stage PASS. Scientific execution status is separate from the objective/appearance/cost claims. All samples are the pre-registered untouched holdout, not P15 Dev prompts.
## 1. Frozen admission
- P15 v4.2 18 exact source files + vendor and P9 36 exact source files verified before any pool read. All 12 selected line IDs, exact texts and P5-normalized texts have zero historical overlap. Historical selected/input records checked: 1809. No code, prompt, IR or route tuning on this holdout.
- The original P5 objective strata predicates were extracted from the frozen source; 4/4/4 sampling uses the stated deterministic seed, not scores. One nonmatching official motion text/meta row was excluded by parseability; punctuation-only differences preserve the original line text.
- Pure20 uses the actual step-8 snapshot continuation of the native 20-step schedule. The fixed first holdout case has numeric video/audio latent and raw RGB parity with continuous20. Fork@8+2 uses byte-equivalent P13 branch arithmetic and exact gate prompt/schema. Gate was sealed before any objective score.
- Both coded standalone arms use the identical Full20-Mosaic PNG byte per task. Draft uses precisely the same mosaic transform on the Fork preview; no extra 4A render. On 4A FAIL the requested nominal 40 NFE omits the 2 actual fork evaluations, so fully billed total is 42; both are reported.
## 2. Primary out-of-sample results only
| Cohort | Arm | Delivered | Valid objective (n) | All-delivery objective | Strict | Calibrated (n) | Independent box | Blind VLM | App (n) | Nat /4 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Holdout12 | Pure H3 | 12/12 | 0.526 (12) | 0.526 | 6/12 | 0.631 (10) | 0.526 | 0.854 | 0.922 (12) | 3.667 |
| Holdout12 | CVM-Qwen + Full20 | 9/12 | 0.581 (9) | 0.435 | 6/12 | 0.581 (9) | 0.581 | 0.986 | 0.354 (9) | 1.111 |
| Holdout12 | Frozen v4.2 + Full20 | 12/12 | 0.669 (12) | 0.669 | 9/12 | 0.669 (12) | 0.669 | 0.802 | 0.688 (12) | 2.500 |
| Holdout12 | 4A Fork + Full20 | 12/12 | 0.596 (12) | 0.596 | 8/12 | 0.715 (10) | 0.596 | 0.849 | 0.844 (12) | 3.333 |
| Holdout12 | 4B Fork + Draft | 12/12 | 0.641 (12) | 0.641 | 9/12 | 0.770 (10) | 0.641 | 0.833 | 0.833 (12) | 3.250 |
| Spatial | Pure H3 | 4/4 | 0.805 (4) | 0.805 | 3/4 | 0.804 (4) | 0.805 | 1.000 | 1.000 (4) | 4.000 |
| Spatial | CVM-Qwen + Full20 | 4/4 | 0.998 (4) | 0.998 | 4/4 | 0.998 (4) | 0.998 | 0.969 | 0.281 (4) | 0.750 |
| Spatial | Frozen v4.2 + Full20 | 4/4 | 0.999 (4) | 0.999 | 4/4 | 0.999 (4) | 0.999 | 0.844 | 0.438 (4) | 1.250 |
| Spatial | 4A Fork + Full20 | 4/4 | 0.955 (4) | 0.955 | 4/4 | 0.954 (4) | 0.955 | 0.875 | 0.891 (4) | 3.500 |
| Spatial | 4B Fork + Draft | 4/4 | 0.955 (4) | 0.955 | 4/4 | 0.954 (4) | 0.955 | 0.844 | 0.891 (4) | 3.500 |
| Motion | Pure H3 | 4/4 | 0.133 (4) | 0.133 | 1/4 | 0.266 (2) | 0.133 | 0.719 | 0.859 (4) | 3.500 |
| Motion | CVM-Qwen + Full20 | 4/4 | 0.160 (4) | 0.160 | 2/4 | 0.160 (4) | 0.160 | 1.000 | 0.438 (4) | 1.500 |
| Motion | Frozen v4.2 + Full20 | 4/4 | 0.422 (4) | 0.422 | 4/4 | 0.421 (4) | 0.422 | 0.781 | 0.719 (4) | 2.750 |
| Motion | 4A Fork + Full20 | 4/4 | 0.091 (4) | 0.091 | 2/4 | 0.181 (2) | 0.091 | 0.781 | 0.688 (4) | 2.750 |
| Motion | 4B Fork + Draft | 4/4 | 0.094 (4) | 0.094 | 2/4 | 0.189 (2) | 0.094 | 0.766 | 0.703 (4) | 2.750 |
| Count | Pure H3 | 4/4 | 0.641 (4) | 0.641 | 2/4 | 0.641 (4) | 0.641 | 0.844 | 0.906 (4) | 3.500 |
| Count | CVM-Qwen + Full20 | 1/4 | 0.594 (1) | 0.148 | 0/4 | 0.594 (1) | 0.594 | 1.000 | 0.312 (1) | 1.000 |
| Count | Frozen v4.2 + Full20 | 4/4 | 0.586 (4) | 0.586 | 1/4 | 0.586 (4) | 0.586 | 0.781 | 0.906 (4) | 3.500 |
| Count | 4A Fork + Full20 | 4/4 | 0.742 (4) | 0.742 | 2/4 | 0.742 (4) | 0.742 | 0.891 | 0.953 (4) | 3.750 |
| Count | 4B Fork + Draft | 4/4 | 0.875 (4) | 0.875 | 3/4 | 0.875 (4) | 0.875 | 0.891 | 0.906 (4) | 3.500 |

## 3. Holdout paired bootstrap (10,000 draws; tasks as paired samples)
Valid pair metrics exclude missing deliveries; separately reported delivery-adjusted comparisons score missing delivery zero. Neither uses hidden task selection.
| Cohort | Base | New | Metric | n | Base | New | Delta | 95% CI | W/T/L |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | original_score | 9 | 0.479 | 0.581 | 0.101 | [-0.029,0.258] | 6/2/1 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | delivery_adjusted_score | 12 | 0.526 | 0.435 | -0.091 | [-0.359,0.144] | 6/3/3 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | strict_delivery | 12 | 0.500 | 0.500 | 0.000 | [-0.333,0.333] | 2/8/2 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | calibrated_score | 7 | 0.616 | 0.746 | 0.130 | [-0.033,0.319] | 6/0/1 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | independent_box_score | 9 | 0.479 | 0.581 | 0.101 | [-0.029,0.258] | 6/2/1 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | vlm_score | 9 | 0.875 | 0.986 | 0.111 | [-0.028,0.292] | 2/6/1 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | appearance | 9 | 0.917 | 0.354 | -0.562 | [-0.694,-0.410] | 0/0/9 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | naturalness | 9 | 3.667 | 1.111 | -2.556 | [-3.111,-1.889] | 0/0/9 |
| Holdout12 | Pure H3 | CVM-Qwen + Full20 | cross_label_sensitivity | 9 | 0.472 | 0.601 | 0.129 | [-0.010,0.284] | 6/2/1 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | original_score | 12 | 0.526 | 0.669 | 0.143 | [-0.049,0.341] | 9/0/3 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | delivery_adjusted_score | 12 | 0.526 | 0.669 | 0.143 | [-0.049,0.341] | 9/0/3 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | strict_delivery | 12 | 0.500 | 0.750 | 0.250 | [-0.083,0.583] | 4/7/1 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | calibrated_score | 10 | 0.631 | 0.670 | 0.039 | [-0.129,0.205] | 7/0/3 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | independent_box_score | 12 | 0.526 | 0.669 | 0.143 | [-0.049,0.341] | 9/0/3 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | vlm_score | 12 | 0.854 | 0.802 | -0.052 | [-0.177,0.052] | 3/6/3 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | appearance | 12 | 0.922 | 0.688 | -0.234 | [-0.411,-0.068] | 2/2/8 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | naturalness | 12 | 3.667 | 2.500 | -1.167 | [-2.000,-0.333] | 2/2/8 |
| Holdout12 | Pure H3 | Frozen v4.2 + Full20 | cross_label_sensitivity | 12 | 0.521 | 0.669 | 0.148 | [-0.044,0.345] | 9/0/3 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | original_score | 12 | 0.526 | 0.596 | 0.070 | [-0.025,0.191] | 4/7/1 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | delivery_adjusted_score | 12 | 0.526 | 0.596 | 0.070 | [-0.025,0.191] | 4/7/1 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | strict_delivery | 12 | 0.500 | 0.667 | 0.167 | [0.000,0.417] | 2/10/0 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | calibrated_score | 10 | 0.631 | 0.715 | 0.084 | [-0.035,0.223] | 4/5/1 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | independent_box_score | 12 | 0.526 | 0.596 | 0.070 | [-0.025,0.191] | 4/7/1 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | vlm_score | 12 | 0.854 | 0.849 | -0.005 | [-0.109,0.073] | 3/8/1 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | appearance | 12 | 0.922 | 0.844 | -0.078 | [-0.188,0.016] | 1/8/3 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | naturalness | 12 | 3.667 | 3.333 | -0.333 | [-0.833,0.083] | 1/8/3 |
| Holdout12 | Pure H3 | 4A Fork + Full20 | cross_label_sensitivity | 12 | 0.521 | 0.596 | 0.075 | [-0.024,0.198] | 4/7/1 |
| Holdout12 | Pure H3 | 4B Fork + Draft | original_score | 12 | 0.526 | 0.641 | 0.115 | [-0.037,0.321] | 3/7/2 |
| Holdout12 | Pure H3 | 4B Fork + Draft | delivery_adjusted_score | 12 | 0.526 | 0.641 | 0.115 | [-0.037,0.321] | 3/7/2 |
| Holdout12 | Pure H3 | 4B Fork + Draft | strict_delivery | 12 | 0.500 | 0.750 | 0.250 | [0.000,0.500] | 3/9/0 |
| Holdout12 | Pure H3 | 4B Fork + Draft | calibrated_score | 10 | 0.631 | 0.770 | 0.138 | [-0.047,0.372] | 3/5/2 |
| Holdout12 | Pure H3 | 4B Fork + Draft | independent_box_score | 12 | 0.526 | 0.641 | 0.115 | [-0.037,0.321] | 3/7/2 |
| Holdout12 | Pure H3 | 4B Fork + Draft | vlm_score | 12 | 0.854 | 0.833 | -0.021 | [-0.188,0.141] | 2/7/3 |
| Holdout12 | Pure H3 | 4B Fork + Draft | appearance | 12 | 0.922 | 0.833 | -0.089 | [-0.198,0.010] | 1/7/4 |
| Holdout12 | Pure H3 | 4B Fork + Draft | naturalness | 12 | 3.667 | 3.250 | -0.417 | [-0.917,0.083] | 1/7/4 |
| Holdout12 | Pure H3 | 4B Fork + Draft | cross_label_sensitivity | 12 | 0.521 | 0.641 | 0.120 | [-0.032,0.323] | 3/8/1 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | original_score | 9 | 0.581 | 0.704 | 0.124 | [-0.053,0.337] | 4/1/4 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | delivery_adjusted_score | 12 | 0.435 | 0.669 | 0.233 | [0.051,0.430] | 7/1/4 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | strict_delivery | 12 | 0.500 | 0.750 | 0.250 | [0.000,0.500] | 3/9/0 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | calibrated_score | 9 | 0.581 | 0.704 | 0.123 | [-0.054,0.337] | 4/1/4 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | independent_box_score | 9 | 0.581 | 0.704 | 0.124 | [-0.053,0.337] | 4/1/4 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | vlm_score | 9 | 0.986 | 0.833 | -0.153 | [-0.306,-0.014] | 1/4/4 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | appearance | 9 | 0.354 | 0.604 | 0.250 | [0.056,0.417] | 7/0/2 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | naturalness | 9 | 1.111 | 2.111 | 1.000 | [0.333,1.667] | 6/2/1 |
| Holdout12 | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | cross_label_sensitivity | 9 | 0.601 | 0.704 | 0.103 | [-0.076,0.325] | 3/1/5 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | original_score | 9 | 0.581 | 0.538 | -0.043 | [-0.108,0.007] | 2/2/5 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 12 | 0.435 | 0.596 | 0.161 | [-0.040,0.404] | 5/2/5 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | strict_delivery | 12 | 0.500 | 0.667 | 0.167 | [0.000,0.417] | 2/10/0 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | calibrated_score | 7 | 0.746 | 0.691 | -0.055 | [-0.138,0.010] | 2/0/5 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | independent_box_score | 9 | 0.581 | 0.538 | -0.043 | [-0.108,0.007] | 2/2/5 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | vlm_score | 9 | 0.986 | 0.847 | -0.139 | [-0.306,0.000] | 1/5/3 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | appearance | 9 | 0.354 | 0.792 | 0.438 | [0.208,0.625] | 8/0/1 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | naturalness | 9 | 1.111 | 3.111 | 2.000 | [1.000,2.889] | 8/0/1 |
| Holdout12 | CVM-Qwen + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 9 | 0.601 | 0.538 | -0.064 | [-0.127,-0.014] | 1/2/6 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | original_score | 9 | 0.581 | 0.522 | -0.059 | [-0.116,-0.013] | 1/2/6 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | delivery_adjusted_score | 12 | 0.435 | 0.641 | 0.206 | [-0.041,0.483] | 4/2/6 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | strict_delivery | 12 | 0.500 | 0.750 | 0.250 | [0.000,0.500] | 3/9/0 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | calibrated_score | 7 | 0.746 | 0.671 | -0.076 | [-0.143,-0.024] | 1/0/6 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | independent_box_score | 9 | 0.581 | 0.522 | -0.059 | [-0.116,-0.013] | 1/2/6 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | vlm_score | 9 | 0.986 | 0.778 | -0.208 | [-0.389,-0.035] | 1/4/4 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | appearance | 9 | 0.354 | 0.778 | 0.424 | [0.194,0.618] | 8/0/1 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | naturalness | 9 | 1.111 | 3.000 | 1.889 | [0.889,2.778] | 8/0/1 |
| Holdout12 | CVM-Qwen + Full20 | 4B Fork + Draft | cross_label_sensitivity | 9 | 0.601 | 0.522 | -0.080 | [-0.155,-0.017] | 1/2/6 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | original_score | 12 | 0.669 | 0.596 | -0.073 | [-0.247,0.087] | 2/5/5 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 12 | 0.669 | 0.596 | -0.073 | [-0.247,0.087] | 2/5/5 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | strict_delivery | 12 | 0.750 | 0.667 | -0.083 | [-0.333,0.167] | 1/9/2 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | calibrated_score | 10 | 0.670 | 0.715 | 0.045 | [-0.032,0.150] | 2/5/3 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | independent_box_score | 12 | 0.669 | 0.596 | -0.073 | [-0.247,0.087] | 2/5/5 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | vlm_score | 12 | 0.802 | 0.849 | 0.047 | [0.000,0.120] | 2/10/0 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | appearance | 12 | 0.688 | 0.844 | 0.156 | [0.005,0.328] | 5/6/1 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | naturalness | 12 | 2.500 | 3.333 | 0.833 | [0.083,1.667] | 5/6/1 |
| Holdout12 | Frozen v4.2 + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 12 | 0.669 | 0.596 | -0.073 | [-0.247,0.087] | 2/5/5 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | original_score | 12 | 0.669 | 0.641 | -0.027 | [-0.239,0.177] | 4/1/7 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | delivery_adjusted_score | 12 | 0.669 | 0.641 | -0.027 | [-0.239,0.177] | 4/1/7 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | strict_delivery | 12 | 0.750 | 0.750 | 0.000 | [-0.333,0.333] | 2/8/2 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | calibrated_score | 10 | 0.670 | 0.770 | 0.099 | [-0.042,0.268] | 4/1/5 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | independent_box_score | 12 | 0.669 | 0.641 | -0.027 | [-0.239,0.177] | 4/1/7 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | vlm_score | 12 | 0.802 | 0.833 | 0.031 | [-0.094,0.156] | 4/5/3 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | appearance | 12 | 0.688 | 0.833 | 0.146 | [-0.010,0.328] | 6/4/2 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | naturalness | 12 | 2.500 | 3.250 | 0.750 | [0.000,1.583] | 5/5/2 |
| Holdout12 | Frozen v4.2 + Full20 | 4B Fork + Draft | cross_label_sensitivity | 12 | 0.669 | 0.641 | -0.027 | [-0.239,0.177] | 4/1/7 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | original_score | 12 | 0.596 | 0.641 | 0.045 | [-0.037,0.173] | 2/8/2 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | delivery_adjusted_score | 12 | 0.596 | 0.641 | 0.045 | [-0.037,0.173] | 2/8/2 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | strict_delivery | 12 | 0.667 | 0.750 | 0.083 | [0.000,0.250] | 1/11/0 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | calibrated_score | 10 | 0.715 | 0.770 | 0.055 | [-0.045,0.207] | 2/6/2 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | independent_box_score | 12 | 0.596 | 0.641 | 0.045 | [-0.037,0.173] | 2/8/2 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | vlm_score | 12 | 0.849 | 0.833 | -0.016 | [-0.120,0.089] | 2/7/3 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | appearance | 12 | 0.844 | 0.833 | -0.010 | [-0.047,0.016] | 1/10/1 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | naturalness | 12 | 3.333 | 3.250 | -0.083 | [-0.250,0.000] | 0/11/1 |
| Holdout12 | 4A Fork + Full20 | 4B Fork + Draft | cross_label_sensitivity | 12 | 0.596 | 0.641 | 0.045 | [-0.037,0.173] | 2/8/2 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | original_score | 4 | 0.805 | 0.998 | 0.193 | [0.028,0.464] | 4/0/0 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | delivery_adjusted_score | 4 | 0.805 | 0.998 | 0.193 | [0.028,0.464] | 4/0/0 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | strict_delivery | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | calibrated_score | 4 | 0.804 | 0.998 | 0.194 | [0.029,0.464] | 4/0/0 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | independent_box_score | 4 | 0.805 | 0.998 | 0.193 | [0.028,0.464] | 4/0/0 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | vlm_score | 4 | 1.000 | 0.969 | -0.031 | [-0.094,0.000] | 0/3/1 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | appearance | 4 | 1.000 | 0.281 | -0.719 | [-0.828,-0.641] | 0/0/4 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | naturalness | 4 | 4.000 | 0.750 | -3.250 | [-3.750,-3.000] | 0/0/4 |
| Spatial | Pure H3 | CVM-Qwen + Full20 | cross_label_sensitivity | 4 | 0.805 | 0.998 | 0.193 | [0.028,0.464] | 4/0/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | original_score | 4 | 0.805 | 0.999 | 0.194 | [0.026,0.469] | 4/0/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.805 | 0.999 | 0.194 | [0.026,0.469] | 4/0/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | strict_delivery | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | calibrated_score | 4 | 0.804 | 0.999 | 0.194 | [0.027,0.469] | 4/0/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | independent_box_score | 4 | 0.805 | 0.999 | 0.194 | [0.026,0.469] | 4/0/0 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | vlm_score | 4 | 1.000 | 0.844 | -0.156 | [-0.375,0.000] | 0/2/2 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | appearance | 4 | 1.000 | 0.438 | -0.562 | [-0.750,-0.375] | 0/0/4 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | naturalness | 4 | 4.000 | 1.250 | -2.750 | [-3.500,-2.000] | 0/0/4 |
| Spatial | Pure H3 | Frozen v4.2 + Full20 | cross_label_sensitivity | 4 | 0.805 | 0.999 | 0.194 | [0.026,0.469] | 4/0/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | original_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | strict_delivery | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | calibrated_score | 4 | 0.804 | 0.954 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | independent_box_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4A Fork + Full20 | vlm_score | 4 | 1.000 | 0.875 | -0.125 | [-0.375,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4A Fork + Full20 | appearance | 4 | 1.000 | 0.891 | -0.109 | [-0.328,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4A Fork + Full20 | naturalness | 4 | 4.000 | 3.500 | -0.500 | [-1.500,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | original_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | strict_delivery | 4 | 0.750 | 1.000 | 0.250 | [0.000,0.750] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | calibrated_score | 4 | 0.804 | 0.954 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | independent_box_score | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | Pure H3 | 4B Fork + Draft | vlm_score | 4 | 1.000 | 0.844 | -0.156 | [-0.469,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4B Fork + Draft | appearance | 4 | 1.000 | 0.891 | -0.109 | [-0.328,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4B Fork + Draft | naturalness | 4 | 4.000 | 3.500 | -0.500 | [-1.500,0.000] | 0/3/1 |
| Spatial | Pure H3 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.805 | 0.955 | 0.150 | [0.000,0.450] | 1/3/0 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | original_score | 4 | 0.998 | 0.999 | 0.001 | [-0.003,0.005] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.998 | 0.999 | 0.001 | [-0.003,0.005] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | calibrated_score | 4 | 0.998 | 0.999 | 0.001 | [-0.003,0.005] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | independent_box_score | 4 | 0.998 | 0.999 | 0.001 | [-0.003,0.005] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | vlm_score | 4 | 0.969 | 0.844 | -0.125 | [-0.375,0.062] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | appearance | 4 | 0.281 | 0.438 | 0.156 | [0.000,0.312] | 3/0/1 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | naturalness | 4 | 0.750 | 1.250 | 0.500 | [0.000,1.000] | 2/2/0 |
| Spatial | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | cross_label_sensitivity | 4 | 0.998 | 0.999 | 0.001 | [-0.003,0.005] | 1/1/2 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | original_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | calibrated_score | 4 | 0.998 | 0.954 | -0.044 | [-0.088,0.001] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | independent_box_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | vlm_score | 4 | 0.969 | 0.875 | -0.094 | [-0.375,0.094] | 1/2/1 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | appearance | 4 | 0.281 | 0.891 | 0.609 | [0.359,0.812] | 4/0/0 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | naturalness | 4 | 0.750 | 3.500 | 2.750 | [1.500,3.750] | 4/0/0 |
| Spatial | CVM-Qwen + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | original_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | calibrated_score | 4 | 0.998 | 0.954 | -0.044 | [-0.088,0.001] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.969 | 0.844 | -0.125 | [-0.469,0.094] | 1/2/1 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | appearance | 4 | 0.281 | 0.891 | 0.609 | [0.359,0.812] | 4/0/0 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | naturalness | 4 | 0.750 | 3.500 | 2.750 | [1.500,3.750] | 4/0/0 |
| Spatial | CVM-Qwen + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.998 | 0.955 | -0.043 | [-0.088,0.002] | 1/0/3 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | original_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | calibrated_score | 4 | 0.999 | 0.954 | -0.044 | [-0.087,-0.002] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | independent_box_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | vlm_score | 4 | 0.844 | 0.875 | 0.031 | [0.000,0.094] | 1/3/0 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | appearance | 4 | 0.438 | 0.891 | 0.453 | [0.156,0.750] | 3/1/0 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | naturalness | 4 | 1.250 | 3.500 | 2.250 | [0.750,3.500] | 3/1/0 |
| Spatial | Frozen v4.2 + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | original_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | calibrated_score | 4 | 0.999 | 0.954 | -0.044 | [-0.087,-0.002] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.844 | 0.844 | 0.000 | [-0.094,0.094] | 1/2/1 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | appearance | 4 | 0.438 | 0.891 | 0.453 | [0.156,0.750] | 3/1/0 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | naturalness | 4 | 1.250 | 3.500 | 2.250 | [0.750,3.500] | 3/1/0 |
| Spatial | Frozen v4.2 + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.999 | 0.955 | -0.044 | [-0.087,-0.001] | 0/1/3 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | original_score | 4 | 0.955 | 0.955 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.955 | 0.955 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | strict_delivery | 4 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | calibrated_score | 4 | 0.954 | 0.954 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.955 | 0.955 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.875 | 0.844 | -0.031 | [-0.094,0.000] | 0/3/1 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | appearance | 4 | 0.891 | 0.891 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| Spatial | 4A Fork + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.955 | 0.955 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | Pure H3 | CVM-Qwen + Full20 | original_score | 4 | 0.133 | 0.160 | 0.027 | [-0.161,0.241] | 1/2/1 |
| Motion | Pure H3 | CVM-Qwen + Full20 | delivery_adjusted_score | 4 | 0.133 | 0.160 | 0.027 | [-0.161,0.241] | 1/2/1 |
| Motion | Pure H3 | CVM-Qwen + Full20 | strict_delivery | 4 | 0.250 | 0.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | Pure H3 | CVM-Qwen + Full20 | calibrated_score | 2 | 0.266 | 0.320 | 0.054 | [-0.215,0.322] | 1/0/1 |
| Motion | Pure H3 | CVM-Qwen + Full20 | independent_box_score | 4 | 0.133 | 0.160 | 0.027 | [-0.161,0.241] | 1/2/1 |
| Motion | Pure H3 | CVM-Qwen + Full20 | vlm_score | 4 | 0.719 | 1.000 | 0.281 | [0.000,0.562] | 2/2/0 |
| Motion | Pure H3 | CVM-Qwen + Full20 | appearance | 4 | 0.859 | 0.438 | -0.422 | [-0.656,-0.188] | 0/0/4 |
| Motion | Pure H3 | CVM-Qwen + Full20 | naturalness | 4 | 3.500 | 1.500 | -2.000 | [-3.000,-1.000] | 0/0/4 |
| Motion | Pure H3 | CVM-Qwen + Full20 | cross_label_sensitivity | 4 | 0.133 | 0.160 | 0.027 | [-0.161,0.241] | 1/2/1 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | original_score | 4 | 0.133 | 0.422 | 0.289 | [-0.084,0.662] | 3/0/1 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.133 | 0.422 | 0.289 | [-0.084,0.662] | 3/0/1 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | strict_delivery | 4 | 0.250 | 1.000 | 0.750 | [0.250,1.000] | 3/1/0 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | calibrated_score | 2 | 0.266 | 0.181 | -0.085 | [-0.221,0.052] | 1/0/1 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | independent_box_score | 4 | 0.133 | 0.422 | 0.289 | [-0.084,0.662] | 3/0/1 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | vlm_score | 4 | 0.719 | 0.781 | 0.062 | [0.000,0.141] | 2/2/0 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | appearance | 4 | 0.859 | 0.719 | -0.141 | [-0.344,0.078] | 1/0/3 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | naturalness | 4 | 3.500 | 2.750 | -0.750 | [-1.750,0.500] | 1/0/3 |
| Motion | Pure H3 | Frozen v4.2 + Full20 | cross_label_sensitivity | 4 | 0.133 | 0.422 | 0.289 | [-0.084,0.662] | 3/0/1 |
| Motion | Pure H3 | 4A Fork + Full20 | original_score | 4 | 0.133 | 0.091 | -0.042 | [-0.166,0.040] | 1/2/1 |
| Motion | Pure H3 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.133 | 0.091 | -0.042 | [-0.166,0.040] | 1/2/1 |
| Motion | Pure H3 | 4A Fork + Full20 | strict_delivery | 4 | 0.250 | 0.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | Pure H3 | 4A Fork + Full20 | calibrated_score | 2 | 0.266 | 0.181 | -0.085 | [-0.221,0.052] | 1/0/1 |
| Motion | Pure H3 | 4A Fork + Full20 | independent_box_score | 4 | 0.133 | 0.091 | -0.042 | [-0.166,0.040] | 1/2/1 |
| Motion | Pure H3 | 4A Fork + Full20 | vlm_score | 4 | 0.719 | 0.781 | 0.062 | [0.000,0.141] | 2/2/0 |
| Motion | Pure H3 | 4A Fork + Full20 | appearance | 4 | 0.859 | 0.688 | -0.172 | [-0.344,0.000] | 0/2/2 |
| Motion | Pure H3 | 4A Fork + Full20 | naturalness | 4 | 3.500 | 2.750 | -0.750 | [-1.500,0.000] | 0/2/2 |
| Motion | Pure H3 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.133 | 0.091 | -0.042 | [-0.166,0.040] | 1/2/1 |
| Motion | Pure H3 | 4B Fork + Draft | original_score | 4 | 0.133 | 0.094 | -0.039 | [-0.170,0.054] | 1/2/1 |
| Motion | Pure H3 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.133 | 0.094 | -0.039 | [-0.170,0.054] | 1/2/1 |
| Motion | Pure H3 | 4B Fork + Draft | strict_delivery | 4 | 0.250 | 0.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| Motion | Pure H3 | 4B Fork + Draft | calibrated_score | 2 | 0.266 | 0.189 | -0.078 | [-0.227,0.072] | 1/0/1 |
| Motion | Pure H3 | 4B Fork + Draft | independent_box_score | 4 | 0.133 | 0.094 | -0.039 | [-0.170,0.054] | 1/2/1 |
| Motion | Pure H3 | 4B Fork + Draft | vlm_score | 4 | 0.719 | 0.766 | 0.047 | [-0.047,0.188] | 1/2/1 |
| Motion | Pure H3 | 4B Fork + Draft | appearance | 4 | 0.859 | 0.703 | -0.156 | [-0.328,0.000] | 0/2/2 |
| Motion | Pure H3 | 4B Fork + Draft | naturalness | 4 | 3.500 | 2.750 | -0.750 | [-1.500,0.000] | 0/2/2 |
| Motion | Pure H3 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.133 | 0.094 | -0.039 | [-0.170,0.054] | 1/2/1 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | original_score | 4 | 0.160 | 0.422 | 0.262 | [-0.138,0.662] | 2/0/2 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.160 | 0.422 | 0.262 | [-0.138,0.662] | 2/0/2 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | strict_delivery | 4 | 0.500 | 1.000 | 0.500 | [0.000,1.000] | 2/2/0 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | calibrated_score | 4 | 0.160 | 0.421 | 0.262 | [-0.138,0.662] | 2/0/2 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | independent_box_score | 4 | 0.160 | 0.422 | 0.262 | [-0.138,0.662] | 2/0/2 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | vlm_score | 4 | 1.000 | 0.781 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | appearance | 4 | 0.438 | 0.719 | 0.281 | [-0.125,0.531] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | naturalness | 4 | 1.500 | 2.750 | 1.250 | [-0.250,2.000] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | cross_label_sensitivity | 4 | 0.160 | 0.422 | 0.262 | [-0.138,0.662] | 2/0/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | original_score | 4 | 0.160 | 0.091 | -0.069 | [-0.202,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.160 | 0.091 | -0.069 | [-0.202,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 0.500 | 0.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | calibrated_score | 2 | 0.320 | 0.181 | -0.138 | [-0.270,-0.007] | 0/0/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | independent_box_score | 4 | 0.160 | 0.091 | -0.069 | [-0.202,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | vlm_score | 4 | 1.000 | 0.781 | -0.219 | [-0.438,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | appearance | 4 | 0.438 | 0.688 | 0.250 | [-0.125,0.531] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | naturalness | 4 | 1.500 | 2.750 | 1.250 | [-0.250,2.500] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.160 | 0.091 | -0.069 | [-0.202,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | original_score | 4 | 0.160 | 0.094 | -0.066 | [-0.187,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.160 | 0.094 | -0.066 | [-0.187,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | strict_delivery | 4 | 0.500 | 0.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | calibrated_score | 2 | 0.320 | 0.189 | -0.131 | [-0.250,-0.012] | 0/0/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.160 | 0.094 | -0.066 | [-0.187,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | vlm_score | 4 | 1.000 | 0.766 | -0.234 | [-0.469,0.000] | 0/2/2 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | appearance | 4 | 0.438 | 0.703 | 0.266 | [-0.109,0.562] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | naturalness | 4 | 1.500 | 2.750 | 1.250 | [-0.250,2.500] | 3/0/1 |
| Motion | CVM-Qwen + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.160 | 0.094 | -0.066 | [-0.187,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | original_score | 4 | 0.422 | 0.091 | -0.331 | [-0.662,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.422 | 0.091 | -0.331 | [-0.662,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 1.000 | 0.500 | -0.500 | [-1.000,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | calibrated_score | 2 | 0.181 | 0.181 | 0.000 | [0.000,0.000] | 0/2/0 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | independent_box_score | 4 | 0.422 | 0.091 | -0.331 | [-0.662,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | vlm_score | 4 | 0.781 | 0.781 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | appearance | 4 | 0.719 | 0.688 | -0.031 | [-0.141,0.047] | 1/2/1 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | naturalness | 4 | 2.750 | 2.750 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Motion | Frozen v4.2 + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.422 | 0.091 | -0.331 | [-0.662,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | original_score | 4 | 0.422 | 0.094 | -0.327 | [-0.662,0.007] | 1/0/3 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.422 | 0.094 | -0.327 | [-0.662,0.007] | 1/0/3 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | strict_delivery | 4 | 1.000 | 0.500 | -0.500 | [-1.000,0.000] | 0/2/2 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | calibrated_score | 2 | 0.181 | 0.189 | 0.007 | [-0.006,0.020] | 1/0/1 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.422 | 0.094 | -0.327 | [-0.662,0.007] | 1/0/3 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.781 | 0.766 | -0.016 | [-0.094,0.047] | 1/2/1 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | appearance | 4 | 0.719 | 0.703 | -0.016 | [-0.125,0.062] | 2/1/1 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | naturalness | 4 | 2.750 | 2.750 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Motion | Frozen v4.2 + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.422 | 0.094 | -0.327 | [-0.662,0.007] | 1/0/3 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | original_score | 4 | 0.091 | 0.094 | 0.003 | [-0.004,0.014] | 1/2/1 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.091 | 0.094 | 0.003 | [-0.004,0.014] | 1/2/1 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | strict_delivery | 4 | 0.500 | 0.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | calibrated_score | 2 | 0.181 | 0.189 | 0.007 | [-0.006,0.020] | 1/0/1 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.091 | 0.094 | 0.003 | [-0.004,0.014] | 1/2/1 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.781 | 0.766 | -0.016 | [-0.094,0.047] | 1/2/1 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | appearance | 4 | 0.688 | 0.703 | 0.016 | [0.000,0.047] | 1/3/0 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | naturalness | 4 | 2.750 | 2.750 | 0.000 | [0.000,0.000] | 0/4/0 |
| Motion | 4A Fork + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.091 | 0.094 | 0.003 | [-0.004,0.014] | 1/2/1 |
| Count | Pure H3 | CVM-Qwen + Full20 | original_score | 1 | 0.562 | 0.594 | 0.031 | [0.031,0.031] | 1/0/0 |
| Count | Pure H3 | CVM-Qwen + Full20 | delivery_adjusted_score | 4 | 0.641 | 0.148 | -0.492 | [-1.000,0.016] | 1/1/2 |
| Count | Pure H3 | CVM-Qwen + Full20 | strict_delivery | 4 | 0.500 | 0.000 | -0.500 | [-1.000,0.000] | 0/2/2 |
| Count | Pure H3 | CVM-Qwen + Full20 | calibrated_score | 1 | 0.562 | 0.594 | 0.031 | [0.031,0.031] | 1/0/0 |
| Count | Pure H3 | CVM-Qwen + Full20 | independent_box_score | 1 | 0.562 | 0.594 | 0.031 | [0.031,0.031] | 1/0/0 |
| Count | Pure H3 | CVM-Qwen + Full20 | vlm_score | 1 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/1/0 |
| Count | Pure H3 | CVM-Qwen + Full20 | appearance | 1 | 0.812 | 0.312 | -0.500 | [-0.500,-0.500] | 0/0/1 |
| Count | Pure H3 | CVM-Qwen + Full20 | naturalness | 1 | 3.000 | 1.000 | -2.000 | [-2.000,-2.000] | 0/0/1 |
| Count | Pure H3 | CVM-Qwen + Full20 | cross_label_sensitivity | 1 | 0.500 | 0.781 | 0.281 | [0.281,0.281] | 1/0/0 |
| Count | Pure H3 | Frozen v4.2 + Full20 | original_score | 4 | 0.641 | 0.586 | -0.055 | [-0.312,0.203] | 2/0/2 |
| Count | Pure H3 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.641 | 0.586 | -0.055 | [-0.312,0.203] | 2/0/2 |
| Count | Pure H3 | Frozen v4.2 + Full20 | strict_delivery | 4 | 0.500 | 0.250 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Count | Pure H3 | Frozen v4.2 + Full20 | calibrated_score | 4 | 0.641 | 0.586 | -0.055 | [-0.312,0.203] | 2/0/2 |
| Count | Pure H3 | Frozen v4.2 + Full20 | independent_box_score | 4 | 0.641 | 0.586 | -0.055 | [-0.312,0.203] | 2/0/2 |
| Count | Pure H3 | Frozen v4.2 + Full20 | vlm_score | 4 | 0.844 | 0.781 | -0.062 | [-0.328,0.141] | 1/2/1 |
| Count | Pure H3 | Frozen v4.2 + Full20 | appearance | 4 | 0.906 | 0.906 | 0.000 | [-0.141,0.141] | 1/2/1 |
| Count | Pure H3 | Frozen v4.2 + Full20 | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Count | Pure H3 | Frozen v4.2 + Full20 | cross_label_sensitivity | 4 | 0.625 | 0.586 | -0.039 | [-0.312,0.234] | 2/0/2 |
| Count | Pure H3 | 4A Fork + Full20 | original_score | 4 | 0.641 | 0.742 | 0.102 | [0.000,0.234] | 2/2/0 |
| Count | Pure H3 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.641 | 0.742 | 0.102 | [0.000,0.234] | 2/2/0 |
| Count | Pure H3 | 4A Fork + Full20 | strict_delivery | 4 | 0.500 | 0.500 | 0.000 | [0.000,0.000] | 0/4/0 |
| Count | Pure H3 | 4A Fork + Full20 | calibrated_score | 4 | 0.641 | 0.742 | 0.102 | [0.000,0.234] | 2/2/0 |
| Count | Pure H3 | 4A Fork + Full20 | independent_box_score | 4 | 0.641 | 0.742 | 0.102 | [0.000,0.234] | 2/2/0 |
| Count | Pure H3 | 4A Fork + Full20 | vlm_score | 4 | 0.844 | 0.891 | 0.047 | [0.000,0.141] | 1/3/0 |
| Count | Pure H3 | 4A Fork + Full20 | appearance | 4 | 0.906 | 0.953 | 0.047 | [0.000,0.141] | 1/3/0 |
| Count | Pure H3 | 4A Fork + Full20 | naturalness | 4 | 3.500 | 3.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | Pure H3 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.625 | 0.742 | 0.117 | [0.000,0.234] | 2/2/0 |
| Count | Pure H3 | 4B Fork + Draft | original_score | 4 | 0.641 | 0.875 | 0.234 | [-0.047,0.750] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.641 | 0.875 | 0.234 | [-0.047,0.750] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | strict_delivery | 4 | 0.500 | 0.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | Pure H3 | 4B Fork + Draft | calibrated_score | 4 | 0.641 | 0.875 | 0.234 | [-0.047,0.750] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | independent_box_score | 4 | 0.641 | 0.875 | 0.234 | [-0.047,0.750] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | vlm_score | 4 | 0.844 | 0.891 | 0.047 | [-0.328,0.469] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | appearance | 4 | 0.906 | 0.906 | 0.000 | [-0.141,0.141] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Count | Pure H3 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.625 | 0.875 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | original_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | delivery_adjusted_score | 4 | 0.148 | 0.586 | 0.438 | [0.188,0.688] | 4/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | strict_delivery | 4 | 0.000 | 0.250 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | calibrated_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | independent_box_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | vlm_score | 1 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/1/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | appearance | 1 | 0.312 | 0.812 | 0.500 | [0.500,0.500] | 1/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | naturalness | 1 | 1.000 | 3.000 | 2.000 | [2.000,2.000] | 1/0/0 |
| Count | CVM-Qwen + Full20 | Frozen v4.2 + Full20 | cross_label_sensitivity | 1 | 0.781 | 0.656 | -0.125 | [-0.125,-0.125] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | original_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.148 | 0.742 | 0.594 | [0.188,1.000] | 4/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 0.000 | 0.500 | 0.500 | [0.000,1.000] | 2/2/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | calibrated_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | independent_box_score | 1 | 0.594 | 0.656 | 0.062 | [0.062,0.062] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | vlm_score | 1 | 1.000 | 1.000 | 0.000 | [0.000,0.000] | 0/1/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | appearance | 1 | 0.312 | 0.812 | 0.500 | [0.500,0.500] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | naturalness | 1 | 1.000 | 3.000 | 2.000 | [2.000,2.000] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 1 | 0.781 | 0.656 | -0.125 | [-0.125,-0.125] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | original_score | 1 | 0.594 | 0.500 | -0.094 | [-0.094,-0.094] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.148 | 0.875 | 0.727 | [0.180,1.000] | 3/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | strict_delivery | 4 | 0.000 | 0.750 | 0.750 | [0.250,1.000] | 3/1/0 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | calibrated_score | 1 | 0.594 | 0.500 | -0.094 | [-0.094,-0.094] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | independent_box_score | 1 | 0.594 | 0.500 | -0.094 | [-0.094,-0.094] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | vlm_score | 1 | 1.000 | 0.562 | -0.438 | [-0.438,-0.438] | 0/0/1 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | appearance | 1 | 0.312 | 0.625 | 0.312 | [0.312,0.312] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | naturalness | 1 | 1.000 | 2.000 | 1.000 | [1.000,1.000] | 1/0/0 |
| Count | CVM-Qwen + Full20 | 4B Fork + Draft | cross_label_sensitivity | 1 | 0.781 | 0.500 | -0.281 | [-0.281,-0.281] | 0/0/1 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | original_score | 4 | 0.586 | 0.742 | 0.156 | [0.000,0.328] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | delivery_adjusted_score | 4 | 0.586 | 0.742 | 0.156 | [0.000,0.328] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | strict_delivery | 4 | 0.250 | 0.500 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | calibrated_score | 4 | 0.586 | 0.742 | 0.156 | [0.000,0.328] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | independent_box_score | 4 | 0.586 | 0.742 | 0.156 | [0.000,0.328] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | vlm_score | 4 | 0.781 | 0.891 | 0.109 | [0.000,0.328] | 1/3/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | appearance | 4 | 0.906 | 0.953 | 0.047 | [0.000,0.141] | 1/3/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | naturalness | 4 | 3.500 | 3.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | Frozen v4.2 + Full20 | 4A Fork + Full20 | cross_label_sensitivity | 4 | 0.586 | 0.742 | 0.156 | [0.000,0.328] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | original_score | 4 | 0.586 | 0.875 | 0.289 | [-0.008,0.562] | 3/0/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.586 | 0.875 | 0.289 | [-0.008,0.562] | 3/0/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | strict_delivery | 4 | 0.250 | 0.750 | 0.500 | [0.000,1.000] | 2/2/0 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | calibrated_score | 4 | 0.586 | 0.875 | 0.289 | [-0.008,0.562] | 3/0/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.586 | 0.875 | 0.289 | [-0.008,0.562] | 3/0/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.781 | 0.891 | 0.109 | [-0.219,0.438] | 2/1/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | appearance | 4 | 0.906 | 0.906 | 0.000 | [-0.141,0.141] | 1/2/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | naturalness | 4 | 3.500 | 3.500 | 0.000 | [-0.750,0.750] | 1/2/1 |
| Count | Frozen v4.2 + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.586 | 0.875 | 0.289 | [-0.008,0.562] | 3/0/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | original_score | 4 | 0.742 | 0.875 | 0.133 | [-0.117,0.516] | 1/2/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | delivery_adjusted_score | 4 | 0.742 | 0.875 | 0.133 | [-0.117,0.516] | 1/2/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | strict_delivery | 4 | 0.500 | 0.750 | 0.250 | [0.000,0.750] | 1/3/0 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | calibrated_score | 4 | 0.742 | 0.875 | 0.133 | [-0.117,0.516] | 1/2/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | independent_box_score | 4 | 0.742 | 0.875 | 0.133 | [-0.117,0.516] | 1/2/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | vlm_score | 4 | 0.891 | 0.891 | 0.000 | [-0.328,0.328] | 1/2/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | appearance | 4 | 0.953 | 0.906 | -0.047 | [-0.141,0.000] | 0/3/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | naturalness | 4 | 3.750 | 3.500 | -0.250 | [-0.750,0.000] | 0/3/1 |
| Count | 4A Fork + Full20 | 4B Fork + Draft | cross_label_sensitivity | 4 | 0.742 | 0.875 | 0.133 | [-0.117,0.516] | 1/2/1 |

## 4. Explicit claim check
- Delivery-adjusted CVM 0.435, v4.2 0.669; common valid-9 CVM 0.581, v4.2 0.704. Point-score beat both: True. Paired CI positive: False.
- Common appearance CVM 0.354, v4.2 0.604; known token ratio 11.18x; unknown core usage calls CVM/v4.2 162/0. Missing usage never imputed.
## 5. Coding, service and total DiT NFE
| Arm | Coding tokens | Input | Cache | Output | Reasoning | Coding wall s | CPU proxy s | Delivered service s | Incurred service s | Total NFE | Nominal NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 86.9 | 86.9 | 20.0 | 20.0 |
| CVM-Qwen + Full20 | 445375.8 | 421071.9 | 0.0 | 24303.9 | 9574.9 | 1254.3 | 90.2 | 1648.2 | 1580.6 | 35.0 | 35.0 |
| Frozen v4.2 + Full20 | 39837.3 | 13914.8 | 0.0 | 25922.6 | 12843.6 | 667.6 | 10.6 | 1072.1 | 1072.1 | 40.0 | 40.0 |
| 4A Fork + Full20 | 16286.8 | 5429.1 | 0.0 | 10857.7 | 3896.2 | 307.2 | 4.6 | 552.0 | 552.0 | 30.3 | 29.5 |
| 4B Fork + Draft | 16286.8 | 5429.1 | 0.0 | 10857.7 | 3896.2 | 307.2 | 4.6 | 528.4 | 528.4 | 25.3 | 25.3 |
- CVM turns mean 34.3, code-edit 7.0, non-edit 27.3. Source edit is successful write/replace of case source, not result.json. Provider receipts include failed calls; cached/reasoning are subsets. Wall decomposition is per-case union / conservative active wall, not double-summed parallel waits. These are recorded resident service sums, not same-time latency experiments.

## 6. Combined 24-task descriptive summary: Dev-12 + Holdout-12
This pooled table is not an independent test; the Holdout table above is the generalization evidence.
| Arm | Delivered | All-24 score | Valid mean (n) | Strict | Appearance | Naturalness | Coding tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 24/24 | 0.408 | 0.408 (24) | 9/24 | 0.943 | 3.792 | 0 |
| CVM-Qwen + Full20 | 20/24 | 0.538 | 0.645 (20) | 14/24 | 0.416 | 1.450 | 467253 |
| Frozen v4.2 + Full20 | 24/24 | 0.691 | 0.691 (24) | 20/24 | 0.625 | 2.208 | 36571 |
- Pooled known token compression 12.78x. Frozen Dev P15 summary SHA256 3a4bfbba2e11690b4fdbdb2612e0e6b2a9ada0a2178abb34f679e14ddf292845.

## 7. Out-of-sample online routing audit / Pareto
| Group | Gate valid | Direct / escalate | TP/TN/FP/FN | Acc | F1 | FPR | FNR | Spearman |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Holdout12 | 12/12 | 7/5 | 5/4/2/1 | 0.750 | 0.769 | 0.333 | 0.167 | 0.506 |
| Spatial | 4/4 | 3/1 | 3/1/0/0 | 1.000 | 1.000 | 0.000 | 0.000 | 0.775 |
| Motion | 4/4 | 2/2 | 0/1/2/1 | 0.250 | 0.000 | 0.667 | 1.000 | -0.577 |
| Count | 4/4 | 2/2 | 2/2/0/0 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
- On actual escalations with both outputs (n=5), Draft minus Full20 objective delta 0.109, CI [-0.09106806021984493, 0.4125]. All logical arms reuse existing video and evaluator receipts exactly; gate costs are billed separately. No reference or route choice changed after ground truth.

## 8. Additional detector-identity sensitivity (not the primary metric)
| Arm | All12 after cross-label count suppression, as sensitivity |
|---|---:|
| Pure H3 | 0.521 |
| CVM-Qwen + Full20 | 0.451 |
| Frozen v4.2 + Full20 | 0.669 |
| 4A Fork + Full20 | 0.596 |
| 4B Fork + Draft | 0.641 |
All four count tasks and every arm: CPU-only confidence greedy suppression across labels at IoU>=0.5 on the same archived boxes. This is diagnostic, not calibrated ground truth; frozen objective is untouched.

## 9. Per-task actual evidence
### tc_spatial_0175 (Spatial)
- Original prompt: A tractor plowing on the right of a farmhouse
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=0.996, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "tractor detected in 16/16 frames; farmhouse in 16/16. The required relation (tractor right farmhouse) is visually detected in only 16/16 frames.", "detected_frames": {"tractor": 16, "farmhouse": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a green tractor with a red plow attachment moving from right to left across a field, actively turning over the soil. A white farmhouse with red shutters is consistently positioned on the left side of the frame, placing the tractor to its right. The camera tracks the tractor's movement smoothly, and the visual elements remain stable and natural throughout the sequence, fully satisfying the prompt.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=1.000, strict=True, app=0.125, nat=0.000. Objective evidence: {"failure_diff": "tractor detected in 16/16 frames; farmhouse in 16/16. The required relation (tractor right farmhouse) is visually detected in only 16/16 frames.", "detected_frames": {"tractor": 16, "farmhouse": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a red tractor with a plow attachment moving from left to right across a green field, leaving a brown furrow behind. A farmhouse with a red roof is consistently positioned on the left side of the frame, placing the tractor to its right. The action of plowing is continuous and the spatial relationship between the tractor and the farmhouse is maintained throughout the sequence, fully satisfying the prompt.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.998, strict=True, app=0.188, nat=0.000. Objective evidence: {"failure_diff": "tractor detected in 16/16 frames; farmhouse in 16/16. The required relation (tractor right farmhouse) is visually detected in only 16/16 frames.", "detected_frames": {"tractor": 16, "farmhouse": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a green tractor with a plow attachment on the right side of a white farmhouse with a red roof. The tractor moves from right to left across the frame, consistent with the prompt. The scene is a simple 3D render with a plain background, which is visually coherent but lacks environmental detail. The action of plowing is implied by the attachment and movement, though no soil or field is visible.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.996, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "tractor detected in 16/16 frames; farmhouse in 16/16. The required relation (tractor right farmhouse) is visually detected in only 16/16 frames.", "detected_frames": {"tractor": 16, "farmhouse": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a green tractor with a red plow attachment moving from right to left across a field, actively turning over the soil. A white farmhouse with red shutters is consistently positioned on the left side of the frame, placing the tractor to its right. The camera tracks the tractor's movement smoothly, and the visual elements remain stable and natural throughout the sequence, fully satisfying the prompt.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.996, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "tractor detected in 16/16 frames; farmhouse in 16/16. The required relation (tractor right farmhouse) is visually detected in only 16/16 frames.", "detected_frames": {"tractor": 16, "farmhouse": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a green tractor with a red plow attachment moving from right to left across a field, actively turning over the soil. A white farmhouse with red shutters is consistently positioned on the left side of the frame, placing the tractor to its right. The camera tracks the tractor's movement smoothly, and the visual elements remain stable and natural throughout the sequence, fully satisfying the prompt.; coding failure=None.
### tc_spatial_0186 (Spatial)
- Original prompt: A penguin waddling on the right of a box.
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=0.902, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "penguin detected in 16/16 frames; box in 16/16. The required relation (penguin right box) is visually detected in only 16/16 frames.", "detected_frames": {"penguin": 16, "box": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a single penguin positioned to the right of a cardboard box on a snowy surface. The penguin performs a continuous waddling motion, moving its feet and body in a characteristic side-to-side gait. The spatial relationship (penguin on the right, box on the left) is maintained throughout the sequence. The subject, action, and layout fully satisfy the prompt.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=1.000, strict=True, app=0.375, nat=1.000. Objective evidence: {"failure_diff": "penguin detected in 16/16 frames; box in 16/16. The required relation (penguin right box) is visually detected in only 16/16 frames.", "detected_frames": {"penguin": 16, "box": 16}, "strict_frame_fraction": 1.0}; blind: The video shows a single penguin positioned to the right of a brown box throughout the sequence, satisfying the core spatial and subject requirements. The penguin performs a waddling motion, indicated by the rhythmic shifting of its body and feet, which aligns with the requested action. The visual style is consistent, though the background is a simple, flat color, and the penguin's movement is somewhat mechanical rather than fluid.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=1.000, strict=True, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "penguin detected in 16/16 frames; box in 16/16. The required relation (penguin right box) is visually detected in only 16/16 frames.", "detected_frames": {"penguin": 16, "box": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a green penguin model positioned to the right of a red box on a white floor. The penguin performs a continuous waddling motion, moving from left to right across the frame while maintaining its position relative to the box. The camera remains static, and the lighting and object identities are stable throughout the sequence, fully satisfying the prompt's requirements.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.902, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "penguin detected in 16/16 frames; box in 16/16. The required relation (penguin right box) is visually detected in only 16/16 frames.", "detected_frames": {"penguin": 16, "box": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a single penguin positioned to the right of a cardboard box on a snowy surface. The penguin performs a continuous waddling motion, moving its feet and body in a characteristic side-to-side gait. The spatial relationship (penguin on the right, box on the left) is maintained throughout the sequence. The subject, action, and layout fully satisfy the prompt.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.902, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "penguin detected in 16/16 frames; box in 16/16. The required relation (penguin right box) is visually detected in only 16/16 frames.", "detected_frames": {"penguin": 16, "box": 16}, "strict_frame_fraction": 1.0}; blind: The video clearly shows a single penguin positioned to the right of a cardboard box on a snowy surface. The penguin performs a continuous waddling motion, moving its feet and body in a characteristic side-to-side gait. The spatial relationship (penguin on the right, box on the left) is maintained throughout the sequence. The subject, action, and layout fully satisfy the prompt.; coding failure=None.
### tc_spatial_0011 (Spatial)
- Original prompt: A gorilla sitting on the left side of a vending machine in a forest
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=0.921, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "gorilla detected in 16/16 frames; vending machine in 16/16. The required relation (gorilla left vending machine) is visually detected in only 16/16 frames.", "detected_frames": {"gorilla": 16, "vending machine": 16}, "strict_frame_fraction": 1.0}; blind: The video consistently shows a single gorilla sitting on the left side of a blue 'Care' vending machine in a forest setting. The spatial relationship (gorilla left, machine right) is maintained throughout. The gorilla exhibits subtle, natural movements (head turns, arm shifts) consistent with a sitting posture. The visual quality is stable with no flickering or morphing artifacts.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=1.000, strict=True, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "gorilla detected in 16/16 frames; vending machine in 16/16. The required relation (gorilla left vending machine) is visually detected in only 16/16 frames.", "detected_frames": {"gorilla": 16, "vending machine": 16}, "strict_frame_fraction": 1.0}; blind: The video consistently shows a single gorilla sitting on the left side of a vending machine within a forest setting. The spatial arrangement (gorilla left, machine right) is maintained throughout. The gorilla remains in a seated posture, and the vending machine's contents appear around the 2.3s mark, which is a minor temporal detail but does not contradict the core prompt. All elements are stable and coherent.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.997, strict=True, app=0.688, nat=2.000. Objective evidence: {"failure_diff": "gorilla detected in 16/16 frames; vending machine in 16/16. The required relation (gorilla left vending machine) is visually detected in only 16/16 frames.", "detected_frames": {"gorilla": 16, "vending machine": 16}, "strict_frame_fraction": 1.0}; blind: Visible frames consistently show a single gorilla seated on the left side of a green vending machine within a forest setting. The spatial relationship (gorilla left, machine right) and subject identity remain stable across the sequence, with only minor camera/angle shifts. No essential prompt element is absent, reversed, or contradicted.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.921, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "gorilla detected in 16/16 frames; vending machine in 16/16. The required relation (gorilla left vending machine) is visually detected in only 16/16 frames.", "detected_frames": {"gorilla": 16, "vending machine": 16}, "strict_frame_fraction": 1.0}; blind: The video consistently shows a single gorilla sitting on the left side of a blue 'Care' vending machine in a forest setting. The spatial relationship (gorilla left, machine right) is maintained throughout. The gorilla exhibits subtle, natural movements (head turns, arm shifts) consistent with a sitting posture. The visual quality is stable with no flickering or morphing artifacts.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.921, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "gorilla detected in 16/16 frames; vending machine in 16/16. The required relation (gorilla left vending machine) is visually detected in only 16/16 frames.", "detected_frames": {"gorilla": 16, "vending machine": 16}, "strict_frame_fraction": 1.0}; blind: The video consistently shows a single gorilla sitting on the left side of a blue 'Care' vending machine in a forest setting. The spatial relationship (gorilla left, machine right) is maintained throughout. The gorilla exhibits subtle, natural movements (head turns, arm shifts) consistent with a sitting posture. The visual quality is stable with no flickering or morphing artifacts.; coding failure=None.
### tc_spatial_0088 (Spatial)
- Original prompt: A girl walking on the left of an elephant
- Gate: PASS; fail-closed PASS=False; visible defect=The girl is positioned on the right side of the elephant in the frame, whereas the prompt explicitly requires her to be on the left.; gate score=2.
- Pure H3: delivery=PASS; task=0.400, strict=False, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "girl detected in 16/16 frames; elephant in 16/16. The required relation (girl left elephant) is visually detected in only 0/16 frames.", "detected_frames": {"girl": 16, "elephant": 16}, "strict_frame_fraction": 0.0}; blind: The video consistently shows a girl in a pink dress walking alongside a large elephant. The girl is positioned to the left of the elephant from the viewer's perspective throughout the entire clip, matching the prompt. The subjects, their attributes, and the spatial relationship are stable and clearly visible in all frames. The walking action is smooth and continuous.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.992, strict=True, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "girl detected in 16/16 frames; elephant in 16/16. The required relation (girl left elephant) is visually detected in only 16/16 frames.", "detected_frames": {"girl": 16, "elephant": 16}, "strict_frame_fraction": 1.0}; blind: The video consistently shows a girl in a pink dress walking on the left side of a large grey elephant. The spatial relationship (girl on the left, elephant on the right) is maintained throughout the sequence. The walking animation for both characters is smooth and synchronized, and the background scrolls appropriately to indicate forward motion. All elements requested in the prompt are present and correctly depicted.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=1.000, strict=True, app=0.562, nat=2.000. Objective evidence: {"failure_diff": "girl detected in 16/16 frames; elephant in 16/16. The required relation (girl left elephant) is visually detected in only 16/16 frames.", "detected_frames": {"girl": 16, "elephant": 16}, "strict_frame_fraction": 1.0}; blind: The video shows a girl standing and facing a red elephant, not walking. The girl is positioned to the left of the red elephant, but the prompt's core action of 'walking' is absent. The girl remains largely stationary throughout the frames, with only minor shifts in posture, contradicting the requested action.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=1.000, strict=True, app=0.562, nat=2.000. Objective evidence: {"failure_diff": "girl detected in 16/16 frames; elephant in 16/16. The required relation (girl left elephant) is visually detected in only 16/16 frames.", "detected_frames": {"girl": 16, "elephant": 16}, "strict_frame_fraction": 1.0}; blind: The video shows a girl standing and facing a red elephant, not walking. The girl is positioned to the left of the red elephant, but the prompt's core action of 'walking' is absent. The girl remains largely stationary throughout the frames, with only minor shifts in posture, contradicting the requested action.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=1.000, strict=True, app=0.562, nat=2.000. Objective evidence: {"failure_diff": "girl detected in 16/16 frames; elephant in 16/16. The required relation (girl left elephant) is visually detected in only 16/16 frames.", "detected_frames": {"girl": 16, "elephant": 16}, "strict_frame_fraction": 1.0}; blind: The video shows a girl standing on the left of a red creature, with an elephant's legs and tusks visible on the far right. The girl is not walking on the left of the elephant; she is stationary and positioned to the left of a different animal. The core action and spatial relationship described in the prompt are not present.; coding failure=None.
### tc_motion_0067 (Motion)
- Original prompt: An egg rolling from the left to right on the table
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=0.000, strict=False, app=0.938, nat=4.000. Objective evidence: {"failure_diff": "egg: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "egg", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {}}], "direction_correct_fraction": 0.0}; blind: Visible frames show a single brown egg entering from the left (frame 16) and moving steadily to the right across a wooden table, exiting by frame 123. The subject, count, setting, and left-to-right motion fully match the prompt with consistent identity and stable lighting.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.000, strict=False, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "egg: requested right; background-corrected signed displacement -0.2% of frame axis (positive means correct), below 3% or reversed.", "background_tracks": {"sampled": 384, "visible": 30, "delta": [2.87420654296875, 0.08997344970703125]}, "objects": [{"object": "egg", "required_direction": "right", "tracking_valid": true, "net_xy_px": [-2.055248260498047, 0.19049835205078125], "signed_fraction": -0.0024009909585257557, "strict_correct": false, "score": 0.0, "tracks": {"sampled": 128, "visible": 12, "delta": [0.8189582824707031, 0.2804718017578125]}}], "direction_correct_fraction": 0.0}; blind: The video clearly shows a single egg starting on the left side of a brown table and rolling steadily to the right, eventually exiting the frame. The subject, setting, and motion direction perfectly match the prompt. The animation is smooth, the object identity is consistent, and the camera remains static, providing a clear view of the action.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.677, strict=True, app=0.875, nat=3.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 297, "delta": [0.027374267578125, 0.197479248046875]}, "objects": [{"object": "egg", "required_direction": "right", "tracking_valid": true, "net_xy_px": [579.3610534667969, -0.5008773803710938], "signed_fraction": 0.6768236605920525, "strict_correct": true, "score": 0.6768236605920525, "tracks": {"sampled": 128, "visible": 128, "delta": [579.388427734375, -0.30339813232421875]}}], "direction_correct_fraction": 1.0}; blind: The video clearly shows a single red egg starting on the left side of a green surface on a table and rolling continuously to the right, ending near the right edge. The subject, count, color, and setting match the prompt. The spatial composition is stable, the egg's identity is consistent, and the motion is smooth and temporally coherent with no visible artifacts or reversals.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.000, strict=False, app=0.938, nat=4.000. Objective evidence: {"failure_diff": "egg: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "egg", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {}}], "direction_correct_fraction": 0.0}; blind: Visible frames show a single brown egg entering from the left (frame 16) and moving steadily to the right across a wooden table, exiting by frame 123. The subject, count, setting, and left-to-right motion fully match the prompt with consistent identity and stable lighting.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.000, strict=False, app=0.938, nat=4.000. Objective evidence: {"failure_diff": "egg: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "egg", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {}}], "direction_correct_fraction": 0.0}; blind: Visible frames show a single brown egg entering from the left (frame 16) and moving steadily to the right across a wooden table, exiting by frame 123. The subject, count, setting, and left-to-right motion fully match the prompt with consistent identity and stable lighting.; coding failure=None.
### tc_motion_0115 (Motion)
- Original prompt: A tractor moves left across the field, its large tires leaving deep defined tracks in the soil.
- Gate: PASS; fail-closed PASS=False; visible defect=The tractor is facing right and moving right across the field, which contradicts the prompt requirement that it moves left.; gate score=2.
- Pure H3: delivery=PASS; task=0.000, strict=False, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "tractor: requested left; background-corrected signed displacement -6.3% of frame axis (positive means correct), below 3% or reversed.", "background_tracks": {"sampled": 384, "visible": 178, "delta": [0.1262969970703125, -0.37959372997283936]}, "objects": [{"object": "tractor", "required_direction": "left", "tracking_valid": true, "net_xy_px": [53.56092834472656, 13.905442118644714], "signed_fraction": -0.0625711779728114, "strict_correct": false, "score": 0.0, "tracks": {"sampled": 128, "visible": 125, "delta": [53.687225341796875, 13.525848388671875]}}], "direction_correct_fraction": 0.0}; blind: The video shows a tractor that is completely stationary. The prompt explicitly requires the tractor to 'move left across the field' and 'leave deep defined tracks'. In the provided frames, the tractor's position relative to the background and the soil does not change, and no new tracks are formed. The core action of the prompt is absent.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.322, strict=True, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 44, "delta": [-41.37049102783203, -31.03790283203125]}, "objects": [{"object": "tractor", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-275.5454330444336, -14.920501708984375], "signed_fraction": 0.3218988703790112, "strict_correct": true, "score": 0.3218988703790112, "tracks": {"sampled": 128, "visible": 123, "delta": [-316.9159240722656, -45.958404541015625]}}], "direction_correct_fraction": 1.0}; blind: The video shows a green tractor moving from the right side of the frame to the left across a brown field. The large rear tires are clearly visible and leave deep, defined tracks in the soil behind it. The camera tracks the movement smoothly, and the visual style is consistent throughout the sequence. All elements of the prompt are fully satisfied.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.053, strict=True, app=0.750, nat=3.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 153, "delta": [29.165206909179688, -2.2257080078125]}, "objects": [{"object": "tractor", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-45.10935974121094, -11.648406982421875], "signed_fraction": 0.052697850164966045, "strict_correct": true, "score": 0.052697850164966045, "tracks": {"sampled": 128, "visible": 109, "delta": [-15.94415283203125, -13.874114990234375]}}], "direction_correct_fraction": 1.0}; blind: A green tractor is present and moves across a field, but it travels to the right (background trees shift left), directly contradicting the prompt's 'moves left.' The soil is brown with tire tracks, but a large red surface appears and expands, which is not described in the prompt. The tractor's identity and the camera tracking are stable, but the core directional requirement is reversed.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.053, strict=True, app=0.750, nat=3.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 153, "delta": [29.165206909179688, -2.2257080078125]}, "objects": [{"object": "tractor", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-45.10935974121094, -11.648406982421875], "signed_fraction": 0.052697850164966045, "strict_correct": true, "score": 0.052697850164966045, "tracks": {"sampled": 128, "visible": 109, "delta": [-15.94415283203125, -13.874114990234375]}}], "direction_correct_fraction": 1.0}; blind: A green tractor is present and moves across a field, but it travels to the right (background trees shift left), directly contradicting the prompt's 'moves left.' The soil is brown with tire tracks, but a large red surface appears and expands, which is not described in the prompt. The tractor's identity and the camera tracking are stable, but the core directional requirement is reversed.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.072, strict=True, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 137, "delta": [45.51715087890625, -2.98944091796875]}, "objects": [{"object": "tractor", "required_direction": "left", "tracking_valid": true, "net_xy_px": [-61.5845947265625, -14.887786865234375], "signed_fraction": 0.07194462000766647, "strict_correct": true, "score": 0.07194462000766647, "tracks": {"sampled": 128, "visible": 115, "delta": [-16.06744384765625, -17.877227783203125]}}], "direction_correct_fraction": 1.0}; blind: A green tractor is present and its large tires leave deep, defined tracks, but it moves rightward across the field (background trees/road shift leftward and the red-soil region is entered from the left), directly contradicting the explicit 'moves left' requirement. The tractor's identity and the track detail are consistent, but the direction of travel is reversed.; coding failure=None.
### tc_motion_0085 (Motion)
- Original prompt: A toy car drives from left to right, passing miniature buildings and trees
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=0.000, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "toy car: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "toy car", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {"sampled": 128, "visible": 0, "delta": null}}], "direction_correct_fraction": 0.0}; blind: The video clearly shows a blue toy car moving from the left side of the frame to the right, passing a continuous sequence of miniature buildings (blue house, red 'Ristorante', yellow house) and trees. The camera pans smoothly to follow the car, maintaining a consistent perspective and lighting throughout the clip. All elements requested in the prompt are present and correctly depicted.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.000, strict=False, app=0.562, nat=2.000. Objective evidence: {"failure_diff": "toy car: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 240, "delta": [-79.64260864257812, -2.670440673828125]}, "objects": [{"object": "toy car", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {}}], "direction_correct_fraction": 0.0}; blind: The video clearly shows a red toy car entering from the left side of the screen and driving steadily to the right, passing a consistent row of miniature buildings and trees. The spatial layout remains stable, the car's identity is persistent, and the motion is smooth and continuous, fully satisfying all aspects of the prompt.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.646, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 204, "delta": [0.12213134765625, 0.1087493896484375]}, "objects": [{"object": "toy car", "required_direction": "right", "tracking_valid": true, "net_xy_px": [553.1893920898438, 0.2126007080078125], "signed_fraction": 0.6462492898245839, "strict_correct": true, "score": 0.6462492898245839, "tracks": {"sampled": 128, "visible": 106, "delta": [553.3115234375, 0.32135009765625]}}], "direction_correct_fraction": 1.0}; blind: Visible frames show a single red toy car starting at the far left and moving steadily rightward, passing a gray building, a green tree, a brown building, and a blue tree in that order. The scene composition, object identities, and camera framing remain stable and consistent across all frames, fully satisfying the prompt.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.000, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "toy car: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "toy car", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {"sampled": 128, "visible": 0, "delta": null}}], "direction_correct_fraction": 0.0}; blind: The video clearly shows a blue toy car moving from the left side of the frame to the right, passing a continuous sequence of miniature buildings (blue house, red 'Ristorante', yellow house) and trees. The camera pans smoothly to follow the car, maintaining a consistent perspective and lighting throughout the clip. All elements requested in the prompt are present and correctly depicted.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.000, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "toy car: insufficient visible foreground/background tracks for the requested right motion.", "background_tracks": {"sampled": 384, "visible": 0, "delta": null}, "objects": [{"object": "toy car", "required_direction": "right", "tracking_valid": false, "net_xy_px": null, "signed_fraction": 0.0, "strict_correct": false, "score": 0.0, "tracks": {"sampled": 128, "visible": 0, "delta": null}}], "direction_correct_fraction": 0.0}; blind: The video clearly shows a blue toy car moving from the left side of the frame to the right, passing a continuous sequence of miniature buildings (blue house, red 'Ristorante', yellow house) and trees. The camera pans smoothly to follow the car, maintaining a consistent perspective and lighting throughout the clip. All elements requested in the prompt are present and correctly depicted.; coding failure=None.
### tc_motion_0173 (Motion)
- Original prompt: A balloon descends downward from the mid-air, leaving it to rest on the sandy beach.
- Gate: PASS; fail-closed PASS=False; visible defect=The balloon does not rest on the sandy beach; it remains suspended in the air above the sand in the final frames.; gate score=2.
- Pure H3: delivery=PASS; task=0.532, strict=True, app=0.688, nat=3.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 157, "delta": [2.55938720703125, -240.97091674804688]}, "objects": [{"object": "balloon", "required_direction": "down", "tracking_valid": true, "net_xy_px": [5.0616302490234375, 255.54497528076172], "signed_fraction": 0.5323853651682536, "strict_correct": true, "score": 0.5323853651682536, "tracks": {"sampled": 128, "visible": 126, "delta": [7.6210174560546875, 14.574058532714844]}}], "direction_correct_fraction": 1.0}; blind: A green balloon is present and the camera reveals a sandy beach, but the balloon never descends to rest on the sand. Across all frames (0.0s to 5.125s) the balloon remains suspended in the air above the beach, with its string trailing down but the balloon itself not making contact with the ground. The core action of 'descending to rest on the sandy beach' is not completed.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.318, strict=True, app=0.562, nat=2.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 97, "delta": [0.33270263671875, -52.697357177734375]}, "objects": [{"object": "balloon", "required_direction": "down", "tracking_valid": true, "net_xy_px": [-26.011199951171875, 152.45303344726562], "signed_fraction": 0.31761048634847006, "strict_correct": true, "score": 0.31761048634847006, "tracks": {"sampled": 128, "visible": 127, "delta": [-25.678497314453125, 99.75567626953125]}}], "direction_correct_fraction": 1.0}; blind: The video shows a single red balloon starting in the mid-air over a sandy beach and descending vertically until it rests on the sand. The subject, setting, and action (descending to rest) match the prompt exactly. The motion is smooth, the identity of the balloon is consistent, and the final resting state is clearly achieved.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.311, strict=True, app=0.250, nat=1.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 367, "delta": [0.08884429931640625, 0.00421142578125]}, "objects": [{"object": "balloon", "required_direction": "down", "tracking_valid": true, "net_xy_px": [0.30022430419921875, 149.29588317871094], "signed_fraction": 0.31103308995564777, "strict_correct": true, "score": 0.31103308995564777, "tracks": {"sampled": 128, "visible": 127, "delta": [0.389068603515625, 149.3000946044922]}}], "direction_correct_fraction": 1.0}; blind: A red balloon is present and it does descend from mid-air toward the ground, but the setting is a flat white/gray surface with a green patch, not a sandy beach, and the balloon does not clearly come to rest on the surface within the provided frames. The descent motion and balloon identity are consistent, but the 'sandy beach' and 'rest' requirements are not met.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.311, strict=True, app=0.250, nat=1.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 367, "delta": [0.08884429931640625, 0.00421142578125]}, "objects": [{"object": "balloon", "required_direction": "down", "tracking_valid": true, "net_xy_px": [0.30022430419921875, 149.29588317871094], "signed_fraction": 0.31103308995564777, "strict_correct": true, "score": 0.31103308995564777, "tracks": {"sampled": 128, "visible": 127, "delta": [0.389068603515625, 149.3000946044922]}}], "direction_correct_fraction": 1.0}; blind: A red balloon is present and it does descend from mid-air toward the ground, but the setting is a flat white/gray surface with a green patch, not a sandy beach, and the balloon does not clearly come to rest on the surface within the provided frames. The descent motion and balloon identity are consistent, but the 'sandy beach' and 'rest' requirements are not met.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.305, strict=True, app=0.250, nat=1.000. Objective evidence: {"failure_diff": "", "background_tracks": {"sampled": 384, "visible": 341, "delta": [0.213134765625, -0.03907203674316406]}, "objects": [{"object": "balloon", "required_direction": "down", "tracking_valid": true, "net_xy_px": [0.5443878173828125, 146.4940891265869], "signed_fraction": 0.30519601901372273, "strict_correct": true, "score": 0.30519601901372273, "tracks": {"sampled": 128, "visible": 128, "delta": [0.7575225830078125, 146.45501708984375]}}], "direction_correct_fraction": 1.0}; blind: The video shows a red balloon descending and resting on a flat, light-gray surface with a green patch, not a sandy beach. The descent and resting action are present and temporally coherent, but the essential setting (sandy beach) is absent/contradicted.; coding failure=None.
### tc_count_0033 (Count)
- Original prompt: Two motorcycles glide down the highway.
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly two motorcycles (one blue/black, one red) with riders moving forward along a multi-lane highway. The two subjects maintain consistent identity, relative positions, and scale across all frames, and the camera tracks them smoothly with no temporal glitches or contradictions to the prompt.; coding failure=None.
- CVM-Qwen + Full20: delivery=SKIP; task=NA, strict=None, app=NA, nat=NA. Objective evidence: {}; blind: None; coding failure={'type': 'AssertionError', 'message': '60-turn bounded run did not deliver a valid candidate', 'traceback': 'Traceback (most recent call last):\n  File "experiments/20261207-p16-unseen-holdout-beat-cvm/cvm_p9/cvm_coding.py", line 196, in run\n    assert s.finished,"60-turn bounded run did not deliver a valid candidate"\nAssertionError: 60-turn bounded run did not deliver a valid candidate\n'}.
- Frozen v4.2 + Full20: delivery=PASS; task=0.812, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 0.8125}; blind: Visible evidence shows exactly two motorcycles on a multi-lane highway, both moving forward in the same direction. The lead rider (black bike, yellow/white helmet) and the following rider (white bike, blue/white helmet) maintain consistent identity and relative positions across all frames. The camera tracks them smoothly, and the background (trees, guardrail, sky) flows consistently, indicating stable temporal coherence. No essential prompt requirement is absent, reversed, or contradicted.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly two motorcycles (one blue/black, one red) with riders moving forward along a multi-lane highway. The two subjects maintain consistent identity, relative positions, and scale across all frames, and the camera tracks them smoothly with no temporal glitches or contradictions to the prompt.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly two motorcycles (one blue/black, one red) with riders moving forward along a multi-lane highway. The two subjects maintain consistent identity, relative positions, and scale across all frames, and the camera tracks them smoothly with no temporal glitches or contradictions to the prompt.; coding failure=None.
### tc_count_0162 (Count)
- Original prompt: One cat lounges in the garden, and two birds swoop overhead.
- Gate: PASS; fail-closed PASS=False; visible defect=The flying entities are clearly mechanical drones with propellers, not birds.; gate score=2.
- Pure H3: delivery=PASS; task=0.562, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "cat: asked 1, detector median 1, exact in 8/16 frames; bird: asked 2, detector median 2, exact in 10/16 frames", "strict_frame_fraction": 0.25}; blind: The video fully satisfies the prompt. It begins with a single orange cat lounging in a lush garden (Frames 0-32). Subsequently, the camera pans up to the sky, where two birds are clearly visible swooping overhead (Frames 41-90). The subjects, counts, and actions match the request perfectly with high visual quality and temporal stability.; coding failure=None.
- CVM-Qwen + Full20: delivery=PASS; task=0.594, strict=False, app=0.312, nat=1.000. Objective evidence: {"failure_diff": "cat: asked 1, detector median 1, exact in 10/16 frames; bird: asked 2, detector median 2, exact in 9/16 frames", "strict_frame_fraction": 0.1875}; blind: The video clearly shows one cat lounging in a garden setting and two birds flying overhead. The subjects, counts, and actions match the prompt exactly. The layout is consistent, and the animation is smooth and coherent.; coding failure=None.
- Frozen v4.2 + Full20: delivery=PASS; task=0.656, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "bird: asked 2, detector median 0, exact in 5/16 frames", "strict_frame_fraction": 0.3125}; blind: Visible evidence shows exactly one black cat lounging on the grass in a garden setting throughout the sequence. Two distinct birds (one green, one red) enter the frame from the top and swoop overhead in a clear, continuous motion. The spatial composition remains stable, and the subjects maintain consistent identity and natural appearance across all frames.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.656, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "bird: asked 2, detector median 0, exact in 5/16 frames", "strict_frame_fraction": 0.3125}; blind: Visible evidence shows exactly one black cat lounging on the grass in a garden setting throughout the sequence. Two distinct birds (one green, one red) enter the frame from the top and swoop overhead in a clear, continuous motion. The spatial composition remains stable, and the subjects maintain consistent identity and natural appearance across all frames.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=0.500, strict=False, app=0.625, nat=2.000. Objective evidence: {"failure_diff": "bird: asked 2, detector median 0, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind: One cat is present and lounging in a garden, but the two birds appear as unnatural, flat green and red shapes that do not convincingly 'swoop overhead'; their motion is erratic and they do not read as real birds, so the essential bird action is unverified/contradicted.; coding failure=None.
### tc_count_0070 (Count)
- Original prompt: Three pandas munch bamboo in the garden.
- Gate: PASS; fail-closed PASS=True; visible defect=; gate score=4.
- Pure H3: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly three pandas in a garden setting, each holding and chewing bamboo across all frames. Their positions (left, center, right) remain consistent, and the chewing motion is continuous and natural. No essential prompt element is missing or contradicted.; coding failure=None.
- CVM-Qwen + Full20: delivery=SKIP; task=NA, strict=None, app=NA, nat=NA. Objective evidence: {}; blind: None; coding failure={'type': 'AssertionError', 'message': '60-turn bounded run did not deliver a valid candidate', 'traceback': 'Traceback (most recent call last):\n  File "experiments/20261207-p16-unseen-holdout-beat-cvm/cvm_p9/cvm_coding.py", line 196, in run\n    assert s.finished,"60-turn bounded run did not deliver a valid candidate"\nAssertionError: 60-turn bounded run did not deliver a valid candidate\n'}.
- Frozen v4.2 + Full20: delivery=PASS; task=0.562, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "panda: asked 3, detector median 3, exact in 9/16 frames", "strict_frame_fraction": 0.5625}; blind: The prompt requires three pandas, but the video only ever shows two pandas (e.g., frames at 3.042s, 3.417s, 4.083s, 4.750s, 5.125s). The 'munching bamboo' action is present and the garden setting is consistent, but the explicit count of three subjects is unmet, constituting a critical mismatch.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly three pandas in a garden setting, each holding and chewing bamboo across all frames. Their positions (left, center, right) remain consistent, and the chewing motion is continuous and natural. No essential prompt element is missing or contradicted.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: Visible evidence shows exactly three pandas in a garden setting, each holding and chewing bamboo across all frames. Their positions (left, center, right) remain consistent, and the chewing motion is continuous and natural. No essential prompt element is missing or contradicted.; coding failure=None.
### tc_count_0066 (Count)
- Original prompt: Three apples rolling over the grass.
- Gate: PASS; fail-closed PASS=False; visible defect=The prompt explicitly requests 'Three apples', but only a single apple is visible in all provided frames.; gate score=1.
- Pure H3: delivery=PASS; task=0.000, strict=False, app=0.812, nat=3.000. Objective evidence: {"failure_diff": "apple: asked 3, detector median 1, exact in 0/16 frames", "strict_frame_fraction": 0.0}; blind: The prompt explicitly requires 'Three apples', but every provided frame shows only a single apple rolling on the grass. The count is fundamentally wrong. The rolling action and grass setting are present and reasonably coherent, but the core subject count is absent/contradicted.; coding failure=None.
- CVM-Qwen + Full20: delivery=SKIP; task=NA, strict=None, app=NA, nat=NA. Objective evidence: {}; blind: None; coding failure={'type': 'AssertionError', 'message': '60-turn bounded run did not deliver a valid candidate', 'traceback': 'Traceback (most recent call last):\n  File "experiments/20261207-p16-unseen-holdout-beat-cvm/cvm_p9/cvm_coding.py", line 196, in run\n    assert s.finished,"60-turn bounded run did not deliver a valid candidate"\nAssertionError: 60-turn bounded run did not deliver a valid candidate\n'}.
- Frozen v4.2 + Full20: delivery=PASS; task=0.312, strict=False, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "apple: asked 3, detector median 3.5, exact in 5/16 frames", "strict_frame_fraction": 0.3125}; blind: The video shows more than three apples (two additional apples are visible in the background in early frames), and the apples are largely stationary rather than rolling. The camera moves across the grass, but the requested rolling action is not clearly depicted. Persistent identity of the three foreground apples is maintained, and visual quality is stable, but the core action and count requirements are not fully met.; coding failure=None.
- 4A Fork + Full20: delivery=PASS; task=0.312, strict=False, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "apple: asked 3, detector median 3.5, exact in 5/16 frames", "strict_frame_fraction": 0.3125}; blind: The video shows more than three apples (two additional apples are visible in the background in early frames), and the apples are largely stationary rather than rolling. The camera moves across the grass, but the requested rolling action is not clearly depicted. Persistent identity of the three foreground apples is maintained, and visual quality is stable, but the core action and count requirements are not fully met.; coding failure=None.
- 4B Fork + Draft: delivery=PASS; task=1.000, strict=True, app=1.000, nat=4.000. Objective evidence: {"failure_diff": "", "strict_frame_fraction": 1.0}; blind: The video consistently shows exactly three red apples on a grassy surface. The apples are in continuous motion, rolling and shifting positions across the frames, which aligns perfectly with the prompt. The lighting, shadows, and texture of the grass and apples remain stable and natural throughout the sequence, with no visible artifacts or identity swaps.; coding failure=None.

## 10. Integrity, failures and cleanup
- Input integrity: PASS; all owned processes gone: True; foreign never signaled: True. Permanent exclusions GPU 0/6.

## 11. Actual visual failure diagnosis
# P16 — Grounded visual diagnosis and final evidence audit
Images: the actual CPU proxy sheets and decoded output f0/62/123 sheets, examined before reading final score numbers. The frozen final frames, objective receipts and blind reviews are then connected below; three sampled frames alone cannot prove full dynamics. No coding, renders, routes, sample IDs, or scoring formulas were changed after inspection.

## Interpretation of the generalization result
- Holdout-only all-delivery objective 0.669 vs CVM 0.435, paired delta 0.233, 95% CI [0.050916084804170536, 0.43038221686355227]; common-valid 9 delta 0.124, CI [-0.05336694486620888, 0.3373027723254132]. Delivery advantage is substantial, but common-valid superiority is a positive point estimate with CI crossing zero.
- BAM 12/12 vs CVM 9/12 delivery; strict 9/12 vs 6/12. CVM's failed three numeracy tasks contribute to all-delivery improvement. On common 9, original score W/T/L = 4/1/4; no broad per-sample dominance claim. Appearance common delta +0.250, CI [0.05555555555555555, 0.4166666666666667]. Pure remains strongest unconditional appearance (0.922).
- Category boundary: Spatial BAM 0.999 and CVM 0.998 (ceiling); Motion 0.422 vs 0.160 (clear numerical gain, 4/4 vs 2/4 strict); Count BAM 0.586 vs Pure 0.641, not a blanket count-quality win. CVM Count only 1/4 delivered, so its all-delivery 0.148 is mostly reliability, not paired count quality.
- Independent cross-label count-box sensitivity is archived separately; it does not replace original objective. Calibrated metric has invalid tracking cases; valid denominators must stay visible. Invalid-or-missing-as-zero sensitivity for all12: pure=0.526 (valid 10/12), cvm=0.435 (valid 9/12), bam=0.669 (valid 12/12), route_full=0.596 (valid 10/12), route_draft=0.641 (valid 10/12). This is not the frozen valid-only calibrated mean.

## Provider-cost and timing audit
- CVM: 412 total calls, 250 provider-receipted core-usage calls; exactly 162 HTTP 400 context-admission rejects, no other unknown calls or unreceipted attempts. Every rejection has 65,536 max context vs requested 20,000 output and at least 45,537 input. The frozen loop is retained; rejected calls have no usage and are never imputed as zero. BAM: 117 calls, zero unknown core usage.
- Known provider-reported totals: CVM 5,344,510 vs BAM 478,048; 11.18x ratio. This is a reported-usage ratio only; the stricter complete-all-attempt-usage flag remains false for CVM, not concealed. See provider_usage_admission_audit.json.
- Matched common-9 delivered service: CVM 1648.2s vs BAM 905.5s = 1.82x. Coding active/union wall 1242.3s vs 501.7s = 2.48x. All12 incurred service speedup incl. failed coding: 1.47x. These are actual component-service sums, with waiting for shared cards excluded as scheduling delay, not a controlled simultaneous throughput experiment.
- The exact frozen baseline is intentionally not repaired after context-overflow failures; the three missing deliveries are genuine bounded-loop failures. All historic P1–P15 artifacts and copied source bytes remain untouched.

## Routing and Draft Pareto
- Gate: 5 TP, 4 TN, 2 FP, 1 FN. Accuracy 9/12=0.75, F1 0.769, FPR 0.333, FNR 0.167, Spearman 0.506. Average gate wall 6.65s, reported gate tokens 4414; zero coding on PASS does not mean zero gate cost.
- Two false accepts against objective strict: tc_motion_0067 and tc_motion_0085, both endpoint/track-validity failures while final blind VLM says 1.0. One false reject: tc_motion_0173, prompt rest failure beyond direction-only scorer. This is a real independent Gate-vs-metric gap, not a legitimate reason to change truth after seeing results.
- 4A actual mean NFE 30.333 (nominal 29.500); failed probe paths actually cost 42, not 40. 4B 25.333 = 36.7% fewer than standalone40. 4B original 0.641, 9/12 strict, App 0.833, vs standalone 0.669, 9/12 strict, App 0.688. It improves appearance and cost, trades off slight point objective; not Pareto dominance over every metric.
- Escalated matched n=5 Draft−Full20: objective 0.109, 95% CI [-0.09106806021984493, 0.4125]; App -0.025, CI [-0.1125, 0.0375]; Nat -0.200, CI [-0.6, 0.0]. With every escalation left out in turn, mean task deltas: tc_spatial_0088=0.136, tc_motion_0115=0.131, tc_motion_0173=0.138, tc_count_0162=0.175, tc_count_0066=-0.036. Apple correction strongly drives the apparent Draft win; do not claim universally better drafts.

## All 12 prompt-specific observations (no task-specific fixes)

### tc_spatial_0175 — A tractor plowing on the right of a farmhouse
- Proxy CVM: Recognizable farmhouse, tractor, field and progressively plowed rows; at f123 farmhouse edge is partly cropped.
- Proxy frozen v4.2: Two clearly separated actors on neutral floor; tractor moves from far right towards the farmhouse. House is a grey box/conical red roof; no field furrows visible in these frames. At f123 tractor approaches/visually overlaps right edge of house.
- Real frames, Pure: Photoreal tractor plowing to the right of farmhouse, clear throughout sampled frames.
- Real frames, CVM: Coherent CG house left and tractor right, emerging brown plowed strip; house partly cropped.
- Real frames, BAM: Recognizable farmhouse and tractor, but very sparse grey studio background and small vehicle; right-side relation survives, field richness and plowing detail much weaker.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.996 / 1.000 / 0.998 / 0.996 / 0.996. Both coded arms get the right relation in 16/16 scored frames. BAM 0.998 vs CVM 1.000 is effectively a ceiling tie in practice, but frozen Appearance drops to 0.188 vs Pure 1.000. Prompt requires plowing, not only a right-side tractor; the neutral floor suppresses field/furrow semantics. Direct route correctly retains Pure.

### tc_spatial_0186 — A penguin waddling on the right of a box.
- Proxy CVM: Distinct box left, recognizable black/white penguin right, changing gait.
- Proxy frozen v4.2: Red box left; a very thin green humanoid-like figure moving right rather than a visually recognizable penguin. Separation clear, but identity and size vulnerable.
- Real frames, Pure: Photoreal penguin right of box on snow, waddle visible.
- Real frames, CVM: Recognizable large penguin right of box in simplified outdoor scene.
- Real frames, BAM: Very small green upright bird-like animal on grey floor, red cube left; requested black/white penguin identity and scale poorly conveyed, though right-side relation persists.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.902 / 1.000 / 1.000 / 0.902 / 0.902. Both coded arms get 1.000 and 16/16 detections, despite BAM's extremely simplified green penguin. The objective checks detector identity and spatial relation, not species-faithful color/silhouette. BAM Appearance 0.312 vs CVM 0.375 vs Pure 1.000 contradicts any claim that minimal geometry guarantees realism. Route correctly avoids unnecessary coding.

### tc_spatial_0011 — A gorilla sitting on the left side of a vending machine in a forest
- Proxy CVM: Forest, dark rounded seated gorilla left, detailed vending machine right; clear side-by-side layout.
- Proxy frozen v4.2: Grey geometric part assembly left, red vending machine right, no forest environment; gorilla head/limbs look detached/block-like and overlap machine edge in projection. Layout right/left is visible but semantics weak.
- Real frames, Pure: Gorilla left of vending machine in a forest, touches machine; sitting posture mostly readable.
- Real frames, CVM: Stylized CG forest, dark gorilla left and realistic-looking vending display right.
- Real frames, BAM: Much more realistic forest appearance than proxy, recognizable gorilla and machine; first sample partly occluded by foreground tree. Mid/end left-right order clear.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.921 / 1.000 / 0.997 / 0.921 / 0.921. All three preserve correct layout. H3 reconstructs a recognizable gorilla plus forest from the crude BAM proxy (Appearance 0.688 vs CVM 0.312). This is evidence that micro/detail simplification can work on some scenes, not a guarantee for all identities. Pure App 1.000 remains strongest; route correct.

### tc_spatial_0088 — A girl walking on the left of an elephant
- Proxy CVM: Recognizable girl left and elephant right with trunk and leg geometry; green outdoor context, near right edge.
- Proxy frozen v4.2: Thin green biped left and red four-legged composite right; elephant-specific trunk/ears not recognizable in the sampled views. Open separation, visible shapes small.
- Real frames, Pure: Photoreal elephant left, girl right: opposite requested relation.
- Real frames, CVM: Correct girl left, recognizable elephant right, cartoon outdoors.
- Real frames, BAM: Small girl left and small red elephant-like animal right, plus cropped giant realistic elephant legs/tusks on right. Visible evidence of inconsistent subject scale/extra elephant-like identity.
- Real frames, 4B: Similar cropped giant elephant, red small animal looks less elephant-like (rounded dog/bull-like body in sampled frames), girl left.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.400 / 0.992 / 1.000 / 1.000 / 1.000. Pure visually reverses girl/elephant relation; DINO records 0/16 correct (0.400), even though blind VLM gives 1.000. Gate catches reversed layout. BAM Full/Draft get objective 1.000, but sampled output contains a toy red animal plus a giant cropped elephant. Blind 0.500/0.375 corroborates semantic degradation. Explicit case of relation score not ensuring identity/scale/count; cannot call a fully faithful solution.

### tc_motion_0067 — An egg rolling from the left to right on the table
- Proxy CVM: Egg rolls over brown tabletop left-to-right; no egg visible in f123 sample, suggests trajectory exits frame.
- Proxy frozen v4.2: Small red egg-like ellipsoid traverses left-to-right over a clearly visible green flat table, remains in-frame at f123. Sparse geometry and unrealistic colors.
- Real frames, Pure: Realistic egg crossing table, clear in middle, not visibly complete at beginning/end.
- Real frames, CVM: Middle sample recognizable egg on tabletop, egg absent at f0/f123 samples.
- Real frames, BAM: Red egg-like sphere translates over green thin table, visible all three samples; apparent gloss and unrealistic green stage remain; rotation cannot be proven from stills.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.000 / 0.677 / 0.000 / 0.000. Pure and CVM score 0: Pure has 0 valid background tracks, CVM has tracked signed dx=-2.06px. Both have a plausible rolling egg in the middle and blind score 1.000. BAM's full-trajectory fit keeps the small egg visible: 297 background tracks, corrected dx=+579.36px, score 0.677 and strict pass. Gate PASS is a false accept against frozen strict objective, not necessarily a visual-task failure; Pure calibrated score is NA, not a recovered numeric success. The routed arms lose this BAM gain.

### tc_motion_0115 — A tractor moves left across the field, its large tires leaving deep defined tracks in the soil.
- Proxy CVM: Large tractor moves right-to-left across brown field; wheels and changing furrows/tracks visible.
- Proxy frozen v4.2: Small green tractor-like macro moves right-to-left on red tapered flat strip; no clear deep tire furrows in sampled frames, but displacement and static floor reference clear.
- Real frames, Pure: Realistic tractor and farm field; center position changes little despite intended leftward motion, soil tracks not prominent.
- Real frames, CVM: CG tractor moves from right towards left; pronounced furrows emerge.
- Real frames, BAM: Realistic tractor and environment, but source-proxy red strip turns field bright red at end; actor stays near center in samples despite clear leftward motion in CPU proxy.
- Real frames, 4B: Similar red terrain artifact and central tractor, visually close to Full20 arm; no inference of equal scores.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.322 / 0.053 / 0.053 / 0.072. Pure moves in the wrong measured direction (+53.56px, score 0). CVM correct dx=-275.55px, score 0.322. BAM proxy moves left clearly, but final H3 tracks/centers tractor; corrected dx=-45.11px (Full), -61.58px (Draft), only 0.053/0.072. Red soil is visible source-color bleed. Both satisfy weak strict direction threshold; displacement magnitude and appearance semantics not preserved. Distinguish downstream control loss from initial compiler motion failure.

### tc_motion_0085 — A toy car drives from left to right, passing miniature buildings and trees
- Proxy CVM: Detailed town road, trees and toy car; car visible around f62, absent at both f0/f123 (edge exits).
- Proxy frozen v4.2: Small red car passes left-to-right by two small block buildings and two trees; all three samples show car inside frame, clear displacement. Sparse background and small size.
- Real frames, Pure: Realistic toy car moves left to right in miniature town, left cropped at start and absent by end.
- Real frames, CVM: Stylized town road, car in center at f62, not seen f0/f123.
- Real frames, BAM: Recognizable toy objects and car moving across frame, all three samples show foreground; subject stays tiny against grey surroundings.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.000 / 0.646 / 0.000 / 0.000. Pure and CVM zero on frozen tracker validity (Pure background visible=0; CVM 240 but target tracking invalid). Actual car crosses and leaves view, and blind VLM gives both 1.000. BAM keeps actor and static mini buildings/trees in view; 204 background tracks, dx=+553.19px, score 0.646. A second false accept of a strict-objective failure by Gate, but endpoint-related metric validity is a confounder. Both routed arms discard this gain.

### tc_motion_0173 — A balloon descends downward from the mid-air, leaving it to rest on the sandy beach.
- Proxy CVM: Red balloon with tether descends in sandy beach context, rests near ground by end.
- Proxy frozen v4.2: Tiny red sphere descends towards thin green plane; no clear balloon tether or beach semantics. At f123 sphere looks below or past the plane's visible right edge; pose/contact review needed.
- Real frames, Pure: Green balloon descends over realistic sandy beach but still appears airborne at f123.
- Real frames, CVM: Red balloon descends and appears to settle on beach, clear target and shadow.
- Real frames, BAM: Small red balloon descends against grey scene with flat green patch; endpoint appears close to plane, but beach and resting contact not convincing. Exact physical contact not resolved by samples.
- Real frames, 4B: Very similar grey background/green patch and small descending red balloon, shadow visible.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.532 / 0.318 / 0.311 / 0.311 / 0.305. Pure score 0.532 and strict direction pass, yet balloon is still suspended at last sample and Gate correctly flags missing rest in preview. Thus a false reject relative to the direction-only frozen truth can be semantically sensible. BAM Full/Draft 0.311/0.305, correct downward tracking but green patch replaces beach and appearance 0.250. CVM provides more faithful beach/rest behavior, blind 1.000 vs BAM 0.625/0.500. Environment and contact not captured by motion-only score.

### tc_count_0033 — Two motorcycles glide down the highway.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Two dark block/vehicle-like composites remain separated; weak motorcycle silhouette/road semantics; f0-f123 positions shift.
- Real frames, Pure: Two recognizable riders/motorcycles on highway in all samples.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Highway and motorcycles realistic; first sample only one clearly visible, mid/end two, partial overlap or disappearance initially.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 1.000 / NA / 0.812 / 1.000 / 1.000. CVM hits frozen 60-turn failure (415,925 known tokens) and delivers nothing. Pure reliably shows two motorcycles and scores 1.000. BAM photorealism is excellent, but exact visible count occurs 13/16 frames (0.8125), consistent with initial overlap. Gate correctly preserves Pure and avoids both coding cost and count degradation.

### tc_count_0162 — One cat lounges in the garden, and two birds swoop overhead.
- Proxy CVM: Cat lounging in garden; two recognizable birds appear f62 but not in sampled f0/f123; may be outside view.
- Proxy frozen v4.2: One tiny dark quadruped and two red/green tiny bird-like entities; overhead movement visible at all three samples but identity/detail and relative vertical separation weaken at end.
- Real frames, Pure: Cat in garden at first; camera looks upward and cat disappears, two birds briefly seen, final sky only.
- Real frames, CVM: Cat remains on grass; two birds at f62 but not clearly both visible at endpoints.
- Real frames, BAM: Cat remains visible across frame samples, red/green birds seen overhead more clearly toward end; realistic garden.
- Real frames, 4B: Similar realistic garden with cat and birds; bird visibility/position differences, end right bird partly cropped. First sample birds not visible.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.562 / 0.594 / 0.656 / 0.656 / 0.500. Pure camera switches from cat to sky, cat/birds co-visible only 4/16 strict frames. CVM 0.594, BAM Full 0.656, Draft 0.500; two birds exactly detected only 5/16 for BAM Full and 0/16 for Draft. Cat stays visible, but tiny birds and stylized/flattened aerial entities remain a bottleneck. Gate FAIL on draft mechanical-looking flying entities is directionally useful, but its diagnostic text is not the objective ground truth. No guarantee Draft preserves fine identity information.

### tc_count_0070 — Three pandas munch bamboo in the garden.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Three grey quadruped-looking composites with three contrasting colors on snouts; animal count legible at samples, panda black/white face and bamboo/munching not visually clear.
- Real frames, Pure: Three clearly recognizable pandas eating bamboo in all shown frames.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Photoreal pandas and bamboo, initially three bodies; at f62 animal overlaps/edge crop, by f123 only two clear faces/bodies.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 1.000 / NA / 0.562 / 1.000 / 1.000. CVM fails 60 turns (973,811 known tokens). Pure keeps three pandas for all 16 sampled frames. BAM correctly proxies three bodies but H3 changes/crops/overlaps them (exact count 9/16, objective 0.5625); blind review flags missing third animal. Gate correct PASS preserves prior. This is a final-renderer count/occlusion failure, not missing IR entity count.

### tc_count_0066 — Three apples rolling over the grass.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Three separated red spheres clearly translate left-to-right over neutral tiled floor; round fruit and count legible, grass absent. Samples alone do not establish rolling rotation.
- Real frames, Pure: One apple centered across three shown frames, clearly fails requested three in these samples.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Realistic apples/grass; three front apples f0/f62, some smaller distant fruit at f0, by f123 crop shows two prominent apples.
- Real frames, 4B: Three apples clearer throughout samples, right apple partly clipped late; more faithful visible count in these selected frames.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / NA / 0.312 / 0.312 / 1.000. CVM fails 60 turns (261,356 known tokens). Pure shows only one apple (0.000). BAM Full proxies three but generates background extra apples/late cropped apples (exact count 5/16, 0.3125), blind 0.5625. Draft same proxy/seed with different mosaic achieves exact 3 in all 16 frames and blind 1.000. Strong individual counterexample to any universally superior Full20 reference; the small n=5 Draft gain is partly driven by this single case.

## Engineering recovery and sealed scope
- First VLM evaluation attempt failed before any VLM scoring call: legacy Hard evaluator import asserted the wrong compatibility pilot manifest. Restored the exact original SHA-pinned P15/P5 legacy manifest in P16 only. CPU import plus real 16/8-frame extraction smoke passed; all 76 original/calibrated objective receipts retained, 76 VLM/style receipts subsequently completed. Exact P16 Holdout, P5 Medium manifest, scoring code, render queue, provider model, source freeze, and historical files unchanged. See eval_import_compatibility_recovery.json.
- Shared GPU ownership guard yielded both eval cards to foreign jobs when they appeared; prior attempts archived. Final cleanup PASS, physical 0MiB/0% verified on GPU4 and GPU7; no foreign PID ever signaled; GPU0/6 excluded. This is a single-seed n=12 heldout result with the full P16 frozen method, not a benchmark-wide or multiple-seed guarantee.

