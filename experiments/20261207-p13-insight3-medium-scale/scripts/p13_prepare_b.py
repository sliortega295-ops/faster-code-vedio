"""CPU-only exact P8 reference replacement; no recoding, no old-arm rerun."""
from common import *
from mosaic import mosaic
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 m=read(X/"configs/p13_manifest.json");assert read(X/"reports/part_a_done.json")["status"]=="PASS"
 assert read(X/"reports/k8_parity.json")["status"]=="PASS"
 historical=D/"experiments/20261204-p8-v32-main20/scripts"
 src={}
 for a,b in (("resident_h3.py","frozen_p8_resident_h3.py"),("h3_conditioning.py","h3_conditioning.py")):
  p=historical/a;assert sha(p)==sha(X/"scripts"/b);src[str(p)]=sha(p)
 write(X/"configs/p8_ref_engine_sources.json",src)
 rows=[];jobs=[]
 for c in m["cases"]:
  for j in c["preview_jobs"]+[c["pure_job"]]:
   r=read(j["receipt"]);assert r["status"]=="PASS" and sha(r["worker"]["video"]["path"])==r["worker"]["video"]["sha256"],j["id"]
  if c["downstream_job"] is None:continue
  srcj=next(j for j in c["preview_jobs"] if j["method"]=="fj_k8_j2")
  v=read(srcj["receipt"])["worker"]["video"];assert sha(v["path"])==v["sha256"]
  full=c["full_mosaic"];t=time.perf_counter()
  ref=mosaic(v,X/"artifacts/draft_mosaic"/c["id"]/"reference.png");dt=time.perf_counter()-t
  assert ref["source_frame"]==62 and ref["grid"]==[15,12] and ref["permutation_seed"]==42 and ref["blur_radius"]==2.5
  j={**c["downstream_job"],"coding_receipt":full["coding_receipt"]["path"],"style_ref":{"path":ref["path"],"sha256":ref["sha256"]}}
  assert sha(full["proxy"]["path"])==full["proxy"]["sha256"] and sha(full["render_prompt"]["path"])==full["render_prompt"]["sha256"] and sha(j["coding_receipt"])==full["coding_receipt"]["sha256"]
  rows.append({"case":c["id"],"job":j,"draft_mosaic":ref,"only_factor_changed":"source frame 62 from fj_k8_j2 instead of full20; same P8 proxy, render prompt, seed, 20-step solver, style instruction and keep=5","source_preview_receipt":srcj["receipt"],"mosaic_seconds":dt});jobs.append(j)
 assert len(jobs)==16
 write(X/"configs/part_b_jobs.json",rows)
 # Scheduling only: use current idle-card count to avoid a second cold
 # resident load for an unavailable preferred GPU. Actual lease still uses
 # strict two-sample nvidia-smi admission in the guard.
 from gpu_helpers import snapshot,idle
 try:cards=[q["index"] for q in idle(snapshot())]
 except Exception:cards=[]
 cards=cards or list(ALLOWED);n=len(cards);chunks=[[] for _ in range(n)]
 for i,j in enumerate(jobs):chunks[i%n].append(j)
 write(X/"configs/part_b_resident_assignment.json",{"idle_cards_at_barrier":cards,"chunks":[[j["id"] for j in ch] for ch in chunks],"note":"Scheduling only; actual guard always revalidates."})
 tasks=[]
 for i,ch in enumerate(chunks):
  f=X/"configs/ref_groups"/f"group_{i}.json";write(f,ch)
  tasks.append(dict(id=f"ref_{i}",preferred_card=cards[i],command=[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/p13_ref_group.py"),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports/ref_groups"/f"group_{i}.json")))
 write(X/"configs/part_b_tasks.json",tasks)
 print("P13 B READY; exact matched P8 reference replacement",len(rows),flush=True)
if __name__=="__main__":main()
