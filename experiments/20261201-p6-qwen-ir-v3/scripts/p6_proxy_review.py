"""Independent representative proxy-only visual audit. No score enters candidate selection."""
from common import *
from qwen_api import media_part
from p6_model import request,strict_json
from PIL import Image
import io,concurrent.futures as cf
def one(row,arm):
    pid=row["id"];r=read(X/"reports/coding"/f"p6__{arm}__{pid}.json")
    if r["status"]!="PASS":return
    v=r["proxy"];assert sha(v["path"])==v["sha256"]
    out=X/"reports/proxy_review"/(r["id"]+".json")
    if out.exists() and read(out).get("status")=="PASS":return
    d=X/"artifacts/proxy_review"/r["id"];d.mkdir(parents=True,exist_ok=True)
    parts=[{"type":"text","text":"Score this procedural motion sketch only on requested entities/counts (content), arrangement/camera (layout), and actions/order (action). Ignore aesthetic realism: simple primitives are acceptable if unambiguous. Give 0–4 for each (4 complete, 0 absent/contradicted); provide brief visible evidence. Do not infer invisible actions. Prompt: "+row["prompt"]}]
    for i in [0,18,35,53,70,88,105,123]:
        data=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-loglevel","error","-threads","1","-i",v["path"],"-vf",f"select=eq(n\\,{i})","-frames:v","1","-f","image2pipe","-vcodec","png","-"])
        im=Image.open(io.BytesIO(data)).convert("RGB");f=d/f"f{i:03d}.jpg";im.save(f,quality=88);parts.append(media_part(f))
    keys=["content","layout","action"];sc={"type":"object","properties":{**{k:{"type":"integer","minimum":0,"maximum":4} for k in keys},"reason":{"type":"string"}},"required":[*keys,"reason"],"additionalProperties":False}
    t=time.perf_counter();q={"job":r["id"],"status":"FAIL","proxy_sha256":v["sha256"]}
    try:
        z=strict_json(request([{"role":"system","content":"Independent prompt-only proxy reviewer; JSON."},{"role":"user","content":parts}],d/"turn",schema=sc,vision=True,phase="proxy_review"))
        assert all(type(z[k]) is int and 0<=z[k]<=4 for k in keys);q.update(status="PASS",result={**z,"score":sum(z[k] for k in keys)/12})
    except Exception as e:q["error"]=err(e)
    q["wall_seconds"]=time.perf_counter()-t;write(out,q)
def main():
    m=read(X/"configs/p6_manifest.json");ids=[q["pilot"] for q in m["style_cases"]]+["vg_sample_0166"];rows=[r for r in m["rows"] if r["id"] in ids]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for f in cf.as_completed([ex.submit(one,r,a) for r in rows for a in m["protocol"]["arms"]]):f.result()
    write(X/"reports/proxy_review_done.json",{"status":"PASS","at":now(),"selected":ids,"not_used_for_selection":True})
if __name__=="__main__":main()
