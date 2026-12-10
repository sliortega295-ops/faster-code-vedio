"""Disjoint pre-generation sample. No model, no scores, no selection override."""
from common import *
import ast,re,random,collections,shutil
BASE=X.parent;P5=BASE/"20261201-p5-video-first-holdout";P15=BASE/"20261207-p15-v42-beat-cvm"
CATEGORIES=(("spatial","spatial_relationships","3_spatial_relationship.txt"),("motion","motion_binding","4_motion_binding.txt"),("count","generative_numeracy","7_numeracy.txt"))
ID=re.compile(r"(?<![A-Za-z0-9])tc_(?:spatial|motion|count)_\d{4}(?!\d)")
ID_FIELDS={"id","pilot","case","task","job","source_job","sample_id","case_id","task_id","source_id","pilot_id"}
PROMPT_FIELDS={"prompt","original_prompt","text_prompt","user_prompt","original_prompt_text","scene_prompt"}
SOURCE=N="";S=20261207
def setup_predicates():
    src=P5/"scripts/freeze_p5.py";h=sha(src)
    out=X/"configs/frozen_protocols/freeze_p5.py";out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,out);assert sha(out)==h
    tree=ast.parse(src.read_text());sel=[]
    for n in tree.body:
        if isinstance(n,ast.FunctionDef) and n.name in ("norm","counts"):sel.append(n)
        elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="bad" for t in n.targets):sel.append(n)
        elif isinstance(n,ast.For) and any(isinstance(z,ast.Call) and isinstance(z.func,ast.Name) and z.func.id=="tcselect" for z in ast.walk(n)):sel.append(n)
    rules=collections.defaultdict(list)
    def register(category,prefix,stratum,pred):
        rules[category].append((prefix,stratum,pred))
    env={"tcselect":register,"re":re}
    # Execute only the pure predicate definitions/registration loops from the
    # exact trusted P5 source; never import its dataset/experiment writer.
    exec(compile(ast.Module(body=sel,type_ignores=[]),str(src),"exec"),env)
    assert {k:len(v) for k,v in rules.items()}=={"spatial_relationships":4,"motion_binding":4,"generative_numeracy":4}
    return src,h,env["norm"],env["bad"],rules,[ast.get_source_segment(src.read_text(),n) for n in sel]
def prior_inventory(norm):
    tex=collections.defaultdict(set);nor=collections.defaultdict(set);ids=collections.defaultdict(set);sources={};stages={}
    def H(t):return hashlib.sha256(t.encode("utf-8")).hexdigest()
    def add_txt(t,p):
        if isinstance(t,str) and t.strip():
            tex[H(t)].add(str(p));nor[H(norm(t))].add(str(p))
            if t!=t.strip():tex[H(t.strip())].add(str(p))
    def add_ids(t,p):
        if isinstance(t,str):
            for v in ID.findall(t):ids[v].add(str(p))
    def pin(p):
        p=Path(p)
        if str(p) not in sources:sources[str(p)]={"sha256":sha(p),"bytes":p.stat().st_size}
    def path_prompt(v,owner):
        if not isinstance(v,str) or not v: return
        q=Path(v);q=q if q.is_absolute() else (owner.parent/q)
        if q.name in {x[2] for x in CATEGORIES}:return # never treat whole pool as a task
        if q.is_file() and q.suffix==".txt" and q.stat().st_size<=1000000 and q.resolve().is_relative_to(D):
            pin(q);add_txt(q.read_text(encoding="utf-8"),q);add_ids(str(q),q)
    def walk(z,p):
        if isinstance(z,list):
            for v in z:
                if isinstance(v,(list,dict)):walk(v,p)
        elif isinstance(z,dict):
            for k,v in z.items():
                if k in ID_FIELDS:add_ids(v,p)
                if k in PROMPT_FIELDS:add_txt(v,p)
                if k in ("prompt_path","prompt_file"):path_prompt(v,p)
                if isinstance(v,(dict,list)):walk(v,p)
            # If a historical manifest identifies an official TC metadata row,
            # preserve the line-index identity even if textual prompt changed.
            cat=z.get("category");idx=z.get("source_index")
            for prefix,category,_ in CATEGORIES:
                if cat==category and type(idx) is int and 0<=idx<200:ids[f"tc_{prefix}_{idx+1:04}"].add(str(p))
    for d in sorted(BASE.iterdir()):
        if not d.is_dir() or d==X:continue
        if not re.match(r"^\d{8}-p\d",d.name):continue
        cnt=0;bad=[];cf=d/"configs"
        files=sorted(cf.rglob("*.json"))+sorted(cf.rglob("*.txt")) if cf.exists() else []
        # Actual materialized task prompt files, not generated conversation
        # contents or entire source dataset eligibility pools.
        ar=d/"artifacts"
        if ar.exists():
            for dirpath,dirs,names in os.walk(ar,followlinks=False):
                dirs[:]=[x for x in dirs if x not in ("cache","tmp","__pycache__","private_endpoints","node_modules",".p3_tmp","vendor","render_evidence","turns","frames","logs","models","snapshots")]
                for name in ("prompt.txt","prompt.json"):
                    if name in names:files.append(Path(dirpath)/name)
        for p in sorted(set(files)):
            if not p.is_file() or p.is_symlink():continue
            rel=str(p.relative_to(d))
            if any(x in rel for x in ("qwen_endpoint","private_endpoints","reservation","local_history_admission")):continue
            if p.suffix==".txt" and "prompt" not in rel.lower():continue
            pin(p);cnt+=1;add_ids(p.name,p)
            try:
                if p.suffix==".json":walk(read(p),p)
                else:add_txt(p.read_text(encoding="utf-8"),p)
            except (UnicodeError,ValueError,OSError) as e:bad.append((rel,str(e)))
        # No silent parse errors: historical exclusion must be auditable.
        assert not bad,(d.name,bad[:10])
        stages[d.name]={"files_scanned":cnt,"prompt_files_and_manifest_rows":True}
    expected={r["id"] for r in read(P15/"configs/p15_manifest.json")["cases"] if r["difficulty"]=="Medium"}
    p5={r["id"] for r in read(P5/"configs/p5_manifest.json")["rows"] if r["difficulty"]=="Medium"}
    assert len(expected)==len(p5)==12 and expected<=set(ids) and p5<=set(ids)
    result={"status":"PASS","at":now(),"stages":stages,"prior_exact_prompt_hashes":{k:sorted(v) for k,v in tex.items()},"prior_norm_prompt_hashes":{k:sorted(v) for k,v in nor.items()},"prior_tc_ids":{k:sorted(v) for k,v in ids.items()},"source_files":sources,"p15_dev12_excluded":sorted(expected),"p5_medium12_excluded":sorted(p5),"basis":"All prior stage configs (selected manifest/job/entry records and materialized prompts), plus task-local prompt.txt/json. Eligibility candidate pool ID lists are not treated as used; all actual selected/pre-registered rows are excluded."}
    write(X/"reports/holdout12_exclusion_index.json",result)
    return tex,nor,ids,result
def evaluator_spec_ok(category,e):
    if category=="spatial_relationships":return all(isinstance(e[k],str) and e[k].strip() for k in ("object_1","object_2")) and e["spatial"] in ("left","right","above","below")
    if category=="motion_binding":return isinstance(e["object_1"],str) and bool(e["object_1"].strip()) and e["d_1"] in ("left","right","up","down") and (not e["object_2"] or isinstance(e["object_2"],str) and e["d_2"] in ("left","right","up","down"))
    labels=[x.strip() for x in e["objects"].split(",")];nums=[int(x.strip()) for x in e["numbers"].split(",")]
    return bool(labels) and len(labels)==len(nums) and all(labels) and all(n>0 for n in nums)
def main():
    f=X/"reports/v42_freeze_verification.json";z=read(f);assert z["status"]=="PASS" and z["before_any_holdout_pool_read"]
    assert not (X/"configs/holdout12_manifest.json").exists(),"already frozen: no sampling again"
    src,src_h,norm,bad,rules,pred_source=setup_predicates()
    tex,nor,ids,old=prior_inventory(norm)
    H=lambda s:hashlib.sha256(s.encode("utf-8")).hexdigest()
    contract={"status":"FROZEN_BEFORE_POOL_READ","at":now(),"v42_freeze_sha256":sha(f),"historical_exclusion_sha256":sha(X/"reports/holdout12_exclusion_index.json"),"frozen_p5_source":str(src),"frozen_p5_source_sha256":src_h,"exact_predicate_registration_source":pred_source,"rule":"Union of the four original P5 objective strata predicates within each category; original P5 safety-regex eligibility; exclude prior exact text, P5-normalized text and canonical 1-based line ID; no score-based or shape/content filters. Text/meta line identity must match under the original P5 norm; preserve exact pool text, exclude only unmatchable evaluator specs (official punctuation differences do not alter semantics).","shuffle":"For each category separately, start sorted by source line index, random.Random(20261207).shuffle, take first four; no manual substitution.","seed":S,"categories":CATEGORIES}
    write(X/"configs/holdout_sampling_contract.json",contract)
    rows=[];audit=[];TC=D/"datasets/T2V-CompBench"
    for prefix,category,filename in CATEGORIES:
        source=TC/"prompts"/filename;meta=TC/"meta_data"/(category+".json")
        lines=source.read_text(encoding="utf-8").splitlines();ent=read(meta)
        assert len(lines)==len(ent)==200,(filename,len(lines),len(ent))
        # The text pool is the user's exact source; independent official
        # metadata must correspond by source index, not a hand-picked join.
        mism=[i+1 for i,(l,e) in enumerate(zip(lines,ent)) if l.strip()!=e["prompt"].strip()]
        unmatched=[i+1 for i,(l,e) in enumerate(zip(lines,ent)) if norm(l)!=norm(e["prompt"])]
        # Same line index, exact frozen P5 normalized-string equivalence for
        # punctuation differences. One actual mismatched spelling is not
        # manually edited or assigned a different official evaluation spec.
        assert all(i in mism for i in unmatched)
        pool=[];ex=[]
        for i,(line,e) in enumerate(zip(lines,ent)):
            p=line.strip();rid=f"tc_{prefix}_{i+1:04}"
            reasons=[]
            if i+1 in unmatched:reasons.append("official_pool_meta_normalized_text_unmatched")
            if rid in ids:reasons.append("prior_line_id")
            if H(p) in tex or H(e["prompt"]) in tex:reasons.append("prior_exact")
            if H(norm(p)) in nor:reasons.append("prior_normalized")
            if re.search(bad,p,re.I):reasons.append("P5_safety_exclusion")
            strata=[s for _,s,fn in rules[category] if fn(e)]
            if not strata:reasons.append("not_in_frozen_P5_objective_strata_union")
            if strata:assert evaluator_spec_ok(category,e),(rid,"official metadata not executable by frozen evaluator")
            if reasons:ex.append({"id":rid,"reason":reasons});continue
            pool.append((i,p,e,strata))
        original_eligible=[f"tc_{prefix}_{x[0]+1:04}" for x in pool]
        rng=random.Random(S);rng.shuffle(pool);assert len(pool)>=4
        chosen=pool[:4];order=[f"tc_{prefix}_{x[0]+1:04}" for x in pool]
        for i,p,e,strata in chosen:
            rid=f"tc_{prefix}_{i+1:04}";assert rid not in ids and H(p) not in tex and H(norm(p)) not in nor
            assert norm(p)==norm(e["prompt"])
            pp=X/"configs/pilot_prompts"/(rid+".txt");pp.parent.mkdir(parents=True,exist_ok=True);pp.write_text(p,encoding="utf-8")
            ep=X/"configs/pilot_entries"/(rid+".json");write(ep,e)
            rows.append(dict(id=rid,difficulty="Medium",benchmark="T2V-CompBench",category=category,stratum=strata[0],p5_matching_strata=strata,source_file=str(source),source_sha256=sha(source),metadata_file=str(meta),metadata_sha256=sha(meta),source_index=i,line_index=i+1,prompt=p,prompt_path=str(pp),prompt_sha256=sha(pp),normalized_prompt_sha256=H(norm(p)),entry_path=str(ep),entry_sha256=sha(ep),parseability=True,prior_overlap=False,selection_position=order.index(rid)))
        audit.append({"category":category,"source":str(source),"source_sha256":sha(source),"meta":str(meta),"meta_sha256":sha(meta),"rows":len(lines),"line_alignment_pass_for_eligible":True,"exact_string_mismatch_lines":mism,"unmatched_normalized_lines":unmatched,"excluded":ex,"excluded_reason_counts":dict(collections.Counter(r for x in ex for r in x["reason"])),"eligible_in_source_order":original_eligible,"shuffled_eligible_ids":order,"chosen":order[:4]})
    prior=load(X/"reports/holdout12_sampling_admission_failure.json")
    for z in rows:
        if z["category"]=="spatial_relationships":assert prior["initial_spatial_prompt_sha256"][z["id"]]==z["prompt_sha256"]
    assert len(rows)==12 and len({r["id"] for r in rows})==12 and len({r["normalized_prompt_sha256"] for r in rows})==12
    assert all(sum(r["category"]==c for r in rows)==4 for _,c,_ in CATEGORIES)
    m={"stage":"P16","status":"FROZEN","frozen_at":now(),"seed":S,"render_seed":42,"strictly_unseen":True,"no_model_calls_before_freeze":True,"source_freeze_sha256":sha(f),"sampling_contract_sha256":sha(X/"configs/holdout_sampling_contract.json"),"prior_exclusion_sha256":sha(X/"reports/holdout12_exclusion_index.json"),"rows":rows}
    dest=X/"configs/holdout12_manifest.json";write(dest,m)
    q={"status":"PASS","at":now(),"manifest_path":str(dest),"manifest_sha256":sha(dest),"prior_stages_scanned":len(old["stages"]),"prior_files_hashed":len(old["source_files"]),"prior_tc_ids_count":len(ids),"prior_tc_ids":sorted(ids),"prior_exact_prompt_hash_count":len(tex),"prior_normalized_prompt_hash_count":len(nor),"overlap":{"id":0,"exact":0,"normalized":0},"parseability_pass":12,"selected_ids":[r["id"] for r in rows],"shuffle_seed":S,"pools":audit,"no_model_calls":True,"frozen_no_swaps":True,"frozen_p5_source_sha256":src_h,"historical_inventory_sha256":sha(X/"reports/holdout12_exclusion_index.json")}
    write(X/"reports/holdout12_sampling_receipt.json",q)
    print("P16 UNSEEN FROZEN",sha(dest),q["selected_ids"],"prior IDs",len(ids),"prior source records",q["prior_files_hashed"],flush=True)
if __name__=="__main__":main()
