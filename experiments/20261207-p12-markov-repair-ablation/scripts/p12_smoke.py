"""Mandatory 1-task empirical API, context-scaling and blind-render gate.
A separate fixed-state 3-request diagnostic handles natural early stopping
without changing the measured arms' stopping behavior.
"""
from common import *
from p12_run_arms import r0,sys_msg,current_msg,vlm_schema,run_arm
from p12_freeze import ARMS
from p12_transport import request,strict_json,accounting,images,compact
from ir_v3 import repair_schema,validate
import concurrent.futures as cf,sys
TASK="tc_spatial_0018"
def fixed_probe(row,arm):
    inv,plan,v=r0(row);vision=arm in ("A1_stateful_vlm","A2_stateless_vlm");history=arm in ("A1_stateful_vlm","A3_stateful_sym")
    root=X/"artifacts/transport_smoke"/arm;sysm=sys_msg(row,inv,vision);usr=current_msg(plan,v,vision)
    prior=[];curve=[]
    # Fixed IR, fixed image. Only history length changes. Reuse actual matching round 1 from the natural smoke.
    p=X/"artifacts/arms"/arm/TASK/"round_1/llm"
    sc=vlm_schema(inv) if vision else repair_schema(inv)
    for r in range(1,4):
        msgs=[sysm]+(prior if history else [])+[usr]
        if r==1 and (p/"content.txt").exists():
            txt=(p/"content.txt").read_text();c=accounting(p);source="measured smoke round1 (reused; no double charge)"
            from p12_transport import payload
            assert read(p/"result.json")["request_sha256"]==canonical(payload(msgs,sc))
        else:
            d=root/f"round_{r}";txt=request(msgs,d,schema=sc);c=accounting(d);source="additional fixed-state transport diagnostic"
        z=strict_json(txt);validate(z,sc)
        assert c["successful_calls"]==1 and c["coverage"]["input_tokens"]==c["calls"]
        curve.append({"r":r,"input_tokens":c["input_tokens"],"images":images(msgs),"cost":c,"source":source})
        prior.extend([usr,{"role":"assistant","content":txt}])
    ts=[z["input_tokens"] for z in curve];im=[z["images"] for z in curve]
    passed=bool(ts[0]<ts[1]<ts[2] if history else ts[0]==ts[1]==ts[2])
    assert im==([1,2,3] if vision and history else [1,1,1] if vision else [0,0,0])
    return {"arm":arm,"status":"PASS" if passed else "FAIL","curve":curve}
def main():
    row=next(r for r in read(X/"configs/p12_manifest.json")["rows"] if r["id"]==TASK)
    start=time.monotonic()
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        natural=list(ex.map(lambda a:run_arm(row,a),ARMS))
    # Natural smoke's API completions must be real structured low-effort responses.
    compatibility=[]
    for q in natural:
        for r in q["rounds"]:
            d=X/"artifacts/arms"/q["arm"]/TASK/f"round_{r['round']}"/"llm"
            resp=[read(p) for p in d.glob("attempt_*/model_receipt.json")]
            compatibility.extend({"arm":q["arm"],"round":r["round"],"images":z["images_in_request"],"status":z["status"],"http_status":z.get("http_status"),"effort":z["effort"],"usage":z.get("usage"),"error":z.get("error")} for z in resp)
    # At least one actual image+structured_outputs+low request must finish successfully.
    low_visual=any(z["http_status"]==200 and z["images"] and z["effort"]=="low" and z["status"]=="PASS" for z in compatibility)
    assert low_visual and all(z["http_status"]==200 and z["status"]=="PASS" for z in compatibility),compatibility
    # Run independent fixed-state probes and exact fresh-frame review concurrently.
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        futures=[ex.submit(fixed_probe,row,a) for a in ARMS[:4]]
        cmd=[sys.executable,str(X/"scripts/p12_blind_eval.py"),"--task",TASK,"--workers","5"]
        blind=ex.submit(subprocess.run,cmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},check=True)
        probes=[f.result() for f in futures];blind.result()
    b=read(X/"reports/blind_smoke.json")
    assert b["status"]=="PASS" and len([z for z in b["links"] if z["kind"]=="main"])==6
    z={"status":"PASS" if all(p["status"]=="PASS" for p in probes) else "FAIL","task":TASK,"at":now(),"wall_seconds":time.monotonic()-start,"image_structured_low_compatibility":low_visual,"natural_arms":[{"arm":q["arm"],"rounds":q["repair_rounds"],"stop":q["stop_reason"],"input_curve":[r["cost"]["input_tokens"] for r in q["rounds"]],"image_curve":[r["images_in_request"] for r in q["rounds"]],"compile_ok":q["final"]["compile_ok"]} for q in natural],"fixed_state_probes":probes,"probe_cost_excluding_reused_round1":accounting(X/"artifacts/transport_smoke"),"blind_review":"PASS","blind_unique":b["n_unique"],"compatibility_attempts":compatibility,"separate_diagnostic_not_in_main_cost":True}
    write(X/"reports/smoke_gate.json",z);print(now(),"SMOKE_GATE",z["status"],[(p["arm"],[x["input_tokens"] for x in p["curve"]]) for p in probes],flush=True)
    return int(z["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
