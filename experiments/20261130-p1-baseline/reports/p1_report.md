# P1 — 最小端到端基线验证

- 远端工作目录：experiments/20261130-p1-baseline
- 更新时间（UTC）：2026-11-30T15:13:53.880513+00:00
- 状态：**PASS**；22/22 数据齐全，2/2 重渲染，4/4 H3，2/2 EdenLive，24/24 评分轴通过 schema。
- 固定案例：sports_car = product_cinematography_01（跑车静止，镜头强运动）；chair_placement = scene_world_editing_01_a（椅子靠窗，家具保持静止）。

## 1. CodeVideoBench 全量源码统计

22-case 完备性：22/22。总源码文件（含 HTML/JS）70；平均 692.55 行 / 32067.00 字符 / 8017.18 chars/4 估算 token / 12721.86 Qwen tokenizer 实际源码 token。
计数为案例私有 HTML/JS/MJS 等源码，含原始审计 instrumentation、注释与空白，排除共享 three.js/rapier/scene-host 库；逐文件 tokenizer，不含 chat模板。排序按 Qwen 真实源码 token；变体并列不代表复杂度有差异。

| 分组 | Case | 文件 | 行 | 字符 | chars/4 | Qwen token |
|---|---|---:|---:|---:|---:|---:|
| Top5 | scene_world_editing_01_b | 9 | 883 | 47169 | 11793 | 17535 |
| Top5 | scene_world_editing_01_a | 9 | 883 | 47169 | 11793 | 17535 |
| Top5 | robotics_simulation_02_b | 3 | 698 | 42261 | 10566 | 17312 |
| Top5 | robotics_simulation_02_a | 3 | 698 | 42261 | 10566 | 17312 |
| Top5 | robotics_simulation_01_b | 3 | 754 | 41125 | 10282 | 17260 |
| Bottom5 | physical_grounding_02 | 2 | 560 | 17194 | 4299 | 7219 |
| Bottom5 | product_cinematography_02 | 2 | 553 | 18552 | 4638 | 7229 |
| Bottom5 | architectural_cinematics_01 | 2 | 563 | 17210 | 4303 | 7379 |
| Bottom5 | architectural_cinematics_02 | 2 | 407 | 17286 | 4322 | 7564 |
| Bottom5 | product_cinematography_01 | 2 | 662 | 20924 | 5231 | 8487 |

## 2. 官方源码无头重渲染

使用官方 inference.render（Chromium/SwiftShader, CPU软件渲染），只复制原始 program bytes 到隔离场景，shared→vendor 路径适配。CVM 固定 960×544、124 帧、24 FPS；不要求 pixel-identical。

| Case | 官方视频尺寸/帧/FPS | 重渲染尺寸/帧/FPS | 渲染秒 | check_video | 输出 |
|---|---|---|---:|---|---|
| product_cinematography_01 | 960×540 / 124 / 24 | 960×544 / 124 / 24 | 66.63 | PASS | experiments/20261130-p1-baseline/artifacts/scenes/product_cinematography_01/case/reconstruction.mp4 |
| scene_world_editing_01_a | 960×544 / 124 / 24 | 960×544 / 124 / 24 | 200.29 | PASS | experiments/20261130-p1-baseline/artifacts/scenes/scene_world_editing_01_a/case/reconstruction.mp4 |

## 3. H3 / EdenLive 生成基线

H3：官方 cvm.video.generate，20 次去噪更新，seed=42，keep=0/5；两组均读取相同输入。keep=0 不使用 proxy condition 进行去噪，但官方实现仍执行 proxy/full condition 预处理。reference 在 H3 用作 style condition。
跑车官方 proxy 的 960×540 不符合 CVM check_video：上下各 padding 2 像素（lossless H.264，帧/帧率不变），仅 H3 使用该副本；官方评测和 EdenLive 使用原始 proxy。
EdenLive：官方 wan22_5b_720p_few_step.yaml，4-step 每 chunk、chunk_causal；保留官方完整长度与尺寸，seed 由默认值改为 42。原始 proxy→recording.mp4，原参考图→cover.png（EdenLive 实际首帧条件而非仅风格），原 prompt→staticPrompt，无动态事件。原生数据路径 center crop+bilinear→1280×704、24FPS、1+4k 对齐、每4帧一 proxy latent RGB 输入。
耗时为模型调用墙钟，含初始化、实际 lazy transfer、生成与编码；H3 总推理为完整调用减实测 H3.close 清理时长，完整调用亦列出；EdenLive 用完整 offline 调用。VRAM 为 nvidia-smi 轮询采样的物理卡峰值与同时总和（GiB，采样间隔见 JSON），非瞬时严格上界；worker receipts 同时保存 PyTorch allocated/reserved 峰值。

| Case | 方法 | 状态 | GPU | 加载(s) | 到视频(s) | 完整调用(s) | 进程(s) | Peak单卡 GiB / 同时总 GiB | 输出尺寸/帧/FPS | 视频绝对路径 |
|---|---|---|---|---:|---:|---:|---:|---|---|---|
| product_cinematography_01 | H3 keep=0 | PASS | 2 (1,2) | 2.55 | 384.95 | 482.96 | 494.73 | 83.44 / 159.39 | 960×544 / 124 / 24 | experiments/20261130-p1-baseline/artifacts/h3/product_cinematography_01/keep0.mp4 |
| product_cinematography_01 | H3 keep=5 | PASS | 2 (1,2) | 2.86 | 336.53 | 425.03 | 444.94 | 89.86 / 165.82 | 960×544 / 124 / 24 | experiments/20261130-p1-baseline/artifacts/h3/product_cinematography_01/keep5.mp4 |
| scene_world_editing_01_a | H3 keep=0 | PASS | 2 (1,2) | 2.10 | 286.27 | 382.56 | 401.32 | 83.41 / 159.32 | 960×544 / 124 / 24 | experiments/20261130-p1-baseline/artifacts/h3/scene_world_editing_01_a/keep0.mp4 |
| scene_world_editing_01_a | H3 keep=5 | PASS | 2 (0,1) | 2.69 | 353.23 | 438.26 | 454.20 | 89.83 / 165.74 | 960×544 / 124 / 24 | experiments/20261130-p1-baseline/artifacts/h3/scene_world_editing_01_a/keep5.mp4 |
| product_cinematography_01 | EdenLive 5B 4-step | PASS | 1 (0) | 27.02 | 59.52 | 59.52 | 70.97 | 44.41 / 44.41 | 1280×704 / 121 / 24 | experiments/20261130-p1-baseline/artifacts/edenlive/product_cinematography_01/save/inference/base/product_cinematography_01.mp4 |
| scene_world_editing_01_a | EdenLive 5B 4-step | PASS | 1 (0) | 21.30 | 55.97 | 55.97 | 69.35 | 44.41 / 44.41 | 1280×704 / 121 / 24 | experiments/20261130-p1-baseline/artifacts/edenlive/scene_world_editing_01_a/save/inference/base/scene_world_editing_01_a.mp4 |

### 输入适配与未成功尝试

- h3__product_cinematography_01__keep0 attempt 1 FAIL：Traceback (most recent call last):   File "experiments/20261130-p1-baseline/scripts/h3_worker.py", line 17, in <module>     for i in range(torch.cuda.device_count()): torch.cuda.reset_peak_memory_stats(i)   File "/path/to/BAM4D_WORKSPACE/envs/cvm/lib/python3.10/site-packages/torch/cuda/memory.py", line 374, in reset_peak_memory_stats     return torch._C._cuda_resetPeakMemoryStats(device) RuntimeError: Invalid device argument （日志 experiments/20261130-p1-baseline/logs/h3__product_cinematography_01__keep0.attempt1.log）
- product_cinematography_01 实测 Eden 输入：source/crop/output={'source_size': [960, 540], 'crop_box': [0, 6, 960, 534], 'output_size': [1280, 704], 'resize_filter': 'bilinear'}，121 native frames，24.0 FPS，proxy RGB timeline 31 frame。实际 engine.generate 23.60s；初始加载耗时采用日志中第一次同步 load callback（后续 idempotent 调用不作为初始加载）。
- scene_world_editing_01_a 实测 Eden 输入：source/crop/output={'source_size': [960, 544], 'crop_box': [0, 8, 960, 536], 'output_size': [1280, 704], 'resize_filter': 'bilinear'}，121 native frames，24.0 FPS，proxy RGB timeline 31 frame。实际 engine.generate 23.25s；初始加载耗时采用日志中第一次同步 load callback（后续 idempotent 调用不作为初始加载）。

## 4. 本地 Qwen3.8-27B 评测

官方 dry-run：product_cinematography_01: PASS, scene_world_editing_01_a: PASS。本地 vLLM 直接复用官方 payload 构造与官方 rubric.validate；保留 Structure 3对 still / Style 5 still / Quality 17 uniformly sampled native-frame stills + temporal pairs；全 MP4 交给本地 Qwen3VL loader 以 nominal 2fps 预采样（约 5s 视频 10 帧，含首尾），HF processor 不再二次采样，仅做尺寸变换；非逐帧观看。Style 仅用官方仍帧包。路由、API cost 由本地服务替代；xhigh reasoning effort 与其余官方请求设置保留。
额外 prompt_anchored_structure 的 3 个子项 composition/camera_motion/prompt_alignment 与 Structure 权重/严重性封顶一致，仅给候选视频（和由候选提取的 timestamped still）及原 prompt；不给 source proxy / reference。Overall = 官方三轴最终分算术平均，不包含额外指标。
| Case | 方法 | Structure(official) | Structure(prompt_anchored) | Style | Quality | Overall | Review |
|---|---|---:|---:|---:|---:|---:|---|
| product_cinematography_01 | H3 keep=0 | 63.33 | 91.33 | 83.00 | 88.50 | 78.28 | — |
| product_cinematography_01 | H3 keep=5 | 85.33 | 84.67 | 85.00 | 68.00 | 79.44 | — |
| scene_world_editing_01_a | H3 keep=0 | 77.67 | 91.67 | 80.20 | 85.00 | 80.96 | review: prompt_anchored_structure |
| scene_world_editing_01_a | H3 keep=5 | 86.67 | 91.00 | 82.00 | 92.00 | 86.89 | review: Quality |
| product_cinematography_01 | EdenLive 5B 4-step | 66.33 | 74.67 | 85.00 | 87.50 | 79.61 | review: prompt_anchored_structure |
| scene_world_editing_01_a | EdenLive 5B 4-step | 51.00 | 39.00 | 60.80 | 39.00 | 50.27 | — |

### H3 keep5 − keep0 同案例差值（仅 P1 单 seed）

- product_cinematography_01：{'Structure': 22.0, 'prompt_anchored_structure': -6.66, 'Style': 2, 'Quality': -20.5, 'overall': 1.16}。
- scene_world_editing_01_a：{'Structure': 9.0, 'prompt_anchored_structure': -0.67, 'Style': 1.8, 'Quality': 7.0, 'overall': 5.93}。

### 评分证据与进程回收

- h3__scene_world_editing_01_a__keep0/prompt_anchored_structure：needs_review（confidence=medium；['evidence 0: non-verbatim prompt quote; retained', 'evidence 5: non-verbatim prompt quote; retained']）。保留原始分数，需人工复核。
- h3__scene_world_editing_01_a__keep5/Quality：needs_review（confidence=medium；['motion_continuity: unresolved evidence indices; retained without guessing', 'artifact_freedom: unresolved evidence indices; retained without guessing']）。保留原始分数，需人工复核。
- edenlive__product_cinematography_01/prompt_anchored_structure：needs_review（confidence=medium；['evidence 1: non-verbatim prompt quote; retained']）。保留原始分数，需人工复核。
- vLLM attempt 1 已记录兼容性问题：zmq.error.ZMQError: IPC path longer than 107 characters (sockaddr_un.sun_path)；适配：VLLM_RPC_BASE_PATH=artifacts/tmp (relative to isolated P1 working directory, bind validated)。
- vLLM attempt 2 已记录兼容性问题：Python multiprocessing spawn: attempted to start new process before bootstrapping finished; installed vllm console wrapper lacks __main__ guard；适配：P1 scripts/vllm_cli.py calls the same vLLM CLI main behind __main__ guard。
- vLLM attempt 3 已记录兼容性问题：FlashInfer GDN prefill warmup JIT: CUDA compiler and CUDA toolkit headers are incompatible; repeated actual nvcc compile failure；适配：Stopped only own attempt before scoring; use vLLM supported --gdn-prefill-backend triton (as recommended in server log)。
- vLLM attempt 4 已记录兼容性问题：FlashInfer top-k/top-p sampler JIT failed during dummy sampling: Ninja sampling build failed with CUDA compiler/header incompatibility；适配：VLLM_USE_FLASHINFER_SAMPLER=0 selects built-in native sampler; retains requested top_k/top_p/temperature/seed。
- vLLM attempt 5 已记录兼容性问题：Qwen3VLProcessor HTTP 400 IndexError: index 14 is out of bounds for axis 0 with size 10; Qwen3VL video loader already samples the MP4 at 2fps, then HF processor was instructed to sample again.；适配：Keep full original MP4 payload; disable secondary HF do_sample_frames, preserve loader Qwen3VL samples and original metadata timestamps. Validate from own vLLM API.。
- 本地服务控制器原始状态：PARTIAL（PARTIAL 可表示初始请求失败、后续修复分数另存；最终以全部轴实际验证为准）；P1 活跃 GPU 进程：0；监听端口审计：[{'attempt': 1, 'port': 55147, 'listening_at_audit': False}, {'attempt': 2, 'port': 34513, 'listening_at_audit': False}, {'attempt': 3, 'port': 44803, 'listening_at_audit': False}, {'attempt': 4, 'port': 44801, 'listening_at_audit': False}, {'attempt': 5, 'port': 57505, 'listening_at_audit': False}]。

## 5. 工程发现与 P2 建议

- 先冻结代理输入规格与时序。跑车原始 540p 高度需 H3 padding，室内原始 544p 无需。P2 的降质变量应基于固定生成条件副本，不改正式源或评测参考。
- H3 keep=0 和 keep=5 的总耗时并非 proxy preprocessing 开/关比较；lazy CPU-offload、首次搬权重及清理时间显著变化，不能据单次冷/暖 wall time 归因。P2 应冻结相同 seed、reference/prompt、GPU 拓扑与源相机轨迹；逐级改变有效空间分辨率/时间采样/编码预算，分别记录传输字节、实际 latent/token 数、控制持续步数、分阶段时间和 GPU 峰值。H3 官方输入最终固定为 960×544/124/24，降采样后再回填只降低信息内容/传输表示，不自动减少实际模型 token；Eden 在 24FPS 视频中每4帧取一条件帧，24→12FPS 等退化是否改变实际 6FPS 条件须检查。
- EdenLive 的 4-step 是每 chunk 的采样，输入原生形状/帧数及 reference 语义与 H3 不同。跨模型时间/显存仅工程 baseline，不作等工作量 speedup。
- 官方 Structure 使用同一 proxy，有潜在评测循环偏置；prompt-anchored 无 proxy/图像，但仍是同一 VLM judge，不是独立人类 ground truth，且原 prompt 中对 supplied video 的指代不可验证。对 P2 保持评分协议和原始 eval proxy 固定；必要时独立人工评议。
- 两个案例、单个 seed 的分数只用于流水线验证/挑选探针；不要推断总体显著性。P2 多 case/seed 配对，评测时始终给 official Structure 未降质的冻结 canonical proxy；报告 prompt-only 和官方 Structure 各自随实际带宽的变化，以及 Style/Quality 代价，保留失败。
- 源仓库状态：CodeVideoModel: clean @ 404e03d67c29, EdenLive: clean @ 2ea01626e6ea, MiniMax-H3: clean @ 199b7d0e1fd9。源/原始输入 hash mismatches：{'source_hash_mismatches': [], 'selected_original_input_hash_mismatches': []}。
- 独立产物复核见 reports/artifact_audit.json：全部正式视频和 Eden 保存的条件视频重新解码/检查，源文件副本 SHA256 核验；跑车 padding 后裁回原尺寸的 per-frame YUV420P hash 与原 proxy 124/124 完全一致。
- 额外目视 sanity check（非人工评分）：artifacts/previews/ 两张 5-frame 统一进度拼图。EdenLive 室内后续样本可见额外椅子和家具几何变化，与 Qwen count/persistence 缺陷方向一致；H3 keep=5 采样布局/结束视点更贴近 canonical proxy。仅凭稀疏 still 不判定全程运动或因果。
- 评测独立复核：reports/evaluation_audit.json 重构本地 payload 哈希、核对媒体角色、验证 raw HTTP 200/finish_reason=stop 并重算 rubric；仅确证的评分纳入。
- 完整证据：reports/p1_summary.json，reports/cvb_code_stats.json，reports/runs/，artifacts/evaluation/ 每轴 request（媒体哈希）、原始 response、judgment，logs/ 每次 GPU 采样。
