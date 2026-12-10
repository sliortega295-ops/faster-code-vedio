from common import *
from gpu_helpers import snapshot,idle
def main():
    a=read(X/"reports/compiler_norm_reconciliation.json");assert a["status"]=="PASS" and a["planned"]==20
    ids={r["task"] for r in a["rows"] if r["status"] in ("RECOVERABLE","CHANGED_VALID")}
    rows=[r for r in read(X/"configs/coding_inputs.json") if r["id"] in ids]
    try:cards=[r["index"] for r in idle(snapshot())]
    except Exception:cards=[]
    cards=cards or list(ALLOWED);n=min(len(cards),len(rows));ch=[[] for _ in range(n)]
    for i,r in enumerate(rows):ch[i%n].append(r)
    tasks=[]
    for i,q in enumerate(ch):
        p=X/"configs/norm_groups"/f"norm_{i}.json";write(p,q)
        tasks.append({"id":f"norm_{i}","preferred_card":cards[i],"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p14_norm_qwen_group.py"),"--mode","coding","--version","v4.1-norm","--group",str(p),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/coding_groups_v4.1-norm"/(p.stem+".json"))})
    write(X/"configs/phase1_norm_tasks.json",tasks);print("NORMALIZED QWEN AUDIT",len(rows),len(tasks),flush=True)
if __name__=="__main__":main()
