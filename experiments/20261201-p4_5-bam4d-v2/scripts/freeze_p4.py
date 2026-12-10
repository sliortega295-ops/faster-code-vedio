from common import *
import collections
V1=D/"experiments/20261130-p4-pilot-method"
assert read(V1/"reports/p4_finalization.json")["status"]=="PASS"
assert read(V1/"reports/p4_delivery_verification.json")["status"]=="PASS"
assert read(X/"reports/v1_root_cause_audit.json")["status"]=="PASS"
assert read(X/"reports/schema_cpu_smoke.json")["status"]=="PASS"
P3=D/"experiments/20261130-p3-baselines-e0"
M=read(P3/"configs/pilot_20_manifest.json")
assert sha(P3/"configs/pilot_20_manifest.json")==sha(X/"configs/pilot_20_manifest.json")=="84016e6ad92aaea4152b9e4f82074cd6e71b48668fe459a6998365293b422a89"
assert sha(P3/"configs/evaluation_adapter.json")==sha(X/"configs/evaluation_adapter.json")
assert sha(P3/"scripts/evaluate_p3.py")==sha(X/"scripts/evaluate_p3.py")
assert read(P3/"reports/p3_finalization.json")["status"]=="PASS"
a=read(P2/"reports/p2_e1_summary.json");assert a["status"]=="PASS";assert read(X/"reports/bam_smoke.json")["status"]=="PASS"
th={v["sweep"]:v for v in a["B"]["thresholds"] if v["model"]=="h3"}
assert th["spatial"]["minimum_tested_pass"]==32 and th["temporal"]["minimum_tested_pass"]==8
e0=M["e0"]["ids"];assert e0==["vg_sample_0166","vg_sample_0082","phy_028","phy_131"]
pils={r["id"]:r for r in M["rows"]};cs=[];rs=[]
def add(cid,backbone,variant):
 p=pils[cid];path=Path(p["prompt_path"]);assert sha(path)==p["prompt_sha256"]
 id=f"p45__{variant}__{backbone}__{cid}"
 c={"id":id,"pilot":cid,"benchmark":p["benchmark"],"backbone":backbone,"variant":variant,
 "prompt":path.read_text().strip(),"prompt_path":str(path),"prompt_sha256":p["prompt_sha256"],"seed":42,
 "initial_source":None if variant=="full" else f"p45__full__qwen__{cid}","e0":cid in e0}
 cs.append(c)
 for renderer in (["h3","edenlive"] if variant=="full" and cid in e0 else ["h3"]):
  rid=id if renderer=="h3" else id+"__eden"
  j={k:v for k,v in c.items() if k not in ("prompt","initial_source")}
  j.update(id=rid,coding_id=id,type="ref" if renderer=="h3" else "edenlive",renderer=renderer,steps=20 if renderer=="h3" else 4,keep=5 if renderer=="h3" else None,
    output=str(X/"artifacts/videos"/rid/"candidate.mp4"),coding_receipt=str(X/"reports/coding"/(id+".json")))
  rs.append(j)
# Stable E0-first ordering; frozen P3 IDs, no score-based sample selection.
ordered=e0+[r["id"] for r in M["rows"] if r["id"] not in e0]
for backbone in ("qwen","closed"):
 for cid in ordered:add(cid,backbone,"full")
for variant in ("no_ruler2","history"):
 for cid in e0:add(cid,"qwen",variant)
assert len(cs)==48 and len(rs)==56 and len({j["id"] for j in cs})==48 and len({j["id"] for j in rs})==56
assert sum(j["renderer"]=="h3" for j in rs)==48 and sum(j["renderer"]=="edenlive" for j in rs)==8
for j in rs:write(X/"configs/render_jobs"/(j["id"]+".json"),j)
write(X/"configs/coding_jobs.json",cs);write(X/"configs/render_jobs.json",rs)
for name in ("coding","runs","evaluation","qwen_services"):
 (X/"reports"/name).mkdir(exist_ok=True)
repos={}
for name in ("CodeVideoModel","EdenLive","MiniMax-H3","Coda"):
 p=D/"repos"/name
 commit=subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
 status=subprocess.check_output(["git","-C",str(p),"status","--porcelain"],text=True).strip()
 assert not status,(name,status)
 repos[name]={"commit":commit,"clean":True}
sources={str(p.relative_to(X)):sha(p) for p in sorted((X/"scripts").glob("*")) if p.is_file() and not p.name.startswith(("build_p4","augment_p4","qualitative_e0","finalize_p4"))}
sources.update({str(p.relative_to(X)):sha(p) for p in (X/"configs").glob("bam_*prompt.txt")})
sources["artifacts/vendor/three.module.js"]=sha(X/"artifacts/vendor/three.module.js")
protocol={"stage":"P4.5","frozen_at":now(),"method":"BAM-4D v2","pilot_manifest_sha256":sha(X/"configs/pilot_20_manifest.json"),
 "p3_finalization_sha256":sha(P3/"reports/p3_finalization.json"),"p2_summary_sha256":sha(P2/"reports/p2_e1_summary.json"),
 "p3_evaluation_script_sha256":sha(X/"scripts/evaluate_p3.py"),"evaluation_adapter_sha256":sha(X/"configs/evaluation_adapter.json"),
 "p3_baselines":{"pure":str(P3/"reports/p3_pass_rate_20.json"),"e0":str(P3/"reports/p3_e0_cost_accounting.json"),"pure_sha256":sha(P3/"reports/p3_pass_rate_20.json"),"e0_sha256":sha(P3/"reports/p3_e0_cost_accounting.json")},
 "v1_baseline":{"summary":str(V1/"reports/p4_pilot_summary.json"),"summary_sha256":sha(V1/"reports/p4_pilot_summary.json"),"report_sha256":sha(V1/"reports/p4_pilot_report.md"),"finalization_sha256":sha(V1/"reports/p4_finalization.json"),"delivery_sha256":sha(V1/"reports/p4_delivery_verification.json"),"diagnosis_sha256":sha(X/"reports/v1_root_cause_audit.json")},
 "compiler":{"source_lines":len((X/"scripts/bam4d.js").read_text().splitlines()),"only_primitives":True,"no_assets":True,"time":"seconds; 124 frames @24fps", "renderer":"Three.js CPU SwiftShader, MeshBasicMaterial, no shadow/PBR/texture","world_assertions":"finite transforms, per-frame grounded/rest_on world-bottom auto-snap except declared flight; AABB min overlap depth/min edge >.25 for noncontact rigid pairs; realized contact pairs, prop_or_portal and liquid exempt; hero frustum, event actual; approximate symbolic","projection_assertions":"all 124 native frame times; 480x272 offscreen Color-ID masks (source area x4), hero or shared group_id union equal-area diameter, raster union counted once even overlapping members, solo group silhouette for visibility, prop size/occlusion exempt; 16x16 source/4f time bins; continuous 8-frame evidence; smoothstep saturated at 64px/16f"},
 "thresholds":{"spatial_tested_min_px":32,"safe_px":48,"temporal_tested_min_frames":8,"safe_frames":12,"occlusion_max_inclusive":.90,"declared_occlusion_min":.85,"saturation_px":64,"saturation_frames":16,"soft_thresholds_never_gate":True,"noncontact_penetration_max_min_edge_fraction":.25,"p2_h3_brackets":th,"p2_quality_l1_delta":1.75,"p2_quality_l3_delta":4.75},
 "experiment_matrix":{"coding":48,"h3":48,"edenlive":8,"full_qwen":20,"full_closed":20,"no_ruler2":4,"history":4,"e0_ids":e0,"dedup_track1_track3":True,"eden_both_backbones":True},
 "coding_policy":{"initial":1,"max_repairs":3,"visual_call":"at most one four-frame coarse visual check upon first symbolic pass with remaining repair budget; may trigger next bounded repair; never recheck visual","early_stop":"first gate pass with no unrepaired visual warning, otherwise stop at budget and render chronological last compile-valid IR as explicitly unaccepted diagnostic fallback; no executable IR is FAIL","stateless":"fixed system schema plus {prompt,current_ir,diagnostics}; no accumulated history","history_ablation":"same initial, append all prior assistant responses and user repair payloads","no_ruler2_ablation":"same initial and prompt, no projection gate during repair; posthoc projection measured but excluded from method cost","ablation_initial":"exact Full Qwen initial response reused; count its actual usage once in standalone per-variant cost, mark reuse; no extra API call","diagnostics":"actual Qwen tokenizer <300 tokens for symbolic errors","symbolic_pass":"world AND projection; separate gate acceptance, executable delivery, benchmark pass","correlation":"Kendall tau-b and Spearman rho on realized H3 Full outputs, joint=(world grouped margin score+projection safe-margin score)/2, report per-backbone and dataset plus pooled; pass-constant groups undefined; ablations exploratory"},
  "qwen_coding":{"model":"qwen/qwen3.8-27b","seed":42,"initial":{"effort":"medium","thinking_token_budget":2048,"max_tokens":12288},"repair":{"effort":"low","thinking_token_budget":512,"max_tokens":8192},"temperature":1.0,"top_p":.95,"top_k":20,
 "response_format":"vLLM structured_outputs.json; exact typed schema for scene and stable-ID edits, disable_any_whitespace; schema semantic checks remain compiler",
 "transport":"incomplete length only -> explicit nonthinking max16384 identical messages/grammar; no resampling complete responses; bounded network retries; visual nonthinking structured max768",
 "patch":"atomic stable-ID update/add/remove; upsert optional fields, idempotent unset, typed palette and existing target enums; full corrected scene allowed; no arbitrary pointer indexing"},
 "closed":{"model":"gpt-6.2-astra","effort":"xhigh","transport":"P3 direct isolated local codex exec --json, new runtime each call, native tools/web/memory disabled, no project mounts; no credential gateway"},
 "h3":{"checkpoint":str(D/"models/MiniMax-H3-ref2va"),"seed":42,"updates":20,"keep":5,"video_only":True,"prompt":"original plus deterministic semantic color legend; no reference image","no_video_first":True},
 "edenlive":{"checkpoint":str(D/"models/EdenLive"),"config":"wan22_5b_720p_few_step.yaml","seed":42,"steps":4,"cover":"decoded first frame of same proxy; native architecture requires first-frame input, no outside reference","prompt":"same augmentation; original benchmark questions only for final judge"},
 "gpu_policy":"single-card only, fresh nvidia-smi idle check per launch, three identical local Qwen replicas for concurrent coding/judge, remaining cards all available to ready render jobs; expand judge replicas when rendering queue drained; stop only own processes",
 "repos":repos,"sources":sources,"jobs_sha256":sha(X/"configs/coding_jobs.json"),"render_jobs_sha256":sha(X/"configs/render_jobs.json"),"smoke_sha256":sha(X/"reports/bam_smoke.json"),"schema_cpu_smoke_sha256":sha(X/"reports/schema_cpu_smoke.json")}
f=X/"configs/p4_5_protocol.json";assert not f.exists(),"protocol already frozen; do not overwrite"
write(f,protocol)
print("Frozen",len(cs),len(rs),"compiler lines",protocol["compiler"]["source_lines"],sha(f),flush=True)
