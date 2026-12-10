# 四题失败根因：从冻结 IR、真实像素到检测回执

## 诊断边界与结论

四题的 v3.1 与 v3.2 均为同一冻结 IR，124 帧位姿、相机以及 Color-ID mask 逐帧相等。v3.2 只改变 RGB 背景、全局灯光和材质颜色，不改变物体数、几何或运动。其中前三题由旧 v3.1 无图参考变成 v3.2+mosaic，两个输入变量同时改变；最后一题有相同 mosaic 的严格配对。因此只能在最后一题把观察到的差异归因于 **RGB 视图干预在 seed=42 下的影响**，不能将前三题的差全部归为去饱和。没有多 seed 实验，不能声称测得 H3 的采样方差。

所有图均由原始 MP4 在 CPU 上抽取实际帧组成；所有检测框是已存储的 DINO/SAM/CoTracker 回执。没有重新推理、建模、渲染或改变原评分。旧 v2 Qwen 在 spatial_0032 和 motion_0113 为 Coding FAIL/SKIP，因而不存在可比较的受信代理视频及成片。CVM count_0109 只存在未受信草稿。

| 题目 | 已证实的首要机制 | 次要机制 / 解释边界 |
|---|---|---|
| tc_spatial_0032 | H3 将弱语义羊白模替换成第二个气球；检测器又把黑气球标成羊 | 羊的颜色提示变弱；mosaic 与 RGB 同时改变，尚不能分离参考先验与色彩作用 |
| tc_motion_0113 | IR 把整箱翻转当轮转，自动相机抵消世界左移；支撑面异常 | v3.2 成片背景追踪不足，校准弃权；真实动作也不满足，不能都归于检测器 |
| tc_count_0170 | 9 个物体都落入未知模板的默认立方体，语义结构和坐姿/手持动作丢失 | H3 从盒子行列补出常见的 4 人多椅场景；CVM 正确建 2 椅也被 H3 补成 3 椅 |
| tc_count_0109 | 同参考下的 H3 成片构图变紧，首尾裁边/遮挡；检测器少检 | 四个 IR 主体没有减少；cyan/white 代理颜色显著失去对比，但仅凭一组种子不能把重构归因于该因素 |

## 1. tc_spatial_0032：气球在羊上方

原题：A hot air balloon floating above a sheep

[全部方法真实 proxy / 成片五时刻对照](../artifacts/figures/tc_spatial_0032_proxy_final_comparison.png)

![目标替换与跨类框重叠](../artifacts/figures/tc_spatial_0032_v32_final_objective_boxes.png)

| 方法 | 原客观 | 校准 | 盲评 VLM | 原 relation 正确帧 /16 | 独立框关系帧 /16 |
|---|---:|---:|---:|---:|---:|
| Pure H3 | 0.515 | 0.515 | 0.938 | 12 | 3 |
| v2 Qwen | NA | NA | NA | NA | NA |
| v3.1 无图参考 | 1.000 | 1.000 | 0.500 | 16 | 16 |
| v3.2 + mosaic | 0.367 | 0.367 | 0.438 | 13 | 0 |
| CVM + mosaic | 1.000 | 1.000 | 1.000 | 16 | 16 |

**源 IR。** 羊只有 7 个基础几何部分（椭球躯干/头、4 腿、尾）和统一红色，正面投影使前后腿重叠，白模更像红色小圆顶带两根脚；气球是黑色球+盒。尺子通过，羊最小投影直径 67.0 px、124/124 可见，气球 155.5 px，无声明遮挡问题。这个场景的带宽充足并不代表类别辨识足够。旧 v3.1 成片确实生成红色四足动物，DINO 给出正确上下关系，但盲评 VLM 已指出它更像牛、漂浮不落地，故旧 1.000 不是完整语义正确的证据。见[实际 lowered IR](../artifacts/evidence/cases/tc_spatial_0032/v3/ir.json)。

**RGB 干预与 H3。** RGB v3.2 保留同样的轮廓、位置、大小，羊的红色 8-bit RGB 前景 chroma 中位数 185→42；与原 tan 背景相邻边缘的 RGB 距离中位数 154.1→128.0，下降约 17%。但黑色气球边缘距离反而 235.1→244.9，整个前景边缘距离 230.4→236.2。因此不是“所有主体整体看不见”，而是红羊的独特色彩提示减弱、气球提示仍强。新成片的下方主体变成红色气球，实际不再存在羊。原 Pure H3 参考中主要是大气球，羊群在画面底缘且随后出画；马赛克并不等于完全清除物体纹理/语义。前 5 步保留代理与图，后 15 步保留图参考，可能优先延续气球类别，但本题尚缺两个交叉臂，不能确定是 RGB 还是 reference 主导。

**检测器并非给了真实 0.367 的语义保证。** v3.2 的 13/16 帧 relation 正确来自重叠的双标签框：13 帧的 selected best_pair IoU≥0.5，其中中位 IoU=0.9913；例如 f0 的黑气球同时被标为 balloon（0.79）和 sheep（0.37）。空间评分按框中心差决定方向，微小中心差也能判 above，且重叠关系仍可得约 0.4。按离线独立候选框 IoU<0.5 检查，在全部 16 帧没有任何合格的独立上下关系。这解释了为什么原严格通过仍为 True：不是实际正确。原校准只是同标签 NMS 0.5；跨标签排他分配写在 motion 分支，未修复 spatial。保留原分，另列 CPU 敏感性。

**CVM 对照。** CVM 源白模是可辨的浅色羊身体、独立黑头/腿及绿地，上方气球含篮子。相同 mosaic 的最终视频确实有羊和气球，VLM=1。成片也产生数个额外小气球，空间指标只考关系，不考数量；不宣称完整无瑕。说明语义可读的几何提示能减少替换，而非 Coda/CVM 一定更强。

**最小验证：** 在同源 IR、原文字、42、20 步/keep=5 下补 old RGB+mosaic 与 new RGB+no-image 两条，和已有对角两臂组成 2×2。用原客观、独立框敏感性、实际羊的身份和外观同时判断。不要先根据单例改写 20 题。

## 2. tc_motion_0113：拉杆箱向左滚动，轮子平滑旋转

原题：A suitcase rolls left, its wheels spinning smoothly as it moves across the polished floor.

[全部真实 proxy / 成片对照](../artifacts/figures/tc_motion_0113_proxy_final_comparison.png)

![世界轨迹、相机以及最终运动](../artifacts/figures/tc_motion_0113_trajectory_diagnostic.png)

| 方法 | 原客观 / 校准 | 前景跟踪端点可见 | 背景跟踪端点可见 | 背景扣除后 X 位移 |
|---|---:|---:|---:|---:|
| Pure | 0.000 / 0.000 | 126/128 | 43/384 | +0.08 px |
| v2 Qwen | NA / NA | NA | NA | NA |
| v3.1 | 0.006 / 0.006 | 124/128 | 48/384 | −5.13 px |
| v3.2 | 0.000 / NA | 74/128 | **5/384** | 不可判定 |
| CVM | 0.899 / 0.900 | 54/128 | 142/384 | −769.66 px |

追踪帧为 856×480；方向指标要求背景扣除后左移至少宽度的 3%，前景和背景均需 ≥8 个可见端点跟踪点。

**主因：运动规划和自动取景的耦合。** 冻结 IR 中 suitcase 世界 X 由 +2.5 移到 −2.5（左移 5 单位），但是 camera target 从 +2.5 移到 −2.4925，几乎完全跟随同一平移。实际 proxy 红箱中心在九个 RGB 抽样点位于 479.2–490.8 px 之间，首479.2、尾482.4，即仅向右约 3.2 px（960px宽的0.33%），不是持续屏幕左移。IR 同时让整个 suitcase 的 Z 轴旋转 −72°。四个轮子都是父实体 composite 的静态圆柱 parts，没有独立轮转时间轴；roll/spin 事件都指向整个 suitcase。两个版本的代理均可看到箱子倾倒/翻转，同时深色代表 polished floor 的支撑区域出现消失、条纹。IR 有 environment ground 又有显式 floor，具体条纹成因没有重新光栅化验证；已存校验明确指出 floor 被当作 hero、min_diam=0、遮挡率1和 contact signal fail。箱体自身投影下限63.75px、124/124可见，并非箱体尺寸不够。选中 B4 初稿已知 gate=false，仍被送入后续推理。见[真实 IR](../artifacts/evidence/cases/tc_motion_0113/v3/ir.json)。

**结果与检测边界。** v3.1 成片箱整体基本跟场景平移：前景中位 dx=−165.51、背景 dx=−160.38，净 −5.13 px（宽度0.6%），不满足左滚。v3.2 的静态暗背景导致背景仅5个可见跟踪点，原口径返回0、校准明确 abstain；所以不能为 v3.2 编造实际净位移，也不能将它的所有掉分归给检测器。实际五时刻画面清楚显示箱体在原地倾斜翻倒，盲评 VLM 对两个版本均为0.375，动作缺陷真实。红箱 RGB 边缘对比152.7→141.3，仅约7.5%下降，主因已经在 IR/相机层。

**CVM 为什么得0.899。** 真实 JS 明确以固定相机、x=2−0.78t 移动箱体；每个 wheel group 独立旋转，spin=−SPEED*t/wheelR。代理中的箱子从画面右端经过中部到左端，最终 H3 保留该轨迹。CVM 的背景净移动接近0，净左移769.66px，占宽89.9%，盲评VLM=1。这不是仅靠更强材质/纹理获得的结果。见[CVM 实际源代码，运动段184–212行](../artifacts/evidence/cases/tc_motion_0113/cvm_qwen_medium/source/case/main.js)。

**最小修复假设：** 通用相机解算需区分世界运动、镜头跟随与用户指定屏幕方向；动子部件时间轴独立于主体姿态。先 CPU 验证固定屏幕方向及轮转，支撑面属于 prop/support，再用相同 mosaic 跑一条 H3。该提议不需要专用 suitcase 资产库。

## 3. tc_count_0170：两把椅子、三个人围着营火烤棉花糖

原题：Two chairs sit around a campfire, and three people roasting marshmallows.

[全部真实 proxy / 成片对照](../artifacts/figures/tc_count_0170_proxy_final_comparison.png)

| 方法 | 椅子恰为2 /16 | 人恰为3 /16 | 原客观 | 校准 |
|---|---:|---:|---:|---:|
| Pure H3 | 4 | 10 | 0.438 | 0.438 |
| v2 Qwen | **16** | **15** | **0.969** | 0.969 |
| v3.1 B4 | 0 | 1 | 0.031 | 0.031 |
| v3.2 + mosaic | 3 | 2 | 0.156 | 0.156 |
| CVM + mosaic | 0 | 13 | 0.406 | 0.406 |

计数原指标为各抽样帧/各目标类别精确数量的平均；例如 v3.1=(0+1)/32。

**直接证实的编译退化。** v3.1 编译回执有四条 unknown_template_fallback warning：

- chair → 两个 box；
- fire → 一个 box；
- person → 三个 box；
- marshmallow → 三个 box。

9 个实体全部退化成相同 size=[1,1,1] 的普通立方体，落在单一 Z=0 行列。人和棉花糖比例相同，没有可辨人形、椅腿、手持杆及火焰；所有“roast”事件是静态 hold，没有烤棉花糖动作。实际 proxy 五个时刻就是一排彩色方块。虽然数量在 IR 声明层是对的，尺子1、尺子2、extended gate 全通过，hero 的最小投影直径仍有114.5–115.8px。该结果说明模板容错提高了编译率，却可能让语义不可用的替代几何进入已接受结果。requirement_coverage=0 被保留为审计记录而非硬拒绝。见[真实 lowered IR](../artifacts/evidence/cases/tc_count_0170/v3/ir.json)及[冻结校验数值](four_case_numeric_evidence.json)。

v2 代理实际有三个人形、两把椅子、营火和棉花糖前伸，最终保持明确的两椅三人。v3.1 成片自行补出四人多椅，v3.2 更写实却仍有四人和额外空椅。DINO 的人中位数4，v3.1有15/16帧识别4人，v3.2有14/16帧识别4人。校准并没有改变分数，且画面和 VLM 对额外椅子的观察支持真实数量错误，不是仅仅重复框。v3.2 的白盒、青盒对比确有所降，但语义几何已在旧 v3.1 中丢失，这是主要失败机制。

**跨方法提醒：** CVM 源代码仅两次 mkChair 调用；第三个人被明确放在圆木 lSeat 上。代理是三个人/两椅+木头。最终 H3 将第三个座位重构为第三把椅子，CVM 本身也未能保证准确计数（0/16椅子正确）。这次 CVM 的人物计数好于 BAM，但不能将 CVM 的椅子错误归因于它原始源代码多建了一把。见[CVM源代码，100–125及186–192行](../artifacts/evidence/cases/tc_count_0170/cvm_qwen_medium/source/case/main.js)。

**最小修复假设：** 宽容默认几何应只消除非致命语法错误，不应静默掩盖关键语义/计数实体的未知模板；仍用通用几何原语，要求关键实体的几何语义有效，触发局部修补而不是批准一排单位盒。保留已有相同任务及计数指标，补一条通过 CPU 语义检查的代理和 H3。

## 4. tc_count_0109：四个女孩共同画一张画布

原题：Four girls paint a large canvas together.

[完整方法及 CVM 未受信草稿](../artifacts/figures/tc_count_0109_proxy_final_comparison.png)

![v3.2 16 个真实抽样帧及检测框](../artifacts/figures/tc_count_0109_v32_final_objective_boxes.png)

| 方法 | 原客观 | 校准 | VLM | 外观 |
|---|---:|---:|---:|---:|
| Pure H3 | 0.000 | 0.000 | 0.750 | 1.000 |
| v2 Qwen | 1.000 | 1.000 | 1.000 | 未评 |
| v3.1 无参考 | 0.500 | 0.500 | 0.563 | 0.125 |
| v3.1 + mosaic | **0.875** | **1.000** | 1.000 | 0.875 |
| v3.2 + 同一 mosaic | 0.563 | 0.563 | 1.000 | **1.000** |
| CVM + mosaic | 未交付 | NA | NA | NA |

**这是真正的 RGB-only 配对。** 两个 mosaic 版本同一冻结 IR、同一参考图 SHA、seed=42、相同 H3 20步/keep=5。四个色彩不同的人形 g1–g4 都在124/124帧实际可见，最小投影约143–144px，遮挡率低于1%；canvas 是一个侧视接近线状的平面。IR 的 paint_all 为整个人形小幅倾转（0–8°），无真实笔刷关键帧，扩展尺报 event_signal:paint_all，净事件信号仅1.5662px。v3.1/v3.2 都保留这些不足。见[实际 IR](../artifacts/evidence/cases/tc_count_0109/v3/ir.json)。因而不能说 v3.2 从四个实体建成三个。

**对比度有实测退化，但未证明是唯一原因。** 旧 RGB 青色女孩与 tan 近邻边界的 RGB 距离216.8→127.1（−41%），白色女孩126.8→55.4（−56%），红和绿变化相对较小。新代理中白色身体更加接近灰背景。但最终 H3 两臂均生成四个跨时间可辨的女孩和真实绘画动作，原 proxy 轮廓没改变。

**逐帧区别。**

- 旧 mosaic 的16个样本中，14帧DINO数到4，f57/f65数到5；实际是同一女孩的重复框，框 IoU 分别0.810和0.799，NMS=0.5 消除后达到16/16。见[旧 mosaic 16 帧检测](../artifacts/figures/tc_count_0109_v3_style_objective_boxes.png)及[两帧校准](../artifacts/figures/tc_count_0109_v3_style_objective_calibrated_boxes.png)。
- 新 mosaic 9/16数到4，剩余7帧 f0、8、16、24、65、114、123 都数到3，NMS后仍然一样。实际 f0/8/16 右侧绿衣女孩的头和大部分身体出画，仅剩边缘手/袖；f24 绿衣女孩部分进入画面，仍少检；f65 四个不同女孩的头面可辨，被前景重叠的粉/青衣人物少检；f114/123 青衣女孩在粉衣背后被严重遮挡，仅少量衣服/身体可见。其中首三帧和末两帧有明显裁边或遮挡，f24/f65 存在部分可见主体少检；并非代理中实体被删除。
- 盲评 VLM 根据视频整体跨时间识别四个参与者，两臂都1；材质、光照、自然度、无平面伪影评分由0.875综合升至1.000。逐帧计数要求每个抽样时刻识别所有4个人，因而两种评测的差异并不矛盾。

这题损失由真实的前后景可见性变化与检测少检共同造成。不能用一次 seed 的不同条件结果估计随机方差，也不宜把所有下降解释为观测问题而将0.563手工改成1.000。人工逐帧核查仅作诊断，未替换原评测。

**CVM FAIL 不代表没有画出来。** CVM 的最后未受信 draft 里确实有四个从背后画画的角色和渐增色块，但它在长期上下文合同中超限，没有达到五次 preview 和成功 finish，未生成最终 H3。原题的失败成本与未交付保持不变；具体见[p9_count0109_failure_analysis.json](p9_count0109_failure_analysis.json)。

## 5. 通用证据与评测敏感性

![代理颜色对比变化](../artifacts/figures/proxy_color_contrast_audit.png)

以上 RGB 距离来自实际 MP4 抽帧，对旧色彩 RGB 近似掩码做相同坐标的边缘内侧/邻近 tan 背景像素比较（RGB L2 中位数），不是重新运行 ID-mask、DINO 或 H3。实测支持 **选择性颜色线索减弱**，而非全面视力下限下降。P2 标定的32px/8帧仍然是控制带宽经验条件，不是类别语义或最终数量正确的充分条件。

对全部4道 Medium 空间题的23个已有有效方法-样本框记录再检查不同标签的合格关系框是否 IoU<0.5，仅有 tc_spatial_0032 的 Pure 与 v3.2 从原严格通过变为不通过，其他空间原严格判定不变。原 Medium 严格通过 Pure 3/12→敏感性2/12，v3.2 7/12→6/12；CVM仍8/12。Route-only 在该题复用 Pure，所以同样少一个严格通过。见[完整敏感性表](spatial_identity_sensitivity.csv)。这是针对观测到的同一实例被重复分类的离线诊断，不是新的官方分数或全量语义人工标注。

## 附：可复核证据目录

- [四题完整原始回执、来源和抽帧索引](../artifacts/evidence/four_cases.json)
- [四题逐检测、IR、对比度数值](four_case_numeric_evidence.json)
- [原始 evaluator 源代码](../artifacts/evidence/scoring_source/objective_worker.py)，[校准分支源代码](../artifacts/evidence/scoring_source/p6_objective_eval.py)
- [v3.2 RGB adapter 真实源代码](../artifacts/evidence/scoring_source/rgb_view.js)

**建议：不进行全量重跑。先按论文总结中的 3 条必要 H3 补测（CVM 工程交付1条、spatial交叉2条），再根据证据决定 motion/count 两个通用模型修补探针。**
