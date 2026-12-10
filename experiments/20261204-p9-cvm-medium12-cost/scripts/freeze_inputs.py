from common import *
def verify_frozen():
    f=read(X/"reports/frozen_protocol.json");spec=read(X/"configs/stage_spec.json")
    assert f["status"]=="PASS" and f["method"]==spec["method"] and f["planned_new"]==spec["planned"]
    for path,h in f["source_hashes"].items():assert sha(path)==h,"frozen predecessor changed: "+path
    for path,h in f["local_hashes"].items():assert sha(X/path)==h,"frozen new input changed: "+path
    jobs=read(X/"configs/render_jobs.json");assert len(jobs)==spec["planned"] and len({j["id"] for j in jobs})==len(jobs)
    for j in jobs:
        assert j["method"]==spec["method"] and (j["type"],j["seed"],j["steps"],j["keep"])==("ref",42,20,5)
        assert Path(j["output"]).is_relative_to(X/"artifacts/videos") and Path(j["receipt"]).is_relative_to(X/"reports/runs")
        c=read(j["coding_receipt"])
        if c["status"]=="PASS":assert sha(c["proxy"]["path"])==c["proxy"]["sha256"] and sha(c["render_prompt"]["path"])==c["render_prompt"]["sha256"]
        else:assert spec["stage"]=="P9" and read(j["receipt"])["status"]=="SKIP"
        assert sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
    return f
