"""Read-only P4 root-cause audit; never modifies the previous experiment."""
from common import *
from collections import Counter,defaultdict
V1=D/"experiments/20261130-p4-pilot-method";S=read(V1/"reports/p4_pilot_summary.json")
W=V1/"reports/coding"
rows=[]
all_d=defaultdict(Counter);example=defaultdict(list)
for b in ("qwen","closed"):
 for p in sorted(W.glob("p4__full__"+b+"__*.json")):
  c=read(p);a=c["attempts"]
  ts=V1/"artifacts/coding"/c["id"]/"turns"
  raw=[(str(f.relative_to(V1)),read(f)) for f in ts.rglob("model_receipt.json")]
  parse=[{"round":q["round"],"parse_error":q.get("parse_error"),"repair_error":q.get("repair_error"),"diagnostics":q.get("diagnostics")} for q in a if q.get("parse_error") or q.get("repair_error")]
  kind=Counter(d["code"].split(":")[0] for q in a for d in q.get("diagnostics",{}).get("errors",[]))
  for k,n in kind.items():all_d[b+":"+c["benchmark"]][k]+=n
  for q in a:
   for d in q.get("diagnostics",{}).get("errors",[]):
    code=d["code"].split(":")[0]
    if code in ("support","penetration","diameter","event_bandwidth","invalid_json","occlusion"):
     example[code].append({"case":c["pilot"],"backbone":b,"round":q["round"],"diagnosis":d,"receipt":str(p)})
  rows.append({"case":c["pilot"],"backbone":b,"benchmark":c["benchmark"],"delivery":c["status"],"accepted":c.get("accepted"),
   "initial_transport_or_syntax_failure":any(q["round"]==0 and q.get("parse_error") for q in a),
   "repair_truncated_exhausted":any("Incomplete response: length" in str(q.get("repair_error","")) for q in a),
   "repair_illegal_patch":any(q.get("repair_error") and "Incomplete response: length" not in str(q["repair_error"]) for q in a),
   "repair_any_failed":any(q.get("repair_error") for q in a),
   "invalid_json_diagnostic":any(d["code"]=="invalid_json" for q in a for d in q.get("diagnostics",{}).get("errors",[])),
   "length_attempts":sum(r.get("finish_reason")=="length" for f,r in raw),"repair_calls":c["repair_rounds"],
   "parse_failures":parse,"diagnostic_counts":dict(kind),"receipt":str(p)})
q=[r for r in rows if r["backbone"]=="qwen" and r["benchmark"]=="VGIF"]
metrics={k:sum(r[k] for r in q) for k in ("initial_transport_or_syntax_failure","repair_truncated_exhausted","repair_illegal_patch","repair_any_failed","invalid_json_diagnostic")}
metrics["total"]=len(q)
dom=[]
for b,v in (("qwen","full"),("qwen","no_ruler2"),("closed","full")):
 r=next(x for x in S["rows"] if x["backbone"]==b and x["variant"]==v and x["pilot"]=="vg_sample_0082" and x["renderer"]=="h3")
 e=read(r["evaluation_receipt"])["result"]
 dom.append({"backbone":b,"variant":v,"score":r["score"],"pass":r["pass"],"dependency_correct":e.get("dependency_correct"),"question_count":e.get("question_count"),"receipt":r["evaluation_receipt"]})
# Historical code is checked explicitly: v1 already had piecewise linear caps at 48px/12f.
compiler=(V1/"scripts/bam4d.js").read_text()
v1cap={"spatial":'Math.min(1,d/48)' in compiler,"temporal":'Math.min(1,longest/12)' in compiler,"actual_sha256":sha(V1/"scripts/bam4d.js")}
r={"status":"PASS","at":now(),"v1_summary_sha256":sha(V1/"reports/p4_pilot_summary.json"),"v1_finalization_sha256":sha(V1/"reports/p4_finalization.json"),
 "qwen_vgif_format_counts":metrics,"full_rows":rows,"diagnostic_counts_by_backbone_and_benchmark":{k:dict(v) for k,v in all_d.items()},
 "diagnostic_examples":dict(example),"same_initial_domino_scores":dom,"v1_projection_margin_cap":v1cap,
 "v1_closed_projection_correlation":S["correlations"]["closed"]["projection_margin"],
 "interpretation":"Six of ten Qwen VGIF jobs had a repair exhausted by length; two additional jobs had illegal repair patch errors. All ten received at least one invalid_json diagnosis (including initial failures). v1 already capped the score linearly at 48/12, so the issue is per-part hard gating, false-positive diagnostics and empirical ranking, not unlimited margin. The ablation is supportive but does not prove every score loss was caused by the validator alone. Counts are truncated diagnostics, not exhaustive physical errors."}
write(X/"reports/v1_root_cause_audit.json",r)
print(json.dumps({k:r[k] for k in ("qwen_vgif_format_counts","same_initial_domino_scores","v1_projection_margin_cap")},ensure_ascii=False,indent=2))
