from common import *
from gpu_helpers import snapshot,idle
import argparse
def main():
    a=argparse.ArgumentParser();a.add_argument("--version",default="v4.0");a.add_argument("--tag",default=None);x=a.parse_args()
    pre=read(X/"reports/cpu_preflight.json");assert pre["status"]=="PASS" and pre["runtime_sha256"]==sha(X/"scripts/bam4d_v4_runtime.js") and pre["compiler_sha256"]==sha(X/"scripts/ir_v4.py")
    rows=read(X/"configs/coding_inputs.json");assert len(rows)==20 and all(set(r)=={"id","prompt","prompt_path","prompt_sha256"} for r in rows)
    # Use all confirmed idle cards. The lease controller rechecks each card.
    try:cards=[u["index"] for u in idle(snapshot())]
    except Exception:cards=[]
    if not cards:cards=list(ALLOWED)
    n=min(len(cards),6);chunks=[[] for _ in range(n)]
    # Stable hash order, no score-dependent grouping.
    rows.sort(key=lambda r:hashlib.sha256(("p14-b4-42:"+r["id"]).encode()).hexdigest())
    for i,r in enumerate(rows):chunks[i%n].append(r)
    tasks=[]
    for i,c in enumerate(chunks):
        f=X/"configs"/("coding_groups_"+x.version)/(f"{x.tag}_group_{i}.json" if x.tag else f"group_{i}.json");write(f,c)
        tasks.append({"id":f"coding_{i}","preferred_card":cards[i],"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p14_qwen_group.py"),"--mode","coding","--version",x.version,"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports"/("coding_groups_"+x.version)/(f.stem+".json"))})
    write(X/"configs"/((x.tag+"_tasks.json") if x.tag else "phase1_v41_tasks.json" if x.version=="v4.1" else "phase1_tasks.json"),tasks)
    print("P14 CODE QUEUES",n,[len(x) for x in chunks],cards,flush=True)
if __name__=="__main__":main()
