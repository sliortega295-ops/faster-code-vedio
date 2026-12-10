# Stage P5 — 常驻 H3 / 难易分层 / Video-First / 独立 Holdout
- 状态：**PARTIAL**；冻结哈希 `cc5d38795f8f1a1ebccd859eedc0edcb8350166ea6e3814ce739174a3b125c74`；逻辑覆盖 110/120 视频，110/120 严格评测，独立物理视频 98，复用 12。
- 生成前冻结 2026-12-01T07:45:14.470875+00:00；Easy/Medium/Hard = 4/12/8，新 Hard 8 条与旧20无 ID / 规范化文本重叠。旧法则或模板相似不等于概念分布外；本试验不作大规模泛化结论。
- Medium 采用官方 T2V-CompBench V2 prompt/metadata；4 空间、4 运动、4 数量（官方 object interactions 是 MLLM，故该桶选 numeracy，不伪造非 VLM 官方交互分）。DINO/SAM ViT-B/CoTracker3 是非生成式检测/分割/跟踪适配，非官方排行榜复现。
- Easy 不访问 CVB proxy 或 reference；全部生成输入无参考图。Hard Core v2 字节冻结，Failure-Diff 仅进 coding，最终 H3 回到原 Prompt + 原定颜色图例。

## H3 常驻速度与同口径核验
| 模式 | 冷启动 wall(s) | 常驻 2条摊销(s/条) | 常驻 steady(s/条) | 提速 | 同口径 |
|---|---:|---:|---:|---:|---|
| pure | 255.0 | 206.2 | 151.8 | 1.24× | PASS; first exact, repeated PSNR=43.957763 |
| ref | 300.2 | 261.1 | 203.9 | 1.15× | PASS; first exact, repeated PSNR=55.996746 |

生产批次实测（非同一 prompt 的冷/热对照，不能据此另算加速比）：
| 模式 | 常驻 worker(加载次数) | 批次数 | 每批条数 | H3服务时间中位数(s/条) | 峰值显存(MiB) |
|---|---:|---:|---|---:|---:|
| pure | 4 | 4 | [6, 6, 6, 6] | 119.4 | 79671 |
| ref | 19 | 27 | [1, 6, 6, 2, 2, 1, 1, 1, 1, 1, 6, 1, 1, 6, 3, 2, 4, 1, 6, 2, 1, 1, 1, 6, 6, 4, 1] | 169.5 | 81410 |

## 三组难易分层主表
| 难度 | 方法/Backbone | 成片 | 严格通过 | VLM mean (n) | 非VLM mean (n) | Coding Token/题(已知) | 服务耗时s/题(已知) |
|---|---|---:|---:|---:|---:|---:|---:|
| Easy | pure/none | 4/4 | 3/4 (75.0%) | 0.891 (4) | — (0) | 0.0 | 123.9 |
| Easy | direct/qwen | 2/4 | 1/4 (25.0%) | 0.625 (2) | — (0) | 25260.0 | 560.9 |
| Easy | direct/closed | 4/4 | 2/4 (50.0%) | 0.734 (4) | — (0) | 189333.5 | 2751.3 |
| Easy | spec/qwen | 3/4 | 2/4 (50.0%) | 0.812 (3) | — (0) | 16747.0 | 549.7 |
| Easy | spec/closed | 4/4 | 2/4 (50.0%) | 0.734 (4) | — (0) | 48170.0 | 2160.0 |
| Medium | pure/none | 12/12 | 3/12 (25.0%) | 0.750 (12) | 0.291 (12) | 0.0 | 118.5 |
| Medium | direct/qwen | 8/12 | 6/12 (50.0%) | 0.797 (8) | 0.633 (8) | 16695.3 | 484.0 |
| Medium | direct/closed | 12/12 | 9/12 (75.0%) | 0.875 (12) | 0.741 (12) | 78873.2 | 2619.3 |
| Medium | spec/qwen | 10/12 | 6/12 (50.0%) | 0.731 (10) | 0.472 (10) | 14680.2 | 520.7 |
| Medium | spec/closed | 12/12 | 8/12 (66.7%) | 0.812 (12) | 0.586 (12) | 50558.7 | 2001.4 |
| Hard | pure/none | 8/8 | 0/8 (0.0%) | 0.512 (8) | — (0) | 0.0 | 120.3 |
| Hard | direct/qwen | 7/8 | 0/8 (0.0%) | 0.562 (7) | — (0) | 22114.5 | 603.0 |
| Hard | direct/closed | 8/8 | 0/8 (0.0%) | 0.544 (8) | — (0) | 65566.1 | 2827.8 |
| Hard | spec/qwen | 8/8 | 0/8 (0.0%) | 0.469 (8) | — (0) | 20497.1 | 703.6 |
| Hard | spec/closed | 8/8 | 0/8 (0.0%) | 0.476 (8) | — (0) | 48374.6 | 2444.8 |

严格率按冻结分母，缺失不算通过；均分是可评分样本均分，JSON 同时保留零下界和 Wilson 95% 区间。已知 token/耗时为记录覆盖下界，完整性见 JSON。不同难度 VLM/客观量纲不同，不跨基准盲目取均值。

## Video-First 早停与 Failure-Diff 配对
| 难度 | Gate 通过 | Pure 最终严格通过 | 已知误接受 | 已知误拒绝 | 技术性 fail-closed |
|---|---:|---:|---:|---:|---:|
| Easy | 1/4 | 3/4 | 0 | 1 | 2 |
| Medium | 3/12 | 3/12 | 0 | 0 | 0 |
| Hard | 2/8 | 0/8 | 2 | 0 | 0 |

| 难度 | Backbone | 早停 | Token 节省(已知) | Spec/Direct 服务时间比 | 严格率变化 | 未过 Gate 配对分差 | 真正观测 Diff 配对分差 |
|---|---|---:|---:|---:|---:|---:|---:|
| Easy | qwen | 1 | 33.7% | 0.98 | 25.0% | 0.094 (2/3) | — (0/1) |
| Easy | closed | 1 | 74.6% (账本不完整) | 0.79 | 0.0% | -0.062 (3/3) | -0.188 (1/1) |
| Medium | qwen | 3 | 12.1% | 1.08 | 0.0% | -0.252 (4/9) | -0.252 (4/9) |
| Medium | closed | 3 | 35.9% (账本不完整) | 0.76 | -8.3% | -0.131 (9/9) | -0.131 (9/9) |
| Hard | qwen | 2 | 7.3% | 1.17 | 0.0% | -0.031 (6/6) | -0.031 (6/6) |
| Hard | closed | 2 | 26.2% (账本不完整) | 0.86 | 0.0% | -0.036 (6/6) | -0.036 (6/6) |

## 24题成本总账（不跨异质评分取均值）
| Backbone | 方法 | Coding Input | Coding Output(含Reasoning) | Reasoning | 总 Coding Token | 总服务秒 | token 完整题数 |
|---|---|---:|---:|---:|---:|---:|---:|
| qwen | direct | 303818 | 174482 | 82872 | 478300 | 12876.3 | 24/24 |
| qwen | spec | 262822 | 144306 | 63174 | 407128 | 14075.2 | 24/24 |
<!-- qwen known token savings: 14.9% -->
| closed | direct | 2031278 | 197063 | 120722 | 2228341 | 65059.2 | 19/24 |
| closed | spec | 1015036 | 171345 | 102993 | 1186381 | 52215.3 | 18/24 |
<!-- closed known token savings: 46.8% -->

## 分类细表（Medium 客观指标 / Hard 官方协议适配）
| 类别 | 方法/Backbone | 严格通过 | VLM | 客观分 |
|---|---|---:|---:|---:|
| generative_numeracy | pure/none | 0/4 | 0.719 | 0.242 |
| motion_binding | pure/none | 0/4 | 0.688 | 0.000 |
| spatial_relationships | pure/none | 3/4 | 0.844 | 0.630 |
| generative_numeracy | direct/qwen | 3/4 | 0.750 | 0.734 |
| motion_binding | direct/qwen | 1/4 | 0.750 | 0.065 |
| spatial_relationships | direct/qwen | 2/4 | 0.938 | 1.000 |
| generative_numeracy | direct/closed | 3/4 | 0.812 | 0.875 |
| motion_binding | direct/closed | 2/4 | 0.844 | 0.349 |
| spatial_relationships | direct/closed | 4/4 | 0.969 | 0.999 |
| generative_numeracy | spec/qwen | 0/4 | 0.750 | 0.469 |
| motion_binding | spec/qwen | 2/4 | 0.469 | 0.116 |
| spatial_relationships | spec/qwen | 4/4 | 0.984 | 0.830 |
| generative_numeracy | spec/closed | 2/4 | 0.750 | 0.625 |
| motion_binding | spec/closed | 2/4 | 0.703 | 0.303 |
| spatial_relationships | spec/closed | 4/4 | 0.984 | 0.830 |
| PhyGen | pure/none | 0/4 | 0.333 | — |
| VGIF | pure/none | 0/4 | 0.691 | — |
| PhyGen | direct/qwen | 0/4 | 0.556 | — |
| VGIF | direct/qwen | 0/4 | 0.568 | — |
| PhyGen | direct/closed | 0/4 | 0.500 | — |
| VGIF | direct/closed | 0/4 | 0.589 | — |
| PhyGen | spec/qwen | 0/4 | 0.333 | — |
| VGIF | spec/qwen | 0/4 | 0.604 | — |
| PhyGen | spec/closed | 0/4 | 0.417 | — |
| VGIF | spec/closed | 0/4 | 0.535 | — |

## 早停媒体打包故障敏感性（不改变主矩阵）
- cvb_scene_world_editing_01_b: as-run fail-closed；修复图片原子写入后同 prompt/seed 的影子 Gate 结果 True，未改变任何已执行的 coding/生成或主矩阵早停统计。
- cvb_physical_grounding_02: as-run fail-closed；修复图片原子写入后同 prompt/seed 的影子 Gate 结果 False，未改变任何已执行的 coding/生成或主矩阵早停统计。
- 两个技术 fallback 不等价于真正观测到 Failure-Diff，故已从“真正观测 Diff 配对分差”中排除。

## 新题冻结与模板相似性审计
| Hard ID | 最相似旧 prompt | 规范化字符相似度 |
|---|---|---:|
| vg_sample_0141 | vg_sample_0166 | 0.052 |
| vg_sample_0167 | vg_sample_0138 | 0.078 |
| vg_sample_0161 | vg_sample_0155 | 0.057 |
| vg_sample_0085 | vg_sample_0155 | 0.094 |
| phy_004 | phy_003 | 0.825 |
| phy_026 | phy_028 | 0.962 |
| phy_133 | phy_131 | 0.948 |
| phy_008 | phy_007 | 0.845 |
四条 PhyGen 新 ID 使用相同物理法则/相似模板；不能把这一结果称为完全概念外推。VGIF 同样只是新 prompt 的小规模留出。

- 生成前冻结以来实际 campaign wall：72684.1 秒（含共享 GPU 等待、并行队列与多次隔离旗舰 API）；守护进程因外部 GPU 进程让出 23 次。与每题服务耗时不是同一个口径。

## 解释边界与交付
- Final pass: Easy prompt-only VLM; Medium objective; Hard frozen VGIF/PhyGen adapter. Missing scores remain null and not passes.
- Medium uses adapted non-VLM detector and sparse tracking, not official leaderboard scores. Gate and final Medium objective are the same tests; use separate VLM evidence for independence.
- Known token/time sums include attempted coding and failed routes where receipts exist; incomplete usage is not treated as exact; output includes reasoning, not double-counted.
- Stage service wall = base H3 (spec only) + lightweight gate (spec only) + coding including proxy + final H3 with worker model-load / cleanup amortized. Excludes common final scoring and inter-stage queue waits; actual campaign makespan separately from controller. Aliases pay original pure cost in counterfactual, not twice physically.
- Difficulty strata are operational task groups, not empirically calibrated difficulty; new Hard IDs do not imply new underlying law/template or pretraining nonexposure.
- 逐题完整证据：p5_rows.csv；独立成对结果：p5_failure_diff_pairs.csv；分类表：p5_subgroup_table.csv；结构化汇总 p5_summary.json。
- 封盘审计：PARTIAL；检查 GPU 清理、上游 git、视频哈希、核心冻结、矩阵完整性，见 p5_finalization.json。

<!-- P6_P5_SENSITIVITY_BEGIN -->
## 附录：冻结结果后的离线检测敏感性核验

- 原始 summary SHA-256: `fabe44bd2256743fee262b0a0f7cbb91395d904a6005588e63a415198b9dc9d9`。以下独立审计不替换主矩阵；0.5 是对已存 .9-NMS 检测框的二次去重敏感性，不是重新运行 DINO。

| 数量题 / 方法 | 原分 | 原严格 | IoU=.5 分 | IoU=.5 严格 | 正确帧 .5 |
|---|---:|---|---:|---|---:|
| tc_count_0074 / pure-none | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0074 / direct-qwen | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0074 / direct-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0074 / spec-closed | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0109 / pure-none | 0.000 | False | 0.000 | False | 0/16 |
| tc_count_0109 / direct-qwen | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0109 / direct-closed | 0.938 | True | 0.938 | True | 15/16 |
| tc_count_0109 / spec-qwen | 0.438 | False | 1.000 | True | 16/16 |
| tc_count_0109 / spec-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0190 / pure-none | 0.531 | False | 0.531 | False | 1/16 |
| tc_count_0190 / direct-qwen | 0.969 | True | 0.969 | True | 15/16 |
| tc_count_0190 / direct-closed | 0.656 | False | 0.656 | False | 5/16 |
| tc_count_0190 / spec-qwen | 0.500 | False | 0.500 | False | 0/16 |
| tc_count_0190 / spec-closed | 1.000 | True | 1.000 | True | 16/16 |
| tc_count_0170 / pure-none | 0.438 | False | 0.438 | False | 3/16 |
| tc_count_0170 / direct-qwen | 0.969 | True | 0.969 | True | 15/16 |
| tc_count_0170 / direct-closed | 0.906 | True | 0.906 | True | 13/16 |
| tc_count_0170 / spec-closed | 0.500 | False | 0.500 | False | 0/16 |

### 运动身份敏感性（不改判）
| 题目 / 方法 | 首框跨类 IoU | 首帧缺失 | 原分 | 身份审计 |
|---|---:|---|---:|---|
| tc_motion_0113 / pure-none | — | 无 | 0.000 | 有效 |
| tc_motion_0113 / direct-closed | — | 无 | 0.390 | 有效 |
| tc_motion_0113 / spec-qwen | — | 无 | 0.008 | 有效 |
| tc_motion_0113 / spec-closed | — | 无 | 0.402 | 有效 |
| tc_motion_0163 / pure-none | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / direct-qwen | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / direct-closed | — | 无 | 0.506 | 有效 |
| tc_motion_0163 / spec-qwen | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0163 / spec-closed | — | tennis ball | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0007 / pure-none | 0.000 | 无 | 0.000 | 不可确证（不重新赋分） |
| tc_motion_0007 / direct-qwen | 0.000 | 无 | 0.129 | 有效 |
| tc_motion_0007 / direct-closed | 0.000 | 无 | 0.367 | 不可确证（不重新赋分） |
| tc_motion_0007 / spec-qwen | 0.000 | 无 | 0.154 | 有效 |
| tc_motion_0007 / spec-closed | 0.000 | 无 | 0.649 | 有效 |
| tc_motion_0194 / pure-none | 0.076 | 无 | 0.000 | 有效 |
| tc_motion_0194 / direct-closed | 0.972 | 无 | 0.134 | 不可确证（不重新赋分） |
| tc_motion_0194 / spec-qwen | 0.000 | 无 | 0.303 | 有效 |
| tc_motion_0194 / spec-closed | 0.974 | 无 | 0.161 | 不可确证（不重新赋分） |

原冻结指标、Gate 决策及所有生成/评测回执保持不变。跨类别匹配和重新检测将在独立 P6 校准口径评估。

<!-- P6_P5_SENSITIVITY_END -->
