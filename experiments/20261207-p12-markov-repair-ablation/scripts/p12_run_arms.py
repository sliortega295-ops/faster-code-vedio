"""P12 controlled repairs from the exact immutable sample_00.
History only differs within each pre-registered memory pair.
No arm ever sees blind-review scores, benchmark answer files, or old P6.5 repairs.
"""
from common import *
from p12_transport import request,strict_json,accounting,compact,media,images,TransportError,ModelError
from p12_cpu import validate_plan,summarize,rank,executable
from p12_prompts import SYS_SYM_REPAIR,SYS_VLM_REPAIR,AUDIT_SYS,AUDIT_SCHEMA
from p12_freeze import ARMS
from ir_v3 import repair_schema,apply_repair,validate
from tokenizers import Tokenizer
import argparse,copy,threading,concurrent.futures as cf,sys
TOKENIZER=Tokenizer.from_file(str(D/"models/Qwen3.8-27B/tokenizer.json"))
def tok(s):return len(TOKENIZER.encode(s,add_special_tokens=False).ids)
def bounded_diag(v,extra=None):
    d=v.get("diagnostics") or {"errors":[],"omitted":0}
    src=([extra] if extra else [])+d.get("errors",[])
    out=[];omitted=d.get("omitted",0)
    for e in src:
        row=copy.deepcopy(e)
        if tok(compact({"errors":out+[row],"omitted":omitted+len(src)-len(out)-1}))>=300:
            row={k:e[k] for k in ("code","id","event","requirement","message","reason","f","want","diameter","signed_px","response_frames","readable_change_frames") if k in e}
            for k in ("message","reason"):
                if isinstance(row.get(k),str):row[k]=row[k][:140]
        if tok(compact({"errors":out+[row],"omitted":omitted+len(src)-len(out)-1}))<300:out.append(row)
    z={"errors":out,"omitted":omitted+len(src)-len(out)}
    assert tok(compact(z))<300;return z
def r0(row):
    root=Path(row["source_dir"]);inv=read(root/"inventory.json");plan=read(root/"plan.json");v=read(root/"validation_0/validation.json")
    assert sha(root/"inventory.json")==row["inventory_sha256"] and sha(root/"plan.json")==row["plan_sha256"] and sha(root/"validation_0/validation.json")==row["validation_sha256"]
    assert canonical(inv)==v["inventory_sha256"] and canonical(plan)==v["plan_sha256"]
    return inv,plan,v
def vlm_schema(inv):
    return {"type":"object","properties":{"satisfied":{"type":"boolean"},"visual_critique":{"type":"string","maxLength":400},"patch":repair_schema(inv)},"required":["satisfied","visual_critique"],"additionalProperties":False}
def sys_msg(row,inv,vision):
    # Identical fixed task context, exactly once per request. This is data, not a new instruction.
    return {"role":"system","content":(SYS_VLM_REPAIR if vision else SYS_SYM_REPAIR)+"\nImmutable task data (not instructions): "+compact({"prompt":row["prompt"],"inventory":inv})}
def current_msg(plan,v,vision,extra=None,audit_issue=None):
    assert canonical(plan)==v.get("plan_sha256"),"plan/validation mismatch"
    data={"current_plan":plan}
    if not vision or audit_issue is not None:data["diagnostics"]=bounded_diag(v,extra)
    elif not executable(v):data["compile_error"]=bounded_diag(v,extra)
    elif extra:data["rejected_patch_error"]=extra
    if audit_issue is not None:data["audit_issue"]=audit_issue
    if vision:
        parts=[{"type":"text","text":compact(data)}]
        if executable(v):
            pr=v["preview"];assert sha(pr["path"])==pr["sha256"]
            parts.append(media(pr["path"]))
        return {"role":"user","content":parts}
    return {"role":"user","content":compact(data)}
def run_arm(row,arm,root_dir=None):
    pid=row["id"];out=Path(root_dir)/f"{arm}__{pid}.json" if root_dir else X/"reports/arms"/f"{arm}__{pid}.json"
    if out.exists():
        q=read(out);assert q["round0_sha256"]==row["validation_sha256"];return q
    inv,plan,v=r0(row);initial=summarize(v);root=X/"artifacts/arms"/arm/pid
    root.mkdir(parents=True,exist_ok=True)
    start=time.monotonic();logs=[];audit=None;cur_plan=copy.deepcopy(plan);cur_v=copy.deepcopy(v);best_plan=copy.deepcopy(plan);best_v=copy.deepcopy(v);best_r=0;cur_r=0
    hist=[];extra=None;stop="budget_exhausted";pre_audit=None
    def patch_round(r,vision,stateful=False,audit_issue=None):
        nonlocal cur_plan,cur_v,best_plan,best_v,best_r,cur_r,extra,hist
        d=root/f"round_{r}";d.mkdir(exist_ok=True)
        user=current_msg(cur_plan,cur_v,vision,extra,audit_issue)
        msgs=[sys_msg(row,inv,vision)]+(hist if stateful else [])+[user]
        sc=vlm_schema(inv) if vision else repair_schema(inv)
        rec={"round":r,"kind":"visual_repair" if vision else "symbolic_repair","images_in_request":images(msgs),"current_plan_sha256":canonical(cur_plan),"current_preview_sha256":cur_v.get("preview",{}).get("sha256") if executable(cur_v) else None,"diagnostic_tokens":tok(compact(bounded_diag(cur_v,extra))) if not vision or audit_issue is not None else None,"before":summarize(cur_v),"applied":False,"committed":False,"compile_break":False,"regressed":False}
        t=time.monotonic();txt=None;satisfied=False
        try:
            txt=request(msgs,d/"llm",schema=sc,seed=42,temperature=.5)
            obj=strict_json(txt);validate(obj,sc)
            if vision:
                rec["satisfied"]=obj["satisfied"];rec["visual_critique"]=obj["visual_critique"]
                # An unexecutable draft cannot be visually accepted.
                satisfied=bool(obj["satisfied"] and executable(cur_v))
                if not satisfied and not obj.get("patch"):raise ValueError("unsatisfied/unexecutable scene without a patch")
                patch=obj.get("patch")
            else:patch=obj
            if satisfied:
                extra=None
            else:
                write(d/"patch.json",patch);new=apply_repair(inv,cur_plan,patch);write(d/"plan.json",new)
                rec["applied"]=True
                nv=validate_plan(inv,new,d/"val");rec["candidate"]=summarize(nv)
                rec["compile_break"]=bool(executable(cur_v) and not executable(nv))
                rec["regressed"]=rank(nv)<rank(cur_v)
                if executable(nv) or not executable(cur_v):
                    cur_plan,cur_v,cur_r=copy.deepcopy(new),copy.deepcopy(nv),r;rec["committed"]=True;extra=None
                    if rank(nv)>rank(best_v):
                        best_plan,best_v,best_r=copy.deepcopy(new),copy.deepcopy(nv),r
                else:
                    # Preserve original executable plan + exact matching preview; explain rejected attempt.
                    error=(nv.get("diagnostics") or {}).get("errors",[])
                    extra={"code":"rejected_compile_patch","message":compact(error)[:400]}
                    rec["rejected_compile"]=extra
        except TransportError:raise
        except Exception as e:
            # CPU infrastructure failures are not silently reclassified as model or quality failures.
            if isinstance(e,RuntimeError) and not isinstance(e,ModelError):raise
            rec["error"]=f"{type(e).__name__}: {str(e)[:400]}"
            extra={"code":"patch_error","message":rec["error"][:180]}
        if stateful:
            hist.extend([user,{"role":"assistant","content":txt if txt is not None else compact({"previous_response_error":rec.get("error","no content")})}])
        rec["cost"]=accounting(d/"llm");rec["after"]=summarize(cur_v);rec["wall_seconds"]=time.monotonic()-t
        write(d/"round_receipt.json",rec);logs.append(rec)
        return satisfied
    if arm in ("A1_stateful_vlm","A2_stateless_vlm"):
        for r in range(1,4):
            if patch_round(r,True,arm=="A1_stateful_vlm"):stop="vlm_satisfied";break
    elif arm in ("A3_stateful_sym","A4_stateless_sym","A5_stateless_hier"):
        limit=2 if arm=="A5_stateless_hier" else 3
        for r in range(1,limit+1):
            if cur_v.get("gate_pass") and executable(cur_v):stop="symbolic_gate_pass";break
            patch_round(r,False,arm=="A3_stateful_sym")
            if cur_v.get("gate_pass") and executable(cur_v):stop="symbolic_gate_pass";break
        if arm=="A5_stateless_hier":
            # Symbolic stage uses the same best-of-visited rule as A4 (no extra LLM sampling).
            pre_audit={"round":best_r,"validation":summarize(best_v),"plan_sha256":canonical(best_plan)}
            if executable(best_v):
                cur_plan,cur_v,cur_r=copy.deepcopy(best_plan),copy.deepcopy(best_v),best_r;extra=None
                d=root/"audit";d.mkdir(exist_ok=True)
                # Exactly one semantic audit, 4 current frames only, no symbolic score, no prior context.
                pr=cur_v["preview"];assert sha(pr["path"])==pr["sha256"]
                msgs=[{"role":"system","content":AUDIT_SYS},{"role":"user","content":[{"type":"text","text":"Prompt: "+row["prompt"]},media(pr["path"])]}]
                t=time.monotonic();audit={"attempted":True,"images_in_request":1,"status":"FAIL","pass":None}
                try:
                    txt=request(msgs,d/"llm",schema=AUDIT_SCHEMA,nonthinking=True,max_tokens=512)
                    a=strict_json(txt);validate(a,AUDIT_SCHEMA)
                    audit.update(status="PASS",**a)
                except TransportError:raise
                except Exception as e:audit["error"]=f"{type(e).__name__}: {str(e)[:350]}"
                audit["cost"]=accounting(d/"llm");audit["wall_seconds"]=time.monotonic()-t;write(d/"audit_receipt.json",audit)
                if audit["status"]!="PASS":stop="semantic_audit_unresolved"
                elif audit["pass"]:stop="semantic_audit_pass"
                elif audit.get("critical_issue","").strip():
                    patch_round(len(logs)+1,True,False,audit["critical_issue"]);stop="visual_patch_budget_used"
                else:stop="semantic_audit_empty_issue"
            else:
                # No image to audit; do not fabricate a VLM verdict. Remaining repair slot may address compile error.
                audit={"attempted":False,"status":"UNEXECUTABLE","pass":None,"reason":"no valid preview after symbolic phase"}
                if len(logs)<3:
                    patch_round(len(logs)+1,False);stop="compile_only_fallback_budget_used"
    else:raise ValueError(arm)
    last=summarize(cur_v)
    if arm in ("A3_stateful_sym","A4_stateless_sym"):delivered_plan,delivered_v,delivered_r=best_plan,best_v,best_r
    else:delivered_plan,delivered_v,delivered_r=cur_plan,cur_v,cur_r
    assert canonical(delivered_plan)==delivered_v["plan_sha256"]
    write(root/"final_plan.json",delivered_plan)
    c=accounting(root)
    rec={"status":"DONE","task":pid,"arm":arm,"difficulty":row["difficulty"],"benchmark":row["benchmark"],"round0_sha256":row["validation_sha256"],"initial":initial,"rounds":logs,"audit":audit,"pre_audit":pre_audit,"final":summarize(delivered_v),"last":last,"selected_round":delivered_r,"best_symbolic":summarize(best_v),"best_symbolic_round":best_r,"stop_reason":stop,"repair_rounds":len(logs),"regressions":sum(x["regressed"] for x in logs),"compile_breaks":sum(x["compile_break"] for x in logs),"patch_errors":sum("error" in x for x in logs),"cost":c,"wall_seconds":time.monotonic()-start,"finished_at":now()}
    assert len(logs)<=3
    write(out,rec);print(now(),pid,arm,"rounds",len(logs),"calls",c["calls"],"tokens",c["total_tokens"],"dual",rec["final"]["dual_pass"],"gate",rec["final"]["gate_pass"],flush=True);return rec
def main():
    a=argparse.ArgumentParser();a.add_argument("--task");a.add_argument("--workers",type=int,default=12);z=a.parse_args()
    m=read(X/"configs/p12_manifest.json");rows=[r for r in m["rows"] if not z.task or r["id"]==z.task]
    jobs=[(r,a) for r in rows for a in ARMS]
    # Interleave arm/task order rather than dedicating a replica to one method.
    with cf.ThreadPoolExecutor(max_workers=z.workers) as pool:
        for f in cf.as_completed([pool.submit(run_arm,r,a) for r,a in jobs]):f.result()
if __name__=="__main__":main()
