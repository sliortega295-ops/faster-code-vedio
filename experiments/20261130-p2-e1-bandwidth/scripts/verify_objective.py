from common import *
from pixel_objective import measure,POLICY
from p2_jobs import specs,current
def checks(case,r=None):
    folder=X/"artifacts/proxies/B"/case
    gt=read(folder/"target_trajectory.json")
    root=X/"artifacts/objective"/("source/"+case if r is None else r["id"])
    old=read(root/"objective.json")
    v=read(folder/"render.json")["video"] if r is None else r["worker"]["video"]
    p=Path(v["path"])
    assert sha(p)==old["video_sha256"]==v["sha256"] and sha(folder/"target_trajectory.json")==old["trajectory_sha256"]
    assert old["policy"]==POLICY
    f=old["source_frame_indices"];crop=old["crop_box"]
    new,rows=measure(p,v,gt,old["sweep"],f,crop)
    assert all(old[k]==value for k,value in new.items()),("objective aggregate mismatch",case,r["id"] if r else "proxy")
    assert rows==read(root/"frames.json"),("objective per-frame mismatch",case,r["id"] if r else "proxy")
    if r is None:assert old["rule_pass"],("source objective sanity failure",case)
    return {"case":case,"id":r["id"] if r is not None else "source/"+case,"status":"PASS","rule_pass":old["rule_pass"],"video_sha256":v["sha256"],"frame_table_sha256":sha(root/"frames.json"),"receipt_sha256":sha(root/"objective.json"),"native_frames_replayed":len(rows)}
def main():
    out={"at":now(),"status":"RUNNING","records":[],"errors":[]};p=X/"reports/objective_audit.json";write(p,out)
    data=[(x["case"],None) for x in read(X/"configs/synthetic_cases.json")]
    data.extend((j["case"],current(j)) for j in specs() if j["experiment"].startswith("B"))
    for case,r in data:
        try:
            rec=checks(case,r);out["records"].append(rec);print(now(),rec["id"],"PASS pixel replay",rec["rule_pass"],flush=True)
        except Exception as e:
            out["errors"].append({"case":case,"id":r["id"] if r else "source","error":record_error(e)})
            print(case,"FAIL",str(e),flush=True)
        write(p,out)
    out.update(status="PASS" if not out["errors"] and len(out["records"])==27 else "PARTIAL",finished_at=now(),native_frames_replayed=sum(r["native_frames_replayed"] for r in out["records"]))
    write(p,out);print("objective audit",out["status"],len(out["records"]),out["native_frames_replayed"],flush=True)
    return int(out["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
