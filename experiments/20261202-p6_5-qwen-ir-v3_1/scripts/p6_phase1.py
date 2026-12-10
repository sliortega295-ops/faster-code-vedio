"""Phase 1. All benchmark inputs frozen; no H3 or external answers accessed for coding.
Logical N=1 and N=4 share candidate zero, exact accounting; all attempted tokens retained.
"""
from common import *
import concurrent.futures as cf, threading,shutil,sys,fcntl,statistics
from p6_model import request,strict_json,cost
from p6_prompts import messages_inventory,messages_inventory_repair,messages_plan,messages_repair,RAW_SYS
from ir_v3 import expand,inventory_schema,plan_schema,repair_schema,apply_repair
from coding_driver import color_suffix
CPU=threading.Semaphore(4)
def rp(arm,pilot):return X/"reports/coding"/f"p6__{arm}__{pilot}.json"
def base(arm,pilot):return X/"artifacts/coding"/f"p6__{arm}__{pilot}"
def valid_cached(p):
    try:return read(p).get("status") in ("PASS","FAIL","BLOCKED") 
    except Exception:return False

def shell(script,env,args,log):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    cmd=["bash",str(X/"scripts/p4_env.sh"),env,"python",str(X/"scripts"/script),*map(str,args)]
    with log.open("w") as f:
        return subprocess.run(cmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=f,stderr=subprocess.STDOUT,check=False).returncode

def candidate_validate(inv,plan,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    a=out/"inventory.json";b=out/"plan.json";write(a,inv);write(b,plan)
    receipt=out/"validation.json"
    if receipt.exists():
        r=read(receipt)
        if r.get("inventory_sha256")==canonical(inv) and r.get("plan_sha256")==canonical(plan) and r.get("status") in ("PASS","INVALID_IR"):return r
    with CPU:shell("p6_runner.py","cvm",["--inventory",a,"--plan",b,"--out",out],out/"runner.log")
    if not receipt.exists():return {"status":"FAIL","compile_ok":False,"gate_pass":False,"diagnostics":{"errors":[{"code":"runner_missing","message":"CPU validation receipt missing"}]}}
    return read(receipt)
def rank(z):
    v=z.get("validation",{})
    executable=v.get("status")=="PASS" and v.get("compile_ok")
    return (int(bool(executable)),int(bool(v.get("gate_pass"))),
            -sum(v.get(k,1000) for k in ("world_failed","projection_failed","extended_failed")),
            min(1.,float(v.get("safe_margin",0))),int(z.get("unassisted_initial_compile_ok",False)),int(z.get("plan_ok",False)),-int(z.get("sample",0)))
def one_candidate(row,i):
    root=base("v3_candidates",row["id"])/f"sample_{i:02d}";root.mkdir(parents=True,exist_ok=True);p=root/"initial.json"
    if p.exists():return read(p)
    r={"pilot":row["id"],"sample":i,"seed":42+i,"status":"FAIL","first_inventory_ok":False,"inventory_ok":False,"inventory_repair_requested":False,"plan_ok":False,"unassisted_initial_compile_ok":False,"started_at":now()}
    t=time.perf_counter();txt=""
    try:
        try:
            txt=request(messages_inventory(row["prompt"]),root/"turns/inventory",schema=inventory_schema(),seed=42+i,phase="initial",temperature=.75)
            inv=strict_json(txt);warnings=[];es,reqids=expand(inv,warnings=warnings);r["first_inventory_ok"]=True
        except ValueError as e:
            # One bounded stateless retry for structural invalidity only. No
            # merit-based resampling, no previous conversation, no hidden answers.
            r["first_inventory_error"]=err(e);r["inventory_repair_requested"]=True
            txt=request(messages_inventory_repair(row["prompt"],txt,str(e)),root/"turns/inventory_repair",schema=inventory_schema(),seed=42+i,phase="repair",temperature=.5)
            inv=strict_json(txt);warnings=[];es,reqids=expand(inv,warnings=warnings)
        write(root/"inventory.json",inv);r["inventory_ok"]=True;r["entity_count"]=len(es);r["locked_ids"]=[e["id"] for e in es];r["inventory_warnings"]=warnings
        txt=request(messages_plan(row["prompt"],inv),root/"turns/plan",schema=plan_schema(inv),seed=42+i,phase="initial",temperature=.75)
        plan=strict_json(txt);write(root/"plan.json",plan);r["plan_ok"]=True
        v=candidate_validate(inv,plan,root/"validation_0");r["validation"]=v;r["status"]="PASS" if v.get("status")=="PASS" else "FAIL"
        r["unassisted_initial_compile_ok"]=bool(r["first_inventory_ok"] and v.get("compile_ok") and v.get("status")=="PASS")
    except Exception as e:r["error"]=err(e)
    r.update(folder=str(root),wall_seconds=time.perf_counter()-t,model_cost=cost(root/"turns"),finished_at=now())
    write(p,r);print(now(),row["id"],i,"candidate",r["inventory_ok"],r["plan_ok"],r.get("validation",{}).get("gate_pass"),flush=True)
    return r
def repair_selected(row,c):
    root=Path(c["folder"]);p=root/"selected.json"
    if p.exists():return read(p)
    z={"sample":c["sample"],"initial":c,"selected":c,"repair_requested":False,"repair_seconds":0.0,"repair_cost":cost(root/"repair"),"selected_round":0}
    t=time.perf_counter()
    try:
        if not c.get("validation",{}).get("gate_pass") and c["inventory_ok"] and c["plan_ok"]:
            z["repair_requested"]=True;inv=read(root/"inventory.json");plan=read(root/"plan.json")
            diag=c.get("validation",{}).get("diagnostics",{"errors":[{"code":"unexecutable","message":"Fix invalid plan with stable entity IDs"}]})
            txt=request(messages_repair(row["prompt"],inv,plan,diag),root/"repair",schema=repair_schema(inv),seed=c["seed"],phase="repair",temperature=.5)
            patch=strict_json(txt);write(root/"patch.json",patch);new=apply_repair(inv,plan,patch);write(root/"repaired_plan.json",new)
            v=candidate_validate(inv,new,root/"validation_1")
            r={**c,"validation":v,"status":"PASS" if v.get("status")=="PASS" else "FAIL","plan_ok":True}
            z["repaired"]=r
            if rank(r)>rank(c):z["selected"]=r;z["selected_round"]=1
    except Exception as e:z["repair_error"]=err(e)
    z["repair_seconds"]=time.perf_counter()-t;z["repair_cost"]=cost(root/"repair");write(p,z);return z
def sum_cost(costs):
    fields=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
    return {"known_sums":{k:sum(c.get("known_sums",{}).get(k,0) for c in costs) for k in fields},
            "coverage":{k:sum(c.get("coverage",{}).get(k,0) for c in costs) for k in fields},
            "calls":sum(c.get("calls",0) for c in costs),"successful_calls":sum(c.get("successful_calls",0) for c in costs),
            "model_seconds_sum":sum(c.get("model_seconds_sum",0) for c in costs),"coding_tokens_known":sum(c.get("coding_tokens_known",0) for c in costs)}
def final_arm(row,arm,initials,picked):
    pid=row["id"];out=rp(arm,pid)
    if valid_cached(out):return read(out)
    rs=repair_selected(row,picked);c=rs["selected"];v=c.get("validation",{});root=Path(c["folder"]);r={
      "id":f"p6__{arm}__{pid}","pilot":pid,"arm":arm,"status":"FAIL","backbone":"qwen","benchmark":row["benchmark"],"difficulty":row["difficulty"],"started_at":now(),
      "initial_compile_ok":bool(picked.get("unassisted_initial_compile_ok")),
      "initial_compile_after_inventory_repair":bool(picked.get("validation",{}).get("compile_ok") and picked.get("validation",{}).get("status")=="PASS"),
      "any_unassisted_initial_compile":any(a.get("unassisted_initial_compile_ok",False) for a in initials),
      "inventory_repair_calls":sum(bool(a.get("inventory_repair_requested")) for a in initials),
      "selected_inventory_repair":bool(picked.get("inventory_repair_requested")),
      "initial_pass":bool(picked.get("validation",{}).get("gate_pass")),"sample_count":len(initials),"initial_candidates":[{"sample":a["sample"],"compile_ok":a.get("validation",{}).get("compile_ok",False),"unassisted_initial_compile_ok":a.get("unassisted_initial_compile_ok",False),"inventory_repair_requested":a.get("inventory_repair_requested",False),"gate_pass":a.get("validation",{}).get("gate_pass",False),"folder":a["folder"]} for a in initials],
      "selected_sample":picked["sample"],"selected_round":rs["selected_round"],"repair_calls":int(rs["repair_requested"]),
      "model_cost":sum_cost([a["model_cost"] for a in initials]+[rs["repair_cost"]]),
      "accepted":bool(v.get("gate_pass")),"dual_ruler":{"world_pass":v.get("world_pass"),"projection_pass":v.get("projection_pass"),"both_pass":bool(v.get("world_pass") and v.get("projection_pass")),"extended_pass":v.get("extended_pass")},
      "diagnostics":v.get("diagnostics"),"selected_validation":v,"logical_initial_parallel_seconds":max(a["wall_seconds"] for a in initials),
      "logical_repair_seconds":rs["repair_seconds"],"shared_candidate_zero":True}
    t=time.perf_counter()
    try:
        if not(v.get("status")=="PASS" and v.get("compile_ok")):raise ValueError("no executable two-stage IR after bounded repair")
        fd=root/f"render_{rs['selected_round']}";fd.mkdir(exist_ok=True)
        ir=Path(v["fitted_ir"]["path"]);assert sha(ir)==v["fitted_ir"]["sha256"]
        rr=fd/"render.json"
        if not rr.exists() or read(rr).get("status")!="PASS":
            with CPU:shell("bam_runner.py","cvm",["--ir",ir,"--out",fd,"--mode","render"],fd/"render.log")
        q=read(rr);assert q["status"]=="PASS",q.get("error")
        z=base(arm,pid);z.mkdir(exist_ok=True,parents=True)
        ap=z/"render_prompt.txt";ap.write_text(row["prompt"].strip()+color_suffix(read(ir)))
        r.update(status="PASS",proxy=q["proxy"],preview=q["preview"],cover=q["cover"],final_ir=v["fitted_ir"],render_prompt={"path":str(ap),"sha256":sha(ap)},render_seconds=q["render_seconds"],render_wall_seconds=q.get("wall_seconds"),delivery_status="GATE_ACCEPTED" if r["accepted"] else "BUDGET_EXHAUSTED_EXECUTABLE_PROXY")
    except Exception as e:r["error"]=err(e)
    r["coding_wall_seconds"]=r["logical_initial_parallel_seconds"]+r["logical_repair_seconds"]+float(r.get("render_wall_seconds") or (time.perf_counter()-t))
    r["finished_at"]=now();write(out,r);print(now(),pid,arm,r["status"],r["accepted"],r["model_cost"]["coding_tokens_known"],flush=True);return r
def v3_case(row):
    if all(valid_cached(rp(a,row["id"])) for a in ("v3_n1","v3_best4")):return
    with cf.ThreadPoolExecutor(max_workers=4) as ex:xs=list(ex.map(lambda i:one_candidate(row,i),range(4)))
    best=max(xs,key=rank)
    final_arm(row,"v3_n1",[xs[0]],xs[0])
    final_arm(row,"v3_best4",xs,best)
def frozen_case(row):
    p=rp("v2_frozen",row["id"])
    if p.exists():return
    src=Path(row["v2_receipt"]);assert sha(src)==row["v2_receipt_sha256"]
    r=read(src);r={**r,"arm":"v2_frozen","frozen_source":str(src),"source_sha256":sha(src),"id":f"p6__v2_frozen__{row['id']}","pilot":row["id"],"difficulty":row["difficulty"],"initial_compile_ok":bool(r.get("attempts") and r["attempts"][0].get("compile_ok"))}
    write(p,r)
def raw_case(row):
    a="raw_one_shot";p=rp(a,row["id"])
    if valid_cached(p):return
    b=base(a,row["id"]);b.mkdir(exist_ok=True,parents=True);t=time.perf_counter()
    r={"id":f"p6__{a}__{row['id']}","pilot":row["id"],"arm":a,"difficulty":row["difficulty"],"benchmark":row["benchmark"],"backbone":"qwen","status":"FAIL","initial_compile_ok":False,"accepted":None,"dual_ruler":None,"started_at":now()}
    try:
        txt=request([{"role":"system","content":RAW_SYS},{"role":"user","content":json.dumps({"prompt":row["prompt"]},ensure_ascii=False)}],b/"turns/single",phase="initial",seed=42,temperature=1.0,raw=True)
        txt=txt.rsplit("</think>",1)[-1].strip()
        if txt.startswith("```"):txt=txt.split("\n",1)[1].rsplit("```",1)[0].strip()
        src=b/"source.js";src.write_text(txt)
        rr=b/"render/render.json"
        if not rr.exists():
            with CPU:shell("raw_render.py","cvm",["--source",src,"--out",b/"render"],b/"raw_render.log")
        q=read(rr);r["initial_compile_ok"]=bool(q.get("compile_ok"));assert q["status"]=="PASS",q.get("error")
        r.update(status="PASS",proxy=q["proxy"],preview=q["preview"],render_seconds=q["wall_seconds"])
    except Exception as e:r["error"]=err(e)
    r.update(model_cost=cost(b/"turns"),coding_wall_seconds=time.perf_counter()-t,finished_at=now());write(p,r);return r
def v2_case(row,arm):
    p=rp(arm,row["id"])
    if valid_cached(p):return
    j={**row,"id":f"p6__{arm}__{row['id']}","pilot":row["id"],"arm":arm,"variant":"full","backbone":"qwen"}
    fp=X/"configs/coding_jobs"/(j["id"]+".json");write(fp,j)
    shell("p6_v2_job.py","qwen",["--job",fp],X/"logs"/(j["id"]+".log"))
    if not p.exists():write(p,{"id":j["id"],"pilot":j["pilot"],"arm":arm,"difficulty":j["difficulty"],"status":"FAIL","error":"v2 driver receipt missing"})
def main():
    m=read(X/"configs/p6_manifest.json");rows=m["rows"]
    assert len(rows)==24 and sha(X/"configs/p6_manifest.json")==read(X/"reports/frozen_protocol.json")["manifest_sha256"]
    lock=(X/"logs/phase1.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    inheritance=read(X/"reports/predecessor_sealed.json")
    assert inheritance["status"]=="PASS" and inheritance["inherited_main_rows"]==120
    # Scale only CPU job concurrency to the number of owned ready replicas.
    # Same independent seeds, sampling settings, and N=1 vs N=4 accounting.
    with cf.ThreadPoolExecutor(max_workers=7) as pool:
        todo=iter(rows);active=set();exhausted=False
        while active or not exhausted:
            replicas=max(1,len(list((X/"configs/qwen_endpoints").glob("*.json"))))
            limit=min(7,replicas*2)
            while not exhausted and len(active)<limit:
                try:row=next(todo)
                except StopIteration:exhausted=True;break
                active.add(pool.submit(v3_case,row))
            if active:
                done,active=cf.wait(active,timeout=2,return_when=cf.FIRST_COMPLETED)
                for f in done:f.result()
    arms=m["protocol"]["arms"]
    all_r=[read(rp(a,r["id"])) for a in arms for r in rows]
    for r in all_r:
        assert r.get("status") in ("PASS","FAIL","BLOCKED"),r.get("id")
    if not (X/"reports/proxy_review_done.json").exists():
        shell("p6_proxy_review.py","cvm",[],X/"logs/proxy_review.log")
    write(X/"reports/phase1_done.json",{"status":"PASS","rows":len(all_r),"proxy_review_done":(X/"reports/proxy_review_done.json").exists(),"at":now()})
if __name__=="__main__":main()
