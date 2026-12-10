# P18 — Hard-8 CVM parity & 3-seed unseen downstream robustness

## Scope and immutable contract
- Exactly 8 new Hard coding attempts with byte-identical P9 36-file harness, 60-turn budget, Qwen3.8-27B; no Hard CVM benchmark answers in coding input. Legacy Medium admission tag is metadata only; Hard evaluation uses true VGIF/PhyGen labels.
- Exactly 12 frozen Holdout tasks, coding once in P16. Two additional independent downstream seeds (1024, 2027) reuse all 21 delivered P16 proxies and the three explicit failed CVM Count cases. Seed 42 is reused, not regenerated. Each new seed regenerates native Pure20 and uses the corresponding same-seed Full20 mosaic for both coding arms. Fixed 20-step/keep=5; style all 20 steps. All failure slots retained.
- Cost columns count known provider input + output (cached/reasoning subsets, not double-counted). Failed coding incurs real cost. Unknown usage / rejected calls disclosed; no imputation. Deployment coding cost repeated across seed slots for comparison, but P18 actual Holdout coding expenditure is zero. Service combines measured component intervals, not queue wait. Historic timing scope and missing style CPU time stay visible; no throughput claim from different shared-card configurations.
- Original Medium detector score remains the primary non-VLM endpoint; Hard uses the frozen Qwen VGIF/ST-DAG or adapted PhyGen three-stage protocol. Mixed-task aggregate is descriptive only. Bootstrap unit is task, keeping all seeds within the same task cluster. 10,000 unstratified paired resamples, percentile 95% CI, fixed RNG 42. Strict fail/missing coding = 0; appearance and naturalness conditional on delivery/valid judgment.

## A. Hard-8 and complete seed-42 paper benchmark

### Hard8
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 8/8 | 0.512 | 0.512 (8) | 0/8 | 0.844 (8) | 3.12 | 0.0 | 0.0 | 108.6 (8) | 20.0 |
| CVM-Qwen + Full20 | 8/8 | 0.572 | 0.572 (8) | 1/8 | 0.664 (8) | 2.38 | 448.6 | 2192.8 | 2638.0 (8) | 40.0 |
| Frozen v4.2 + Full20 | 8/8 | 0.463 | 0.463 (8) | 0/8 | 0.695 (8) | 2.62 | 53.3 | 1125.8 | 1561.9 (8) | 40.0 |
| Fork + v4.2 + Draft | 8/8 | 0.512 | 0.512 (8) | 0/8 | 0.711 (8) | 2.88 | 50.0 | 1072.4 | 1432.1 (8) | 29.0 |

### VGIF
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 4/4 | 0.691 | 0.691 (4) | 0/4 | 0.859 (4) | 3.25 | 0.0 | 0.0 | 108.5 (4) | 20.0 |
| CVM-Qwen + Full20 | 4/4 | 0.643 | 0.643 (4) | 0/4 | 0.578 (4) | 2.25 | 586.6 | 3510.4 | 3953.0 (4) | 40.0 |
| Frozen v4.2 + Full20 | 4/4 | 0.676 | 0.676 (4) | 0/4 | 0.906 (4) | 3.50 | 65.8 | 1401.7 | 1838.1 (4) | 40.0 |
| Fork + v4.2 + Draft | 4/4 | 0.608 | 0.608 (4) | 0/4 | 0.875 (4) | 3.50 | 65.8 | 1401.7 | 1796.1 (4) | 30.0 |

### PhyGen
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 4/4 | 0.333 | 0.333 (4) | 0/4 | 0.828 (4) | 3.00 | 0.0 | 0.0 | 108.7 (4) | 20.0 |
| CVM-Qwen + Full20 | 4/4 | 0.500 | 0.500 (4) | 1/4 | 0.750 (4) | 2.50 | 310.6 | 875.2 | 1323.0 (4) | 40.0 |
| Frozen v4.2 + Full20 | 4/4 | 0.250 | 0.250 (4) | 0/4 | 0.484 (4) | 1.75 | 40.8 | 849.9 | 1285.6 (4) | 40.0 |
| Fork + v4.2 + Draft | 4/4 | 0.417 | 0.417 (4) | 0/4 | 0.547 (4) | 2.25 | 34.3 | 743.0 | 1068.1 (4) | 28.0 |

### Dev20
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 20/20 | 0.379 | 0.379 (20) | 3/20 | 0.916 (20) | 3.60 | 0.0 | 0.0 | 108.6 (20) | 20.0 |
| CVM-Qwen + Full20 | 19/20 | 0.612 | 0.645 (19) | 9/20 | 0.549 (19) | 2.00 | 472.9 | 1956.6 | 2237.8 (19) | 39.0 |
| Frozen v4.2 + Full20 | 20/20 | 0.614 | 0.614 (20) | 11/20 | 0.616 (20) | 2.20 | 41.3 | 792.5 | 1230.0 (20) | 40.0 |
| Fork + v4.2 + Draft | 20/20 | 0.452 | 0.452 (20) | 6/20 | 0.669 (20) | 2.55 | 37.0 | 722.6 | 1067.7 (20) | 28.8 |

### Dev12
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 12/12 | 0.291 | 0.291 (12) | 3/12 | 0.964 (12) | 3.92 | 0.0 | 0.0 | 108.6 (12) | 20.0 |
| CVM-Qwen + Full20 | 11/12 | 0.640 | 0.698 (11) | 8/12 | 0.466 (11) | 1.73 | 489.1 | 1799.2 | 1946.7 (11) | 38.3 |
| Frozen v4.2 + Full20 | 12/12 | 0.714 | 0.714 (12) | 11/12 | 0.562 (12) | 1.92 | 33.3 | 570.3 | 1008.8 (12) | 40.0 |
| Fork + v4.2 + Draft | 12/12 | 0.412 | 0.412 (12) | 6/12 | 0.641 (12) | 2.33 | 28.2 | 489.4 | 824.8 (12) | 28.7 |

### Holdout12
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 12/12 | 0.526 | 0.526 (12) | 6/12 | 0.922 (12) | 3.67 | 0.0 | 0.0 | 86.9 (12) | 20.0 |
| CVM-Qwen + Full20 | 9/12 | 0.435 | 0.581 (9) | 6/12 | 0.354 (9) | 1.11 | 445.4 | 1254.3 | 1648.2 (9) | 35.0 |
| Frozen v4.2 + Full20 | 12/12 | 0.669 | 0.669 (12) | 9/12 | 0.688 (12) | 2.50 | 39.8 | 667.6 | 1072.1 (12) | 40.0 |
| Fork + v4.2 + Draft | 12/12 | 0.641 | 0.641 (12) | 9/12 | 0.833 (12) | 3.25 | 16.3 | 307.2 | 528.4 (12) | 25.3 |

### Medium24
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 24/24 | 0.408 | 0.408 (24) | 9/24 | 0.943 (24) | 3.79 | 0.0 | 0.0 | 97.8 (24) | 20.0 |
| CVM-Qwen + Full20 | 20/24 | 0.538 | 0.645 (20) | 14/24 | 0.416 (20) | 1.45 | 467.3 | 1526.7 | 1812.4 (20) | 36.7 |
| Frozen v4.2 + Full20 | 24/24 | 0.691 | 0.691 (24) | 20/24 | 0.625 (24) | 2.21 | 36.6 | 619.0 | 1040.5 (24) | 40.0 |
| Fork + v4.2 + Draft | 24/24 | 0.527 | 0.527 (24) | 15/24 | 0.737 (24) | 2.79 | 22.3 | 398.3 | 676.6 (24) | 27.0 |

### Full32
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 32/32 | 0.434 | 0.434 (32) | 9/32 | 0.918 (32) | 3.62 | 0.0 | 0.0 | 100.5 (32) | 20.0 |
| CVM-Qwen + Full20 | 28/32 | 0.546 | 0.624 (28) | 15/32 | 0.487 (28) | 1.71 | 462.6 | 1693.3 | 2048.3 (28) | 37.5 |
| Frozen v4.2 + Full20 | 32/32 | 0.634 | 0.634 (32) | 20/32 | 0.643 (32) | 2.31 | 40.8 | 745.7 | 1170.8 (32) | 40.0 |
| Fork + v4.2 + Draft | 32/32 | 0.523 | 0.523 (32) | 15/32 | 0.730 (32) | 2.81 | 29.2 | 566.8 | 865.5 (32) | 27.5 |

### Spatial
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 8/8 | 0.717 | 0.717 (8) | 6/8 | 0.984 (8) | 4.00 | 0.0 | 0.0 | 98.1 (8) | 20.0 |
| CVM-Qwen + Full20 | 8/8 | 0.997 | 0.997 (8) | 8/8 | 0.289 (8) | 0.88 | 447.0 | 1461.2 | 1856.3 (8) | 40.0 |
| Frozen v4.2 + Full20 | 8/8 | 0.984 | 0.984 (8) | 8/8 | 0.430 (8) | 1.25 | 27.0 | 395.4 | 811.2 (8) | 40.0 |
| Fork + v4.2 + Draft | 8/8 | 0.864 | 0.864 (8) | 7/8 | 0.844 (8) | 3.25 | 9.7 | 151.9 | 361.8 (8) | 25.0 |

### Motion
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 8/8 | 0.067 | 0.067 (8) | 1/8 | 0.906 (8) | 3.62 | 0.0 | 0.0 | 97.5 (8) | 20.0 |
| CVM-Qwen + Full20 | 8/8 | 0.366 | 0.366 (8) | 5/8 | 0.438 (8) | 1.50 | 428.3 | 1314.0 | 1714.7 (8) | 40.0 |
| Frozen v4.2 + Full20 | 8/8 | 0.406 | 0.406 (8) | 8/8 | 0.711 (8) | 2.62 | 36.5 | 609.2 | 1035.4 (8) | 40.0 |
| Fork + v4.2 + Draft | 8/8 | 0.122 | 0.122 (8) | 5/8 | 0.602 (8) | 2.25 | 27.9 | 507.6 | 819.8 (8) | 28.0 |

### Count
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 8/8 | 0.441 | 0.441 (8) | 2/8 | 0.938 (8) | 3.75 | 0.0 | 0.0 | 97.7 (8) | 20.0 |
| CVM-Qwen + Full20 | 4/8 | 0.250 | 0.500 (4) | 1/8 | 0.625 (4) | 2.50 | 526.5 | 1805.1 | 1919.8 (4) | 30.0 |
| Frozen v4.2 + Full20 | 8/8 | 0.684 | 0.684 (8) | 4/8 | 0.734 (8) | 2.75 | 46.2 | 852.3 | 1274.8 (8) | 40.0 |
| Fork + v4.2 + Draft | 8/8 | 0.594 | 0.594 (8) | 3/8 | 0.766 (8) | 2.88 | 29.2 | 535.4 | 848.2 (8) | 28.0 |

### Hard-8 per-task results
| Task | Pure task | CVM task / coding | v4.2 task | Full system task | CVM known tokens | CVM active s | CVM turns / edits / other | Unknown core usage |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| vg_sample_0141 | 0.817 | 0.783 / PASS | 0.733 | 0.742 | 533,738 | 1987.0 | 21/8/13 | 0 |
| vg_sample_0167 | 0.787 | 0.703 / PASS | 0.757 | 0.468 | 612,195 | 4474.0 | 18/7/11 | 0 |
| vg_sample_0161 | 0.504 | 0.529 / PASS | 0.671 | 0.646 | 746,845 | 5556.5 | 20/11/9 | 0 |
| vg_sample_0085 | 0.658 | 0.558 / PASS | 0.542 | 0.575 | 453,749 | 2024.0 | 16/6/10 | 0 |
| phy_004 | 0.333 | 0.333 / PASS | 0.333 | 0.667 | 259,119 | 713.7 | 16/5/11 | 0 |
| phy_026 | 0.333 | 0.333 / PASS | 0.000 | 0.333 | 417,466 | 969.2 | 60/6/54 | 39 |
| phy_133 | 0.000 | 0.333 / PASS | 0.000 | 0.000 | 286,738 | 1071.9 | 17/2/15 | 0 |
| phy_008 | 0.667 | 1.000 / PASS | 0.667 | 0.667 | 279,124 | 746.2 | 22/7/15 | 0 |

### Paired primary task-score deltas at seed 42 (new − baseline; CI; W/T/L)
| Scope | BAM−CVM all | BAM−CVM common valid | BAM−Pure | Full system−CVM | Full system−Pure |
|---|---|---|---|---|---|
| Hard8 | -0.109 [-0.243, 0.015]; 2/1/5 (n=8) | -0.109 [-0.243, 0.015]; 2/1/5 (n=8) | -0.049 [-0.148, 0.038]; 1/3/4 (n=8) | -0.059 [-0.204, 0.095]; 3/1/4 (n=8) | -0.000 [-0.120, 0.122]; 2/3/3 (n=8) |
| VGIF | 0.033 [-0.033, 0.103]; 2/0/2 (n=4) | 0.033 [-0.033, 0.103]; 2/0/2 (n=4) | -0.015 [-0.100, 0.105]; 1/0/3 (n=4) | -0.036 [-0.172, 0.078]; 2/0/2 (n=4) | -0.084 [-0.258, 0.086]; 1/0/3 (n=4) |
| PhyGen | -0.250 [-0.333, -0.083]; 0/1/3 (n=4) | -0.250 [-0.333, -0.083]; 0/1/3 (n=4) | -0.083 [-0.250, 0.000]; 0/3/1 (n=4) | -0.083 [-0.333, 0.167]; 1/1/2 (n=4) | 0.083 [0.000, 0.250]; 1/3/0 (n=4) |
| Dev20 | 0.001 [-0.157, 0.176]; 5/3/12 (n=20) | -0.038 [-0.187, 0.127]; 4/3/12 (n=19) | 0.234 [0.076, 0.406]; 11/3/6 (n=20) | -0.160 [-0.297, -0.022]; 4/3/13 (n=20) | 0.073 [-0.017, 0.168]; 8/7/5 (n=20) |
| Medium24 | 0.154 [-0.013, 0.316]; 10/3/11 (n=24) | 0.063 [-0.100, 0.232]; 6/3/11 (n=20) | 0.283 [0.129, 0.437]; 19/0/5 (n=24) | -0.011 [-0.190, 0.186]; 5/4/15 (n=24) | 0.118 [0.017, 0.236]; 9/11/4 (n=24) |
| Full32 | 0.088 [-0.043, 0.224]; 12/4/16 (n=32) | 0.014 [-0.112, 0.145]; 8/4/16 (n=28) | 0.200 [0.076, 0.333]; 20/3/9 (n=32) | -0.023 [-0.161, 0.128]; 8/5/19 (n=32) | 0.089 [0.005, 0.187]; 11/14/7 (n=32) |

### Coding cost & latency receipts (Hard-8)
| Task | Input | Cached input | Output | Reasoning | Calls | LLM union s | CPU render union s | Other s | Failure / note |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| vg_sample_0141 | 494554 | 0 | 39184 | 8749 | 21 | 1905.5 | 80.5 | 0.9 | Delivered |
| vg_sample_0167 | 516155 | 0 | 96040 | 20177 | 19 | 4401.9 | 71.3 | 0.8 | Delivered |
| vg_sample_0161 | 628548 | 0 | 118297 | 39978 | 21 | 5449.2 | 106.6 | 0.7 | Delivered |
| vg_sample_0085 | 413207 | 0 | 40542 | 9095 | 16 | 1952.5 | 70.6 | 0.8 | Delivered |
| phy_004 | 246399 | 0 | 12720 | 6054 | 16 | 623.4 | 89.5 | 0.7 | Delivered |
| phy_026 | 399699 | 0 | 17767 | 5597 | 60 | 875.3 | 91.7 | 2.2 | Delivered |
| phy_133 | 266321 | 0 | 20417 | 9559 | 17 | 981.5 | 89.6 | 0.8 | Delivered |
| phy_008 | 265294 | 0 | 13830 | 7254 | 22 | 657.9 | 87.5 | 0.8 | Delivered |

## B. Unseen Holdout-12 — 3-seed downstream robustness

### all12 — 12 frozen task identities

#### Seed 42 (P16 frozen)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 12/12 | 0.526 | 0.526 (12) | 6/12 | 0.922 (12) | 3.67 | 0.0 | 0.0 | 86.9 (12) | 20.0 |
| CVM-Qwen + Full20 | 9/12 | 0.435 | 0.581 (9) | 6/12 | 0.354 (9) | 1.11 | 445.4 | 1254.3 | 1648.2 (9) | 35.0 |
| Frozen v4.2 + Full20 | 12/12 | 0.669 | 0.669 (12) | 9/12 | 0.688 (12) | 2.50 | 39.8 | 667.6 | 1072.1 (12) | 40.0 |

#### Seed 1024 (new P18)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 12/12 | 0.507 | 0.507 (12) | 6/12 | 0.938 (12) | 3.67 | 0.0 | 0.0 | 118.8 (12) | 20.0 |
| CVM-Qwen + Full20 | 9/12 | 0.479 | 0.639 (9) | 6/12 | 0.479 (9) | 1.67 | 445.4 | 1254.3 | 1675.2 (9) | 35.0 |
| Frozen v4.2 + Full20 | 12/12 | 0.724 | 0.724 (12) | 7/12 | 0.734 (12) | 2.75 | 39.8 | 667.6 | 1115.1 (12) | 40.0 |

#### Seed 2027 (new P18)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 12/12 | 0.690 | 0.690 (12) | 8/12 | 0.979 (12) | 3.92 | 0.0 | 0.0 | 116.3 (12) | 20.0 |
| CVM-Qwen + Full20 | 9/12 | 0.516 | 0.688 (9) | 7/12 | 0.424 (9) | 1.44 | 445.4 | 1254.3 | 1674.0 (9) | 35.0 |
| Frozen v4.2 + Full20 | 12/12 | 0.671 | 0.671 (12) | 10/12 | 0.568 (12) | 2.00 | 39.8 | 667.6 | 1110.2 (12) | 40.0 |

#### Pooled 3 seeds
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 36/36 | 0.574 | 0.574 (36) | 20/36 | 0.946 (36) | 3.75 | 0.0 | 0.0 | 107.4 (36) | 20.0 |
| CVM-Qwen + Full20 | 27/36 | 0.477 | 0.636 (27) | 19/36 | 0.419 (27) | 1.41 | 445.4 | 1254.3 | 1665.8 (27) | 35.0 |
| Frozen v4.2 + Full20 | 36/36 | 0.688 | 0.688 (36) | 26/36 | 0.663 (36) | 2.42 | 39.8 | 667.6 | 1099.1 (36) | 40.0 |

| Method | Objective mean ± sample SD | Cluster 95% CI | Strict rate mean ± SD | Strict CI | Appearance mean ± SD | Appearance CI (task n) |
|---|---:|---:|---:|---:|---:|---:|
| Pure H3 | 0.574 ± 0.100 | [0.350, 0.785] | 0.556 ± 0.096 | [0.306, 0.806] | 0.946 ± 0.030 | [0.911, 0.976] (12) |
| CVM-Qwen + Full20 | 0.477 ± 0.040 | [0.225, 0.727] | 0.528 ± 0.048 | [0.250, 0.778] | 0.419 ± 0.063 | [0.354, 0.484] (9) |
| Frozen v4.2 + Full20 | 0.688 ± 0.031 | [0.537, 0.835] | 0.722 ± 0.127 | [0.500, 0.917] | 0.663 ± 0.086 | [0.587, 0.748] (12) |

| Comparator | Seed42 Δ | Seed1024 Δ | Seed2027 Δ | Cluster-pooled paired Δ objective | Pooled strict Δ | Pooled appearance Δ | Beats every seed? |
|---|---:|---:|---:|---|---|---|---|
| BAM − CVM-Qwen + Full20 | 0.233 | 0.245 | 0.155 | 0.211 [0.006, 0.429]; 6/1/5 (n=12) | 0.194 [-0.056, 0.472]; 3/7/2 (n=12) | 0.201 [0.123, 0.278]; 8/0/1 (n=9) | True |
| BAM − Pure H3 | 0.143 | 0.217 | -0.018 | 0.114 [-0.029, 0.255]; 9/0/3 (n=12) | 0.167 [-0.139, 0.472]; 5/5/2 (n=12) | -0.283 [-0.368, -0.194]; 1/0/11 (n=12) | False |

#### Frozen secondary evaluation means (valid records, not replacing original)
| Method | Calibrated (n) | Independent-box (n) | Blind VLM (n) | Naturalness (n) |
|---|---:|---:|---:|---:|
| Pure H3 | 0.657 (31) | 0.574 (36) | 0.858 (36) | 3.750 (36) |
| CVM-Qwen + Full20 | 0.687 (25) | 0.636 (27) | 0.970 (27) | 1.407 (27) |
| Frozen v4.2 + Full20 | 0.713 (35) | 0.688 (36) | 0.814 (36) | 2.417 (36) |

### common9 — 9 frozen task identities

#### Seed 42 (P16 frozen)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 9/9 | 0.479 | 0.479 (9) | 4/9 | 0.917 (9) | 3.67 | 0.0 | 0.0 | 87.0 (9) | 20.0 |
| CVM-Qwen + Full20 | 9/9 | 0.581 | 0.581 (9) | 6/9 | 0.354 (9) | 1.11 | 410.4 | 1242.3 | 1648.2 (9) | 40.0 |
| Frozen v4.2 + Full20 | 9/9 | 0.704 | 0.704 (9) | 8/9 | 0.604 (9) | 2.11 | 32.7 | 501.7 | 905.5 (9) | 40.0 |

#### Seed 1024 (new P18)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 9/9 | 0.496 | 0.496 (9) | 4/9 | 0.931 (9) | 3.67 | 0.0 | 0.0 | 115.9 (9) | 20.0 |
| CVM-Qwen + Full20 | 9/9 | 0.639 | 0.639 (9) | 6/9 | 0.479 (9) | 1.67 | 410.4 | 1242.3 | 1675.2 (9) | 40.0 |
| Frozen v4.2 + Full20 | 9/9 | 0.708 | 0.708 (9) | 6/9 | 0.674 (9) | 2.44 | 32.7 | 501.7 | 944.7 (9) | 40.0 |

#### Seed 2027 (new P18)
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 9/9 | 0.676 | 0.676 (9) | 6/9 | 0.979 (9) | 3.89 | 0.0 | 0.0 | 117.9 (9) | 20.0 |
| CVM-Qwen + Full20 | 9/9 | 0.688 | 0.688 (9) | 7/9 | 0.424 (9) | 1.44 | 410.4 | 1242.3 | 1674.0 (9) | 40.0 |
| Frozen v4.2 + Full20 | 9/9 | 0.721 | 0.721 (9) | 9/9 | 0.583 (9) | 2.00 | 32.7 | 501.7 | 942.7 (9) | 40.0 |

#### Pooled 3 seeds
| Method | Delivered | Objective all slots | Valid mean (n) | Strict | Appearance (n) | Nat /4 | Coding K tokens/slot | Coding s | Service s (valid known) | NFE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pure H3 | 27/27 | 0.550 | 0.550 (27) | 14/27 | 0.942 (27) | 3.74 | 0.0 | 0.0 | 106.9 (27) | 20.0 |
| CVM-Qwen + Full20 | 27/27 | 0.636 | 0.636 (27) | 19/27 | 0.419 (27) | 1.41 | 410.4 | 1242.3 | 1665.8 (27) | 40.0 |
| Frozen v4.2 + Full20 | 27/27 | 0.711 | 0.711 (27) | 23/27 | 0.620 (27) | 2.19 | 32.7 | 501.7 | 931.0 (27) | 40.0 |

| Method | Objective mean ± sample SD | Cluster 95% CI | Strict rate mean ± SD | Strict CI | Appearance mean ± SD | Appearance CI (task n) |
|---|---:|---:|---:|---:|---:|---:|
| Pure H3 | 0.550 ± 0.109 | [0.301, 0.787] | 0.519 ± 0.128 | [0.259, 0.778] | 0.942 ± 0.033 | [0.898, 0.979] (9) |
| CVM-Qwen + Full20 | 0.636 ± 0.054 | [0.373, 0.889] | 0.704 ± 0.064 | [0.407, 0.926] | 0.419 ± 0.063 | [0.354, 0.484] (9) |
| Frozen v4.2 + Full20 | 0.711 ± 0.009 | [0.523, 0.882] | 0.852 ± 0.170 | [0.704, 1.000] | 0.620 ± 0.047 | [0.546, 0.711] (9) |

| Comparator | Seed42 Δ | Seed1024 Δ | Seed2027 Δ | Cluster-pooled paired Δ objective | Pooled strict Δ | Pooled appearance Δ | Beats every seed? |
|---|---:|---:|---:|---|---|---|---|
| BAM − CVM-Qwen + Full20 | 0.124 | 0.070 | 0.033 | 0.075 [-0.111, 0.287]; 3/1/5 (n=9) | 0.148 [-0.111, 0.481]; 2/5/2 (n=9) | 0.201 [0.123, 0.278]; 8/0/1 (n=9) | True |
| BAM − Pure H3 | 0.225 | 0.213 | 0.045 | 0.161 [0.022, 0.313]; 7/0/2 (n=9) | 0.333 [0.037, 0.630]; 5/3/1 (n=9) | -0.322 [-0.403, -0.236]; 0/0/9 (n=9) | True |

#### Frozen secondary evaluation means (valid records, not replacing original)
| Method | Calibrated (n) | Independent-box (n) | Blind VLM (n) | Naturalness (n) |
|---|---:|---:|---:|---:|
| Pure H3 | 0.662 (22) | 0.550 (27) | 0.887 (27) | 3.741 (27) |
| CVM-Qwen + Full20 | 0.687 (25) | 0.636 (27) | 0.970 (27) | 1.407 (27) |
| Frozen v4.2 + Full20 | 0.738 (26) | 0.711 (27) | 0.861 (27) | 2.185 (27) |

### Interpretation and limitations
- A positive point difference at three fixed diffusion seeds is not proof of immunity to stochastic variability; coding itself, prompts, and evaluator models remain fixed. Dev data were used for design, and common-valid-9 is a selected delivery subset. Report all-12 and paired common-valid-9 separately.
- Seed 1024/2027 change both candidate diffusion noise and the associated Pure-derived mosaic. This is robustness of the *full downstream protocol with fixed code*, not a decomposition of conditioning seed vs denoising seed.
- Appearance is a blind VLM score rather than human perceptual ground truth. Hard evaluations are normalized adapted protocols, not original ensemble metrics. Cross-benchmark master averages are descriptive and must be accompanied by disaggregated results.
- No extra runs to rescue scores, no holdout coding retries, no altered rubric. Non-delivery and technical failures are explicit. Per-task, per-seed detailed outcomes and diagnostic records are in CSV and JSON.

### Provenance and cleanup
- Exact frozen P9 sources: 36; verified historical files: 748.
- H200 owned process cleanup: PASS; leased cards: [1, 2, 3, 4, 5, 7]; all own gone: True; foreign PIDs never signaled: True.
- New delivered Holdout output count: 66/66; new Hard CVM output count: 8/8; actual new score receipts: 280/280.
- Visual audit: actual decoded frame 62 in Hard figure; prescore frame strips for Hard and both new Holdout seeds. See separate human-visible failure notes if attached.

## Figures
- `artifacts/figures/p18_hard8_cvm_vs_v42.png`
- `artifacts/figures/p18_holdout_3seed_robustness.png`

## Post-seal CPU audit — scientific conclusions and negative results

- **Hard-8 parity closed:** CVM renders all 8/8 and beats standalone v4.2 on the Hard task score (0.572 vs 0.463); its only strict Hard pass is phy_008. VGIF favors v4.2 narrowly (0.676 vs 0.643) with better Appearance (0.906 vs 0.578), whereas PhyGen strongly favors CVM (0.500 vs 0.250). The Hard8 BAM−CVM paired score CI crosses zero; the four-case PhyGen paired interval is negative but very small n. Integrated Hard approximately matches Pure in task score, not CVM. Do not claim universal quality domination.
- **Complete seed-42 master32:** BAM mean known coding 40.8K vs CVM 462.6K, 11.35x compression; all32 task score 0.634 vs 0.546; valid-only CVM 0.624, paired common-valid 28 delta 0.014. The all32 paired CI crosses zero. This is a descriptive mixed-protocol result; Medium24 and Hard8 remain separate primary strata. Full system trades task score (0.523) for higher appearance (0.730) and lower mean service 865.5s, rather than improving every task. Cost coverage includes failed deliveries, while service means are valid-known only. Pure uses zero coding, not zero generation.
- **Three-seed unseen objective:** BAM beats CVM on every seed with both denominators. All-12 paired aggregate gain +0.211, task-cluster CI [+0.006, +0.429]. Common-9 gain +0.075, CI [-0.111, +0.287], not statistically resolved. No multiple-comparison adjustment; n=12/9 tasks, not 36/27 independent observations.
- **Pure robustness caveat:** on seed 2027, Pure all12=0.690 exceeds BAM=0.671; paired all12 aggregate BAM−Pure CI crosses zero. Common9 BAM−Pure remains positive on all 3 seeds, with positive aggregate clustered interval. The held-out fixed-code downstream mean is less variable for BAM (all12 sample SD 0.031) than CVM (0.040) and Pure (0.100), but this does not establish population-level robustness or independence of coding randomness.

### Visual failure mechanisms consistent with frozen scores (no causal claim)
- `tc_motion_0067`: BAM original 0.677/0.665/0.549, all three strict passes, while both Pure and CVM score 0 on all three seeds. Endpoint visibility and traversing the table are clearer in the coded strips, yet a seed-1024 mosaic backdrop persists. Objective success ≠ photographic quality.
- `tc_motion_0115`: CVM 0.322/0.948/0.764, BAM 0.053/0.752/0.124, all coded slots strict-pass under the frozen motion rule. Both often move left in the sampled frames; BAM also crops/zooms the actor, so continuous motion score and strict verdict differ. Do not reclassify detector scores from three frames.
- `tc_count_0070`: BAM 0.562/0.688/0.438 vs Pure 1.000/0.875/1.000. Seed-2027 BAM exhibits concrete tiled-mosaic copying; Pure usually keeps three legible pandas. The Count delivery advantage over CVM does not imply an advantage over Native on every count scene.
- `tc_count_0066`: BAM 0.312/0.625/0.125 vs Pure 0.000/0.000/0.188. Variable visibility/count and strong seed-2027 tiled-reference leakage. `tc_motion_0173`: extra balloon at seed2027 and a target partly absent early at seed1024.
- `phy_008`: CVM 1.000 strict pass vs 0.667 for all other arms; explicit bucket, water-surface placement and stable flotation are supported by the frozen multi-frame evaluator. `phy_133`: CVM 0.333 vs others 0; CVM still does not demonstrate shattering (adapted evaluator explicitly finds intact bottle). `phy_004/phy_026`: BAM checkerboard leakage and poor physical transfer. The complete 32 task-seed visual-strip audit is in `p18_prescore_visual_notes.md`.

### Provider cost integrity and shared GPU accounting
- Hard-8 actual known input+output 3,588,974 tokens over 192 attempts; all 39 missing-core-usage receipts are genuine HTTP 400 context-limit rejections on phy_026 (65,536 limit, 20,000 output reservation). That case reaches 60 turns but delivers its real proxy; no failed call's token usage fabricated. Two additional truncated-response calls lack reasoning breakdown; the known reasoning sum is a lower-bound reporting field.
- Master32 unknown core usage calls: Dev12 83, Holdout12 162, Hard8 39 (total 284). All 333 historical P9 per-call receipt hashes were reverified against the frozen ledger and their known token sums reconciled to P15. Do not interpret known-token compression as exact wall-clock bill or monetary savings.
- 19 foreign-occupancy yields during reference rendering; interrupted work retained as technical execution evidence, not new candidate draws. All leases in allowed set, zero private GPU contexts at seal, actual 0 MiB/0% verified on all six leased cards. Later foreign reoccupation is not a P18 residue.
- The additional CPU-only audit, input hash verification, per-task seed rows and qualitative observations were appended after the automatic generation/evaluation seal. No raw scores, historical inputs, or scientific arms were modified.
