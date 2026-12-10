"""Real vLLM synthetic schema/think-budget transport check, never a Pilot case."""
from common import *
from coding_driver import initial_msgs,repair_msg,qwen_turn,parse_json
from bam_schema import *
from coding_model import load
P=X/"artifacts/smoke/structured_online";P.mkdir(parents=True,exist_ok=True)
prompt="A single red cube slides slowly across an empty neutral plane in a static camera, remaining grounded. Only that actor and its motion."
base={"version":"bam4d-2","duration_sec":5.167,"environment":{"ground":True},"objects":[
 {"id":"obj","label":"moving cube","type":"box","size":[.8,.8,.8],"pos":[-1,0,0],"color_id":"not_a_palette_color","role":"hero",
  "grounded":True,"keyframes":[{"t_sec":4,"pos":[1,0,0]}]}],
 "camera":{"mode":"orthographic","pos":[0,2.5,6],"target":[0,.5,0],"span":5},
 "events":[{"id":"move","type":"motion","subjects":["obj"],"start_sec":0,"end_sec":4}]}
r={"status":"FAIL","started_at":now(),"checks":{}}
try:
 text=qwen_turn(initial_msgs(prompt),P/"initial","initial")
 z=parse_json(text);validate_shape(z,scene_schema());r["checks"]["initial_typed_scene"]=True
 msgs=[initial_msgs(prompt)[0],repair_msg(prompt,base,{"errors":[{"code":"color","path":"/objects/0/color_id","want":"red"}],"omitted":0})]
 text=qwen_turn(msgs,P/"repair","repair",base);patch=parse_json(text);fixed,mode=apply_typed_patch(base,patch)
 validate_shape(fixed,scene_schema());r["checks"]["repair_typed_atomic"]=True;write(P/"repaired_ir.json",fixed)
 rows=[read(f) for f in sorted(P.rglob("model_receipt.json"))]
 r["checks"]["complete_grammar_responses"]=all(a.get("structured_shape_ok") is True for a in rows if a.get("status")=="PASS")
 r["checks"]["measured_repair_budget"]=any(a.get("phase")=="repair" and a.get("status")=="PASS" and a.get("thinking_token_budget")==512 and isinstance((a.get("usage") or {}).get("reasoning_tokens"),int) and a["usage"]["reasoning_tokens"]<=516 for a in rows)
 r["request_receipts"]=rows;r["status"]="PASS" if all(r["checks"].values()) else "FAIL"
except BaseException as e:r["error"]=err(e)
finally:r["finished_at"]=now();write(X/"reports/schema_online_smoke.json",r);print(json.dumps(r,ensure_ascii=False,indent=2),flush=True)
raise SystemExit(r["status"]!="PASS")
