from common import *
import re,collections
path=X/"configs/pilot_20_manifest.json"
assert not path.exists(),"Manifest already frozen"
p2=read(P2/"reports/finalization.json");assert p2["status"]=="PASS"
vgfile=VG/"hf_snapshot/vgif_bench.jsonl";g=[json.loads(l) for l in vgfile.open() if l.strip()]
phdir=PH/"PhyGenBench";phy=read(phdir/"prompts.json");single=read(phdir/"single_question.json");multi=read(phdir/"multi_question.json");video=read(phdir/"video_question.json")
assert len(g)==223 and len(phy)==len(single)==len(multi)==len(video)==160
assert len({v["sample_id"] for v in g})==223
def rank(id):return hashlib.sha256(("p3-pilot-42:"+id).encode()).hexdigest()
def diagnostic(q):
 t=q["question"].lower();typ=q.get("type")
 if re.search(r"occlud|behind|hidden|reappear|cover|reveal|obscur|uncover|visible again",t):return "occlusion_reappearance"
 if re.search(r"camera|shot|framing|perspective|lens|viewpoint|pan|dolly|track|glid|mirror|reflection",t):return "camera_view"
 if typ=="causal" or re.search(r"because|cause|result|collision|knock|hit|impact|toppl|trigger|spill|fall|wobbl",t):return "physical_causal"
 if typ in ("entity","attribute","location") or re.search(r"foreground|background|midground|left|right|arrang|position|relative",t):return "layout"
 return "action_state_other"
strata=[
("layered_layout","Foreground Midground Background Coordination",None),
("multi_actor_layout","Crowd and Multi-Agent Scene Blocking",None),
("camera_layered_traversal","Moving Camera Through Layered Space",None),
("camera_in_out","Indoor-to-Outdoor Transition",None),
("repeat_view_reflection","Mirror Reflection and Framing Composition",r"doorway again"),
("occlusion_reappearance","Melancholy Weather-Driven Mood",r"drapes over.+beam returns"),
("domino_chain","Multi-Object Collision Chain",r"domino"),
("force_transfer","Force Balance and Motion Transfer",None),
("fragile_causal_break","Fragile Object Breaking Process",None),
("return_persistent_state","Home Appliance Feature Presentation",r"returns to a charging dock")]
eligibility_exclusion=r"\b(heist|thief|gun|weapon|attack|assault|explosive|bomb|shoot at)\b"
rows=[];selection=[]
def persist(id,bench,stratum,entry,prompt,category,e0,source,index,diag=None):
 pp=X/"configs/pilot_prompts"/(id+".txt");pp.parent.mkdir(parents=True,exist_ok=True);pp.write_text(prompt,encoding="utf-8")
 ep=X/"configs/pilot_entries"/(id+".json");write(ep,entry)
 z={"id":id,"benchmark":bench,"stratum":stratum,"source_index":index,"category":category,"prompt":prompt,"prompt_path":str(pp),
    "prompt_sha256":sha(pp),"entry_path":str(ep),"entry_sha256":sha(ep),"source_file":str(source),"selection_rank":rank(id.replace("vg_","") if bench=="VGIF" else id),
    "e0":e0}
 if diag:z["question_diagnostic_tags"]=diag
 rows.append(z)
for s,category,pattern in strata:
 allcat=[v for v in g if v["domain_info"]["micro_domain"].split(" (")[0]==category]
 pool=[v for v in allcat if (not pattern or re.search(pattern,v["prompt"],re.I)) and not re.search(eligibility_exclusion,v["prompt"],re.I)]
 pool.sort(key=lambda v:rank(v["sample_id"]));assert pool
 r=pool[0];id="vg_"+r["sample_id"];qa=r["original_qa_pairs"]
 assert qa and r["st_dag"]["nodes"] and r["autorubric"]["dimensions"] and len({q["id"] for q in qa})==len(qa)
 persist(id,"VGIF",s,r,r["prompt"],r["domain_info"],s in ("camera_layered_traversal","domino_chain"),vgfile,r["index"],{q["id"]:diagnostic(q) for q in qa})
 selection.append({"benchmark":"VGIF","stratum":s,"micro_domain":category,"required_prompt_regex":pattern,"pool_ranked":[v["sample_id"] for v in pool],"excluded_from_category":[v["sample_id"] for v in allcat if v not in pool]})
for cat in ("Gravity","Buoyancy","Stress","Elasticity","Friction","Hardness","Reflection","Refraction","Melting","Color"):
 pool=[(i,r) for i,r in enumerate(phy) if r["sub_category"]==cat];pool.sort(key=lambda a:rank(f"phy_{a[0]+1:03d}"));assert pool
 i,r=pool[0];id=f"phy_{i+1:03d}"
 for x in (single[i],multi[i],video[i]):assert x["caption"]==r["caption"] and x["physical_laws"]==r["physical_laws"]
 entry={"prompt_entry":r,"single":single[i],"multi":multi[i],"video":video[i]}
 persist(id,"PhyGen",cat,entry,r["caption"],{k:r[k] for k in ("main_category","sub_category","physical_laws")},cat in ("Elasticity","Hardness"),phdir/"prompts.json",i)
 selection.append({"benchmark":"PhyGen","stratum":cat,"pool_ranked":[f"phy_{i+1:03d}" for i,r in pool]})
assert len(rows)==20 and sum(r["e0"] for r in rows)==4
def commit(p):return subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
data={"stage":"P3","frozen_at":now(),"p2_finalization_sha256":sha(P2/"reports/finalization.json"),
 "dataset_sources":{"VGIF":{"arxiv":"https://arxiv.org/abs/2607.13527","code":"https://github.com/PRIS-CV/VGIF-SCORE","code_commit":commit(VG),"hf":"https://huggingface.co/datasets/Notyourkev/VGIF-Bench","hf_revision":"91cff9e54017e152cf64f5ac0803636331a290e3","jsonl":str(vgfile),"sha256":sha(vgfile),"count":223},
 "PhyGen":{"arxiv":"https://arxiv.org/abs/2410.05363","code":"https://github.com/OpenGVLab/PhyGenBench","code_commit":commit(PH),"count":160,"files":{f:{"path":str(phdir/f),"sha256":sha(phdir/f)} for f in ("prompts.json","single_question.json","multi_question.json","video_question.json")}},
 "Coda":{"code":"https://github.com/FrankYang-17/Coda","commit":commit(D/"repos/Coda")}},
 "selection":{"seed":42,"rank":"ascending SHA256('p3-pilot-42:' + official sample ID or phy_NNN) within preselected task stratum; no model outputs/scores seen","eligibility_exclusion_regex":eligibility_exclusion,"strata":selection,
 "coverage_note":"Targeted structural/physical pilot, not a random representative estimate of all 223/160 cases. Official VGIF prompts do not specify a literal camera-away-and-back revisit in these strata; closest coverage is layered traversal, repeated doorway reflection, occlusion/beam reappearance, and robot return/persistent state; no invented official revisit prompt. Domino chain from VGIF; PhyGen collision via elasticity/hardness and lack-of-gravity stratum."},
 "generation":{"native_t2va":True,"model_root":str(D/"models/MiniMax-H3-ref2va"),"base_transformer":"transformer","seed":42,"width":960,"height":544,"fps":24,"frames":124,"updates":20,"scheduler_input_steps":21,"requested_seconds":5,
 "ref2va_e0":"same 20 updates, first 5 use proxy; native ref2va supports video-only references; attempt text-only base with no image. If zero-ref fallback unsupported, fixed same neutral reference for every coding condition, not per-task reference."},
 "evaluation":{"judge":"local Qwen3.8-27B, same for all videos; VGIF official QA dependency rounds and AutoRubric; PhyGenEval original questions/three stages, local Qwen substitution for original CLIP/VQAScore/GPT4o; not official leaderboard comparable",
 "vgif_primary_score":"released scoring.py mean(rating)/5 combined 0.5 objective + 0.5 subjective; paper equation (r-1)/4 also reported as secondary","vgif_operational_pass":"dependency-aware objective>=0.8 AND every official causal QA credited (if any) AND mean raw AutoRubric>=3.0; benchmark has no prescribed pass threshold",
 "phygen_primary_score":"released single/multi/video discrete scores 0..3, round(mean)/3 using one local evaluator instead of original two-model ensemble","phygen_operational_pass":"each of the three stage scores >=2 (adequate occurrence/order/naturalness); benchmark has no prescribed binary pass rule",
 "p_pass":"number of 20 first valid seed42 outputs meeting frozen operational pass rule /20; separate missing/technical failures if any; report Wilson intervals, rates by dataset, relaxed sensitivity separately; no resampling by score",
 "failure_categories":"VGIF direct node failures tagged by question semantics, dependency-blocked separate; PhyGen stage failure and law strata; aggregated case-level overlap allowed",
 "p4_decision_rule":"if primary pass <80%, recommend selective video-first verification/correction outer loop; otherwise leave direct-first default with a fallback. Pilot not population-level estimate."},
 "e0":{"ids":[r["id"] for r in rows if r["e0"]],"selection":"predeclared VGIF camera_layered_traversal and domino_chain; PhyGen elasticity and hardness. Crossed 4 x 2 methods x 2 backbones. No score-driven selection.","common_renderer":"H3 ref2va 20 updates, keep=5, condition reference policy identical. No evaluation metadata shown to coding agents."},
 "rows":rows}
write(path,data);print("FROZEN",len(rows),"e0",data["e0"]["ids"],"sha256",sha(path),flush=True)
