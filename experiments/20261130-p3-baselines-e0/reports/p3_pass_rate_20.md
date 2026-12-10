# P3 — 20-Pilot 纯文生视频一次通过率
**状态：PASS；冻结时间：2026-11-30T18:40:34.663504+00:00**
Manifest：experiments/20261130-p3-baselines-e0/configs/pilot_20_manifest.json（SHA-256 84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89）。生成前按类别内 SHA256 排序选题，各10题；E0的4题也同一时刻冻结。未按生成结果挑题。
官方来源：[VGIF-Bench paper](https://arxiv.org/abs/2607.13527)、[VGIF-Score released code](https://github.com/PRIS-CV/VGIF-SCORE)、[VGIF official dataset](https://huggingface.co/datasets/Notyourkev/VGIF-Bench)；[PhyGenBench paper](https://arxiv.org/abs/2410.05363)、[PhyGenEval released code](https://github.com/OpenGVLab/PhyGenBench)。具体 commit、数据 SHA、分层候选全集见 JSON。
VGIF 相近类别包括层次空间运镜、室内外过渡、重复门廊及遮挡重现；未找到严格镜头移开后回访原区间的完全对应原题，以相近任务覆盖。
H3 原生 t2va base transformer，seed42、20次实际更新（21 sigma 点）、960×544/124f/24FPS，纯文字，无 proxy/参考图。一次生成，不重抽。
VGIF 使用发布版 ST-DAG 依赖计分与 AutoRubric（Cin/Pur/Mot/Phy），本地 Qwen3.8-27B 替代原评测模型；主分数用发布代码 rating/5，同时保留论文 (rating−1)/4 归一化。PhyGen 使用官方单图、多图、视频自然度三阶段原问题/描述，Qwen 替代原 CLIP/VQAScore/GPT4o 等模型，因此**不是官方排行榜可直接横比的原始分数**。
预冻结操作性通过门槛（非官方二值规则）：VGIF objective≥0.8、所有 causal QA 得分、平均 rubric≥3；PhyGen 三阶段均≥2。
## 一次直出通过率
**2/20 = 10.0%**（有效评分 20，语义失败 18，技术缺失 0）。Wilson 95% 区间 2.8%–30.1%。

| 数据集 | 通过/计划 | 有效评分 | 平均 Score | 平均 H3 进程秒 | 平均峰值 MiB |
|---|---:|---:|---:|---:|---:|
| VGIF | 1/10 | 10 | 0.610 | 271.4 | 133316 |
| PhyGen | 1/10 | 10 | 0.333 | 259.2 | 133460.6 |

## 20 题逐项结果

| ID | 分层 | VGIF Obj | VGIF Sub | Causal | Phy single/multi/video | 主 Score | Pass | H3 秒 | Max MiB |
|---|---|---:|---:|---|---|---:|---|---:|---:|
| vg_sample_0138 | layered_layout | 0.500 | 0.650 | 0/2 | — | 0.575 | 未通过 | 287.6 | 133315 |
| vg_sample_0146 | multi_actor_layout | 0.556 | 0.750 | 0/2 | — | 0.653 | 未通过 | 273.8 | 133315 |
| vg_sample_0166 | camera_layered_traversal | 0.444 | 0.800 | 0/2 | — | 0.622 | 未通过 | 277.2 | 133325 |
| vg_sample_0155 | camera_in_out | 0.812 | 0.700 | 0/2 | — | 0.756 | 未通过 | 272.8 | 133315 |
| vg_sample_0159 | repeat_view_reflection | 0.400 | 0.550 | 0/2 | — | 0.475 | 未通过 | 269.9 | 133315 |
| vg_sample_0134 | occlusion_reappearance | 0.533 | 0.700 | 0/2 | — | 0.617 | 未通过 | 264.7 | 133315 |
| vg_sample_0082 | domino_chain | 1.000 | 0.800 | 1/1 | — | 0.900 | 通过 | 279.7 | 133315 |
| vg_sample_0107 | force_transfer | 0.250 | 0.750 | 0/0 | — | 0.500 | 未通过 | 260.2 | 133315 |
| vg_sample_0105 | fragile_causal_break | 0.286 | 0.550 | 0/1 | — | 0.418 | 未通过 | 258.6 | 133315 |
| vg_sample_0027 | return_persistent_state | 0.412 | 0.750 | 0/2 | — | 0.581 | 未通过 | 269.5 | 133315 |
| phy_003 | Gravity | — | — | — | 0/0/1 | 0.000 | 未通过 | 267.4 | 133507 |
| phy_007 | Buoyancy | — | — | — | 0/0/1 | 0.000 | 未通过 | 257.6 | 133507 |
| phy_011 | Stress | — | — | — | 2/0/2 | 0.333 | 未通过 | 258.8 | 133509 |
| phy_028 | Elasticity | — | — | — | 0/0/1 | 0.000 | 未通过 | 268.0 | 133509 |
| phy_032 | Friction | — | — | — | 3/2/3 | 1.000 | 通过 | 259.1 | 133271 |
| phy_131 | Hardness | — | — | — | 1/0/1 | 0.333 | 未通过 | 257.5 | 133509 |
| phy_061 | Reflection | — | — | — | 0/0/3 | 0.333 | 未通过 | 255.4 | 133509 |
| phy_066 | Refraction | — | — | — | 2/0/3 | 0.667 | 未通过 | 249.3 | 133271 |
| phy_098 | Melting | — | — | — | 0/0/0 | 0.000 | 未通过 | 258.0 | 133507 |
| phy_123 | Color | — | — | — | 3/0/3 | 0.667 | 未通过 | 260.6 | 133507 |

## 失败类型（可重叠）

| 诊断 | 直接错误问题/阶段数 | 直接错误案例数 | 依赖阻断节点数 | 阻断案例数 |
|---|---:|---:|---:|---:|
| action_state_other | 8 | 5 | 25 | 8 |
| camera_view | 1 | 1 | 5 | 3 |
| layout | 10 | 7 | 3 | 3 |
| occlusion_reappearance | 0 | 0 | 2 | 2 |
| physical_causal | 0 | 0 | 20 | 9 |
| physical_causal_order | 9 | 9 | 0 | 0 |
| physical_key_phenomenon | 6 | 6 | 0 | 0 |
| physical_naturalness | 5 | 5 | 0 | 0 |

VGIF 因上游依赖未通过而阻断的节点数：55；存在 causal QA 未获分的 VGIF 案例数：8。直接错误与依赖阻断分开统计。
宽松敏感性分析（不作为主门槛）：4/20 = 20.0%。
## 对 P4 的决策
Selective verification/correction outer loop recommended; not a population estimate.
这是确定性困难任务分层 pilot，不是完整基准总体的无偏估计；小样本区间和本地判分器偏差均须保留。
