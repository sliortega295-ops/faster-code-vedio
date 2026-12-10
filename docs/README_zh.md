# Faster Code-to-Video / BAM-4D 项目

这是目前 P1–P19 的研究协作仓库，主方法冻结在 **BAM-4D v4.2**。

- **核心代码**： [编译器](../experiments/20261207-p15-v42-beat-cvm/scripts/ir_v42.py)、[Three.js 运行时及双尺](../experiments/20261207-p15-v42-beat-cvm/scripts/bam4d_v42_runtime.js)、[Coding/修补](../experiments/20261207-p15-v42-beat-cvm/scripts/p15_coding.py)、[Fork-and-Jump](../experiments/20261206-p11-fork-jump-pilot/scripts/fork_worker.py)、[核心方法详解](METHOD.md)。
- **核心结果**： [P18 完整 32 题 + 三 seed](../experiments/20261208-p18-hard8-cvm-and-3seed-holdout/reports/p18_report.md)、[P19 三渲染器](../experiments/20261208-p19-cross-renderer-generality/reports/p19_cross_renderer_report.md)、[可计算的统一结果表](RESULTS.md)。
- **核心对照**： [CVM-Qwen 原冻结 harness](../baselines/cvm_qwen_frozen/)、[Coda-DaVinci E0](../experiments/20261130-p3-baselines-e0/reports/p3_e0_cost_accounting.md)、[P12 五臂消融](../experiments/20261207-p12-markov-repair-ablation/reports/p12_ablation_report.md)、[P17 单因素](../experiments/20261208-p17-insight1-e4-medium-scale/reports/p17_insight1_report.md)。
- **示意图和可视化**：[图表画廊](GALLERY.md)、[32 个真实场景 IR](../examples/frozen_scenes.json)、[配对视频与 3D 预览](../examples/README.md)。

![系统主线](../figures/method_overview.svg)

## 封盘结果摘要

主表（P18，seed=42）：32/32 交付，任务分 0.634，严格通过 20/32；
CVM-Qwen 28/32 交付，全题 0.546，严格通过 15/32。
平均已知 Coding token 40.8K vs 462.6K（11.35× 压缩）。
但 Hard-8 的物理题仍有明显差距，不能宣称全任务都优于 CVM。

Holdout-12 三 seed：BAM 0.688±0.031，CVM 0.477±0.040，
Pure H3 0.574±0.100；对 CVM 全题配对提升 +0.211，95% CI
[+0.006,+0.429]。共同交付 9 题的置信区间跨 0。

P19：同一白模在 Wan 1.3B 和 EdenLive 5B 无需重新 Coding。
Eden 的 RGB 强条件容易近似复制白模，这不是写实化成功的证据。
详见结果页的有效样本分母、非 VLM 与独立 VLM 不一致、以及负结果。

## 无 GPU 复核

在仓库根目录执行：

```bash
python -B scripts/verify_snapshot.py
python -B -m unittest discover -s tests -v
python -B scripts/build_result_tables.py
python -B scripts/cpu_demo.py --mode lower --out runs/lower
```

[CPU 实际渲染及完整依赖说明](REPRODUCIBILITY.md)。
保留历史目录结构，冻结 v4.2 源码 18/18 SHA 一致；为隐私，
部分早期路径和共享服务器运维元数据已在仓库副本脱敏。
未上传权重、完整数据集、密钥和大批原始视频。
