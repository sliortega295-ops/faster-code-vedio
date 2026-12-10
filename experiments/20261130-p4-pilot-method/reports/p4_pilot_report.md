# P4-Pilot — BAM-4D 核心方法与冻结评测
**状态：PARTIAL；计划 48 个 Coding / 56 成片，当前完整闭环 53/56；可编译代理 46/48。**
严格复用 P3 冻结的 20 题 / 4 E0、原评测脚本和 adapter；基线直接复用其实际结果，不重抽。H3 20-step keep=5 seed42 video-only，无参考图，无 unconditional Video-First；BAM 仅追加确定性的颜色-主体图例。EdenLive 4-step 两个 backbone 共 8 条，图像条件为同一 proxy 的解码首帧，不用外部参考。
P3 manifest SHA256: 84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89；P4 protocol SHA256: 3b5318a3a70b7b380fdc7679979f69644dabc24cc31128ecc604da3c303f6288。
P2 的测试最小通过档 32 px / 8 frames 被写进投影门槛（不是连续极限的证明），安全 48 px / 12 frames；L1/L3 四题 Quality 均值分别 +1.75/+4.75。IR 用通用几何与秒制轨迹，实际 Color-ID 半分辨率光栅按源像素面积×4，16×16/4f 网格；世界尺是有限状态、近似包围盒支撑/碰撞与事件断言，不是完整物理求解器。校验失败到预算上限则保留最后可编译代理并标为未验收，不能冒充 gate PASS。评测原问题不会进入 Coding。
## 20-Pilot 主结果

| Method | Benchmark | 有效/计划 | 严格通过 | Mean | Coding s | H3 s | Judge s | Input K | Output K | Reasoning K | Avg IR tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pure | VGIF | 10/10 | 1/10 | 0.610 | — | 271.4 | 452.8 | — | — | — | — |
| pure | PhyGen | 10/10 | 1/10 | 0.333 | — | 259.2 | 599.0 | — | — | — | — |
| pure | all | 20/20 | 2/20 | 0.471 | — | 265.3 | 525.9 | — | — | — | — |
| qwen | VGIF | 9/10 | 0/10 | 0.527 | 1686.2 | 339.0 | 577.9 | 17.9 | 31.1 | 16.6 | 2670.8 |
| qwen | PhyGen | 10/10 | 0/10 | 0.433 | 918.6 | 336.7 | 650.0 | 10.4 | 16.6 | 12.2 | 1328.3 |
| qwen | all | 19/20 | 0/20 | 0.477 | 1302.4 | 337.8 | 615.9 | 14.1 | 23.9 | 14.4 | 1964.2 |
| closed | VGIF | 10/10 | 2/10 | 0.639 | 652.9 | 335.7 | 429.1 | 73.8 | 20.4 | 14.5 | 4826.2 |
| closed | PhyGen | 10/10 | 1/10 | 0.500 | 218.5 | 328.5 | 312.3 | 38.2 | 6.0 | 3.7 | 1929.8 |
| closed | all | 20/20 | 3/20 | 0.569 | 435.7 | 332.1 | 370.7 | 56.0 | 13.2 | 9.1 | 3378 |

分数均值基于有效视频；严格通过率分母为预冻结题数，缺失单列。输入/输出/推理是已知 Coding 回执均值；共同 judge token 和覆盖次数字段见 JSON/CSV。跨 benchmark 总均值仅描述性。

### 分维度结果（原评测口径）

| Method | VGIF Obj | VGIF Sub | Causal accuracy | Cin | Pur | Mot | Phy | Phy single | Phy multi | Phy naturalness |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pure | 0.519 | 0.700 | 0.062 | 3.400 | 3.400 | 3.800 | 3.400 | 1.100 | 0.200 | 1.800 |
| qwen | 0.414 | 0.639 | 0.000 | 3 | 3.333 | 3.556 | 2.889 | 1.200 | 0.600 | 2.200 |
| closed | 0.592 | 0.685 | 0.250 | 3.500 | 3.700 | 3.500 | 3 | 1.400 | 0.700 | 2.200 |

### 同题分维度增量（BAM − Pure，配对有效题）

| Backbone | Benchmark | n | Score Δ | 分维度 Δ |
|---|---|---:|---:|---|
| qwen | VGIF | 9 | -0.082 | objective:-0.113, subjective:-0.050, Cin:-0.333, Pur:0, Mot:-0.222, Phy:-0.444, causal_accuracy:-0.071 |
| qwen | PhyGen | 10 | 0.100 | single:0.100, multi:0.400, video_naturalness:0.400, raw_mean:0.300 |
| closed | VGIF | 10 | 0.029 | objective:0.073, subjective:-0.015, Cin:0.100, Pur:0.300, Mot:-0.300, Phy:-0.400, causal_accuracy:0.188 |
| closed | PhyGen | 10 | 0.167 | single:0.300, multi:0.500, video_naturalness:0.400, raw_mean:0.400 |

### 共同评测与总方法代价（每题平均）

| Method | Coding+renderer s | Judge s | Judge input K | Judge output K | Judge reasoning K | Gate accepted /20 |
|---|---:|---:|---:|---:|---:|---:|
| pure | 265.3 | 525.9 | 52.3 | 10.1 | — | — |
| qwen | 1665.6 | 615.9 | 52.2 | 11.7 | — | 3/20 |
| closed | 767.8 | 370.7 | 50.9 | 6.9 | — | 19/20 |

### 20题逐项

| Pilot | Pure score / pass | BAM Qwen score / pass | BAM flagship score / pass |
|---|---|---|---|
| vg_sample_0138 | 0.575/否 | 0.512/否 | 0.875/是 |
| vg_sample_0146 | 0.653/否 | 0.578/否 | 0.686/否 |
| vg_sample_0166 | 0.622/否 | —/— | 0.550/否 |
| vg_sample_0155 | 0.756/否 | 0.375/否 | 0.825/是 |
| vg_sample_0159 | 0.475/否 | 0.225/否 | 0.600/否 |
| vg_sample_0134 | 0.617/否 | 0.650/否 | 0.617/否 |
| vg_sample_0082 | 0.900/是 | 0.625/否 | 0.600/否 |
| vg_sample_0107 | 0.500/否 | 0.775/否 | 0.500/否 |
| vg_sample_0105 | 0.418/否 | 0.443/否 | 0.468/否 |
| vg_sample_0027 | 0.581/否 | 0.556/否 | 0.665/否 |
| phy_003 | 0.000/否 | 0.333/否 | 0.333/否 |
| phy_007 | 0.000/否 | 0.000/否 | 0.333/否 |
| phy_011 | 0.333/否 | 0.667/否 | 0.333/否 |
| phy_028 | 0.000/否 | 0.333/否 | 0.333/否 |
| phy_032 | 1.000/是 | 0.667/否 | 1.000/是 |
| phy_131 | 0.333/否 | 0.333/否 | 0.333/否 |
| phy_061 | 0.333/否 | 0.667/否 | 0.333/否 |
| phy_066 | 0.667/否 | 0.333/否 | 0.667/否 |
| phy_098 | 0.000/否 | 0.333/否 | 0.667/否 |
| phy_123 | 0.667/否 | 0.667/否 | 0.667/否 |

## 4-E0 正面对比：逐项实际成本与分数

| Case | 方法 | Backbone | Coding | Input K | Cached K | Output K | Reason K | Coding s | Proxy ops s | H3 s | Score | Strict pass | Eden score |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| vg_sample_0166 | pure | none | NO_CODING | — | — | — | — | — | — | 277.2 | 0.622 | 否 | — |
| vg_sample_0166 | cvm | qwen | PASS | 633.7 | 0.0 | 75.6 | 51.7 | 4111.9 | 144.9 | 347.4 | 0.708 | 否 | — |
| vg_sample_0166 | cvm | closed | PASS | 256.9 | 52.5 | 24.5 | 7.0 | 883.2 | 152.6 | 347.1 | 0.736 | 否 | — |
| vg_sample_0166 | coda | qwen | PASS | 1810.7 | 0.0 | 148.1 | 97.1 | 8157.4 | 598.1 | 344.9 | 0.711 | 否 | — |
| vg_sample_0166 | coda | closed | PASS | 3561.4 | 876.5 | 55.4 | 16.1 | 3721.0 | 664.5 | 358.6 | 0.844 | 否 | — |
| vg_sample_0166 | ours | qwen | FAIL | 15.2 | 0.0 | 15.6 | 9.5 | 820.1 | 2.8 | — | — | — | — |
| vg_sample_0166 | ours | closed | PASS | 68.2 | 21.0 | 28.3 | 21.7 | 905.3 | 85.8 | 352.7 | 0.550 | 否 | 0.631 |
| vg_sample_0082 | pure | none | NO_CODING | — | — | — | — | — | — | 279.7 | 0.900 | 是 | — |
| vg_sample_0082 | cvm | qwen | PASS | 227.8 | 0.0 | 57.5 | 44.3 | 2988.0 | 69.3 | 350.4 | 0.622 | 否 | — |
| vg_sample_0082 | cvm | closed | PASS | 228.3 | 42.0 | 17.7 | 6.1 | 709.9 | 128.8 | 374.6 | 0.817 | 否 | — |
| vg_sample_0082 | coda | qwen | FAIL | 12465.0 | 0.0 | 398.0 | 209.6 | 22227.7 | 2400.3 | — | — | — | — |
| vg_sample_0082 | coda | closed | PASS | 7015.4 | 1776.9 | 78.6 | 28.7 | 5450.8 | 987.5 | 346.8 | 0.650 | 否 | — |
| vg_sample_0082 | ours | qwen | PASS | 22.3 | 0.0 | 31.0 | 13.6 | 1704.6 | 49.6 | 341.5 | 0.625 | 否 | 0.467 |
| vg_sample_0082 | ours | closed | PASS | 70.9 | 23.8 | 19.9 | 12.6 | 601.6 | 61.2 | 334.1 | 0.600 | 否 | 0.547 |
| phy_028 | pure | none | NO_CODING | — | — | — | — | — | — | 268.0 | 0.000 | 否 | — |
| phy_028 | cvm | qwen | PASS | 495.2 | 0.0 | 76.4 | 55.2 | 4004.1 | 90.3 | 368.5 | 0.000 | 否 | — |
| phy_028 | cvm | closed | PASS | 240.5 | 42.0 | 16.6 | 6.5 | 702.2 | 119.7 | 375.0 | 0.333 | 否 | — |
| phy_028 | coda | qwen | PASS | 3113.1 | 0.0 | 125.1 | 86.4 | 6992.9 | 457.9 | 342.3 | 0.333 | 否 | — |
| phy_028 | coda | closed | PASS | 3926.2 | 1125.5 | 41.7 | 13.6 | 2864.4 | 523.3 | 366.7 | 0.000 | 否 | — |
| phy_028 | ours | qwen | PASS | 12.0 | 0.0 | 21.3 | 10.9 | 1145.9 | 23.7 | 335.2 | 0.333 | 否 | 0.333 |
| phy_028 | ours | closed | PASS | 40.8 | 0.0 | 5.1 | 2.9 | 201.4 | 40.2 | 306.5 | 0.333 | 否 | 0.333 |
| phy_131 | pure | none | NO_CODING | — | — | — | — | — | — | 257.5 | 0.333 | 否 | — |
| phy_131 | cvm | qwen | PASS | 433.8 | 0.0 | 75.9 | 50.4 | 4100.1 | 105.7 | 342.6 | 0.333 | 否 | — |
| phy_131 | cvm | closed | PASS | 219.9 | 42.0 | 16.6 | 5.8 | 773.0 | 165.2 | 376.6 | 0.333 | 否 | — |
| phy_131 | coda | qwen | PASS | 3583.9 | 0.0 | 227.8 | 161.1 | 12602.5 | 1227.3 | 329.4 | 0.000 | 否 | — |
| phy_131 | coda | closed | PASS | 4231.1 | 940.0 | 46.6 | 18.0 | 3137.1 | 650.8 | 373.3 | 0.333 | 否 | — |
| phy_131 | ours | qwen | PASS | 10.0 | 0.0 | 19.1 | 15.6 | 1077.9 | 40.1 | 329.6 | 0.333 | 否 | 0.333 |
| phy_131 | ours | closed | PASS | 41.0 | 10.5 | 7.9 | 5.0 | 276.8 | 28.5 | 311.8 | 0.333 | 否 | 0.333 |

Proxy ops：P3 为所有实际远机 renderer 子进程总秒数，BAM 为所有编译/校验（含离屏投影、预览）和最终代理渲染的执行窗口，更保守，非严格同一单次 raster 延迟；最终 proxy 编码耗时另列 JSON。Coding 秒包含全部模型和工具开销。已知 token 不将 missing usage 视为 0。

### 同题同 backbone 压缩/加速（P3 baseline / BAM）

| Case | Backbone | Baseline | Input× | Output× | Reasoning× | Coding× | Proxy ops× | H3× | Score Δ |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| vg_sample_0166 | qwen | cvm | 41.71 | 4.83 | 5.46 | 5.01 | 51.05 | — | — |
| vg_sample_0166 | qwen | coda | 119.18 | 9.46 | 10.25 | 9.95 | 210.65 | — | — |
| vg_sample_0082 | qwen | cvm | 10.23 | 1.85 | 3.25 | 1.75 | 1.40 | 1.03 | 0.003 |
| vg_sample_0082 | qwen | coda | 559.55 | 12.83 | 15.37 | 13.04 | 48.35 | — | — |
| phy_028 | qwen | cvm | 41.14 | 3.59 | 5.09 | 3.49 | 3.81 | 1.10 | 0.333 |
| phy_028 | qwen | coda | 258.63 | 5.87 | 7.96 | 6.10 | 19.32 | 1.02 | 0.000 |
| phy_131 | qwen | cvm | 43.26 | 3.98 | 3.23 | 3.80 | 2.64 | 1.04 | 0.000 |
| phy_131 | qwen | coda | 357.42 | 11.96 | 10.33 | 11.69 | 30.59 | 1.00 | 0.333 |
| vg_sample_0166 | closed | cvm | 3.77 | 0.86 | 0.32 | 0.98 | 1.78 | 0.98 | -0.186 |
| vg_sample_0166 | closed | coda | 52.25 | 1.96 | 0.74 | 4.11 | 7.74 | 1.02 | -0.294 |
| vg_sample_0082 | closed | cvm | 3.22 | 0.89 | 0.48 | 1.18 | 2.11 | 1.12 | -0.217 |
| vg_sample_0082 | closed | coda | 98.98 | 3.95 | 2.27 | 9.06 | 16.15 | 1.04 | -0.050 |
| phy_028 | closed | cvm | 5.89 | 3.27 | 2.29 | 3.49 | 2.98 | 1.22 | 0.000 |
| phy_028 | closed | coda | 96.21 | 8.19 | 4.78 | 14.23 | 13.01 | 1.20 | 0.333 |
| phy_131 | closed | cvm | 5.36 | 2.11 | 1.15 | 2.79 | 5.80 | 1.21 | 0.000 |
| phy_131 | closed | coda | 103.13 | 5.93 | 3.56 | 11.33 | 22.85 | 1.20 | 0.000 |

### 成对总成本压缩（同题之和；基线失败开销保留）

| Baseline/Backbone | 有效成本配对 | 评分配对 | Input× | Output× | Reasoning× | Coding× | Proxy ops× | Score Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cvm:qwen | 4 | 3 | 30.08 | 3.28 | 4.07 | 3.20 | 3.53 | 0.112 |
| coda:qwen | 4 | 2 | 352.28 | 10.33 | 11.18 | 10.53 | 40.27 | 0.167 |
| cvm:closed | 4 | 4 | 4.28 | 1.23 | 0.60 | 1.55 | 2.63 | -0.101 |
| coda:closed | 4 | 4 | 84.82 | 3.64 | 1.81 | 7.64 | 13.10 | -0.003 |

### E0 分组结果

| Method | 有效 / 4 | Strict pass | Mean score | Mean coding s | Mean IR tokens |
|---|---:|---:|---:|---:|---:|
| pure | 4/4 | 1/4 | 0.464 | — | — |
| cvm:qwen | 4/4 | 0/4 | 0.416 | 3801.0 | — |
| cvm:closed | 4/4 | 0/4 | 0.555 | 767.1 | — |
| coda:qwen | 3/4 | 0/4 | 0.348 | 12495.1 | — |
| coda:closed | 4/4 | 0/4 | 0.457 | 3793.3 | — |
| ours:qwen | 3/4 | 0/4 | 0.431 | 1187.1 | 1684.3 |
| ours:closed | 4/4 | 0/4 | 0.454 | 496.3 | 3850.5 |

## EdenLive 跨渲染器

| Backbone | 有效 / 4 | Mean score | Strict pass | Mean Eden s |
|---|---:|---:|---:|---:|
| qwen | 3/4 | 0.378 | 0/4 | 82.6 |
| closed | 4/4 | 0.461 | 0/4 | 80.3 |

## 4-E0 Qwen 消融

| Variant | 有效 /4 | Mean score | Strict pass | Symbolic both-pass /4 | Coding s | Input K | Output K | Reason K | Repairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| full | 3/4 | 0.431 | 0/4 | 0/4 | 1187.1 | 14.9 | 21.8 | 12.4 | 3 |
| no_ruler2 | 3/4 | 0.506 | 1/4 | 0/4 | 1017.1 | 13.4 | 18.7 | 11.5 | 3 |
| history | 4/4 | 0.454 | 0/4 | 0/4 | 1419.9 | 42.5 | 26.4 | 17.1 | 3 |
| cvm | 4/4 | 0.416 | 0/4 | — | 3801.0 | 447.6 | 71.4 | 50.4 | — |

| Case | Variant | Score | Coding s | Input K | Both-pass | Repair calls |
|---|---|---:|---:|---:|---|---:|
| vg_sample_0166 | full | — | 820.1 | 15.2 | — | 3 |
| vg_sample_0166 | no_ruler2 | — | 876.8 | 15.2 | — | 3 |
| vg_sample_0166 | history | 0.547 | 1270.3 | 48.9 | 否 | 3 |
| vg_sample_0166 | cvm | 0.708 | 4111.9 | 633.7 | — | — |
| vg_sample_0082 | full | 0.625 | 1704.6 | 22.3 | 否 | 3 |
| vg_sample_0082 | no_ruler2 | 0.850 | 1218.8 | 17.0 | 否 | 3 |
| vg_sample_0082 | history | 0.603 | 1872.5 | 72.9 | 否 | 3 |
| vg_sample_0082 | cvm | 0.622 | 2988.0 | 227.8 | — | — |
| phy_028 | full | 0.333 | 1145.9 | 12.0 | 否 | 3 |
| phy_028 | no_ruler2 | 0.333 | 1179.5 | 11.7 | 否 | 3 |
| phy_028 | history | 0.333 | 1247.8 | 22.2 | 否 | 3 |
| phy_028 | cvm | 0.000 | 4004.1 | 495.2 | — | — |
| phy_131 | full | 0.333 | 1077.9 | 10.0 | 否 | 3 |
| phy_131 | no_ruler2 | 0.333 | 793.3 | 9.8 | 否 | 3 |
| phy_131 | history | 0.333 | 1289.0 | 26.0 | 否 | 3 |
| phy_131 | cvm | 0.333 | 4100.1 | 433.8 | — | — |

no_ruler2 / history 与 Full 复用同一个初始 IR，组间仅改变修补上下文或校验门控，后验投影不计入 no_ruler2 成本。独立运行等价账单包含同一初始请求一次，实际物理调用不重复。CVM-Qwen 是 P3 不使用 IR 的外部参考，并非纯净的单因素移除。
## 双尺校准（最终有效 H3；Kendall tau-b / Spearman rho）

| 范围 | Predictor | n | Kendall τ-b | Spearman ρ |
|---|---|---:|---:|---:|
| all | both_pass | 39 | 0.124 | 0.144 |
| all | world_score | 39 | 0.021 | 0.030 |
| all | projection_margin | 39 | 0.011 | 0.011 |
| all | joint_margin | 39 | 0.027 | 0.040 |
| qwen | both_pass | 19 | 0.185 | 0.214 |
| qwen | world_score | 19 | -0.141 | -0.183 |
| qwen | projection_margin | 19 | 0.074 | 0.019 |
| qwen | joint_margin | 19 | -0.031 | -0.071 |
| closed | both_pass | 20 | -0.262 | -0.303 |
| closed | world_score | 20 | -0.144 | -0.216 |
| closed | projection_margin | 20 | -0.318 | -0.407 |
| closed | joint_margin | 20 | -0.277 | -0.372 |
| VGIF | both_pass | 19 | 0.145 | 0.173 |
| VGIF | world_score | 19 | 0.076 | 0.112 |
| VGIF | projection_margin | 19 | 0.117 | 0.196 |
| VGIF | joint_margin | 19 | 0.111 | 0.175 |
| PhyGen | both_pass | 20 | 0.245 | 0.255 |
| PhyGen | world_score | 20 | -0.068 | -0.095 |
| PhyGen | projection_margin | 20 | -0.027 | -0.024 |
| PhyGen | joint_margin | 20 | -0.054 | -0.054 |
| ablations_exploratory | both_pass | 46 | 0.153 | 0.177 |
| ablations_exploratory | world_score | 46 | 0.027 | 0.043 |
| ablations_exploratory | projection_margin | 46 | 0.044 | 0.064 |
| ablations_exploratory | joint_margin | 46 | 0.051 | 0.077 |

Full 双尺通过 22/40，门槛接受 22/40；预算耗尽但可编译代理 17。尺1 <0.5s 的已测单元 46/46（所有轮次最大值），总最大 0.123s。Full IR 在800–2000 token范围 12/39。常数或样本不足的相关系数标—，不捏造；相关性仅 Pilot 描述，不是因果证明。
## 证据状态与未完成单元
清理状态：PASS。无效/缺失视频与真实零分明确区分。

- p4__full__qwen__vg_sample_0166：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs
- p4__full__qwen__vg_sample_0166__eden：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs
- p4__no_ruler2__qwen__vg_sample_0166：Coding FAIL / render SKIP / eval NOT_RUN；RuntimeError: No executable IR after initial plus three bounded repairs

全部 56 个单元的绝对路径、元数据、哈希验证、工具诊断、逐维指标、token覆盖和原始收据索引保存在 summary JSON；CSV 供论文复算。官方 VGIF/PhyGen 问题与 P3 本地 Qwen 适配保持一致，非原始官方排行榜横比。结论需保留单 seed / 20 题的小样本限制。

## 封盘工程结论与方法边界

- all：双尺通过成片 22 条，语义通过 2 条、均分 0.556；双尺未通过但可编译成片 17 条，语义通过 1 条、均分 0.484。
- qwen：双尺通过成片 3 条，语义通过 0 条、均分 0.556；双尺未通过但可编译成片 16 条，语义通过 0 条、均分 0.463。
- closed：双尺通过成片 19 条，语义通过 2 条、均分 0.556；双尺未通过但可编译成片 1 条，语义通过 1 条、均分 0.825。

Gate 与最终语义通过必须分别报告；模型声明的事件、宽松包围盒碰撞容差、低细节投影都不能证明最终 H3 物理正确。相关系数若近零/负值不能声称校准成功。

| Backbone | IR n | Mean | Median | Range | 800–2000 token |
|---|---:|---:|---:|---:|---:|
| all | 39 | 2689.2 | 2306.0 | 415–6822 | 12/39 |
| qwen | 19 | 1964.2 | 2142.0 | 415–3496 | 7/19 |
| closed | 20 | 3378.0 | 3060.0 | 934–6822 | 5/20 |

实际复杂 VGIF IR 可能超过800–2000 token 目标；以上是原始紧凑 JSON 的真实 Qwen tokenizer 计数，未事后重编码冒充减小模型输入。

| 消融 | 与 Full 有效同题 | Score Δ（variant−Full） | Input token ratio | Output token ratio | Reasoning token ratio |
|---|---:|---:|---:|---:|---:|
| no_ruler2 | 3 | 0.075 | 0.90 | 0.86 | 0.93 |
| history | 3 | -0.007 | 2.86 | 1.22 | 1.38 |

两种消融的成本比保留失败尝试；评分仅同题有效配对，不把缺失算零。
- 终止失败 p4__full__qwen__vg_sample_0166：RuntimeError: No executable IR after initial plus three bounded repairs，修补 3 次；未生成视频。
- 终止失败 p4__no_ruler2__qwen__vg_sample_0166：RuntimeError: No executable IR after initial plus three bounded repairs，修补 3 次；未生成视频。

实际物理 Coding 模型请求共 192（复用初始响应不重复记账）；已知 token {'input_tokens': 1613901, 'cached_input_tokens': 307968, 'output_tokens': 883117, 'reasoning_tokens': 563246}，各字段回执覆盖 {'input_tokens': 192, 'cached_input_tokens': 192, 'output_tokens': 192, 'reasoning_tokens': 177}。Qwen finish_reason 分布：{('PASS', 'stop'): 93, ('FAIL', 'length'): 33}。闭源隔离审计见 reports/closed_session_audit.json。

### 运行与公平性说明
- H3 主模型与 P3 的视频-only ref2va 设置一致，模型输入额外仅有从 IR 生成的语义颜色说明；这本身是 BAM 的方法组件。EdenLive 首帧来自 proxy，因其原生架构需图像条件，不能视为与 H3 完全相同条件。
- 本轮固定 schema/断言、最多3轮修补、最多1次4帧视觉抽检；失败后仅按预冻结规则选择最近一次可编译 IR。无基准答案回流、无额外采样择优。固定初始共享、上下文区别和全量 token 均审计。
- Qwen 的长度截断重试使用预冻结的低 effort fallback，不更换已完整响应；实际模型输出预算8192 token，长程推理/严格 JSON 可能导致交付失败。评价沿用 P3 原适配，不是原官方榜单。
- 服务器 IPC 路径过长的两个启动问题在模型/评分实际进入之前纠正，保留 source SHA 与原始错误收据；未改核心编译/评分协议。
- 共享 GPU 出现 1 次新进程冲突，停止的是本实验自己的 H3 进程；重排队续跑，未抢占外部任务。全部本实验 GPU 服务最终清理，证据见 p4_finalization.json。
- 仅是冻结20题/seed42 Pilot；不能据此声称整体 benchmark 泛化、严格因果正确或统计显著。

## 封盘决策：效率收益明确，当前 Full 质量与校验假设尚未成立

1. **A（通用 IR）与无状态上下文压缩值得保留。** 4-E0 同题尝试总成本对 CVM-Qwen 的 input / output / reasoning 压缩为 30.08× / 3.28× / 4.07×；Coding 加速 3.20×。闭源对 Coda 的 Coding 加速 7.64×，4 条评分配对差 -0.003；但相对 CVM 闭源，4 条配对均分差 -0.101，reasoning token 反而更多。不应将含失败尝试的成本比冒充同成功率的总体加速，也不能把 proxy 操作耗时的压缩误称为 H3 扩散推理加速。
2. **20-Pilot 质量未达强结论。** 闭源 BAM 对一次 Pure H3 的同题均分提高 +0.098，严格通过由 2/20 增至 3/20；本地 Qwen 对19个有效同题仅提高 +0.014，严格通过 0/20，另有1题无代理。Coding+H3 的有效闭环均值分别为 Pure 265.3s、Qwen 1665.6s、闭源 767.8s（Qwen 仅19个有效单元，失败 Coding 的开销仍计入 Coding 计划分母）。因此不能说整体比直接生成更快。
3. **尺2 的实测安全带宽是输入约束，不是最终语义证书。** 联合余量与成片分数的 Kendall τ-b=0.027、Spearman ρ=0.040（n=39）。关掉尺2的3个有效配对均分反而提高 +0.075，不能支持它带来稳定质量收益。历史版相对无状态的 input 开销 2.86×；同题评分差 -0.007，并且历史版额外交付了原本失败的那一题；仅支持无状态节省上下文，不支持其总是更可靠。
4. 下一轮建议先定位两次 color/schema/patch 修补失败、明确任务驱动的几何/事件完整性标准，并在独立题上验证校验器；不建议直接把本版 Full 当作论文已验证的质量优势。以上仅是冻结 Pilot 的实证判断，本次不启动后续实验。

## 主要图表
- reports/figures/p4_main_20.png / .pdf
- reports/figures/p4_e0_cost_score.png / .pdf
- reports/figures/p4_ablations.png / .pdf
- reports/figures/p4_dual_ruler_calibration.png / .pdf
- reports/figures/e0_*_contact_sheet.png（固定时间采样，缺失留空）
- reports/p4_main_20.csv、p4_e0_comparison.csv、p4_e0_compression.csv、p4_ablation.csv、p4_calibration.csv、p4_all_jobs.csv。

本阶段封盘后不自动启动下一个阶段。
