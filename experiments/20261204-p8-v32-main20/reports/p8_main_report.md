# P8 — v3.2 renderer-only fix, 20-Pilot main comparison
- Status: COMPLETE; new H3 20/20; zero new coding calls; 88 historical result rows read-only.
- One global style choice: **mosaic**; explicit frozen P7.5 selection, see style_decision.json.
- All 20 proxy videos: exact original 124-frame camera, object transforms and ID rasters; only low-saturation Lambert / neutral sky-ground RGB view changed.

## Main table (valid n in parentheses)
| Subset | Method | Delivered | Task (n) | Strict | Cal (n) | Cal strict | VLM (n) | VLM strict | Appearance (n) | Naturalness /4 (n) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | pure | 12/12 | 0.291 (12) | 3/12 | 0.348 (10) | 3/12 | 0.750 (12) | 6/12 | 0.969 (4) | 4.0 (4) |
| Medium | v2_qwen | 8/12 | 0.633 (8) | 6/12 | 0.712 (8) | 7/12 | 0.797 (8) | 4/12 | NA (0) | NA (0) |
| Medium | v2_closed | 12/12 | 0.741 (12) | 9/12 | 0.796 (11) | 10/12 | 0.875 (12) | 9/12 | NA (0) | NA (0) |
| Medium | v3 | 12/12 | 0.536 (12) | 6/12 | 0.572 (11) | 6/12 | 0.688 (12) | 4/12 | 0.297 (4) | 1.0 (4) |
| Medium | v3_style | 4/4 | 0.628 (4) | 2/4 | 0.833 (3) | 2/4 | 0.984 (4) | 4/4 | 0.562 (4) | 2.0 (4) |
| Medium | v32_final | 12/12 | 0.561 (12) | 7/12 | 0.659 (10) | 7/12 | 0.719 (12) | 6/12 | 0.682 (12) | 2.6 (12) |
| Hard | pure | 8/8 | 0.512 (8) | 0/8 | NA (0) | NA | 0.512 (8) | 0/8 | 0.812 (4) | 3.0 (4) |
| Hard | v2_qwen | 7/8 | 0.562 (7) | 0/8 | NA (0) | NA | 0.562 (7) | 0/8 | NA (0) | NA (0) |
| Hard | v2_closed | 8/8 | 0.544 (8) | 0/8 | NA (0) | NA | 0.544 (8) | 0/8 | NA (0) | NA (0) |
| Hard | v3 | 8/8 | 0.367 (8) | 0/8 | NA (0) | NA | 0.367 (8) | 0/8 | 0.641 (4) | 2.5 (4) |
| Hard | v3_style | 4/4 | 0.533 (4) | 0/4 | NA (0) | NA | 0.533 (4) | 0/4 | 0.828 (4) | 3.0 (4) |
| Hard | v32_final | 8/8 | 0.423 (8) | 0/8 | NA (0) | NA | 0.423 (8) | 0/8 | 0.789 (8) | 3.1 (8) |
| All | pure | 20/20 | 0.379 (20) | 3/20 | 0.348 (10) | 3/20 | 0.655 (20) | 6/20 | 0.891 (8) | 3.5 (8) |
| All | v2_qwen | 15/20 | 0.600 (15) | 6/20 | 0.712 (8) | 7/20 | 0.687 (15) | 4/20 | NA (0) | NA (0) |
| All | v2_closed | 20/20 | 0.662 (20) | 9/20 | 0.796 (11) | 10/20 | 0.743 (20) | 9/20 | NA (0) | NA (0) |
| All | v3 | 20/20 | 0.469 (20) | 6/20 | 0.572 (11) | 6/20 | 0.559 (20) | 4/20 | 0.469 (8) | 1.8 (8) |
| All | v3_style | 8/8 | 0.581 (8) | 2/8 | 0.833 (3) | 2/8 | 0.759 (8) | 4/8 | 0.695 (8) | 2.5 (8) |
| All | v32_final | 20/20 | 0.506 (20) | 7/20 | 0.659 (10) | 7/20 | 0.601 (20) | 6/20 | 0.725 (20) | 2.8 (20) |
| Medium | route_v32_only | 12/12 | 0.559 (12) | 7/12 | 0.656 (10) | 7/12 | 0.771 (12) | 7/12 | 0.694 (9) | 2.6 (9) |
| Hard | route_v32_only | 8/8 | 0.423 (8) | 0/8 | NA (0) | NA | 0.423 (8) | 0/8 | 0.820 (8) | 3.2 (8) |
| All | route_v32_only | 20/20 | 0.505 (20) | 7/20 | 0.656 (10) | 7/20 | 0.632 (20) | 7/20 | 0.754 (17) | 2.9 (17) |

## Case table
| Case | Tier | Method | Task | Strict | Cal | VLM | Appearance | Natural |
|---|---|---|---:|---|---:|---:|---:|---:|
| tc_spatial_0006 | Medium | pure | 0.935 | True | 0.924 | 1.000 | NA | NA |
| tc_spatial_0006 | Medium | v2_qwen | 1.000 | True | 1.000 | 0.875 | NA | NA |
| tc_spatial_0006 | Medium | v2_closed | 1.000 | True | 1.000 | 0.938 | NA | NA |
| tc_spatial_0006 | Medium | v3 | 1.000 | True | 1.000 | 0.938 | NA | NA |
| tc_spatial_0006 | Medium | v32_final | 1.000 | True | 1.000 | 0.875 | 0.000 | 0.0 |
| tc_spatial_0018 | Medium | pure | 0.870 | True | 0.870 | 1.000 | NA | NA |
| tc_spatial_0018 | Medium | v2_qwen | 1.000 | True | 1.000 | 1.000 | NA | NA |
| tc_spatial_0018 | Medium | v2_closed | 1.000 | True | 1.000 | 1.000 | NA | NA |
| tc_spatial_0018 | Medium | v3 | 0.815 | True | 0.815 | 0.438 | NA | NA |
| tc_spatial_0018 | Medium | v32_final | 0.977 | True | 0.977 | 1.000 | 1.000 | 4.0 |
| tc_spatial_0032 | Medium | pure | 0.515 | True | 0.515 | 0.938 | NA | NA |
| tc_spatial_0032 | Medium | v2_qwen | NA | None | NA | NA | NA | NA |
| tc_spatial_0032 | Medium | v2_closed | 1.000 | True | 1.000 | 0.938 | NA | NA |
| tc_spatial_0032 | Medium | v3 | 1.000 | True | 1.000 | 0.500 | NA | NA |
| tc_spatial_0032 | Medium | v32_final | 0.367 | True | 0.367 | 0.438 | 0.938 | 4.0 |
| tc_spatial_0103 | Medium | pure | 0.200 | False | 0.200 | 0.438 | 0.938 | 4.0 |
| tc_spatial_0103 | Medium | v2_qwen | NA | None | NA | NA | NA | NA |
| tc_spatial_0103 | Medium | v2_closed | 0.997 | True | 0.997 | 1.000 | NA | NA |
| tc_spatial_0103 | Medium | v3 | 1.000 | True | 1.000 | 0.875 | 0.000 | 0.0 |
| tc_spatial_0103 | Medium | v3_style | 1.000 | True | 1.000 | 0.938 | 0.312 | 1.0 |
| tc_spatial_0103 | Medium | v32_final | 1.000 | True | 1.000 | 0.438 | 0.375 | 1.0 |
| tc_motion_0113 | Medium | pure | 0.000 | False | 0.000 | 0.500 | NA | NA |
| tc_motion_0113 | Medium | v2_qwen | NA | None | NA | NA | NA | NA |
| tc_motion_0113 | Medium | v2_closed | 0.390 | True | 0.390 | 0.375 | NA | NA |
| tc_motion_0113 | Medium | v3 | 0.006 | False | 0.006 | 0.375 | NA | NA |
| tc_motion_0113 | Medium | v32_final | 0.000 | False | NA | 0.375 | 1.000 | 4.0 |
| tc_motion_0163 | Medium | pure | 0.000 | False | NA | 1.000 | NA | NA |
| tc_motion_0163 | Medium | v2_qwen | 0.000 | False | 0.631 | 0.500 | NA | NA |
| tc_motion_0163 | Medium | v2_closed | 0.506 | True | 0.506 | 1.000 | NA | NA |
| tc_motion_0163 | Medium | v3 | 0.500 | True | 0.500 | 0.688 | NA | NA |
| tc_motion_0163 | Medium | v32_final | 0.506 | True | 0.506 | 0.438 | 0.062 | 0.0 |
| tc_motion_0007 | Medium | pure | 0.000 | False | NA | 1.000 | 1.000 | 4.0 |
| tc_motion_0007 | Medium | v2_qwen | 0.129 | True | 0.129 | 1.000 | NA | NA |
| tc_motion_0007 | Medium | v2_closed | 0.367 | False | NA | 1.000 | NA | NA |
| tc_motion_0007 | Medium | v3 | 0.139 | False | NA | 1.000 | 0.562 | 2.0 |
| tc_motion_0007 | Medium | v3_style | 0.136 | False | NA | 1.000 | 0.562 | 2.0 |
| tc_motion_0007 | Medium | v32_final | 0.138 | False | NA | 1.000 | 0.500 | 1.0 |
| tc_motion_0194 | Medium | pure | 0.000 | False | 0.000 | 0.250 | NA | NA |
| tc_motion_0194 | Medium | v2_qwen | NA | None | NA | NA | NA | NA |
| tc_motion_0194 | Medium | v2_closed | 0.134 | False | 0.362 | 1.000 | NA | NA |
| tc_motion_0194 | Medium | v3 | 0.066 | False | 0.066 | 0.375 | NA | NA |
| tc_motion_0194 | Medium | v32_final | 0.058 | False | 0.058 | 0.375 | 0.562 | 2.0 |
| tc_count_0074 | Medium | pure | 0.000 | False | 0.000 | 0.438 | NA | NA |
| tc_count_0074 | Medium | v2_qwen | 0.000 | False | 0.000 | 0.375 | NA | NA |
| tc_count_0074 | Medium | v2_closed | 1.000 | True | 1.000 | 1.000 | NA | NA |
| tc_count_0074 | Medium | v3 | 1.000 | True | 1.000 | 1.000 | NA | NA |
| tc_count_0074 | Medium | v32_final | 1.000 | True | 1.000 | 1.000 | 0.938 | 4.0 |
| tc_count_0109 | Medium | pure | 0.000 | False | 0.000 | 0.750 | 1.000 | 4.0 |
| tc_count_0109 | Medium | v2_qwen | 1.000 | True | 1.000 | 1.000 | NA | NA |
| tc_count_0109 | Medium | v2_closed | 0.938 | True | 0.938 | 1.000 | NA | NA |
| tc_count_0109 | Medium | v3 | 0.500 | False | 0.500 | 0.562 | 0.125 | 0.0 |
| tc_count_0109 | Medium | v3_style | 0.875 | True | 1.000 | 1.000 | 0.875 | 3.0 |
| tc_count_0109 | Medium | v32_final | 0.562 | False | 0.562 | 1.000 | 1.000 | 4.0 |
| tc_count_0190 | Medium | pure | 0.531 | False | 0.531 | 1.000 | 0.938 | 4.0 |
| tc_count_0190 | Medium | v2_qwen | 0.969 | True | 0.969 | 0.938 | NA | NA |
| tc_count_0190 | Medium | v2_closed | 0.656 | False | 0.656 | 0.500 | NA | NA |
| tc_count_0190 | Medium | v3 | 0.375 | False | 0.375 | 1.000 | 0.500 | 2.0 |
| tc_count_0190 | Medium | v3_style | 0.500 | False | 0.500 | 1.000 | 0.500 | 2.0 |
| tc_count_0190 | Medium | v32_final | 0.969 | True | 0.969 | 1.000 | 0.938 | 4.0 |
| tc_count_0170 | Medium | pure | 0.438 | False | 0.438 | 0.688 | NA | NA |
| tc_count_0170 | Medium | v2_qwen | 0.969 | True | 0.969 | 0.688 | NA | NA |
| tc_count_0170 | Medium | v2_closed | 0.906 | True | 0.906 | 0.750 | NA | NA |
| tc_count_0170 | Medium | v3 | 0.031 | False | 0.031 | 0.500 | NA | NA |
| tc_count_0170 | Medium | v32_final | 0.156 | False | 0.156 | 0.688 | 0.875 | 3.0 |
| vg_sample_0141 | Hard | pure | 0.817 | False | NA | 0.817 | 0.812 | 3.0 |
| vg_sample_0141 | Hard | v2_qwen | 0.758 | False | NA | 0.758 | NA | NA |
| vg_sample_0141 | Hard | v2_closed | 0.842 | False | NA | 0.842 | NA | NA |
| vg_sample_0141 | Hard | v3 | 0.525 | False | NA | 0.525 | 1.000 | 4.0 |
| vg_sample_0141 | Hard | v3_style | 0.717 | False | NA | 0.717 | 1.000 | 4.0 |
| vg_sample_0141 | Hard | v32_final | 0.767 | False | NA | 0.767 | 1.000 | 4.0 |
| vg_sample_0167 | Hard | pure | 0.787 | False | NA | 0.787 | NA | NA |
| vg_sample_0167 | Hard | v2_qwen | 0.493 | False | NA | 0.493 | NA | NA |
| vg_sample_0167 | Hard | v2_closed | 0.493 | False | NA | 0.493 | NA | NA |
| vg_sample_0167 | Hard | v3 | 0.468 | False | NA | 0.468 | NA | NA |
| vg_sample_0167 | Hard | v32_final | 0.493 | False | NA | 0.493 | 1.000 | 4.0 |
| vg_sample_0161 | Hard | pure | 0.504 | False | NA | 0.504 | NA | NA |
| vg_sample_0161 | Hard | v2_qwen | 0.311 | False | NA | 0.311 | NA | NA |
| vg_sample_0161 | Hard | v2_closed | 0.421 | False | NA | 0.421 | NA | NA |
| vg_sample_0161 | Hard | v3 | 0.421 | False | NA | 0.421 | NA | NA |
| vg_sample_0161 | Hard | v32_final | 0.454 | False | NA | 0.454 | 0.438 | 2.0 |
| vg_sample_0085 | Hard | pure | 0.658 | False | NA | 0.658 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | v2_qwen | 0.708 | False | NA | 0.708 | NA | NA |
| vg_sample_0085 | Hard | v2_closed | 0.600 | False | NA | 0.600 | NA | NA |
| vg_sample_0085 | Hard | v3 | 0.525 | False | NA | 0.525 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | v3_style | 0.750 | False | NA | 0.750 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | v32_final | 0.675 | False | NA | 0.675 | 1.000 | 4.0 |
| phy_004 | Hard | pure | 0.333 | False | NA | 0.333 | NA | NA |
| phy_004 | Hard | v2_qwen | 0.667 | False | NA | 0.667 | NA | NA |
| phy_004 | Hard | v2_closed | 0.667 | False | NA | 0.667 | NA | NA |
| phy_004 | Hard | v3 | 0.333 | False | NA | 0.333 | NA | NA |
| phy_004 | Hard | v32_final | 0.333 | False | NA | 0.333 | 1.000 | 4.0 |
| phy_026 | Hard | pure | 0.333 | False | NA | 0.333 | NA | NA |
| phy_026 | Hard | v2_qwen | 0.333 | False | NA | 0.333 | NA | NA |
| phy_026 | Hard | v2_closed | 0.333 | False | NA | 0.333 | NA | NA |
| phy_026 | Hard | v3 | 0.000 | False | NA | 0.000 | NA | NA |
| phy_026 | Hard | v32_final | 0.000 | False | NA | 0.000 | 0.500 | 2.0 |
| phy_133 | Hard | pure | 0.000 | False | NA | 0.000 | 0.812 | 3.0 |
| phy_133 | Hard | v2_qwen | NA | None | NA | NA | NA | NA |
| phy_133 | Hard | v2_closed | 0.333 | False | NA | 0.333 | NA | NA |
| phy_133 | Hard | v3 | 0.000 | False | NA | 0.000 | 0.438 | 2.0 |
| phy_133 | Hard | v3_style | 0.000 | False | NA | 0.000 | 0.812 | 3.0 |
| phy_133 | Hard | v32_final | 0.000 | False | NA | 0.000 | 0.812 | 3.0 |
| phy_008 | Hard | pure | 0.667 | False | NA | 0.667 | 0.812 | 3.0 |
| phy_008 | Hard | v2_qwen | 0.667 | False | NA | 0.667 | NA | NA |
| phy_008 | Hard | v2_closed | 0.667 | False | NA | 0.667 | NA | NA |
| phy_008 | Hard | v3 | 0.667 | False | NA | 0.667 | 0.312 | 1.0 |
| phy_008 | Hard | v3_style | 0.667 | False | NA | 0.667 | 0.688 | 2.0 |
| phy_008 | Hard | v32_final | 0.667 | False | NA | 0.667 | 0.562 | 2.0 |

## Paired deltas vs v3.2
| Base | Subset | Metric | n | Old | New | Delta |
|---|---|---|---:|---:|---:|---:|
| pure | Medium | original_score | 12 | 0.291 | 0.561 | 0.270 |
| pure | Medium | calibrated_score | 9 | 0.386 | 0.677 | 0.290 |
| pure | Medium | vlm_score | 12 | 0.750 | 0.719 | -0.031 |
| pure | Medium | style_score | 4 | 0.969 | 0.703 | -0.266 |
| pure | Medium | naturalness | 4 | 4.000 | 2.500 | -1.500 |
| pure | Hard | original_score | 8 | 0.512 | 0.423 | -0.089 |
| pure | Hard | calibrated_score | 0 | NA | NA | NA |
| pure | Hard | vlm_score | 8 | 0.512 | 0.423 | -0.089 |
| pure | Hard | style_score | 4 | 0.812 | 0.844 | 0.031 |
| pure | Hard | naturalness | 4 | 3.000 | 3.250 | 0.250 |
| pure | All | original_score | 20 | 0.379 | 0.506 | 0.127 |
| pure | All | calibrated_score | 9 | 0.386 | 0.677 | 0.290 |
| pure | All | vlm_score | 20 | 0.655 | 0.601 | -0.054 |
| pure | All | style_score | 8 | 0.891 | 0.773 | -0.117 |
| pure | All | naturalness | 8 | 3.500 | 2.875 | -0.625 |
| v3 | Medium | original_score | 12 | 0.536 | 0.561 | 0.025 |
| v3 | Medium | calibrated_score | 10 | 0.629 | 0.659 | 0.031 |
| v3 | Medium | vlm_score | 12 | 0.688 | 0.719 | 0.031 |
| v3 | Medium | style_score | 4 | 0.297 | 0.703 | 0.406 |
| v3 | Medium | naturalness | 4 | 1.000 | 2.500 | 1.500 |
| v3 | Hard | original_score | 8 | 0.367 | 0.423 | 0.056 |
| v3 | Hard | calibrated_score | 0 | NA | NA | NA |
| v3 | Hard | vlm_score | 8 | 0.367 | 0.423 | 0.056 |
| v3 | Hard | style_score | 4 | 0.641 | 0.844 | 0.203 |
| v3 | Hard | naturalness | 4 | 2.500 | 3.250 | 0.750 |
| v3 | All | original_score | 20 | 0.469 | 0.506 | 0.037 |
| v3 | All | calibrated_score | 10 | 0.629 | 0.659 | 0.031 |
| v3 | All | vlm_score | 20 | 0.559 | 0.601 | 0.041 |
| v3 | All | style_score | 8 | 0.469 | 0.773 | 0.305 |
| v3 | All | naturalness | 8 | 1.750 | 2.875 | 1.125 |
| v3_style | Medium | original_score | 4 | 0.628 | 0.667 | 0.040 |
| v3_style | Medium | calibrated_score | 3 | 0.833 | 0.844 | 0.010 |
| v3_style | Medium | vlm_score | 4 | 0.984 | 0.859 | -0.125 |
| v3_style | Medium | style_score | 4 | 0.562 | 0.703 | 0.141 |
| v3_style | Medium | naturalness | 4 | 2.000 | 2.500 | 0.500 |
| v3_style | Hard | original_score | 4 | 0.533 | 0.527 | -0.006 |
| v3_style | Hard | calibrated_score | 0 | NA | NA | NA |
| v3_style | Hard | vlm_score | 4 | 0.533 | 0.527 | -0.006 |
| v3_style | Hard | style_score | 4 | 0.828 | 0.844 | 0.016 |
| v3_style | Hard | naturalness | 4 | 3.000 | 3.250 | 0.250 |
| v3_style | All | original_score | 8 | 0.581 | 0.597 | 0.017 |
| v3_style | All | calibrated_score | 3 | 0.833 | 0.844 | 0.010 |
| v3_style | All | vlm_score | 8 | 0.759 | 0.693 | -0.066 |
| v3_style | All | style_score | 8 | 0.695 | 0.773 | 0.078 |
| v3_style | All | naturalness | 8 | 2.500 | 2.875 | 0.375 |
| v2_closed | Medium | original_score | 12 | 0.741 | 0.561 | -0.180 |
| v2_closed | Medium | calibrated_score | 10 | 0.837 | 0.659 | -0.177 |
| v2_closed | Medium | vlm_score | 12 | 0.875 | 0.719 | -0.156 |
| v2_closed | Medium | style_score | 0 | NA | NA | NA |
| v2_closed | Medium | naturalness | 0 | NA | NA | NA |
| v2_closed | Hard | original_score | 8 | 0.544 | 0.423 | -0.121 |
| v2_closed | Hard | calibrated_score | 0 | NA | NA | NA |
| v2_closed | Hard | vlm_score | 8 | 0.544 | 0.423 | -0.121 |
| v2_closed | Hard | style_score | 0 | NA | NA | NA |
| v2_closed | Hard | naturalness | 0 | NA | NA | NA |
| v2_closed | All | original_score | 20 | 0.662 | 0.506 | -0.156 |
| v2_closed | All | calibrated_score | 10 | 0.837 | 0.659 | -0.177 |
| v2_closed | All | vlm_score | 20 | 0.743 | 0.601 | -0.142 |
| v2_closed | All | style_score | 0 | NA | NA | NA |
| v2_closed | All | naturalness | 0 | NA | NA | NA |

## Wall-clock component accounting (historical B4 critical path + actual new view/H3)
| Case | LLM critical s | Validation s | Other coding s | CPU proxy wall s | Pure style-source H3 s | Final H3 service s | Known service sum s |
|---|---:|---:|---:|---:|---:|---:|---:|
| tc_spatial_0006 | 614.0 | 30.1 | 0.4 | 17.1 | 109.2 | 301.2 | 1072.1 |
| tc_spatial_0018 | 484.4 | 15.4 | 0.4 | 18.5 | 109.2 | 301.1 | 929.1 |
| tc_spatial_0032 | 206.1 | 24.7 | 0.4 | 18.0 | 110.3 | 298.9 | 658.5 |
| tc_spatial_0103 | 327.7 | 30.4 | 0.5 | 17.8 | 107.9 | 295.2 | 779.6 |
| tc_motion_0113 | 705.1 | 19.3 | 0.5 | 17.6 | 108.5 | 294.9 | 1145.9 |
| tc_motion_0163 | 246.8 | 30.4 | 0.5 | 14.0 | 108.2 | 293.3 | 693.2 |
| tc_motion_0007 | 174.1 | 20.6 | 0.2 | 17.3 | 109.8 | 290.7 | 612.6 |
| tc_motion_0194 | 707.9 | 26.8 | 0.5 | 15.0 | 108.4 | 288.4 | 1147.1 |
| tc_count_0074 | 104.7 | 35.1 | 0.5 | 14.5 | 110.7 | 289.0 | 554.5 |
| tc_count_0109 | 514.9 | 34.5 | 0.5 | 20.5 | 106.6 | 291.7 | 968.7 |
| tc_count_0190 | 295.9 | 13.9 | 0.3 | 17.8 | 107.1 | 290.4 | 725.4 |
| tc_count_0170 | 666.1 | 31.5 | 0.5 | 14.1 | 107.2 | 289.1 | 1108.5 |
| vg_sample_0141 | 1429.2 | 36.0 | 0.6 | 14.1 | 107.5 | 294.3 | 1881.6 |
| vg_sample_0167 | 1760.6 | 50.7 | 0.6 | 15.6 | 107.8 | 291.9 | 2227.2 |
| vg_sample_0161 | 3292.0 | 34.5 | 5.6 | 14.7 | 110.2 | 290.4 | 3747.3 |
| vg_sample_0085 | 2056.2 | 43.0 | 0.5 | 15.6 | 108.7 | 292.0 | 2516.1 |
| phy_004 | 227.0 | 21.1 | 0.2 | 15.6 | 107.8 | 288.6 | 660.3 |
| phy_026 | 396.2 | 43.4 | 0.5 | 14.1 | 109.2 | 286.9 | 850.3 |
| phy_133 | 402.2 | 17.0 | 0.2 | 13.1 | 110.5 | 300.6 | 843.7 |
| phy_008 | 234.4 | 29.1 | 13.3 | 17.3 | 107.3 | 296.6 | 697.9 |

## Route-only
Frozen gate, no Failure-Diff. Exact per-case selections and service/token accounting in p8_route_only.csv.

## Evidence boundaries
- Only RGB render appearance changed; same frozen IR, camera and all-frame ID masks. Existing proxy semantic/geometry mistakes may survive.
- Old arms unchanged; missing old appearance/VLM scores not re-evaluated and reported NA.
- Style choice selected on frozen eight P7.5 cases; 20-pilot includes those cases, not an independent held-out test.
- Pipeline service sum includes frozen Pure H3 style-source cost and original B4 coding; not measured serial end-to-end job wall, excludes unmeasured style extraction and evaluation. Aggregate parallel model time is not wall time.
- Route-only reuses original gate including its non-independent Medium objective checks; this is counterfactual selection, not fresh gate generation.
- Frozen sources verified at final: True; GPU release: PASS.

## Figures
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0006_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0018_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0032_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0103_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0113_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0163_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0007_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0194_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0074_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0109_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0190_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0170_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0141_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0167_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0161_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0085_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_004_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_026_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_133_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_008_comparison.png
- experiments/20261204-p8-v32-main20/artifacts/figures/p8_overview.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0006_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0018_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0032_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_spatial_0103_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0113_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0163_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0007_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_motion_0194_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0074_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0109_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0190_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/tc_count_0170_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0141_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0167_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0161_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/vg_sample_0085_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_004_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_026_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_133_proxy_rgb.png
- experiments/20261204-p8-v32-main20/artifacts/figures/phy_008_proxy_rgb.png
