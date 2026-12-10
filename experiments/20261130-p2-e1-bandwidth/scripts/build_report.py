from collect_summary import *
def num(x,n=2):
    return "—" if x is None else f"{x:.{n}f}"
def intn(x):
    return "—" if x is None else f"{x:,.0f}"
def pct(x,n=1):
    return "—" if x is None else f"{100*x:.{n}f}%"
def signed(x,n=2):
    return "—" if x is None else f"{x:+.{n}f}"
def label(m):return "H3 20-step" if m=="h3" else "EdenLive 5B 4-step"
def pflag(x):return "PASS" if x is True else "FAIL" if x is False else "—"
def score_cells(x):return list(map(num,(x.get(k) for k in SCORE_KEYS)))
def pair(a,b):return num(a)+" → "+num(b)
def tab(lines,headers,rows):
    lines.extend(["| "+" | ".join(headers)+" |","| "+" | ".join(["---"]*len(headers))+" |"])
    for r in rows:lines.append("| "+" | ".join(str(v).replace("|","／").replace("\n"," ") for v in r)+" |")
    lines.append("")
def build(z):
    c=z["completion"];p=z["protocol"];A=z["A"];B=z["B"];g=z["gpu"];R=z["all_candidates"]
    x=["# Stage P2 · E1 渲染器控制带宽降质探针","",f"- 状态：**{z['status']}**；更新时间（UTC）：{z['updated_at']}",
       f"- 实验根目录：`{X}`",
       f"- 计划 54 条新生成（31 H3 + 23 EdenLive），复用 P1 6 条；当前新生成成功 **{c['new_generation_pass']}/54**（H3 {c['new_h3_pass']}/31，EdenLive {c['new_eden_pass']}/23），复用 **{c['reused_generation_pass']}/6**。",
       f"- Qwen 有效评分新轴 **{c['new_evaluation_axes_pass']}/216**、复用轴 **{c['reused_evaluation_axes_pass']}/24**；完整四轴视频 **{c['fully_scored_candidates']}/60**；原始响应和请求重放审计 **{c['replayed_axes']}/240**；模型自报低置信/一致性标记 {c['evaluation_review_flags']} 轴，保留原始分数/原因。",
       f"- A 无头渲染 **{c['A_source_renders_pass']}/16**；B 源视频像素验证 **{c['B_source_renders_pass']}/9**；B 候选客观指标 **{c['B_objective_candidates']}/18**。",
       "- 本报告只汇报 P2，不自动进入 P3。所有未完成、未观测和未达标项分别显示；不存在用估计分或插值凑数。",""]
    if z["status"]=="PASS":x.extend(["**结论摘要（仅四案例、单种子和固定合成轨迹的探索性观测，不作统计显著性或普适通信下界声明）。**",""])
    else:x.extend(["**这是运行中/不完整快照，不能作为最终论文结论使用。**",""])
    for m in ("h3","edenlive"):
        means={r["level"]:r for r in A["mean_scores_n4"] if r["model"]==m}
        if all(means[v]["n_eval_pass"]==4 for v in ("L0","L1","L2","L3")):
            x.append(f"- {label(m)}：四案例平均 official Structure L0/L1/L2/L3 = "+ " / ".join(num(means[v]["Structure"]) for v in ("L0","L1","L2","L3"))+
                     "；prompt-anchored = "+" / ".join(num(means[v]["prompt_anchored_structure"]) for v in ("L0","L1","L2","L3"))+
                     f"；L3 对 L0 的平均变化分别为 {signed(means['L3']['delta_Structure_vs_L0'])} / {signed(means['L3']['delta_prompt_anchored_structure_vs_L0'])} 分。")
    m={r["level"]:r for r in A["mean_scores_n4"] if r["model"]=="h3"}
    if m["pure"]["Structure"] is not None and m["L0"]["Structure"] is not None:
        x.append(f"- H3 原始 L0 keep=5 对 keep=0 的四案例平均 official Structure 差值 {signed(delta(m['L0']['Structure'],m['pure']['Structure']))} 分，prompt-anchored 差值 {signed(delta(m['L0']['prompt_anchored_structure'],m['pure']['prompt_anchored_structure']))} 分（下界只是无 proxy 预测条件，不是假设每个案例都更差）。")
    for t in B["thresholds"]:
        if t["status"]!="INCOMPLETE":x.append(f"- {label(t['model'])}：{'空间' if t['sweep']=='spatial' else '时间'}阈值：{t['statement']}。")
    x+=["","## 1. 冻结协议、四类案例及输入","",
        "- H3 继承 P1.5 决策：官方 MiniMax-H3-ref2va，20 步；前 5 步 full（参考图 + 视频 proxy），后 15 步 base（参考图）；pure 按 20 步全 base。所有 P2 新生成在各自单张 H200 上用逻辑 cuda:0 文本/生成，seed=42。纯模式仍有 upstream 的 proxy 编码、打包开销，不能把它当作无 proxy 预处理的时间估计。",
        "- EdenLive 官方 wan22_5b_720p_few_step.yaml，4 steps/chunk、seed=42、真实首帧 cover 条件；官方数据加载器 1280×704、24 fps、121 帧输出，按输入时间戳保留 every-4th RGB proxy 帧（31 帧、6 fps）。H3 输出 960×544、124 帧、24 fps。二者不强制重编码成同样尺寸或删音轨。",
        "- 复用 P1 的 6 条（两案例的 H3 pure、H3 L0、Eden L0）。P1 的四条 H3 是原双卡生成：复用评分与视频，不把双卡耗时算作 P2 单卡速度。其余 54 条新生成全部独立单卡。P1/P1.5 结果及源仓库 commit 固定。",
        "- 所有 A / A_style official Structure 输入统一为同一案例原始官方 code_video.mp4，包括 L1/L2/L3 和 style-only 组；Style 使用同一原始参考图、官方 contrast aid 与候选静帧。锚定 Structure 只输入候选视频 + 原始文字，不给 proxy 或参考图。评测由同一 Qwen3.8-27B、P1 官方 rubric、seed42、xhigh 推理、同一权重、nominal 2fps 视频 + 官方静帧完成。",
        "- Overall = (official Structure + Style + Quality)/3；prompt-anchored Structure 独立展示，不混入 Overall。原始回复、输入媒体 hash、评分证据及严重度 cap 全保留。",""]
    tab(x,["案例","类型","源码文件","行数","Qwen tokens","原始 proxy"],
        [[k,v["label"],v["source_stats"]["source_files"],v["source_stats"]["total_lines"],v["source_stats"]["qwen_token_count"],rect(v["official_proxy"])] for k,v in z["case_inputs"].items()])
    x += ["## 2. A：通用 Three.js 运行时注入器与渲染成本","",
          "- 在独立实验目录中拷贝并核对每份源程序字节，不改源码。通过模块加载器在运行时包裹 WebGLRenderer.render；以原程序 seek(t) 在 0…123 每一帧读取模型、实例、可见性和相机，再进行临时降质，渲染后恢复对象。L0 测量新鲜原版渲染，用官方发布 proxy 作为生成/评分 L0。",
          "- L1：禁用阴影与灯光，去 environment/贴图/PBR，按原始基础色构造无光照 MeshBasicMaterial；隐藏仅用于阴影的透明贴花平面。L2：L1 + 冻结的微几何掩码，世界 AABB 尺度 <2.5% 全场景 bbox 对角线且最大屏幕 footprint <48px；保留独立运动/可见性/颜色变化及移动组主体；密集静态 instanced 微装饰按实例尺度判定。对由一组微小零件组成的独立运动主体，若整体尺度达到主结构阈值，保留整组。L2 保留非 mesh 的线条等（物理事件线）。",
          "- L3：L2 保留的 mesh 各用与原局部 AABB 紧贴的 BoxGeometry，实例位姿、父子变换和相机不改；保留的每个 Three.js mesh/instance 一盒，而非人工为每个语义物体单独合并成一个盒；省略非 mesh 线/点/精灵。L3 是可复现的几何降档，不等同于最少可能的语义盒。",
          "- 对 A 的全部 124 帧，降质前原始场景 pose hash（1e-6 量化）与相机矩阵/公开 camera state 均与新鲜 L0 全帧一致；渲染后原始 pose hash 恢复一致。几何统计指实际可见层级中 mesh 对象、包含实例展开的 mesh 实例、几何三角面均值；另有 draw calls / renderer 实际 draw triangles。时间指同案例相同 CPU affinity 下 124 帧 seek + WebGL headless SwiftShader + 截帧 + MP4 编码（不含浏览器启动、inventory/prepass/QA），单次实际 wall time，不是 GPU kernel benchmark；同机共享运行、不同档位时间波动需谨慎解释。",
          "- Visual QA 只看源渲染（尚无受影响 L2/L3 模型产物/评分）发现物理旗由多个微小网格组成，按单件全删会把事件主体移除，故通用组尺度规则恢复 24 个网格；其余三案例掩码不变。保留原测试日志/视频与变更回执。不是按得分挑选档位。",
          ""]
    tab(x,["案例","档","mesh 对象","mesh 实例","几何三角面","提交三角面均值","渲染秒","加速比","三角面保留","微网格隐藏"],
        [[r["case"],r["level"],intn(r.get("mean_mesh_objects")),intn(r.get("mean_mesh_instances")),intn(r.get("mean_geometry_triangles")),intn(r.get("mean_draw_triangles")),
          num(r.get("render_seconds")),num(r.get("speedup_vs_l0"))+"×" if r.get("speedup_vs_l0") is not None else "—",pct(r.get("triangle_fraction")),intn(r.get("mean_hidden_micro"))] for r in A["render_rows"]])
    l3=[r for r in A["render_rows"] if r.get("level")=="L3" and r["status"]=="PASS"]
    if len(l3)==4:
        x += [f"L3 CPU 重渲染相对 L0 加速区间 {min(r['speedup_vs_l0'] for r in l3):.2f}–{max(r['speedup_vs_l0'] for r in l3):.2f}×，几何三角面保留率 {min(r['triangle_fraction'] for r in l3)*100:.2f}%–{max(r['triangle_fraction'] for r in l3)*100:.2f}%（四案例）。", ""]
    q=A["visual_qa"]
    if q.get("cases"):
        x+=["**发布版 proxy vs 同源新鲜 L0 的诊断（不替换官方输入）**",""]
        tab(x,["案例","5 帧 RGB MAE (0–1)","说明"],
             [[r["case"],num(r["mean_rgb_mae_0_1"],4),r["alignment"]] for r in q["cases"]])
        x+=["五个等时进度预览检查：发布版与重渲染的主体/运镜对齐，但并非逐像素相等（尤其汽车的发布版灯带明暗/色彩与同源新鲜 L0 存在差异）。原始 car clip 960×540，H3 L0 用 P1 无损上下各补 2px 的 960×544 版本，降质源程序本身 960×544；Eden 载入原版或降质版时均用官方 crop/resize 到 1280×704。L0→L1 包含发布版与本地重渲染的外观差异，是保留 P1 L0 的局限。pose 一致性是跨新鲜 L0–L3，而非声称发布编码像素恒等。",""]
    x+=["## 3. A：各案例质量变化曲线（全部 L0 对齐）","",
        "S=Structure(official)，S-P=Structure(prompt_anchored)，Sty=Style，Q=Quality，O=Overall。D 表示相对同模型同案例 L0 的分数变化。pure 是 H3 keep=0 下界对照；P1 表示复用原结果。",""]
    for m in ("h3","edenlive"):
        x += ["### "+label(m),""]
        tab(x,["案例","控制档","S","S-P","Sty","Q","O","ΔS","ΔS-P","ΔO","复用"],
           [[r["case"],r["level"],*score_cells(r),signed(r["delta_Structure_vs_L0"]),signed(r["delta_prompt_anchored_structure_vs_L0"]),signed(r["delta_Overall_vs_L0"]),"P1" if r["reused"] else "否"] for r in A["quality_curves"] if r["model"]==m])
    x += ["### 四案例同权均值（只在整组 4/4 完整时计算）",""]
    tab(x,["模型","档","n","S","S-P","Sty","Q","O","ΔS","ΔS-P","ΔO"],
        [[label(r["model"]),r["level"],f"{r['n_eval_pass']}/4",*score_cells(r),signed(r["delta_Structure_vs_L0"]),signed(r["delta_prompt_anchored_structure_vs_L0"]),signed(r["delta_Overall_vs_L0"])] for r in A["mean_scores_n4"]])
    x+=["## 4. A：防 reference.png 泄露控制","",
        "以固定 seed 42，原 reference 等尺寸切分 8×8 tile、完全错排（无固定 tile）再用半径 1.25% 短边的高斯模糊，生成保持大致色调但破坏全局布局的 style-only 图。未改变原 prompt、proxy、H3 20-step/keep5 或评分目标。评分仍以原始 canonical reference/proxy 为准。",
        "下面 original → style-only；同一参考条件内的 L0→L1/L3 变化单独比较（DoD=两组降质效应之差）。这只是泄露敏感性检查，局部 patch 仍可携带语义线索，且风格/清晰度一并扰动，不能据此证明零泄露或完全隔离 reference 的因果影响。",""]
    tab(x,["案例","固定 tile","RGB 均值（原图）","RGB 均值（style-only）","32-bin 直方图 TV (R/G/B)"],
        [[k,v["style_only"]["fixed_tiles"],"/".join(num(q,2) for q in v["style_only"]["mean_rgb_original"]),
          "/".join(num(q,2) for q in v["style_only"]["mean_rgb_shuffled"]),"/".join(num(q,3) for q in v["style_only"]["histogram_total_variation_rgb_32_bins"])]
          for k,v in z["case_inputs"].items() if "style_only" in v])
    x+=["原图/打乱图视觉 QA：`artifacts/render_qa/style_only_comparison.png`；局部碎片可辨，不将其视作严格无语义泄漏的纯色图。",""]
    tab(x,["案例","档","S","S-P","Sty","Q","O","Δ S（shuffle-orig）","Δ S-P"],
        [[r["case"],r["level"],*[pair(r["original_"+k],r["style_only_"+k]) for k in SCORE_KEYS],
          signed(r["shuffle_minus_original_Structure"]),signed(r["shuffle_minus_original_prompt_anchored_structure"])] for r in A["style_only_pairs"]])
    tab(x,["案例","降质","ΔS orig","ΔS style-only","DoD S","ΔS-P orig","ΔS-P style-only","DoD S-P"],
        [[r["case"],r["level"],signed(r["original_Structure_delta_vs_L0"]),signed(r["style_only_Structure_delta_vs_L0"]),signed(r["contrast_of_degradation_Structure"]),
          signed(r["original_prompt_anchored_structure_delta_vs_L0"]),signed(r["style_only_prompt_anchored_structure_delta_vs_L0"]),signed(r["contrast_of_degradation_prompt_anchored_structure"])] for r in A["style_only_pairs"] if r["level"]!="L0"])
    x+=["### 泄露敏感性观测","",""]
    for case in ("product_cinematography_01","scene_world_editing_01_a"):
        v=next(t for t in A["style_only_pairs"] if t["case"]==case and t["level"]=="L3")
        if all(v[k] is not None for k in ("original_Structure","style_only_Structure","original_prompt_anchored_structure","style_only_prompt_anchored_structure")):
            x.append(f"- {case} L3：style-only 后 official / anchored Structure = {num(v['style_only_Structure'])} / {num(v['style_only_prompt_anchored_structure'])}，相对原参考 {signed(v['shuffle_minus_original_Structure'])} / {signed(v['shuffle_minus_original_prompt_anchored_structure'])} 分；L3 相对各自 L0 退化变化见 DoD 表。")
    x+=["","## 5. B：合成控制带宽扫描；冻结客观规则","",
        "- 极简单一亮洋红球在灰色地面上横向匀速运动，固定正交相机，九档均用同一投影中心轨迹和速度；不同球半径只改变投影大小，用地面上的深度补偿保证落地且固定投影 Y。首帧球离开画面（九档共用同一无目标 reference.png，内容 hash 一致）。该轨迹隔离改进在 B 生成开始前完成并保留早期源视频，未使用任何候选反馈。空间扫参只变源屏幕直径 16/32/64/96/160px，时间扫参固定 160px 球在源第 60 帧起变亮青色 2/4/8/16 帧后恢复。提示词同一扫描内完全相同，不给具体直径/持续帧数。参考图也不含目标，避免提供该信息。",
        "- 合成源 960×544 / 124 帧 / 24 fps；输出用实际帧率、逐帧源索引、及 EdenLive 官方 crop/resize 映射期望位置/直径。逐帧 RGB→HSV，洋红 H∈[274°,358°]、青色 H∈[150°,210°]，S≥0.35、V≥70/255，取每种色最大 8 连通域（面积≥max(4px, 预期圆面积的2%)）。位置误差容许 max(12源像素,0.75×目标直径)；尺寸用 mask 面积等效直径 / 映射预期直径。评测只含目标完整投影可见的帧。",
        "- 空间合格：颜色出现率 ≥80%，位置匹配率 ≥70%，检测直径中位 ratio∈[0.5,2.0]。时间合格：位置匹配率 ≥70%，青色事件检出 recall≥50%、precision≥50%、事件帧集合 IoU≥0.3。时间精确到原始 24fps 帧，非 VLM 自述；事件 onset 及原始逐帧连通域证据皆落盘。源渲染检测模型自身输入的对应色/位置及事件，无生成候选反馈调阈规则。",
        "- 这是操作性 tracking/events 阈值，非通信容量理论或真实因果证明；没有对 B 每档再跑 pure 单独消融。色彩改变/背景杂色也会影响像素检测，故联合 Qwen 证据解释。Qwen 视频 nominal 2fps 对 2–8 帧短事件天然可能漏采，主要阈值以逐帧客观指标为依据。",
        "- H3 VAE 配置空间因子为 16、时间因子标称 4，DiT 空间 patch 为 2×2 latent，标称源图 32px/DiT cell；16…160px 对应 VAE 1…10 项/直径，而非 1…10 个 DiT token。EdenLive VAE 空间/时间因子 16/4、DiT patch 1×2×2，原图中心裁剪放大至 native 分辨率、另以6fps采 proxy；因此源 px 直接横比合理但实际网格和控制编码不完全等价。Eden 时间档起点 60 恰好落在采样边界，2f/4f 都只有一个原始 proxy sample；阈值不能外推到其他相位。",""]
    if B["source_objective"]:
        tab(x,["源案例","直径/持续档","颜色出现","位置匹配","直径比","事件 recall","事件 precision","事件 IoU","规则"],
            [[r["case"],r["parameter"],pct(r["tracking_color_presence_rate"]),pct(r["position_match_rate"]),num(r["median_diameter_ratio"],3),
            pct(r["event"]["recall"]) if r["sweep"]=="temporal" else "—",pct(r["event"]["precision"]) if r["sweep"]=="temporal" else "—",num(r["event"]["iou"],3) if r["sweep"]=="temporal" else "—",pflag(r["rule_pass"])] for r in B["source_objective"]])
    x+=["### B1 空间尺度",""]
    tab(x,["模型","源 px","VAE cells","颜色出现","位置匹配","检出直径 px","直径比","规则","S","S-P","Sty","Q","O"],
        [[label(r["model"]),r["parameter"],num(r["source_vae_cells"],1),pct(r["presence_rate"]),pct(r["position_match_rate"]),num(r["median_detected_diameter_source_px"],1),num(r["median_diameter_ratio"],2),pflag(r["objective_rule_pass"]),*score_cells(r)] for r in B["spatial_rows"]])
    x+=["### B2 时间事件",""]
    tab(x,["模型","帧数","秒","位置匹配","recall","precision","IoU","检出帧数","onset 误差帧","规则","S","S-P","Sty","Q","O"],
        [[label(r["model"]),r["parameter"],num(r["seconds"],3),pct(r["position_match_rate"]),pct(r["event_recall"]),pct(r["event_precision"]),num(r["event_iou"],3),intn(r["event_detected_duration"]),signed(r["event_onset_error_frames"],0),pflag(r["objective_rule_pass"]),*score_cells(r)] for r in B["temporal_rows"]])
    x+=["### 实测阈值 k_min 与 Δt_min","",
        "最小档通过不是插值估计。仅在测试网格观测单调、且有较小不通过档时给出相邻档区间；全不达标记为无通过档，非单调只列最小观察通过档而不宣布全局阈值。",""]
    tab(x,["模型","扫描","档位是否通过（按升序）","最小实测通过档","阈值判定"],
        [[label(t["model"]),t["sweep"]," / ".join(f"{i}:{pflag(f)}" for i,f in zip(t["bins"],t["rule_pass"])),(str(t["minimum_tested_pass"])+" "+t["unit"]) if t["minimum_tested_pass"] is not None else "—",t.get("statement","尚未完成")]
         for t in B["thresholds"]])
    if all(r["objective_rule_pass"] is not None for r in B["spatial_rows"]+B["temporal_rows"]):
        h16=next(r for r in B["spatial_rows"] if r["model"]=="h3" and r["parameter"]==16)
        e16=next(r for r in B["spatial_rows"] if r["model"]=="edenlive" and r["parameter"]==16)
        hs={r["parameter"]:r for r in B["temporal_rows"] if r["model"]=="h3"}; es={r["parameter"]:r for r in B["temporal_rows"] if r["model"]=="edenlive"}
        x+=["### 客观观测解释","",
             f"- 16px 空间档：H3 颜色出现率 {pct(h16['presence_rate'])}、位置匹配 {pct(h16['position_match_rate'])}、直径比 {num(h16['median_diameter_ratio'])}；视觉诊断显示未完全忽略目标，但重建球明显变大、轨迹/出画时机偏离。EdenLive 16px 的三项为 {pct(e16['presence_rate'])} / {pct(e16['position_match_rate'])} / {num(e16['median_diameter_ratio'])}，因此只能说最小测试档已通过。",
             f"- H3 短事件失败不是都被吞掉：2f/4f 实际检测到 {hs[2]['event_detected_duration']}/{hs[4]['event_detected_duration']} 帧青色，precision 仅 {pct(hs[2]['event_precision'])}/{pct(hs[4]['event_precision'])}。8f 达标但 onset 仍偏移 {signed(hs[8]['event_onset_error_frames'],0)} 帧，16f IoU {num(hs[16]['event_iou'],3)}，不能把操作性达标解读为完全帧级精确。",
             f"- EdenLive 2/4/8/16f 的青色匹配 onset 相对目标事件分别为 "+"/".join(signed(es[i]["event_onset_error_frames"],0) for i in (2,4,8,16))+" 帧，检测时长分别为 "+"/".join(str(es[i]["event_detected_duration"]) for i in (2,4,8,16))+" 帧；失败表现为过早/过长及渐变，不是无任何青色。空间跟踪仍好，但本合成事件的时间忠实性未达到事先规定门槛。",
             "- 视觉检查的时间戳对齐图和检测叠加位于 `artifacts/objective/visual_qa/`，白色环为源期望位置、绿色/橙色点为当前检测中心（是否满足距离容差）。叠加图只作事后诊断，不参与评分或调整客观检测阈值。",
             ""]
    x+=["## 6. 工程意义、效应边界与后续建议（不执行 P3）","",
        "- 这一实验降的是可视语义/几何复杂度，不等于实时网络吞吐或有损视频编码的物理带宽；同模型的 VAE target 网格和总步骤仍固定。源文件大小、几何 tris、帧内 draw 和 MP4 bytes 各自独立记录，不把无头 CPU 加速宣称为 H3/Eden 去噪加速。"]
    arch=z["conditioning_architecture"]["H3"];rs=arch["condition_row_counts_new_keep5"]
    if rs:
        x.append("- 新 H3 keep5 逐步 trace 实测每次 full 相对 base 多出的 proxy reference rows 取值为 "+", ".join(map(str,rs))+"；固定分辨率下几何简化不会自动减少这个 token/row 预算。要做真正控制带宽压缩，后续须把编码/采样/稀疏化成本显式作为自变量。")
    x+=["- 对 L1/L2/L3，保留/丢失几何本身不保证分数单调；原始 L0 发布版本与本地源渲染外观也存在差异。报告保留所有档位、失败阈值、reference 敏感性对照，避免按最优点挑例。",
        "- P1 两案例原 H3 双卡耗时不可同 P2 单卡延迟直接平均。跨渲染器比较为相同源 proxy/prompt/ref、各官方条件协议；EdenLive cover 是硬首帧，而 H3 参考图被提示为风格图，不能把两者差异完全归因于模型架构。",
        "- 由于 4 个案例/单个 seed42，B 为单个合成语义动作/事件相位，避免将 k_min、Δt_min 宣称为跨场景跨种子常数。要开展后续实验，可先用本报告实测档位决定需密集补扫的临界区间；对短事件需改变相位和独立增加运动判据。",
        "- Qwen 自报低置信/一致性标记的分数按原协议保留，可查 raw judgment 后进行盲审；不是人工真值。",
        "","## 7. 全候选运行回执（耗时与显存）","",
        "官方 call 含模型、条件、生成/解码及清理，to-video 对 H3 扣除测得 final close，Eden full offline call；VRAM 是 nvidia-smi 定期峰值、非瞬时精确上界；详细 torch 峰值、单卡实际 ID、step trace、绝对视频文件路径/校验和见 JSON 和候选 CSV。",""]
    tab(x,["候选 ID","状态","卡数","加载秒","official秒","to-video秒","峰值 GiB/卡","视频形状","复用"],
        [[r["id"],r["generation_status"]+"/"+r["evaluation_status"],r.get("gpu_count","—"),num(r.get("model_load_s")),num(r.get("full_call_s")),num(r.get("to_video_s")),
            num(r["peak_vram_mib"]/1024) if r.get("peak_vram_mib") is not None else "—",r.get("shape","—"),"P1" if r["reused"] else "否"] for r in R])
    x+=["## 8. 完整性、共享 GPU 释放和交付索引",""]
    aa=z["artifact_audit"];ev=z["evaluation_audit"];rel=g.get("release")
    x += [f"- 产物审计：{aa.get('status','PENDING')}；源仓库与数据：{(aa.get('source') or {}).get('status','PENDING')}；无头视频检查 {len(aa.get('renders',[]))}/25，候选视频实际检查 {len(aa.get('runs',[]))}/60。",
          f"- 客观检测逐帧重放：{B.get('objective_replay',{}).get('status','PENDING')}，{len(B.get('objective_replay',{}).get('records',[]))}/27 源/候选视频；逐帧连通域和聚合结果在重放时比对。",
          f"- 评测重放：{ev.get('status','PENDING')}；{ev.get('new_axis_count',0)}/216 新轴 + {ev.get('reused_axis_count',0)}/24 P1 轴，所有已审计 payload 的 canonical hash、素材角色/哈希、原始 JSON 聚合结果重算一致。",
          f"- GPU 控制器：{g['controller_status']}；各卡新生成成功计数：{g['generations_by_gpu']}。每次占用前空闲核验，自动只补充空卡；若出现别人进程停止自己的进程，并记录重试。Qwen 仅单卡常驻，调用并发 {g['qwen'].get('worker_concurrency')}，最近 Qwen 状态 {g['qwen'].get('status')}。",
          f"- 新生成全部结束时间（自控制器起点）：{num(g.get('generation_terminal_elapsed_seconds'),1)}s；整个控制器含评分的总历时：{num(g.get('controller_wall_seconds'),1)}s。",
          f"- GPU 完成释放审计：{rel.get('status') if rel else 'PENDING'}；P2 自有 GPU 进程与临时 vLLM 端口按最终 live 核验，不以他人进程的 GPU 用量为自己的占用。"]
    if rel:x += [f"  - 本实验 GPU 进程残留 {len(rel['known_own_compute_apps'])+len(rel['experiment_path_compute_apps'])}（两种检测）；服务端口 {rel['qwen_ports']}。"]
    qr=g.get("qwen_requests",{})
    if qr.get("total"):
        x+=["",f"Qwen 累计请求 {qr['total']} 次，有效 {qr['pass']} 次，首次响应审计拒绝 {len(qr['rejected'])} 次。拒绝项按原 rubric/冻结参数原样重试，只纳入首次有效的完整响应，未手工修补或补分。",""]
        if qr["rejected"]:
            tab(x,["候选","轴","首次拒绝原因","最终"],[[r["job"],r["axis"],r.get("error"),next((v["axes"].get(r["axis"],{}).get("status") for v in R if v["id"]==r["job"]),"PENDING")] for r in qr["rejected"]])
    if aa.get("errors"):x.append("- 产物审计错误："+str([(v["scope"],v["error"]["message"]) for v in aa["errors"]]))
    if ev.get("errors"):x.append("- 评测审计错误："+str([(v["job"],v["axis"],v["error"]["message"]) for v in ev["errors"]]))
    x+=["","主要交付，均位于本 H200 实验根目录下：",""]
    for k in ("p2_e1_summary.json","p2_e1_report.md","a_render_stats.csv","a_quality_curves.csv","a_mean_quality_curves.csv","a_style_only_comparison.csv","b_spatial_curve.csv","b_temporal_curve.csv","all_candidates.csv","artifact_audit.json","evaluation_audit.json","gpu_controller.json","render_visual_audit.json","render_refinement.json","objective_progress.json","objective_audit.json","synthetic_visual_qa.json"):
        x.append("- `"+str(X/"reports"/k)+"`")
    x+=["- 完整运行后，质量/渲染成本/合成响应曲线图（PNG + PDF）：`reports/a_quality_curves.*`、`reports/a_render_tradeoff.*`、`reports/b_bandwidth_curves.*`。",
        "- 曲线原始逐帧统计、proxy 和候选视觉产物：`artifacts/proxies/`、`artifacts/videos/`、`artifacts/render_qa/`。",
        "- 原始 VLM 请求/回答、重放校验及像素连通域逐帧检测：`artifacts/evaluation/`、`artifacts/evaluation_audit/`、`artifacts/objective/`；复用 P1 证据指针见 `reports/reused.json`。",
        "- 所有薄封装、降质注入器与冻结协议源：`scripts/`、`configs/`；运行记录：`logs/`。",
        ""]
    return "\n".join(x)
if __name__=="__main__":
    z=collect();write_results(z)
    report=X/"reports/p2_e1_report.md";tmp=report.with_suffix(".md.partial");tmp.write_text(build(z),encoding="utf-8");tmp.replace(report)
    print("report",z["status"],z["completion"],flush=True)
