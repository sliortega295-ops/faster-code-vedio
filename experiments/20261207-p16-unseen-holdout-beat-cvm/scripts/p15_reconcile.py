"""Uniform, zero-resampling compiler-only reconciliation of frozen v4.2 states.
Applied to ALL selected states, not selected by benchmark score. Unchanged
lowered states and their exact proxy/review bytes are reused. A newly executable
state may use its previously unused one-audit/one-visual-repair budget.
"""
from common import *
from ir_v42 import lower,merge_track_rows,apply_patch,CompilerError
import p15_coding as pc
import copy,concurrent.futures as cf,argparse
SOURCE="v4.2";DEST="v4.2-frozen"
def old_receipt(row):return X/"reports/coding"/SOURCE/(row["id"]+".json")
def new_receipt(row):return X/"reports/coding"/DEST/(row["id"]+".json")
def root(row):return X/"artifacts/coding"/DEST/row["id"]
def state(c):
    pick=next(q for q in c["candidates"] if q["sample"]==c["selected_sample"]);b=Path(pick["folder"])
    i=b/"canonical_inventory.json";i=i if i.exists() else b/"inventory.json";p=b/"plan.json"
    for r in c.get("symbolic_rounds",[])+[c.get("semantic",{})]:
        if r.get("accepted") and r.get("state"):
            z=r["state"];i=Path(z["inventory"]) if z.get("inventory") else None;p=Path(z["plan"]) if z.get("plan") else None
    if c.get("final_inventory"):i=Path(c["final_inventory"]);p=Path(c["final_plan"])
    if not i or not p or not i.exists() or not p.exists():return None,None
    return read(i),read(p)
def validate_norm(inv,plan,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);write(out/"inventory.json",inv);write(out/"plan.json",plan);p=out/"validation.json"
    if p.exists():
        z=read(p)
        if z.get("inventory_sha256")==canonical(inv) and z.get("plan_sha256")==canonical(plan) and z["status"] in ("PASS","INVALID_IR"):return z
    rc=pc.cpu("v42_runner.py",["--inventory",out/"inventory.json","--plan",out/"plan.json","--out",out],out/"runner.log")
    if not p.exists():raise RuntimeError("normalization validation receipt missing")
    z=read(p)
    if z["status"]=="FAIL":raise RuntimeError("normalization CPU technical error "+str(z.get("error")))
    return z
def check(row,diagnostic=False):
    c=read(old_receipt(row));start=time.perf_counter();inv,plan=state(c);d=root(row);d.mkdir(parents=True,exist_ok=True)
    z={"task":row["id"],"prior_status":c["status"],"prior_coding_sha256":sha(old_receipt(row)),"status":"UNCHANGED","at":now(),"compiler_sha256":sha(X/"scripts/ir_v42.py")}
    if inv is None or plan is None:
        z.update(status="UNRECOVERABLE",reason="no executable state and no complete selected inventory+plan")
    else:
        try:
            ir,meta=lower(inv,plan)
            if c["status"]=="PASS":
                pre=Path(c["selected_validation"]["fitted_ir"]["path"]).parent/"pre_camera_ir.json";assert pre.exists()
                same=canonical(read(pre))==canonical(ir)
                if not same:raise RuntimeError("final annotation amendment changed a valid lowered IR")
                val=validate_norm(inv,plan,d/"validation_uniform")
                assert pc.executable(val)
                assert canonical(read(c["final_ir"]["path"]))==canonical(read(val["fitted_ir"]["path"]))
                z.update(status="UNCHANGED",lowered_pre_camera_exact=True,lowered_sha256=sha(pre),reused_proxy_sha256=c["proxy"]["sha256"],validation=val,old_gate=c["gate_pass"],new_gate=bool(val["gate_pass"]),cpu_validation_wall_s=val["wall_seconds"])
            else:z.update(status="RECOVERABLE")
        except Exception as e:
            z.update(status="UNRECOVERABLE",reason=str(e)[:350],error=err(e))
    if z["status"] in ("RECOVERABLE","CHANGED_VALID"):
        val=validate_norm(inv,plan,d/"validation_norm")
        z["validation"]=val;z["cpu_validation_wall_s"]=val.get("wall_seconds",0)
        if not pc.executable(val):z.update(status="UNRECOVERABLE",reason="normalized selected state still fails compilation")
        else:
            # Canonical duplicate-track representation is passed to any unused
            # semantic audit/patch; original raw plan stays read-only.
            plan=copy.deepcopy(plan);plan["tracks"],warnings=merge_track_rows(plan["tracks"])
            write(d/"inventory.json",inv);write(d/"plan.json",plan)
    # Only if the original chosen state remains unexecutable, revisit
    # the existing B4 candidate states under the same generic normalizer.
    # No new candidate, benchmark score, visual grade, or per-case rule.
    if z["status"]=="UNRECOVERABLE" and c["status"]!="PASS":
        alternatives=[]
        for q in c["candidates"]:
            b=Path(q["folder"]);i=b/"canonical_inventory.json";i=i if i.exists() else b/"inventory.json";p=b/"plan.json"
            if not i.exists() or not p.exists():continue
            iv,pl=read(i),read(p)
            try:lower(iv,pl)
            except Exception:continue
            val=validate_norm(iv,pl,d/f"alternative_{q['sample']:02d}")
            if pc.executable(val):alternatives.append((pc.validation_rank(val),-q["sample"],q,iv,pl,val))
        z["alternative_executable_count"]=len(alternatives)
        if alternatives:
            _,_,q,iv,pl,val=max(alternatives,key=lambda x:(x[0],x[1]))
            pl=copy.deepcopy(pl);pl["tracks"],_=merge_track_rows(pl["tracks"])
            write(d/"inventory.json",iv);write(d/"plan.json",pl)
            z.update(status="RECOVERABLE",validation=val,cpu_validation_wall_s=val["wall_seconds"],recovered_alternative_sample=q["sample"],recovery_rule="only no executable selected state; fixed CPU rank over cached B4 states")
    z["cpu_seconds"]=time.perf_counter()-start
    write(d/"reconciliation.json",z)
    if not diagnostic and z["status"] in ("UNCHANGED","UNRECOVERABLE"):
        new={**c,"version":DEST,"compiler_reconciliation":z,"source_initial_receipt":{"path":str(old_receipt(row)),"sha256":z["prior_coding_sha256"]}}
        if z["status"]=="UNRECOVERABLE" and c["status"]=="PASS":raise RuntimeError("final normalization invalidated a valid state")
        if z["status"]=="UNCHANGED":
            # Validation refreshed under exact final source; actual already
            # rendered proxy and independent review unchanged.
            new.update(selected_validation=z["validation"],gate_pass=bool(z["validation"]["gate_pass"]),delivery="GATE_ACCEPTED" if z["validation"]["gate_pass"] else "BUDGET_EXHAUSTED_EXECUTABLE_PROXY")
        write(new_receipt(row),new)
    return z
def combine(a,b):
    keys=pc.FIELDS;r={k:a.get(k,0)+b.get(k,0) for k in keys}
    for k in ("calls","successful_calls","images_sent_total","model_seconds_sum","unknown_core_usage_calls"):r[k]=a.get(k,0)+b.get(k,0)
    r["coverage"]={k:a.get("coverage",{}).get(k,0)+b.get("coverage",{}).get(k,0) for k in keys};r["complete_usage"]=a.get("complete_usage",True) and b.get("complete_usage",True)
    return r
def finish(row):
    """Qwen worker only for new executable states; no B4 or symbolic redraw."""
    p=new_receipt(row)
    if p.exists():return read(p)
    c=read(old_receipt(row));d=root(row);z=read(d/"reconciliation.json")
    assert z["status"] in ("RECOVERABLE","CHANGED_VALID")
    inv,plan,v=read(d/"inventory.json"),read(d/"plan.json"),z["validation"]
    st=time.perf_counter();orig_sem=c.get("semantic",{})
    pc.validate_state=validate_norm;pc.apply_patch=apply_patch
    sem=orig_sem
    if not orig_sem.get("audit_calls"):
        inv,plan,v,sem=pc.semantic(row,inv,plan,v,d/"semantic",42+z.get("recovered_alternative_sample",c["selected_sample"]))
    assert pc.executable(v)
    o=d/"final_render";o.mkdir(exist_ok=True);rr=o/"render.json";ir=v["fitted_ir"];assert sha(ir["path"])==ir["sha256"]
    if not rr.exists() or load(rr).get("status")!="PASS":
        rc=pc.cpu("v42_runner.py",["--ir",ir["path"],"--out",o,"--mode","render"],o/"render.log")
        if rc:raise RuntimeError("normalized proxy render failed")
    r=read(rr);assert r["status"]=="PASS" and r["ir_sha256"]==ir["sha256"]
    write(d/"final_inventory.json",inv);write(d/"final_plan.json",plan);rp=d/"render_prompt.txt";rp.write_text(row["prompt"].strip()+pc.color_suffix(read(ir["path"])))
    newcost=pc.accounting(d/"semantic")
    a={**c,"status":"PASS","version":DEST,"compile_ok":True,"gate_pass":bool(v.get("gate_pass")),"selected_validation":v,"semantic":sem,"proxy":r["proxy"],"render_prompt":{"path":str(rp),"sha256":sha(rp)},"final_ir":ir,"final_inventory":str(d/"final_inventory.json"),"final_plan":str(d/"final_plan.json"),"preview":v["preview"],"delivery":"GATE_ACCEPTED" if v.get("gate_pass") else "BUDGET_EXHAUSTED_EXECUTABLE_PROXY","render_seconds":r["render_seconds"],"proxy_cpu_wall_s":r["wall_seconds"],"compiler_reconciliation":z,"source_initial_receipt":{"path":str(old_receipt(row)),"sha256":sha(old_receipt(row))},"normalization_audit_cost":newcost}
    if "recovered_alternative_sample" in z:a["prior_selected_sample"]=c["selected_sample"];a["selected_sample"]=z["recovered_alternative_sample"]
    a["coding_cost"]=combine(c["coding_cost"],newcost);a["all_attempts_cost"]=combine(c.get("all_attempts_cost",c["coding_cost"]),newcost)
    a["coding_wall_seconds"]=c["coding_wall_seconds"]+max(z["cpu_seconds"],z.get("cpu_validation_wall_s",0))+time.perf_counter()-st
    n=pc.intervals(d);a["timing"]={k:c["timing"].get(k,0)+n.get(k,0) for k in set(c["timing"])|set(n)};a["coding_wall_basis"]=c["coding_wall_basis"]+"; plus normalization CPU / unused-audit / final proxy render (separate sequential receipts)"
    a["blind"]=pc.blind_review(row,v,d/"blind");a["finished_at"]=now();write(p,a)
    print("NORMALIZED FINAL",row["id"],a["status"],a["blind"].get("result",{}).get("score"),flush=True);return a
def main():
    a=argparse.ArgumentParser();a.add_argument("--diagnostic",action="store_true");x=a.parse_args();rows=read(X/"configs/coding_inputs.json")
    if x.diagnostic:rows=[r for r in rows if old_receipt(r).exists() and read(old_receipt(r))["status"]!="PASS"]
    else:assert all(old_receipt(r).exists() for r in rows)
    with cf.ThreadPoolExecutor(max_workers=4) as pool:rs=list(pool.map(lambda r:check(r,x.diagnostic),rows))
    write(X/"reports"/("compiler_norm_diagnostic.json" if x.diagnostic else "compiler_norm_reconciliation.json"),{"status":"PASS","at":now(),"planned":len(rows),"rows":rs,"unchanged":sum(r["status"]=="UNCHANGED" for r in rs),"recoverable":sum(r["status"]=="RECOVERABLE" for r in rs),"changed_valid":sum(r["status"]=="CHANGED_VALID" for r in rs),"unrecoverable":sum(r["status"]=="UNRECOVERABLE" for r in rs),"no_new_initial_coding":True})
    print("NORMALIZATION REPLAY",[(r["task"],r["status"]) for r in rs],flush=True)
if __name__=="__main__":main()
