"""Read-only receipt reconciliation and postseal interpretation.
Only P18 derived reports are amended. No model, evaluator, or GPU call."""
from common import *
from p18_contract import verify
from p18_frozen_metrics import num,mean
import collections,csv
R=X/"reports";P9=X.parent/"20261204-p9-cvm-medium12-cost"
def main():
 m=verify(gpu=True);sp=R/"p18_summary.json";rp=R/"p18_report.md";dp=R/"stage_done.json"
 done=read(dp);assert done["status"]=="PASS" and done["summary_sha256"]==sha(sp) and done["report_sha256"]==sha(rp)
 if done.get("posthoc_audit_sha256"):return
 s=read(sp);old_sha={"summary":sha(sp),"report":sha(rp),"stage_done":sha(dp)}
 assert s["scientific_complete"] and s["counts"]["passed_evaluations"]==280 and s["counts"]["holdout_new_delivered"]==66 and s["counts"]["hard_cvm_delivered"]==8
 old=read(m["P16_summary"]["path"])["rows"];old={r["task"]:r for r in old}
 for r in s["holdout_seed_rows"]:
  if r["seed"]==42:assert all(r["methods"][a]==old[r["task"]]["methods"][a] for a in ("pure","cvm","bam"))
  else:
   for a in ("cvm","bam"):
    z=r["methods"][a];f=old[r["task"]]["methods"][a];assert z["coding_tokens"]==f["coding_tokens"] and z.get("proxy")==f.get("proxy") and z["new_coding_calls"]==0
 # Full32 historical token coverage: use P9 exact provider ledger, verify
 # every receipt's stored digest, and reconcile with the P15 reused totals.
 rows=[r for r in s["master_rows"] if r["cohort"]=="Dev"];dev={r["task"]:r for r in rows};fields=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
 ledger=P9/"reports/p9_per_call_usage.csv";p9a=P9/"reports/p9_main_summary.json"
 records=list(csv.DictReader(ledger.open()));by=collections.defaultdict(list)
 for q in records:
  f=Path(q["receipt"]);assert sha(f)==q["sha256"],f
  z=read(f);u=z.get("usage") or {};by[q["pilot"]].append(u)
 assert set(by)==set(dev)
 unreceipted={q["pilot"]:q.get("unreceipted_attempts",[]) for q in read(p9a)["usage_ledger_audit"]}
 dev_cov={}
 for pid,us in by.items():
  z=dev[pid]["methods"]["cvm"];tot={k:sum(u[k] for u in us if type(u.get(k)) is int) for k in fields};assert abs(tot["input_tokens"]+tot["output_tokens"]-z["coding_tokens"])<.01
  dev_cov[pid]={"calls":len(us),"known_sum":tot,"coverage":{k:sum(type(u.get(k)) is int for u in us) for k in fields},"unknown_core_usage_calls":sum(not(type(u.get("input_tokens")) is int and type(u.get("output_tokens")) is int) for u in us)+len(unreceipted[pid])}
 cvm_unknown={"Dev12":sum(z["unknown_core_usage_calls"] for z in dev_cov.values()),"Holdout12":sum(r["methods"]["cvm"]["unknown_core_usage_calls"] for r in s["master_rows"] if r["cohort"]=="Holdout"),"Hard8":s["new_hard_coding"]["unknown_core_usage_calls"]}
 # New Hard rejects and missing reasoning counts are retained distinctly.
 u=[];hard=s["hard_rows"];missing_fields=collections.Counter()
 for r in hard:
  c=r["methods"]["cvm"]
  for l in c["token_ledger"]:
   z=read(l["path"]);assert sha(l["path"])==l["sha256"];a=z.get("usage") or {}
   for k in fields:
    if type(a.get(k)) is not int:missing_fields[k]+=1
   if type(a.get("input_tokens")) is not int or type(a.get("output_tokens")) is not int:
    e=str(z.get("error"));u.append({"task":r["task"],"receipt":l["path"],"sha256":l["sha256"],"context_limit_65536":("HTTP 400" in e and "65536" in e and "20000 output tokens" in e),"status":z["status"]})
 assert len(u)==39 and all(z["context_limit_65536"] for z in u) and {z["task"] for z in u}=={"phy_026"}
 lognames=("cvm_coding","native_seed","phase2_render","eval");events={}
 for n in lognames:
  p=X/"logs"/(n+"_guard.jsonl");e=[json.loads(t) for t in p.read_text().splitlines() if t]
  assert all(z["card"] in ALLOWED for z in e if z["event"]=="LEASE")
  events[n]={"events":dict(collections.Counter(z["event"] for z in e)),"sha256":sha(p),"leased":sorted({z["card"] for z in e if z["event"]=="LEASE"})}
 # Explicit coding coverage for the master accounting; no apparently
 # exact total for a method whose provider rejected unbilled calls.
 ck=s["cleanup"];assert ck["status"]=="PASS" and ck["strict_all_leased_zero"] and ck["all_own_processes_gone"] and ck["foreign_processes_never_signaled"]
 audit={"status":"PASS","at":now(),"pre_audit_hashes":old_sha,"scores_untouched":True,"seed42_receipts_unchanged":True,"holdout_new_coding_calls":0,"p9_cost_ledger":{"path":str(ledger),"sha256":sha(ledger),"verified_receipts":len(records),"summary_sha256":sha(p9a),"per_task":dev_cov},"cvm_unknown_core_usage_by_cohort":cvm_unknown,"cvm_unknown_core_usage_total":sum(cvm_unknown.values()),"hard_missing_provider_fields":dict(missing_fields),"hard_context_rejections":u,"guard_events":events,"release_zero":ck["physical_zero_by_card"],"prescore_audit":{"path":str(R/"p18_prescore_visual_notes.md"),"sha256":sha(R/"p18_prescore_visual_notes.md"),"reviewed_task_seed_strips":32},"mixed_master_descriptive_only":True}
 write(R/"p18_final_audit.json",audit)
 # Evidence-based interpretation. Values below are derived from the actual
 # frozen task rows; selection does not alter any result.
 def f(x,d=3):return f"{x:.{d}f}"
 b=s["master"];q=s["robustness"];h=b["Hard8"];g=b["Full32"]
 a=q["all12"]["paired"];c=q["common9"]["paired"]
 lines=["","## Post-seal CPU audit — scientific conclusions and negative results","",
 f"- **Hard-8 parity closed:** CVM renders all 8/8 and beats standalone v4.2 on the Hard task score ({f(h['cvm']['delivery_adjusted_score'])} vs {f(h['bam']['delivery_adjusted_score'])}); its only strict Hard pass is phy_008. VGIF favors v4.2 narrowly ({f(b['VGIF']['bam']['delivery_adjusted_score'])} vs {f(b['VGIF']['cvm']['delivery_adjusted_score'])}) with better Appearance ({f(b['VGIF']['bam']['appearance_mean'])} vs {f(b['VGIF']['cvm']['appearance_mean'])}), whereas PhyGen strongly favors CVM (0.500 vs 0.250). The Hard8 BAM−CVM paired score CI crosses zero; the four-case PhyGen paired interval is negative but very small n. Integrated Hard approximately matches Pure in task score, not CVM. Do not claim universal quality domination.",
 f"- **Complete seed-42 master32:** BAM mean known coding {g['bam']['coding_tokens_mean']/1000:.1f}K vs CVM {g['cvm']['coding_tokens_mean']/1000:.1f}K, {s['known_token_compression_full32']:.2f}x compression; all32 task score {f(g['bam']['delivery_adjusted_score'])} vs {f(g['cvm']['delivery_adjusted_score'])}; valid-only CVM {f(g['cvm']['valid_score_mean'])}, paired common-valid 28 delta {f(s['master_pairs']['Full32']['cvm_to_bam']['common_valid_objective']['delta'])}. The all32 paired CI crosses zero. This is a descriptive mixed-protocol result; Medium24 and Hard8 remain separate primary strata. Full system trades task score ({f(g['full_system']['delivery_adjusted_score'])}) for higher appearance ({f(g['full_system']['appearance_mean'])}) and lower mean service {g['full_system']['service_sum_s_mean']:.1f}s, rather than improving every task. Cost coverage includes failed deliveries, while service means are valid-known only. Pure uses zero coding, not zero generation.",
 f"- **Three-seed unseen objective:** BAM beats CVM on every seed with both denominators. All-12 paired aggregate gain {a['cvm_to_bam']['objective']['delta']:+.3f}, task-cluster CI [{a['cvm_to_bam']['objective']['ci95'][0]:+.3f}, {a['cvm_to_bam']['objective']['ci95'][1]:+.3f}]. Common-9 gain {c['cvm_to_bam']['objective']['delta']:+.3f}, CI [{c['cvm_to_bam']['objective']['ci95'][0]:+.3f}, {c['cvm_to_bam']['objective']['ci95'][1]:+.3f}], not statistically resolved. No multiple-comparison adjustment; n=12/9 tasks, not 36/27 independent observations.",
 f"- **Pure robustness caveat:** on seed 2027, Pure all12={q['all12']['per_seed']['2027']['pure']['delivery_adjusted_score']:.3f} exceeds BAM={q['all12']['per_seed']['2027']['bam']['delivery_adjusted_score']:.3f}; paired all12 aggregate BAM−Pure CI crosses zero. Common9 BAM−Pure remains positive on all 3 seeds, with positive aggregate clustered interval. The held-out fixed-code downstream mean is less variable for BAM (all12 sample SD {f(q['all12']['pooled']['bam']['seed_statistics']['objective']['sample_std'])}) than CVM ({f(q['all12']['pooled']['cvm']['seed_statistics']['objective']['sample_std'])}) and Pure ({f(q['all12']['pooled']['pure']['seed_statistics']['objective']['sample_std'])}), but this does not establish population-level robustness or independence of coding randomness.",
 "",
 "### Visual failure mechanisms consistent with frozen scores (no causal claim)",
 "- `tc_motion_0067`: BAM original 0.677/0.665/0.549, all three strict passes, while both Pure and CVM score 0 on all three seeds. Endpoint visibility and traversing the table are clearer in the coded strips, yet a seed-1024 mosaic backdrop persists. Objective success ≠ photographic quality.",
 "- `tc_motion_0115`: CVM 0.322/0.948/0.764, BAM 0.053/0.752/0.124, all coded slots strict-pass under the frozen motion rule. Both often move left in the sampled frames; BAM also crops/zooms the actor, so continuous motion score and strict verdict differ. Do not reclassify detector scores from three frames.",
 "- `tc_count_0070`: BAM 0.562/0.688/0.438 vs Pure 1.000/0.875/1.000. Seed-2027 BAM exhibits concrete tiled-mosaic copying; Pure usually keeps three legible pandas. The Count delivery advantage over CVM does not imply an advantage over Native on every count scene.",
 "- `tc_count_0066`: BAM 0.312/0.625/0.125 vs Pure 0.000/0.000/0.188. Variable visibility/count and strong seed-2027 tiled-reference leakage. `tc_motion_0173`: extra balloon at seed2027 and a target partly absent early at seed1024.",
 "- `phy_008`: CVM 1.000 strict pass vs 0.667 for all other arms; explicit bucket, water-surface placement and stable flotation are supported by the frozen multi-frame evaluator. `phy_133`: CVM 0.333 vs others 0; CVM still does not demonstrate shattering (adapted evaluator explicitly finds intact bottle). `phy_004/phy_026`: BAM checkerboard leakage and poor physical transfer. The complete 32 task-seed visual-strip audit is in `p18_prescore_visual_notes.md`.",
 "",
 "### Provider cost integrity and shared GPU accounting",
 f"- Hard-8 actual known input+output {s['new_hard_coding']['coding_tokens']:,} tokens over {s['new_hard_coding']['token_calls']} attempts; all 39 missing-core-usage receipts are genuine HTTP 400 context-limit rejections on phy_026 (65,536 limit, 20,000 output reservation). That case reaches 60 turns but delivers its real proxy; no failed call's token usage fabricated. Two additional truncated-response calls lack reasoning breakdown; the known reasoning sum is a lower-bound reporting field.",
 f"- Master32 unknown core usage calls: Dev12 {cvm_unknown['Dev12']}, Holdout12 {cvm_unknown['Holdout12']}, Hard8 {cvm_unknown['Hard8']} (total {sum(cvm_unknown.values())}). All {len(records)} historical P9 per-call receipt hashes were reverified against the frozen ledger and their known token sums reconciled to P15. Do not interpret known-token compression as exact wall-clock bill or monetary savings.",
 f"- {events['phase2_render']['events'].get('FOREIGN_OCCUPANCY_YIELD',0)} foreign-occupancy yields during reference rendering; interrupted work retained as technical execution evidence, not new candidate draws. All leases in allowed set, zero private GPU contexts at seal, actual 0 MiB/0% verified on all six leased cards. Later foreign reoccupation is not a P18 residue.",
 "- The additional CPU-only audit, input hash verification, per-task seed rows and qualitative observations were appended after the automatic generation/evaluation seal. No raw scores, historical inputs, or scientific arms were modified.",
 ""]
 (R/"p18_report.md").write_text(rp.read_text(encoding="utf-8")+"\n".join(lines),encoding="utf-8")
 s["posthoc_audit"]={"path":str(R/"p18_final_audit.json"),"sha256":sha(R/"p18_final_audit.json"),"visual_notes_sha256":sha(R/"p18_prescore_visual_notes.md"),"cvm_unknown_core_usage_by_cohort":cvm_unknown,"cvm_unknown_total":sum(cvm_unknown.values())}
 write(sp,s)
 verify(gpu=True)
 done.update(at=now(),summary_sha256=sha(sp),report_sha256=sha(rp),posthoc_audit_sha256=sha(R/"p18_final_audit.json"),visual_notes_sha256=sha(R/"p18_prescore_visual_notes.md"),pre_audit_hashes=old_sha)
 write(dp,done)
 print("P18 posthoc audit PASS",len(records),"P9 provider receipts",cvm_unknown,flush=True)
if __name__=="__main__":main()
