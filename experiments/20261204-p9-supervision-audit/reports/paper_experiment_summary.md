# P7.5–P9 实验总结（固定 Pilot，论文表格源）

## A. 主实验：Medium 12 / Hard 8
| 数据集 | 方法 | 交付 | 原客观有效均值 (n) | 全题交付均值¹ | 严格通过 | 独立框敏感性² | 校准均值 (n) | 盲评 VLM (n) | 外观 (n) | 自然度 /4 (n) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Medium | Pure H3 | 12/12 | 0.291 (12) | 0.291 | 3/12 | 2/12 | 0.348 (10) | 0.750 (12) | 0.969 (4) | 4.00 (4) |
| Medium | BAM v2 / Qwen | 8/12 | 0.633 (8) | 0.422 | 6/12 | 6/12 | 0.712 (8) | 0.797 (8) | — | — |
| Medium | BAM v2 / 旗舰 | 12/12 | 0.741 (12) | 0.741 | 9/12 | 9/12 | 0.796 (11) | 0.875 (12) | — | — |
| Medium | BAM v3.1 B4 / Qwen | 12/12 | 0.536 (12) | 0.536 | 6/12 | 6/12 | 0.572 (11) | 0.688 (12) | 0.297 (4) | 1.00 (4) |
| Medium | BAM v3.2 + mosaic | 12/12 | 0.561 (12) | 0.561 | 7/12 | 6/12 | 0.659 (10) | 0.719 (12) | 0.682 (12) | 2.58 (12) |
| Medium | Route-only v3.2 | 12/12 | 0.559 (12) | 0.559 | 7/12 | 6/12 | 0.656 (10) | 0.771 (12) | 0.694 (9) | 2.56 (9) |
| Medium | CVM-Qwen + mosaic | 11/12 | 0.698 (11) | 0.640 | 8/12 | 8/12 | 0.720 (10) | 0.773 (11) | 0.466 (11) | 1.73 (11) |
| Hard | Pure H3 | 8/8 | 0.512 (8) | 0.512 | 0/8 | — | — | 0.512 (8) | 0.812 (4) | 3.00 (4) |
| Hard | BAM v2 / Qwen | 7/8 | 0.562 (7) | 0.492 | 0/8 | — | — | 0.562 (7) | — | — |
| Hard | BAM v2 / 旗舰 | 8/8 | 0.544 (8) | 0.544 | 0/8 | — | — | 0.544 (8) | — | — |
| Hard | BAM v3.1 B4 / Qwen | 8/8 | 0.367 (8) | 0.367 | 0/8 | — | — | 0.367 (8) | 0.641 (4) | 2.50 (4) |
| Hard | BAM v3.2 + mosaic | 8/8 | 0.423 (8) | 0.423 | 0/8 | — | — | 0.423 (8) | 0.789 (8) | 3.12 (8) |
| Hard | Route-only v3.2 | 8/8 | 0.423 (8) | 0.423 | 0/8 | — | — | 0.423 (8) | 0.820 (8) | 3.25 (8) |

¹ 原客观有效均值只对实际成片计；全题交付均值把无成片计 0。Hard 使用冻结 VGIF/PhyGen 评测，不能将其与 Medium 检测指标当成同一种度量。校准的 NA 是追踪弃权，旧臂没有的外观评测保持 NA。² 独立框敏感性仅对 4 道空间题检查跨标签候选框 IoU<0.5、其余沿用原严格标准；不是替换原评测。Route-only 是固定 Gate 输出的反事实路由，不是新增生成，也不是独立门控验证。
同参考的 CVM-Qwen 交付 11/12，原客观有效均分 0.698，计未交付 0 后为 0.640；BAM v3.2 为 12/12、0.561。共同 11 对的 BAM 外观 0.653、CVM 0.466，VLM 0.693/0.773（BAM/CVM），体现约束保真、画质与 Coding 成本的真实取舍。Hard 是 8 题、所有所列方法严格通过 0/8；不能将 Medium 改善外推为复杂物理因果的全面胜出。

### A.1 分任务类别（交付均值；原严格通过数/4）
| 方法 | 空间 4题 | 运动 4题 | 数量 4题 | VGIF 4题 | PhyGen 4题 |
|---|---:|---:|---:|---:|---:|
| Pure H3 | 0.630；3/4 | 0.000；0/4 | 0.242；0/4 | 0.691；0/4 | 0.333；0/4 |
| BAM v2 / Qwen | 0.500；2/4 | 0.032；1/4 | 0.734；3/4 | 0.568；0/4 | 0.417；0/4 |
| BAM v2 / 旗舰 | 0.999；4/4 | 0.349；2/4 | 0.875；3/4 | 0.589；0/4 | 0.500；0/4 |
| BAM v3.1 B4 / Qwen | 0.954；4/4 | 0.178；1/4 | 0.477；1/4 | 0.485；0/4 | 0.250；0/4 |
| BAM v3.2 + mosaic | 0.836；4/4 | 0.175；1/4 | 0.672；2/4 | 0.597；0/4 | 0.250；0/4 |
| Route-only v3.2 | 0.830；4/4 | 0.175；1/4 | 0.672；2/4 | 0.597；0/4 | 0.250；0/4 |
| CVM-Qwen + mosaic | 0.995；4/4 | 0.572；3/4 | 0.352；1/4 | — | — |
每列 4 题，未交付计 0；原严格通过为冻结评测。独立框敏感性见主表。

## B. 风格参考消融（P7.5，固定 8 对）
| 方法 | Medium 4 题原客观 | Medium 严格 | Hard 4 题 | 外观（8 对） | 自然度 /4 |
|---|---:|---:|---:|---:|---:|
| Pure H3 | 0.183 | 0/4 | 0.535 | 0.891 | 3.50 |
| BAM v3.1 B4 / Qwen | 0.503 | 1/4 | 0.429 | 0.469 | 1.75 |
| v3.1 + mosaic | 0.628 | 2/4 | 0.533 | 0.695 | 2.50 |
| 完整原帧参考 | 0.333 | 1/4 | 0.517 | 0.852 | 3.25 |
完整原帧使外观 +0.156，但 Medium 原客观 −0.295，严格 2/4→1/4；选择 mosaic。P7.5 这 8 题是开发配对，包含在 P8 的 20 题中，不是独立于选择的泛化测试。

## C. RGB 视图消融（P8，相同参考 8 对）
| 组别 | 指标 | 配对 n | v3.1+mosaic | v3.2+mosaic | Δ |
|---|---|---:|---:|---:|---:|
| Medium | original_score | 4 | 0.628 | 0.667 | 0.040 |
| Medium | calibrated_score | 3 | 0.833 | 0.844 | 0.010 |
| Medium | vlm_score | 4 | 0.984 | 0.859 | -0.125 |
| Medium | style_score | 4 | 0.562 | 0.703 | 0.141 |
| Medium | naturalness | 4 | 2.000 | 2.500 | 0.500 |
| Hard | original_score | 4 | 0.533 | 0.527 | -0.006 |
| Hard | calibrated_score | 0 | — | — | — |
| Hard | vlm_score | 4 | 0.533 | 0.527 | -0.006 |
| Hard | style_score | 4 | 0.828 | 0.844 | 0.016 |
| Hard | naturalness | 4 | 3.000 | 3.250 | 0.250 |
| All | original_score | 8 | 0.581 | 0.597 | 0.017 |
| All | calibrated_score | 3 | 0.833 | 0.844 | 0.010 |
| All | vlm_score | 8 | 0.759 | 0.693 | -0.066 |
| All | style_score | 8 | 0.695 | 0.773 | 0.078 |
| All | naturalness | 8 | 2.500 | 2.875 | 0.375 |
20 题 v3.2 均复用原 IR，124 帧 × 20 的位姿、相机与 Color-ID raster 校验完全一致。只有 8 个旧 mosaic 配对严格隔离了 RGB 变量。Medium 任务均分 +0.040、Hard −0.006；8对外观 +0.078、自然度 +0.375，但冻结 VLM 均值 −0.066（Hard 沿用自身协议分）。All 任务分是各题冻结协议分的描述性算术均值，不是统一的跨数据集指标。其余题相比无图参考 v3.1 同时改变 RGB 与 image reference，不能将所有差异归因于 RGB；同 seed 单次变化也不是种子方差的估计。

## D. 效率（P9 审计修订）
| 口径 | n | CVM 均值 | BAM 均值 | CVM/BAM |
|---|---:|---:|---:|---:|
| Coding token（共同出片） | 11 | 487946.0 | 27586.4 | 17.69× |
| Coding token（全部尝试） | 12 | 489130.8 | 27986.5 | 17.48× |
| Coding+proxy（CVM 活跃 / BAM 逻辑，秒） | 11 | 1553.1 | 454.3 | 3.42× |
| Coding+proxy（全部尝试，同上） | 12 | 1799.2 | 464.0 | 3.88× |
| 有回执的组件服务和（秒） | 11 | 1845.6 | 856.5 | 2.15× |
| 活跃服务和（秒） | 11 | 1946.7 | 857.0 | 2.27× |
| CVM 含重新排队间隔的服务和（秒） | 11 | 2505.1 | 857.0 | 2.92× |
这里比较的是实际模型请求 usage（input+output，reasoning 已计入 output，cached 已计入 input）以及已记录组件服务的对照；共同交付和全尝试 token 都列出。CVM 所用 Coding 合同和 Qwen 底座、H3 与 mosaic 方案明确，失败开销不丢弃。活跃时间含共享机等待，不能声称纯硬件端到端 speedup。

### D.1 Route-only 成本（冻结 Gate 反事实）
| 子集 | 早停 | Full Coding token | Route Coding token | Token 节约 | Full 服务和 s | Route 服务和 s | 服务和节约 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Medium | 3/12 | 335,838 | 249,370 | 25.7% | 10395.2 | 8094.7 | 22.1% |
| Hard | 2/8 | 493,003 | 440,103 | 10.7% | 13424.4 | 12263.8 | 8.6% |
| All | 5/20 | 828,841 | 689,473 | 16.8% | 23819.6 | 20358.5 | 14.5% |
同一20题中复用 Pure 早停5题；其余15题复用 v3.2。Full 的纯视频为生成风格源的必要成本，Route-only 另计原 Gate 的评估开销。省 token / 省服务和是离线账单，不是独立部署的时延实测。Medium gate 复用了任务检测；独立框审计还发现该题的一次误接受，不能把路由当成可靠最终验收器。

## E. 已有结果支撑的结论
| 可写入实验章节 | 证据 | 不应声称 |
|---|---|---|
| 结构/外观参考之间存在竞争 | P7.5 同题配对；完整原帧外观更高但空间/计数退步 | 所有参考图都必然泄露布局或独立泛化已证实 |
| 中性 RGB 代理可以缓和卡纸/平色外观污染 | P8 同参考 8 对；几何轨迹未变；外观有提升 | 纯 RGB 变化普遍提高语义正确率 |
| 紧凑 IR 显著降低实际 Coding token | P9 Qwen 同题 11 共同出片与全 12 尝试，17.69×/17.48× 已知 token 比 | 更低成本一定带来更高任务分、真实墙钟普遍 17× |
| 限制仍然存在于语义建模、相机运动和 H3 的后期控制 | 四题源 IR、像素、检测日志、逐帧图 | 凡几何/带宽通过即保证真实语义或物理正确 |
| 直出路由有条件节省成本 | P8 固定 Gate 的 Route-only 反事实 | 该 Gate 已是独立可靠的最终验收器 |

## F. 建议的最小新增实验（当前不运行）
优先 3 条 H3：① CVM 失败的 tc_count_0109，保留原轮次账单和不受信草稿，在独立补测目录做预算感知的完成流程，若受信代理完成只新生成 1 条；② tc_spatial_0032 补齐 old RGB+mosaic、new RGB+no ref 两个交叉臂（2 条），冻结原 IR、原提示词、seed、keep 和评测。先隔离色彩/参考变量和修复基线的工程缺口。
再视结果补 2 条机制探针：③ tc_motion_0113 只用通用的独立转动部件约束和屏幕方向保持相机，不改变任务，先 CPU 验证净屏幕左移与局部轮转再出 1 条；④ tc_count_0170 对关键语义实体禁用静默默认盒回退、要求声明有效几何或触发通用局部修补，CPU 验证实体/语义角色后出 1 条。不得按题名硬编码宏，不重跑已有对照。
tc_count_0109 的现有逐帧审计已经解释主要掉分，不立即重跑。若需论证 RGB 处理对计数的稳定性，再用另外两个预先固定的 seed 对旧/新 RGB+mosaic 做 4 条配对生成（独立于上述 5 条）。只用一个 seed 不足以估计采样方差。完整 20 题重跑应等关键机制通过再决定。

## G. 可直接改入英文实验章节的简短表述
On the fixed 12-example compositional subset, BAM-4D v3.2 delivers all examples and attains an objective score of 0.561. CVM-Qwen under the matched H3 and mosaic-reference configuration delivers 11 examples, with a valid-output mean of 0.698 and a delivery-adjusted mean of 0.640. Across the 11 common outputs, CVM-Qwen consumes 17.69 times as many recorded coding tokens as BAM-4D, while attaining higher objective scores. BAM-4D achieves higher appearance scores on the common outputs (0.653 vs. 0.466). In the eight paired RGB-view ablations with identical style references, the appearance mean increases from 0.695 to 0.773. The four Medium examples show a task-score increase of 0.040 but a blind VLM-score decrease of 0.125; the four Hard examples show a task-score decrease of 0.006 under their respective frozen protocols. These pilot measurements identify a fidelity–cost trade-off rather than uniform improvement. The undelivered CVM case is attributable to context-budget exhaustion in the coding harness; its incurred coding cost is included in the all-attempt accounting.

详细证据：[P9 修订报告](p9_report_audited.md) · [四题根因](four_case_diagnosis.md) · [主表 CSV](paper_main_table.csv) · [效率 CSV](paper_efficiency_table.csv)
