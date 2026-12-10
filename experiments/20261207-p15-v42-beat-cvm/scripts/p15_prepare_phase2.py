"""The two arms differ only in routed use and sealed style reference source."""
from common import *
import argparse
def verify_freeze():
    a=read(X/"reports/v42_frozen_manifest.json")
    assert a["status"]=="PASS" and a["version"]=="v4.2"
    assert a["phase1_audit_sha256"]==sha(X/"reports/phase1_proxy_audit_v42.json")
    assert a["manual_visual_qa_sha256"]==sha(X/"reports/phase1_manual_qa.md")
    assert a["manifest_sha256"]==sha(X/"configs/p15_manifest.json")
    for f,z in a["source_sha256"].items():assert sha(X/"scripts"/f)==z,f
    for f,z in a["selected_sha256"].items():assert sha(f)==z,f
    return a
def generation():
    verify_freeze();m=read(X/"configs/p15_manifest.json");jobs=[];todo=[]
    for c in m["cases"]:
        pid=c["id"];cp=X/"reports/coding"/read(X/"reports/v42_frozen_manifest.json")["coding_receipt_version"]/(pid+".json");code=read(cp)
        for arm in ("v42_full","v42_integrated"):
            sid=f"p15__{arm}__{pid}";passed=bool(c["route"]["decision"]["fail_closed_pass"]);reuse=(arm=="v42_integrated" and passed)
            style=c["style_ref"] if arm=="v42_full" else (None if reuse else c["draft_ref"])
            j=dict(id=sid,pilot=pid,method=arm,version="v4.2",type="ref" if not reuse else "pure",backbone="qwen" if not reuse else "none",difficulty=c["difficulty"],benchmark=c["benchmark"],category=c["category"],seed=42,steps=20,keep=5,prompt_path=c["prompt_path"],prompt_sha256=c["prompt_sha256"],coding_receipt=str(cp),output=str(X/"artifacts/videos"/sid/"candidate.mp4"),receipt=str(X/"reports/runs"/(sid+".json")),style_ref=style,render_required=not reuse,route=("PASS_REUSE_PURE" if passed else "FAIL_CODE") if arm=="v42_integrated" else "UNCONDITIONAL_CODE",source_mosaic=c["draft_ref_origin"] if arm=="v42_integrated" else "P8_P9_FULL20_SEALED")
            assert sha(j["prompt_path"])==j["prompt_sha256"]
            if reuse:
                v=c["route"]["pure20_video"];assert sha(v["path"])==v["sha256"]
                j["output"]=v["path"];j["keep"]=0;j["coding_receipt"]=None
                write(j["receipt"],{"id":sid,"pilot":pid,"status":"PASS","reused_pure":True,"worker":{"video":v,"status":"PASS","source":"sealed Pure20 equivalent under P13 parity-verified sampler; not a new per-task resume","nfe_policy":22},"route":c["route"]["decision"],"source_video_sha256":v["sha256"]})
            elif code["status"]!="PASS":
                write(j["receipt"],{"id":sid,"pilot":pid,"status":"SKIP","reason":"no executable frozen v4.2 coding proxy","coding_receipt_sha256":sha(cp)})
            else:
                assert style and sha(style["path"])==style["sha256"]
                assert sha(code["proxy"]["path"])==code["proxy"]["sha256"] and sha(code["render_prompt"]["path"])==code["render_prompt"]["sha256"]
                todo.append(j)
            jobs.append(j)
    assert len(jobs)==40 and sum(not j["render_required"] for j in jobs)==3
    write(X/"configs/render_jobs.json",jobs);write(X/"configs/new_h3_jobs.json",todo)
    tasks=[]
    for i,c in enumerate(ALLOWED):
        f=X/"configs/dynamic_render_slots"/f"ref_slot_{i}.json";write(f,todo)
        tasks.append({"id":f.stem,"preferred_card":c,"command":[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/p15_ref_dynamic.py"),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/ref_groups"/(f.stem+".json"))})
    write(X/"configs/phase2_render_tasks.json",tasks)
    write(X/"reports/render_matrix.json",{"status":"PASS","standalone_planned":20,"integrated_planned":20,"integrated_reused_pure":3,"new_h3_jobs":len(todo),"standalone_new":sum(j["method"]=="v42_full" for j in todo),"integrated_new":sum(j["method"]=="v42_integrated" for j in todo),"at":now(),"manifest_sha256":sha(X/"configs/render_jobs.json")})
    print("P15 H3",len(todo),"new jobs; 3 fixed-route reused Pure20 outputs; dynamic slots",len(tasks),flush=True)

def eval_():
    verify_freeze();m=read(X/"configs/p15_manifest.json");cases={c["id"]:c for c in m["cases"]};jobs=read(X/"configs/render_jobs.json")
    q=[];obj=[];reuse=[];missing=[]
    for j in jobs:
        r=load(j["receipt"])
        if r.get("status")!="PASS":missing.append(j["id"]);continue
        w=r["worker"];assert sha(w["video"]["path"])==w["video"]["sha256"]
        if r.get("reused_pure"):
            old=cases[j["pilot"]]["history_methods"]["pure"]
            # Reuse already evaluated task metrics. Only fill genuinely absent
            # original appearance/naturalness or blind scores on the same file.
            reuse.append(j["id"])
            if old.get("vlm_score") is None:
                dest=X/"reports/evaluation"/(j["id"]+".json")
                q.append(dict(id=j["id"]+":final",kind="final",job=j,result=str(dest)))
            # Missing Pure appearance is filled ONCE below, and its receipt
            # is shared by the integrated PASS arm.
            continue
        assert [s["proxy_rows"] for s in w["step_trace"]]==[18870]*5+[0]*15 and all(s["style_active"] for s in w["step_trace"])
        assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
        if j["difficulty"]=="Medium":
            for k in ("objective","objective_calibrated"):obj.append(dict(id=j["id"]+":"+k,kind=k,job=j,result=str(X/"reports"/k/(j["id"]+".json"))))
        for k in ("final","style"):
            q.append(dict(id=j["id"]+":"+k,kind=k,job=j,result=str(X/"reports"/("style_eval" if k=="style" else "evaluation")/(j["id"]+".json"))))
    pure_fills=[]
    for c in m["cases"]:
        old=c["history_methods"]["pure"]
        if old.get("appearance") is not None and old.get("naturalness") is not None:continue
        sid="p15__pure_style_fill__"+c["id"];v=old["video"];assert sha(v["path"])==v["sha256"]
        j={"id":sid,"pilot":c["id"],"method":"pure_style_fill","type":"pure","difficulty":c["difficulty"],"benchmark":c["benchmark"],"prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"receipt":str(X/"reports/runs"/(sid+".json"))}
        write(j["receipt"],{"id":sid,"pilot":c["id"],"status":"PASS","reused_pure":True,"worker":{"video":v},"note":"fill missing appearance only on historical Pure20 video; no generation"})
        dest=X/"reports/style_eval"/(sid+".json");q.append(dict(id=sid+":style",kind="style",job=j,result=str(dest)));pure_fills.append(c["id"])
    write(X/"reports/pure_style_fill_plan.json",{"status":"PASS","tasks":pure_fills,"no_old_generation":True,"at":now()})
    # Prioritize expensive Hard requests first; all judgments remain arm-blind.
    q.sort(key=lambda r:(not (r["kind"]=="final" and r["job"]["difficulty"]=="Hard"),r["job"]["benchmark"],r["id"]))
    write(X/"configs/eval_queue.json",obj+q)
    tasks=[]
    # One resident objective replica is sufficient for the frozen 22 new
    # Medium videos. The other dynamic slots are Qwen (can be leased later).
    if obj:
        f=X/"configs/eval_objective_queue.json";write(f,obj)
        tasks.append({"id":"objective_slot_0","preferred_card":ALLOWED[0],"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p15_objective_dynamic.py"),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/objective_groups/objective_slot_0.json")})
    for i,c in enumerate(ALLOWED):
        f=X/"configs/dynamic_eval_slots"/f"qwen_slot_{i}.json";write(f,q)
        tasks.append({"id":f.stem,"preferred_card":c,"queue_kind":"qwen","command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p15_eval_dynamic.py"),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/qwen_groups"/(f.stem+".json"))})
    write(X/"configs/eval_tasks.json",tasks)
    write(X/"reports/eval_matrix.json",{"objective_calls":len(obj),"qwen_jobs":len(q),"reused_pure":reuse,"missing_delivery":missing,"at":now(),"exact_protocol":True})
    print("P15 EVALUATION",len(obj),"objective receipts",len(q),"Qwen jobs,",len(tasks),"slots",flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["render","eval"]);z=a.parse_args();generation() if z.mode=="render" else eval_()
if __name__=="__main__":main()
