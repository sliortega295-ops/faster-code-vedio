# P19 — Cross-renderer generality (frozen proxies, zero new coding)

## Scientific contract
- 12 exact P16 unseen tasks, source CVM proxies 9/12, BAM proxies 12/12. Three historical CVM non-deliveries are retained as zero in delivery-adjusted objective and strict pass; valid-only scores and appearance never impute missing videos.
- Wan official P7 Fun 1.565B checkpoint, 832×480, 81 frames at 16fps, native 50-step FlowMatchEuler shift=5, guidance 6, seed42. Pure uses the same checkpoint with the native None control/reference/CLIP path (verified initial latent hash identical across all 33 arms). No separately trained T2V baseline or black-image pseudo-control.
- Both coding arms use actual metric depth from the exact frozen executable scene (not a monocular depth estimator). P7 near-white/far-black percentile mapping retained. Five sampled actual RGB source frames per scene are checked against frozen encoded proxies; measurement hook does not alter the visible RGB render.
- Eden official P7 5.012B RGB 4-step, 1280×704, 121 frames at 24fps, same original RGB proxy and its actual first decoded frame. Native official checkpoint's Proxy-DINO requires video_context, and use_image_condition=true; no validated unconditional pure arm. No fake zero-tensor arm. All NEW renderer prompts are identical raw user prompts, no BAM color legend or external style mosaic. Historical H3 P16 uses matched Full20 mosaic and its frozen prompt protocol; between-renderer absolute scores are descriptive, not an identical-conditioning comparison.
- All 12 P17 scenes and their 5 source arms reused byte-for-byte (geometry/camera/ID masks and source manipulation verification from P17). Eden's own first-frame condition also changes when the RGB factor changes, so this is a single source-visual-factor intervention, not a decomposition of its two conditioning inputs. No proxy rerender or new coding. Paired bootstrap 10,000 resamples of task/scene IDs, seed42 percentile 95% intervals; no multiple-comparison adjustment.

## A / B1. 3 independent renderers, Unseen Holdout-12

### all12 (n=12 tasks)
| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax-H3 (33.12B) | Pure / native no control | 12/12 | 0.526 | 0.526 (12) | 6/12 | 0.631 (10) | 0.526 | 0.854 | 0.922 (12) | 3.67 | 76.2 | 86.9 | 77.8/NA | 0.0 |
| MiniMax-H3 (33.12B) | CVM-Qwen | 9/12 | 0.435 | 0.581 (9) | 6/12 | 0.581 (9) | 0.581 | 0.986 | 0.354 (9) | 1.11 | 240.0 | 318.4 | 83.7/NA | 445.4 |
| MiniMax-H3 (33.12B) | Frozen BAM v4.2 | 12/12 | 0.669 | 0.669 (12) | 9/12 | 0.669 (12) | 0.669 | 0.802 | 0.688 (12) | 2.50 | 241.7 | 317.0 | 83.7/NA | 39.8 |
| Wan2.1-Fun-Control (1.565B) | Pure / native no control | 12/12 | 0.353 | 0.353 (12) | 4/12 | 0.348 (12) | 0.353 | 0.458 | 0.719 (12) | 2.67 | 98.9 | 103.5 | 20.2/25.3 | 0.0 |
| Wan2.1-Fun-Control (1.565B) | CVM-Qwen | 9/12 | 0.469 | 0.625 (9) | 6/12 | 0.703 (8) | 0.625 | 0.854 | 0.569 (9) | 1.89 | 99.9 | 107.1 | 20.2/25.3 | 445.4 |
| Wan2.1-Fun-Control (1.565B) | Frozen BAM v4.2 | 12/12 | 0.717 | 0.717 (12) | 10/12 | 0.733 (12) | 0.717 | 0.615 | 0.552 (12) | 1.92 | 99.6 | 104.8 | 20.2/25.3 | 39.8 |
| EdenLive 5B RGB (5.012B) | CVM-Qwen | 9/12 | 0.372 | 0.496 (9) | 4/12 | 0.638 (7) | 0.496 | 0.993 | 0.250 (9) | 0.67 | 20.4 | 33.9 | 38.4/43.7 | 445.4 |
| EdenLive 5B RGB (5.012B) | Frozen BAM v4.2 | 12/12 | 0.571 | 0.571 (12) | 9/12 | 0.571 (12) | 0.571 | 0.479 | 0.177 (12) | 0.25 | 20.6 | 30.6 | 38.4/43.7 | 39.8 |

### common9 (n=9 tasks)
| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax-H3 (33.12B) | Pure / native no control | 9/9 | 0.479 | 0.479 (9) | 4/9 | 0.616 (7) | 0.479 | 0.875 | 0.917 (9) | 3.67 | 76.2 | 87.0 | 77.8/NA | 0.0 |
| MiniMax-H3 (33.12B) | CVM-Qwen | 9/9 | 0.581 | 0.581 (9) | 6/9 | 0.581 (9) | 0.581 | 0.986 | 0.354 (9) | 1.11 | 240.0 | 318.4 | 83.7/NA | 410.4 |
| MiniMax-H3 (33.12B) | Frozen BAM v4.2 | 9/9 | 0.704 | 0.704 (9) | 8/9 | 0.704 (9) | 0.704 | 0.833 | 0.604 (9) | 2.11 | 240.9 | 316.3 | 83.7/NA | 32.7 |
| Wan2.1-Fun-Control (1.565B) | Pure / native no control | 9/9 | 0.415 | 0.415 (9) | 4/9 | 0.415 (9) | 0.415 | 0.479 | 0.743 (9) | 2.78 | 98.7 | 103.6 | 20.2/25.3 | 0.0 |
| Wan2.1-Fun-Control (1.565B) | CVM-Qwen | 9/9 | 0.625 | 0.625 (9) | 6/9 | 0.703 (8) | 0.625 | 0.854 | 0.569 (9) | 1.89 | 99.9 | 107.1 | 20.2/25.3 | 410.4 |
| Wan2.1-Fun-Control (1.565B) | Frozen BAM v4.2 | 9/9 | 0.644 | 0.644 (9) | 7/9 | 0.644 (9) | 0.644 | 0.653 | 0.569 (9) | 2.00 | 99.7 | 104.9 | 20.2/25.3 | 32.7 |
| EdenLive 5B RGB (5.012B) | CVM-Qwen | 9/9 | 0.496 | 0.496 (9) | 4/9 | 0.638 (7) | 0.496 | 0.993 | 0.250 (9) | 0.67 | 20.4 | 33.9 | 38.4/43.7 | 410.4 |
| EdenLive 5B RGB (5.012B) | Frozen BAM v4.2 | 9/9 | 0.650 | 0.650 (9) | 8/9 | 0.650 (9) | 0.650 | 0.528 | 0.167 (9) | 0.22 | 20.1 | 30.7 | 38.4/43.7 | 32.7 |

### Spatial (n=4 tasks)
| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax-H3 (33.12B) | Pure / native no control | 4/4 | 0.805 | 0.805 (4) | 3/4 | 0.804 (4) | 0.805 | 1.000 | 1.000 (4) | 4.00 | 76.2 | 87.0 | 77.8/NA | 0.0 |
| MiniMax-H3 (33.12B) | CVM-Qwen | 4/4 | 0.998 | 0.998 (4) | 4/4 | 0.998 (4) | 0.998 | 0.969 | 0.281 (4) | 0.75 | 240.8 | 312.0 | 83.7/NA | 471.6 |
| MiniMax-H3 (33.12B) | Frozen BAM v4.2 | 4/4 | 0.999 | 0.999 (4) | 4/4 | 0.999 (4) | 0.999 | 0.844 | 0.438 (4) | 1.25 | 240.1 | 314.2 | 83.7/NA | 23.7 |
| Wan2.1-Fun-Control (1.565B) | Pure / native no control | 4/4 | 0.699 | 0.699 (4) | 2/4 | 0.699 (4) | 0.699 | 0.625 | 0.703 (4) | 2.50 | 98.3 | 102.3 | 20.2/25.3 | 0.0 |
| Wan2.1-Fun-Control (1.565B) | CVM-Qwen | 4/4 | 0.990 | 0.990 (4) | 4/4 | 0.990 (4) | 0.990 | 0.859 | 0.562 (4) | 1.75 | 100.1 | 110.0 | 20.2/25.3 | 471.6 |
| Wan2.1-Fun-Control (1.565B) | Frozen BAM v4.2 | 4/4 | 0.989 | 0.989 (4) | 4/4 | 0.989 (4) | 0.989 | 0.812 | 0.500 (4) | 1.75 | 99.8 | 105.1 | 20.2/25.3 | 23.7 |
| EdenLive 5B RGB (5.012B) | CVM-Qwen | 4/4 | 0.906 | 0.906 (4) | 3/4 | 0.906 (4) | 0.906 | 0.984 | 0.172 (4) | 0.25 | 20.9 | 29.0 | 38.4/43.7 | 471.6 |
| EdenLive 5B RGB (5.012B) | Frozen BAM v4.2 | 4/4 | 0.990 | 0.990 (4) | 4/4 | 0.990 (4) | 0.990 | 0.469 | 0.125 (4) | 0.00 | 20.7 | 32.5 | 38.4/43.7 | 23.7 |

### Motion (n=4 tasks)
| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax-H3 (33.12B) | Pure / native no control | 4/4 | 0.133 | 0.133 (4) | 1/4 | 0.266 (2) | 0.133 | 0.719 | 0.859 (4) | 3.50 | 76.1 | 86.2 | 77.8/NA | 0.0 |
| MiniMax-H3 (33.12B) | CVM-Qwen | 4/4 | 0.160 | 0.160 (4) | 2/4 | 0.160 (4) | 0.160 | 1.000 | 0.438 (4) | 1.50 | 239.6 | 324.0 | 83.7/NA | 340.1 |
| MiniMax-H3 (33.12B) | Frozen BAM v4.2 | 4/4 | 0.422 | 0.422 (4) | 4/4 | 0.421 (4) | 0.422 | 0.781 | 0.719 (4) | 2.75 | 241.4 | 317.4 | 83.7/NA | 39.6 |
| Wan2.1-Fun-Control (1.565B) | Pure / native no control | 4/4 | 0.086 | 0.086 (4) | 2/4 | 0.086 (4) | 0.086 | 0.344 | 0.766 (4) | 3.00 | 99.2 | 105.3 | 20.2/23.6 | 0.0 |
| Wan2.1-Fun-Control (1.565B) | CVM-Qwen | 4/4 | 0.292 | 0.292 (4) | 2/4 | 0.389 (3) | 0.292 | 0.812 | 0.625 (4) | 2.25 | 99.8 | 105.0 | 20.2/25.2 | 340.1 |
| Wan2.1-Fun-Control (1.565B) | Frozen BAM v4.2 | 4/4 | 0.327 | 0.327 (4) | 3/4 | 0.327 (4) | 0.327 | 0.578 | 0.641 (4) | 2.25 | 100.1 | 104.1 | 20.2/25.2 | 39.6 |
| EdenLive 5B RGB (5.012B) | CVM-Qwen | 4/4 | 0.125 | 0.125 (4) | 1/4 | 0.250 (2) | 0.125 | 1.000 | 0.312 (4) | 1.00 | 20.2 | 40.6 | 38.4/43.7 | 340.1 |
| EdenLive 5B RGB (5.012B) | Frozen BAM v4.2 | 4/4 | 0.456 | 0.456 (4) | 4/4 | 0.456 (4) | 0.456 | 0.672 | 0.219 (4) | 0.50 | 20.3 | 30.4 | 38.4/43.7 | 39.6 |

### Count (n=4 tasks)
| Renderer | Arm | Delivered | Objective all | Valid mean (n) | Strict | Calibrated (n) | Independent-box | VLM | Appearance (n) | Nat /4 | Inference s | Service s | Max allocated/reserved GiB | Known coding K tok |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax-H3 (33.12B) | Pure / native no control | 4/4 | 0.641 | 0.641 (4) | 2/4 | 0.641 (4) | 0.641 | 0.844 | 0.906 (4) | 3.50 | 76.4 | 87.6 | 77.8/NA | 0.0 |
| MiniMax-H3 (33.12B) | CVM-Qwen | 1/4 | 0.148 | 0.594 (1) | 0/4 | 0.594 (1) | 0.594 | 1.000 | 0.312 (1) | 1.00 | 238.7 | 322.4 | 83.7/NA | 524.4 |
| MiniMax-H3 (33.12B) | Frozen BAM v4.2 | 4/4 | 0.586 | 0.586 (4) | 1/4 | 0.586 (4) | 0.586 | 0.781 | 0.906 (4) | 3.50 | 243.6 | 319.4 | 83.7/NA | 56.2 |
| Wan2.1-Fun-Control (1.565B) | Pure / native no control | 4/4 | 0.273 | 0.273 (4) | 0/4 | 0.258 (4) | 0.273 | 0.406 | 0.688 (4) | 2.50 | 99.2 | 103.1 | 20.2/25.2 | 0.0 |
| Wan2.1-Fun-Control (1.565B) | CVM-Qwen | 1/4 | 0.125 | 0.500 (1) | 0/4 | 0.500 (1) | 0.500 | 1.000 | 0.375 (1) | 1.00 | 99.9 | 104.3 | 20.2/25.2 | 524.4 |
| Wan2.1-Fun-Control (1.565B) | Frozen BAM v4.2 | 4/4 | 0.836 | 0.836 (4) | 3/4 | 0.883 (4) | 0.836 | 0.453 | 0.516 (4) | 1.75 | 99.0 | 105.1 | 20.2/25.2 | 56.2 |
| EdenLive 5B RGB (5.012B) | CVM-Qwen | 1/4 | 0.086 | 0.344 (1) | 0/4 | 0.344 (1) | 0.344 | 1.000 | 0.312 (1) | 1.00 | 18.9 | 26.5 | 38.4/43.7 | 524.4 |
| EdenLive 5B RGB (5.012B) | Frozen BAM v4.2 | 4/4 | 0.266 | 0.266 (4) | 1/4 | 0.266 (4) | 0.266 | 0.297 | 0.188 (4) | 0.25 | 21.0 | 28.8 | 38.4/43.7 | 56.2 |

### Paired differences within each renderer (BAM minus comparator)
| Scope | Renderer | Comparator | Objective Δ [95% CI]; W/T/L | Strict rate Δ | Appearance Δ | Nature Δ |
|---|---|---|---|---|---|---|
| all12 | h3 | cvm | +0.233 [+0.051, +0.430]; 7/1/4 (n=12) | +0.250 [+0.000, +0.500]; 3/9/0 (n=12) | +0.250 [+0.056, +0.417]; 7/0/2 (n=9) | +1.000 [+0.333, +1.667]; 6/2/1 (n=9) |
| all12 | h3 | pure | +0.143 [-0.049, +0.341]; 9/0/3 (n=12) | +0.250 [-0.083, +0.583]; 4/7/1 (n=12) | -0.234 [-0.411, -0.068]; 2/2/8 (n=12) | -1.167 [-2.000, -0.333]; 2/2/8 (n=12) |
| all12 | wan | cvm | +0.248 [+0.013, +0.510]; 7/1/4 (n=12) | +0.333 [+0.083, +0.583]; 4/8/0 (n=12) | +0.000 [-0.118, +0.111]; 5/1/3 (n=9) | +0.111 [-0.333, +0.556]; 3/4/2 (n=9) |
| all12 | wan | pure | +0.364 [+0.173, +0.565]; 9/1/2 (n=12) | +0.500 [+0.083, +0.833]; 7/4/1 (n=12) | -0.167 [-0.292, -0.052]; 2/3/7 (n=12) | -0.750 [-1.333, -0.250]; 1/4/7 (n=12) |
| all12 | eden | cvm | +0.198 [+0.010, +0.408]; 5/4/3 (n=12) | +0.417 [+0.167, +0.667]; 5/7/0 (n=12) | -0.083 [-0.146, -0.021]; 0/5/4 (n=9) | -0.444 [-0.778, -0.111]; 0/5/4 (n=9) |
| common9 | h3 | cvm | +0.124 [-0.053, +0.337]; 4/1/4 (n=9) | +0.222 [+0.000, +0.556]; 2/7/0 (n=9) | +0.250 [+0.056, +0.417]; 7/0/2 (n=9) | +1.000 [+0.333, +1.667]; 6/2/1 (n=9) |
| common9 | h3 | pure | +0.225 [+0.033, +0.440]; 8/0/1 (n=9) | +0.444 [+0.111, +0.778]; 4/5/0 (n=9) | -0.312 [-0.507, -0.111]; 1/1/7 (n=9) | -1.556 [-2.444, -0.667]; 1/1/7 (n=9) |
| common9 | wan | cvm | +0.019 [-0.103, +0.182]; 4/1/4 (n=9) | +0.111 [+0.000, +0.333]; 1/8/0 (n=9) | +0.000 [-0.118, +0.111]; 5/1/3 (n=9) | +0.111 [-0.333, +0.556]; 3/4/2 (n=9) |
| common9 | wan | pure | +0.229 [+0.053, +0.411]; 6/1/2 (n=9) | +0.333 [-0.111, +0.778]; 4/4/1 (n=9) | -0.174 [-0.333, -0.021]; 2/2/5 (n=9) | -0.778 [-1.556, -0.111]; 1/3/5 (n=9) |
| common9 | eden | cvm | +0.153 [-0.033, +0.345]; 4/2/3 (n=9) | +0.444 [+0.111, +0.778]; 4/5/0 (n=9) | -0.083 [-0.146, -0.021]; 0/5/4 (n=9) | -0.444 [-0.778, -0.111]; 0/5/4 (n=9) |

### Renderer cost and conditioning diagnostics
| Renderer | Arm | mean inference s | mean service s | mean model load s | max torch reserved GiB | max NVML GiB | Depth CPU s (incl QA/encode) | RGB MAE | pixels within10 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| h3 | pure | 76.2 | 86.9 | NA | NA | NA | NA | NA | NA |
| h3 | cvm | 240.0 | 318.4 | NA | NA | NA | NA | NA | NA |
| h3 | bam | 241.7 | 317.0 | NA | NA | NA | NA | NA | NA |
| wan | pure | 98.9 | 103.5 | 61.3 | 25.3 | 26.0 | NA | NA | NA |
| wan | cvm | 99.9 | 107.1 | 60.4 | 25.3 | 26.0 | 19.7 | 85.35 | 0.006 |
| wan | bam | 99.6 | 104.8 | 61.7 | 25.3 | 26.0 | 16.7 | 65.89 | 0.007 |
| eden | cvm | 20.4 | 33.9 | 20.7 | 43.7 | 44.4 | NA | 5.04 | 0.889 |
| eden | bam | 20.6 | 30.6 | 18.0 | 43.7 | 44.4 | NA | 2.51 | 0.970 |

- Frozen Holdout known coding compression = 11.18× (same coding costs across all backbones, no duplicate billed calls). Known input+output sum, cached/reasoning subsets remain inherited from P16. New coding calls/tokens = 0. CVM includes all three real coding failures; historical unknown-usage attempts remain unknown.
- Native inference timing differs by adapter: Wan 50-step pipeline incl decode; Eden engine.generate; H3 historical generation phase. Service not queue wait; Eden excludes measured model loading, Wan resident weights. Max VRAM is measured per-worker torch peak; NVML sampled physical card memory separately, historical unavailable fields NA. Depth CPU timings include replay+RGB QA and lossless encode; Eden first-frame extraction is CPU preprocessing not timed separately.
- RGB MAE / close-pixel diagnostic repeats P7 normalized-time samples (8 frames at 320×184) against the original proxy. Low MAE/high close-pixel fraction indicates proxy appearance carryover, not evidence of realistic video synthesis or physical correctness. This is especially important when interpreting Eden's strong structural scores.

## B2. P17 controlled source-fidelity ablation on EdenLive vs H3
| Arm | CPU seconds (same bytes) | ratio vs A0 | Eden objective | Eden strict | Eden App | Eden Nat | H3 objective | H3 strict | H3 App | H3 Nat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A0_base | 3.93 | 1.00× | 0.459 | 7/12 | 0.182 | 0.25 | 0.615 | 10/12 | 0.531 | 1.75 |
| A1_pbr | 8.29 | 2.17× | 0.443 | 7/12 | 0.203 | 0.25 | 0.657 | 10/12 | 0.589 | 2.08 |
| A2_shadow2048 | 7.88 | 2.01× | 0.479 | 7/12 | 0.198 | 0.33 | 0.639 | 8/12 | 0.547 | 1.75 |
| A3_tex_fg | 5.05 | 1.27× | 0.505 | 8/12 | 0.182 | 0.25 | 0.649 | 10/12 | 0.464 | 1.42 |
| A5_low_contrast | 3.95 | 1.00× | 0.544 | 8/12 | 0.062 | 0.00 | 0.636 | 10/12 | 0.688 | 2.50 |

### Paired scene bootstrap vs A0
| Renderer | Factor | Objective Δ [95% CI]; W/T/L | Appearance Δ | Naturalness Δ | Strict rate Δ | CPU s Δ |
|---|---|---|---|---|---|---|
| h3 | A1_pbr | +0.042 [-0.001, +0.106]; 6/5/1 (n=12) | +0.057 [-0.005, +0.130]; 4/7/1 (n=12) | +0.333 [+0.083, +0.583]; 4/8/0 (n=12) | +0.000 [+0.000, +0.000]; 0/12/0 (n=12) | +4.362 [+3.692, +5.115]; 12/0/0 (n=12) |
| h3 | A2_shadow2048 | +0.024 [-0.065, +0.150]; 2/4/6 (n=12) | +0.016 [-0.036, +0.078]; 2/7/3 (n=12) | +0.000 [-0.250, +0.250]; 1/10/1 (n=12) | -0.167 [-0.417, +0.000]; 0/10/2 (n=12) | +3.953 [+3.191, +4.649]; 12/0/0 (n=12) |
| h3 | A3_tex_fg | +0.034 [-0.115, +0.202]; 4/4/4 (n=12) | -0.068 [-0.146, +0.005]; 2/3/7 (n=12) | -0.333 [-0.583, -0.083]; 0/8/4 (n=12) | +0.000 [-0.250, +0.250]; 1/10/1 (n=12) | +1.122 [+0.564, +1.843]; 10/0/2 (n=12) |
| h3 | A5_low_contrast | +0.021 [-0.161, +0.203]; 5/1/6 (n=12) | +0.156 [+0.005, +0.349]; 5/6/1 (n=12) | +0.750 [+0.167, +1.500]; 4/8/0 (n=12) | +0.000 [-0.250, +0.250]; 1/10/1 (n=12) | +0.018 [-0.449, +0.465]; 7/0/5 (n=12) |
| eden | A1_pbr | -0.016 [-0.047, +0.001]; 2/7/3 (n=12) | +0.021 [-0.016, +0.062]; 4/7/1 (n=12) | +0.000 [-0.250, +0.250]; 1/10/1 (n=12) | +0.000 [+0.000, +0.000]; 0/12/0 (n=12) | +4.362 [+3.692, +5.115]; 12/0/0 (n=12) |
| eden | A2_shadow2048 | +0.020 [-0.047, +0.109]; 2/5/5 (n=12) | +0.016 [+0.000, +0.047]; 1/11/0 (n=12) | +0.083 [+0.000, +0.250]; 1/11/0 (n=12) | +0.000 [+0.000, +0.000]; 0/12/0 (n=12) | +3.953 [+3.191, +4.649]; 12/0/0 (n=12) |
| eden | A3_tex_fg | +0.047 [-0.001, +0.141]; 3/7/2 (n=12) | +0.000 [+0.000, +0.000]; 0/12/0 (n=12) | +0.000 [+0.000, +0.000]; 0/12/0 (n=12) | +0.083 [+0.000, +0.250]; 1/11/0 (n=12) | +1.122 [+0.564, +1.843]; 10/0/2 (n=12) |
| eden | A5_low_contrast | +0.085 [-0.017, +0.250]; 4/5/3 (n=12) | -0.120 [-0.177, -0.068]; 0/4/8 (n=12) | -0.250 [-0.500, +0.000]; 0/9/3 (n=12) | +0.083 [+0.000, +0.250]; 1/11/0 (n=12) | +0.018 [-0.449, +0.465]; 7/0/5 (n=12) |

### Insight 1 falsification check
- h3 A1_pbr: +0.042 [-0.001, +0.106]; 6/5/1 (n=12) — interval crosses zero: no reliable gain; not an equivalence proof.
- h3 A2_shadow2048: +0.024 [-0.065, +0.150]; 2/4/6 (n=12) — interval crosses zero: no reliable gain; not an equivalence proof.
- eden A1_pbr: -0.016 [-0.047, +0.001]; 2/7/3 (n=12) — interval crosses zero: no reliable gain; not an equivalence proof.
- eden A2_shadow2048: +0.020 [-0.047, +0.109]; 2/5/5 (n=12) — interval crosses zero: no reliable gain; not an equivalence proof.

### Appearance carryover: Eden vs source RGB, every factor
| Arm | RGB MAE /255 | close-pixel fraction |
|---|---:|---:|
| A0_base | 2.58 | 0.968 |
| A1_pbr | 2.33 | 0.970 |
| A2_shadow2048 | 2.68 | 0.964 |
| A3_tex_fg | 2.58 | 0.968 |
| A5_low_contrast | 1.82 | 0.984 |

## Boundaries and visual audit
- Native renderers have different checkpoints, control modalities, temporal/spatial resolutions, VAE and scheduling. This validates reuse of procedural state and testing the source-input fidelity tradeoff, not identical latent low-pass laws or guaranteed structural/appearance improvement for every backbone.
- P7 metric depth encodes the visible nearest geometric surfaces using double-sided mesh rasterization, not RGB shading/identity colors. It cannot transmit textual/material identity by itself; occlusion and fine temporal changes can be lost. Actual source replay was checked; perfect RGB parity is not proof of renderer conditioning effectiveness.
- Eden uses a mandatory first frame from each input proxy; visual copy/CG retention must be disclosed, and no independent Eden text-only baseline is available under the frozen checkpoint. Do not count low-appearance proxy-like outputs as photorealism evidence.
- Medium detector scores can favor simple or visibly colored proxies; report blind VLM task/Appearance and naturalness alongside objective. Single seed on these new renderer arms, n=12 per cohort; multiple seeds were tested only for H3 in P18. P17 12 scenes overlap six of P16 Holdout: these two experiments must not be pooled as independent tasks.
- Real decoded frame figures and prescore temporal review sheets accompanying the report. No valid sample selected or rerendered by score. Any technical recovery explicitly preserved in receipts.

## Completion and artifacts
- 114/114 new videos, 456/456 frozen evaluations. 5 smoke video samples are reused in the 114. Zero new Coding. Source and exact active weight SHA verified: 3856 historical files, 54 model/config files.
- GPU cleanup PASS; all owned process identities gone True; no foreign process signaled True. Release physical zero by card: {'1': False, '2': False, '3': False, '4': True, '5': False, '7': True}.
- Figures: `p19_cross_renderer_holdout_grid.png`, `p19_eden_insight1_ablation.png`.
- Full per-task records in `p19_per_task.csv` and `p19_summary.json`.

## Final CPU-only audit and paper-claim interpretation

- **Open-weight generality:** the same byte-frozen coding outputs transfer to the 1.565B Fun checkpoint without new LLM calls or a new IR. Compared with its own native no-control arm, BAM + depth improves objective by +0.364, paired task CI [+0.173,+0.565] (4/12 → 10/12 strict), although Appearance falls from 0.719 to 0.552. Against CVM, all-12 delivery-adjusted gain +0.248 (CI [+0.013,+0.510]); common-9 gain only +0.019 (CI [-0.103,+0.182]). The latter is not a resolved superiority claim. Compared with frozen H3, native formats/modalities differ; do not rank parameter efficiency from uncontrolled absolute scores.
- **Eden RGB transfer:** all-12 +0.198 (CI [+0.010,+0.408]), 4/12 → 9/12 strict vs CVM. Common-9 +0.153 (CI [-0.033,+0.345]) and strict 4/9 → 8/9 (paired strict-rate CI [+0.111,+0.778]). Crucial negative: common-9 independent VLM task score decreases 0.993 → 0.528, and appearance decreases 0.250 → 0.167 (paired CI [-0.146,-0.021]). RGB carryover (97.0% close pixels for BAM, 88.9% CVM) plus real images establish that the selected Eden checkpoint tends to preserve the RGB draft with limited appearance reconstruction. It is a third independent control-preservation test, not a third successful photorealistic rendering result.
- **Insight 1 replication:** PBR and 2048px shadows increase preexisting measured CPU cost ~2.17x and ~2.01x. On Eden, PBR Δ=-0.016 (CI [-0.047,+0.001]), shadow Δ=+0.020 (CI [-0.047,+0.109]); both retain 7/12 strict. H3 corresponding Δ=+0.042 and +0.024 with CIs crossing zero. Evidence supports lack of *reliable* structural returns at these settings, not zero causal effect or statistical equivalence. A5 is genuinely renderer-dependent: H3 appearance improves +0.156 (CI [+0.005,+0.349]); Eden appearance falls -0.120 (CI [-0.177,-0.068]) while original objective point mean rises. Do not claim low contrast invariably reduces objective scores.
- **Metric disagreement / failure audit:** Wan's 3-panda and 2-motorcycle count successes still have weak identity/action detail; Eden BAM elephant and vending-machine scenes score highly on spatial detector despite schematic identities. Detailed actual-frame notes for all 24 task/cohort rows and all 114 videos: `p19_visual_audit.md`. Do not treat detector scores as broad semantics; retain independent blind review and appearance.
- **Integrity and resource use:** all 21 depth controls passed; max per-frame source RGB MAE against frozen compressed original 1.931/255, max before/after metric hook 0.000. Same P7 view-Z depth shader and [2,85] near-white mapping. All 114 new video hashes and 456 evaluation links reverified. Model checkpoints SHA-verified before and after the run. All stage-owned PID identities gone; leased cards immediately yield to actual external PIDs. At final cleanup only GPU 4 and 7 were physically zero because others had foreign jobs; no external job was signaled. No requirement to wait for someone else's workload to stop. Visual figure corrected only for label spacing and CPU bootstrap bars; original automatic seal retained in revision plus audit hashes.
