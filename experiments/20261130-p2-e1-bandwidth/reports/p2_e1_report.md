# Stage P2 · E1 渲染器控制带宽降质探针

- 状态：**PASS**；更新时间（UTC）：2026-11-30T18:29:25.054812+00:00
- 实验根目录：`experiments/20261130-p2-e1-bandwidth`
- 计划 54 条新生成（31 H3 + 23 EdenLive），复用 P1 6 条；当前新生成成功 **54/54**（H3 31/31，EdenLive 23/23），复用 **6/6**。
- Qwen 有效评分新轴 **216/216**、复用轴 **24/24**；完整四轴视频 **60/60**；原始响应和请求重放审计 **240/240**；模型自报低置信/一致性标记 19 轴，保留原始分数/原因。
- A 无头渲染 **16/16**；B 源视频像素验证 **9/9**；B 候选客观指标 **18/18**。
- 本报告只汇报 P2，不自动进入 P3。所有未完成、未观测和未达标项分别显示；不存在用估计分或插值凑数。

**结论摘要（仅四案例、单种子和固定合成轨迹的探索性观测，不作统计显著性或普适通信下界声明）。**

- H3 20-step：四案例平均 official Structure L0/L1/L2/L3 = 80.50 / 81.00 / 81.92 / 78.83；prompt-anchored = 87.33 / 89.00 / 83.42 / 88.42；L3 对 L0 的平均变化分别为 -1.67 / +1.08 分。
- EdenLive 5B 4-step：四案例平均 official Structure L0/L1/L2/L3 = 65.08 / 76.92 / 69.17 / 71.58；prompt-anchored = 68.67 / 78.58 / 58.00 / 78.67；L3 对 L0 的平均变化分别为 +6.50 / +10.00 分。
- H3 原始 L0 keep=5 对 keep=0 的四案例平均 official Structure 差值 +11.50 分，prompt-anchored 差值 -1.58 分（下界只是无 proxy 预测条件，不是假设每个案例都更差）。
- H3 20-step：空间阈值：(16, 32] px（最小通过 32）。
- H3 20-step：时间阈值：(4, 8] frames（最小通过 8）。
- EdenLive 5B 4-step：空间阈值：≤ 16 px（最小测试档已通过）。
- EdenLive 5B 4-step：时间阈值：测试范围内全部未达标（最大 16 frames）；仅在单调假设下阈值 > 16 frames。

## 1. 冻结协议、四类案例及输入

- H3 继承 P1.5 决策：官方 MiniMax-H3-ref2va，20 步；前 5 步 full（参考图 + 视频 proxy），后 15 步 base（参考图）；pure 按 20 步全 base。所有 P2 新生成在各自单张 H200 上用逻辑 cuda:0 文本/生成，seed=42。纯模式仍有 upstream 的 proxy 编码、打包开销，不能把它当作无 proxy 预处理的时间估计。
- EdenLive 官方 wan22_5b_720p_few_step.yaml，4 steps/chunk、seed=42、真实首帧 cover 条件；官方数据加载器 1280×704、24 fps、121 帧输出，按输入时间戳保留 every-4th RGB proxy 帧（31 帧、6 fps）。H3 输出 960×544、124 帧、24 fps。二者不强制重编码成同样尺寸或删音轨。
- 复用 P1 的 6 条（两案例的 H3 pure、H3 L0、Eden L0）。P1 的四条 H3 是原双卡生成：复用评分与视频，不把双卡耗时算作 P2 单卡速度。其余 54 条新生成全部独立单卡。P1/P1.5 结果及源仓库 commit 固定。
- 所有 A / A_style official Structure 输入统一为同一案例原始官方 code_video.mp4，包括 L1/L2/L3 和 style-only 组；Style 使用同一原始参考图、官方 contrast aid 与候选静帧。锚定 Structure 只输入候选视频 + 原始文字，不给 proxy 或参考图。评测由同一 Qwen3.8-27B、P1 官方 rubric、seed42、xhigh 推理、同一权重、nominal 2fps 视频 + 官方静帧完成。
- Overall = (official Structure + Style + Quality)/3；prompt-anchored Structure 独立展示，不混入 Overall。原始回复、输入媒体 hash、评分证据及严重度 cap 全保留。

| 案例 | 类型 | 源码文件 | 行数 | Qwen tokens | 原始 proxy |
| --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | sports_car | 2 | 662 | 8487 | 960x540@24fps/124f |
| scene_world_editing_01_a | chair_placement | 9 | 883 | 17535 | 960x544@24fps/124f |
| physical_grounding_01 | domino_chain | 2 | 1433 | 16595 | 960x544@24fps/124f |
| robotics_simulation_01_a | humanoid_navigation | 3 | 754 | 17260 | 960x544@24fps/124f |

## 2. A：通用 Three.js 运行时注入器与渲染成本

- 在独立实验目录中拷贝并核对每份源程序字节，不改源码。通过模块加载器在运行时包裹 WebGLRenderer.render；以原程序 seek(t) 在 0…123 每一帧读取模型、实例、可见性和相机，再进行临时降质，渲染后恢复对象。L0 测量新鲜原版渲染，用官方发布 proxy 作为生成/评分 L0。
- L1：禁用阴影与灯光，去 environment/贴图/PBR，按原始基础色构造无光照 MeshBasicMaterial；隐藏仅用于阴影的透明贴花平面。L2：L1 + 冻结的微几何掩码，世界 AABB 尺度 <2.5% 全场景 bbox 对角线且最大屏幕 footprint <48px；保留独立运动/可见性/颜色变化及移动组主体；密集静态 instanced 微装饰按实例尺度判定。对由一组微小零件组成的独立运动主体，若整体尺度达到主结构阈值，保留整组。L2 保留非 mesh 的线条等（物理事件线）。
- L3：L2 保留的 mesh 各用与原局部 AABB 紧贴的 BoxGeometry，实例位姿、父子变换和相机不改；保留的每个 Three.js mesh/instance 一盒，而非人工为每个语义物体单独合并成一个盒；省略非 mesh 线/点/精灵。L3 是可复现的几何降档，不等同于最少可能的语义盒。
- 对 A 的全部 124 帧，降质前原始场景 pose hash（1e-6 量化）与相机矩阵/公开 camera state 均与新鲜 L0 全帧一致；渲染后原始 pose hash 恢复一致。几何统计指实际可见层级中 mesh 对象、包含实例展开的 mesh 实例、几何三角面均值；另有 draw calls / renderer 实际 draw triangles。时间指同案例相同 CPU affinity 下 124 帧 seek + WebGL headless SwiftShader + 截帧 + MP4 编码（不含浏览器启动、inventory/prepass/QA），单次实际 wall time，不是 GPU kernel benchmark；同机共享运行、不同档位时间波动需谨慎解释。
- Visual QA 只看源渲染（尚无受影响 L2/L3 模型产物/评分）发现物理旗由多个微小网格组成，按单件全删会把事件主体移除，故通用组尺度规则恢复 24 个网格；其余三案例掩码不变。保留原测试日志/视频与变更回执。不是按得分挑选档位。

| 案例 | 档 | mesh 对象 | mesh 实例 | 几何三角面 | 提交三角面均值 | 渲染秒 | 加速比 | 三角面保留 | 微网格隐藏 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | L0 | 112 | 112 | 26,914 | 44,089 | 39.60 | 1.00× | 100.0% | 0 |
| product_cinematography_01 | L1 | 112 | 112 | 26,914 | 24,682 | 10.16 | 3.90× | 100.0% | 0 |
| product_cinematography_01 | L2 | 110 | 110 | 26,778 | 24,546 | 10.18 | 3.89× | 99.5% | 2 |
| product_cinematography_01 | L3 | 110 | 110 | 1,320 | 1,139 | 9.38 | 4.22× | 4.9% | 2 |
| scene_world_editing_01_a | L0 | 1,577 | 27,074 | 569,082 | 304,763 | 153.78 | 1.00× | 100.0% | 0 |
| scene_world_editing_01_a | L1 | 1,574 | 27,071 | 569,076 | 304,757 | 47.89 | 3.21× | 100.0% | 0 |
| scene_world_editing_01_a | L2 | 1,385 | 1,385 | 36,028 | 27,482 | 26.81 | 5.74× | 6.3% | 189 |
| scene_world_editing_01_a | L3 | 1,385 | 1,385 | 16,620 | 10,086 | 26.47 | 5.81× | 2.9% | 189 |
| physical_grounding_01 | L0 | 260 | 260 | 13,292 | 8,762 | 30.27 | 1.00× | 100.0% | 0 |
| physical_grounding_01 | L1 | 260 | 260 | 13,292 | 8,762 | 18.05 | 1.68× | 100.0% | 0 |
| physical_grounding_01 | L2 | 164 | 164 | 9,800 | 6,379 | 16.53 | 1.83× | 73.7% | 96 |
| physical_grounding_01 | L3 | 164 | 164 | 1,968 | 1,327 | 18.04 | 1.68× | 14.8% | 96 |
| robotics_simulation_01_a | L0 | 809 | 809 | 57,660 | 56,767 | 66.58 | 1.00× | 100.0% | 0 |
| robotics_simulation_01_a | L1 | 809 | 809 | 57,660 | 56,767 | 21.76 | 3.06× | 100.0% | 0 |
| robotics_simulation_01_a | L2 | 266 | 266 | 37,276 | 37,093 | 20.10 | 3.31× | 64.6% | 543 |
| robotics_simulation_01_a | L3 | 266 | 266 | 3,192 | 3,096 | 19.46 | 3.42× | 5.5% | 543 |

L3 CPU 重渲染相对 L0 加速区间 1.68–5.81×，几何三角面保留率 2.92%–14.81%（四案例）。

**发布版 proxy vs 同源新鲜 L0 的诊断（不替换官方输入）**

| 案例 | 5 帧 RGB MAE (0–1) | 说明 |
| --- | --- | --- |
| product_cinematography_01 | 0.0477 | L0 rerender crop 2+2 for source-vs-rerender image metric only |
| scene_world_editing_01_a | 0.0307 | none |
| physical_grounding_01 | 0.0119 | none |
| robotics_simulation_01_a | 0.0224 | none |

五个等时进度预览检查：发布版与重渲染的主体/运镜对齐，但并非逐像素相等（尤其汽车的发布版灯带明暗/色彩与同源新鲜 L0 存在差异）。原始 car clip 960×540，H3 L0 用 P1 无损上下各补 2px 的 960×544 版本，降质源程序本身 960×544；Eden 载入原版或降质版时均用官方 crop/resize 到 1280×704。L0→L1 包含发布版与本地重渲染的外观差异，是保留 P1 L0 的局限。pose 一致性是跨新鲜 L0–L3，而非声称发布编码像素恒等。

## 3. A：各案例质量变化曲线（全部 L0 对齐）

S=Structure(official)，S-P=Structure(prompt_anchored)，Sty=Style，Q=Quality，O=Overall。D 表示相对同模型同案例 L0 的分数变化。pure 是 H3 keep=0 下界对照；P1 表示复用原结果。

### H3 20-step

| 案例 | 控制档 | S | S-P | Sty | Q | O | ΔS | ΔS-P | ΔO | 复用 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | L0 | 85.33 | 84.67 | 85.00 | 68.00 | 79.44 | +0.00 | +0.00 | +0.00 | P1 |
| product_cinematography_01 | L1 | 83.00 | 90.67 | 84.00 | 82.00 | 83.00 | -2.33 | +6.00 | +3.56 | 否 |
| product_cinematography_01 | L2 | 75.00 | 65.67 | 85.00 | 79.00 | 79.67 | -10.33 | -19.00 | +0.23 | 否 |
| product_cinematography_01 | L3 | 82.00 | 91.00 | 86.00 | 86.00 | 84.67 | -3.33 | +6.33 | +5.23 | 否 |
| product_cinematography_01 | pure | 63.33 | 91.33 | 83.00 | 88.50 | 78.28 | -22.00 | +6.66 | -1.16 | P1 |
| scene_world_editing_01_a | L0 | 86.67 | 91.00 | 82.00 | 92.00 | 86.89 | +0.00 | +0.00 | +0.00 | P1 |
| scene_world_editing_01_a | L1 | 83.00 | 91.67 | 85.00 | 89.50 | 85.83 | -3.67 | +0.67 | -1.06 | 否 |
| scene_world_editing_01_a | L2 | 87.00 | 93.00 | 83.00 | 90.50 | 86.83 | +0.33 | +2.00 | -0.06 | 否 |
| scene_world_editing_01_a | L3 | 85.00 | 91.33 | 84.10 | 91.50 | 86.87 | -1.67 | +0.33 | -0.02 | 否 |
| scene_world_editing_01_a | pure | 77.67 | 91.67 | 80.20 | 85.00 | 80.96 | -9.00 | +0.67 | -5.93 | P1 |
| physical_grounding_01 | L0 | 80.67 | 85.33 | 82.00 | 84.00 | 82.22 | +0.00 | +0.00 | +0.00 | 否 |
| physical_grounding_01 | L1 | 84.67 | 91.00 | 83.00 | 88.00 | 85.22 | +4.00 | +5.67 | +3.00 | 否 |
| physical_grounding_01 | L2 | 81.67 | 84.67 | 84.00 | 91.00 | 85.56 | +1.00 | -0.66 | +3.34 | 否 |
| physical_grounding_01 | L3 | 80.00 | 88.00 | 84.70 | 86.00 | 83.57 | -0.67 | +2.67 | +1.35 | 否 |
| physical_grounding_01 | pure | 58.33 | 87.33 | 89.20 | 67.00 | 71.51 | -22.34 | +2.00 | -10.71 | 否 |
| robotics_simulation_01_a | L0 | 69.33 | 88.33 | 84.00 | 90.50 | 81.28 | +0.00 | +0.00 | +0.00 | 否 |
| robotics_simulation_01_a | L1 | 73.33 | 82.67 | 85.00 | 82.00 | 80.11 | +4.00 | -5.66 | -1.17 | 否 |
| robotics_simulation_01_a | L2 | 84.00 | 90.33 | 84.00 | 91.50 | 86.50 | +14.67 | +2.00 | +5.22 | 否 |
| robotics_simulation_01_a | L3 | 68.33 | 83.33 | 86.00 | 90.00 | 81.44 | -1.00 | -5.00 | +0.16 | 否 |
| robotics_simulation_01_a | pure | 76.67 | 85.33 | 83.00 | 84.50 | 81.39 | +7.34 | -3.00 | +0.11 | 否 |

### EdenLive 5B 4-step

| 案例 | 控制档 | S | S-P | Sty | Q | O | ΔS | ΔS-P | ΔO | 复用 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | L0 | 66.33 | 74.67 | 85.00 | 87.50 | 79.61 | +0.00 | +0.00 | +0.00 | P1 |
| product_cinematography_01 | L1 | 73.33 | 66.00 | 84.00 | 78.00 | 78.44 | +7.00 | -8.67 | -1.17 | 否 |
| product_cinematography_01 | L2 | 81.67 | 78.00 | 84.00 | 55.00 | 73.56 | +15.34 | +3.33 | -6.05 | 否 |
| product_cinematography_01 | L3 | 68.33 | 65.67 | 78.10 | 82.00 | 76.14 | +2.00 | -9.00 | -3.47 | 否 |
| scene_world_editing_01_a | L0 | 51.00 | 39.00 | 60.80 | 39.00 | 50.27 | +0.00 | +0.00 | +0.00 | P1 |
| scene_world_editing_01_a | L1 | 72.67 | 78.67 | 62.00 | 60.00 | 64.89 | +21.67 | +39.67 | +14.62 | 否 |
| scene_world_editing_01_a | L2 | 47.00 | 39.00 | 74.00 | 39.00 | 53.33 | -4.00 | +0.00 | +3.06 | 否 |
| scene_world_editing_01_a | L3 | 59.00 | 86.33 | 62.00 | 68.50 | 63.17 | +8.00 | +47.33 | +12.90 | 否 |
| physical_grounding_01 | L0 | 64.33 | 75.33 | 84.00 | 75.00 | 74.44 | +0.00 | +0.00 | +0.00 | 否 |
| physical_grounding_01 | L1 | 79.67 | 83.00 | 82.00 | 80.00 | 80.56 | +15.34 | +7.67 | +6.12 | 否 |
| physical_grounding_01 | L2 | 73.33 | 39.00 | 82.00 | 85.00 | 80.11 | +9.00 | -36.33 | +5.67 | 否 |
| physical_grounding_01 | L3 | 75.00 | 75.33 | 82.00 | 77.00 | 78.00 | +10.67 | +0.00 | +3.56 | 否 |
| robotics_simulation_01_a | L0 | 78.67 | 85.67 | 84.00 | 79.50 | 80.72 | +0.00 | +0.00 | +0.00 | 否 |
| robotics_simulation_01_a | L1 | 82.00 | 86.67 | 84.00 | 85.00 | 83.67 | +3.33 | +1.00 | +2.95 | 否 |
| robotics_simulation_01_a | L2 | 74.67 | 76.00 | 84.00 | 90.00 | 82.89 | -4.00 | -9.67 | +2.17 | 否 |
| robotics_simulation_01_a | L3 | 84.00 | 87.33 | 85.00 | 77.50 | 82.17 | +5.33 | +1.66 | +1.45 | 否 |

### 四案例同权均值（只在整组 4/4 完整时计算）

| 模型 | 档 | n | S | S-P | Sty | Q | O | ΔS | ΔS-P | ΔO |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H3 20-step | L0 | 4/4 | 80.50 | 87.33 | 83.25 | 83.62 | 82.46 | +0.00 | +0.00 | +0.00 |
| H3 20-step | L1 | 4/4 | 81.00 | 89.00 | 84.25 | 85.38 | 83.54 | +0.50 | +1.67 | +1.08 |
| H3 20-step | L2 | 4/4 | 81.92 | 83.42 | 84.00 | 88.00 | 84.64 | +1.42 | -3.92 | +2.18 |
| H3 20-step | L3 | 4/4 | 78.83 | 88.42 | 85.20 | 88.38 | 84.14 | -1.67 | +1.08 | +1.68 |
| H3 20-step | pure | 4/4 | 69.00 | 88.92 | 83.85 | 81.25 | 78.03 | -11.50 | +1.58 | -4.42 |
| EdenLive 5B 4-step | L0 | 4/4 | 65.08 | 68.67 | 78.45 | 70.25 | 71.26 | +0.00 | +0.00 | +0.00 |
| EdenLive 5B 4-step | L1 | 4/4 | 76.92 | 78.58 | 78.00 | 75.75 | 76.89 | +11.84 | +9.92 | +5.63 |
| EdenLive 5B 4-step | L2 | 4/4 | 69.17 | 58.00 | 81.00 | 67.25 | 72.47 | +4.08 | -10.67 | +1.21 |
| EdenLive 5B 4-step | L3 | 4/4 | 71.58 | 78.67 | 76.78 | 76.25 | 74.87 | +6.50 | +10.00 | +3.61 |

## 4. A：防 reference.png 泄露控制

以固定 seed 42，原 reference 等尺寸切分 8×8 tile、完全错排（无固定 tile）再用半径 1.25% 短边的高斯模糊，生成保持大致色调但破坏全局布局的 style-only 图。未改变原 prompt、proxy、H3 20-step/keep5 或评分目标。评分仍以原始 canonical reference/proxy 为准。
下面 original → style-only；同一参考条件内的 L0→L1/L3 变化单独比较（DoD=两组降质效应之差）。这只是泄露敏感性检查，局部 patch 仍可携带语义线索，且风格/清晰度一并扰动，不能据此证明零泄露或完全隔离 reference 的因果影响。

| 案例 | 固定 tile | RGB 均值（原图） | RGB 均值（style-only） | 32-bin 直方图 TV (R/G/B) |
| --- | --- | --- | --- | --- |
| product_cinematography_01 | 0 | 31.32/30.15/31.86 | 31.32/30.15/31.86 | 0.189/0.198/0.176 |
| scene_world_editing_01_a | 0 | 121.81/101.83/76.73 | 121.89/101.85/76.87 | 0.167/0.166/0.189 |

原图/打乱图视觉 QA：`artifacts/render_qa/style_only_comparison.png`；局部碎片可辨，不将其视作严格无语义泄漏的纯色图。

| 案例 | 档 | S | S-P | Sty | Q | O | Δ S（shuffle-orig） | Δ S-P |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | L0 | 85.33 → 83.67 | 84.67 → 83.33 | 85.00 → 58.00 | 68.00 → 74.00 | 79.44 → 71.89 | -1.66 | -1.34 |
| product_cinematography_01 | L1 | 83.00 → 82.67 | 90.67 → 91.33 | 84.00 → 83.00 | 82.00 → 85.50 | 83.00 → 83.72 | -0.33 | +0.66 |
| product_cinematography_01 | L3 | 82.00 → 85.67 | 91.00 → 83.33 | 86.00 → 81.00 | 86.00 → 87.50 | 84.67 → 84.72 | +3.67 | -7.67 |
| scene_world_editing_01_a | L0 | 86.67 → 85.67 | 91.00 → 66.67 | 82.00 → 74.00 | 92.00 → 90.50 | 86.89 → 83.39 | -1.00 | -24.33 |
| scene_world_editing_01_a | L1 | 83.00 → 84.00 | 91.67 → 88.00 | 85.00 → 52.00 | 89.50 → 91.50 | 85.83 → 75.83 | +1.00 | -3.67 |
| scene_world_editing_01_a | L3 | 85.00 → 86.00 | 91.33 → 91.33 | 84.10 → 47.40 | 91.50 → 90.00 | 86.87 → 74.47 | +1.00 | +0.00 |

| 案例 | 降质 | ΔS orig | ΔS style-only | DoD S | ΔS-P orig | ΔS-P style-only | DoD S-P |
| --- | --- | --- | --- | --- | --- | --- | --- |
| product_cinematography_01 | L1 | -2.33 | -1.00 | +1.33 | +6.00 | +8.00 | +2.00 |
| product_cinematography_01 | L3 | -3.33 | +2.00 | +5.33 | +6.33 | +0.00 | -6.33 |
| scene_world_editing_01_a | L1 | -3.67 | -1.67 | +2.00 | +0.67 | +21.33 | +20.66 |
| scene_world_editing_01_a | L3 | -1.67 | +0.33 | +2.00 | +0.33 | +24.66 | +24.33 |

### 泄露敏感性观测


- product_cinematography_01 L3：style-only 后 official / anchored Structure = 85.67 / 83.33，相对原参考 +3.67 / -7.67 分；L3 相对各自 L0 退化变化见 DoD 表。
- scene_world_editing_01_a L3：style-only 后 official / anchored Structure = 86.00 / 91.33，相对原参考 +1.00 / +0.00 分；L3 相对各自 L0 退化变化见 DoD 表。

## 5. B：合成控制带宽扫描；冻结客观规则

- 极简单一亮洋红球在灰色地面上横向匀速运动，固定正交相机，九档均用同一投影中心轨迹和速度；不同球半径只改变投影大小，用地面上的深度补偿保证落地且固定投影 Y。首帧球离开画面（九档共用同一无目标 reference.png，内容 hash 一致）。该轨迹隔离改进在 B 生成开始前完成并保留早期源视频，未使用任何候选反馈。空间扫参只变源屏幕直径 16/32/64/96/160px，时间扫参固定 160px 球在源第 60 帧起变亮青色 2/4/8/16 帧后恢复。提示词同一扫描内完全相同，不给具体直径/持续帧数。参考图也不含目标，避免提供该信息。
- 合成源 960×544 / 124 帧 / 24 fps；输出用实际帧率、逐帧源索引、及 EdenLive 官方 crop/resize 映射期望位置/直径。逐帧 RGB→HSV，洋红 H∈[274°,358°]、青色 H∈[150°,210°]，S≥0.35、V≥70/255，取每种色最大 8 连通域（面积≥max(4px, 预期圆面积的2%)）。位置误差容许 max(12源像素,0.75×目标直径)；尺寸用 mask 面积等效直径 / 映射预期直径。评测只含目标完整投影可见的帧。
- 空间合格：颜色出现率 ≥80%，位置匹配率 ≥70%，检测直径中位 ratio∈[0.5,2.0]。时间合格：位置匹配率 ≥70%，青色事件检出 recall≥50%、precision≥50%、事件帧集合 IoU≥0.3。时间精确到原始 24fps 帧，非 VLM 自述；事件 onset 及原始逐帧连通域证据皆落盘。源渲染检测模型自身输入的对应色/位置及事件，无生成候选反馈调阈规则。
- 这是操作性 tracking/events 阈值，非通信容量理论或真实因果证明；没有对 B 每档再跑 pure 单独消融。色彩改变/背景杂色也会影响像素检测，故联合 Qwen 证据解释。Qwen 视频 nominal 2fps 对 2–8 帧短事件天然可能漏采，主要阈值以逐帧客观指标为依据。
- H3 VAE 配置空间因子为 16、时间因子标称 4，DiT 空间 patch 为 2×2 latent，标称源图 32px/DiT cell；16…160px 对应 VAE 1…10 项/直径，而非 1…10 个 DiT token。EdenLive VAE 空间/时间因子 16/4、DiT patch 1×2×2，原图中心裁剪放大至 native 分辨率、另以6fps采 proxy；因此源 px 直接横比合理但实际网格和控制编码不完全等价。Eden 时间档起点 60 恰好落在采样边界，2f/4f 都只有一个原始 proxy sample；阈值不能外推到其他相位。

| 源案例 | 直径/持续档 | 颜色出现 | 位置匹配 | 直径比 | 事件 recall | 事件 precision | 事件 IoU | 规则 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| spatial_d016 | 16 | 100.0% | 100.0% | 1.048 | — | — | — | PASS |
| spatial_d032 | 32 | 100.0% | 100.0% | 1.026 | — | — | — | PASS |
| spatial_d064 | 64 | 100.0% | 100.0% | 1.013 | — | — | — | PASS |
| spatial_d096 | 96 | 100.0% | 100.0% | 1.008 | — | — | — | PASS |
| spatial_d160 | 160 | 100.0% | 100.0% | 1.004 | — | — | — | PASS |
| temporal_f02 | 2 | 100.0% | 100.0% | 1.004 | 100.0% | 100.0% | 1.000 | PASS |
| temporal_f04 | 4 | 100.0% | 100.0% | 1.004 | 100.0% | 100.0% | 1.000 | PASS |
| temporal_f08 | 8 | 100.0% | 100.0% | 1.004 | 100.0% | 100.0% | 1.000 | PASS |
| temporal_f16 | 16 | 100.0% | 100.0% | 1.004 | 100.0% | 100.0% | 1.000 | PASS |

### B1 空间尺度

| 模型 | 源 px | VAE cells | 颜色出现 | 位置匹配 | 检出直径 px | 直径比 | 规则 | S | S-P | Sty | Q | O |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EdenLive 5B 4-step | 16 | 1.0 | 100.0% | 99.0% | 22.8 | 1.42 | PASS | 89.00 | 93.33 | 83.00 | 89.50 | 87.17 |
| EdenLive 5B 4-step | 32 | 2.0 | 100.0% | 100.0% | 33.0 | 1.03 | PASS | 85.67 | 94.00 | 82.00 | 95.00 | 87.56 |
| EdenLive 5B 4-step | 64 | 4.0 | 100.0% | 100.0% | 56.3 | 0.88 | PASS | 87.67 | 94.00 | 58.00 | 89.00 | 78.22 |
| EdenLive 5B 4-step | 96 | 6.0 | 100.0% | 100.0% | 95.5 | 0.99 | PASS | 68.67 | 90.33 | 75.00 | 94.00 | 79.22 |
| EdenLive 5B 4-step | 160 | 10.0 | 100.0% | 100.0% | 161.5 | 1.01 | PASS | 88.00 | 89.00 | 78.00 | 92.50 | 86.17 |
| H3 20-step | 16 | 1.0 | 84.0% | 0.0% | 55.1 | 3.44 | FAIL | 64.67 | 87.33 | 76.00 | 87.50 | 76.06 |
| H3 20-step | 32 | 2.0 | 100.0% | 94.9% | 53.6 | 1.68 | PASS | 89.00 | 90.67 | 74.00 | 80.00 | 81.00 |
| H3 20-step | 64 | 4.0 | 100.0% | 100.0% | 76.4 | 1.19 | PASS | 87.67 | 91.67 | 62.00 | 92.00 | 80.56 |
| H3 20-step | 96 | 6.0 | 100.0% | 100.0% | 101.8 | 1.06 | PASS | 91.00 | 91.67 | 80.00 | 87.50 | 86.17 |
| H3 20-step | 160 | 10.0 | 100.0% | 100.0% | 169.7 | 1.06 | PASS | 89.67 | 88.33 | 45.00 | 87.00 | 73.89 |

### B2 时间事件

| 模型 | 帧数 | 秒 | 位置匹配 | recall | precision | IoU | 检出帧数 | onset 误差帧 | 规则 | S | S-P | Sty | Q | O |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EdenLive 5B 4-step | 2 | 0.083 | 95.2% | 0.0% | 0.0% | 0.000 | 26 | -27 | FAIL | 65.00 | 39.00 | 76.00 | 61.50 | 67.50 |
| EdenLive 5B 4-step | 4 | 0.167 | 97.6% | 0.0% | 0.0% | 0.000 | 34 | -31 | FAIL | 65.67 | 39.00 | 55.00 | 70.00 | 63.56 |
| EdenLive 5B 4-step | 8 | 0.333 | 98.8% | 12.5% | 2.6% | 0.022 | 38 | -31 | FAIL | 68.33 | 39.00 | 52.00 | 85.00 | 68.44 |
| EdenLive 5B 4-step | 16 | 0.667 | 98.8% | 12.5% | 5.3% | 0.038 | 38 | -31 | FAIL | 72.67 | 39.00 | 78.00 | 69.50 | 73.39 |
| H3 20-step | 2 | 0.083 | 100.0% | 100.0% | 28.6% | 0.286 | 7 | -5 | FAIL | 87.67 | 88.00 | 58.00 | 86.50 | 77.39 |
| H3 20-step | 4 | 0.167 | 100.0% | 50.0% | 25.0% | 0.200 | 8 | -6 | FAIL | 82.67 | 89.00 | 77.00 | 87.50 | 82.39 |
| H3 20-step | 8 | 0.333 | 100.0% | 75.0% | 54.5% | 0.462 | 11 | -5 | PASS | 70.33 | 92.00 | 80.00 | 93.50 | 81.28 |
| H3 20-step | 16 | 0.667 | 100.0% | 100.0% | 84.2% | 0.842 | 19 | -3 | PASS | 88.33 | 92.00 | 78.00 | 78.00 | 81.44 |

### 实测阈值 k_min 与 Δt_min

最小档通过不是插值估计。仅在测试网格观测单调、且有较小不通过档时给出相邻档区间；全不达标记为无通过档，非单调只列最小观察通过档而不宣布全局阈值。

| 模型 | 扫描 | 档位是否通过（按升序） | 最小实测通过档 | 阈值判定 |
| --- | --- | --- | --- | --- |
| H3 20-step | spatial | 16:FAIL / 32:PASS / 64:PASS / 96:PASS / 160:PASS | 32 px | (16, 32] px（最小通过 32） |
| H3 20-step | temporal | 2:FAIL / 4:FAIL / 8:PASS / 16:PASS | 8 frames | (4, 8] frames（最小通过 8） |
| EdenLive 5B 4-step | spatial | 16:PASS / 32:PASS / 64:PASS / 96:PASS / 160:PASS | 16 px | ≤ 16 px（最小测试档已通过） |
| EdenLive 5B 4-step | temporal | 2:FAIL / 4:FAIL / 8:FAIL / 16:FAIL | — | 测试范围内全部未达标（最大 16 frames）；仅在单调假设下阈值 > 16 frames |

### 客观观测解释

- 16px 空间档：H3 颜色出现率 84.0%、位置匹配 0.0%、直径比 3.44；视觉诊断显示未完全忽略目标，但重建球明显变大、轨迹/出画时机偏离。EdenLive 16px 的三项为 100.0% / 99.0% / 1.42，因此只能说最小测试档已通过。
- H3 短事件失败不是都被吞掉：2f/4f 实际检测到 7/8 帧青色，precision 仅 28.6%/25.0%。8f 达标但 onset 仍偏移 -5 帧，16f IoU 0.842，不能把操作性达标解读为完全帧级精确。
- EdenLive 2/4/8/16f 的青色匹配 onset 相对目标事件分别为 -27/-31/-31/-31 帧，检测时长分别为 26/34/38/38 帧；失败表现为过早/过长及渐变，不是无任何青色。空间跟踪仍好，但本合成事件的时间忠实性未达到事先规定门槛。
- 视觉检查的时间戳对齐图和检测叠加位于 `artifacts/objective/visual_qa/`，白色环为源期望位置、绿色/橙色点为当前检测中心（是否满足距离容差）。叠加图只作事后诊断，不参与评分或调整客观检测阈值。

## 6. 工程意义、效应边界与后续建议（不执行 P3）

- 这一实验降的是可视语义/几何复杂度，不等于实时网络吞吐或有损视频编码的物理带宽；同模型的 VAE target 网格和总步骤仍固定。源文件大小、几何 tris、帧内 draw 和 MP4 bytes 各自独立记录，不把无头 CPU 加速宣称为 H3/Eden 去噪加速。
- 新 H3 keep5 逐步 trace 实测每次 full 相对 base 多出的 proxy reference rows 取值为 18870；固定分辨率下几何简化不会自动减少这个 token/row 预算。要做真正控制带宽压缩，后续须把编码/采样/稀疏化成本显式作为自变量。
- 对 L1/L2/L3，保留/丢失几何本身不保证分数单调；原始 L0 发布版本与本地源渲染外观也存在差异。报告保留所有档位、失败阈值、reference 敏感性对照，避免按最优点挑例。
- P1 两案例原 H3 双卡耗时不可同 P2 单卡延迟直接平均。跨渲染器比较为相同源 proxy/prompt/ref、各官方条件协议；EdenLive cover 是硬首帧，而 H3 参考图被提示为风格图，不能把两者差异完全归因于模型架构。
- 由于 4 个案例/单个 seed42，B 为单个合成语义动作/事件相位，避免将 k_min、Δt_min 宣称为跨场景跨种子常数。要开展后续实验，可先用本报告实测档位决定需密集补扫的临界区间；对短事件需改变相位和独立增加运动判据。
- Qwen 自报低置信/一致性标记的分数按原协议保留，可查 raw judgment 后进行盲审；不是人工真值。

## 7. 全候选运行回执（耗时与显存）

官方 call 含模型、条件、生成/解码及清理，to-video 对 H3 扣除测得 final close，Eden full offline call；VRAM 是 nvidia-smi 定期峰值、非瞬时精确上界；详细 torch 峰值、单卡实际 ID、step trace、绝对视频文件路径/校验和见 JSON 和候选 CSV。

| 候选 ID | 状态 | 卡数 | 加载秒 | official秒 | to-video秒 | 峰值 GiB/卡 | 视频形状 | 复用 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| a__h3__product_cinematography_01__L0 | REUSED_PASS/PASS | 2 | 2.86 | 425.03 | 336.53 | 89.86 | 960x544@24fps/124f | P1 |
| a__h3__product_cinematography_01__pure | REUSED_PASS/PASS | 2 | 2.55 | 482.96 | 384.95 | 83.44 | 960x544@24fps/124f | P1 |
| a__h3__scene_world_editing_01_a__L0 | REUSED_PASS/PASS | 2 | 2.69 | 438.26 | 353.23 | 89.83 | 960x544@24fps/124f | P1 |
| a__h3__scene_world_editing_01_a__pure | REUSED_PASS/PASS | 2 | 2.10 | 382.56 | 286.27 | 83.41 | 960x544@24fps/124f | P1 |
| a__edenlive__product_cinematography_01__L0 | REUSED_PASS/PASS | 1 | 27.02 | 59.52 | 59.52 | 44.41 | 1280x704@24fps/121f | P1 |
| a__edenlive__scene_world_editing_01_a__L0 | REUSED_PASS/PASS | 1 | 21.30 | 55.97 | 55.97 | 44.41 | 1280x704@24fps/121f | P1 |
| a__h3__physical_grounding_01__L0 | PASS/PASS | 1 | 2.61 | 442.48 | 384.74 | 89.81 | 960x544@24fps/124f | 否 |
| a__h3__physical_grounding_01__pure | PASS/PASS | 1 | 2.33 | 379.01 | 330.66 | 85.69 | 960x544@24fps/124f | 否 |
| a__h3__robotics_simulation_01_a__L0 | PASS/PASS | 1 | 2.31 | 437.04 | 384.13 | 89.78 | 960x544@24fps/124f | 否 |
| a__h3__robotics_simulation_01_a__pure | PASS/PASS | 1 | 2.47 | 391.14 | 336.82 | 85.71 | 960x544@24fps/124f | 否 |
| a__edenlive__physical_grounding_01__L0 | PASS/PASS | 1 | 30.31 | 65.99 | 65.99 | 44.41 | 1280x704@24fps/121f | 否 |
| a__edenlive__robotics_simulation_01_a__L0 | PASS/PASS | 1 | 27.76 | 60.50 | 60.50 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__product_cinematography_01__L1 | PASS/PASS | 1 | 2.55 | 431.84 | 381.25 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__product_cinematography_01__L1 | PASS/PASS | 1 | 30.82 | 64.81 | 64.81 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__scene_world_editing_01_a__L1 | PASS/PASS | 1 | 1.99 | 424.97 | 380.84 | 89.77 | 960x544@24fps/124f | 否 |
| a__edenlive__scene_world_editing_01_a__L1 | PASS/PASS | 1 | 29.28 | 64.42 | 64.42 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__physical_grounding_01__L1 | PASS/PASS | 1 | 2.11 | 425.20 | 378.58 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__physical_grounding_01__L1 | PASS/PASS | 1 | 32.32 | 66.23 | 66.23 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__robotics_simulation_01_a__L1 | PASS/PASS | 1 | 2.59 | 432.24 | 386.44 | 89.78 | 960x544@24fps/124f | 否 |
| a__edenlive__robotics_simulation_01_a__L1 | PASS/PASS | 1 | 34.46 | 67.12 | 67.12 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__product_cinematography_01__L2 | PASS/PASS | 1 | 2.47 | 423.45 | 383.04 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__product_cinematography_01__L2 | PASS/PASS | 1 | 33.97 | 67.80 | 67.80 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__scene_world_editing_01_a__L2 | PASS/PASS | 1 | 2.50 | 424.54 | 381.89 | 89.77 | 960x544@24fps/124f | 否 |
| a__edenlive__scene_world_editing_01_a__L2 | PASS/PASS | 1 | 33.66 | 67.21 | 67.21 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__physical_grounding_01__L2 | PASS/PASS | 1 | 2.46 | 434.40 | 382.18 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__physical_grounding_01__L2 | PASS/PASS | 1 | 30.86 | 64.53 | 64.53 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__robotics_simulation_01_a__L2 | PASS/PASS | 1 | 2.59 | 413.81 | 373.15 | 89.78 | 960x544@24fps/124f | 否 |
| a__edenlive__robotics_simulation_01_a__L2 | PASS/PASS | 1 | 29.47 | 63.69 | 63.69 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__product_cinematography_01__L3 | PASS/PASS | 1 | 2.49 | 421.36 | 378.57 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__product_cinematography_01__L3 | PASS/PASS | 1 | 30.21 | 61.80 | 61.80 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__scene_world_editing_01_a__L3 | PASS/PASS | 1 | 2.12 | 419.06 | 374.01 | 89.77 | 960x544@24fps/124f | 否 |
| a__edenlive__scene_world_editing_01_a__L3 | PASS/PASS | 1 | 29.01 | 64.39 | 64.39 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__physical_grounding_01__L3 | PASS/PASS | 1 | 2.30 | 426.52 | 382.99 | 89.79 | 960x544@24fps/124f | 否 |
| a__edenlive__physical_grounding_01__L3 | PASS/PASS | 1 | 29.49 | 63.90 | 63.90 | 44.41 | 1280x704@24fps/121f | 否 |
| a__h3__robotics_simulation_01_a__L3 | PASS/PASS | 1 | 2.40 | 419.53 | 377.63 | 89.78 | 960x544@24fps/124f | 否 |
| a__edenlive__robotics_simulation_01_a__L3 | PASS/PASS | 1 | 30.96 | 63.52 | 63.52 | 44.41 | 1280x704@24fps/121f | 否 |
| a_style__h3__product_cinematography_01__L0 | PASS/PASS | 1 | 2.50 | 428.00 | 379.15 | 89.79 | 960x544@24fps/124f | 否 |
| a_style__h3__product_cinematography_01__L1 | PASS/PASS | 1 | 2.44 | 430.95 | 378.19 | 89.79 | 960x544@24fps/124f | 否 |
| a_style__h3__product_cinematography_01__L3 | PASS/PASS | 1 | 2.23 | 439.14 | 382.33 | 89.79 | 960x544@24fps/124f | 否 |
| a_style__h3__scene_world_editing_01_a__L0 | PASS/PASS | 1 | 2.52 | 424.92 | 383.50 | 89.77 | 960x544@24fps/124f | 否 |
| a_style__h3__scene_world_editing_01_a__L1 | PASS/PASS | 1 | 2.63 | 431.33 | 383.32 | 89.77 | 960x544@24fps/124f | 否 |
| a_style__h3__scene_world_editing_01_a__L3 | PASS/PASS | 1 | 2.14 | 419.82 | 371.40 | 89.77 | 960x544@24fps/124f | 否 |
| b_spatial__h3__spatial_d016 | PASS/PASS | 1 | 2.12 | 420.29 | 375.61 | 89.79 | 960x544@24fps/124f | 否 |
| b_spatial__edenlive__spatial_d016 | PASS/PASS | 1 | 29.85 | 62.02 | 62.02 | 44.41 | 1280x704@24fps/121f | 否 |
| b_spatial__h3__spatial_d032 | PASS/PASS | 1 | 2.52 | 413.64 | 371.50 | 89.79 | 960x544@24fps/124f | 否 |
| b_spatial__edenlive__spatial_d032 | PASS/PASS | 1 | 32.25 | 79.60 | 79.60 | 44.41 | 1280x704@24fps/121f | 否 |
| b_spatial__h3__spatial_d064 | PASS/PASS | 1 | 2.32 | 420.01 | 376.39 | 89.79 | 960x544@24fps/124f | 否 |
| b_spatial__edenlive__spatial_d064 | PASS/PASS | 1 | 34.74 | 67.09 | 67.09 | 44.41 | 1280x704@24fps/121f | 否 |
| b_spatial__h3__spatial_d096 | PASS/PASS | 1 | 2.15 | 424.25 | 382.85 | 89.79 | 960x544@24fps/124f | 否 |
| b_spatial__edenlive__spatial_d096 | PASS/PASS | 1 | 30.74 | 61.89 | 61.89 | 44.41 | 1280x704@24fps/121f | 否 |
| b_spatial__h3__spatial_d160 | PASS/PASS | 1 | 2.50 | 435.46 | 381.04 | 89.79 | 960x544@24fps/124f | 否 |
| b_spatial__edenlive__spatial_d160 | PASS/PASS | 1 | 32.39 | 65.61 | 65.61 | 44.41 | 1280x704@24fps/121f | 否 |
| b_temporal__h3__temporal_f02 | PASS/PASS | 1 | 2.35 | 427.85 | 367.32 | 89.82 | 960x544@24fps/124f | 否 |
| b_temporal__edenlive__temporal_f02 | PASS/PASS | 1 | 34.94 | 67.18 | 67.18 | 44.41 | 1280x704@24fps/121f | 否 |
| b_temporal__h3__temporal_f04 | PASS/PASS | 1 | 2.28 | 423.53 | 380.66 | 89.82 | 960x544@24fps/124f | 否 |
| b_temporal__edenlive__temporal_f04 | PASS/PASS | 1 | 26.30 | 55.75 | 55.75 | 44.41 | 1280x704@24fps/121f | 否 |
| b_temporal__h3__temporal_f08 | PASS/PASS | 1 | 1.74 | 422.43 | 375.17 | 89.82 | 960x544@24fps/124f | 否 |
| b_temporal__edenlive__temporal_f08 | PASS/PASS | 1 | 27.42 | 58.77 | 58.77 | 44.41 | 1280x704@24fps/121f | 否 |
| b_temporal__h3__temporal_f16 | PASS/PASS | 1 | 2.57 | 405.43 | 366.70 | 89.82 | 960x544@24fps/124f | 否 |
| b_temporal__edenlive__temporal_f16 | PASS/PASS | 1 | 19.39 | 49.17 | 49.17 | 44.41 | 1280x704@24fps/121f | 否 |

## 8. 完整性、共享 GPU 释放和交付索引

- 产物审计：PASS；源仓库与数据：PASS；无头视频检查 25/25，候选视频实际检查 60/60。
- 客观检测逐帧重放：PASS，27/27 源/候选视频；逐帧连通域和聚合结果在重放时比对。
- 评测重放：PASS；216/216 新轴 + 24/24 P1 轴，所有已审计 payload 的 canonical hash、素材角色/哈希、原始 JSON 聚合结果重算一致。
- GPU 控制器：PASS；各卡新生成成功计数：{'0': 22, '1': 25, '2': 4, '3': 0, '4': 0, '5': 2, '6': 0, '7': 1}。每次占用前空闲核验，自动只补充空卡；若出现别人进程停止自己的进程，并记录重试。Qwen 仅单卡常驻，调用并发 12，最近 Qwen 状态 PASS。
- 新生成全部结束时间（自控制器起点）：7187.4s；整个控制器含评分的总历时：8862.5s。
- GPU 完成释放审计：PASS；P2 自有 GPU 进程与临时 vLLM 端口按最终 live 核验，不以他人进程的 GPU 用量为自己的占用。
  - 本实验 GPU 进程残留 0（两种检测）；服务端口 [{'port': 40231, 'listening': False, 'attempt': 1}]。

Qwen 累计请求 221 次，有效 216 次，首次响应审计拒绝 5 次。拒绝项按原 rubric/冻结参数原样重试，只纳入首次有效的完整响应，未手工修补或补分。

| 候选 | 轴 | 首次拒绝原因 | 最终 |
| --- | --- | --- | --- |
| a__h3__robotics_simulation_01_a__L2 | Style | Criterion keys do not match the frozen rubric | PASS |
| a__h3__physical_grounding_01__L3 | Structure | Evidence timestamp outside video beyond endpoint rounding | PASS |
| b_spatial__edenlive__spatial_d016 | Style | Evidence-first schema fields are missing or unexpected | PASS |
| b_temporal__h3__temporal_f16 | Quality | Evidence-first schema fields are missing or unexpected | PASS |
| b_temporal__edenlive__temporal_f16 | Structure | unfinished response 'length' | PASS |


主要交付，均位于本 H200 实验根目录下：

- `experiments/20261130-p2-e1-bandwidth/reports/p2_e1_summary.json`
- `experiments/20261130-p2-e1-bandwidth/reports/p2_e1_report.md`
- `experiments/20261130-p2-e1-bandwidth/reports/a_render_stats.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/a_quality_curves.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/a_mean_quality_curves.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/a_style_only_comparison.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/b_spatial_curve.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/b_temporal_curve.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/all_candidates.csv`
- `experiments/20261130-p2-e1-bandwidth/reports/artifact_audit.json`
- `experiments/20261130-p2-e1-bandwidth/reports/evaluation_audit.json`
- `experiments/20261130-p2-e1-bandwidth/reports/gpu_controller.json`
- `experiments/20261130-p2-e1-bandwidth/reports/render_visual_audit.json`
- `experiments/20261130-p2-e1-bandwidth/reports/render_refinement.json`
- `experiments/20261130-p2-e1-bandwidth/reports/objective_progress.json`
- `experiments/20261130-p2-e1-bandwidth/reports/objective_audit.json`
- `experiments/20261130-p2-e1-bandwidth/reports/synthetic_visual_qa.json`
- 完整运行后，质量/渲染成本/合成响应曲线图（PNG + PDF）：`reports/a_quality_curves.*`、`reports/a_render_tradeoff.*`、`reports/b_bandwidth_curves.*`。
- 曲线原始逐帧统计、proxy 和候选视觉产物：`artifacts/proxies/`、`artifacts/videos/`、`artifacts/render_qa/`。
- 原始 VLM 请求/回答、重放校验及像素连通域逐帧检测：`artifacts/evaluation/`、`artifacts/evaluation_audit/`、`artifacts/objective/`；复用 P1 证据指针见 `reports/reused.json`。
- 所有薄封装、降质注入器与冻结协议源：`scripts/`、`configs/`；运行记录：`logs/`。
