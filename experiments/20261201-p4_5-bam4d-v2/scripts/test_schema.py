"""Check only changed structured syntax/atomic patch critical paths, not benchmarks."""
from common import *
from bam_schema import *
import xgrammar,copy
from pathlib import Path
base={"version":"bam4d-2","duration_sec":5.167,"environment":{"ground":True},"objects":[
 {"id":"entity0","label":"generic","type":"box","size":[1,1,1],"pos":[0,4,0],"color_id":"red","role":"hero","support":"ground"}],
 "camera":{"pos":[0,2,5],"target":[0,1,0],"mode":"orthographic","span":5},
 "events":[{"id":"hold","type":"hold","subjects":["entity0"],"start_sec":0,"end_sec":5.167}]}
valid=[("scene",scene_schema(),base),("repair",patch_schema(base),{"patch":[{"op":"update_object","id":"entity0","set":{"grounded":True},"unset":["support"]}]}),
 ("repair_full",patch_schema({}),{"ir":base}),("visual",visual_schema(),{"ok":True,"issues":[]})]
checks={};meta={}
# vLLM's installed xgrammar API must accept the exact grammar forms (real online smoke follows).
for name,schema,value in valid:
 validate_shape(value,schema)
 t=time.perf_counter();g=xgrammar.Grammar.from_json_schema(json.dumps(schema,ensure_ascii=False),any_whitespace=False);assert g
 checks["grammar_"+name]=True;meta[name]={"seconds":time.perf_counter()-t,"schema_sha256":canonical(schema)}
patched,mode=apply_typed_patch(base,valid[1][2]);checks["stable_id_upsert_unset"]=mode=="typed_patch" and patched["objects"][0]["grounded"] is True and "support" not in patched["objects"][0] and "grounded" not in base["objects"][0]
def reject(name,v):
 try:apply_typed_patch(base,v)
 except (ValueError,TypeError,KeyError):checks[name]=True
 else:checks[name]=False
reject("unknown_id_rejected",{"patch":[{"op":"update_object","id":"missing","set":{"color_id":"red"}}]})
reject("invalid_color_rejected",{"patch":[{"op":"update_object","id":"entity0","set":{"color_id":"not_a_palette_color"}}]})
reject("unset_required_rejected",{"patch":[{"op":"update_object","id":"entity0","set":{},"unset":["color_id"]}]})
reject("conflicting_edits_atomic",{"patch":[{"op":"remove_object","id":"entity0"},{"op":"update_object","id":"entity0","set":{"grounded":True}}]})
checks["original_unchanged"]=base["objects"][0].get("support")=="ground"
r={"status":"PASS" if all(checks.values()) else "FAIL","checks":checks,"at":now(),"grammar":meta}
write(X/"reports/schema_cpu_smoke.json",r);print(r,flush=True)
raise SystemExit(r["status"]!="PASS")
