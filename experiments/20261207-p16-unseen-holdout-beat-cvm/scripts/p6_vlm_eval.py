"""Frozen original P5 VLM evaluation. Additional blind style audit on the same pairs."""
from common import *
from vlm_follow import final,media
from p5_eval_common import JOBS,sample
from p6_model import request,strict_json
from qwen_api import media_part
from PIL import Image
import concurrent.futures as cf
def one(j):
    rr=read(j["receipt"])
    if rr["status"]!="PASS":return
    p=X/"reports/evaluation"/(j["id"]+".json")
    if not p.exists() or read(p).get("status")!="PASS":final(j,rr)
def style(j,video=None):
    if video is None:
        rr=read(j["receipt"])
        if rr["status"]!="PASS":return
        video=rr["worker"]["video"]
    d=X/"artifacts/style_eval"/j["id"];d.mkdir(parents=True,exist_ok=True);out=X/"reports/style_eval"/(j["id"]+".json")
    if out.exists() and read(out).get("status")=="PASS":return
    v=video;ids,frames=sample(j,v,8);parts=[{"type":"text","text":"Rate appearance of this video in the requested style (default realistic unless prompt specifies otherwise), not the correctness of counts or motion. Scores 0–4 each: material_detail, lighting_coherence, naturalness, freedom_from_flat_proxy_artifacts (higher is better). Judge only visible evidence. Original prompt: "+Path(j["prompt_path"]).read_text()}]
    for i,im in zip(ids,frames):
        f=d/f"f{i:03d}.jpg";Image.fromarray(im).save(f,quality=90);parts.append(media_part(f))
    fields=["material_detail","lighting_coherence","naturalness","freedom_from_flat_proxy_artifacts"]
    schema={"type":"object","properties":{**{k:{"type":"integer","minimum":0,"maximum":4} for k in fields},"reason":{"type":"string"}},"required":[*fields,"reason"],"additionalProperties":False}
    t=time.perf_counter();r={"job":j["id"],"status":"FAIL","video_sha256":v["sha256"]}
    try:
        x=strict_json(request([{"role":"system","content":"Independent blind video appearance evaluator. Return JSON."},{"role":"user","content":parts}],d/"turn",schema=schema,vision=True,phase="style"))
        assert all(type(x[k]) is int and 0<=x[k]<=4 for k in fields)
        r.update(status="PASS",result={**x,"score":sum(x[k] for k in fields)/16})
    except Exception as e:r["error"]=err(e)
    r["wall_seconds"]=time.perf_counter()-t;write(out,r)
def main():
    with cf.ThreadPoolExecutor(max_workers=6) as e:
        for f in cf.as_completed([e.submit(one,j) for j in JOBS]):f.result()
    m=read(X/"configs/p6_manifest.json");cases={r["pilot"]:r for r in m["style_cases"]};prompts={r["id"]:r for r in m["rows"]}
    with cf.ThreadPoolExecutor(max_workers=6) as e:
        fs=[e.submit(style,j) for j in JOBS if j["pilot"] in cases]
        for pid,r in cases.items():
            j={"id":r["pure_source_job"],"pilot":pid,"prompt_path":prompts[pid]["prompt_path"]}
            fs.append(e.submit(style,j,r["pure_video"]))
        for f in cf.as_completed(fs):f.result()
    write(X/"reports/vlm_done.json",{"status":"PASS","at":now()})
if __name__=="__main__":main()
