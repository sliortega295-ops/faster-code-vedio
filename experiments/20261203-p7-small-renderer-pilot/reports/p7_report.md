# P7｜1.3B 小 Renderer 配对试点实测
状态：**COMPLETE**。新生成 40/40；历史 H3 24 条为冻结结果。
冻结清单 SHA256：`506f0e3e96e823962c1190a10c174bfd85e58fd6b9508ccd4f87577241adf10d`。所有 P6.5 引用输入和封盘报告 hash 校验通过。
## 1. 模型、生成耗时与显存
参数量为服务器本地 safetensors 张量元素之和（单个实际启用的 diffusion transformer，VACE 含控制分支；不含 VAE、T5、CLIP）。耗时为已出片样本均值，括号是有效样本数；显存为实测 torch peak reserved 最大值，另列 NVML 采样峰值。历史 H3 使用冻结服务时间，不重测。EdenLive 的服务时间从实测 offline 总墙钟扣除已独立计量的模型加载调用；原总墙钟保存在 CSV/JSON。各模型推理与服务的细分范围以 worker receipt 为准。
| 方法 | 出片 | 参数量 B | 原生分辨率/帧率 | 推理 s | 服务 s | 冷加载 s | 最大 reserved GiB | 最大 NVML GiB |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| Pure H3 20-step | 8/8 | 33.123 | 960×544 124@24 | 85.1 (8) | 108.2 (8) | 2.2 (8) | 80.9 | — |
| H3 20-step, keep=5 | 8/8 | 33.123 | 960×544 124@24 | 134.6 (8) | 167.1 (8) | 2.4 (8) | 93.1 | — |
| H3 + Self-Style-Ref | 8/8 | 33.123 | 960×544 124@24 | 245.9 (8) | 284.7 (8) | 2.4 (8) | 93.2 | — |
| Fun-Control 1.3B / depth | 8/8 | 1.565 | 832×480 81@16 | 101.4 (8) | 105.3 (8) | 65.9 (8) | 25.3 | 26.0 |
| VACE 1.3B / depth | 8/8 | 2.154 | 832×480 81@16 | 164.0 (8) | 167.5 (8) | 37.9 (8) | 28.4 | 29.3 |
| VACE / depth+style | 8/8 | 2.154 | 832×480 81@16 | 174.7 (8) | 178.6 (8) | 31.9 (8) | 28.4 | 29.3 |
| T2V 1.3B / SDEdit | 8/8 | 1.419 | 832×480 81@16 | 77.9 (8) | 81.2 (8) | 32.5 (8) | 26.9 | 27.9 |
| EdenLive 5B / RGB | 8/8 | 5.012 | 1280×704 121@24 | 23.8 (8) | 32.8 (8) | 31.1 (8) | 43.7 | 44.4 |

- 参数拆账：VACE = 1,418,996,800 个基座张量元素 + 734,975,232 个 VACE 控制分支元素。三套 Wan 都还加载 5,680,910,336 参数的文本编码器与 126,892,531 参数的 VAE；Fun 另有 1,193,014,785 参数的 CLIP。这里 1.3B 是扩散骨干的标称规模，不是整个管线。

## 2. Medium：原客观指标、校准去重、独立盲评
| 方法 | 原客观均分 | 严格通过 | 校准客观均分 | 校准通过 | VLM | 写实/外观 |
|---|---:|---|---:|---|---:|---:|
| Pure H3 20-step | 0.183 (4) | 0/4 (有效4) | 0.244 (3) | 0/4 (有效3) | 0.797 (4) | 0.969 (4) |
| H3 20-step, keep=5 | 0.503 (4) | 1/4 (有效4) | 0.625 (3) | 1/4 (有效3) | 0.859 (4) | 0.297 (4) |
| H3 + Self-Style-Ref | 0.628 (4) | 2/4 (有效4) | 0.833 (3) | 2/4 (有效3) | 0.984 (4) | 0.562 (4) |
| Fun-Control 1.3B / depth | 0.813 (4) | 4/4 (有效4) | 0.813 (4) | 4/4 (有效4) | 0.469 (4) | 0.562 (4) |
| VACE 1.3B / depth | 0.698 (4) | 2/4 (有效4) | 0.698 (4) | 2/4 (有效4) | 0.422 (4) | 0.344 (4) |
| VACE / depth+style | 0.613 (4) | 3/4 (有效4) | 0.613 (4) | 3/4 (有效4) | 0.359 (4) | 0.297 (4) |
| T2V 1.3B / SDEdit | 0.625 (4) | 2/4 (有效4) | 0.833 (3) | 2/4 (有效3) | 0.266 (4) | 0.031 (4) |
| EdenLive 5B / RGB | 0.742 (4) | 3/4 (有效4) | 0.990 (3) | 3/4 (有效3) | 0.375 (4) | 0.000 (4) |

## 3. Hard：冻结 VGIF 与 PhyGen 本地协议
| 方法 | Hard 均分 | 严格通过 | VGIF (2) | PhyGen (2) | 外观 | 自然度 /4 |
|---|---:|---|---:|---:|---:|---:|
| Pure H3 20-step | 0.535 (4) | 0/4 (有效4) | 0.738 (2) | 0.333 (2) | 0.812 (4) | 3.00 (4) |
| H3 20-step, keep=5 | 0.429 (4) | 0/4 (有效4) | 0.525 (2) | 0.333 (2) | 0.641 (4) | 2.50 (4) |
| H3 + Self-Style-Ref | 0.533 (4) | 0/4 (有效4) | 0.733 (2) | 0.333 (2) | 0.828 (4) | 3.00 (4) |
| Fun-Control 1.3B / depth | 0.477 (4) | 0/4 (有效4) | 0.454 (2) | 0.500 (2) | 0.578 (4) | 2.00 (4) |
| VACE 1.3B / depth | 0.396 (4) | 0/4 (有效4) | 0.458 (2) | 0.333 (2) | 0.562 (4) | 2.00 (4) |
| VACE / depth+style | 0.394 (4) | 0/4 (有效4) | 0.454 (2) | 0.333 (2) | 0.406 (4) | 1.25 (4) |
| T2V 1.3B / SDEdit | 0.287 (4) | 0/4 (有效4) | 0.242 (2) | 0.333 (2) | 0.016 (4) | 0.00 (4) |
| EdenLive 5B / RGB | 0.254 (4) | 0/4 (有效4) | 0.175 (2) | 0.333 (2) | 0.016 (4) | 0.00 (4) |

## 4. VACE 风格参考配对增量（style − depth）
| 指标 | 平均配对变化 | 有效对数 |
|---|---:|---:|
| original_score | -0.044 | 8 |
| calibrated_score | -0.085 | 4 |
| vlm_score | -0.032 | 8 |
| appearance_score | -0.102 | 8 |
| naturalness | -0.500 | 8 |
| service_seconds | 11.133 | 8 |

## 5. 深度、输入与评测验证
- 同时生成两路深度图耗时（8 题 CPU，每题墙钟包含 81 帧真正光栅化与两次视频编码）：均值 12.22s，范围 11.15–13.70s；既有白模 coding 时间不重复计入 Renderer 耗时。
- CPU 真深度：已校准 7.5 与 11.5 单位相机 Z 深度，测得 {'near': 7.499934196472168, 'far': 11.499882698059082}；两路近白、远黑。无视觉深度估计。
- Fun 使用官方 2025-04 commit 278a4c3（V1.0 控制权重），50 步 FlowMatchEuler，官方 shift=5，无 TeaCache，实际运行官方 PyTorch SDPA fallback（未另装 FlashAttention）。VACE UniPC flow_shift=3、官方 mask=None（内部全白 reactive 控制），50 步；SDEdit strength=0.7（实际 35 步）。所有 seed=42。
- P6.5 8 题无同题 EdenLive 成片，故补同一 B4 RGB proxy + 同一确定性首帧 / 语义映射，在原 4-step 适配器运行。
- VACE P7-VACE-01：首次 smoke 使用黑 mask，实际是保留原图；官方 prepare_source 在有 src_video/无 src_mask 时补 ones，已改为 mask=None 并原 seed 重跑。初次错误格式的输出和日志独立保存，不作为评分样本。
- 冻结评测代码只做 native FPS 时间标签适配，不改问答/评分/阈值。Medium 采用 P5 原 DINO/SAM/CoTracker 与 P6.5 的 NMS=.5+身份独占校准；Hard 采用 VGIF ST-DAG 与 PhyGen 三阶段本地适配。
- 预检让卡、依赖异常、重试及所有失败均保留在 launch/attempt receipts，不作为模型分数。

### 像素级外观保留诊断（不参与冻结评分）
对相同白模与最终成片按归一化时间取 8 帧、统一 320×184，统计 RGB MAE 和每通道误差均 ≤10 的像素比例，避免把几何正确误认为已完成写实渲染。
| 方法 | 样本数 | RGB MAE /255 | 三通道均接近白模 |
|---|---:|---:|---:|
| Fun-Control 1.3B / depth | 8 | 62.64 | 0.30% |
| VACE 1.3B / depth | 8 | 87.07 | 0.06% |
| VACE / depth+style | 8 | 71.68 | 0.86% |
| T2V 1.3B / SDEdit | 8 | 1.92 | 97.67% |
| EdenLive 5B / RGB | 8 | 1.94 | 97.66% |
本地 SDEdit scheduler CPU 验证确实加入非零噪声：初始 timestep=875，clean=0.125，noise=0.875，实际 35 步；不是关闭了噪声。EdenLive 取实际生成视频（121 帧），与 6fps/31 帧条件视频文件、哈希均不同。
## 6. 各题配对结果
| case | 方法 | 结构/客观 | 校准 | VLM | 外观 | 服务 s | 最大 torch reserved GiB | 结果 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| tc_spatial_0103 | Pure H3 20-step | 0.200 | 0.200 | 0.438 | 0.938 | 107.9 | 79.9 | PASS |
| tc_spatial_0103 | H3 20-step, keep=5 | 1.000 | 1.000 | 0.875 | 0.000 | 155.8 | 84.9 | PASS |
| tc_spatial_0103 | H3 + Self-Style-Ref | 1.000 | 1.000 | 0.938 | 0.312 | 284.9 | 89.5 | PASS |
| tc_spatial_0103 | Fun-Control 1.3B / depth | 1.000 | 1.000 | 0.062 | 0.312 | 107.2 | 25.3 | PASS |
| tc_spatial_0103 | VACE 1.3B / depth | 0.700 | 0.700 | 0.062 | 0.375 | 171.2 | 26.9 | PASS |
| tc_spatial_0103 | VACE / depth+style | 0.200 | 0.200 | 0.062 | 0.375 | 175.2 | 28.4 | PASS |
| tc_spatial_0103 | T2V 1.3B / SDEdit | 1.000 | 1.000 | 0.062 | 0.000 | 84.0 | 25.5 | PASS |
| tc_spatial_0103 | EdenLive 5B / RGB | 1.000 | 1.000 | 0.062 | 0.000 | 29.1 | 43.7 | PASS |
| tc_motion_0007 | Pure H3 20-step | 0.000 | — | 1.000 | 1.000 | 109.8 | 79.9 | PASS |
| tc_motion_0007 | H3 20-step, keep=5 | 0.139 | — | 1.000 | 0.562 | 160.8 | 89.5 | PASS |
| tc_motion_0007 | H3 + Self-Style-Ref | 0.136 | — | 1.000 | 0.562 | 282.2 | 89.5 | PASS |
| tc_motion_0007 | Fun-Control 1.3B / depth | 0.253 | 0.253 | 1.000 | 0.562 | 108.8 | 25.3 | PASS |
| tc_motion_0007 | VACE 1.3B / depth | 0.249 | 0.249 | 0.812 | 0.438 | 169.7 | 26.9 | PASS |
| tc_motion_0007 | VACE / depth+style | 0.251 | 0.251 | 0.500 | 0.312 | 185.8 | 28.4 | PASS |
| tc_motion_0007 | T2V 1.3B / SDEdit | 0.000 | — | 0.562 | 0.000 | 83.9 | 25.5 | PASS |
| tc_motion_0007 | EdenLive 5B / RGB | 0.000 | — | 0.625 | 0.000 | 34.0 | 43.7 | PASS |
| tc_count_0190 | Pure H3 20-step | 0.531 | 0.531 | 1.000 | 0.938 | 107.1 | 79.9 | PASS |
| tc_count_0190 | H3 20-step, keep=5 | 0.375 | 0.375 | 1.000 | 0.500 | 159.4 | 89.5 | PASS |
| tc_count_0190 | H3 + Self-Style-Ref | 0.500 | 0.500 | 1.000 | 0.500 | 272.4 | 89.5 | PASS |
| tc_count_0190 | Fun-Control 1.3B / depth | 1.000 | 1.000 | 0.438 | 0.562 | 102.9 | 25.3 | PASS |
| tc_count_0190 | VACE 1.3B / depth | 0.844 | 0.844 | 0.500 | 0.250 | 164.1 | 28.4 | PASS |
| tc_count_0190 | VACE / depth+style | 1.000 | 1.000 | 0.500 | 0.312 | 175.0 | 28.4 | PASS |
| tc_count_0190 | T2V 1.3B / SDEdit | 0.500 | 0.500 | 0.375 | 0.000 | 78.6 | 26.9 | PASS |
| tc_count_0190 | EdenLive 5B / RGB | 0.969 | 0.969 | 0.562 | 0.000 | 31.3 | 43.7 | PASS |
| tc_count_0109 | Pure H3 20-step | 0.000 | 0.000 | 0.750 | 1.000 | 106.6 | 79.9 | PASS |
| tc_count_0109 | H3 20-step, keep=5 | 0.500 | 0.500 | 0.562 | 0.125 | 154.6 | 89.5 | PASS |
| tc_count_0109 | H3 + Self-Style-Ref | 0.875 | 1.000 | 1.000 | 0.875 | 303.5 | 89.5 | PASS |
| tc_count_0109 | Fun-Control 1.3B / depth | 1.000 | 1.000 | 0.375 | 0.812 | 102.8 | 25.3 | PASS |
| tc_count_0109 | VACE 1.3B / depth | 1.000 | 1.000 | 0.312 | 0.312 | 163.7 | 28.4 | PASS |
| tc_count_0109 | VACE / depth+style | 1.000 | 1.000 | 0.375 | 0.188 | 174.6 | 28.4 | PASS |
| tc_count_0109 | T2V 1.3B / SDEdit | 1.000 | 1.000 | 0.062 | 0.125 | 78.1 | 26.9 | PASS |
| tc_count_0109 | EdenLive 5B / RGB | 1.000 | 1.000 | 0.250 | 0.000 | 31.0 | 43.7 | PASS |
| vg_sample_0141 | Pure H3 20-step | 0.817 | — | 0.817 | 0.812 | 107.5 | 80.9 | PASS |
| vg_sample_0141 | H3 20-step, keep=5 | 0.525 | — | 0.525 | 1.000 | 197.9 | 84.4 | PASS |
| vg_sample_0141 | H3 + Self-Style-Ref | 0.717 | — | 0.717 | 1.000 | 281.8 | 92.6 | PASS |
| vg_sample_0141 | Fun-Control 1.3B / depth | 0.517 | — | 0.517 | 0.312 | 108.4 | 25.2 | PASS |
| vg_sample_0141 | VACE 1.3B / depth | 0.375 | — | 0.375 | 0.562 | 173.6 | 26.9 | PASS |
| vg_sample_0141 | VACE / depth+style | 0.550 | — | 0.550 | 0.562 | 182.9 | 28.4 | PASS |
| vg_sample_0141 | T2V 1.3B / SDEdit | 0.150 | — | 0.150 | 0.000 | 82.8 | 25.5 | PASS |
| vg_sample_0141 | EdenLive 5B / RGB | 0.200 | — | 0.200 | 0.062 | 30.8 | 43.7 | PASS |
| vg_sample_0085 | Pure H3 20-step | 0.658 | — | 0.658 | 0.812 | 108.7 | 79.9 | PASS |
| vg_sample_0085 | H3 20-step, keep=5 | 0.525 | — | 0.525 | 0.812 | 183.0 | 85.0 | PASS |
| vg_sample_0085 | H3 + Self-Style-Ref | 0.750 | — | 0.750 | 0.812 | 284.0 | 93.2 | PASS |
| vg_sample_0085 | Fun-Control 1.3B / depth | 0.392 | — | 0.392 | 0.562 | 102.4 | 25.2 | PASS |
| vg_sample_0085 | VACE 1.3B / depth | 0.542 | — | 0.542 | 0.750 | 162.8 | 28.4 | PASS |
| vg_sample_0085 | VACE / depth+style | 0.358 | — | 0.358 | 0.562 | 177.9 | 28.4 | PASS |
| vg_sample_0085 | T2V 1.3B / SDEdit | 0.333 | — | 0.333 | 0.062 | 76.8 | 25.5 | PASS |
| vg_sample_0085 | EdenLive 5B / RGB | 0.150 | — | 0.150 | 0.000 | 33.8 | 43.7 | PASS |
| phy_133 | Pure H3 20-step | 0.000 | — | 0.000 | 0.812 | 110.5 | 79.9 | PASS |
| phy_133 | H3 20-step, keep=5 | 0.000 | — | 0.000 | 0.438 | 166.5 | 84.9 | PASS |
| phy_133 | H3 + Self-Style-Ref | 0.000 | — | 0.000 | 0.812 | 283.3 | 93.1 | PASS |
| phy_133 | Fun-Control 1.3B / depth | 0.333 | — | 0.333 | 0.875 | 102.5 | 25.2 | PASS |
| phy_133 | VACE 1.3B / depth | 0.000 | — | 0.000 | 0.500 | 163.4 | 28.4 | PASS |
| phy_133 | VACE / depth+style | 0.000 | — | 0.000 | 0.125 | 175.3 | 28.4 | PASS |
| phy_133 | T2V 1.3B / SDEdit | 0.000 | — | 0.000 | 0.000 | 77.1 | 25.5 | PASS |
| phy_133 | EdenLive 5B / RGB | 0.000 | — | 0.000 | 0.000 | 37.6 | 43.7 | PASS |
| phy_008 | Pure H3 20-step | 0.667 | — | 0.667 | 0.812 | 107.3 | 79.9 | PASS |
| phy_008 | H3 20-step, keep=5 | 0.667 | — | 0.667 | 0.312 | 158.5 | 93.1 | PASS |
| phy_008 | H3 + Self-Style-Ref | 0.667 | — | 0.667 | 0.688 | 286.0 | 93.1 | PASS |
| phy_008 | Fun-Control 1.3B / depth | 0.667 | — | 0.667 | 0.562 | 107.4 | 25.3 | PASS |
| phy_008 | VACE 1.3B / depth | 0.667 | — | 0.667 | 0.438 | 171.7 | 26.9 | PASS |
| phy_008 | VACE / depth+style | 0.667 | — | 0.667 | 0.375 | 182.4 | 28.4 | PASS |
| phy_008 | T2V 1.3B / SDEdit | 0.667 | — | 0.667 | 0.000 | 88.3 | 25.5 | PASS |
| phy_008 | EdenLive 5B / RGB | 0.667 | — | 0.667 | 0.000 | 35.0 | 43.7 | PASS |

### 关键帧人工复核（不修改任何冻结分数）
- **tc_count_0190：风筝 vs 飞机的语义差异。** 原 prompt 是 two kites + one balloon。真实白模的两个形状类似飞机；Fun 和 VACE 保持了数量/轨迹却仍渲染出类似飞机的物体。H3 控制组更接近风筝的语义。即便检测/计数分高，也不等于原 prompt 完全正确；须同时查看 VLM 与实际帧。
- **phy_133：瓶子碰岩石。** 白模可见的是圆柱靠近巨大方块，抽样首/中/末帧没有明确碎裂。Fun 把材质转成有外观的瓶和障碍，但不能仅凭这个简单接触补出正确碎裂因果。H3 的末帧也可见高饱和红色泄漏。这里不能把所有失败归咎于 Renderer。
- **VACE：可见条纹及 patch 风格泄漏。** 在 tc_spatial_0103、tc_count_0190、phy_133 的正确 mask 结果中有背景横条；风格 arm 在 phy_133 可见块状材质。理想几何深度与训练时估计深度的分布差异是待检验解释，不是已证实因果。VACE 的 reference 条件并不保证只传风格。
- **SDEdit/EdenLive：结构照搬不等于渲染成功。** RGB 像素诊断与盲评外观共同显示，此配置下两者大量保留原白模颜色与形状。EdenLive 首帧也是原白模，因此不能据此泛化为该模型在有高质量风格首帧时仍失败。

## 7. 结论范围及 GPU 释放
- 本试点 8 题是已冻结的风格配对代表子集，不能外推为全 benchmark 排名。未出片/无有效检测不当作零分凑均值。
- Wan 与 H3/Eden 的原生大小、步数与模型编码器不同，实测服务耗时可作部署比较，不是同算量的 kernel 加速比。
- Medium 4 题中，小模型/Eden 的原协议最高均分为 **Fun-Control 1.3B / depth 0.813**，H3 keep=5 为 0.503；配对差 +0.310。
- Hard 4 题中，小模型/Eden 的原协议最高均分为 **Fun-Control 1.3B / depth 0.477**，H3 keep=5 为 0.429；配对差 +0.048。
- Fun-Control 1.3B / depth：服务时间 105.3s（相对 H3 1.59×），外观均分 0.570。
- VACE 1.3B / depth：服务时间 167.5s（相对 H3 1.00×），外观均分 0.453。
- VACE / depth+style：服务时间 178.6s（相对 H3 0.94×），外观均分 0.352。
- T2V 1.3B / SDEdit：服务时间 81.2s（相对 H3 2.06×），外观均分 0.023。
- EdenLive 5B / RGB：服务时间 32.8s（相对 H3 5.09×），外观均分 0.008。
- 是否替换主 Renderer 应看同题结构、外观和时间三个维度的配对差，不因标称参数小就直接锁定；该试点不据此自动改动主线 H3。
- 控制器：COMPLETE，剩余自有计算进程：[]，评测缺失：[]。GPU 6 全程排除。

## 8. 关键帧并排图
- [tc_spatial_0103_paired.png](../artifacts/figures/tc_spatial_0103_paired.png)
- [tc_motion_0007_paired.png](../artifacts/figures/tc_motion_0007_paired.png)
- [tc_count_0190_paired.png](../artifacts/figures/tc_count_0190_paired.png)
- [tc_count_0109_paired.png](../artifacts/figures/tc_count_0109_paired.png)
- [vg_sample_0141_paired.png](../artifacts/figures/vg_sample_0141_paired.png)
- [vg_sample_0085_paired.png](../artifacts/figures/vg_sample_0085_paired.png)
- [phy_133_paired.png](../artifacts/figures/phy_133_paired.png)
- [phy_008_paired.png](../artifacts/figures/phy_008_paired.png)

## 9. 最终验证和总览图
- [质量—耗时—外观总览](../artifacts/figures/p7_tradeoffs.png)
- [风筝计数题的真实中间帧总览](../artifacts/figures/p7_kite_demo.png)
- [最终独立校验](p7_final_verification.json)：40/40 视频、40/40 VLM、40/40 外观、20/20 原客观、20/20 校准客观；所有视频及评分哈希一致；39 个严格空卡启动预检通过；GPU 6 永不使用；所有自有 GPU 进程清零。上游 3 个仓库干净。
