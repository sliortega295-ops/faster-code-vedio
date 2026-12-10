# P6.5 — Qwen IR v3.1 三类工程缺陷修复

状态：**COMPLETE**，截至 2026-12-02T11:18:15.437825+00:00（UTC）。
冻结配置 SHA-256：`a1b3bcfea8644edb534822a8ae74077e45f7760bac2696ccacdec23b130a6d31`。

## CPU 先行验证
CPU readiness: PASS；GPU 生成仍须阶段门槛。
仅修冗余 parts、模板容错/一次 Stage1 结构修复、时序起始帧与 requirement 审计解耦；几何宏、旧双尺阈值、模型和任务保持不变。

### 原始 96 候选零 GPU 离线回放
- Stage1: 18/96 → 78/96。
- 已保存 Stage2: 18；实际完整编译 18 → 18，实际接受 0 → 3。
- 新挽回但不存在旧 Stage2 输出：60，不推算完整编译率/接受率。
- Stage1 新失败类型：{'requirement has invalid/duplicate subjects': 16, 'expanded entity count outside 1..48': 1, 'no original inventory output': 1}。仍缺实际实体 ID 的场景不能凭字符串容错通过；交由一次结构修复，未放宽 Stage2 的实体引用、世界物理、带宽或动作阈值。
- 原几何与旧双尺保持一致：18；错误计数 {'missing_requirement': 40, 'framing48': 5, 'layout': 2, 'event_signal': 29, 'requirement_mismatch': 5, 'event_order': 8} → {'framing48': 5, 'layout': 2, 'event_signal': 24, 'event_order': 9}。

## Phase 1：24 题白模矩阵
| 方法 | 已完成 | 初稿编译/24 | Stage1 修后编译/24 | 最终可执行/24 | 旧双尺通过 | 扩展尺通过 | 内部最终接受 | 平均已知 Coding Token | 平均 Coding 秒 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| raw_one_shot | 24/24 | 18/24 | 18/24 | 18/24 | N/A | N/A | N/A | 6481.0 | 324.1 |
| v2_frozen | 24/24 | 7/24 | 7/24 | 19/24 | 4 | N/A | 4 | 19181.2 | 405.7 |
| v2_nocut | 24/24 | 6/24 | 6/24 | 22/24 | 7 | N/A | 6 | 35379.4 | 1157.4 |
| v2_nocut_2shot | 24/24 | 5/24 | 5/24 | 22/24 | 5 | N/A | 5 | 34466.0 | 1075.6 |
| v3.0 B4 (frozen) | 24/24 | 8/24 | 8/24 | 8/24 | 3 | 0 | 0 | 24619.4 | 341.0 |
| v3.1 N1 | 24/24 | 14/24 | 22/24 | 23/24 | 7 | 2 | 1 | 14110.1 | 530.3 |
| v3.1 B4 | 24/24 | 18/24 | 24/24 | 24/24 | 15 | 8 | 8 | 45795.6 | 834.5 |

补充同 N=1：v3.0 冻结 24/24，初稿 5/24，最终可执行 5/24，接受 0/24。

初稿严格排除模型 Stage1 修复；编译器确定性容错计初稿。未运行保留缺失；v3.0 历史扩展尺含合同门槛，v3.1 扩展尺为校准口径，不冒充完全同一接受指标。Raw 双尺不适用。
v2_nocut 与 v2_nocut_2shot 使用同一冻结语义驱动，分别隔离思考硬限额和通用示例影响；v3 N1 与 B4 共享首候选，逻辑与物理账单区分。

## Phase 2 门槛与端到端
门槛：HELD（全24与P5-20子集均要求初稿编译及最终接受≥80%）。
| 难度 | 方法 | 有效原分/计划 | 原均分 | 原严格通过 | 校准有效数 | 校准均分 | 校准通过 |
|---|---|---:|---:|---:|---:|---:|---:|
| Medium | pure | 12/12 | 0.291 | 3/12 | 10 | 0.348 | 3 |
| Medium | v2_qwen | 8/12 | 0.633 | 6/12 | 8 | 0.712 | 7 |
| Medium | v2_closed | 12/12 | 0.741 | 9/12 | 11 | 0.796 | 10 |
| Medium | v3 | 12/12 | 0.536 | 6/12 | 11 | 0.572 | 6 |
| Medium | v3_style | 4/4 | 0.628 | 2/4 | 3 | 0.833 | 2 |
| Hard | pure | 8/8 | 0.512 | 0/8 | 0 | — | 0 |
| Hard | v2_qwen | 7/8 | 0.562 | 0/8 | 0 | — | 0 |
| Hard | v2_closed | 8/8 | 0.544 | 0/8 | 0 | — | 0 |
| Hard | v3 | 8/8 | 0.367 | 0/8 | 0 | — | 0 |
| Hard | v3_style | 4/4 | 0.533 | 0/4 | 0 | — | 0 |

### Self-Style-Ref 成对消融
| Case | Pure 主分 | v3.1 无风格主分 | v3.1 风格主分 | Pure 外观 | 无风格外观 | 有风格外观 |
|---|---:|---:|---:|---:|---:|---:|
| tc_spatial_0103 | 0.200 | 1.000 | 1.000 | 0.938 | 0.000 | 0.312 |
| tc_motion_0007 | 0.000 | 0.139 | 0.136 | 1.000 | 0.562 | 0.562 |
| tc_count_0190 | 0.531 | 0.375 | 0.500 | 0.938 | 0.500 | 0.500 |
| tc_count_0109 | 0.000 | 0.500 | 0.875 | 1.000 | 0.125 | 0.875 |
| vg_sample_0141 | 0.817 | 0.525 | 0.717 | 0.812 | 1.000 | 1.000 |
| vg_sample_0085 | 0.658 | 0.525 | 0.750 | 0.812 | 0.812 | 0.812 |
| phy_133 | 0.000 | 0.000 | 0.000 | 0.812 | 0.438 | 0.812 |
| phy_008 | 0.667 | 0.667 | 0.667 | 0.812 | 0.312 | 0.688 |

### Route-only（冻结 P5 Gate，完全不注入 Failure-Diff）
反事实复用成片与真实账单，非新增运行；接收则保留 Pure，拒绝则取对应 Direct。Gate、Coding、两次 H3 暖服务成本分别计入；缺失不填零。
| 难度 | 方法 | 有效分 | 均分 | 严格通过 | 保留 Pure | 已知 Coding tokens (覆盖) | Gate tokens (覆盖) | 完整暖服务秒 (覆盖) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Medium | pure | 12/12 | 0.291 | 3/12 | 12 | 0 (12/12) | 0 (12/12) | 1303.1 (12/12) |
| Medium | direct_v3 | 12/12 | 0.536 | 6/12 | 0 | 335838 (12/12) | 0 (12/12) | 7478.7 (12/12) |
| Medium | route_v3 | 12/12 | 0.495 | 6/12 | 3 | 249370 (12/12) | 0 (12/12) | 6905.7 (12/12) |
| Medium | direct_v2_closed | 12/12 | 0.741 | 9/12 | 0 | 946478 (12/12) | 0 (12/12) | 31353.2 (12/12) |
| Medium | route_v2_closed | 12/12 | 0.685 | 9/12 | 3 | 586593 (12/12) | 0 (12/12) | 25972.6 (12/12) |
| Hard | pure | 8/8 | 0.512 | 0/8 | 8 | 0 (8/8) | 0 (8/8) | 868.9 (8/8) |
| Hard | direct_v3 | 8/8 | 0.367 | 0/8 | 0 | 493003 (8/8) | 0 (8/8) | 11593.0 (8/8) |
| Hard | route_v3 | 8/8 | 0.367 | 0/8 | 2 | 440103 (8/8) | 22135 (8/8) | 11564.0 (8/8) |
| Hard | direct_v2_closed | 8/8 | 0.544 | 0/8 | 0 | 524529 (8/8) | 0 (8/8) | 22507.1 (8/8) |
| Hard | route_v2_closed | 8/8 | 0.503 | 0/8 | 2 | 408515 (8/8) | 22135 (8/8) | 19714.0 (8/8) |
| All20 | pure | 20/20 | 0.379 | 3/20 | 20 | 0 (20/20) | 0 (20/20) | 2172.0 (20/20) |
| All20 | direct_v3 | 20/20 | 0.469 | 6/20 | 0 | 828841 (20/20) | 0 (20/20) | 19071.7 (20/20) |
| All20 | route_v3 | 20/20 | 0.444 | 6/20 | 5 | 689473 (20/20) | 22135 (20/20) | 18469.7 (20/20) |
| All20 | direct_v2_closed | 20/20 | 0.662 | 9/20 | 0 | 1471007 (20/20) | 0 (20/20) | 53860.3 (20/20) |
| All20 | route_v2_closed | 20/20 | 0.612 | 9/20 | 5 | 995108 (20/20) | 22135 (20/20) | 45686.5 (20/20) |

### 固定代表题的独立白模语义检查
| Arm | 已评 | 平均语义分 |
|---|---:|---:|
| raw_one_shot | 6 | 0.792 |
| v2_frozen | 4 | 0.583 |
| v2_nocut | 6 | 0.722 |
| v2_nocut_2shot | 6 | 0.403 |
| v3_0_best4 | 4 | 0.521 |
| v3_n1 | 9 | 0.481 |
| v3_best4 | 9 | 0.481 |

### 已知 token 对照（全24计划尝试）
- v3_n1: v2/tokens 1.36×；Raw/tokens 0.46×；220K/tokens 15.59×（仅用户给定外部参考量级，非同题比较）。
- v3_best4: v2/tokens 0.42×；Raw/tokens 0.14×；220K/tokens 4.80×（仅用户给定外部参考量级，非同题比较）。

Self-Style-Ref：只从已冻结失败 Pure 成片构造不含全局布局的风格拼图；局部语义残留可能存在，未使用官方参考或额外图像生成。
原评测与 NMS=.5/互斥身份/晚出现检测的新口径分别保留，无效跟踪校准分为 NA。

## 证据边界
VideoRSI 45轮/220K token 是用户给定的对照目标，不是本阶段同题复现，不能直接宣称严格10×胜出。实际数据以账单为准。
P6 前任必须 144/144 自然退出且清理完成；只接受 nvidia-smi 0占用、0利用率且无计算进程，永久排除 GPU 6；外来占用出现即仅让出自身作业。

## 可视化
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/cpu_synthetic_examples.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/phase1_proxy_comparison.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/phase2_style_comparison.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/phase2_validator_diagnostics.png

## P6.5 Phase 2 显式准入与最终同口径补充表
- 原科学门槛：**HELD**。显式用户准入：**AUTHORIZED_OVERRIDE**。原 gate SHA-256：`7ce1d48fdf7a57ef2816d4dc0112d812fd7882876403dc090c5d1a84e9c4573f`，原 Phase 1 指标及 gate 未改写。
- 本轮是探索性端到端验证，并非宣称原 ≥80% 扩展尺门槛已通过。
- Medium 主分为冻结原检测/跟踪；校准分独立报告；VLM 是原 prompt-only 盲评。Hard 主分和 VLM 为冻结 VGIF / PhyGen 协议适配，不能视为独立两次评测。

| 难度 | 方法 | 出片 | 原分 (有效数) | 原严格通过 | 校准分 (有效数) | 校准通过 | VLM 分 (有效数) | 平均 Coding token | 平均 Coding 秒 | 平均 H3 暖秒 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | 12/12 | 0.291 (12/12) | 3/12 | 0.348 (10/12) | 3/12 | 0.750 (12/12) | 0 | 0.0 | 108.6 |
| Medium | v2 Qwen | 8/12 | 0.633 (8/12) | 6/12 | 0.712 (8/12) | 7/12 | 0.797 (8/12) | 16695 | 376.2 | 157.6 |
| Medium | v3.1 B4 Qwen | 12/12 | 0.536 (12/12) | 6/12 | 0.572 (11/12) | 6/12 | 0.688 (12/12) | 27986 | 462.6 | 160.6 |
| Medium | v2 旗舰 | 12/12 | 0.741 (12/12) | 9/12 | 0.796 (11/12) | 10/12 | 0.875 (12/12) | 78873 | 2415.9 | 196.9 |
| Medium | v3.1 B4 + Self-Style | 4/4 | 0.628 (4/4) | 2/4 | 0.833 (3/4) | 2/4 | 0.984 (4/4) | 23864 | 371.4 | 285.7 |
| Hard | Pure H3 | 8/8 | 0.512 (8/8) | 0/8 | — | — | 0.512 (8/8) | 0 | 0.0 | 108.6 |
| Hard | v2 Qwen | 7/8 | 0.562 (7/8) | 0/8 | — | — | 0.562 (7/8) | 22114 | 447.6 | 172.8 |
| Hard | v3.1 B4 Qwen | 8/8 | 0.367 (8/8) | 0/8 | — | — | 0.367 (8/8) | 61625 | 1280.1 | 169.0 |
| Hard | v2 旗舰 | 8/8 | 0.544 (8/8) | 0/8 | — | — | 0.544 (8/8) | 65566 | 2644.8 | 168.6 |
| Hard | v3.1 B4 + Self-Style | 4/4 | 0.533 (4/4) | 0/4 | — | — | 0.533 (4/4) | 61912 | 1084.8 | 283.8 |

### 无 Failure-Diff 的 Route-only 完整对照
冻结 P5 gate 的反事实选择，非重新生成；通过则保留原 Pure，不通过则选 Direct。Gate token 单列，暖服务秒含首轮 Pure、Gate、Coding+proxy、纠偏 H3（仅对路由组）。未交付或无效评测不填零。
| 难度 | 方法 | 有效原分 | 原均分 | 严格通过 | 校准分(有效数) | 保留 Pure | 已知 Coding tokens(覆盖) | Gate tokens(覆盖) | 完整暖服务秒(覆盖) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | pure | 12/12 | 0.291 | 3/12 | 0.348 (10/12) | 12 | 0 (12/12) | 0 (12/12) | 1303.1 (12/12) |
| Medium | direct_v2_qwen | 8/12 | 0.633 | 6/12 | 0.712 (8/12) | 0 | 200344 (12/12) | 0 (12/12) | 4336.2 (8/12) |
| Medium | route_v2_qwen | 9/12 | 0.599 | 7/12 | 0.667 (9/12) | 3 | 159407 (12/12) | 0 (12/12) | 4387.3 (9/12) |
| Medium | direct_v3 | 12/12 | 0.536 | 6/12 | 0.572 (11/12) | 0 | 335838 (12/12) | 0 (12/12) | 7478.7 (12/12) |
| Medium | route_v3 | 12/12 | 0.495 | 6/12 | 0.526 (11/12) | 3 | 249370 (12/12) | 0 (12/12) | 6905.7 (12/12) |
| Medium | direct_v2_closed | 12/12 | 0.741 | 9/12 | 0.796 (11/12) | 0 | 946478 (12/12) | 0 (12/12) | 31353.2 (12/12) |
| Medium | route_v2_closed | 12/12 | 0.685 | 9/12 | 0.733 (11/12) | 3 | 586593 (12/12) | 0 (12/12) | 25972.6 (12/12) |
| Hard | pure | 8/8 | 0.512 | 0/8 | — (0/8) | 8 | 0 (8/8) | 0 (8/8) | 868.9 (8/8) |
| Hard | direct_v2_qwen | 7/8 | 0.562 | 0/8 | — (0/8) | 0 | 176916 (8/8) | 0 (8/8) | 4136.9 (7/8) |
| Hard | route_v2_qwen | 8/8 | 0.492 | 0/8 | — (0/8) | 2 | 132426 (8/8) | 22135 (8/8) | 4652.7 (8/8) |
| Hard | direct_v3 | 8/8 | 0.367 | 0/8 | — (0/8) | 0 | 493003 (8/8) | 0 (8/8) | 11593.0 (8/8) |
| Hard | route_v3 | 8/8 | 0.367 | 0/8 | — (0/8) | 2 | 440103 (8/8) | 22135 (8/8) | 11564.0 (8/8) |
| Hard | direct_v2_closed | 8/8 | 0.544 | 0/8 | — (0/8) | 0 | 524529 (8/8) | 0 (8/8) | 22507.1 (8/8) |
| Hard | route_v2_closed | 8/8 | 0.503 | 0/8 | — (0/8) | 2 | 408515 (8/8) | 22135 (8/8) | 19714.0 (8/8) |
| All20 | pure | 20/20 | 0.379 | 3/20 | 0.348 (10/20) | 20 | 0 (20/20) | 0 (20/20) | 2172.0 (20/20) |
| All20 | direct_v2_qwen | 15/20 | 0.600 | 6/20 | 0.712 (8/20) | 0 | 377260 (20/20) | 0 (20/20) | 8473.1 (15/20) |
| All20 | route_v2_qwen | 17/20 | 0.548 | 7/20 | 0.667 (9/20) | 5 | 291833 (20/20) | 22135 (20/20) | 9040.1 (17/20) |
| All20 | direct_v3 | 20/20 | 0.469 | 6/20 | 0.572 (11/20) | 0 | 828841 (20/20) | 0 (20/20) | 19071.7 (20/20) |
| All20 | route_v3 | 20/20 | 0.444 | 6/20 | 0.526 (11/20) | 5 | 689473 (20/20) | 22135 (20/20) | 18469.7 (20/20) |
| All20 | direct_v2_closed | 20/20 | 0.662 | 9/20 | 0.796 (11/20) | 0 | 1471007 (20/20) | 0 (20/20) | 53860.3 (20/20) |
| All20 | route_v2_closed | 20/20 | 0.612 | 9/20 | 0.733 (11/20) | 5 | 995108 (20/20) | 22135 (20/20) | 45686.5 (20/20) |

### Self-Style-Ref：8 题三方成对真实结果
写实外观 = 材质、光照一致性、自然度、无扁平代理伪影四项的 0–4 平均归一化；自然度单独保留 0–4。Style-only 图来自失败 Pure 成片打乱 patch 后模糊，仍可能有局部语义残留。
| Case | 方法 | 原主分 | 校准分 | VLM | 外观 | 自然度 /4 |
|---|---|---:|---:|---:|---:|---:|
| tc_spatial_0103 | Pure H3 | 0.200 | 0.200 | 0.438 | 0.938 | 4.0 |
| tc_spatial_0103 | v3.1 B4 Qwen | 1.000 | 1.000 | 0.875 | 0.000 | 0.0 |
| tc_spatial_0103 | v3.1 B4 + Self-Style | 1.000 | 1.000 | 0.938 | 0.312 | 1.0 |
| tc_motion_0007 | Pure H3 | 0.000 | — | 1.000 | 1.000 | 4.0 |
| tc_motion_0007 | v3.1 B4 Qwen | 0.139 | — | 1.000 | 0.562 | 2.0 |
| tc_motion_0007 | v3.1 B4 + Self-Style | 0.136 | — | 1.000 | 0.562 | 2.0 |
| tc_count_0190 | Pure H3 | 0.531 | 0.531 | 1.000 | 0.938 | 4.0 |
| tc_count_0190 | v3.1 B4 Qwen | 0.375 | 0.375 | 1.000 | 0.500 | 2.0 |
| tc_count_0190 | v3.1 B4 + Self-Style | 0.500 | 0.500 | 1.000 | 0.500 | 2.0 |
| tc_count_0109 | Pure H3 | 0.000 | 0.000 | 0.750 | 1.000 | 4.0 |
| tc_count_0109 | v3.1 B4 Qwen | 0.500 | 0.500 | 0.562 | 0.125 | 0.0 |
| tc_count_0109 | v3.1 B4 + Self-Style | 0.875 | 1.000 | 1.000 | 0.875 | 3.0 |
| vg_sample_0141 | Pure H3 | 0.817 | — | 0.817 | 0.812 | 3.0 |
| vg_sample_0141 | v3.1 B4 Qwen | 0.525 | — | 0.525 | 1.000 | 4.0 |
| vg_sample_0141 | v3.1 B4 + Self-Style | 0.717 | — | 0.717 | 1.000 | 4.0 |
| vg_sample_0085 | Pure H3 | 0.658 | — | 0.658 | 0.812 | 3.0 |
| vg_sample_0085 | v3.1 B4 Qwen | 0.525 | — | 0.525 | 0.812 | 3.0 |
| vg_sample_0085 | v3.1 B4 + Self-Style | 0.750 | — | 0.750 | 0.812 | 3.0 |
| phy_133 | Pure H3 | 0.000 | — | 0.000 | 0.812 | 3.0 |
| phy_133 | v3.1 B4 Qwen | 0.000 | — | 0.000 | 0.438 | 2.0 |
| phy_133 | v3.1 B4 + Self-Style | 0.000 | — | 0.000 | 0.812 | 3.0 |
| phy_008 | Pure H3 | 0.667 | — | 0.667 | 0.812 | 3.0 |
| phy_008 | v3.1 B4 Qwen | 0.667 | — | 0.667 | 0.312 | 1.0 |
| phy_008 | v3.1 B4 + Self-Style | 0.667 | — | 0.667 | 0.688 | 2.0 |

| 指标 | 子集 | 有效成对 | 无风格 | 有风格 | Δ 有−无 | Pure 同对 |
|---|---|---:|---:|---:|---:|---:|
| original_score | Medium | 4 | 0.503 | 0.628 | 0.124 | 0.183 |
| original_score | Hard | 4 | 0.429 | 0.533 | 0.104 | 0.535 |
| original_score | All8 | 8 | 0.466 | 0.581 | 0.114 | 0.359 |
| calibrated_score | Medium | 3 | 0.625 | 0.833 | 0.208 | 0.244 |
| calibrated_score | All8 | 3 | 0.625 | 0.833 | 0.208 | 0.244 |
| vlm_score | Medium | 4 | 0.859 | 0.984 | 0.125 | 0.797 |
| vlm_score | Hard | 4 | 0.429 | 0.533 | 0.104 | 0.535 |
| vlm_score | All8 | 8 | 0.644 | 0.759 | 0.115 | 0.666 |
| style_score | Medium | 4 | 0.297 | 0.562 | 0.266 | 0.969 |
| style_score | Hard | 4 | 0.641 | 0.828 | 0.188 | 0.812 |
| style_score | All8 | 8 | 0.469 | 0.695 | 0.227 | 0.891 |
| naturalness | Medium | 4 | 1.000 | 2.000 | 1.000 | 4.000 |
| naturalness | Hard | 4 | 2.500 | 3.000 | 0.500 | 3.000 |
| naturalness | All8 | 8 | 1.750 | 2.500 | 0.750 | 3.500 |

### B4 旧双尺 PASS / 扩展尺 FAIL：真实错误审计
共 7 题（P5 20题子集 5），错误可在同题重叠；规则错误分布：`{'signed_motion_heuristic': 1, 'motion_before_contact_annotation': 2, 'annotation_dependency': 2, 'weak_observed_motion': 1, 'short_readable_event': 1, 'observed_order_disagreement': 1}`。按原 prompt 复核的题级解释：`{'signed_motion_heuristic': 1, 'metadata_reversed_dependency': 3, 'metadata_self_dependency': 1, 'weak_action_or_centroid_limitation': 1, 'mixed_short_event_and_annotation': 1}`。
| 题目 | 实际校验证据 | 解释 |
|---|---|---|
| tc_spatial_0103 | event_signal:float {"net_peak_px": 33.9878, "signed_px": 0.5869, "world_move": 0.1788, "rotation_deg": 0} | 文字要求气球浮在羊下，不要求全程净向上。peak 33.9878px、末端 signed 0.5869px，净向上阈值误伤往返漂浮。 |
| tc_motion_0163 | event_order:drop {"reason": "observed successor begins before predecessor", "after": "land", "predecessor_onset_frame": 44, "successor_onset_frame": 1} | 提示词明确先下落后落地；drop 第 1 帧、land 第 44 帧，实际顺序符合文字，drop after land 是标注反向。 |
| tc_count_0074 | event_order:fly {"reason": "self dependency", "after": "fly", "predecessor_onset_frame": 1, "successor_onset_frame": 1} | 三架飞机飞行，fly after fly 属于自依赖；不能仅据此判定三架飞机的动作失真。 |
| tc_count_0109 | event_signal:paint_all {"net_peak_px": 1.5662, "world_move": 0.0095, "rotation_deg": 3.9667} | 画画需要局部肢体/笔触动作，root 净位移仅 1.5662px、世界位移 .0095、旋转 3.9667°；可疑真实动作不足，也说明整体质心不是局部动作的完备指标。 |
| phy_026 | event_signal:elastic {"readable_change_frames": 5}; event_order:throw {"reason": "self dependency", "after": "throw", "predecessor_onset_frame": 1, "successor_onset_frame": 1} | 球的下落和碰撞可见；弹性形变 5 帧，低于扩展尺 8 帧；throw after throw 是自依赖。短碰撞形变的合理性需看最终视频，不应等同真实物理失败。 |
| phy_028 | event_order:throw {"reason": "observed successor begins before predecessor", "after": "impact", "predecessor_onset_frame": 24, "successor_onset_frame": 1} | 提示词是先投球再触地；记录 throw 起始 1 帧、impact 24 帧，实际顺序符合文字，错误来自自编 throw after impact。 |
| phy_131 | event_order:hurl {"reason": "observed successor begins before predecessor", "after": "collide", "predecessor_onset_frame": 48, "successor_onset_frame": 1} | 蛋先飞向石头再碰撞，hurl 第 1 帧、collide 第 48 帧；实际顺序符合文字，依赖声明反了。 |

真实信号不足与自编事件标注/启发式阈值需分开。以上为实际规则与原 prompt 的审计，不修改旧校验，也不声称通过者具备完整物理正确性。

### 验证与清理
- 端到端验证：PASS；出片 28/28。
- 自有 GPU 清理：PASS。GPU6 永远排除。

### 可视化
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_overview.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_phy_008.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_phy_133.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_tc_count_0109.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_tc_count_0190.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_tc_motion_0007.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_tc_spatial_0103.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_vg_sample_0085.png
- experiments/20261202-p6_5-qwen-ir-v3_1/artifacts/figures/p65_style_vg_sample_0141.png
