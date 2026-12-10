# P3 E0 — CVM / Coda-DaVinci 真机 Coding 成本拆账
**状态：PARTIAL；有效完整闭环 15/16**
冻结四题：vg_sample_0166, vg_sample_0082, phy_028, phy_131；四题×两方法×两 backbone。纯文生视频见同目录 P3 pass report。
CVM 发布程序合约与 Three.js 渲染；[Coda-DaVinci](https://github.com/FrankYang-17/Coda) 发布 Blender/递归 agent/独立验收工具。CVM 的 Copilot 调用替换为同样的显式文件/渲染工具循环；Coda 使用原 Team 与官方角色提示，停止在 proxy 交付（不调用自带外部最终生成器）。两边不改上游。Coda 预检 Blender 4.5.3 CUDA 实渲染成功；同一预热内核缓存复制到隔离工作空间。
闭源旗舰为本机全新隔离 Codex gpt-6.2-astra xhigh，每次只给本任务 transcript/图片，禁止原生执行网页等工具；渲染和文件由外层执行。Qwen 为本地相同 checkpoint。实际 token 账单口径不等同于文字 token 长度（系统开销、缓存、图像 token 均纳入）。
共同最终渲染器：H3 ref2va 20次更新、keep=5、seed42、960×544/124f/24FPS。通过无参考图实 GPU 预检，前5步仅 proxy，后15步无参考；不需要替代图片。
## 16 格 E0 逐项成本（token 取实际 API/CLI 回执）

| Case | 方法 | Backbone | Coding | Input | Cached | Output | Reasoning | 模型调用/主流程轮数 | 工具报错/调用 | Coding 秒 | 渲染工具秒 | H3 秒 | H3 Max MiB |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|
| vg_sample_0166 | cvm | qwen | PASS | 633738 | 0 | 75623 | 51748 | 23/23 | 4/35 | 4111.9 | 145.6 | 347.4 | 86519 |
| vg_sample_0166 | cvm | closed | PASS | 256931 | 52480 | 24452 | 6972 | 9/9 | 0/43 | 883.2 | 210.0 | 347.1 | 86519 |
| vg_sample_0166 | coda | qwen | PASS | 1810726 | 0 | 148079 | 97089 | 73/64 | 4/80 | 8157.4 | 641.9 | 344.9 | 86519 |
| vg_sample_0166 | coda | closed | PASS | 3561405 | 876544 | 55368 | 16079 | 82/63 | 5/157 | 3721.0 | 703.3 | 358.6 | 86519 |
| vg_sample_0082 | cvm | qwen | PASS | 227844 | 0 | 57504 | 44344 | 16/16 | 3/29 | 2988.0 | 69.8 | 350.4 | 86517 |
| vg_sample_0082 | cvm | closed | PASS | 228251 | 41984 | 17749 | 6081 | 9/9 | 0/32 | 709.9 | 153.5 | 374.6 | 86517 |
| vg_sample_0082 | coda | qwen | FAIL | 12465029 | 0 | 397960 | 209624 | 383/381 | 5/373 | 22227.7 | 2718.2 | — | — |
| vg_sample_0082 | coda | closed | PASS | 7015369 | 1776896 | 78580 | 28652 | 129/95 | 6/245 | 5450.8 | 1071.4 | 346.8 | 86517 |
| phy_028 | cvm | qwen | PASS | 495171 | 0 | 76447 | 55248 | 25/25 | 8/35 | 4004.1 | 91.1 | 368.5 | 87041 |
| phy_028 | cvm | closed | PASS | 240542 | 41984 | 16644 | 6524 | 10/10 | 0/28 | 702.2 | 143.3 | 375.0 | 87041 |
| phy_028 | coda | qwen | PASS | 3113072 | 0 | 125091 | 86385 | 100/66 | 0/180 | 6992.9 | 478.3 | 342.3 | 87041 |
| phy_028 | coda | closed | PASS | 3926194 | 1125504 | 41658 | 13642 | 91/57 | 5/143 | 2864.4 | 565.1 | 366.7 | 87041 |
| phy_131 | cvm | qwen | PASS | 433810 | 0 | 75884 | 50422 | 33/33 | 19/42 | 4100.1 | 106.2 | 342.6 | 87041 |
| phy_131 | cvm | closed | PASS | 219925 | 41984 | 16592 | 5817 | 9/9 | 0/35 | 773.0 | 207.9 | 376.6 | 87041 |
| phy_131 | coda | qwen | PASS | 3583900 | 0 | 227850 | 161103 | 132/116 | 7/150 | 12602.5 | 1301.1 | 329.4 | 87041 |
| phy_131 | coda | closed | PASS | 4231115 | 940032 | 46607 | 17977 | 90/62 | 1/137 | 3137.1 | 319.0 | 373.3 | 87041 |

## 同一评测协议最终视频结果

| Case | 方法 | Backbone | H3 / 评测 | VGIF Obj/Sub | Phy stages | Pure Score | E0 Score | Δ | Pass |
|---|---|---|---|---|---|---:|---:|---:|---|
| vg_sample_0166 | cvm | qwen | PASS/PASS | 0.667/0.750 | —/—/— | 0.622 | 0.708 | 0.086 | 未通过 |
| vg_sample_0166 | cvm | closed | PASS/PASS | 0.722/0.750 | —/—/— | 0.622 | 0.736 | 0.114 | 未通过 |
| vg_sample_0166 | coda | qwen | PASS/PASS | 0.722/0.700 | —/—/— | 0.622 | 0.711 | 0.089 | 未通过 |
| vg_sample_0166 | coda | closed | PASS/PASS | 0.889/0.800 | —/—/— | 0.622 | 0.844 | 0.222 | 未通过 |
| vg_sample_0082 | cvm | qwen | PASS/PASS | 0.444/0.800 | —/—/— | 0.900 | 0.622 | -0.278 | 未通过 |
| vg_sample_0082 | cvm | closed | PASS/PASS | 0.833/0.800 | —/—/— | 0.900 | 0.817 | -0.083 | 未通过 |
| vg_sample_0082 | coda | qwen | SKIP/NOT_RUN | —/— | —/—/— | 0.900 | — | — | — |
| vg_sample_0082 | coda | closed | PASS/PASS | 0.500/0.800 | —/—/— | 0.900 | 0.650 | -0.250 | 未通过 |
| phy_028 | cvm | qwen | PASS/PASS | —/— | 0/0/1 | 0.000 | 0.000 | 0.000 | 未通过 |
| phy_028 | cvm | closed | PASS/PASS | —/— | 0/0/3 | 0.000 | 0.333 | 0.333 | 未通过 |
| phy_028 | coda | qwen | PASS/PASS | —/— | 0/0/2 | 0.000 | 0.333 | 0.333 | 未通过 |
| phy_028 | coda | closed | PASS/PASS | —/— | 0/0/1 | 0.000 | 0.000 | 0.000 | 未通过 |
| phy_131 | cvm | qwen | PASS/PASS | —/— | 1/0/1 | 0.333 | 0.333 | 0.000 | 未通过 |
| phy_131 | cvm | closed | PASS/PASS | —/— | 2/0/1 | 0.333 | 0.333 | 0.000 | 未通过 |
| phy_131 | coda | qwen | PASS/PASS | —/— | 0/0/1 | 0.333 | 0.000 | -0.333 | 未通过 |
| phy_131 | coda | closed | PASS/PASS | —/— | 2/0/1 | 0.333 | 0.333 | 0.000 | 未通过 |

## 按组成本与成功率

| 方法+backbone | Coding成功 | H3成功 | 语义通过 | Mean input | Mean output | Mean reasoning | Mean coding s | Mean render s | Mean score | Mean Δ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cvm__qwen | 4/4 | 4/4 | 0/4 | 447640.8 | 71364.5 | 50440.5 | 3801.0 | 103.2 | 0.416 | -0.048 |
| cvm__closed | 4/4 | 4/4 | 0/4 | 236412.2 | 18859.2 | 6348.5 | 767.1 | 178.7 | 0.555 | 0.091 |
| coda__qwen | 3/4 | 3/4 | 0/4 | 5243181.8 | 224745 | 138550.2 | 12495.1 | 1284.9 | 0.348 | 0.030 |
| coda__closed | 4/4 | 4/4 | 0/4 | 4683520.8 | 55553.2 | 19087.5 | 3793.3 | 664.7 | 0.457 | -0.007 |

## Coda 团队与实际独立验收

| Case | Backbone | 委派 Coding 子任务 | 独立评审会话 | 拒绝版本 | 最后验收 |
|---|---|---:|---:|---:|---|
| vg_sample_0166 | qwen | 0 | 1 | 0 | 通过 |
| vg_sample_0166 | closed | 0 | 2 | 1 | 通过 |
| vg_sample_0082 | qwen | 0 | 0 | 0 | — |
| vg_sample_0082 | closed | 0 | 3 | 2 | 通过 |
| phy_028 | qwen | 0 | 1 | 0 | 通过 |
| phy_028 | closed | 0 | 3 | 1 | 通过 |
| phy_131 | qwen | 0 | 2 | 1 | 通过 |
| phy_131 | closed | 0 | 3 | 1 | 通过 |

## 证据与限制

- e0__cvm__qwen__vg_sample_0166: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__qwen__vg_sample_0166.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__qwen__vg_sample_0166/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__qwen__vg_sample_0166/candidate.mp4。
- e0__cvm__closed__vg_sample_0166: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__closed__vg_sample_0166.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__closed__vg_sample_0166/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__closed__vg_sample_0166/candidate.mp4。
- e0__coda__qwen__vg_sample_0166: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__qwen__vg_sample_0166.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__qwen__vg_sample_0166/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__qwen__vg_sample_0166/candidate.mp4。
- e0__coda__closed__vg_sample_0166: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__closed__vg_sample_0166.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__closed__vg_sample_0166/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__closed__vg_sample_0166/candidate.mp4。
- e0__cvm__qwen__vg_sample_0082: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__qwen__vg_sample_0082.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__qwen__vg_sample_0082/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__qwen__vg_sample_0082/candidate.mp4。
- e0__cvm__closed__vg_sample_0082: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__closed__vg_sample_0082.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__closed__vg_sample_0082/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__closed__vg_sample_0082/candidate.mp4。
- e0__coda__qwen__vg_sample_0082: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__qwen__vg_sample_0082.json; proxy —; final —。
  - coding_error: {'status': 'iteration_limit_reached'}
  - generation_error: Coding baseline unavailable, no proxy to render
- e0__coda__closed__vg_sample_0082: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__closed__vg_sample_0082.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__closed__vg_sample_0082/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__closed__vg_sample_0082/candidate.mp4。
- e0__cvm__qwen__phy_028: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__qwen__phy_028.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__qwen__phy_028/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__qwen__phy_028/candidate.mp4。
- e0__cvm__closed__phy_028: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__closed__phy_028.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__closed__phy_028/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__closed__phy_028/candidate.mp4。
- e0__coda__qwen__phy_028: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__qwen__phy_028.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__qwen__phy_028/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__qwen__phy_028/candidate.mp4。
- e0__coda__closed__phy_028: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__closed__phy_028.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__closed__phy_028/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__closed__phy_028/candidate.mp4。
- e0__cvm__qwen__phy_131: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__qwen__phy_131.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__qwen__phy_131/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__qwen__phy_131/candidate.mp4。
- e0__cvm__closed__phy_131: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__cvm__closed__phy_131.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__cvm__closed__phy_131/workspace/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__cvm__closed__phy_131/candidate.mp4。
- e0__coda__qwen__phy_131: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__qwen__phy_131.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__qwen__phy_131/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__qwen__phy_131/candidate.mp4。
- e0__coda__closed__phy_131: coding experiments/20261130-p3-baselines-e0/reports/coding/e0__coda__closed__phy_131.json; proxy experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__closed__phy_131/proxy.mp4; final experiments/20261130-p3-baselines-e0/artifacts/videos/e0__coda__closed__phy_131/candidate.mp4。

注：评分协议与 P3 pass report 一致；不是原始官方排行榜分数。成片分数不回流 Coding。耗时为实测并行作业，含工具等待；JSON 保留远机 renderer 秒、实际 token 覆盖、缓存、独立审查与错误明细。— 表示缺失/不可核实，不等于零。可选 EdenLive 扩展未纳入固定 E0 主对照。
GPU/进程清理：PASS

## 封盘：成对成本差与证据边界

同四题 Pure H3 描述性均分 0.464，严格通过 1/4；E0 最终有效 15/16，严格通过 0/15。与同题 Pure 比，得分提升/持平/下降 = 6/5/4。跨 VGIF/PhyGen 的归一化均分仅为描述性汇总，不是统一官方指标；不能将 4 题结果外推为总体排名。

| Backbone | 完整配对题数 | Coda/CVM input | Coda/CVM output | Coda/CVM coding wall | Coda/CVM 远机渲染秒 | Coda−CVM Score |
|---|---:|---:|---:|---:|---:|---:|
| qwen | 3 | 5.44× | 2.20× | 2.27× | 6.70× | 0.001 |
| closed | 4 | 19.81× | 2.95× | 4.95× | 4.99× | -0.098 |

未成功的格子不进入配对均值；模型请求失败次数与已知 token 消耗仍全部计入成本。每个字段的配对分母保存在 JSON。

| 组 | 模型成功返回 usage/请求 | 模型错误 | 工具错误 | Mean cached input | Mean 真实远机 renderer 秒 | Mean H3 秒 | Mean H3 峰值 MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| cvm__qwen | 83/97 | 21/97 | 34/141 | 0.0 | 102.6 | 352.2 | 86779.5 |
| cvm__closed | 37/37 | 0/37 | 0/138 | 44608.0 | 141.6 | 368.3 | 86779.5 |
| coda__qwen | 651/688 | 48/688 | 16/783 | 0.0 | 1170.9 | 338.9 | 86867.0 |
| coda__closed | 392/392 | 0/392 | 17/682 | 1179744.0 | 706.5 | 361.4 | 86779.5 |

- 隔离与闭源计量：429 次独立 Codex 调用、429 个唯一线程、0 次意外原生工具事件，真实 session context 为 gpt-6.2-astra；非全程同一个持续 Codex 会话。每次重复输入及图片均计费，不能直接把 token 差解释成模型固有推理效率。
- Coda 实际发生 0 次委派 Coding 子任务，15 个独立审核会话，6 个被拒版本。启用了官方递归 Team 能力，但未发生的子任务不冒充多 Agent 编码工作；内部验收也不同于最终 benchmark 评分。
- Coda 传输适配：原始通用上下文估计触发预算错误后，在同一官方任务历史上恢复，保留原任务、角色与验收标准；独立评审附上实际 ffprobe、来源清单和逐帧顺序字节核验，未提供 benchmark 问题/答案。记录见 configs/coda_transport_amendments.json；补测前后不抹掉失败调用。
- Qwen Coding：初期 xhigh/低温引发长度截断，后改成 medium 和模型发布建议采样，工具请求使用 JSON 约束；同一请求持续截断时才降低 effort。逐请求 policy 阶段见 token_audit。评测只对实际反复长度截断的未成功请求调整输出预算/effort；所有已成功评分保持不变。故这是实际端到端工程代价，不是固定单一采样参数的严控延迟实验。
- token 采用实际回执；input 包含 cached input，output 包含 reasoning。Qwen 无直接 reasoning 字段的请求用实际输出 token ID 及思考分隔符核算；没有返回 usage 的 HTTP/上下文拒绝不虚构成本，报告已知和、覆盖次数和缺失。闭源的四个 CVM 收据曾被后到的重复启动守卫覆盖（未实际再运行）；原模型/渲染日志和 proxy 哈希已找回，coding wall 改用原首次模型调用至原 proxy 发布的实测区间，非遗失的原 runner 精确尾部耗时。
- Coding 墙钟时间含等待、上下文整理、工具及恢复，与逐模型请求时间、真实 Blender/Three.js 渲染秒分别记账。共享 GPU 同时运行和不同请求历史会影响 wall；不可将比值直接当作硬件 intrinsic 加速比。
- VGIF/PhyGen 使用原数据问题、依赖和计分协议，但评分模型替换为本地 Qwen；严格一次通过规则为生成前冻结的研究操作门槛，而非官方公布的统一二值门槛。P3 完成后的建议仅为 P4 设计依据，未执行 P4。

## 终止失败格（未冒充零分视频）

- e0__coda__qwen__vg_sample_0082：{'status': 'iteration_limit_reached'}；累计 Coding 22227.7s，已知 input 12465029、output 397960、reasoning 209624；usage 回执 355/383。
  - 首次技术失败后保留历史恢复；发布版每次激活上限300轮，本次根 Agent 实际300轮，审计编号23–322（日志序号在恢复后累加）。累计 Team model_requests=381，包含其他请求计量，非本次300轮的计数。
  - 实际完成过124帧/24 FPS的候选：experiments/20261130-p3-baselines-e0/artifacts/coding/e0__coda__qwen__vg_sample_0082/episode/scene/renders/f7977e13ceb64fb9b65a8e6fe495fcfb/frames。模型自检指出苹果悬空、色调过曝；后续继续修改，未完成合格 MP4 及独立验收。最终原生超限关闭，因此没有 H3 成片、没有 benchmark 分数，保留原始帧而不将被拒草稿补算为正式成功。

失败格完整审计见 reports/p3_terminal_failures.json。组成本均值涵盖所有4次计划尝试（包括失败的实际成本）；分数均值仅基于有有效分数的格子。Coda 的交互轮数原字段是 Team model_requests，不等于单个根 Agent 的迭代上限。

## 对后续 P4 的成本判定

建议实验上加入一次生成 → 验收定位 → 按需纠偏的外层；10% 严格纯直出通过率说明不能把一次生成视为可交付。E0 也不能证明直接走完整 Coding 路径就能保证通过。应对比目标定位后的低成本纠偏与全面重建，而不是盲目反复完整重跑。
但不应据此宣称纯视频优先一定提速。若失败后仍支付完整 Coding+H3 代价 C，忽略额外验收成本时，纯直出优先相对始终走 Coding 的乐观盈亏条件为 p_pass × C > T_pure。当前 T_pure=265.3s，p_pass=10.0%，对应 C > 2652.9s（44.2 min）。这仅为串行期望成本下界；真实 P4 还要纳入验收、排队、纠偏开销、通过率变化与小样本不确定性。
P4 尚未执行；本阶段仅提供可复核的路由依据。

