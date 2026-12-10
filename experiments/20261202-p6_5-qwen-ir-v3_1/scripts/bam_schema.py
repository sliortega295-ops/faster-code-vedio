"""BAM-4D v2 structured scene and stable-ID atomic patch schemas.

The JSON grammar constrains shape, palette, operation and existing target IDs.
Cross-field geometry, timing, references and physical semantics remain the
trusted compiler's job. Never coerce/pick a candidate from incomplete text.
"""
import copy,json,re
from jsonschema import Draft202012Validator

COLORS="red orange yellow lime green teal cyan blue navy purple pink white black gray brown tan silver cream".split()
ROLES=["hero","group_part","prop_or_portal"]
SHAPES=["box","sphere","cylinder","capsule","cone","plane"]
ETYPES="contact motion state appear disappear occlusion deform split camera bounce flight hold".split()
NONSOLID="liquid reflection flexible effect field".split()
IDPAT=r"^[A-Za-z][A-Za-z0-9_-]{0,31}$"
def obj(props,req=()):
 return {"type":"object","properties":props,"required":list(req),"additionalProperties":False}
def arr(item,minn=0,maxn=None):
 s={"type":"array","items":item,"minItems":minn}
 if maxn is not None:s["maxItems"]=maxn
 return s
def enum(xs):return {"type":"string","enum":list(xs)}
def ref(n):return {"$ref":"#/$defs/"+n}
N={"type":"number"}
POS={"type":"number","exclusiveMinimum":0}
T={"type":"number","minimum":0,"maximum":5.168}
ID={"type":"string","pattern":IDPAT}
V=arr(N,3,3);PV=arr(POS,3,3)
B={"type":"boolean"}
COLOR=enum(COLORS);EASE=enum(["linear","smooth","step"])
WIN=arr(T,2,2)
DEFS={}
DEFS["part"]=obj({"type":enum(SHAPES),"size":PV,"pos":V,"rot":V,"scale":PV,"color_id":COLOR},["type","size","pos"])
DEFS["keyframe"]=obj({"t_sec":T,"pos":V,"rot":V,"scale":PV,"visible":B,"color_id":COLOR,"ease":EASE},["t_sec"])
DEFS["path"]=obj({"t_sec":T,"pos":V},["t_sec","pos"])
DEFS["motion"]={"anyOf":[
 obj({"type":{"const":"follow_path"},"path":arr(ref("path"),2,80),"orient":B},["type","path"]),
 obj({"type":enum(["projectile","bounce"]),"start_sec":T,"end_sec":T,"velocity":V,"gravity":N,"restitution":N,"floor_y":N},["type","start_sec","end_sec","velocity"])
]}
NODE_FIELDS={"id":ID,"label":{"type":"string","minLength":1,"maxLength":72},"type":enum([*SHAPES,"composite"]),"size":PV,"pos":V,
 "rot":V,"scale":PV,"color_id":COLOR,"role":enum(ROLES),"group_id":ID,"parent":ID,"parts":arr(ref("part"),0,48),
 "keyframes":arr(ref("keyframe"),0,80),"motion":ref("motion"),"grounded":B,"rest_on":ID,"support":{"type":"string"},
 "windows":arr(WIN,1,64),"airborne":arr(WIN,0,64),"inside":ID,"collision":enum(["solid","none"]),"non_solid":enum(NONSOLID),
 "visible":B,"allow_overlap":arr(ID,0,64)}
NODE_REQUIRED=["id","label","type","pos","color_id","role"]
DEFS["object"]=obj(NODE_FIELDS,NODE_REQUIRED)
DEFS["effect"]=obj({"target":ID,"visible":B,"color_id":COLOR,"scale":PV,"offset":V,"ramp_sec":T},["target"])
EVENT_FIELDS={"id":ID,"type":enum(ETYPES),"subjects":arr(ID,1,64),"start_sec":T,"end_sec":T,"at_sec":T,"evidence":arr(ID,1,64),"effects":arr(ref("effect"),0,64)}
EVENT_REQUIRED=["id","type","subjects","start_sec","end_sec"]
DEFS["event"]=obj(EVENT_FIELDS,EVENT_REQUIRED)
DEFS["camframe"]=obj({"t_sec":T,"pos":V,"target":V,"fov":N,"span":POS,"ease":EASE},["t_sec"])
CAM_FIELDS={"mode":enum(["perspective","orthographic"]),"pos":V,"target":V,"fov":N,"span":POS,"keyframes":arr(ref("camframe"),0,80),"track":ID}
CAM_REQUIRED=["pos","target"]
DEFS["camera"]=obj(CAM_FIELDS,CAM_REQUIRED)
ENV_FIELDS={"ground":B,"ground_y":N,"ground_color":COLOR,"background":COLOR}
DEFS["environment"]=obj(ENV_FIELDS)
DEFS["scene"]=obj({"version":{"const":"bam4d-2"},"duration_sec":N,"environment":ref("environment"),
 "objects":arr(ref("object"),1,64),"camera":ref("camera"),"events":arr(ref("event"),1,64)},
 ["version","duration_sec","environment","objects","camera","events"])

def attach(root):
 return {**root,"$defs":copy.deepcopy(DEFS)}
def scene_schema():
 return attach(ref("scene"))
def visual_schema():
 return obj({"ok":B,"issues":arr(obj({"code":{"type":"string","maxLength":40},"message":{"type":"string","maxLength":100}},["code","message"]),0,3)},["ok","issues"])
def existing_ids(cur,key):
 if not isinstance(cur,dict) or not isinstance(cur.get(key),list):return None
 vals=cur[key]
 if not vals:return []
 if not all(isinstance(o,dict) and isinstance(o.get("id"),str) and re.fullmatch(IDPAT,o["id"]) for o in vals):return None
 ids=[o["id"] for o in vals]
 return ids if len(set(ids))==len(ids) else None
def can_patch(cur):
 return (existing_ids(cur,"objects") is not None and existing_ids(cur,"events") is not None
  and isinstance(cur.get("environment"),dict) and isinstance(cur.get("camera"),dict))
def edit_variant(op,fields,required,ids=None):
 allowed={k:v for k,v in fields.items() if k!="id"}
 props={"op":{"const":op}}
 if ids is not None:props["id"]=enum(ids)
 props["set"]=obj(allowed)
 optional=[k for k in allowed if k not in required]
 if optional:props["unset"]=arr(enum(optional),0,len(optional))
 req=["op","set"]+(["id"] if ids is not None else [])
 return obj(props,req)
def patch_schema(cur):
 # A fundamentally malformed base must be replaced by one full typed scene.
 full=obj({"ir":ref("scene")},["ir"])
 if not can_patch(cur):return attach(full)
 ops=[]
 for label,key,fields,required in [("object","objects",NODE_FIELDS,NODE_REQUIRED),("event","events",EVENT_FIELDS,EVENT_REQUIRED)]:
  ids=existing_ids(cur,key)
  if ids:
   ops.extend([edit_variant("update_"+label,fields,required,ids),
    obj({"op":{"const":"remove_"+label},"id":enum(ids)},["op","id"])])
  ops.append(obj({"op":{"const":"add_"+label},label:ref(label)},["op",label]))
 ops.extend([edit_variant("update_camera",CAM_FIELDS,CAM_REQUIRED),edit_variant("update_environment",ENV_FIELDS,[])])
 patch=obj({"patch":arr({"anyOf":ops},1,32)},["patch"])
 return attach({"anyOf":[patch,full]})

def validate_shape(value,schema):
 # Paths from the actual JSON value, not freeform index mutation.
 errs=list(Draft202012Validator(schema).iter_errors(value))
 if errs:
  e=errs[0]
  p="/"+"/".join(map(str,e.absolute_path))
  raise ValueError(f"schema at {p}: {e.message[:140]}")
def apply_typed_patch(cur,z):
 validate_shape(z,patch_schema(cur))
 if "ir" in z:return copy.deepcopy(z["ir"]),"replace_ir"
 x=copy.deepcopy(cur)
 # Stable IDs do not shift when neighbors are deleted. Conflicting edits fail atomically.
 target_changes={}
 for op in z["patch"]:
  name=op["op"]
  if name.startswith(("update_object","remove_object","add_object","update_event","remove_event","add_event")):
   verb,kind=name.split("_",1);k=kind+"s";lst=x[k]
   ident=op.get("id") if verb!="add" else op[kind]["id"]
   old=next((q for q in lst if q.get("id")==ident),None)
   prev=target_changes.get((kind,ident))
   if verb=="add":
    if old is not None or prev:raise ValueError("patch_semantic_conflict: duplicate add "+ident)
    lst.append(copy.deepcopy(op[kind]));target_changes[(kind,ident)]="add";continue
   if old is None or prev=="remove":raise ValueError("patch_semantic_conflict: missing target "+ident)
   if verb=="remove":lst.remove(old);target_changes[(kind,ident)]="remove";continue
   target_changes[(kind,ident)]="update"
  else:
   old=x["camera" if name=="update_camera" else "environment"]
  fields=op["set"];unset=op.get("unset",[])
  if set(fields)&set(unset):raise ValueError("patch_semantic_conflict: set/unset overlap")
  for f in unset:old.pop(f,None)  # idempotent, unlike RFC6902 removal of absent optional fields
  old.update(copy.deepcopy(fields)) # all allowed optional fields are upserted deterministically
 return x,"typed_patch"
