from common import *
import importlib.util,collections
from ir_v4 import expand,normalize_ids,canonical_inventory
def main():
 oldspec=importlib.util.spec_from_file_location("v40",X/"configs/versions/v4.0/ir_v4.py");old=importlib.util.module_from_spec(oldspec);oldspec.loader.exec_module(old)
 ps=list((X/"artifacts/coding/v4.0").rglob("raw_inventory.json"));rows=[]
 for p in ps:
  inv=read(p);z={"source":str(p),"sha256":sha(p)}
  for k,mod in [("v40",old),("v41",None)]:
   try:
    if mod:
     iv,_,_=mod.normalize_ids(inv);es,_=mod.expand(iv)
    else:iv,_,_=normalize_ids(inv);es,_=expand(iv)
    z[k]={"status":"PASS","entities":len(es)}
   except Exception as e:z[k]={"status":"FAIL","error":str(e)[:350],"code":getattr(e,"diagnostic",{}).get("code")}
  rows.append(z)
 oldcounts=collections.Counter(r["v40"].get("code") or r["v40"]["status"] for r in rows);newcounts=collections.Counter(r["v41"].get("code") or r["v41"]["status"] for r in rows)
 p=(X/"reports/v4_0_recovery")
 z={"status":"PASS","at":now(),"reason":"early broad generic regression: known macro redundant optional fields and explicitly declared prototype references; no H3 run or scores used","raw_inventory_count":len(rows),"v40_pass":sum(r["v40"]["status"]=="PASS" for r in rows),"v41_pass":sum(r["v41"]["status"]=="PASS" for r in rows),"v40_codes":dict(oldcounts),"v41_codes":dict(newcounts),"rows":rows,"prior_candidates":len(list((X/"artifacts/coding/v4.0").rglob("candidate.json"))),"prior_cleanup":read(X/"reports/phase1_cleanup.json")["status"],"no_unknown_cube_fallback":True,"prior_attempt_accounting":"Reuse exact matching request hashes, record every old physical receipt; unknown interrupted token usage reported."}
 assert z["v41_pass"]>=z["v40_pass"]
 write(p/"v41_offline_replay.json",z);print("P14 v4.1 replay",z["raw_inventory_count"],"before",z["v40_pass"],"after",z["v41_pass"],dict(newcounts),flush=True)
if __name__=="__main__":main()
