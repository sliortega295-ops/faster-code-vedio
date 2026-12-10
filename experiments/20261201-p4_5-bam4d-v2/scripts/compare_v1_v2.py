"""Presentation-only paired evolution and root-cause accounting; no influence on generation."""
from common import *
from collections import Counter,defaultdict
import csv,statistics,math
R=X/"reports";P4=D/"experiments/20261130-p4-pilot-method"
S=read(R/"p4_5_summary.json");V=read(P4/"reports/p4_pilot_summary.json");A=read(R/"v1_root_cause_audit.json")
assert sha(P4/"reports/p4_pilot_summary.json")==S["protocol"]["v1_baseline"]["summary_sha256"]
def fmt(x,n=3):
 if x is None:return "—"
 if x is True:return "是"
 if x is False:return "否"
 return f"{x:.{n}f}" if isinstance(x,float) else str(x)
def avg(a):
 a=[x for x in a if type(x) in (int,float)]
 return statistics.mean(a) if a else None
def delta(a,b):
 return a-b if type(a) in (int,float) and type(b) in (int,float) else None
def ratio(a,b):
 return a/b if type(a) in (int,float) and type(b) in (int,float) and b>0 else None
def key(r):return (r["pilot"],r["backbone"],r["variant"],r["renderer"])
old={key(r):r for r in V["rows"]};new={key(r):r for r in S["rows"]}
assert set(old)==set(new)
paired=[]
for k,r in new.items():
 v=old[k];z={"pilot":k[0],"backbone":k[1],"variant":k[2],"renderer":k[3],"benchmark":r["benchmark"],"e0":r["e0"],
 "v1_id":v["id"],"v2_id":r["id"]}
 for f in ("score","pass","coding_status","generation_status","evaluation_status","both_pass","accepted","coding_seconds","renderer_seconds","proxy_ops_seconds","ir_tokens","world_score","projection_margin","joint_margin","repair_rounds"):
  z["v1_"+f]=v.get(f);z["v2_"+f]=r.get(f)
 for f in ("score","coding_seconds","renderer_seconds","proxy_ops_seconds","ir_tokens","repair_rounds"):
  z[f+"_delta"]=delta(r.get(f),v.get(f))
 for f in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens"):
  z["v1_"+f]=v["token_known"].get(f);z["v2_"+f]=r["token_known"].get(f)
  z[f+"_v1_over_v2"]=ratio(z["v1_"+f],z["v2_"+f])
 paired.append(z)
def csvout(name,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (R/name).open("w",encoding="utf-8-sig",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
csvout("p4_5_evolution.csv",paired)
evolution={}
for b in ("qwen","closed"):
 evolution[b]={}
 for bench in ("VGIF","PhyGen","all"):
  a=[p for p in paired if p["backbone"]==b and p["variant"]=="full" and p["renderer"]=="h3" and (bench=="all" or p["benchmark"]==bench)]
  valid=[p for p in a if p["score_delta"] is not None]
  a1=V["main"][b][bench];a2=S["main"][b][bench]
  paired_cost={}
  for f in ("coding_seconds","proxy_ops_seconds","renderer_seconds","input_tokens","output_tokens","reasoning_tokens"):
   z=[(p["v1_"+f],p["v2_"+f]) for p in a if type(p["v1_"+f]) in (int,float) and type(p["v2_"+f]) in (int,float)]
   paired_cost[f]={"n":len(z),"v1_over_v2":ratio(sum(x for x,y in z),sum(y for x,y in z))}
  evolution[b][bench]={"planned":len(a),"v1_valid":a1["valid"],"v2_valid":a2["valid"],"v1_mean":a1["mean_score"],"v2_mean":a2["mean_score"],
   "paired_n":len(valid),"paired_mean_delta":avg([p["score_delta"] for p in valid]),"paired_improved":sum(p["score_delta"]>1e-9 for p in valid),
   "paired_worse":sum(p["score_delta"]<-1e-9 for p in valid),"v1_pass":a1["passed"],"v2_pass":a2["passed"],
   "v1_dual_pass":a1["dual_pass"],"v2_dual_pass":a2["dual_pass"],"v1_accepted":a1["gate_accepted"],"v2_accepted":a2["gate_accepted"],
   "v1_coding_seconds":a1["mean_coding_seconds"],"v2_coding_seconds":a2["mean_coding_seconds"],"paired_cost":paired_cost,
   "paired_pass_gains":sum(p["v1_pass"] is False and p["v2_pass"] is True for p in valid),"paired_pass_losses":sum(p["v1_pass"] is True and p["v2_pass"] is False for p in valid)}
def stats_v2_format():
 out=[]
 for c in read(X/"configs/coding_jobs.json"):
  if c["variant"]!="full" or c["backbone"]!="qwen" or c["benchmark"]!="VGIF":continue
  p=R/"coding"/(c["id"]+".json");z=read(p) if p.exists() else {}
  a=z.get("attempts",[]);td=X/"artifacts/coding"/c["id"]/"turns"
  rs=[read(f) for f in td.rglob("model_receipt.json")]
  out.append({"case":c["pilot"],"status":z.get("status","NOT_RUN"),"accepted":z.get("accepted"),
    "initial_transport_or_syntax_failure":any(q["round"]==0 and q.get("parse_error") for q in a),
    "repair_truncated_exhausted":any("Incomplete response: length" in str(q.get("repair_error","")) for q in a),
    "repair_illegal_patch":any(q.get("repair_error_kind")=="patch_schema_or_semantics" for q in a),
    "repair_any_failed":any(q.get("repair_error") for q in a),
    "invalid_json_diagnostic":any(d["code"]=="invalid_json" for q in a for d in q.get("diagnostics",{}).get("errors",[])),
    "any_format_or_transport_failure":any(q.get("parse_error") or q.get("repair_error") for q in a),
    "all_llm_length_attempts":sum(q.get("finish_reason")=="length" for q in rs),
    "complete_shape_violations":sum(q.get("structured_shape_ok") is False for q in rs),
    "repairs":z.get("repair_rounds"),"model_requests":len(rs)})
 return out
frows=stats_v2_format()
fkeys=("initial_transport_or_syntax_failure","repair_truncated_exhausted","repair_illegal_patch","repair_any_failed","invalid_json_diagnostic")
fmt_new={k:sum(r[k] for r in frows) for k in fkeys};fmt_new.update(total=len(frows),any_format_or_transport_failure=sum(r["any_format_or_transport_failure"] for r in frows),all_llm_length_attempts=sum(r["all_llm_length_attempts"] for r in frows),complete_shape_violations=sum(r["complete_shape_violations"] for r in frows))
def diag_inventory(stage,root,rows):
 # Count actual full per-validation assertion groups and per-candidate occurrence,
 # not only the <300-token transmitted diagnostic subset.
 out=[]
 for r in rows:
  if r["renderer"]!="h3" or r["variant"]!="full":continue
  p=root/"artifacts/coding"/r["coding_id"]
  w=Counter();pr=Counter();cc=Counter();checked=0
  for d in p.glob("validation_*"):
   if d.name.endswith("posthoc"):continue
   v=d/"validation.json"
   if not v.exists():continue
   v0=read(v);checked+=1
   cc.update(q.get("code","unknown").split(":")[0] for q in v0.get("compile",{}).get("errors",[]))
   for name,count in (("world",w),("projection",pr)):
    f=d/(name+"_full.json")
    if f.exists():count.update(q.get("code","unknown").split(":")[0] for q in read(f).get("errors",[]))
  final_role={};snap_count=0;snap_frames=0;snap_max=0
  cp=Path(r["coding_receipt"])
  if cp.is_file():
   c=read(cp);f=p/("validation_"+str(c.get("selected_round")))/"world_full.json"
   if f.is_file():
    snaps=read(f).get("snap_stats",{})
    snap_count=sum(q.get("count",0)>0 for q in snaps.values())
    snap_frames=sum(q.get("count",0) for q in snaps.values())
    snap_max=max([q.get("max_abs_correction",0) for q in snaps.values()]+[0])
    g=f.with_name("projection_full.json")
    if g.is_file():final_role=read(g).get("role_counts",{})
  out.append({"version":stage,"case":r["pilot"],"backbone":r["backbone"],"benchmark":r["benchmark"],"validation_rounds":checked,
    **{"world_"+k:w[k] for k in ("support","penetration","ground","frustum","contact","visible_state","event_effect")},
    **{"projection_"+k:pr[k] for k in ("diameter","occlusion","event_bandwidth","subject_presence","declared_occlusion")},
    "compile_errors":sum(cc.values()),"compile_code_counts":dict(cc),"world_all_counts":dict(w),"projection_all_counts":dict(pr),
    "snap_entities_final":snap_count,"snap_frames_final":snap_frames,"snap_max_correction_final":snap_max,
    **{"role_"+k:final_role.get(k) for k in ("hero","groups","group_parts","props")}})
 return out
diags=diag_inventory("v1",P4,V["rows"])+diag_inventory("v2",X,S["rows"])
csvout("p4_5_diagnostic_comparison.csv",diags)
diag_summary={}
for version in ("v1","v2"):
 for b in ("qwen","closed"):
  a=[r for r in diags if r["version"]==version and r["backbone"]==b]
  n=sum(r["validation_rounds"] for r in a)
  dia={"validation_rounds":n,"snap_entities":sum(r["snap_entities_final"] for r in a),"snap_frames":sum(r["snap_frames_final"] for r in a),
       "group_scenes":sum((r.get("role_groups") or 0)>0 for r in a),"group_units":sum(r.get("role_groups") or 0 for r in a),
       "group_parts":sum(r.get("role_group_parts") or 0 for r in a)}
  for k in ("world_support","world_penetration","projection_diameter","projection_occlusion","projection_event_bandwidth","projection_subject_presence"):
   dia[k]={"failed_groups_count":sum(r[k] for r in a),"cases_with_error":sum(r[k]>0 for r in a),"groups_per_validation":ratio(sum(r[k] for r in a),n)}
  diag_summary[version+":"+b]=dia
focus=[]
for b in ("qwen","closed"):
 for case in ("vg_sample_0166","vg_sample_0082"):
  for v in ("full","no_ruler2"):
   k=(case,b,v,"h3")
   if k not in new:continue
   z={"case":case,"backbone":b,"variant":v}
   for tag,row in (("v1",old[k]),("v2",new[k])):
    e=Path(row["evaluation_receipt"]);r=(read(e).get("result") or {}) if e.is_file() else {}
    z[tag]={"score":row["score"],"pass":row["pass"],"dependency_correct":r.get("dependency_correct"),"question_count":r.get("question_count"),"accepted":row.get("accepted")}
   focus.append(z)
e0all={k:{"v1":V["e0_groups"].get(k),"v2":S["e0_groups"].get(k)} for k in S["e0_groups"]}
eden={}
for b in ("qwen","closed"):
 a=[p for p in paired if p["renderer"]=="edenlive" and p["backbone"]==b]
 z=[p for p in a if p["score_delta"] is not None]
 eden[b]={"v1":V["edenlive_groups"][b],"v2":S["edenlive_groups"][b],"paired_n":len(z),"paired_mean_delta":avg([p["score_delta"] for p in z])}
cal={}
for group in ("all","qwen","closed","VGIF","PhyGen"):
 cal[group]={k:{"v1":V["correlations"][group][k],"v2":S["correlations"][group][k]} for k in ("both_pass","world_score","projection_margin","joint_margin")}
S["v1_v2"]={"evolution":evolution,"paired_rows":paired,"e0":e0all,"edenlive":eden,"correlations":cal,"focus_vgif":focus,
 "v1_diagnosis_sha256":sha(R/"v1_root_cause_audit.json"),"v1_qwen_vgif_format":A["qwen_vgif_format_counts"],"v2_qwen_vgif_format":fmt_new,"v2_qwen_vgif_rows":frows,
 "diagnostics_full_assertion_groups":diag_summary}
write(R/"p4_5_summary.json",S)
write(R/"p4_5_evolution.json",S["v1_v2"])
md=["","## v1 → v2：配对演进与三个根因复盘","",
 "### v1 原始证据（未改动 P4）",
 f"- Qwen VGIF：6/10 修补因长度截断耗尽重试，另2/10 有非法补丁；3/10 初始输出失败（与修补失败有重叠）。{A['qwen_vgif_format_counts']['invalid_json_diagnostic']}/10 曾出现 invalid_json 诊断。8/10 至少1次修补调用/补丁失败。这不是8题全部不可执行。",
 "- v1 编译器确实已有 48px/12f 线性截断；不能把根因归结为无上限。原始诊断明确存在针对粒子、微件、门框与容器的单体硬约束和近似包围盒误报。闭源 projection margin 的 τ-b 为 -0.318；同初始 Qwen DOMINO Full 9/18、0.625，对照 no_ruler2 18/18、0.850。支持过约束假设，但不证明所有分数差都是该机制造成。",
 "- v2 用通用角色+group并集，硬下限32px/8f，非声明遮挡>90%，64px/16f smoothstep饱和；soft目标不触发修补。世界尺采用动态AABB贴地/支撑与真正接触事件配对豁免，液体由非固体属性标注；25%最小边长深度仅是近似。",
 "- v2 Qwen使用原生结构化JSON grammar、稳定ID typed edits（不用任意JSON Pointer）、修补思考512 token。保留每条失败回执，不重抽有效结果。所有自变量为通用机制、没有按题特化。",
 "","### 20-Pilot 逐组演进",
 "| Backbone | Benchmark | v1 有效/计划 | v2 有效/计划 | v1均分 | v2均分 | 同题Δ (n) | v1严过 | v2严过 | v1双尺 | v2双尺 | Coding v1/v2× |",
 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for b,items in evolution.items():
 for bench,d in items.items():
  n=d["planned"]
  md.append(f"| {b} | {bench} | {d['v1_valid']}/{n} | {d['v2_valid']}/{n} | {fmt(d['v1_mean'])} | {fmt(d['v2_mean'])} | {fmt(d['paired_mean_delta'])} ({d['paired_n']}) | {d['v1_pass']}/{n} | {d['v2_pass']}/{n} | {d['v1_dual_pass']}/{n} | {d['v2_dual_pass']}/{n} | {fmt(d['paired_cost']['coding_seconds']['v1_over_v2'],2)} |")
md += ["","### Qwen VGIF 格式实际失败统计（题数/10）","",
 "| 诊断 | v1 | v2 |","|---|---:|---:|"]
for k in fkeys:md.append(f"| {k} | {A['qwen_vgif_format_counts'][k]}/10 | {fmt_new[k]}/10 |")
md += [f"实际 v2 VGIF Full 请求长度截断尝试数：{fmt_new['all_llm_length_attempts']}；已完成响应 grammar/schema 违规数：{fmt_new['complete_shape_violations']}。v1 将初始/传输/非法补丁混为invalid_json，v2分类，因此原始invalid_json标签不能单独作为修复成功证据。","",
 "### 全量世界/投影断言失败次数（所有实际验证，组级）","",
 "| Version:Backbone | 验证轮 | Support错误组 | Penetration错误组 | Diameter错误组 | Event bandwidth错误组 | Groups场景 | 自动贴地实体 |",
 "|---|---:|---:|---:|---:|---:|---:|---:|"]
for k,d in diag_summary.items():
 md.append(f"| {k} | {d['validation_rounds']} | {d['world_support']['failed_groups_count']} | {d['world_penetration']['failed_groups_count']} | {d['projection_diameter']['failed_groups_count']} | {d['projection_event_bandwidth']['failed_groups_count']} | {d['group_scenes']} | {d['snap_entities']} |")
md += ["组计数在 v2 被合并，不能直接等同于真实视觉错误，另存同题是否发生与每轮失败率。","",
 "### 关键案例（官方问题不回流Coding）","",
 "| Case | Backbone | Variant | v1 score / DAG | v2 score / DAG | v1 strict | v2 strict |",
 "|---|---|---|---|---|---|---|"]
for z in focus:
 v1=z["v1"];v2=z["v2"]
 md.append(f"| {z['case']} | {z['backbone']} | {z['variant']} | {fmt(v1['score'])} / {fmt(v1['dependency_correct'])}/{fmt(v1['question_count'])} | {fmt(v2['score'])} / {fmt(v2['dependency_correct'])}/{fmt(v2['question_count'])} | {fmt(v1['pass'])} | {fmt(v2['pass'])} |")
md += ["","### 同一4-E0：旧版与全部基线并列","",
 "| Method | Backbone | v1 有效 | v1 H3分 | v2/冻结基线 有效 | H3分 | Coding s | Input K | Output K | Reasoning K |",
 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
for k,g in e0all.items():
 oldg=g["v1"] if k.startswith("ours:") else None
 d=g["v2"];method,b=k.split(":") if ":" in k else (k,"none");tok=d["mean_known_coding_tokens"]
 md.append("| "+" | ".join([method,b,f"{oldg['valid']}/4" if oldg else "—",fmt(oldg["mean_score"]) if oldg else "—",f"{d['valid']}/4",fmt(d["mean_score"]),fmt(d["mean_coding_seconds"],1),*[fmt(tok[f]/1000,1) if tok[f] is not None else "—" for f in ("input_tokens","output_tokens","reasoning_tokens")]])+" |")
md += ["","### 双尺校准演进（真实最终H3; τ-b / ρ，非因果）","",
 "| Group | Metric | v1 n | v1 τ | v1 ρ | v2 n | v2 τ | v2 ρ |",
 "|---|---|---:|---:|---:|---:|---:|---:|"]
for b,t in cal.items():
 for k,d in t.items():
  a=d["v1"];c=d["v2"]
  md.append(f"| {b} | {k} | {a['n']} | {fmt(a['kendall_tau_b'])} | {fmt(a['spearman_rho'])} | {c['n']} | {fmt(c['kendall_tau_b'])} | {fmt(c['spearman_rho'])} |")
md += ["","### 跨渲染器进化","", "| Backbone | v1 Eden n/4 | v1 mean | v2 Eden n/4 | v2 mean | paired Δ (n) |","|---|---:|---:|---:|---:|---:|"]
for b,d in eden.items():
 a=d["v1"];c=d["v2"];md.append(f"| {b} | {a['valid']}/4 | {fmt(a['mean_score'])} | {c['valid']}/4 | {fmt(c['mean_score'])} | {fmt(d['paired_mean_delta'])} ({d['paired_n']}) |")
md += ["","这些题在 v1 已被观察并用于发现根因，因此 P4.5 是冻结同题的工程迭代而非独立holdout。正相关、严格通过提升及效率是待检验目标，不能由机制设计直接推断；小样本、相同seed及VLM适配都保留。","","完整配对表：reports/p4_5_evolution.csv；原始全断言审计：reports/p4_5_diagnostic_comparison.csv；诊断根因：reports/v1_root_cause_audit.json。"]
p=R/"p4_5_report.md";oldmd=p.read_text().split("\n## v1 → v2：",1)[0].rstrip();p.write_text(oldmd+"\n"+"\n".join(md)+"\n")
print(json.dumps({"evolution":{b:x["all"] for b,x in evolution.items()},"format":fmt_new,"focus":focus},ensure_ascii=False,indent=2))
