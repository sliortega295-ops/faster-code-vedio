"""Only new CVM outputs. Match the exact P8-selected style reference, seed, schedule."""
from common import *
P8=X.parent/"20261204-p8-v32-main20";P75=X.parent/"20261204-p7_5-h3-fullframe-ref"
METHOD="cvm_qwen_medium"
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    if (X/"reports/frozen_protocol.json").exists():
        from freeze_inputs import verify_frozen
        verify_frozen();return
    p8done=read(P8/"reports/controller_done.json");assert p8done["status"] in ("COMPLETE","PARTIAL") and p8done["gpu_release"]=="PASS"
    cdone=read(X/"reports/coding_done.json");assert cdone["status"]=="PASS" and cdone["planned"]==cdone["terminal"]==12 and cdone["gpu_release"]=="PASS"
    old=read(P8/"reports/p8_main_summary.json");prev=[r for r in old["rows"] if r["difficulty"]=="Medium"];write(X/"configs/old_main_rows.json",prev)
    refs=read(P8/"configs/style_ref_manifest.json");ref={r["pilot"]:r for r in refs["rows"]}
    oldjobs={j["pilot"]:j for j in read(P8/"configs/render_jobs.json")}
    jobs=[];src=dict(read(X/"configs/source_provenance.json")["source_hashes"]);loc={}
    def seal(p,h=None):
        p=Path(p);v=sha(p);assert h is None or h==v,p
        (loc if p.is_relative_to(X) else src)[str(p.relative_to(X)) if p.is_relative_to(X) else str(p)]=v
    for p in (P8/"reports/p8_main_summary.json",P8/"configs/style_ref_manifest.json",P8/"configs/style_decision.json",P8/"reports/controller_done.json",X/"reports/coding_done.json",X/"reports/coding_gpu_release.json"):seal(p)
    from cost_accounting import source_paths
    for p in source_paths(old["rows"]):seal(p)
    for p in (P8/"reports/launches").glob("*.json"):seal(p)
    for r in prev:
        if r.get("video"):seal(r["video"]["path"],r["video"]["sha256"])
    for j in read(X/"configs/coding_jobs.json"):
        jid=j["id"];pid=j["pilot"];p=X/"reports/coding"/(jid+".json");c=read(p);assert c["status"] in ("PASS","FAIL")
        seal(p);seal(j["prompt_path"],j["prompt_sha256"]);oldj=oldjobs[pid];assert oldj["prompt_sha256"]==j["prompt_sha256"]
        st=ref[pid]["style_ref"];seal(st["path"],st["sha256"])
        deliver=X/"reports/cvm_delivery"/(jid+".json")
        z={**c,"original_coding_receipt":str(p),"original_coding_receipt_sha256":sha(p),"render_prompt":{"path":j["prompt_path"],"sha256":j["prompt_sha256"]},"matched_reference_style":refs["winner"]}
        out=X/"artifacts/videos"/jid/"candidate.mp4";rp=X/"reports/runs"/(jid+".json")
        if c["status"]=="PASS":
            v=c["proxy"];seal(v["path"],v["sha256"]);assert (v["width"],v["height"],v["frames"],v["fps"],v["audio_streams"])==(960,544,124,24,0)
        else:write(rp,{"id":jid,"pilot":pid,"status":"SKIP","reason":"CVM coding did not deliver an accepted executable proxy; no fallback or extra generation","coding_receipt":str(p)})
        write(deliver,z);seal(deliver)
        jobs.append({**j,"method":METHOD,"steps":20,"keep":5,"coding_receipt":str(deliver),"output":str(out),"receipt":str(rp),"style_ref":st})
    assert len(jobs)==12
    write(X/"configs/render_jobs.json",jobs)
    spec=read(X/"configs/stage_spec.json");spec["old_arms_reused"]=len(prev);write(X/"configs/stage_spec.json",spec)
    write(X/"configs/style_ref_manifest.json",{"status":"PASS","winner":refs["winner"],"rows":[ref[j["pilot"]] for j in jobs],"source_p8_manifest_sha256":sha(P8/"configs/style_ref_manifest.json")})
    for p in list((X/"configs").glob("*.json")):
        if p.name.startswith("qwen_"):continue
        seal(p)
    p75f=read(P75/"reports/frozen_protocol.json")
    for path,h in p75f["source_hashes"].items():
        if "/models/" in path or "/repos/CodeVideoModel/cvm/" in path:seal(path,h)
    write(X/"reports/frozen_protocol.json",{"status":"PASS","stage":"P9","method":METHOD,"planned_new":12,"source_hashes":src,"local_hashes":loc,"style_choice":refs["winner"],"coding_delivered":cdone["coding_pass"],"old_rows_reused":len(prev)})
    print("P9_RENDER_READY",cdone["coding_pass"],"/12",refs["winner"],flush=True)
if __name__=="__main__":main()
