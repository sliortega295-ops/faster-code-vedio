# P4.5 — BAM-4D v2 冻结评测
**状态：PARTIAL；计划 48 个 Coding / 56 成片，当前完整闭环 53/56；可编译代理 45/48。**
严格复用 P3 冻结的 20 题 / 4 E0、原评测脚本和 adapter；基线直接复用其实际结果，不重抽。H3 20-step keep=5 seed42 video-only，无参考图，无 unconditional Video-First；BAM 仅追加确定性的颜色-主体图例。EdenLive 4-step 两个 backbone 共 8 条，图像条件为同一 proxy 的解码首帧，不用外部参考。
P3 manifest SHA256: 84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89；P4 protocol SHA256: 7af72e7c7948bcae9e42c03e9f2c748ebdcf576559c9d6dc4aa05ff8f45644a1。
P2 的测试最小通过档 32 px / 8 frames 被写进投影门槛（不是连续极限的证明），48 px / 12 frames 仅建议值、不触发修补，64 px / 16f 平滑饱和；L1/L3 四题 Quality 均值分别 +1.75/+4.75。IR 用通用几何与秒制轨迹，实际 Color-ID 半分辨率光栅按源像素面积×4，16×16/4f 网格；尺2仅 hero 或 group_id 的并集硬门槛，prop尺寸/遮挡豁免，非声明遮挡>90%才触发；尺1确定性贴地/移动支撑与接触/prop/liquid 豁免，非接触刚体最小边长25%深度近似碰撞；世界尺是有限状态与事件断言，不是完整物理求解器。校验失败到预算上限则保留最后可编译代理并标为未验收，不能冒充 gate PASS。评测原问题不会进入 Coding。
## 20-Pilot 主结果

| Method | Benchmark | 有效/计划 | 严格通过 | Mean | Coding s | H3 s | Judge s | Input K | Output K | Reasoning K | Avg IR tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pure | VGIF | 10/10 | 1/10 | 0.610 | — | 271.4 | 452.8 | — | — | — | — |
| pure | PhyGen | 10/10 | 1/10 | 0.333 | — | 259.2 | 599.0 | — | — | — | — |
| pure | all | 20/20 | 2/20 | 0.471 | — | 265.3 | 525.9 | — | — | — | — |
| qwen | VGIF | 9/10 | 0/10 | 0.594 | 656.2 | 369.6 | 441.6 | 17.3 | 11.8 | 3.4 | 2819.2 |
| qwen | PhyGen | 9/10 | 0/10 | 0.444 | 383.0 | 362.9 | 569.2 | 11.4 | 6.4 | 3.4 | 1470.9 |
| qwen | all | 18/20 | 0/20 | 0.519 | 519.6 | 366.2 | 505.4 | 14.4 | 9.1 | 3.4 | 2145.1 |
| closed | VGIF | 10/10 | 1/10 | 0.612 | 670.5 | 358.3 | 386.7 | 93.0 | 16.8 | 10.4 | 5075.5 |
| closed | PhyGen | 10/10 | 3/10 | 0.533 | 256.8 | 355.2 | 357.8 | 63.2 | 6.0 | 3.8 | 2117.1 |
| closed | all | 20/20 | 4/20 | 0.573 | 463.7 | 356.7 | 372.3 | 78.1 | 11.4 | 7.1 | 3596.3 |

分数均值基于有效视频；严格通过率分母为预冻结题数，缺失单列。输入/输出/推理是已知 Coding 回执均值；Judge s 为最终评测回执耗时（重启场景不代表累计成本）；每个请求的全尝试累计客户端秒数、可核验后端超时账单与 token 覆盖另存 JSON/CSV。跨 benchmark 总均值仅描述性。

### 分维度结果（原评测口径）

| Method | VGIF Obj | VGIF Sub | Causal accuracy | Cin | Pur | Mot | Phy | Phy single | Phy multi | Phy naturalness |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pure | 0.519 | 0.700 | 0.062 | 3.400 | 3.400 | 3.800 | 3.400 | 1.100 | 0.200 | 1.800 |
| qwen | 0.533 | 0.656 | 0.071 | 3.333 | 3.556 | 3.444 | 2.778 | 1.889 | 0.222 | 2 |
| closed | 0.554 | 0.670 | 0.250 | 3.300 | 3.600 | 3.400 | 3.100 | 1.900 | 0.900 | 1.900 |

### 同题分维度增量（BAM − Pure，配对有效题）

| Backbone | Benchmark | n | Score Δ | 分维度 Δ |
|---|---|---:|---:|---|
| qwen | VGIF | 9 | -0.015 | objective:0.015, subjective:-0.044, Cin:-0.111, Pur:0.222, Mot:-0.333, Phy:-0.667, causal_accuracy:0.000 |
| qwen | PhyGen | 9 | 0.074 | single:0.667, multi:0, video_naturalness:0, raw_mean:0.222 |
| closed | VGIF | 10 | 0.002 | objective:0.035, subjective:-0.030, Cin:-0.100, Pur:0.200, Mot:-0.400, Phy:-0.300, causal_accuracy:0.188 |
| closed | PhyGen | 10 | 0.200 | single:0.800, multi:0.700, video_naturalness:0.100, raw_mean:0.533 |

### 共同评测与总方法代价（每题平均）

| Method | Coding+renderer s | Judge s | Judge input K | Judge output K | Judge reasoning K | Gate accepted /20 |
|---|---:|---:|---:|---:|---:|---:|
| pure | 265.3 | 525.9 | 52.3 | 10.1 | — | — |
| qwen | 824.1 | 505.4 | 55.6 | 19.6 | — | 0/20 |
| closed | 820.4 | 372.3 | 51.5 | 7.5 | — | 18/20 |

### 20题逐项

| Pilot | Pure score / pass | BAM v2 Qwen score / pass | BAM v2 flagship score / pass |
|---|---|---|---|
| vg_sample_0138 | 0.575/否 | 0.631/否 | 0.669/否 |
| vg_sample_0146 | 0.653/否 | 0.631/否 | 0.467/否 |
| vg_sample_0166 | 0.622/否 | 0.711/否 | 0.792/否 |
| vg_sample_0155 | 0.756/否 | 0.669/否 | 0.875/是 |
| vg_sample_0159 | 0.475/否 | 0.508/否 | 0.633/否 |
| vg_sample_0134 | 0.617/否 | —/— | 0.325/否 |
| vg_sample_0082 | 0.900/是 | 0.600/否 | 0.739/否 |
| vg_sample_0107 | 0.500/否 | 0.558/否 | 0.583/否 |
| vg_sample_0105 | 0.418/否 | 0.454/否 | 0.429/否 |
| vg_sample_0027 | 0.581/否 | 0.585/否 | 0.610/否 |
| phy_003 | 0.000/否 | 0.333/否 | 0.333/否 |
| phy_007 | 0.000/否 | 0.000/否 | 0.000/否 |
| phy_011 | 0.333/否 | 0.333/否 | 0.667/否 |
| phy_028 | 0.000/否 | 0.333/否 | 0.333/否 |
| phy_032 | 1.000/是 | 0.667/否 | 1.000/是 |
| phy_131 | 0.333/否 | 0.333/否 | 0.333/否 |
| phy_061 | 0.333/否 | 0.667/否 | 0.333/否 |
| phy_066 | 0.667/否 | 0.667/否 | 0.333/否 |
| phy_098 | 0.000/否 | —/— | 1.000/是 |
| phy_123 | 0.667/否 | 0.667/否 | 1.000/是 |

## 4-E0 正面对比：逐项实际成本与分数

| Case | 方法 | Backbone | Coding | Input K | Cached K | Output K | Reason K | Coding s | Proxy ops s | H3 s | Score | Strict pass | Eden score |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| vg_sample_0166 | pure | none | NO_CODING | — | — | — | — | — | — | 277.2 | 0.622 | 否 | — |
| vg_sample_0166 | cvm | qwen | PASS | 633.7 | 0.0 | 75.6 | 51.7 | 4111.9 | 144.9 | 347.4 | 0.708 | 否 | — |
| vg_sample_0166 | cvm | closed | PASS | 256.9 | 52.5 | 24.5 | 7.0 | 883.2 | 152.6 | 347.1 | 0.736 | 否 | — |
| vg_sample_0166 | coda | qwen | PASS | 1810.7 | 0.0 | 148.1 | 97.1 | 8157.4 | 598.1 | 344.9 | 0.711 | 否 | — |
| vg_sample_0166 | coda | closed | PASS | 3561.4 | 876.5 | 55.4 | 16.1 | 3721.0 | 664.5 | 358.6 | 0.844 | 否 | — |
| vg_sample_0166 | ours | qwen | PASS | 16.7 | 0.0 | 7.8 | 3.6 | 482.2 | 70.7 | 353.2 | 0.711 | 否 | 0.150 |
| vg_sample_0166 | ours | closed | PASS | 196.8 | 10.5 | 27.3 | 18.1 | 947.2 | 95.2 | 347.9 | 0.792 | 否 | 0.661 |
| vg_sample_0082 | pure | none | NO_CODING | — | — | — | — | — | — | 279.7 | 0.900 | 是 | — |
| vg_sample_0082 | cvm | qwen | PASS | 227.8 | 0.0 | 57.5 | 44.3 | 2988.0 | 69.3 | 350.4 | 0.622 | 否 | — |
| vg_sample_0082 | cvm | closed | PASS | 228.3 | 42.0 | 17.7 | 6.1 | 709.9 | 128.8 | 374.6 | 0.817 | 否 | — |
| vg_sample_0082 | coda | qwen | FAIL | 12465.0 | 0.0 | 398.0 | 209.6 | 22227.7 | 2400.3 | — | — | — | — |
| vg_sample_0082 | coda | closed | PASS | 7015.4 | 1776.9 | 78.6 | 28.7 | 5450.8 | 987.5 | 346.8 | 0.650 | 否 | — |
| vg_sample_0082 | ours | qwen | PASS | 18.4 | 0.0 | 9.6 | 3.6 | 559.1 | 59.8 | 364.8 | 0.600 | 否 | 0.714 |
| vg_sample_0082 | ours | closed | PASS | 172.5 | 142.0 | 5.6 | 1.3 | 908.6 | 59.4 | 362.8 | 0.739 | 否 | 0.519 |
| phy_028 | pure | none | NO_CODING | — | — | — | — | — | — | 268.0 | 0.000 | 否 | — |
| phy_028 | cvm | qwen | PASS | 495.2 | 0.0 | 76.4 | 55.2 | 4004.1 | 90.3 | 368.5 | 0.000 | 否 | — |
| phy_028 | cvm | closed | PASS | 240.5 | 42.0 | 16.6 | 6.5 | 702.2 | 119.7 | 375.0 | 0.333 | 否 | — |
| phy_028 | coda | qwen | PASS | 3113.1 | 0.0 | 125.1 | 86.4 | 6992.9 | 457.9 | 342.3 | 0.333 | 否 | — |
| phy_028 | coda | closed | PASS | 3926.2 | 1125.5 | 41.7 | 13.6 | 2864.4 | 523.3 | 366.7 | 0.000 | 否 | — |
| phy_028 | ours | qwen | PASS | 9.7 | 0.0 | 4.6 | 3.3 | 285.9 | 52.1 | 363.0 | 0.333 | 否 | 0.000 |
| phy_028 | ours | closed | PASS | 167.4 | 10.5 | 3.4 | 1.4 | 284.9 | 30.7 | 357.7 | 0.333 | 否 | 0.333 |
| phy_131 | pure | none | NO_CODING | — | — | — | — | — | — | 257.5 | 0.333 | 否 | — |
| phy_131 | cvm | qwen | PASS | 433.8 | 0.0 | 75.9 | 50.4 | 4100.1 | 105.7 | 342.6 | 0.333 | 否 | — |
| phy_131 | cvm | closed | PASS | 219.9 | 42.0 | 16.6 | 5.8 | 773.0 | 165.2 | 376.6 | 0.333 | 否 | — |
| phy_131 | coda | qwen | PASS | 3583.9 | 0.0 | 227.8 | 161.1 | 12602.5 | 1227.3 | 329.4 | 0.000 | 否 | — |
| phy_131 | coda | closed | PASS | 4231.1 | 940.0 | 46.6 | 18.0 | 3137.1 | 650.8 | 373.3 | 0.333 | 否 | — |
| phy_131 | ours | qwen | PASS | 10.9 | 0.0 | 5.4 | 3.2 | 313.9 | 40.2 | 372.2 | 0.333 | 否 | 0.333 |
| phy_131 | ours | closed | PASS | 41.6 | 31.5 | 6.2 | 4.0 | 254.6 | 24.3 | 355.4 | 0.333 | 否 | 0.333 |

Proxy ops：P3 为所有实际远机 renderer 子进程总秒数，BAM 为所有编译/校验（含离屏投影、预览）和最终代理渲染的执行窗口，更保守，非严格同一单次 raster 延迟；最终 proxy 编码耗时另列 JSON。Coding 秒包含全部模型和工具开销。已知 token 不将 missing usage 视为 0。

### 同题同 backbone 压缩/加速（P3 baseline / BAM）

| Case | Backbone | Baseline | Input× | Output× | Reasoning× | Coding× | Proxy ops× | H3× | Score Δ |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| vg_sample_0166 | qwen | cvm | 37.97 | 9.66 | 14.45 | 8.53 | 2.05 | 0.98 | 0.003 |
| vg_sample_0166 | qwen | coda | 108.48 | 18.91 | 27.12 | 16.92 | 8.46 | 0.98 | -0.000 |
| vg_sample_0082 | qwen | cvm | 12.41 | 5.98 | 12.39 | 5.34 | 1.16 | 0.96 | -0.022 |
| vg_sample_0082 | qwen | coda | 679.11 | 41.42 | 58.55 | 39.75 | 40.16 | — | — |
| phy_028 | qwen | cvm | 51.10 | 16.66 | 16.63 | 14.00 | 1.73 | 1.01 | 0.333 |
| phy_028 | qwen | coda | 321.27 | 27.26 | 26.00 | 24.46 | 8.79 | 0.94 | 0.000 |
| phy_131 | qwen | cvm | 39.83 | 13.96 | 15.71 | 13.06 | 2.63 | 0.92 | 0.000 |
| phy_131 | qwen | coda | 329.07 | 41.93 | 50.20 | 40.15 | 30.54 | 0.88 | 0.333 |
| vg_sample_0166 | closed | cvm | 1.31 | 0.90 | 0.38 | 0.93 | 1.60 | 1.00 | 0.056 |
| vg_sample_0166 | closed | coda | 18.10 | 2.03 | 0.89 | 3.93 | 6.98 | 1.03 | -0.053 |
| vg_sample_0082 | closed | cvm | 1.32 | 3.17 | 4.60 | 0.78 | 2.17 | 1.03 | -0.078 |
| vg_sample_0082 | closed | coda | 40.68 | 14.05 | 21.66 | 6.00 | 16.64 | 0.96 | 0.089 |
| phy_028 | closed | cvm | 1.44 | 4.95 | 4.51 | 2.46 | 3.89 | 1.05 | 0.000 |
| phy_028 | closed | coda | 23.45 | 12.39 | 9.42 | 10.05 | 17.02 | 1.03 | 0.333 |
| phy_131 | closed | cvm | 5.28 | 2.69 | 1.46 | 3.04 | 6.81 | 1.06 | 0.000 |
| phy_131 | closed | coda | 101.64 | 7.55 | 4.52 | 12.32 | 26.82 | 1.05 | 0.000 |

### 成对总成本压缩（同题之和；基线失败开销保留）

| Baseline/Backbone | 有效成本配对 | 评分配对 | Input× | Output× | Reasoning× | Coding× | Proxy ops× | Score Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cvm:qwen | 4 | 4 | 32.19 | 10.40 | 14.74 | 9.26 | 1.84 | 0.078 |
| coda:qwen | 4 | 3 | 377.02 | 32.74 | 40.48 | 30.45 | 21.03 | 0.111 |
| cvm:closed | 4 | 4 | 1.64 | 1.78 | 1.02 | 1.28 | 2.70 | -0.006 |
| coda:closed | 4 | 4 | 32.40 | 5.24 | 3.07 | 6.33 | 13.49 | 0.092 |

### E0 分组结果

| Method | 有效 / 4 | Strict pass | Mean score | Mean coding s | Mean IR tokens |
|---|---:|---:|---:|---:|---:|
| pure | 4/4 | 1/4 | 0.464 | — | — |
| cvm:qwen | 4/4 | 0/4 | 0.416 | 3801.0 | — |
| cvm:closed | 4/4 | 0/4 | 0.555 | 767.1 | — |
| coda:qwen | 3/4 | 0/4 | 0.348 | 12495.1 | — |
| coda:closed | 4/4 | 0/4 | 0.457 | 3793.3 | — |
| ours:qwen | 4/4 | 0/4 | 0.494 | 410.3 | 2403.5 |
| ours:closed | 4/4 | 0/4 | 0.549 | 598.8 | 3770.8 |

## EdenLive 跨渲染器

| Backbone | 有效 / 4 | Mean score | Strict pass | Mean Eden s |
|---|---:|---:|---:|---:|
| qwen | 4/4 | 0.299 | 0/4 | 104.0 |
| closed | 4/4 | 0.462 | 0/4 | 102.1 |

## 4-E0 Qwen 消融

| Variant | 有效 /4 | Mean score | Strict pass | Symbolic both-pass /4 | Coding s | Input K | Output K | Reason K | Repairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 4/4 | 0.494 | 0/4 | 0/4 | 410.3 | 13.9 | 6.9 | 3.4 | 3 |
| no_ruler2 | 3/4 | 0.431 | 0/4 | 0/4 | 395.6 | 13.7 | 6.6 | 3.5 | 3 |
| history | 4/4 | 0.501 | 0/4 | 0/4 | 421.2 | 28.7 | 7.0 | 3.4 | 3 |
| cvm | 4/4 | 0.416 | 0/4 | — | 3801.0 | 447.6 | 71.4 | 50.4 | — |

| Case | Variant | Score | Coding s | Input K | Both-pass | Repair calls |
|---|---|---:|---:|---:|---|---:|
| vg_sample_0166 | full | 0.711 | 482.2 | 16.7 | 否 | 3 |
| vg_sample_0166 | no_ruler2 | — | 370.7 | 16.1 | — | 3 |
| vg_sample_0166 | history | 0.739 | 414.8 | 34.1 | 否 | 3 |
| vg_sample_0166 | cvm | 0.708 | 4111.9 | 633.7 | — | — |
| vg_sample_0082 | full | 0.600 | 559.1 | 18.4 | 否 | 3 |
| vg_sample_0082 | no_ruler2 | 0.625 | 505.9 | 18.5 | 否 | 3 |
| vg_sample_0082 | history | 0.600 | 579.9 | 44.8 | 否 | 3 |
| vg_sample_0082 | cvm | 0.622 | 2988.0 | 227.8 | — | — |
| phy_028 | full | 0.333 | 285.9 | 9.7 | 否 | 3 |
| phy_028 | no_ruler2 | 0.333 | 401.3 | 9.8 | 否 | 3 |
| phy_028 | history | 0.333 | 363.1 | 17.1 | 否 | 3 |
| phy_028 | cvm | 0.000 | 4004.1 | 495.2 | — | — |
| phy_131 | full | 0.333 | 313.9 | 10.9 | 否 | 3 |
| phy_131 | no_ruler2 | 0.333 | 304.6 | 10.2 | 否 | 3 |
| phy_131 | history | 0.333 | 327.0 | 18.7 | 否 | 3 |
| phy_131 | cvm | 0.333 | 4100.1 | 433.8 | — | — |

no_ruler2 / history 与 Full 复用同一个初始 IR，组间仅改变修补上下文或校验门控，后验投影不计入 no_ruler2 成本。独立运行等价账单包含同一初始请求一次，实际物理调用不重复。CVM-Qwen 是 P3 不使用 IR 的外部参考，并非纯净的单因素移除。
## 双尺校准（最终有效 H3；Kendall tau-b / Spearman rho）

| 范围 | Predictor | n | Kendall τ-b | Spearman ρ |
|---|---|---:|---:|---:|
| all | both_pass | 38 | 0.128 | 0.150 |
| all | world_score | 38 | 0.067 | 0.129 |
| all | projection_margin | 38 | 0.010 | 0.016 |
| all | joint_margin | 38 | -0.006 | -0.013 |
| qwen | both_pass | 18 | — | — |
| qwen | world_score | 18 | 0.102 | 0.178 |
| qwen | projection_margin | 18 | 0.055 | 0.094 |
| qwen | joint_margin | 18 | -0.020 | -0.008 |
| closed | both_pass | 20 | 0.200 | 0.233 |
| closed | world_score | 20 | 0.000 | 0.037 |
| closed | projection_margin | 20 | -0.181 | -0.231 |
| closed | joint_margin | 20 | -0.191 | -0.275 |
| VGIF | both_pass | 19 | 0.237 | 0.282 |
| VGIF | world_score | 19 | 0.265 | 0.362 |
| VGIF | projection_margin | 19 | 0.035 | 0.090 |
| VGIF | joint_margin | 19 | 0.094 | 0.142 |
| PhyGen | both_pass | 19 | 0.086 | 0.093 |
| PhyGen | world_score | 19 | -0.076 | -0.107 |
| PhyGen | projection_margin | 19 | 0.014 | -0.006 |
| PhyGen | joint_margin | 19 | -0.035 | -0.061 |
| ablations_exploratory | both_pass | 45 | 0.150 | 0.175 |
| ablations_exploratory | world_score | 45 | 0.103 | 0.189 |
| ablations_exploratory | projection_margin | 45 | 0.056 | 0.082 |
| ablations_exploratory | joint_margin | 45 | 0.047 | 0.066 |

Full 双尺通过 18/40，门槛接受 18/40；预算耗尽但可编译代理 20。尺1 <0.5s 的已测单元 45/45（所有轮次最大值），总最大 0.203s。Full IR 在800–2000 token范围 12/38。常数或样本不足的相关系数标—，不捏造；相关性仅 Pilot 描述，不是因果证明。
## 证据状态与未完成单元
清理状态：PASS。无效/缺失视频与真实零分明确区分。

- p45__full__qwen__vg_sample_0134：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs
- p45__full__qwen__phy_098：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs
- p45__no_ruler2__qwen__vg_sample_0166：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs

全部 56 个单元的绝对路径、元数据、哈希验证、工具诊断、逐维指标、token覆盖和原始收据索引保存在 summary JSON；CSV 供论文复算。官方 VGIF/PhyGen 问题与 P3 本地 Qwen 适配保持一致，非原始官方排行榜横比。结论需保留单 seed / 20 题的小样本限制。

## 封盘工程结论与方法边界

- all：双尺通过成片 18 条，语义通过 4 条、均分 0.584；双尺未通过但可编译成片 20 条，语义通过 0 条、均分 0.514。
- qwen：双尺通过成片 0 条，语义通过 0 条、均分 —；双尺未通过但可编译成片 18 条，语义通过 0 条、均分 0.519。
- closed：双尺通过成片 18 条，语义通过 4 条、均分 0.584；双尺未通过但可编译成片 2 条，语义通过 0 条、均分 0.468。

Gate 与最终语义通过必须分别报告；模型声明的事件、宽松包围盒碰撞容差、低细节投影都不能证明最终 H3 物理正确。相关系数若近零/负值不能声称校准成功。

| Backbone | IR n | Mean | Median | Range | 800–2000 token |
|---|---:|---:|---:|---:|---:|
| all | 38 | 2908.9 | 2366.5 | 679–7012 | 12/38 |
| qwen | 18 | 2145.1 | 1822.5 | 679–4086 | 8/18 |
| closed | 20 | 3596.3 | 2950.5 | 1225–7012 | 4/20 |

实际复杂 VGIF IR 可能超过800–2000 token 目标；以上是原始紧凑 JSON 的真实 Qwen tokenizer 计数，未事后重编码冒充减小模型输入。

| 消融 | 与 Full 有效同题 | Score Δ（variant−Full） | Input token ratio | Output token ratio | Reasoning token ratio |
|---|---:|---:|---:|---:|---:|
| no_ruler2 | 3 | 0.008 | 0.98 | 0.97 | 1.02 |
| history | 4 | 0.007 | 2.06 | 1.03 | 1.00 |

两种消融的成本比保留失败尝试；评分仅同题有效配对，不把缺失算零。
- 终止失败 p45__full__qwen__vg_sample_0134：RuntimeError: No executable IR after initial plus three bounded repairs，修补 3 次；未生成视频。
- 终止失败 p45__full__qwen__phy_098：RuntimeError: No executable IR after initial plus three bounded repairs，修补 3 次；未生成视频。
- 终止失败 p45__no_ruler2__qwen__vg_sample_0166：RuntimeError: No executable IR after initial plus three bounded repairs，修补 3 次；未生成视频。

实际物理 Coding 模型请求共 172（复用初始响应不重复记账）；已知 token {'input_tokens': 2005494, 'cached_input_tokens': 414848, 'output_tokens': 431373, 'reasoning_tokens': 221777}，各字段回执覆盖 {'input_tokens': 171, 'cached_input_tokens': 171, 'output_tokens': 171, 'reasoning_tokens': 171}。Qwen finish_reason 分布：{('PASS', 'stop'): 104, ('FAIL', 'length'): 3}。闭源隔离审计见 reports/closed_session_audit.json。

### 运行与公平性说明
- H3 主模型与 P3 的视频-only ref2va 设置一致，模型输入额外仅有从 IR 生成的语义颜色说明；这本身是 BAM 的方法组件。EdenLive 首帧来自 proxy，因其原生架构需图像条件，不能视为与 H3 完全相同条件。
- 本轮固定 schema/断言、最多3轮修补、最多1次4帧视觉抽检；失败后仅按预冻结规则选择最近一次可编译 IR。无基准答案回流、无额外采样择优。固定初始共享、上下文区别和全量 token 均审计。
- Qwen 使用 vLLM typed JSON grammar；初始思考2048、修补512 token，完成响应不重抽；真实长度截断仅用冻结的 nonthinking/16384 预算原请求重试。评价沿用 P3 原适配，不是原官方榜单。
- 所有启动或传输异常与技术修订均单独留存，固定核心编译和评测协议。
- 共享 GPU 出现 0 次新进程冲突，停止的是本实验自己的 H3 进程；重排队续跑，未抢占外部任务。全部本实验 GPU 服务最终清理，证据见 p4_5_finalization.json。
- 仅是冻结20题/seed42 Pilot；不能据此声称整体 benchmark 泛化、严格因果正确或统计显著。

## 主要图表
- reports/figures/p4_5_main_20.png / .pdf
- reports/figures/p4_5_e0_cost_score.png / .pdf
- reports/figures/p4_5_ablations.png / .pdf
- reports/figures/p4_5_dual_ruler_calibration.png / .pdf
- reports/figures/e0_*_contact_sheet.png（固定时间采样，缺失留空）
- reports/p4_5_main_20.csv、p4_5_e0_comparison.csv、p4_5_e0_compression.csv、p4_5_ablation.csv、p4_5_calibration.csv、p4_5_all_jobs.csv。

本阶段封盘后不自动启动下一个阶段。

## v1 → v2：配对演进与三个根因复盘

### v1 原始证据（未改动 P4）
- Qwen VGIF：6/10 修补因长度截断耗尽重试，另2/10 有非法补丁；3/10 初始输出失败（与修补失败有重叠）。10/10 曾出现 invalid_json 诊断。8/10 至少1次修补调用/补丁失败。这不是8题全部不可执行。
- v1 编译器确实已有 48px/12f 线性截断；不能把根因归结为无上限。原始诊断明确存在针对粒子、微件、门框与容器的单体硬约束和近似包围盒误报。闭源 projection margin 的 τ-b 为 -0.318；同初始 Qwen DOMINO Full 9/18、0.625，对照 no_ruler2 18/18、0.850。支持过约束假设，但不证明所有分数差都是该机制造成。
- v2 用通用角色+group并集，硬下限32px/8f，非声明遮挡>90%，64px/16f smoothstep饱和；soft目标不触发修补。世界尺采用动态AABB贴地/支撑与真正接触事件配对豁免，液体由非固体属性标注；25%最小边长深度仅是近似。
- v2 Qwen使用原生结构化JSON grammar、稳定ID typed edits（不用任意JSON Pointer）、修补思考512 token。保留每条失败回执，不重抽有效结果。所有自变量为通用机制、没有按题特化。

### 20-Pilot 逐组演进
| Backbone | Benchmark | v1 有效/计划 | v2 有效/计划 | v1均分 | v2均分 | 同题Δ (n) | v1严过 | v2严过 | v1双尺 | v2双尺 | Coding v1/v2× |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qwen | VGIF | 9/10 | 9/10 | 0.527 | 0.594 | 0.068 (8) | 0/10 | 0/10 | 0/10 | 0/10 | 2.57 |
| qwen | PhyGen | 10/10 | 9/10 | 0.433 | 0.444 | 0.000 (9) | 0/10 | 0/10 | 3/10 | 0/10 | 2.40 |
| qwen | all | 19/20 | 18/20 | 0.477 | 0.519 | 0.032 (17) | 0/20 | 0/20 | 3/20 | 0/20 | 2.51 |
| closed | VGIF | 10/10 | 10/10 | 0.639 | 0.612 | -0.026 (10) | 2/10 | 1/10 | 9/10 | 8/10 | 0.97 |
| closed | PhyGen | 10/10 | 10/10 | 0.500 | 0.533 | 0.033 (10) | 1/10 | 3/10 | 10/10 | 10/10 | 0.85 |
| closed | all | 20/20 | 20/20 | 0.569 | 0.573 | 0.003 (20) | 3/20 | 4/20 | 19/20 | 18/20 | 0.94 |

### Qwen VGIF 格式实际失败统计（题数/10）

| 诊断 | v1 | v2 |
|---|---:|---:|
| initial_transport_or_syntax_failure | 3/10 | 0/10 |
| repair_truncated_exhausted | 6/10 | 0/10 |
| repair_illegal_patch | 2/10 | 1/10 |
| repair_any_failed | 8/10 | 1/10 |
| invalid_json_diagnostic | 10/10 | 0/10 |
实际 v2 VGIF Full 请求长度截断尝试数：3；已完成响应 grammar/schema 违规数：0。v1 将初始/传输/非法补丁混为invalid_json，v2分类，因此原始invalid_json标签不能单独作为修复成功证据。

### 全量世界/投影断言失败次数（所有实际验证，组级）

| Version:Backbone | 验证轮 | Support错误组 | Penetration错误组 | Diameter错误组 | Event bandwidth错误组 | Groups场景 | 自动贴地实体 |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1:qwen | 64 | 93 | 78 | 177 | 122 | 0 | 0 |
| v1:closed | 51 | 8 | 58 | 72 | 41 | 0 | 0 |
| v2:qwen | 72 | 12 | 30 | 157 | 176 | 11 | 84 |
| v2:closed | 46 | 3 | 25 | 35 | 27 | 12 | 68 |
组计数在 v2 被合并，不能直接等同于真实视觉错误，另存同题是否发生与每轮失败率。

### 关键案例（官方问题不回流Coding）

| Case | Backbone | Variant | v1 score / DAG | v2 score / DAG | v1 strict | v2 strict |
|---|---|---|---|---|---|---|
| vg_sample_0166 | qwen | full | — / —/— | 0.711 / 13/18 | — | 否 |
| vg_sample_0166 | qwen | no_ruler2 | — / —/— | — / —/— | — | — |
| vg_sample_0082 | qwen | full | 0.625 / 9/18 | 0.600 / 9/18 | 否 | 否 |
| vg_sample_0082 | qwen | no_ruler2 | 0.850 / 18/18 | 0.625 / 9/18 | 是 | 否 |
| vg_sample_0166 | closed | full | 0.550 / 9/18 | 0.792 / 15/18 | 否 | 否 |
| vg_sample_0082 | closed | full | 0.600 / 9/18 | 0.739 / 14/18 | 否 | 否 |

### 同一4-E0：旧版与全部基线并列

| Method | Backbone | v1 有效 | v1 H3分 | v2/冻结基线 有效 | H3分 | Coding s | Input K | Output K | Reasoning K |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pure | none | — | — | 4/4 | 0.464 | — | — | — | — |
| cvm | qwen | — | — | 4/4 | 0.416 | 3801.0 | 447.6 | 71.4 | 50.4 |
| cvm | closed | — | — | 4/4 | 0.555 | 767.1 | 236.4 | 18.9 | 6.3 |
| coda | qwen | — | — | 3/4 | 0.348 | 12495.1 | 5243.2 | 224.7 | 138.6 |
| coda | closed | — | — | 4/4 | 0.457 | 3793.3 | 4683.5 | 55.6 | 19.1 |
| ours | qwen | 3/4 | 0.431 | 4/4 | 0.494 | 410.3 | 13.9 | 6.9 | 3.4 |
| ours | closed | 4/4 | 0.454 | 4/4 | 0.549 | 598.8 | 144.6 | 10.6 | 6.2 |

### 双尺校准演进（真实最终H3; τ-b / ρ，非因果）

| Group | Metric | v1 n | v1 τ | v1 ρ | v2 n | v2 τ | v2 ρ |
|---|---|---:|---:|---:|---:|---:|---:|
| all | both_pass | 39 | 0.124 | 0.144 | 38 | 0.128 | 0.150 |
| all | world_score | 39 | 0.021 | 0.030 | 38 | 0.067 | 0.129 |
| all | projection_margin | 39 | 0.011 | 0.011 | 38 | 0.010 | 0.016 |
| all | joint_margin | 39 | 0.027 | 0.040 | 38 | -0.006 | -0.013 |
| qwen | both_pass | 19 | 0.185 | 0.214 | 18 | — | — |
| qwen | world_score | 19 | -0.141 | -0.183 | 18 | 0.102 | 0.178 |
| qwen | projection_margin | 19 | 0.074 | 0.019 | 18 | 0.055 | 0.094 |
| qwen | joint_margin | 19 | -0.031 | -0.071 | 18 | -0.020 | -0.008 |
| closed | both_pass | 20 | -0.262 | -0.303 | 20 | 0.200 | 0.233 |
| closed | world_score | 20 | -0.144 | -0.216 | 20 | 0.000 | 0.037 |
| closed | projection_margin | 20 | -0.318 | -0.407 | 20 | -0.181 | -0.231 |
| closed | joint_margin | 20 | -0.277 | -0.372 | 20 | -0.191 | -0.275 |
| VGIF | both_pass | 19 | 0.145 | 0.173 | 19 | 0.237 | 0.282 |
| VGIF | world_score | 19 | 0.076 | 0.112 | 19 | 0.265 | 0.362 |
| VGIF | projection_margin | 19 | 0.117 | 0.196 | 19 | 0.035 | 0.090 |
| VGIF | joint_margin | 19 | 0.111 | 0.175 | 19 | 0.094 | 0.142 |
| PhyGen | both_pass | 20 | 0.245 | 0.255 | 19 | 0.086 | 0.093 |
| PhyGen | world_score | 20 | -0.068 | -0.095 | 19 | -0.076 | -0.107 |
| PhyGen | projection_margin | 20 | -0.027 | -0.024 | 19 | 0.014 | -0.006 |
| PhyGen | joint_margin | 20 | -0.054 | -0.054 | 19 | -0.035 | -0.061 |

### 跨渲染器进化

| Backbone | v1 Eden n/4 | v1 mean | v2 Eden n/4 | v2 mean | paired Δ (n) |
|---|---:|---:|---:|---:|---:|
| qwen | 3/4 | 0.378 | 4/4 | 0.299 | -0.029 (3) |
| closed | 4/4 | 0.461 | 4/4 | 0.462 | 0.001 (4) |

这些题在 v1 已被观察并用于发现根因，因此 P4.5 是冻结同题的工程迭代而非独立holdout。正相关、严格通过提升及效率是待检验目标，不能由机制设计直接推断；小样本、相同seed及VLM适配都保留。

完整配对表：reports/p4_5_evolution.csv；原始全断言审计：reports/p4_5_diagnostic_comparison.csv；诊断根因：reports/v1_root_cause_audit.json。
