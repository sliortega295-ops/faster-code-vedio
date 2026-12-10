from common import *
from gpu_supervisor import jobs
from eval_local import AXES,CFG,MODEL,pack,validate_anchored
from cvm import evaluation as official,evaluation_rubric as rubric
import collections
report={"at":now(),"status":"RUNNING","axes":[],"errors":[]}
for j in jobs():
    r=read(X/"reports/runs"/(j["id"]+".json"))
    if r["status"]!="PASS":
        report["errors"].append({"job":j["id"],"reason":"Missing valid candidate"});continue
    out=X/"artifacts/evaluation"/j["id"]
    for axis in AXES:
        v=out/f"{axis}.judgment.json"
        try:
            score=read(v)
            assert score["status"]=="PASS",score["status"]
            req=read(score["request_path"])
            raw=read(score["response_path"])
            payload,md,prompt,assets=pack(r,axis)
            h=official.canonical_sha(payload)
            assert h==score["request_sha256"]==req["request_sha256"]==raw["request_sha256"],"request replay hash mismatch"
            assert md==req["metadata"]==raw["metadata"],"metadata replay mismatch"
            assert set(assets)==set(req["assets"])
            assert assets["candidate"]["sha256"]==r["worker"]["video"]["sha256"]
            parts=collections.Counter(x["type"] for x in payload["messages"][1]["content"])
            expected={"Structure":(2,6),"Style":(0,7),"Quality":(1,len(md.get("quality_views",[]))),"prompt_anchored_structure":(1,3)}
            if axis=="prompt_anchored_structure":
                assert set(assets)=={"candidate","prompt"}
            elif axis=="Structure":assert set(assets)=={"candidate","threejs","prompt"}
            elif axis=="Style":assert set(assets)=={"candidate","threejs","reference","prompt"}
            elif axis=="Quality":assert set(assets)=={"candidate","prompt"}
            assert (parts["video_url"],parts["image_url"])==expected[axis],(parts,expected[axis])
            assert raw["response"]["http_status"]==200
            b=raw["response"]["body"];assert b["model"]==MODEL
            choice,=b["choices"];assert choice["finish_reason"]=="stop"
            judgment=(validate_anchored(choice["message"]["content"],md,prompt) if axis=="prompt_anchored_structure"
                        else rubric.validate(choice["message"]["content"],axis,CFG["score_weights"],md,prompt))
            assert judgment["score"]==score["score"] and judgment["needs_review"]==score["judgment"]["needs_review"]
            assert judgment["subscores"]==score["judgment"]["subscores"]
            rec={"job":j["id"],"axis":axis,"status":"PASS","score":judgment["score"],"needs_review":judgment["needs_review"],
                 "source_roles":sorted(assets),"media_parts":{"video":parts["video_url"],"image":parts["image_url"]},
                 "request_sha256_reproduced":True,"raw_response":str(score["response_path"]),"judgment":str(v)}
            report["axes"].append(rec)
            print(j["id"],axis,judgment["score"],"PASS replay",flush=True)
        except Exception as e:
            report["errors"].append({"job":j["id"],"axis":axis,"error":record_error(e)})
            print(j["id"],axis,"not verified",str(e),flush=True)
report["axis_count"]=len(report["axes"])
report["status"]="PASS" if report["axis_count"]==24 and not report["errors"] else "PARTIAL"
write(X/"reports/evaluation_audit.json",report)
print("evaluation audit",report["status"],report["axis_count"],flush=True)
raise SystemExit(report["status"]!="PASS")

