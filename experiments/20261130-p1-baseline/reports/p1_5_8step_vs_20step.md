# P1.5 — H3 Turbo 8-step v1.1 vs 原 H3 20-step vs EdenLive

- 状态：**PASS**；4/4 Turbo 视频，16/16 本地评分轴。
- 更新时间 UTC：2026-11-30T15:47:26.528471+00:00
- 决策：**RETURN_20_STEP**（P2 尚未启动）。

## 固定实验协议

- 同 P1 两 case、原 prompt/reference/官方 proxy（跑车使用已校验无损 padding 副本用于 H3），seed=42；H3 keep0 对 keep0，Turbo keep2 对 20-step keep5（25% NFE）。
- 精确 v1.1 BF16 Ref2V LoRA (312 modules, 624 A/B 核验，rank 128, alpha 8, scale=1, effective=.0625，不 fuse)，SHA256 46c64fc94509489f18dd1f545172e30c8df7d4cc50a30e96744409b4288c937d；不测 H3 4-step。
- 复用原 CVM 调用与 Euler 代码，仅进程内将 NFE 改 8（9 sigma 点）并挂 LoRA。视频/音频 shift=12/3，沿用 P1 960×544、124 frames、24FPS 与 reference resize。768p LoRA 本次在 P1 固定 544p 负载上测试。v1.1 发布只将 shift6 建议用于 FL2V；Ref2V 用此前 Ref2V 8-step 的 12/3 及当前 CVM 默认。
- 来源：[v1.1发布](https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/57)、[Ref2V 8-step设置](https://huggingface.co/lightx2v/Minimax-h3-Turbo/discussions/51)、[权重](https://huggingface.co/lightx2v/Minimax-h3-Turbo/blob/main/minimax_h3_ref2v_turbo_8step_v1.1_768p_bf16.safetensors)、[官方 Diffusers LoRA 装载](https://github.com/ModelTC/Minimax-H3-Turbo/blob/main/inference_minimax_h3.py)。
- 全部 Turbo 独立单卡进程，动态填满空闲卡；Qwen 单卡常驻并发4个请求，P1 的 6 个视频/24 分数直接引用，不重复评分。同一 P1 eval_local payload/权重/评分规则 hash 校验。
- 耗时：到视频 = 完整调用减实测 H3.close；完整调用包含清理，进程时间还含启动/退出。P1 H3 双卡，P1.5 单卡并发，不能把速度变化完全归因于 NFE。峰值 VRAM 是采样的物理卡 GiB（单卡最大/同时总和）。

## 1. 三种模型并排对照（工程耗时/显存）

| Case | 方法 | Keep | GPU | 加载(s) | 到视频(s) | 完整(s) | 进程(s) | Max/总 GiB | 分辨率/帧/FPS |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| product_cinematography_01 | H3 20-step | 0 | 2 [1, 2] | 2.55 | 384.95 | 482.96 | 494.73 | 83.44/159.39 | 960×544/124@24 |
| product_cinematography_01 | H3 Turbo 8-step v1.1 | 0 | 1 [0] | 8.13 | 240.32 | 297.47 | 327.39 | 88.32/88.32 | 960×544/124@24 |
| product_cinematography_01 | H3 20-step | 5 | 2 [1, 2] | 2.86 | 336.53 | 425.03 | 444.94 | 89.86/165.82 | 960×544/124@24 |
| product_cinematography_01 | H3 Turbo 8-step v1.1 | 2 | 1 [1] | 7.42 | 250.87 | 303.51 | 334.79 | 97.02/97.02 | 960×544/124@24 |
| product_cinematography_01 | EdenLive 5B (4-step/chunk) | — | 1 [0] | 27.02 | 59.52 | 59.52 | 70.97 | 44.41/44.41 | 1280×704/121@24 |
| scene_world_editing_01_a | H3 20-step | 0 | 2 [1, 2] | 2.10 | 286.27 | 382.56 | 401.32 | 83.41/159.32 | 960×544/124@24 |
| scene_world_editing_01_a | H3 Turbo 8-step v1.1 | 0 | 1 [0] | 7.06 | 225.40 | 288.61 | 307.35 | 88.26/88.26 | 960×544/124@24 |
| scene_world_editing_01_a | H3 20-step | 5 | 2 [0, 1] | 2.69 | 353.23 | 438.26 | 454.20 | 89.83/165.74 | 960×544/124@24 |
| scene_world_editing_01_a | H3 Turbo 8-step v1.1 | 2 | 1 [1] | 6.88 | 239.09 | 295.83 | 316.12 | 96.97/96.97 | 960×544/124@24 |
| scene_world_editing_01_a | EdenLive 5B (4-step/chunk) | — | 1 [0] | 21.30 | 55.97 | 55.97 | 69.35 | 44.41/44.41 | 1280×704/121@24 |

Turbo 并发生成阶段 makespan（含资源释放）：658.18 秒；完整 P1.5 含评测 controller 墙钟：1425.44 秒。
20-step mean 到视频 340.24 s；Turbo mean 238.92 s。分配过程 GPU-s 20-step 3590.40 →8-step 1285.65，减少 64.19%。

## 2. 同一评测协议分数

| Case | 方法 | Keep | 官方 Structure | Prompt-anchored | Style | Quality | Overall |
|---|---|---:|---:|---:|---:|---:|---:|
| product_cinematography_01 | H3 20-step | 0 | 63.33 | 91.33 | 83.00 | 88.50 | 78.28 |
| product_cinematography_01 | H3 Turbo 8-step v1.1 | 0 | 82.67 | 91.33 | 80.00 | 86.00 | 82.89 |
| product_cinematography_01 | H3 20-step | 5 | 85.33 | 84.67 | 85.00 | 68.00 | 79.44 |
| product_cinematography_01 | H3 Turbo 8-step v1.1 | 2 | 75.67 | 90.33 | 88.00 | 66.00 | 76.56 |
| product_cinematography_01 | EdenLive 5B (4-step/chunk) | — | 66.33 | 74.67† | 85.00 | 87.50 | 79.61 |
| scene_world_editing_01_a | H3 20-step | 0 | 77.67 | 91.67† | 80.20 | 85.00 | 80.96 |
| scene_world_editing_01_a | H3 Turbo 8-step v1.1 | 0 | 67.67 | 85.67 | 85.70 | 92.00† | 81.79 |
| scene_world_editing_01_a | H3 20-step | 5 | 86.67 | 91.00 | 82.00 | 92.00† | 86.89 |
| scene_world_editing_01_a | H3 Turbo 8-step v1.1 | 2 | 81.67 | 92.67 | 84.00 | 90.50 | 85.39 |
| scene_world_editing_01_a | EdenLive 5B (4-step/chunk) | — | 51.00 | 39.00 | 60.80 | 39.00 | 50.27 |

Overall = 三官方轴分数平均，prompt-only 单列；† 是 rubric needs_review，不改原始分；非独立人类 GT。

## 3. 逐配对 8-step − 20-step 差值

| Case | 配对 | 官方 Structure Δ | Prompt Δ | Style Δ | Quality Δ | Overall Δ | 到视频比 20/8 | GPU-s 节省 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| product_cinematography_01 | 20-keep0 vs 8-keep0 | 19.34 | 0.00 | -3.00 | -2.50 | 4.61 | 1.60 | 66.91% |
| product_cinematography_01 | 20-keep5 vs 8-keep2 | -9.66 | 5.66 | 3.00 | -2.00 | -2.88 | 1.34 | 62.38% |
| scene_world_editing_01_a | 20-keep0 vs 8-keep0 | -10.00 | -6.00 | 5.50 | 7.00 | 0.83 | 1.27 | 61.71% |
| scene_world_editing_01_a | 20-keep5 vs 8-keep2 | -5.00 | 1.67 | 2.00 | -1.50 | -1.50 | 1.48 | 65.20% |

### E1 相关：同模型 controlled − pure 响应

| Case | 方法 | 对照 | Official Structure Δ | Prompt Δ | Style Δ | Quality Δ | Overall Δ |
|---|---|---|---:|---:|---:|---:|---:|
| product_cinematography_01 | H3 20-step | keep5 minus keep0 | 22.00 | -6.66 | 2.00 | -20.50 | 1.16 |
| product_cinematography_01 | H3 Turbo 8-step v1.1 | keep2 minus keep0 | -7.00 | -1.00 | 8.00 | -20.00 | -6.33 |
| scene_world_editing_01_a | H3 20-step | keep5 minus keep0 | 9.00 | -0.67 | 1.80 | 7.00 | 5.93 |
| scene_world_editing_01_a | H3 Turbo 8-step v1.1 | keep2 minus keep0 | 14.00 | 7.00 | -1.70 | -1.50 | 3.60 |

## 4. 决策规则和结论

执行前冻结的工程门槛：两 controlled 配对各自的官方 Structure / prompt-only / Overall 下降不超过5分、Quality 下降不超过10分；pure keep0 的 prompt-only 下降≤10；两组均不得新触发 Structure/Quality 中心 major/critical；分配过程 GPU-s 总体节省≥20%。若复核标志会影响门槛，保守返回20。此规则是 P2 操作点选择，不是统计检验。
- **推荐 RETURN_20_STEP**。
- 未通过：product_cinematography_01 / 20-keep5 vs 8-keep2: official_structure loss 9.66 > 5
- P2 使用已验证 20-step keep5（keep0 为 pure 对照），不因单次加速牺牲结构与质量；8-step 保留为已测替代点。
- 另有五帧对比拼图与目视描述，非人工分数：reports/p1_5_runs/qualitative_review.json。
- P1.5 仅两个配对 case、seed42；不能声称总体结论。keep0 的官方实现仍预处理 proxy/full condition。

## 5. 证据与输出

- h3__product_cinematography_01__keep0: experiments/20261130-p1-baseline/artifacts/h3/product_cinematography_01/keep0.mp4
- turbo8__product_cinematography_01__keep0: experiments/20261130-p1-baseline/artifacts/p1_5/videos/product_cinematography_01/keep0.mp4
- h3__product_cinematography_01__keep5: experiments/20261130-p1-baseline/artifacts/h3/product_cinematography_01/keep5.mp4
- turbo8__product_cinematography_01__keep2: experiments/20261130-p1-baseline/artifacts/p1_5/videos/product_cinematography_01/keep2.mp4
- edenlive__product_cinematography_01: experiments/20261130-p1-baseline/artifacts/edenlive/product_cinematography_01/save/inference/base/product_cinematography_01.mp4
- h3__scene_world_editing_01_a__keep0: experiments/20261130-p1-baseline/artifacts/h3/scene_world_editing_01_a/keep0.mp4
- turbo8__scene_world_editing_01_a__keep0: experiments/20261130-p1-baseline/artifacts/p1_5/videos/scene_world_editing_01_a/keep0.mp4
- h3__scene_world_editing_01_a__keep5: experiments/20261130-p1-baseline/artifacts/h3/scene_world_editing_01_a/keep5.mp4
- turbo8__scene_world_editing_01_a__keep2: experiments/20261130-p1-baseline/artifacts/p1_5/videos/scene_world_editing_01_a/keep2.mp4
- edenlive__scene_world_editing_01_a: experiments/20261130-p1-baseline/artifacts/edenlive/scene_world_editing_01_a/save/inference/base/scene_world_editing_01_a.mp4

- P1 report/hash 未改：True；输入 hash 未改：True；评测脚本同一 SHA：True。
- 上游三 repo clean 且 commit 不变：True；新产物复核 PASS，16轴请求重建/分数重算 PASS。
- Qwen 服务原始回执 PASS；P1.5 GPU 进程残留 0，端口检查 [{'attempt': 1, 'port': 54167, 'listening': False}]。
- JSON: experiments/20261130-p1-baseline/reports/p1_5_8step_vs_20step.json；P2 未启动，等待用户确认。
