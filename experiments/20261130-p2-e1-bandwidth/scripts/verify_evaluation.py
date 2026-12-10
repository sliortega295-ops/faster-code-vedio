from common import *
from p2_jobs import specs,current
from eval_local import AXES,CFG,MODEL,pack,validate_anchored
from cvm import evaluation as official,evaluation_rubric as rubric
import collections,argparse
def replay(run,axis,judgment_path=None,source_score=None):
    score=read(judgment_path) if source_score is None else source_score
    assert score["status"]=="PASS",score["status"]
    req=read(score["request_path"]);raw=read(score["response_path"])
    payload,md,prompt,assets=pack(run,axis)
    h=official.canonical_sha(payload)
    assert h==score["request_sha256"]==req["request_sha256"]==raw["request_sha256"],"request replay hash mismatch"
    assert md==req["metadata"]==raw["metadata"],"metadata replay mismatch"
    assert set(assets)==set(req["assets"])
    assert all(assets[k]["sha256"]==req["assets"][k]["sha256"] for k in assets)
    assert assets["candidate"]["sha256"]==run["worker"]["video"]["sha256"]
    canonical=run["eval_inputs"]
    assert assets["prompt"]["sha256"]==sha(canonical["prompt"])
    if "threejs" in assets:assert assets["threejs"]["sha256"]==sha(canonical["proxy"])
    if "reference" in assets:assert assets["reference"]["sha256"]==sha(canonical["reference"])
    if run["experiment"] in ("A","A_style") and "threejs" in assets:
        assert assets["threejs"]["sha256"]==sha(DATA/"Cases"/run["case"]/"code_video.mp4")
    expected_roles={"Structure":{"candidate","threejs","prompt"},"Style":{"candidate","threejs","reference","prompt"},"Quality":{"candidate","prompt"},"prompt_anchored_structure":{"candidate","prompt"}}
    assert set(assets)==expected_roles[axis]
    parts=collections.Counter(x["type"] for x in payload["messages"][1]["content"])
    expected={"Structure":(2,6),"Style":(0,7),"Quality":(1,len(md.get("quality_views",[]))),"prompt_anchored_structure":(1,3)}
    assert (parts["video_url"],parts["image_url"])==expected[axis],(parts,expected[axis])
    assert raw["response"]["http_status"]==200
    b=raw["response"]["body"];assert b["model"]==MODEL
    choice,=b["choices"];assert choice["finish_reason"]=="stop"
    j=validate_anchored(choice["message"]["content"],md,prompt) if axis=="prompt_anchored_structure" else rubric.validate(choice["message"]["content"],axis,CFG["score_weights"],md,prompt)
    assert j["score"]==score["score"] and j["needs_review"]==score["judgment"]["needs_review"]
    assert j["subscores"]==score["judgment"]["subscores"]
    return {"job":run["id"],"axis":axis,"status":"PASS","score":j["score"],"needs_review":j["needs_review"],
        "source_roles":sorted(assets),"media_parts":{"video":parts["video_url"],"image":parts["image_url"]},
        "request_sha256":h,"request_sha256_reproduced":True,"raw_response":str(score["response_path"]),
        "raw_response_sha256":sha(score["response_path"]),"source_score_sha256":sha(judgment_path) if judgment_path else None,
        "judgment":str(judgment_path) if judgment_path else run["source_p1_receipt"],"asset_sha256s":{k:assets[k]["sha256"] for k in assets},
        "reused":run.get("status")=="REUSED_PASS","verified_at":now(),"confidence":j["confidence"],
        "consistency_flags":j.get("consistency_flags",[]),"completion_tokens":score.get("usage",{}).get("completion_tokens")}
def main():
    p=argparse.ArgumentParser();p.add_argument("--follow",action="store_true");p.add_argument("--force",action="store_true");a=p.parse_args()
    root=X/"artifacts/evaluation_audit";root.mkdir(parents=True,exist_ok=True)
    report_path=X/"reports/evaluation_audit.json";reused=read(X/"reports/reused.json")
    while True:
        recs=[];errors=[];pending=[]
        for run in reused+[current(j) for j in specs()]:
            if run["status"] not in {"PASS","REUSED_PASS"}:continue
            for axis in AXES:
                path=X/"artifacts/evaluation"/run["id"]/f"{axis}.judgment.json"
                source_score=run["evaluation"]["axes"][axis] if run["status"]=="REUSED_PASS" else None
                if source_score is None and (not path.exists() or read(path).get("status")!="PASS"):
                    pending.append([run["id"],axis]);continue
                ap=root/run["id"]/f"{axis}.json";key=(source_score or read(path))["request_sha256"]
                if ap.exists() and not a.force:
                    q=read(ap)
                    if q.get("status")=="PASS" and q["request_sha256"]==key and sha(q["raw_response"])==q["raw_response_sha256"]:
                        if source_score is not None or sha(path)==q["source_score_sha256"]:
                            recs.append(q);continue
                try:
                    q=replay(run,axis,None if source_score is not None else path,source_score)
                    write(ap,q);recs.append(q)
                    print(now(),run["id"],axis,q["score"],"PASS replay",flush=True)
                except Exception as e:
                    q={"job":run["id"],"axis":axis,"status":"FAIL","error":record_error(e)}
                    write(ap,q);errors.append(q);print(now(),run["id"],axis,"not verified",str(e),flush=True)
        nr=sum(not q["reused"] for q in recs);rr=sum(q["reused"] for q in recs)
        report={"at":now(),"status":"PASS" if nr==216 and rr==24 and not errors else "RUNNING" if a.follow else "PARTIAL",
                "axis_count":len(recs),"new_axis_count":nr,"reused_axis_count":rr,"review_flags":sum(q["needs_review"] for q in recs),
                "axes":recs,"errors":errors,"pending_axes_for_available_runs":pending}
        write(report_path,report)
        if report["status"]=="PASS" or not a.follow:break
        controller=X/"reports/gpu_controller.json"
        if controller.exists() and read(controller).get("status") in {"PASS","PARTIAL","FAIL"}:
            report["status"]="PARTIAL";write(report_path,report);break
        time.sleep(30)
    print(now(),"evaluation audit",report["status"],report["axis_count"],flush=True)
    return int(report["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
