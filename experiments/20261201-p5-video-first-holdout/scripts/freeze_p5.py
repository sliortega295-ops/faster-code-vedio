from common import *
import re,shutil,collections
P3=D/"experiments/20261130-p3-baselines-e0"
P45=D/"experiments/20261201-p4_5-bam4d-v2"
TC=D/"datasets/T2V-CompBench"
CVB=D/"datasets/CodeVideoBench"
M=X/"configs/p5_manifest.json"
assert not M.exists(),"Selection already frozen"
assert read(P45/"reports/p4_5_finalization.json")["status"]=="PASS"
old=read(P3/"configs/pilot_20_manifest.json")["rows"]
old_ids={r["id"] for r in old}
def norm(s):return " ".join(re.findall(r"\w+",s.lower()))
old_text={norm(r["prompt"]) for r in old}
def rank(id):return hashlib.sha256(("p5-holdout-42:"+id).encode()).hexdigest()
bad=r"\b(heist|thief|gun|weapon|rifle|pistol|attack|assault|explosive|bomb|battlefield|sword|shoot at|martial arts|blood|kill)\b"
refs=r"(?:supplied|provided) (?:\w+[ -]){0,4}(?:video|image|reference|route|orbit)|(?:shown|in its own|in its) (?:in the )?reference|match the (?:motion )?video|match(?:ing)? the video.s|as in the reference|follow the supplied|reference image"
rows=[];audit=[]
def eligible(id,p):return id not in old_ids and norm(p) not in old_text and not re.search(bad,p,re.I)
def add(id,difficulty,benchmark,stratum,source,index,prompt,entry=None,category=None,tags=None):
 assert eligible(id,prompt)
 assert id not in [r["id"] for r in rows] and norm(prompt) not in [norm(r["prompt"]) for r in rows]
 pp=X/"configs/pilot_prompts"/(id+".txt");pp.parent.mkdir(parents=True,exist_ok=True);pp.write_text(prompt,encoding="utf-8")
 z=dict(id=id,difficulty=difficulty,benchmark=benchmark,stratum=stratum,source_file=str(source),source_index=index,source_sha256=sha(source),prompt=prompt,prompt_path=str(pp),prompt_sha256=sha(pp),category=category,selection_rank=rank(id))
 if entry is not None:
  ep=X/"configs/pilot_entries"/(id+".json");write(ep,entry);z.update(entry_path=str(ep),entry_sha256=sha(ep))
 if tags:z["question_diagnostic_tags"]=tags
 rows.append(z)
# Easy: independent text only; never open a CVB reference, proxy, or program.
excluded_cases={"product_cinematography_01","scene_world_editing_01_a","physical_grounding_01","robotics_simulation_01_a"}
cats=collections.defaultdict(list);excluded={}
for p in sorted((CVB/"Cases").glob("*/prompt.txt")):
 id=p.parent.name;text=p.read_text().strip();c=id.rsplit("_",2)[0] if re.search(r"_\d+_[ab]$",id) else id.rsplit("_",1)[0]
 if id in excluded_cases or not eligible("cvb_"+id,text) or re.search(refs,text,re.I):
  excluded[id]="previous P1/P2 case, safety, or prompt requires supplied external visual/route";continue
 cats[c].append((id,p,text))
cs=sorted(cats,key=lambda c:rank("cvb_category_"+c))[:4];assert len(cs)==4,dict(cats)
for c in cs:
 pool=sorted(cats[c],key=lambda q:rank("cvb_"+q[0]));id,p,t=pool[0]
 add("cvb_"+id,"Easy","CVB",c,p,None,t,category=c)
 audit.append(dict(stratum=c,pool=[q[0] for q in pool]))
# Medium: official V2 metadata. Two-dimensional spatial and direction tracking.
# The fourth bucket is numeracy, because official object interactions are MLLM-only.
def tcselect(file,prefix,stratum,cond):
 f=TC/"meta_data"/(file+".json");d=read(f);assert len(d)==200
 pool=sorted([(i,r) for i,r in enumerate(d) if cond(r) and eligible(f"tc_{prefix}_{i+1:04}",r["prompt"])],key=lambda z:rank(f"tc_{prefix}_{z[0]+1:04}"))
 assert pool,(file,stratum);i,r=pool[0];id=f"tc_{prefix}_{i+1:04}";add(id,"Medium","T2V-CompBench",stratum,f,i,r["prompt"],entry=r,category=file)
 audit.append(dict(stratum=stratum,pool=[f"tc_{prefix}_{j+1:04}" for j,_ in pool]))
for relation in ("left","right","above","below"):
 tcselect("spatial_relationships","spatial","spatial_"+relation,lambda r,rel=relation:r["spatial"]==rel)
for s,pred in (("motion_single_horizontal",lambda r:not r["object_2"] and r["d_1"] in ("left","right")),("motion_single_vertical",lambda r:not r["object_2"] and r["d_1"] in ("up","down")),("motion_dual_horizontal",lambda r:r["object_2"] and r["d_1"] in ("left","right")),("motion_dual_vertical",lambda r:r["object_2"] and r["d_1"] in ("up","down"))):
 tcselect("motion_binding","motion",s,pred)
def counts(r):return [int(x.strip()) for x in r["numbers"].split(",")]
for s,pred in (("count_single_2_3",lambda r:len(counts(r))==1 and 2<=counts(r)[0]<=3),("count_single_4_5",lambda r:len(counts(r))==1 and 4<=counts(r)[0]<=5),("count_dual_low",lambda r:len(counts(r))==2 and sum(counts(r))<=4),("count_dual_high",lambda r:len(counts(r))==2 and 5<=sum(counts(r))<=8)):
 tcselect("generative_numeracy","count",s,pred)
# Hard: new official IDs from four predeclared structural and physical strata.
def tag(q):
 t=q["question"].lower();typ=q.get("type")
 if re.search(r"occlud|behind|hidden|reappear|cover|reveal|obscur|uncover|visible again",t):return "occlusion_reappearance"
 if re.search(r"camera|shot|framing|perspective|lens|viewpoint|pan|dolly|track|glid|mirror|reflection",t):return "camera_view"
 if typ=="causal" or re.search(r"because|cause|result|collision|knock|hit|impact|toppl|trigger|spill|fall|wobbl",t):return "physical_causal"
 if typ in ("entity","attribute","location") or re.search(r"foreground|background|midground|left|right|arrang|position|relative",t):return "layout"
 return "action_state_other"
vgf=VG/"hf_snapshot/vgif_bench.jsonl";vg=[json.loads(l) for l in vgf.open() if l.strip()]
for s,c in (("layout","Foreground Midground Background Coordination"),("camera","Moving Camera Through Layered Space"),("occlusion_reflection","Mirror Reflection and Framing Composition"),("causal_interaction","Multi-Object Collision Chain")):
 pool=sorted([v for v in vg if v["domain_info"]["micro_domain"].split(" (")[0]==c and eligible("vg_"+v["sample_id"],v["prompt"])],key=lambda v:rank("vg_"+v["sample_id"]))
 assert pool,(s,c);r=pool[0];id="vg_"+r["sample_id"];assert r["original_qa_pairs"] and r["st_dag"]["nodes"]
 add(id,"Hard","VGIF",s,vgf,r["index"],r["prompt"],entry=r,category=r["domain_info"],tags={q["id"]:tag(q) for q in r["original_qa_pairs"]})
 audit.append(dict(stratum=s,pool=["vg_"+v["sample_id"] for v in pool]))
phdir=PH/"PhyGenBench";pfile=phdir/"prompts.json";phy=read(pfile);single=read(phdir/"single_question.json");multi=read(phdir/"multi_question.json");video=read(phdir/"video_question.json");explicit=read(phdir/"explicit_prompts.json")
for c in ("Gravity","Elasticity","Hardness","Buoyancy"):
 pool=sorted([(i,r) for i,r in enumerate(phy) if r["sub_category"]==c and eligible(f"phy_{i+1:03}",r["caption"])],key=lambda q:rank(f"phy_{q[0]+1:03}"))
 assert pool,c;i,r=pool[0];id=f"phy_{i+1:03}"
 for x in (single[i],multi[i],video[i]):assert x["caption"]==r["caption"] and x["physical_laws"]==r["physical_laws"]
 add(id,"Hard","PhyGen",c,pfile,i,r["caption"],entry=dict(prompt_entry=r,single=single[i],multi=multi[i],video=video[i]),category={k:r[k] for k in ("main_category","sub_category","physical_laws")})
 audit.append(dict(stratum=c,pool=[f"phy_{i+1:03}" for i,_ in pool]))
assert len(rows)==24 and collections.Counter(r["difficulty"] for r in rows)=={"Easy":4,"Medium":12,"Hard":8}
def commit(p):return subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip()
core=["scripts/bam4d.js","scripts/bam_schema.py","scripts/bam_runner.py","scripts/coding_driver.py","scripts/coding_model.py","configs/bam_schema_prompt.txt","configs/bam_visual_prompt.txt","artifacts/vendor/three.module.js"]
for p in core:assert sha(X/p)==sha(P45/p),p
d=dict(stage="P5",frozen_at=now(),selection=dict(seed=42,ranking="minimum SHA256('p5-holdout-42:'+ID) in predeclared strata, independent of scores",old_manifest_sha256=sha(P3/"configs/pilot_20_manifest.json"),old_ids=sorted(old_ids),old_overlap_ids=[],old_normalized_text_overlap=[],cvb_exclusions=excluded,eligibility_exclusion_regex=bad,external_reference_regex=refs,strata=audit,coverage_note="Operational strata, not empirically calibrated difficulty. Numeracy only in Medium quantity/interaction bucket: official object-interactions metric is MLLM; four numeracy prompts preserve non-VLM coverage. Spatial 2D only. Hard uses never-used official IDs and prompt hashes; no claim of pretrained-model nonexposure."),
 sources={"CVB":{"commit":commit(CVB),"prompt_only":True},"VGIF":{"commit":commit(VG),"data_sha256":sha(vgf)},"PhyGen":{"commit":commit(PH),"files":{p.name:sha(p) for p in (pfile,phdir/"single_question.json",phdir/"multi_question.json",phdir/"video_question.json",phdir/"explicit_prompts.json")}},"T2V-CompBench":{"commit":commit(TC),"branch":"V2","url":"https://github.com/KaiyueSun98/T2V-CompBench","arxiv":"https://arxiv.org/abs/2407.14505"}},
 generation={"seed":42,"updates":20,"scheduler_input_steps":21,"width":WIDTH,"height":HEIGHT,"fps":FPS,"frames":FRAMES,"pure":"native t2va, prompt alone","direct_spec":"video-only ref2va, keep=5, original text + unchanged BAM-4D color legend, no image; failure diff only coding", "core_source_hashes":{p:sha(X/p) for p in core},"p45_finalization_sha256":sha(P45/"reports/p4_5_finalization.json")},
 objective_policy={"implementation":"P5 adapted CompBench V2, not leaderboard-compatible: same DINO-tiny family HF conversion; SAM ViT-B first-frame masks + official bundled CoTracker3 scaled_offline sparse tracks in place of full DOT; 16 equally time-spaced frames; official-style spatial 2D and count formulas; foreground-background relative motion", "detector":"IDEA-Research/grounding-dino-tiny@a2bb814dd30d776dcf7e30523b00659f4f141c71","sam":"facebook/sam-vit-base@70c1a07f894ebb5b307fd9eaa97b9dfc16068f","tracker":"facebook/cotracker3@bf55ea50d4390e1820a267f131cd6587240fb2c5","detector_box_threshold_spatial_motion":0.35,"detector_box_threshold_count":0.4,"text_threshold":0.25,"nms_iou":0.9,"spatial_count_strict":"all specified relations/counts correct in >=12 of 16 frames", "motion_strict":"every target correct background-compensated axis direction, displacement >=3% frame axis, visible at first+last for >=8 sampled foreground tracks; background >=8 tracks; otherwise fail", "motion_score":"mean clipped abs(target-direction net displacement)/frame dimension, zero for absent, wrong-direction targets; report direction pass separately (not official leaderboard scaling)","gate":"Medium strict objective; no hidden QA labels; object labels/directions/counts all literal prompt facts","independence":"same detector for gate and final Medium primary pass; additionally independent prompt-only VLM score and pass"},
 evaluation={"gate":"Easy/Hard: prompt-only lightweight Qwen nonthinking, 16 chronological frames, conservative all critical prompt requirements met; no reference/official QA; failure evidence only <=200 Qwen tokens; technical failure fail closed with explicit marker","final_easy_medium":"independent prompt-only Qwen rubric content/layout/action-time/visual coherence each integer 0..4; normalized mean; VLM strict all >=3 and no critical mismatch; Medium strict primary objective. No official CVB reference used.","final_hard":"exact P4.5/P3 evaluate_p3.py adapted VGIF-Score + PhyGenEval, thresholds unchanged; isolated from coding and gates","missing":"all denominators fixed; missing output not passed, score null; complete-case mean and lower-bound zero imputation separate","video_first":"reuse same Pure seed42 video and gate for both backbones; passed -> no coding and no second H3; failed -> one new independent full BAM v2 coding call sequence with observed failure text; no official QA"},
 matrix={"logical_rows":120,"direct":48,"pure":24,"speculative":48,"physical_min":72,"physical_max":120}, rows=rows)
write(M,d);shutil.copyfile(M,X/"configs/pilot_20_manifest.json")
ad=read(P45/"configs/evaluation_adapter.json");ad["source_adapter_sha256"]=sha(P45/"configs/evaluation_adapter.json");ad["at"]=now();ad["pilot_manifest_sha256"]=sha(M);ad["phygen_explicit"]={}
for r in rows:
 if r["benchmark"]=="PhyGen":
  a=explicit[r["source_index"]];assert a["caption"]==r["prompt"];ad["phygen_explicit"][r["id"]]=a["explicit_caption"]
write(X/"configs/evaluation_adapter.json",ad)
jobs=[];coding=[]
for p in rows:
 for method,b in [("pure","none")]+[(m,b) for m in ("direct","spec") for b in ("qwen","closed")]:
  jid=f"p5__{method}__{b}__{p['id']}"
  j=dict(id=jid,pilot=p["id"],difficulty=p["difficulty"],benchmark=p["benchmark"],stratum=p["stratum"],method=method,backbone=b,type="pure" if method=="pure" else "ref",seed=42,steps=20,keep=0 if method=="pure" else 5,prompt_path=p["prompt_path"],prompt_sha256=p["prompt_sha256"],output=str(X/"artifacts/videos"/(jid+".mp4")),receipt=str(X/"reports/runs"/(jid+".json")))
  if method!="pure":
   j["coding_receipt"]=str(X/"reports/coding"/(jid+".json"))
   z={k:j[k] for k in ("id","pilot","difficulty","benchmark","method","backbone","prompt_path","prompt_sha256")};z.update(variant="full",prompt=p["prompt"]);coding.append(z)
  jobs.append(j)
write(X/"configs/render_jobs.json",jobs);write(X/"configs/coding_jobs.json",coding)
print("FROZEN",sha(M))
for r in rows:print(r["difficulty"],r["id"],r["stratum"],r["prompt"][:160])
