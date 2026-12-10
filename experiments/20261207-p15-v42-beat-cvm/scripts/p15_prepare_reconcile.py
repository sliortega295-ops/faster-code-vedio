from common import *
def main():
    r=read(X/"reports/compiler_norm_reconciliation.json");assert r["status"]=="PASS"
    selected={x["task"] for x in r["rows"] if x["status"] in ("RECOVERABLE","CHANGED_VALID")}
    rows=[q for q in read(X/"configs/coding_inputs.json") if q["id"] in selected];tasks=[]
    # Dynamic slots; only previously unused audit/visual-repair+blind for
    # recovered compiled states, no new B4 or symbolic repair.
    for i,c in enumerate(ALLOWED[:min(len(ALLOWED),len(rows))]):
        f=X/"configs/reconcile_slots"/f"reconcile_{i}.json";write(f,rows)
        tasks.append({"id":f.stem,"preferred_card":c,"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p15_reconcile_qwen.py"),"--mode","coding","--version","v4.2-frozen","--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/coding_groups_v4.2-frozen"/(f.stem+".json"))})
    write(X/"configs/phase1_reconcile_tasks.json",tasks);print("P15 reconcile audit",len(rows),"cases",len(tasks),"slots",flush=True)
if __name__=="__main__":main()
