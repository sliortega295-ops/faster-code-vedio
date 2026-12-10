"""CPU-only deterministic replay of original model outputs, with no model calls.
No Stage 2 was emitted for rejected inventories: never impute end-to-end rates.
"""
from common import *
from ir_v3 import expand
from p6_runner import run
import importlib.util,collections,concurrent.futures as cf
OLD=X.parent/"20261201-p6-qwen-ir-v3"
def parse(s):
    s=s.rsplit("</think>",1)[-1].strip()
    if s.startswith("```"):s=s.split("\n",1)[1].rsplit("```",1)[0].strip()
    def pairs(x):
        out={}
        for k,v in x:
            if k in out:raise ValueError("duplicate JSON key "+k)
            out[k]=v
        return out
    return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite "+x)))
def category(msg):
    for p in ("parts only when shape=custom","unknown template","expanded entity count outside 1..48","model returned stop / empty=True"):
        if msg.startswith(p):return p
    return msg.split(":")[0]
def replay(path,old):
    before=read(path);d=path.parent;pilot=before["pilot"];sample=before["sample"];out=X/"artifacts/offline_replay"/pilot/f"sample_{sample:02d}"
    out.mkdir(parents=True,exist_ok=True)
    src=d/"turns/inventory/content.txt";p=d/"turns/plan/content.txt"
    r={"pilot":pilot,"sample":sample,"source_initial":str(path),"source_initial_sha256":sha(path),"old_stage1_ok":bool(before["inventory_ok"]),"old_stage2_ok":bool(before["plan_ok"]),"old_full_compile":bool(before.get("validation",{}).get("compile_ok")),"old_accepted":bool(before.get("validation",{}).get("gate_pass")),"old_error":category(before.get("error",{}).get("message","")) if not before["inventory_ok"] else None,"new_stage1_ok":False,"new_full_compile":None,"new_accepted":None,"source_inventory_sha256":sha(src) if src.exists() else None,"source_plan_sha256":sha(p) if p.exists() else None}
    if not src.exists():
        r.update(replay_status="NO_SAVED_INVENTORY",new_stage1_error="no original inventory output");write(out/"replay.json",r);return r
    try:
        inv=parse(src.read_text());warnings=[]
        try:old.expand(inv);r["old_expand_reproduced"]=True
        except ValueError as e:r["old_expand_reproduced"]=False;r["old_expand_error"]=str(e)
        es,_=expand(inv,warnings=warnings);r.update(new_stage1_ok=True,entity_count=len(es),inventory_warnings=warnings)
    except Exception as e:
        r.update(replay_status="STAGE1_INVALID",new_stage1_error=str(e));write(out/"replay.json",r);return r
    if not p.exists():
        r.update(replay_status="NO_SAVED_STAGE2");write(out/"replay.json",r);return r
    try:
        plan=parse(p.read_text());assert canonical(inv)==canonical(read(d/"inventory.json")) and canonical(plan)==canonical(read(d/"plan.json"))
        write(out/"inventory.json",inv);write(out/"plan.json",plan)
        v=run(inv,plan,out,preview=False);w=read(out/"world_full.json") if (out/"world_full.json").exists() else {}
        ex=read(out/"extended.json") if (out/"extended.json").exists() else {}
        prior=read(d/"validation_0/extended.json");ov=before["validation"]
        old_errors=[x["code"] for x in prior["errors"]];new_errors=[x["code"] for x in ex.get("errors",[])]
        r.update(replay_status=v["status"],new_full_compile=bool(v["compile_ok"] and v["status"]=="PASS"),new_accepted=bool(v["gate_pass"]),old_world=ov.get("world_pass"),new_world=v.get("world_pass"),old_projection=ov.get("projection_pass"),new_projection=v.get("projection_pass"),old_extended=ov.get("extended_pass"),new_extended=v.get("extended_pass"),old_errors=old_errors,new_errors=new_errors,contract_audit=ex.get("contract_audit",[]),observed_event_onsets=ex.get("observed_event_onsets",{}),old_ir_sha256=sha(d/"validation_0/lowered_ir.json"),new_ir_sha256=sha(out/"lowered_ir.json") if (out/"lowered_ir.json").exists() else None,
                 fixed_signal_codes=sorted(set(old_errors)-set(new_errors)),new_signal_codes=sorted(set(new_errors)-set(old_errors)))
        r["geometry_and_old_rulers_equal"]=(r["old_ir_sha256"]==r["new_ir_sha256"] and r["old_world"]==r["new_world"] and r["old_projection"]==r["new_projection"])
    except Exception as e:r.update(replay_status="REPLAY_ERROR",error=err(e))
    write(out/"replay.json",r);return r
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="";m=read(OLD/"configs/p6_manifest.json")
    # Import the immutable predecessor compiler read-only; no bytecode written.
    import sys
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location("old_frozen_ir",OLD/"scripts/ir_v3.py");old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    paths=[OLD/"artifacts/coding"/f"p6__v3_candidates__{r['id']}"/f"sample_{i:02d}"/"initial.json" for r in m["rows"] for i in range(4)]
    assert len(paths)==96 and all(p.is_file() for p in paths)
    rows=[]
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        for f in cf.as_completed([pool.submit(replay,p,old) for p in paths]):
            r=f.result();rows.append(r);print(r["pilot"],r["sample"],r["old_stage1_ok"],r["new_stage1_ok"],r["replay_status"],r["new_accepted"],flush=True)
    rows.sort(key=lambda r:(r["pilot"],r["sample"]));s2=[r for r in rows if r["old_stage2_ok"]]
    olderr=collections.Counter(r["old_error"] for r in rows if r["old_error"])
    newerr=collections.Counter(category(r["new_stage1_error"]) for r in rows if r.get("new_stage1_error"))
    raw_before=collections.Counter(c.split(":")[0] for r in s2 for c in r.get("old_errors",[]))
    raw_after=collections.Counter(c.split(":")[0] for r in s2 for c in r.get("new_errors",[]))
    unchanged=all(sha(r["source_initial"])==r["source_initial_sha256"] and (not r["source_inventory_sha256"] or sha(Path(r["source_initial"]).parent/"turns/inventory/content.txt")==r["source_inventory_sha256"]) and (not r["source_plan_sha256"] or sha(Path(r["source_initial"]).parent/"turns/plan/content.txt")==r["source_plan_sha256"]) for r in rows)
    prior=read(OLD/"reports/frozen_protocol.json")
    unchanged=unchanged and all(sha(OLD/f)==h for f,h in prior["source_hashes"].items())
    stats={"n_candidates":len(rows),"old_stage1_valid":sum(r["old_stage1_ok"] for r in rows),"new_stage1_valid":sum(r["new_stage1_ok"] for r in rows),"old_stage1_errors":dict(olderr),"new_stage1_errors":dict(newerr),"recovered_by_original_failure":dict(collections.Counter(r["old_error"] for r in rows if not r["old_stage1_ok"] and r["new_stage1_ok"])),"stage2_saved":len(s2),"missing_stage2_after_rescue":sum(r["replay_status"]=="NO_SAVED_STAGE2" for r in rows),"old_full_compile_on_saved":sum(r["old_full_compile"] for r in s2),"new_full_compile_on_saved":sum(r["new_full_compile"] is True for r in s2),"old_accepted_on_saved":sum(r["old_accepted"] for r in s2),"new_accepted_on_saved":sum(r["new_accepted"] is True for r in s2),"old_world_pass_on_saved":sum(r.get("old_world") is True for r in s2),"new_world_pass_on_saved":sum(r.get("new_world") is True for r in s2),"old_projection_pass_on_saved":sum(r.get("old_projection") is True for r in s2),"new_projection_pass_on_saved":sum(r.get("new_projection") is True for r in s2),"old_extended_error_counts":dict(raw_before),"new_extended_error_counts":dict(raw_after),"contract_audit_counts":dict(collections.Counter(x["code"] for r in s2 for x in r.get("contract_audit",[]))),"unchanged_geometry_and_original_rulers":sum(r.get("geometry_and_old_rulers_equal") is True for r in s2),"predecessor_sources_and_raw_outputs_unchanged":unchanged}
    ok=(unchanged and len(s2)==18 and all(r["new_stage1_ok"] for r in rows if r["old_stage1_ok"]) and all(r["new_full_compile"] and r.get("geometry_and_old_rulers_equal") for r in s2) and not any(k in newerr for k in ("parts only when shape=custom","unknown template")) and stats["new_stage1_valid"]>stats["old_stage1_valid"] and not raw_after.get("missing_requirement",0) and not raw_after.get("requirement_mismatch",0))
    report={"status":"PASS" if ok else "FAIL","at":now(),"method":"actual saved model outputs only, no model or GPU calls; full headless replay limited to saved Stage 2 outputs","statistics":stats,"rows":rows}
    write(X/"reports/offline_replay.json",report);print(json.dumps(stats,ensure_ascii=False),flush=True)
    return int(not ok)
if __name__=="__main__":raise SystemExit(main())
