"""Validate physical deliveries, exact condition schedule and evaluation coverage."""
from common import *
def maybe(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def verify():
    jobs=read(X/"configs/render_jobs.json");errors=[];missing_vlm=[];missing_objective=[];missing_cal=[]
    style_cases={q["pilot"] for q in read(X/"configs/p6_manifest.json")["style_cases"]}
    rows=[]
    for j in jobs:
        r=maybe(j["receipt"]);st=r.get("status","PENDING");w=r.get("worker",{});rows.append({"id":j["id"],"status":st})
        if st not in ("PASS","FAIL","SKIP"):errors.append([j["id"],"not terminal"]);continue
        if st!="PASS":continue
        try:
            v=w["video"];assert sha(v["path"])==v["sha256"];p=probe(v["path"]);assert (p["width"],p["height"],p["frames"],p["fps"])==(960,544,124,24.0)
            tr=w["step_trace"];assert len(tr)==20 and [a["proxy_active"] for a in tr]==[True]*5+[False]*15
            assert all(a.get("proxy_rows",a["condition_rows"] if i<5 else 0)==0 for i,a in enumerate(tr) if i>=5)
            if j.get("style_ref"):
                assert w["reference_policy"]=={"base":["image"],"full":["image","video"]}
                assert all(a["style_active"] and a["condition_rows"]>0 for a in tr)
            else:
                assert w["reference_policy"]=={"base":[],"full":["video"]} and all(a["condition_rows"]==0 for a in tr[5:])
        except Exception as e:errors.append([j["id"],"video or schedule verification",str(e)])
        ev=maybe(X/"reports/evaluation"/(j["id"]+".json"))
        if ev.get("status")!="PASS":missing_vlm.append(j["id"])
        if j["pilot"] in style_cases and maybe(X/"reports/style_eval"/(j["id"]+".json")).get("status")!="PASS":missing_vlm.append(j["id"]+":style")
        if j["difficulty"]=="Medium" and maybe(X/"reports/objective"/(j["id"]+".json")).get("status")!="PASS":missing_objective.append(j["id"])
    for case in read(X/"configs/p6_manifest.json")["style_cases"]:
        rid=case["pure_source_job"];r=maybe(X/"reports/style_eval"/(rid+".json"))
        if r.get("status")!="PASS" or r.get("video_sha256")!=case["pure_video"]["sha256"]:missing_vlm.append(rid+":style")
    for j in read(X/"configs/calibrated_jobs.json"):
        if j["source"]=="P6" and maybe(j["run_receipt"]).get("status")!="PASS":continue
        rr=maybe(X/"reports/objective_calibrated"/(j["id"]+".json"))
        if rr.get("status")!="PASS":missing_cal.append(j["id"])
    r={"status":"PASS" if not(errors or missing_vlm or missing_objective or missing_cal) else "PARTIAL","at":now(),"planned":len(jobs),"delivered":sum(q["status"]=="PASS" for q in rows),"generation_rows":rows,"errors":errors,"missing_vlm":missing_vlm,"missing_objective":missing_objective,"missing_calibrated":missing_cal}
    write(X/"reports/phase2_verification.json",r);return r
if __name__=="__main__":print(json.dumps(verify(),ensure_ascii=False))
