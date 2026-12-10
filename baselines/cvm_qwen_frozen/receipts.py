from common import *
SPEC=read(X/"configs/stage_spec.json");METHOD=SPEC["method"];PLANNED=SPEC["planned"]
def maybe(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def result_path(j,k):return X/"reports"/k/(j["id"]+".json")
def generation_pass(j,verify=False):
    r=maybe(j["receipt"])
    if r.get("status")!="PASS":return False
    w=r["worker"];v=w["video"]
    assert r["id"]==j["id"] and w["method"]==METHOD
    assert v["path"]==j["output"] and Path(v["path"]).is_file() and v["sha256"]
    assert (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(960,544,124,24,1)
    assert w["coding_receipt"]==j["coding_receipt"] and w["style_reference"]==j["style_ref"]
    c=read(j["coding_receipt"]);assert w["proxy"]["sha256"]==c["proxy"]["sha256"]
    assert w["reference_policy"]=={"base":["image"],"full":["image","video"]}
    assert w["seed"]==42 and w["steps"]==20 and w["keep"]==5
    traces=w["step_trace"];assert len(traces)==20
    assert [x["step"] for x in traces]==list(range(1,21))
    assert [x["proxy_active"] for x in traces]==[True]*5+[False]*15
    assert all(x["style_active"] is True for x in traces)
    base=w["condition_shapes"]["base_rows"][0];full=w["condition_shapes"]["full_rows"][0]
    assert base>0 and full>base and all(t["condition_rows"]==(full if i<5 else base) and t["proxy_rows"]==(full-base if i<5 else 0) for i,t in enumerate(traces))
    if verify:assert sha(v["path"])==v["sha256"],"new video hash mismatch"
    return True
def eval_pass(j,k):
    p=result_path(j,k);r=maybe(p)
    if r.get("status")!="PASS":return False
    assert generation_pass(j)
    v=read(j["receipt"])["worker"]["video"]
    assert r["video_sha256"]==v["sha256"],"valid score receipt does not match delivered video"
    assert isinstance(r.get("result"),dict)
    return True
def required(j):return ("evaluation","style_eval","objective","objective_calibrated") if j["difficulty"]=="Medium" else ("evaluation","style_eval")
def verification(jobs):
    delivered=[];missing=[];tech=[]
    for j in jobs:
        if generation_pass(j,True):
            delivered.append(j["id"])
            for k in required(j):
                if not eval_pass(j,k):missing.append({"job":j["id"],"kind":k,"record":maybe(result_path(j,k)).get("status","MISSING")})
        else:tech.append({"job":j["id"],"receipt":maybe(j["receipt"]).get("status","MISSING")})
    return {"status":"PASS" if len(delivered)==len(jobs)==PLANNED and not missing and not tech else "PARTIAL","planned":len(jobs),"delivered":len(delivered),"new_job_ids":delivered,"generation_missing":tech,"evaluation_missing":missing}
