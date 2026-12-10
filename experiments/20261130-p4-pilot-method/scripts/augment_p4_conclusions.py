from common import *
import statistics,collections,math
R=X/"reports";S=read(R/"p4_pilot_summary.json")
assert S["status"] in ("PASS","PARTIAL") and S["cleanup"].get("status")=="PASS"
H=[r for r in S["rows"] if r["renderer"]=="h3"];F=[r for r in H if r["variant"]=="full"]
def mean(a):
 a=[v for v in a if isinstance(v,(int,float)) and not isinstance(v,bool)]
 return statistics.mean(a) if a else None
def f(x,n=3):return "—" if x is None else f"{x:.{n}f}"
def pct(x):return "—" if x is None else f"{x:.1%}"
def paired(a,b,field):
 aa={r["pilot"]:r for r in a};bb={r["pilot"]:r for r in b}
 ids=[i for i in aa if i in bb and isinstance(aa[i].get(field),(int,float)) and isinstance(bb[i].get(field),(int,float))]
 return {"n":len(ids),"ids":ids,"delta":mean([aa[i][field]-bb[i][field] for i in ids])}
gate={}
ir={}
for k,a in (("all",F),("qwen",[r for r in F if r["backbone"]=="qwen"]),("closed",[r for r in F if r["backbone"]=="closed"])):
 valid=[r for r in a if r["score"] is not None]
 cells={str(b).lower():[r for r in valid if r["both_pass"] is b] for b in (True,False)}
 gate[k]={k2:{"n":len(r),"mean_score":mean([x["score"] for x in r]),"strict_pass":sum(x["pass"] is True for x in r),"strict_fail":sum(x["pass"] is False for x in r)} for k2,r in cells.items()}
 vals=[r["ir_tokens"] for r in a if r["ir_tokens"] is not None];ir[k]={"n":len(vals),"mean":mean(vals),"median":statistics.median(vals) if vals else None,"min":min(vals,default=None),"max":max(vals,default=None),"inside_target_800_2000":sum(800<=v<=2000 for v in vals)}
def stat_rows(a):
 valid=[r for r in a if r["score"] is not None]
 return {"n":len(valid),"valid_pass":sum(r["pass"] is True for r in valid)}
ab=[r for r in H if r["e0"] and r["backbone"]=="qwen"]
full=[r for r in ab if r["variant"]=="full"]
abl={}
for v in ("no_ruler2","history"):
 a=[r for r in ab if r["variant"]==v]
 d={"score_delta_vs_full":paired(a,full,"score"),"same_initial":True}
 ids=set(r["pilot"] for r in a)&set(r["pilot"] for r in full)
 ar={r["pilot"]:r for r in a};fr={r["pilot"]:r for r in full}
 for field in ("input_tokens","output_tokens","reasoning_tokens"):
  q=[(ar[i]["token_known"].get(field),fr[i]["token_known"].get(field)) for i in ids]
  q=[(x,y) for x,y in q if x is not None and y is not None]
  d[field+"_variant_over_full"]={"n":len(q),"ratio":sum(x for x,y in q)/sum(y for x,y in q) if q and sum(y for x,y in q)>0 else None}
 abl[v]=d
calls=collections.Counter();reason=collections.Counter()
for p in (X/"artifacts/coding").glob("*/turns"):
 for f0 in p.rglob("model_receipt.json"):
  a=read(f0)
  if a.get("reused_from"):continue
  if a["model"]=="qwen/qwen3.8-27b":
   calls[(a["status"],a.get("finish_reason","unknown"))]+=1
   reason[(a.get("usage") or {}).get("reasoning_count_basis","missing")]+=1
fail=[]
for r in H:
 if r["coding_status"]!="FAIL":continue
 c=read(r["coding_receipt"]);fail.append({"id":r["id"],"error":c.get("error"),"rounds":c.get("repair_rounds"),"known_tokens":r["token_known"],"attempts":c.get("attempts"),"renderer_status":r["generation_status"],"score":r["score"]})
foreign=[e for e in read(R/"controller.json")["events"] if e["event"]=="foreign_stop_own"]
con={"gate_vs_benchmark":gate,"ir_compactness":ir,"ablation_paired_deltas":abl,"qwen_actual_model_requests_by_finish":[{"status":a,"finish_reason":b,"n":n} for (a,b),n in calls.items()],"qwen_reasoning_count_bases":dict(reason),"terminal_coding_failures":fail,"foreign_own_stop_receipts":foreign,
 "interpretation":"Pilot only: compare costs, observed score/strict pass and validation calibration independently. A correct symbolic proxy does not prove final video semantics; generic AABB tests and declared events are approximate. No unconditional Video-First and no subsequent phase started."}
S["conclusions"]=con
write(R/"p4_pilot_summary.json",S)
write(R/"p4_coding_failures.json",fail)
md=["","## 封盘工程结论与方法边界",""]
for k,g in gate.items():
 p=g["true"];n=g["false"]
 md.append(f"- {k}：双尺通过成片 {p['n']} 条，语义通过 {p['strict_pass']} 条、均分 {f(p['mean_score'])}；双尺未通过但可编译成片 {n['n']} 条，语义通过 {n['strict_pass']} 条、均分 {f(n['mean_score'])}。")
md += ["","Gate 与最终语义通过必须分别报告；模型声明的事件、宽松包围盒碰撞容差、低细节投影都不能证明最终 H3 物理正确。相关系数若近零/负值不能声称校准成功。","",
 "| Backbone | IR n | Mean | Median | Range | 800–2000 token |","|---|---:|---:|---:|---:|---:|"]
for k,g in ir.items():md.append(f"| {k} | {g['n']} | {f(g['mean'],1)} | {f(g['median'],1)} | {g['min']}–{g['max']} | {g['inside_target_800_2000']}/{g['n']} |")
md += ["","实际复杂 VGIF IR 可能超过800–2000 token 目标；以上是原始紧凑 JSON 的真实 Qwen tokenizer 计数，未事后重编码冒充减小模型输入。","",
 "| 消融 | 与 Full 有效同题 | Score Δ（variant−Full） | Input token ratio | Output token ratio | Reasoning token ratio |",
 "|---|---:|---:|---:|---:|---:|"]
for k,d in abl.items():
 z=d["score_delta_vs_full"];md.append(f"| {k} | {z['n']} | {f(z['delta'])} | {f(d['input_tokens_variant_over_full']['ratio'],2)} | {f(d['output_tokens_variant_over_full']['ratio'],2)} | {f(d['reasoning_tokens_variant_over_full']['ratio'],2)} |")
md += ["","两种消融的成本比保留失败尝试；评分仅同题有效配对，不把缺失算零。"]
for a in fail:md.append(f"- 终止失败 {a['id']}：{a['error']}，修补 {a['rounds']} 次；未生成视频。")
bill=S["actual_physical_coding_bill"];md += ["",f"实际物理 Coding 模型请求共 {bill['requests']}（复用初始响应不重复记账）；已知 token {bill['known_sums']}，各字段回执覆盖 {bill['known_receipts']}。Qwen finish_reason 分布：{dict(calls)}。闭源隔离审计见 reports/closed_session_audit.json。"]
md += ["","### 运行与公平性说明",
 "- H3 主模型与 P3 的视频-only ref2va 设置一致，模型输入额外仅有从 IR 生成的语义颜色说明；这本身是 BAM 的方法组件。EdenLive 首帧来自 proxy，因其原生架构需图像条件，不能视为与 H3 完全相同条件。",
 "- 本轮固定 schema/断言、最多3轮修补、最多1次4帧视觉抽检；失败后仅按预冻结规则选择最近一次可编译 IR。无基准答案回流、无额外采样择优。固定初始共享、上下文区别和全量 token 均审计。",
 "- Qwen 的长度截断重试使用预冻结的低 effort fallback，不更换已完整响应；实际模型输出预算8192 token，长程推理/严格 JSON 可能导致交付失败。评价沿用 P3 原适配，不是原官方榜单。",
 "- 服务器 IPC 路径过长的两个启动问题在模型/评分实际进入之前纠正，保留 source SHA 与原始错误收据；未改核心编译/评分协议。",
 f"- 共享 GPU 出现 {len(foreign)} 次新进程冲突，停止的是本实验自己的 H3 进程；重排队续跑，未抢占外部任务。全部本实验 GPU 服务最终清理，证据见 p4_finalization.json。",
 "- 仅是冻结20题/seed42 Pilot；不能据此声称整体 benchmark 泛化、严格因果正确或统计显著。",
 "","## 主要图表",
 "- reports/figures/p4_main_20.png / .pdf",
 "- reports/figures/p4_e0_cost_score.png / .pdf",
 "- reports/figures/p4_ablations.png / .pdf",
 "- reports/figures/p4_dual_ruler_calibration.png / .pdf",
 "- reports/figures/e0_*_contact_sheet.png（固定时间采样，缺失留空）",
 "- reports/p4_main_20.csv、p4_e0_comparison.csv、p4_e0_compression.csv、p4_ablation.csv、p4_calibration.csv、p4_all_jobs.csv。",
 "","本阶段封盘后不自动启动下一个阶段。"]
p=R/"p4_pilot_report.md";s=p.read_text().split("\n## 封盘工程结论与方法边界",1)[0].rstrip();p.write_text(s+"\n"+"\n".join(md)+"\n")
print(json.dumps({"gate":gate,"ir":ir,"ablations":abl,"coding_failures":[a["id"] for a in fail],"qwen_requests":con["qwen_actual_model_requests_by_finish"]},ensure_ascii=False,indent=2))
