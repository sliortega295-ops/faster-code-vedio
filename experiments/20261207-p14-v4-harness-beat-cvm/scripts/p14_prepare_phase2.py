"""Freeze matched-mosaic render jobs only after actual Phase1 QA admission."""
from common import *
from gpu_helpers import snapshot,idle
import argparse
def cards_now():
    try:c=[u["index"] for u in idle(snapshot())]
    except Exception:c=[]
    return c or list(ALLOWED)
def task_chunks(items,cards,mode,version):
    n=min(len(cards),len(items));chunks=[[] for _ in range(n)]
    for i,j in enumerate(items):chunks[i%n].append(j)
    tasks=[]
    for i,ch in enumerate(chunks):
        f=X/"configs"/(mode+"_groups_"+version)/f"{mode}_{i}.json";write(f,ch)
        if mode=="ref":script="p14_ref_group.py";env="cvm";args=[]
        elif mode=="objective":script="p14_objective_group.py";env="qwen";args=[]
        else:script="p14_qwen_group.py";env="qwen";args=["--mode","evaluation"]
        dest=X/"reports"/(mode+"_groups")/(f.stem+".json")
        tasks.append({"id":f"{mode}_{i}","preferred_card":cards[i],"command":[str(X/"scripts/env.sh"),env,"python","-B",str(X/"scripts"/script),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@",*args],"result":str(dest)})
    return tasks
def generation():
    a=read(X/"reports/phase2_admission.json");assert a["status"]=="PASS" and a["phase1_audit_sha256"]==sha(a["phase1_audit_path"])
    ver=a["version"];m=read(X/"configs/p14_manifest.json");jobs=[];valid=[]
    for case in m["cases"]:
        pid=case["id"];cp=X/"reports/coding"/ver/(pid+".json");c=read(cp)
        sid=f"p14__{ver.replace('.','_')}_mosaic__{pid}";j=dict(id=sid,pilot=pid,method="v4_mosaic",version=ver,type="ref",backbone="qwen",difficulty=case["difficulty"],benchmark=case["benchmark"],category=case["category"],seed=42,steps=20,keep=5,prompt_path=case["prompt_path"],prompt_sha256=case["prompt_sha256"],coding_receipt=str(cp),output=str(X/"artifacts/videos"/sid/"candidate.mp4"),receipt=str(X/"reports/runs"/(sid+".json")),style_ref=case["style_ref"])
        assert sha(j["prompt_path"])==j["prompt_sha256"] and sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
        if c["status"]=="PASS":
            assert sha(c["proxy"]["path"])==c["proxy"]["sha256"] and sha(c["render_prompt"]["path"])==c["render_prompt"]["sha256"]
            valid.append(j)
        else:write(j["receipt"],{"id":sid,"pilot":pid,"status":"SKIP","reason":"no executable final coding proxy","coding_receipt_sha256":sha(cp)})
        jobs.append(j)
    write(X/"configs/render_jobs.json",jobs)
    cards=cards_now();tasks=task_chunks(valid,cards,"ref",ver);write(X/"configs/phase2_tasks.json",tasks)
    print("P14 H3",len(valid),"of",len(jobs),"jobs,",len(tasks),"resident queues",cards,flush=True)
def eval_():
    a=read(X/"reports/phase2_admission.json");ver=a["version"];jobs=read(X/"configs/render_jobs.json")
    ops=[];q=[];missing=[]
    for j in jobs:
        r=load(j["receipt"])
        if r.get("status")!="PASS":missing.append(j["id"]);continue
        w=r["worker"];assert sha(w["video"]["path"])==w["video"]["sha256"]
        assert [s["proxy_rows"] for s in w["step_trace"]]==[18870]*5+[0]*15 and all(s["style_active"] for s in w["step_trace"])
        assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
        if j["difficulty"]=="Medium":ops.append(j)
        for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j})
    cards=cards_now();nobj=1 if ops else 0;nq=max(1,len(cards)-nobj)
    objcards=cards[:nobj];qcards=cards[nobj:] or cards
    # Distribute expensive official Hard requests separately across resident evaluators.
    q.sort(key=lambda r:(not (r["kind"]=="final" and r["job"]["difficulty"]=="Hard"),r["job"]["benchmark"],r["id"]))
    tasks=(task_chunks(ops,objcards,"objective",ver) if ops else [])+task_chunks(q,qcards,"qwen",ver)
    write(X/"configs/eval_tasks.json",tasks);write(X/"reports/eval_matrix.json",{"objective_jobs":len(ops),"qwen_jobs":len(q),"missing_delivery":missing,"at":now(),"card_snapshot_candidates":cards})
    print("P14 evaluation",len(ops),"objective",len(q),"Qwen jobs",len(tasks),"groups",flush=True)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["render","eval"]);z=a.parse_args();generation() if z.mode=="render" else eval_()
if __name__=="__main__":main()
