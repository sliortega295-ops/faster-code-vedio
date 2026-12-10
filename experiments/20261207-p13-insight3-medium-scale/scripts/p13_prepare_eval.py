"""Frozen evaluation task matrix, generated only after all video checks pass."""
from common import *
def main():
 assert read(X/"reports/part_b_done.json")["status"]=="PASS"
 m=read(X/"configs/p13_manifest.json");g=read(X/"configs/gate_inputs.json")
 jobs=read(X/"configs/render_jobs.json");ops=[]
 for j in jobs:
  r=read(j["receipt"]);assert r["status"]=="PASS" and sha(r["worker"]["video"]["path"])==r["worker"]["video"]["sha256"]
  if j["difficulty"]=="Medium" and j["method"] in (*m["arms"],"draft_mosaic"):ops.append(j)
 assert len(ops)==48
 q=[{"id":x["case"]+":"+x["method"],"kind":"gate","task":x} for x in g]
 assert len(q)==140
 for c in m["cases"]:
  if c["new_easy"]:q.append({"id":c["id"]+":pure20_final","kind":"final","job":c["pure_job"]})
  if c["downstream_job"]:
   j=c["downstream_job"]
   for k in ("final","style"):q.append({"id":j["id"]+":"+k,"kind":k,"job":j})
 assert len(q)==176
 q.sort(key=lambda z:hashlib.sha256(("p13-eval-42:"+z["id"]).encode()).hexdigest())
 # Interleave categories for balanced detector queues; 2 objective + 4 Qwen.
 from gpu_helpers import snapshot,idle
 try:cards=[u["index"] for u in idle(snapshot())]
 except Exception:cards=[]
 cards=cards or list(ALLOWED);nobj=2 if len(cards)>=3 else 1;nq=max(1,len(cards)-nobj)
 objcards=cards[:nobj];qcards=cards[nobj:] or cards
 write(X/"configs/eval_resident_assignment.json",{"idle_cards_at_barrier":cards,"objective_groups":nobj,"qwen_groups":nq})
 tasks=[]
 for kind,items,n,cards,script in [("objective",ops,nobj,objcards,"p13_objective_group.py"),("qwen",q,nq,qcards,"p13_qwen_group.py")]:
  chunks=[[] for _ in range(n)]
  for i,j in enumerate(items):chunks[i%n].append(j)
  for i,ch in enumerate(chunks):
   f=X/"configs"/(kind+"_groups")/f"group_{i}.json";write(f,ch)
   tasks.append(dict(id=f"{kind}_{i}",preferred_card=cards[i],command=[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts"/script),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports"/(kind+"_groups")/f"group_{i}.json")))
 write(X/"configs/eval_tasks.json",tasks);print("EVAL MATRIX",len(ops),"objective video jobs",len(q),"Qwen jobs",flush=True)
if __name__=="__main__":main()
