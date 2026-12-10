"""Build the fixed 40-unit pilot from the frozen manifest; no score selection."""
from common import *
def main():
    m=read(X/"configs/p7_manifest.json"); dd=read(X/"reports/depth_done.json")
    assert dd["status"]=="PASS" and read(X/"reports/depth_polarity.json")["status"]=="PASS"
    depth={r["pilot"]:r for r in dd["rows"]}
    jobs=[]
    for a in m["protocol"]["arms"]:
        for r in m["rows"]:
            pid=r["id"];arm=a["id"];jid=f"p7__{arm}__qwen__{pid}"
            job={"id":jid,"pilot":pid,"type":"edenlive" if arm=="edenlive" else arm,"method":arm,"benchmark":r["benchmark"],"difficulty":r["difficulty"],"category":r["category"],"seed":42,"steps":a["steps"],"protocol":a,"smoke":pid==m["protocol"]["smoke"],"prompt_path":r["prompt_path"],"prompt_sha256":r["prompt_sha256"],"coding_receipt":r["coding_receipt"]["path"],"coding_receipt_sha256":r["coding_receipt"]["sha256"],"proxy":r["proxy"],"cover":r["cover"],"render_prompt":r["render_prompt"],"style":r["style"] if arm=="vace_style" else None,"depth":depth[pid]["maps"]["fun" if arm=="fun_depth" else "vace"] if arm in ("fun_depth","vace_depth","vace_style") else None,"output":str(X/"artifacts/videos"/(jid+".mp4")),"receipt":str(X/"reports/runs"/(jid+".json"))}
            jobs.append(job)
    assert len(jobs)==40 and len({j["id"] for j in jobs})==40
    write(X/"configs/render_jobs.json",jobs)
    write(X/"configs/calibrated_jobs.json",[{**j,"source":"P6","run_receipt":j["receipt"]} for j in jobs if j["difficulty"]=="Medium"])
    print("frozen",len(jobs),"render jobs",flush=True)
if __name__=="__main__":main()
