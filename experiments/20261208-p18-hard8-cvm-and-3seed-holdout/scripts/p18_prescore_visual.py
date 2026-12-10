"""Pre-score visual audit sheets from actual delivered videos."""
from common import *
from p18_contract import verify
from p18_visual import grid
def main():
 m=verify(gpu=True)
 old={r["task"]:r for r in read(m["P15_summary"]["path"])["rows"]}
 js={(j["pilot"],j["method"],j["seed"]):j for j in read(X/"configs/render_jobs.json")}
 def v(p,a,s):
  j=js[p,a,s];r=read(j["receipt"])
  return {"generation_status":r["status"],"video":r.get("worker",{}).get("video") if r["status"]=="PASS" else None}
 hs=[]
 for c in m["hard"]:
  r=old[c["id"]];z=r["methods"];hs.append({**r,"methods":{"pure":z["pure"],"cvm":v(c["id"],"cvm_hard",42),"bam":z["full"],"full_system":z["integrated"]}})
 out=[grid(hs,("pure","cvm","bam","full_system"),"p18_prescore_hard8.png",title="P18 | Hard-8 prescore audit",indices=(0,62,123),score=False,width=248)]
 for s in m["new_seeds"]:
  hs=[]
  for c in m["holdout"]:
   hs.append({"task":c["id"],"group":c["stratum"],"prompt":c["prompt"],"methods":{a:v(c["id"],a,s) for a in ("pure","cvm","bam")}})
  out.append(grid(hs,("pure","cvm","bam"),f"p18_prescore_holdout_s{s}.png",title=f"P18 | Holdout-12 seed {s} prescore audit",indices=(0,62,123),score=False,width=245))
 write(X/"reports/prescore_visual_receipt.json",{"status":"PASS","at":now(),"score_blind":True,"actual_encoded_frames":[0,62,123],"figures":[{"path":p,"sha256":sha(p)} for p in out],"review_note":"Sheets prepared before evaluation; manual inspection and evaluator disagreement analysis separate."})
 print("P18 actual prescore sheets ready",flush=True)
if __name__=="__main__":main()
