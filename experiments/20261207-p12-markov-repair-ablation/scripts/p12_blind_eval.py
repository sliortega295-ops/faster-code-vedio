"""Independent frozen prompt-only rubric; exact eight newly CPU-rendered frames.
Review identity keyed on exact task prompt + fitted IR hash. No arm label in request.
"""
from common import *
from p12_freeze import ARMS
from p12_transport import request,strict_json,media,accounting,TransportError
from p12_cpu import shell,summarize
from p12_run_arms import r0
import argparse,concurrent.futures as cf,threading
KEYS=["content","layout","action"]
RUBRIC="Score this procedural motion sketch only on requested entities/counts (content), arrangement/camera (layout), and actions/order (action). Ignore aesthetic realism: simple primitives are acceptable if unambiguous. Give 0–4 for each (4 complete, 0 absent/contradicted); provide brief visible evidence. Do not infer invisible actions. Prompt: "
SYSTEM="Independent prompt-only proxy reviewer; JSON."
SCHEMA={"type":"object","properties":{**{k:{"type":"integer","minimum":0,"maximum":4} for k in KEYS},"reason":{"type":"string"}},"required":[*KEYS,"reason"],"additionalProperties":False}
def blind_key(row,v):
    return canonical({"task_prompt_sha256":row["prompt_sha256"],"fitted_ir_sha256":v["fitted_ir"]["sha256"]})
def one(row,v):
    key=blind_key(row,v);d=X/"artifacts/blind"/key;d.mkdir(parents=True,exist_ok=True);p=X/"reports/blind_unique"/f"{key}.json"
    if p.exists():return read(p)
    ir=v["fitted_ir"];assert sha(ir["path"])==ir["sha256"]
    if not (d/"render.json").exists():
        rc=shell("p12_review_render.py",["--ir",ir["path"],"--out",d],d/"render.log");assert rc==0,(d,"CPU blind render failed")
    r=read(d/"render.json");assert r["status"]=="PASS" and ir["sha256"]==r["fitted_ir_sha256"]
    assert [x["frame"] for x in r["frames"]]==[0,18,35,53,70,88,105,123]
    parts=[{"type":"text","text":RUBRIC+row["prompt"]}]
    for f in r["frames"]:
        assert sha(f["path"])==f["sha256"];parts.append(media(f["path"]))
    z={"status":"FAIL","key":key,"task_prompt_sha256":row["prompt_sha256"],"fitted_ir_sha256":ir["sha256"],"render":r}
    try:
        txt=request([{"role":"system","content":SYSTEM},{"role":"user","content":parts}],d/"turn",schema=SCHEMA,nonthinking=True,max_tokens=2048)
        s=strict_json(txt);assert set(s)==set(KEYS+["reason"]) and all(type(s[k]) is int and 0<=s[k]<=4 for k in KEYS) and isinstance(s["reason"],str)
        z.update(status="PASS",result={**s,"score":sum(s[k] for k in KEYS)/12,"strict_pass":all(s[k]>=3 for k in KEYS)})
    except TransportError:raise
    except Exception as e:z["error"]=f"{type(e).__name__}: {str(e)[:350]}"
    z["cost"]=accounting(d/"turn");write(p,z);print(now(),"blind",key[:10],z["status"],z.get("result",{}).get("score"),flush=True);return z
def main():
    a=argparse.ArgumentParser();a.add_argument("--task");a.add_argument("--workers",type=int,default=12);args=a.parse_args()
    rows=[r for r in read(X/"configs/p12_manifest.json")["rows"] if not args.task or args.task==r["id"]]
    jobs={};links=[]
    for row in rows:
        _,_,v=r0(row);states=[("R0_initial",summarize(v),"main")]
        for arm in ARMS:
            q=read(X/"reports/arms"/f"{arm}__{row['id']}.json");states.append((arm,q["final"],"main"))
            if arm=="A5_stateless_hier" and q.get("pre_audit"):states.append(("A5_pre_audit",q["pre_audit"]["validation"],"aux"))
            # Common last-executable sensitivity for symbolic arms (no extra coding).
            if arm in ("A3_stateful_sym","A4_stateless_sym"):states.append((arm+"_last",q["last"],"aux"))
        for label,s,kind in states:
            if s["compile_ok"] and s.get("fitted_ir"):
                key=blind_key(row,s);jobs.setdefault(key,(row,s))
                links.append({"task":row["id"],"condition":label,"kind":kind,"key":key,"status":"PENDING"})
            else:links.append({"task":row["id"],"condition":label,"kind":kind,"key":None,"status":"UNEXECUTABLE","delivery_score":0.0,"strict_pass":False})
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results={}
        for f in cf.as_completed([ex.submit(one,*t) for t in jobs.values()]):
            z=f.result();results[z["key"]]=z
    for link in links:
        if link["key"]:
            z=results[link["key"]];link["status"]=z["status"]
            if z["status"]=="PASS":link["result"]=z["result"];link["delivery_score"]=z["result"]["score"];link["strict_pass"]=z["result"]["strict_pass"]
    write(X/"reports"/("blind_smoke.json" if args.task else "blind_mapping.json"),{"status":"PASS" if all(z["status"] in ("PASS","UNEXECUTABLE") for z in links) else "PARTIAL","links":links,"n_unique":len(jobs),"total_links":len(links),"rubric":RUBRIC,"system":SYSTEM,"frames":[0,18,35,53,70,88,105,123],"arm_blind":True,"review_not_used_for_selection":True})
if __name__=="__main__":main()
