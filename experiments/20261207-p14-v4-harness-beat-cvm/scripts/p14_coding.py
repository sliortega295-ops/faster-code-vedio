"""Bounded v4 B4 CPU selection, zero-history repair, one current-preview audit.
No benchmark manifest/answer/score access. All Qwen requests billed, including
rejected candidates, compile errors and visual audit/repair.
"""
from common import *
from ir_v4 import *
from v4_prompts import *
from p14_transport import request,strict_json,accounting,TransportError,ModelError,media,payload,interrupted_result
import concurrent.futures as cf,fcntl,contextlib,collections,statistics
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens","total_tokens")
def root(row,version):return X/"artifacts/coding"/version/row["id"]
def path(row,version):return X/"reports/coding"/version/(row["id"]+".json")
def executable(v):return v.get("status")=="PASS" and v.get("compile_ok") is True
def diag_exception(e):
    d=e.diagnostic if isinstance(e,CompilerError) else {"code":"schema_or_model","message":str(e)[:240]}
    return {"errors":[d],"omitted":0}
def validation_rank(v):
    if not executable(v):return (0,0,0,0,0,-10000,0.,0.)
    dm=v.get("directional_measures",[])
    motion=sum(x["raw_signed_px"]>=x["direction_min_px"] and x["signed_px"]>=x["direction_min_px"] for x in dm)
    bad=sum(v.get(k,0) for k in ("world_failed","projection_failed","extended_failed","rgb_failed"))
    return (1,int(bool(v.get("gate_pass"))),int(bool(v.get("dual_pass"))),int(bool(v.get("world_pass")))+int(bool(v.get("projection_pass"))),motion,-bad,float(v.get("requirement_coverage",0)),float(v.get("safe_margin",0)))
def candidate_rank(c):
    return (*validation_rank(c.get("validation",{})),int(bool(c.get("plan_ok"))),int(bool(c.get("inventory_ok"))),-c.get("sample",0))
def visual_guard(old,new):
    # No loss of world/projection assertions, their joint pass, or previously
    # accepted explicit directional evidence. Reject unexecutable patches.
    reasons=[]
    if not executable(new):return False,["unexecutable"]
    if not executable(old):return True,[]
    for key,count in (("world_pass","world_failed"),("projection_pass","projection_failed")):
        if old.get(key) and not new.get(key):reasons.append(key+"_regressed")
        if new.get(count,0)>old.get(count,0):reasons.append(count+"_increased")
    if old.get("dual_pass") and not new.get("dual_pass"):reasons.append("dual_pass_regressed")
    if old.get("gate_pass") and not new.get("gate_pass"):reasons.append("accepted_gate_regressed")
    dirs={m["id"]:m for m in new.get("directional_measures",[])}
    for m in old.get("directional_measures",[]):
        if min(m["raw_signed_px"],m["signed_px"])<m["direction_min_px"]:continue
        n=dirs.get(m["id"])
        if not n or min(n["raw_signed_px"],n["signed_px"])<n["direction_min_px"]:reasons.append("direction_regressed:"+m["id"])
    return not reasons,reasons
@contextlib.contextmanager
def cpu_slot():
    folder=X/"logs/cpu_slots";folder.mkdir(parents=True,exist_ok=True);files=[(folder/f"{i}.lock").open("a") for i in range(8)];got=None
    try:
        while got is None:
            for f in files:
                try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);got=f;break
                except BlockingIOError:pass
            if got is None:time.sleep(.18)
        yield
    finally:
        for f in files:f.close()
def cpu(script,args,log):
    with cpu_slot():
        with Path(log).open("a") as o:
            return subprocess.run([str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts"/script),*map(str,args)],env={**os.environ,"CUDA_VISIBLE_DEVICES":""},cwd=X,stdout=o,stderr=subprocess.STDOUT).returncode
def validate_state(inv,plan,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);write(out/"inventory.json",inv);write(out/"plan.json",plan);rec=out/"validation.json"
    if rec.exists():
        z=read(rec)
        if z.get("inventory_sha256")==canonical(inv) and z.get("plan_sha256")==canonical(plan) and z["status"] in ("PASS","INVALID_IR"):return z
        if z.get("status")=="FAIL":
            a=out/"previous_technical_receipts";a.mkdir(exist_ok=True);rec.rename(a/f"{time.time_ns()}.json")
    rc=cpu("v4_runner.py",["--inventory",out/"inventory.json","--plan",out/"plan.json","--out",out],out/"runner.log")
    if not rec.exists():raise TransportError("CPU validation process produced no receipt")
    z=read(rec)
    if z["status"]=="FAIL":raise TransportError("CPU validator technical failure "+str(z.get("error",{}).get("message",""))[:200])
    return z
def initial_call(row,version,i,kind,messages,schema,base,reuse):
    # v4.1 uses the same initial inventory contract and seeds. Already returned
    # model outputs are not resampled after a deterministic compiler correction.
    kwargs=dict(schema=schema,seed=42+i,temperature=.75,max_tokens=12000)
    digest=canonical(payload(messages,schema,False,42+i,.75,12000))
    prev=root(row,"v4.0")/"candidates"/f"sample_{i:02d}"/(kind+"_call")
    if version=="v4.1" and (prev/"result.json").exists():
        z=read(prev/"result.json")
        if z.get("request_sha256")==digest and z.get("status") in ("PASS","MODEL_FAILURE") and not interrupted_result(z):
            refs=[{"path":str(p),"sha256":sha(p)} for p in sorted(prev.rglob("model_receipt.json"))]
            reuse.append({"kind":kind,"source":str(prev),"request_sha256":digest,"status":z["status"],"attempts":refs})
            write(base/(kind+"_reused.json"),reuse[-1])
            if z["status"]=="PASS":return (prev/"content.txt").read_text()
            raise ModelError(z.get("error","frozen initial model failure"))
    return request(messages,base/(kind+"_call"),**kwargs)
def initial(row,version,i):
    base=root(row,version)/"candidates"/f"sample_{i:02d}";base.mkdir(parents=True,exist_ok=True);rec=base/"candidate.json"
    if rec.exists():return read(rec)
    r={"sample":i,"seed":42+i,"inventory_ok":False,"plan_ok":False,"status":"MODEL_FAILURE","folder":str(base),"started_at":now()};t=time.perf_counter()
    reuse=[]
    try:
        raw=initial_call(row,version,i,"inventory",inventory_messages(row["prompt"]),inventory_schema(),base,reuse)
        raw=strict_json(raw);write(base/"raw_inventory.json",raw)
        # Preserve compact template batches for the initial planning request.
        inv,_,mapping=normalize_ids(raw);warnings=[];es,_=expand(inv,warnings=warnings)
        r.update(inventory_ok=True,id_rewrite=mapping,inventory_warnings=warnings)
        write(base/"inventory.json",inv)
        txt=initial_call(row,version,i,"plan",plan_messages(row["prompt"],inv),plan_schema(inv),base,reuse)
        pl=strict_json(txt);write(base/"plan.json",pl);r["plan_ok"]=True
        # Canonical explicit state for all following stateless edits; template
        # compile and normalization are deterministic, no hidden asset lookup.
        inv,_,_=canonical_inventory(inv);write(base/"canonical_inventory.json",inv)
        v=validate_state(inv,pl,base/"validation_0");r.update(validation=v,status="PASS" if executable(v) else "INVALID_IR",state={"inventory":str(base/"canonical_inventory.json"),"plan":str(base/"plan.json")})
    except TransportError:raise
    except Exception as e:r.update(error=err(e),diagnostics=diag_exception(e))
    r.update(wall_seconds=time.perf_counter()-t,finished_at=now(),reused_initial_requests=reuse);write(rec,r)
    print(now(),version,row["id"],f"B4-{i}",r["status"],r.get("validation",{}).get("gate_pass"),flush=True);return r
def state(pick):
    v=pick.get("state")
    if v:return read(v["inventory"]),read(v["plan"]),pick.get("validation",{})
    b=Path(pick["folder"]);inv=read(b/"inventory.json") if (b/"inventory.json").exists() else None
    pl=read(b/"plan.json") if (b/"plan.json").exists() else None
    return inv,pl,pick.get("validation",{})
def store_state(base,inv,plan,v):
    a=base/"inventory.json";b=base/"plan.json";write(a,inv);write(b,plan)
    return {"inventory":str(a),"plan":str(b),"validation":v}
def symbolic_round(row,pick,inv,plan,v,base,rn,seed):
    base.mkdir(parents=True,exist_ok=True);dest=base/"round.json"
    if dest.exists():
        z=read(dest)
        if z.get("accepted"):
            return read(z["state"]["inventory"]),read(z["state"]["plan"]) if z["state"]["plan"] else None,z["state"]["validation"],z
        return inv,plan,v,z
    z={"round":rn,"kind":"symbolic","accepted":False,"started_at":now(),"prior_validation":validation_rank(v)}
    try:
        if inv is None:
            b=Path(pick["folder"]);raw=load(b/"raw_inventory.json")
            if not raw:
                f=b/"inventory_call/content.txt";raw=f.read_text()[:16000] if f.exists() else {}
            txt=request(inventory_repair_messages(row["prompt"],raw,pick.get("diagnostics",{"errors":[{"code":"invalid_inventory"}]})),base/"call",schema=inventory_schema(),seed=seed,temperature=.5,max_tokens=8000)
            iv,_,_=normalize_ids(strict_json(txt));iv,_,_=canonical_inventory(iv);write(base/"inventory.json",iv);z.update(accepted=True,repair_kind="inventory_recovery",state={"inventory":str(base/"inventory.json"),"plan":None,"validation":{}})
            inv,plan,v=iv,None,{}
        elif plan is None:
            txt=request(plan_messages(row["prompt"],inv),base/"call",schema=plan_schema(inv),seed=seed,temperature=.5,max_tokens=8000)
            pl=strict_json(txt);iv,_,_=canonical_inventory(inv);r=validate_state(iv,pl,base/"validation")
            z.update(accepted=True,repair_kind="plan_recovery",state=store_state(base,iv,pl,r));inv,plan,v=iv,pl,r
        else:
            d=v.get("diagnostics") or pick.get("diagnostics") or {"errors":[{"code":"compile_or_missing_state","message":"repair invalid plan"}]}
            txt=request(patch_messages(row["prompt"],inv,plan,d),base/"call",schema=patch_schema(inv),seed=seed,temperature=.5,max_tokens=8000)
            pa=strict_json(txt);write(base/"patch.json",pa);iv,pl=apply_patch(inv,plan,pa);r=validate_state(iv,pl,base/"validation");z["candidate_validation"]=r
            # CPU-only best-state selection; no evaluator score seen.
            better=validation_rank(r)>validation_rank(v)
            if better:
                z.update(accepted=True,repair_kind="patch",state=store_state(base,iv,pl,r));inv,plan,v=iv,pl,r
            else:z["rejection"]="symbolic rank not improved"
    except TransportError:raise
    except Exception as e:z["error"]=err(e)
    z["finished_at"]=now();write(dest,z);return inv,plan,v,z
def semantic(row,inv,plan,v,base,seed):
    base.mkdir(parents=True,exist_ok=True);dest=base/"audit_repair.json"
    if dest.exists():
        z=read(dest)
        if z.get("accepted"):
            return read(z["state"]["inventory"]),read(z["state"]["plan"]),z["state"]["validation"],z
        return inv,plan,v,z
    z={"started_at":now(),"audit_calls":0,"visual_repair_calls":0,"accepted":False,"audit":None}
    if not executable(v) or not v.get("preview"):
        z.update(status="SKIP_UNEXECUTABLE",finished_at=now());write(dest,z);return inv,plan,v,z
    pic=v["preview"];assert sha(pic["path"])==pic["sha256"]
    z["audit_calls"]=1
    try:
        txt=request(audit_messages(row["prompt"],pic["path"]),base/"audit_call",schema=AUDIT_SCHEMA,seed=42,nonthinking=True,max_tokens=2048)
        a=strict_json(txt);validate(a,AUDIT_SCHEMA);z["audit"]=a
        if not a["pass"]:
            z["visual_repair_calls"]=1
            txt=request(patch_messages(row["prompt"],inv,plan,v.get("diagnostics",{}),pic["path"],a["critical_issue"]),base/"visual_call",schema=patch_schema(inv),seed=seed,temperature=.5,max_tokens=8000)
            pa=strict_json(txt);write(base/"patch.json",pa);iv,pl=apply_patch(inv,plan,pa)
            r=validate_state(iv,pl,base/"validation");z["candidate_validation"]=r
            ok,reasons=visual_guard(v,r);z.update(nonregression_pass=ok,rejection_reasons=reasons)
            if ok:
                z.update(accepted=True,state=store_state(base,iv,pl,r));inv,plan,v=iv,pl,r
        z["status"]="PASS"
    except TransportError:raise
    except Exception as e:z.update(status="MODEL_OR_PATCH_FAILURE",error=err(e))
    z["finished_at"]=now();write(dest,z);return inv,plan,v,z

def color_suffix(ir):
    groups={}
    def add(c,label):
        if c and label and label not in groups.setdefault(c,[]):groups[c].append(label)
    objs={o["id"]:o for o in ir["objects"]}
    relevant=set(o["id"] for o in ir["objects"] if o.get("role") in ("hero","group_part"))
    for e in ir["events"]:relevant.update(e["subjects"]);relevant.update(e.get("evidence",[]));relevant.update(a["target"] for a in e.get("effects",[]))
    for o in ir["objects"]:
        if o["id"] not in relevant:continue
        label=" ".join(o["label"].split());add(o["color_id"],label)
        for k in o.get("keyframes",[]):add(k.get("color_id"),label)
        for p in o.get("parts",[]):add(p.get("color_id"),label+" (part)")
    for e in ir["events"]:
        for a in e.get("effects",[]):add(a.get("color_id"),objs[a["target"]]["label"])
    return "\n\nProxy color legend (semantic guide; preserve the original prompt's desired appearance): "+ "; ".join(c+": "+", ".join(vs) for c,vs in groups.items())+". Use the proxy for spatial layout and temporal motion, not as the required flat visual style."

def intervals(rows,extra_paths=()):
    def ts(t):return datetime.datetime.fromisoformat(t).timestamp()
    def merge(xs):
        out=[]
        for a,b in sorted(xs):
            if b<a:continue
            if out and a<=out[-1][1]:out[-1][1]=max(b,out[-1][1])
            else:out.append([a,b])
        return out
    calls=[];cpus=[]
    for p in list(rows.rglob("model_receipt.json"))+list(extra_paths):
        if "/blind/" in str(p):continue
        q=read(p)
        if q.get("at") and q.get("finished_at"):calls.append((ts(q["at"]),ts(q["finished_at"])))
    for p in list(rows.rglob("validation.json"))+list(rows.rglob("render.json")):
        if "/blind/" in str(p):continue
        q=load(p)
        if q.get("started_at") and q.get("finished_at"):cpus.append((ts(q["started_at"]),ts(q["finished_at"])))
    llm=merge(calls);cpu_=merge(cpus);length=lambda xs:sum(b-a for a,b in xs)
    both=length(merge(calls+cpus));return {"llm_union_s":length(llm),"cpu_union_s":length(cpu_),"llm_cpu_union_s":both,"overlap_s":max(0,length(llm)+length(cpu_)-both),"llm_calls_sum_s":length(calls),"cpu_calls_sum_s":length(cpus)}
def accounts(rows):
    xs=[read(p) for p in rows]
    cov={k:sum(type(r.get("usage",{}).get(k)) is int for r in xs) for k in FIELDS};sums={k:sum(r["usage"][k] for r in xs if type(r.get("usage",{}).get(k)) is int) for k in FIELDS}
    return {**sums,"coverage":cov,"calls":len(xs),"successful_calls":sum(r["status"]=="PASS" for r in xs),"images_sent_total":sum(r.get("images_in_request",0) for r in xs),"model_seconds_sum":sum(r.get("wall_seconds",0) for r in xs),"complete_usage":all(cov[k]==len(xs) for k in ("input_tokens","output_tokens","total_tokens")),"unknown_core_usage_calls":len(xs)-min(cov[k] for k in ("input_tokens","output_tokens","total_tokens"))}
def blind_review(row,v,base):
    # Exact P12 independent 8-frame rubric. Its score is never used to pick/repair an individual candidate.
    base.mkdir(parents=True,exist_ok=True);dest=base/"blind.json"
    if dest.exists():return read(dest)
    k=["content","layout","action"];system="Independent prompt-only proxy reviewer; JSON."
    rubric="Score this procedural motion sketch only on requested entities/counts (content), arrangement/camera (layout), and actions/order (action). Ignore aesthetic realism: simple primitives are acceptable if unambiguous. Give 0–4 for each (4 complete, 0 absent/contradicted); provide brief visible evidence. Do not infer invisible actions. Prompt: "
    schema={"type":"object","properties":{**{a:{"type":"integer","minimum":0,"maximum":4} for a in k},"reason":{"type":"string"}},"required":[*k,"reason"],"additionalProperties":False}
    if not executable(v):
        z={"status":"UNEXECUTABLE","delivery_score":0.0,"strict_pass":False};write(dest,z);return z
    rpath=base/"render.json";ir=v["fitted_ir"];assert sha(ir["path"])==ir["sha256"]
    if not rpath.exists() or load(rpath).get("status")!="PASS":
        rc=cpu("v4_runner.py",["--ir",ir["path"],"--out",base,"--mode","review"],base/"render.log")
        if rc:raise TransportError("independent CPU review rendering failed")
    r=read(rpath);assert r["status"]=="PASS" and r["fitted_ir_sha256"]==ir["sha256"]
    assert [f["frame"] for f in r["frames"]]==[0,18,35,53,70,88,105,123]
    ps=[{"type":"text","text":rubric+row["prompt"]}]
    for f in r["frames"]:assert sha(f["path"])==f["sha256"];ps.append(media(f["path"]))
    z={"status":"FAIL","render":r,"prompt_sha256":row["prompt_sha256"],"fitted_ir_sha256":ir["sha256"],"review_not_used_for_selection":True}
    try:
        txt=request([{"role":"system","content":system},{"role":"user","content":ps}],base/"call",schema=schema,nonthinking=True,max_tokens=2048)
        a=strict_json(txt);assert set(a)==set(k+["reason"]) and all(type(a[b]) is int and 0<=a[b]<=4 for b in k)
        z.update(status="PASS",result={**a,"score":sum(a[b] for b in k)/12,"strict_pass":all(a[b]>=3 for b in k)})
    except TransportError:raise
    except Exception as e:z["error"]=err(e)
    z["cost"]=accounting(base/"call");write(dest,z);return z

def run_case(row,version="v4.0"):
    assert set(row)=={"id","prompt","prompt_path","prompt_sha256"} and sha(row["prompt_path"])==row["prompt_sha256"] and Path(row["prompt_path"]).read_text()==row["prompt"]
    d=root(row,version);d.mkdir(parents=True,exist_ok=True);rec=path(row,version)
    if rec.exists():return read(rec)
    start=time.perf_counter();complete=d/"coding_complete.json"
    if complete.exists():res=read(complete)
    else:
        # Initial B4 candidates use exactly four independently seeded, structured two-stage draws.
        with cf.ThreadPoolExecutor(max_workers=4) as ex:cs=list(ex.map(lambda i:initial(row,version,i),range(4)))
        pick=max(cs,key=candidate_rank);inv,plan,v=state(pick);history=[];initialv=v
        for i in range(1,3):
            if executable(v) and v.get("gate_pass"):break
            inv,plan,v,z=symbolic_round(row,pick,inv,plan,v,d/"symbolic"/f"round_{i:02d}",i,pick["seed"]);history.append(z)
        pre=v
        inv,plan,v,vis=semantic(row,inv,plan,v,d/"semantic",pick["seed"])
        res={"status":"FAIL","pilot":row["id"],"version":version,"seed":42,"selected_sample":pick["sample"],"candidates":[{"sample":c["sample"],"status":c["status"],"inventory_ok":c.get("inventory_ok"),"plan_ok":c.get("plan_ok"),"validation":c.get("validation",{}),"folder":c["folder"],"error":c.get("error")} for c in cs],"initial_validation":initialv,"selected_validation":v,"pre_audit_validation":pre,"symbolic_rounds":history,"semantic":vis,"compile_ok":executable(v),"gate_pass":bool(v.get("gate_pass")),"prompt_sha256":row["prompt_sha256"]}
        if executable(v):
            ir=v["fitted_ir"];assert sha(ir["path"])==ir["sha256"]
            out=d/"final_render";out.mkdir(exist_ok=True);rr=out/"render.json"
            if not rr.exists() or load(rr).get("status")!="PASS":
                rc=cpu("v4_runner.py",["--ir",ir["path"],"--out",out,"--mode","render"],out/"render.log")
                if rc:raise TransportError("final proxy CPU renderer failed")
            rr=read(rr);assert rr["status"]=="PASS";assert rr["ir_sha256"]==ir["sha256"]
            write(d/"final_inventory.json",inv);write(d/"final_plan.json",plan)
            rp=d/"render_prompt.txt";rp.write_text(row["prompt"].strip()+color_suffix(read(ir["path"])))
            res.update(status="PASS",proxy=rr["proxy"],render_prompt={"path":str(rp),"sha256":sha(rp)},final_ir=ir,final_inventory=str(d/"final_inventory.json"),final_plan=str(d/"final_plan.json"),preview=v["preview"],render_seconds=rr["render_seconds"],proxy_cpu_wall_s=rr["wall_seconds"],delivery="GATE_ACCEPTED" if v.get("gate_pass") else "BUDGET_EXHAUSTED_EXECUTABLE_PROXY")
        else:res["delivery"]="NO_EXECUTABLE_IR"
        local=[p for p in d.rglob("model_receipt.json") if "/blind/" not in str(p)]
        borrowed={}
        for c in cs:
            for x in c.get("reused_initial_requests",[]):
                for p in x["attempts"]:
                    assert sha(p["path"])==p["sha256"];borrowed[p["path"]]=Path(p["path"])
        prior=[p for p in root(row,"v4.0").rglob("model_receipt.json") if "/blind/" not in str(p)] if version=="v4.1" else []
        if version=="v4.1":
            prior += [p for p in (X/"artifacts/coding/v4.1_transport_recovery"/row["id"]).rglob("model_receipt.json") if "/blind/" not in str(p)]
        res["coding_cost"]=accounts([*local,*borrowed.values()])
        res["new_request_cost"]=accounts(local);res["reused_initial_cost"]=accounts(borrowed.values())
        res["all_including_v40_cost"]=accounts([*local,*prior])
        res["timing"]=intervals(d,borrowed.values())
        reused_wall=intervals(Path("/nonexistent"),borrowed.values())["llm_union_s"] if borrowed else 0.
        res["reused_initial_llm_union_s"]=reused_wall
        res["coding_wall_seconds"]=time.perf_counter()-start+reused_wall
        res["finished_at"]=now()
        # Resume can reuse completed attempts; elapsed in current execution is
        # explicitly separate from union across all recorded model/CPU receipts.
        res["coding_wall_basis"]="actual current case execution plus prior reused initial call union (disjoint executions), includes B4 concurrency/CPU queue/render; no duplicate billing; engineering-only v4.0 attempts separately retained"
        write(complete,res)
    res["blind"]=blind_review(row,res.get("selected_validation",{}),d/"blind")
    res["finished_at"]=now();write(rec,res)
    print(now(),version,row["id"],"CASE",res["status"],"gate",res.get("gate_pass"),"blind",res["blind"].get("result",{}).get("score"),"tokens",res["coding_cost"]["total_tokens"],flush=True)
    return res
