# Stage P7.5 — H3 完整原帧参考图消融

- 状态：**COMPLETE**；新生成 8/8；旧三臂 24 条视频与评分只读复用，未重跑。
- 原 P6.5 固定 4 Medium + 4 Hard；冻结 B4 proxy、原 Prompt 与 color legend；H3 20 次更新、seed=42、keep=5、官方 STYLE_REFERENCE。前 5 步 image+video，后 15 步仅 image。
- 新图为冻结 Pure H3 第 62 帧（0-based，2.583s），960×544 原生解码 RGB 的无损 PNG；不做马赛克、模糊、裁剪或缩放。H3 内部 image() 处理与旧 style 臂一致。
- 完整帧可能带有错误语义/布局；这正是此消融需要检验的因素，不视为无泄漏的 style-only 条件。

## 四臂逐题配对（原评分冻结）
| Case | 难度 | 方法 | 原任务分 | 严格通过 | 校准分 | VLM | 外观 | 自然度 /4 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| tc_spatial_0103 | Medium | Pure H3 | 0.200 | ✗ | 0.200 | 0.438 | 0.938 | 4.0 |
| tc_spatial_0103 | Medium | No ref | 1.000 | ✓ | 1.000 | 0.875 | 0.000 | 0.0 |
| tc_spatial_0103 | Medium | Mosaic | 1.000 | ✓ | 1.000 | 0.938 | 0.312 | 1.0 |
| tc_spatial_0103 | Medium | Full frame | 0.237 | ✗ | 0.237 | 0.250 | 0.938 | 4.0 |
| tc_motion_0007 | Medium | Pure H3 | 0.000 | ✗ | NA | 1.000 | 1.000 | 4.0 |
| tc_motion_0007 | Medium | No ref | 0.139 | ✗ | NA | 1.000 | 0.562 | 2.0 |
| tc_motion_0007 | Medium | Mosaic | 0.136 | ✗ | NA | 1.000 | 0.562 | 2.0 |
| tc_motion_0007 | Medium | Full frame | 0.000 | ✗ | NA | 0.250 | 0.688 | 2.0 |
| tc_count_0190 | Medium | Pure H3 | 0.531 | ✗ | 0.531 | 1.000 | 0.938 | 4.0 |
| tc_count_0190 | Medium | No ref | 0.375 | ✗ | 0.375 | 1.000 | 0.500 | 2.0 |
| tc_count_0190 | Medium | Mosaic | 0.500 | ✗ | 0.500 | 1.000 | 0.500 | 2.0 |
| tc_count_0190 | Medium | Full frame | 0.094 | ✗ | 0.094 | 0.750 | 0.938 | 4.0 |
| tc_count_0109 | Medium | Pure H3 | 0.000 | ✗ | 0.000 | 0.750 | 1.000 | 4.0 |
| tc_count_0109 | Medium | No ref | 0.500 | ✗ | 0.500 | 0.562 | 0.125 | 0.0 |
| tc_count_0109 | Medium | Mosaic | 0.875 | ✓ | 1.000 | 1.000 | 0.875 | 3.0 |
| tc_count_0109 | Medium | Full frame | 1.000 | ✓ | 1.000 | 1.000 | 1.000 | 4.0 |
| vg_sample_0141 | Hard | Pure H3 | 0.817 | ✗ | NA | 0.817 | 0.812 | 3.0 |
| vg_sample_0141 | Hard | No ref | 0.525 | ✗ | NA | 0.525 | 1.000 | 4.0 |
| vg_sample_0141 | Hard | Mosaic | 0.717 | ✗ | NA | 0.717 | 1.000 | 4.0 |
| vg_sample_0141 | Hard | Full frame | 0.675 | ✗ | NA | 0.675 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | Pure H3 | 0.658 | ✗ | NA | 0.658 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | No ref | 0.525 | ✗ | NA | 0.525 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | Mosaic | 0.750 | ✗ | NA | 0.750 | 0.812 | 3.0 |
| vg_sample_0085 | Hard | Full frame | 0.725 | ✗ | NA | 0.725 | 0.812 | 3.0 |
| phy_133 | Hard | Pure H3 | 0.000 | ✗ | NA | 0.000 | 0.812 | 3.0 |
| phy_133 | Hard | No ref | 0.000 | ✗ | NA | 0.000 | 0.438 | 2.0 |
| phy_133 | Hard | Mosaic | 0.000 | ✗ | NA | 0.000 | 0.812 | 3.0 |
| phy_133 | Hard | Full frame | 0.000 | ✗ | NA | 0.000 | 0.812 | 3.0 |
| phy_008 | Hard | Pure H3 | 0.667 | ✗ | NA | 0.667 | 0.812 | 3.0 |
| phy_008 | Hard | No ref | 0.667 | ✗ | NA | 0.667 | 0.312 | 1.0 |
| phy_008 | Hard | Mosaic | 0.667 | ✗ | NA | 0.667 | 0.688 | 2.0 |
| phy_008 | Hard | Full frame | 0.667 | ✗ | NA | 0.667 | 0.812 | 3.0 |

## 分组均分（有效数 / 计划数）
| 子集 | 方法 | 出片 | 原任务分 | 通过 | 校准分 | VLM | 外观 | 自然度 /4 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | 4/4 | 0.183 (4/4) | 0/4 | 0.244 (3/4) | 0.797 (4/4) | 0.969 (4/4) | 4.0 (4/4) |
| Medium | No ref | 4/4 | 0.503 (4/4) | 1/4 | 0.625 (3/4) | 0.859 (4/4) | 0.297 (4/4) | 1.0 (4/4) |
| Medium | Mosaic | 4/4 | 0.628 (4/4) | 2/4 | 0.833 (3/4) | 0.984 (4/4) | 0.562 (4/4) | 2.0 (4/4) |
| Medium | Full frame | 4/4 | 0.333 (4/4) | 1/4 | 0.444 (3/4) | 0.562 (4/4) | 0.891 (4/4) | 3.5 (4/4) |
| Hard | Pure H3 | 4/4 | 0.535 (4/4) | 0/4 | NA (0/4) | 0.535 (4/4) | 0.812 (4/4) | 3.0 (4/4) |
| Hard | No ref | 4/4 | 0.429 (4/4) | 0/4 | NA (0/4) | 0.429 (4/4) | 0.641 (4/4) | 2.5 (4/4) |
| Hard | Mosaic | 4/4 | 0.533 (4/4) | 0/4 | NA (0/4) | 0.533 (4/4) | 0.828 (4/4) | 3.0 (4/4) |
| Hard | Full frame | 4/4 | 0.517 (4/4) | 0/4 | NA (0/4) | 0.517 (4/4) | 0.812 (4/4) | 3.0 (4/4) |
| All8 | Pure H3 | 8/8 | 0.359 (8/8) | 0/8 | 0.244 (3/8) | 0.666 (8/8) | 0.891 (8/8) | 3.5 (8/8) |
| All8 | No ref | 8/8 | 0.466 (8/8) | 1/8 | 0.625 (3/8) | 0.644 (8/8) | 0.469 (8/8) | 1.8 (8/8) |
| All8 | Mosaic | 8/8 | 0.581 (8/8) | 2/8 | 0.833 (3/8) | 0.759 (8/8) | 0.695 (8/8) | 2.5 (8/8) |
| All8 | Full frame | 8/8 | 0.425 (8/8) | 1/8 | 0.444 (3/8) | 0.540 (8/8) | 0.852 (8/8) | 3.2 (8/8) |

## 核心问题①：完整原帧的外观与自然度提升（同题有效配对）
| 子集 | 对比基线 | 指标 | n | 旧 | 新 | Δ |
|---|---|---|---:|---:|---:|---:|
| Medium | Pure H3 | style_score | 4 | 0.969 | 0.891 | -0.078 |
| Medium | Pure H3 | naturalness | 4 | 4.000 | 3.500 | -0.500 |
| Hard | Pure H3 | style_score | 4 | 0.812 | 0.812 | 0.000 |
| Hard | Pure H3 | naturalness | 4 | 3.000 | 3.000 | 0.000 |
| All8 | Pure H3 | style_score | 8 | 0.891 | 0.852 | -0.039 |
| All8 | Pure H3 | naturalness | 8 | 3.500 | 3.250 | -0.250 |
| Medium | No ref | style_score | 4 | 0.297 | 0.891 | 0.594 |
| Medium | No ref | naturalness | 4 | 1.000 | 3.500 | 2.500 |
| Hard | No ref | style_score | 4 | 0.641 | 0.812 | 0.172 |
| Hard | No ref | naturalness | 4 | 2.500 | 3.000 | 0.500 |
| All8 | No ref | style_score | 8 | 0.469 | 0.852 | 0.383 |
| All8 | No ref | naturalness | 8 | 1.750 | 3.250 | 1.500 |
| Medium | Mosaic | style_score | 4 | 0.562 | 0.891 | 0.328 |
| Medium | Mosaic | naturalness | 4 | 2.000 | 3.500 | 1.500 |
| Hard | Mosaic | style_score | 4 | 0.828 | 0.812 | -0.016 |
| Hard | Mosaic | naturalness | 4 | 3.000 | 3.000 | 0.000 |
| All8 | Mosaic | style_score | 8 | 0.695 | 0.852 | 0.156 |
| All8 | Mosaic | naturalness | 8 | 2.500 | 3.250 | 0.750 |

## 核心问题②：结构与数量是否被 Pure 布局拉偏？
| 子集 | 对比基线 | 指标 | n | 旧 | 新 | Δ | 好转/持平/变差 |
|---|---|---|---:|---:|---:|---:|---:|
| Medium | Pure H3 | original_score | 4 | 0.183 | 0.333 | 0.150 | 2/1/1 |
| Medium | Pure H3 | calibrated_score | 3 | 0.244 | 0.444 | 0.200 | 2/0/1 |
| Medium | Pure H3 | vlm_score | 4 | 0.797 | 0.562 | -0.234 | 1/0/3 |
| Hard | Pure H3 | original_score | 4 | 0.535 | 0.517 | -0.019 | 1/2/1 |
| Hard | Pure H3 | calibrated_score | 0 | NA | NA | NA | 0/0/0 |
| Hard | Pure H3 | vlm_score | 4 | 0.535 | 0.517 | -0.019 | 1/2/1 |
| All8 | Pure H3 | original_score | 8 | 0.359 | 0.425 | 0.066 | 3/3/2 |
| All8 | Pure H3 | calibrated_score | 3 | 0.244 | 0.444 | 0.200 | 2/0/1 |
| All8 | Pure H3 | vlm_score | 8 | 0.666 | 0.540 | -0.127 | 2/2/4 |
| Medium | No ref | original_score | 4 | 0.503 | 0.333 | -0.171 | 1/0/3 |
| Medium | No ref | calibrated_score | 3 | 0.625 | 0.444 | -0.181 | 1/0/2 |
| Medium | No ref | vlm_score | 4 | 0.859 | 0.562 | -0.297 | 1/0/3 |
| Hard | No ref | original_score | 4 | 0.429 | 0.517 | 0.088 | 2/2/0 |
| Hard | No ref | calibrated_score | 0 | NA | NA | NA | 0/0/0 |
| Hard | No ref | vlm_score | 4 | 0.429 | 0.517 | 0.088 | 2/2/0 |
| All8 | No ref | original_score | 8 | 0.466 | 0.425 | -0.042 | 3/2/3 |
| All8 | No ref | calibrated_score | 3 | 0.625 | 0.444 | -0.181 | 1/0/2 |
| All8 | No ref | vlm_score | 8 | 0.644 | 0.540 | -0.105 | 3/2/3 |
| Medium | Mosaic | original_score | 4 | 0.628 | 0.333 | -0.295 | 1/0/3 |
| Medium | Mosaic | calibrated_score | 3 | 0.833 | 0.444 | -0.390 | 0/1/2 |
| Medium | Mosaic | vlm_score | 4 | 0.984 | 0.562 | -0.422 | 0/1/3 |
| Hard | Mosaic | original_score | 4 | 0.533 | 0.517 | -0.017 | 0/2/2 |
| Hard | Mosaic | calibrated_score | 0 | NA | NA | NA | 0/0/0 |
| Hard | Mosaic | vlm_score | 4 | 0.533 | 0.517 | -0.017 | 0/2/2 |
| All8 | Mosaic | original_score | 8 | 0.581 | 0.425 | -0.156 | 1/2/5 |
| All8 | Mosaic | calibrated_score | 3 | 0.833 | 0.444 | -0.390 | 0/1/2 |
| All8 | Mosaic | vlm_score | 8 | 0.759 | 0.540 | -0.219 | 0/3/5 |

逐题对比（负差表示结构退步，不能仅据分差证明复制了原帧布局）：
| Case | 类别 | Δ vs 无参考 | Δ vs 马赛克 | Δ vs Pure | 马赛克通过→不通过 |
|---|---|---:|---:|---:|---|
| tc_spatial_0103 | spatial_relationships | -0.762 | -0.762 | 0.037 | True |
| tc_motion_0007 | motion_binding | -0.139 | -0.136 | 0.000 | False |
| tc_count_0190 | generative_numeracy | -0.281 | -0.406 | -0.438 | False |
| tc_count_0109 | generative_numeracy | 0.500 | 0.125 | 1.000 | False |
| vg_sample_0141 | VGIF | 0.150 | -0.042 | -0.142 | False |
| vg_sample_0085 | VGIF | 0.200 | -0.025 | 0.067 | False |
| phy_133 | PhyGen | 0.000 | 0.000 | 0.000 | False |
| phy_008 | PhyGen | 0.000 | 0.000 | 0.000 | False |

### 数量证据（冻结检测结果，非人工判定）
| Case | 方法 | 口径 | 各类目标→检测中位数、正确帧数 | 全部数量正确帧数 |
|---|---|---|---|---:|
| tc_count_0190 | Pure H3 | objective | kite: 2→3, 5/16; balloon: 1→1, 12/16 | 1/16 |
| tc_count_0190 | Pure H3 | objective_calibrated | kite: 2→3, 5/16; balloon: 1→1, 12/16 | 1/16 |
| tc_count_0190 | No ref | objective | kite: 2→2, 12/16; balloon: 1→3, 0/16 | 0/16 |
| tc_count_0190 | No ref | objective_calibrated | kite: 2→2, 12/16; balloon: 1→3, 0/16 | 0/16 |
| tc_count_0190 | Mosaic | objective | kite: 2→2, 16/16; balloon: 1→3, 0/16 | 0/16 |
| tc_count_0190 | Mosaic | objective_calibrated | kite: 2→2, 16/16; balloon: 1→3, 0/16 | 0/16 |
| tc_count_0190 | Full frame | objective | kite: 2→3, 3/16; balloon: 1→2, 0/16 | 0/16 |
| tc_count_0190 | Full frame | objective_calibrated | kite: 2→3, 3/16; balloon: 1→2, 0/16 | 0/16 |
| tc_count_0109 | Pure H3 | objective | girl: 4→3, 0/16 | 0/16 |
| tc_count_0109 | Pure H3 | objective_calibrated | girl: 4→3, 0/16 | 0/16 |
| tc_count_0109 | No ref | objective | girl: 4→3.5, 8/16 | 8/16 |
| tc_count_0109 | No ref | objective_calibrated | girl: 4→3.5, 8/16 | 8/16 |
| tc_count_0109 | Mosaic | objective | girl: 4→4, 14/16 | 14/16 |
| tc_count_0109 | Mosaic | objective_calibrated | girl: 4→4, 16/16 | 16/16 |
| tc_count_0109 | Full frame | objective | girl: 4→4, 16/16 | 16/16 |
| tc_count_0109 | Full frame | objective_calibrated | girl: 4→4, 16/16 | 16/16 |

### Hard 原协议分解（复用已存 VGIF/PhyGen 记录）
| Case | 方法 | VGIF dependency-correct / Q | PhyGen Single | Multi | Video |
|---|---|---:|---:|---:|---:|
| vg_sample_0141 | Pure H3 | 14/15 | NA | NA | NA |
| vg_sample_0141 | No ref | 6/15 | NA | NA | NA |
| vg_sample_0141 | Mosaic | 11/15 | NA | NA | NA |
| vg_sample_0141 | Full frame | 9/15 | NA | NA | NA |
| vg_sample_0085 | Pure H3 | 10/15 | NA | NA | NA |
| vg_sample_0085 | No ref | 6/15 | NA | NA | NA |
| vg_sample_0085 | Mosaic | 12/15 | NA | NA | NA |
| vg_sample_0085 | Full frame | 12/15 | NA | NA | NA |
| phy_133 | Pure H3 | NA | 1.0 | 0.0 | 0.0 |
| phy_133 | No ref | NA | 0.0 | 0.0 | 0.0 |
| phy_133 | Mosaic | NA | 1.0 | 0.0 | 0.0 |
| phy_133 | Full frame | NA | 1.0 | 0.0 | 0.0 |
| phy_008 | Pure H3 | NA | 3.0 | 0.0 | 3.0 |
| phy_008 | No ref | NA | 3.0 | 0.0 | 3.0 |
| phy_008 | Mosaic | NA | 3.0 | 0.0 | 2.0 |
| phy_008 | Full frame | NA | 3.0 | 1.0 | 3.0 |

### 实测结论（配对差值；不足样本明确注明）
- Medium：相对马赛克，外观 Δ=0.328（n=4），自然度 Δ=1.500（n=4），结构任务 Δ=-0.295（n=4），结构下降 3 题。
- Hard：相对马赛克，外观 Δ=-0.016（n=4），自然度 Δ=0.000（n=4），结构任务 Δ=-0.017（n=4），结构下降 2 题。
- All8：相对马赛克，外观 Δ=0.156（n=8），自然度 Δ=0.750（n=8），结构任务 Δ=-0.156（n=8），结构下降 5 题。

### 边界与清理
- Eight selected original failed-Pure pairs; not a new holdout or all Medium/Hard cases.
- Full original frame retains object identity and possibly incorrect layout; this is an intentional test, not a leakage-free style-only reference.
- Medium original/calibrated detector scores and prompt-only VLM are distinct; Hard task/VLM are the same frozen official-protocol adaptation.
- NA is excluded per metric from paired means, never imputed as zero. A passing objective score does not guarantee photorealism.
- 冻结源内容哈希复核：PASS。
- 本阶段 GPU 释放：PASS。
- 新视频/评测完整性：PASS；缺失项：[]。

### 对比图
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/tc_spatial_0103_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/tc_motion_0007_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/tc_count_0190_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/tc_count_0109_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/vg_sample_0141_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/vg_sample_0085_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/phy_133_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/phy_008_four_arms.png
- experiments/20261204-p7_5-h3-fullframe-ref/artifacts/figures/p75_four_arm_overview.png
