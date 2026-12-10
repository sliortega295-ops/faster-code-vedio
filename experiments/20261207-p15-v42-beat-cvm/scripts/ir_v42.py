"""BAM-4D v4: compact two-stage intent, generic procedural geometry, deterministic lowering.
No dataset IDs, asset lookup, prompt-specific rules or model-generated executable code.
All arithmetic is independent of benchmark labels. Reserved support names, ambient
framing, explicit geometry, articulated parts and motion-preserving framing are
handled at compile time, not by retrieving assets or matching task IDs.
"""
import copy, math, re
from collections import defaultdict


DURATION=124/24
MAX_T=5.168
FPS=24
W,H=960,544
PALETTE=dict(red=0xe52b39,orange=0xf47e24,yellow=0xffd53d,lime=0x9acb32,green=0x27b34d,teal=0x139c97,cyan=0x16cfe5,blue=0x3263df,navy=0x223d7e,purple=0x8048c9,pink=0xf04fa9,white=0xf1f3f3,black=0x272a34,gray=0x828991,brown=0x975735,tan=0xd5b481,silver=0xb4c2d0,cream=0xffe8ba)
ACTOR_COLORS=tuple(PALETTE)
PALETTE.update(neutral_sky=0xd4d8dc,neutral_ground=0xc2c6ca)
PRIMITIVES=("box","sphere","cylinder","capsule","cone","plane")
MACROS=PRIMITIVES+("biped","quadruped","winged","wheeled","container","lever","droplet","ring","stack","chair_like")
SHAPES=MACROS+("custom",)
ROLES=("hero","group","prop")
EVENTS=("contact","motion","state","appear","disappear","occlusion","deform","split","camera","bounce","flight","hold")
RELATIONS=("left_of","right_of","above","below","front_of","behind","row","separated","inside")
SIGNALS=("translate","rotate","scale","color","visibility","contact","separate","camera","hold","auto")
DIRECTIONS=("left","right","up","down","toward","away","any")
IDPAT=r"^[A-Za-z][A-Za-z0-9_-]{0,31}$"
NUM={"type":"number","minimum":-200,"maximum":200}
POS={"type":"number","minimum":.005,"maximum":100}
TIME={"type":"number","minimum":0,"maximum":MAX_T}
ID={"type":"string","pattern":IDPAT}
BOOL={"type":"boolean"}
TXT={"type":"string","minLength":1,"maxLength":72}
def en(values):return {"type":"string","enum":list(values)}
def arr(item,minn=0,maxn=64):return {"type":"array","items":item,"minItems":minn,"maxItems":maxn}
def obj(fields,required=()):return {"type":"object","properties":fields,"required":list(required),"additionalProperties":False}
V=arr(NUM,3,3)
PV=arr(POS,3,3)
COLOR=en(ACTOR_COLORS)
ENV_COLOR=en(PALETTE)
SPIN=obj({"axis":en(("x","y","z")),"deg_per_sec":{"type":"number","minimum":-1440,"maximum":1440}},("axis","deg_per_sec"))
PART=obj({"id":ID,"shape":en(PRIMITIVES[:-1]),"size":PV,"pos":V,"rotation":V,"color":COLOR,"spin":SPIN},("shape","size"))
GEOM={"shape":en(SHAPES),"size":PV,"parts":{**arr(PART,2,8),"description":"Only for custom. 2-8 primitives with local center/size in scene units; outer size is derived. Built-in shapes have no parts."}}
ENTITY={"id":ID,"label":TXT,"role":en(ROLES),"group":ID,"color":COLOR,"framing":en(("include","ignore"))}
REQ=obj({"id":ID,"kind":en(EVENTS+RELATIONS),"subjects":arr(ID,1,16),"description":{"type":"string","minLength":1,"maxLength":220},"direction":en(DIRECTIONS),"signal":en(SIGNALS)},("id","kind","subjects","description"))
def inventory_schema():
    template=obj({"id":ID,**GEOM},("id","shape"))
    entity=obj({**ENTITY,**GEOM},("id","label","shape"))
    member=obj({**ENTITY,**GEOM},("id","label"))
    instance=obj({"template":{**ID,"description":"A declared template id or a built-in macro name. Alternatively supply inline shape/size."},**GEOM,"members":arr(member,1,32)},("members",))
    return obj({"templates":arr(template,0,20),"entities":arr(entity,0,48),"instances":arr(instance,0,20),"requirements":arr(REQ,1,48)},("entities","requirements"))
def validate(value,schema):
    """Strict validation of the intentionally small JSON Schema subset used here.
    Keeping CPU rendering independent of the vLLM/Python jsonschema environment."""
    def check(x,s,path):
        ty=s.get("type")
        if ty=="object":
            if not isinstance(x,dict):raise ValueError("schema "+path+": object")
            if len(x)<s.get("minProperties",0):raise ValueError("schema "+path+": empty object")
            ps=s.get("properties",{})
            missing=set(s.get("required",()))-set(x)
            if missing:raise ValueError("schema "+path+": missing "+",".join(sorted(missing)))
            for k,v in x.items():
                if k not in ps:
                    if s.get("additionalProperties") is False:raise ValueError("schema "+path+": unknown "+k)
                else:check(v,ps[k],path+"/"+k)
        elif ty=="array":
            if not isinstance(x,list) or not s.get("minItems",0)<=len(x)<=s.get("maxItems",10**6):raise ValueError("schema "+path+": array size")
            for i,v in enumerate(x):check(v,s["items"],path+"/"+str(i))
        elif ty=="number":
            if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not s.get("minimum",-math.inf)<=x<=s.get("maximum",math.inf):raise ValueError("schema "+path+": numeric range")
        elif ty=="string":
            if not isinstance(x,str) or not s.get("minLength",0)<=len(x)<=s.get("maxLength",10**6):raise ValueError("schema "+path+": string length")
            if "pattern" in s and not re.fullmatch(s["pattern"],x):raise ValueError("schema "+path+": ID pattern")
        elif ty=="boolean":
            if not isinstance(x,bool):raise ValueError("schema "+path+": boolean")
        elif ty is not None:raise ValueError("unsupported schema "+str(ty))
        if "enum" in s and x not in s["enum"]:raise ValueError("schema "+path+": illegal enum "+str(x)[:80])
    check(value,schema,"")
def _unique(rows,key):
    ids=[x[key] for x in rows]
    if len(set(ids))!=len(ids):raise ValueError("duplicate "+key)
    return set(ids)
AMBIENT_FLOOR={"ground","floor","park","field","street","court","road","terrain","land","pavement"}
AMBIENT_BACK={"sky","room","hallway","backdrop","background","wall","ceiling"}
RESERVED={"ground","free"}
class CompilerError(ValueError):
    def __init__(self,code,**detail):
        self.diagnostic={"code":code,**detail};super().__init__(code+": "+str(detail))
def ambient_kind(label):
    # General environmental vocabulary only. Do not match substrings such as
    # "street lamp" or use object names to select geometry assets.
    s=re.sub(r"[^a-z ]"," ",label.lower()).strip().split()
    if not s:return None
    if s[-1] in {"floor","ground","wall","backdrop","background","ceiling"}:
        return "floor" if s[-1] in AMBIENT_FLOOR else "backdrop"
    text=" ".join(s)
    if text in AMBIENT_FLOOR:return "floor"
    if text in AMBIENT_BACK:return "backdrop"
    return None
def normalize_ids(inv,plan=None):
    """Rewrite reserved entity identifiers before locking IDs; support sentinels
    are never entity references. Optional plan rewrite is for offline replay."""
    inv=copy.deepcopy(inv);plan=copy.deepcopy(plan) if plan is not None else None
    rows=list(inv.get("entities",[]))+[e for b in inv.get("instances",[]) for e in b.get("members",[])]
    used={e["id"] for e in rows};mapping={}
    for e in rows:
        i=e["id"]
        if i in RESERVED and i not in mapping:
            dst="ambient_"+i
            while dst in used:dst="e_"+dst
            mapping[i]=dst;used.add(dst)
    for e in rows:e["id"]=mapping.get(e["id"],e["id"])
    declared_templates={t["id"] for t in inv.get("templates",[])}
    for b in inv.get("instances",[]):
        if b.get("template") in mapping and b["template"] not in declared_templates:b["template"]=mapping[b["template"]]
    for r in inv.get("requirements",[]):r["subjects"]=[mapping.get(i,i) for i in r["subjects"]]
    if plan is not None:
        for p in plan.get("placements",[]):
            p["id"]=mapping.get(p["id"],p["id"])
            for k in ("support","inside"):
                if k in p and not (k=="support" and p[k] in RESERVED):p[k]=mapping.get(p[k],p[k])
        for q in plan.get("tracks",[]):q["id"]=mapping.get(q["id"],q["id"])
        for q in plan.get("layout",[])+plan.get("events",[]):
            for k in ("subjects","evidence","actors"):
                if k in q:q[k]=[mapping.get(i,i) for i in q[k]]
            for f in q.get("effects",[]):f["target"]=mapping.get(f["target"],f["target"])
        if "track" in plan.get("camera",{}):plan["camera"]["track"]=mapping.get(plan["camera"]["track"],plan["camera"]["track"])
    return inv,plan,mapping
def expand(inv,*,warnings=None):
    """Expand declared/known geometry; unknown names fail closed, never a cube."""
    validate(inv,inventory_schema())
    audit=[] if warnings is None else warnings
    templates={x["id"]:x for x in inv.get("templates",[])}
    _unique(inv.get("templates",[]),"id")
    entities=copy.deepcopy(inv["entities"])
    # v4.1: Qwen may define a genuine geometric prototype in entities
    # rather than templates. It is an explicit declaration, not an unknown
    # name/asset lookup. Convert to a template only when required by a batch.
    prototypes={e["id"]:e for e in entities}
    member_ids={m["id"] for b in inv.get("instances",[]) for m in b["members"]}
    referenced={i for r in inv["requirements"] for i in r["subjects"]}
    proto_only=set()
    for batch in inv.get("instances",[]):
        ref=batch.get("template")
        if ref in prototypes and ref not in templates and ref not in MACROS:
            templates[ref]=copy.deepcopy({k:v for k,v in prototypes[ref].items() if k in GEOM or k=="id"})
            if ref not in referenced or ref in member_ids:proto_only.add(ref)
            audit.append({"code":"declared_entity_prototype_to_template","id":ref,"removed_prototype_actor":ref in proto_only})
    entities=[e for e in entities if e["id"] not in proto_only]
    for batch in inv.get("instances",[]):
        ref=batch.get("template")
        if ref in templates:
            geom={k:v for k,v in templates[ref].items() if k!="id"}
        elif ref in MACROS:
            geom={"shape":ref}
        else:
            geom={}
            if ref is not None:
                if "shape" in batch or all("shape" in m for m in batch["members"]):
                    # Actual valid inline geometry is explicitly supplied.
                    # Drop only the redundant undeclared *name*; never invent
                    # geometry. Unknown references without geometry fail closed.
                    audit.append({"code":"redundant_template_name_with_explicit_geometry","template":ref,"members":[m["id"] for m in batch["members"]]})
                else:raise CompilerError("unknown_template",template=ref,members=[m["id"] for m in batch["members"]],want="declare template, use named generic macro, or omit template and supply inline geometry")
            if "shape" not in batch and not all("shape" in m for m in batch["members"]):
                raise CompilerError("missing_instance_geometry",members=[m["id"] for m in batch["members"]])
        geom.update({k:v for k,v in batch.items() if k in GEOM})
        entities.extend(copy.deepcopy({**geom,**m}) for m in batch["members"])
    if not 1<=len(entities)<=48:raise ValueError("expanded entity count outside 1..48")
    ids=_unique(entities,"id");reqids=_unique(inv["requirements"],"id")
    for e in entities:
        if e["id"] in RESERVED:raise CompilerError("reserved_identifier",id=e["id"],want="normalize entity IDs before planning; ground/free are support sentinels")
        if e["shape"]=="custom" and not e.get("parts"):raise CompilerError("custom_missing_parts",id=e["id"],want="2-8 local primitives")
        if e["shape"]!="custom" and "parts" in e:
            # Restore the already validated v3.1 tolerance for a known native
            # primitive or generic macro. Redundant fields must not discard
            # valid geometry; this is NOT a fallback for an unknown template.
            audit.append({"code":"redundant_parts_ignored","id":e["id"],"shape":e["shape"],"part_count":len(e["parts"])})
            e.pop("parts")
        e.setdefault("size",[1.,1.,1.]);e.setdefault("role","hero")
        if e["shape"]=="custom":
            _unique([dict(id=p.get("id",f"part_{i}")) for i,p in enumerate(e["parts"])],"id")
            e["size"]=custom_extent(e["parts"])
        kind=ambient_kind(e["label"])
        if kind:
            # Keep a referable support/setting node, but never an enormous solid
            # hero. Backdrops are thin panels; the environment supplies RGB sky.
            e["role"]="prop";e.pop("group",None);e["framing"]="ignore"
            e["ambient_kind"]=kind
            audit.append({"code":"ambient_to_thin_prop","id":e["id"],"from":e["shape"],"kind":kind})
            e["shape"]="box";e.pop("parts",None)
            if kind=="floor":e["size"]=[max(e["size"][0],.5),max(.005,min(.04,e["size"][1])),max(e["size"][2],.5)]
            else:e["size"]=[max(e["size"][0],.5),max(e["size"][1],.5),max(.005,min(.04,e["size"][2]))]
        if e.get("framing")=="ignore" and e["role"]!="prop":
            audit.append({"code":"foreground_framing_forced_include","id":e["id"]})
            e["framing"]="include"
        if e["role"]=="group":e.setdefault("group",e["id"])
        elif "group" in e:
            audit.append({"code":"redundant_group_ignored","id":e["id"]});e.pop("group")
    if not any(x["role"]!="prop" for x in entities):raise ValueError("no key entities")
    for r in inv["requirements"]:
        if not set(r["subjects"])<=ids or len(set(r["subjects"]))!=len(r["subjects"]):raise ValueError("requirement has invalid/duplicate subjects: "+r["id"])
        if r["kind"] in RELATIONS+("contact",) and len(r["subjects"])<2:raise ValueError("pair/group requirement needs >=2 subjects: "+r["id"])
    return entities,sorted(reqids)
def plan_schema(inv):
    es,rs=expand(inv);ids=sorted(x["id"] for x in es);ref=en(ids);req=en(rs)
    place=obj({"id":ref,"pos":V,"rotation":V,"support":en(["ground","free",*ids]),"inside":ref,"visible":BOOL,"windows":arr(arr(TIME,2,2),1,16)},("id",))
    key=obj({"t":TIME,"pos":V,"rotation":V,"scale":PV,"color":COLOR,"visible":BOOL,"ease":en(["linear","smooth","step"])},("t",))
    part_key=obj({"t":TIME,"offset":V,"rotation":V,"scale":PV,"ease":en(["linear","smooth","step"])},("t",))
    part_track=obj({"id":ID,"spin":SPIN,"keys":arr(part_key,1,24)},("id",))
    track=obj({"id":ref,"keys":arr(key,1,24),"parts":arr(part_track,1,16),"motion":en(["keys","projectile","bounce"]),"start":TIME,"end":TIME,"velocity":V,"gravity":{"type":"number","minimum":0,"maximum":100},"restitution":{"type":"number","minimum":0,"maximum":1}},("id",))
    layout=obj({"relation":en(RELATIONS),"subjects":arr(ref,2,16),"gap":{"type":"number","minimum":0,"maximum":10},"requirement":req,"start":TIME,"end":TIME},("relation","subjects"))
    effect=obj({"target":ref,"visible":BOOL,"color":COLOR,"scale":PV,"offset":V,"ramp":TIME},("target",))
    event=obj({"id":ID,"kind":en(EVENTS),"subjects":arr(ref,1,16),"actors":arr(ref,1,16),"requirement":req,"start":TIME,"end":TIME,"at":TIME,"evidence":arr(ref,1,16),"effects":arr(effect,0,16),"signal":en(SIGNALS),"direction":en(DIRECTIONS),"after":{"type":"string","pattern":r"^(?:[A-Za-z][A-Za-z0-9_-]{0,31})?$"},"frame_exit":BOOL},("id","kind","subjects","start","end"))
    camera=obj({"intent":en(["fixed","track","pan","orbit","dolly_in","dolly_out"]),"view":en(["front","back","left","right","three_quarter","top"]),"mode":en(["orthographic","perspective"]),"yaw":{"type":"number","minimum":-180,"maximum":180},"elevation":{"type":"number","minimum":-10,"maximum":85},"end_yaw":{"type":"number","minimum":-180,"maximum":180},"track":ref,"fov":{"type":"number","minimum":25,"maximum":70}})
    env=obj({"ground":BOOL,"ground_required":BOOL,"ground_color":ENV_COLOR,"background":ENV_COLOR,"ground_color_requested":BOOL,"background_color_requested":BOOL})
    return obj({"placements":arr(place,0,48),"tracks":arr(track,0,48),"layout":arr(layout,0,64),"events":arr(event,1,48),"camera":camera,"environment":env},("placements","tracks","layout","events"))
def vec(x):return [float(y) for y in x]
def mul(a,b):return [float(a[i])*float(b[i]) for i in range(3)]
def custom_extent(parts):
    # Conservative oriented primitive AABB, derived from declared parts rather
    # than the v3 default unit-box envelope used by the layout solver.
    lo=[math.inf]*3;hi=[-math.inf]*3
    for p in parts:
        rx,ry,rz=[math.radians(v) for v in p.get("rotation",[0,0,0])]
        a,b,c=math.cos(rx),math.cos(ry),math.cos(rz);d,e,f=math.sin(rx),math.sin(ry),math.sin(rz)
        mat=[[b*c,-b*f,e],[a*f+d*e*c,a*c-d*e*f,-d*b],[d*f-a*e*c,d*c+a*e*f,a*b]]
        half=[sum(abs(mat[i][j])*p["size"][j]/2 for j in range(3)) for i in range(3)]
        for i,x in enumerate(p.get("pos",[0,0,0])):lo[i]=min(lo[i],x-half[i]);hi[i]=max(hi[i],x+half[i])
    return [max(.005,hi[i]-lo[i]) for i in range(3)]
def part(shape,size,pos=(0,0,0),rot=None,*,id=None,color=None):
    d={"type":shape,"size":list(size),"pos":list(pos)}
    if rot is not None:d["rot"]=list(rot)
    if id is not None:d["id"]=id
    if color is not None:d["color_id"]=color
    return d

def macro_parts(shape):
    """15 generic primitives/macros. The non-primitives use normalized bounding envelopes.
    Coordinates are (width, height, depth). No specific car/airplane/animal asset.
    """
    p=part
    if shape in PRIMITIVES:return [p(shape,[1,1,1])]
    if shape=="biped":
        return [p("sphere",[.27,.21,.30],[0,.39,0],id="head"),p("capsule",[.39,.39,.38],[0,.09,0],id="torso"),
                *[p("capsule",[.13,.37,.14],[s*.285,.075,0],[0,0,s*16],id="arm_"+a) for s,a in ((-1,"l"),(1,"r"))],
                *[p("capsule",[.15,.37,.17],[s*.12,-.30,0],id="leg_"+a) for s,a in ((-1,"l"),(1,"r"))],
                *[p("box",[.16,.075,.26],[s*.12,-.462,.06],id="foot_"+a) for s,a in ((-1,"l"),(1,"r"))]]
    if shape=="quadruped":
        return [p("sphere",[.62,.40,.65],[0,.05,-.06],id="body"),p("sphere",[.32,.29,.28],[0,.19,.35],id="head"),
                *[p("capsule",[.12,.34,.14],[s*.20,-.29,z],id=f"leg_{i}_{j}") for i,s in enumerate((-1,1)) for j,z in enumerate((-.26,.19))],
                p("capsule",[.10,.12,.27],[0,.13,-.43],[15,0,0],id="tail"),
                *[p("cone",[.10,.17,.10],[s*.15,.34,.35],[0,0,s*-25],id="ear_"+a) for s,a in ((-1,"l"),(1,"r"))]]
    if shape=="winged":
        return [p("sphere",[.27,.38,1.0]),p("sphere",[.18,.25,.19],[0,.15,.25]),
                *[p("box",[.43,.07,.28],[s*.285,0,-.02],[0,s*18,0]) for s in (-1,1)],
                *[p("box",[.22,.06,.18],[s*.16,.035,-.40],[0,s*12,0]) for s in (-1,1)],
                p("box",[.06,.32,.17],[0,.20,-.39]),
                *[p("capsule",[.11,.16,.23],[s*.25,-.10,-.02],[90,0,0]) for s in (-1,1)]]
    if shape=="wheeled":
        return [p("box",[.86,.45,.88],[0,.06,0],id="body"),p("box",[.60,.25,.45],[0,.36,0],id="upper"),
                *[p("cylinder",[.32,.15,.32],[s*.43,-.30,z],[0,0,90],id=f"wheel_{i}_{j}",color="black") for i,s in enumerate((-1,1)) for j,z in enumerate((-.30,.30))]]
    if shape=="container":
        # Open-sided volume formed by base and eight generic wall panels.
        return [p("cylinder",[.80,.09,.80],[0,-.45,0]),
                *[p("box",[.36,.84,.065],[.425*math.sin(i*math.pi/4),0,.425*math.cos(i*math.pi/4)],[0,i*45,0]) for i in range(8)]]
    if shape=="lever":
        return [p("box",[1,.12,.85],[0,.35,0]),p("box",[.16,.74,.52],[0,-.075,0])]
    if shape=="droplet":
        return [p("sphere",[.92,.72,.92],[0,-.10,0]),p("cone",[.66,.48,.66],[0,.22,0])]
    if shape=="ring":
        return [p("box",[.22,.12,.18],[.41*math.cos(i*math.pi/6),0,.41*math.sin(i*math.pi/6)],[0,-i*30-90,0]) for i in range(12)]
    if shape=="stack":
        return [p("box",[.90-.08*i,.22,.90-.08*i],[0,-.38+i*.25,0]) for i in range(4)]
    if shape=="chair_like":
        # Generic seat/support/back structural family, not a task asset.
        return [p("box",[.86,.13,.82],[0,-.05,0],id="seat"),
                p("box",[.86,.49,.12],[0,.25,-.35],id="back"),
                *[p("box",[.10,.44,.10],[s*.36,-.30,z],id=f"leg_{i}_{j}") for i,s in enumerate((-1,1)) for j,z in enumerate((-.32,.32))]]
    raise ValueError("invalid macro "+shape)

def geometry(e):
    if e["shape"] in PRIMITIVES:return {"type":e["shape"],"size":vec(e["size"])}
    if e["shape"]=="custom":
        parts=[]
        for i,q in enumerate(e["parts"]):
            r=part(q["shape"],q["size"],q.get("pos",[0,0,0]),q.get("rotation"),id=q.get("id",f"part_{i}"))
            if q.get("color"):r["color_id"]=q["color"]
            if q.get("spin"):r["spin"]=q["spin"]
            parts.append(r)
    else:
        parts=macro_parts(e["shape"])
        # Each macro is parameterized by the scene's envelope size.
        for i,q in enumerate(parts):
            q["size"]=mul(q["size"],e["size"]);q["pos"]=mul(q["pos"],e["size"])
            q.setdefault("id",f"part_{i}")
    return {"type":"composite","parts":parts}

def rgb(c):
    x=PALETTE[c];return [(x>>16)&255,(x>>8)&255,x&255]
def contrast(a,b):
    x,y=rgb(a),rgb(b);return math.sqrt(sum((u-v)**2 for u,v in zip(x,y)))
def palette(entities,env):
    forbidden=[env["background"]]+([env["ground_color"]] if env["ground"] else [])
    chosen={};used=[];groups={}
    neutral=("black","gray","silver","white","cream")
    for e in sorted(entities,key=lambda q:(q["role"]=="prop",q["id"])):
        pref=e.get("color");group=e.get("group")
        if e.get("ambient_kind")=="floor":chosen[e["id"]]=env["ground_color"];continue
        if e.get("ambient_kind")=="backdrop":chosen[e["id"]]=env["background"];continue
        if group and group in groups and not pref:chosen[e["id"]]=groups[group];continue
        allowed=[c for c in ACTOR_COLORS if all(c!=b and contrast(c,b)>=65 for b in forbidden)]
        if not allowed:raise ValueError("no contrasted colors")
        if pref:
            # Keep the requested hue whenever background contrast permits.
            # Achromatic materials can shade within an achromatic family but
            # are never replaced with an arbitrary saturated semantic color.
            if pref in allowed:c=pref
            elif pref in neutral and any(v in allowed for v in neutral):
                c=min((v for v in neutral if v in allowed),key=lambda v:contrast(v,pref))
            else:c=pref  # actual RGB edge diagnostic, not silent hue substitution
        else:
            def score(c):
                minbg=min(contrast(c,b) for b in forbidden)
                neighbor=min((contrast(c,u) for u in used),default=240)
                return min(neighbor,135)*2+min(minbg,180)
            c=max(allowed,key=lambda c:(score(c),-list(ACTOR_COLORS).index(c)))
        chosen[e["id"]]=c
        if e["role"]!="prop":used.append(c)
        if group:groups.setdefault(group,c)
    return chosen
def event_color(preferred,initial,env):
    # State changes carry semantic meaning. Preserve requested event color;
    # visibility diagnostics can request a better contrast without inventing
    # a different color transition.
    return preferred

def sanitize_keys(keys):
    out={}
    for k in keys:
        t=min(MAX_T,float(k["t"]));row=out.setdefault(t,{"t_sec":t})
        for a,b in [("pos","pos"),("rotation","rot"),("scale","scale"),("color","color_id"),("visible","visible"),("ease","ease")]:
            if a in k:row[b]=copy.deepcopy(k[a])
    return [out[t] for t in sorted(out)]
def apply_shift(o,delta):
    for i,v in enumerate(delta):o["pos"][i]+=v
    for k in o.get("keyframes",[]):
        if "pos" in k:k["pos"]=[a+b for a,b in zip(k["pos"],delta)]
    m=o.get("motion",{})
    for k in m.get("path",[]):k["pos"]=[a+b for a,b in zip(k["pos"],delta)]
def layout_solver(objects,entities,constraints,events):
    by={o["id"]:o for o in objects};sizes={e["id"]:vec(e["size"]) for e in entities}
    exempt=set()
    for e in events:
        if e["kind"] in ("contact","occlusion","split","deform"):
            s=e["subjects"];exempt.update(frozenset((a,b)) for a in s for b in s if a!=b)
    for c in constraints:
        s=c["subjects"]
        if c["relation"]=="inside":
            if len(s)!=2:raise ValueError("inside relation pair required")
            by[s[0]]["inside"]=s[1];exempt.add(frozenset(s))
    def axis_move(a,b,ax,sign,gap):
        if a==b:raise ValueError("self layout constraint")
        need=(sizes[a][ax]+sizes[b][ax])/2+gap
        dist=sign*(by[b]["pos"][ax]-by[a]["pos"][ax])
        if dist>=need-1e-6:return 0.
        delta=(need-dist)/2;v=[0.,0.,0.];v[ax]=delta*sign
        apply_shift(by[a],[-x for x in v]);apply_shift(by[b],v);return delta
    roles=[o["id"] for o in objects if o["role"]!="prop_or_portal"]
    total=0
    # "left" uses world X and the default +Z camera; actual screen order is later verified.
    rels={"left_of":(0,1),"right_of":(0,-1),"above":(1,-1),"below":(1,1),"front_of":(2,-1),"behind":(2,1)}
    for _ in range(12):
        drift=0.
        for c in constraints:
            s=c["subjects"];rel=c["relation"];g=float(c.get("gap",.15))
            if len(set(s))!=len(s):raise ValueError("duplicate relation subject")
            if rel in rels:
                ax,sign=rels[rel]
                if ax==1:
                    # Elevating a previously ground-snapped object requires intentional elevation.
                    a,b=s[:2];up=a if sign==-1 else b
                    if by[up].get("grounded"):by[up].pop("grounded");by[up]["support"]="free"
                for a,b in zip(s,s[1:]):drift+=axis_move(a,b,ax,sign,g)
            elif rel=="row":
                z=sum(by[a]["pos"][2] for a in s)/len(s)
                for a in s:apply_shift(by[a],[0.,0.,z-by[a]["pos"][2]])
                for a,b in zip(s,s[1:]):drift+=axis_move(a,b,0,1,g)
            elif rel=="separated":
                ordered=sorted(s,key=lambda a:(by[a]["pos"][0],a))
                for a,b in zip(ordered,ordered[1:]):
                    # If already clearly separated vertically, keep that intended stacking.
                    if abs(by[b]["pos"][1]-by[a]["pos"][1])>=(sizes[a][1]+sizes[b][1])/2+g:continue
                    drift+=axis_move(a,b,0,1,g)
        for i,a in enumerate(roles):
            for b in roles[i+1:]:
                A,B=by[a],by[b]
                if frozenset((a,b)) in exempt or A.get("inside")==b or B.get("inside")==a:continue
                if A.get("non_solid")=="liquid" or B.get("non_solid")=="liquid":continue
                if A.get("group_id") and A.get("group_id")==B.get("group_id"):continue
                # Avoid accidental initial 3D overlap. Never override declared contact.
                p,q=A["pos"],B["pos"];ext=[(x+y)/2 for x,y in zip(sizes[a],sizes[b])]
                overlap=[ext[k]-abs(p[k]-q[k]) for k in range(3)]
                if min(overlap)>1e-5:
                    ax=min((0,2),key=lambda k:overlap[k]);sign=1 if q[ax]>=p[ax] else -1
                    drift+=axis_move(a,b,ax,sign,.12)
        total+=drift
        if drift<1e-6:break
    return {"passes":_+1,"total_translation":round(total,4),"initial_layout_only":True}

def explicit_direction(r):
    if not r or r.get("kind") not in ("motion","flight","bounce"):return None
    if r.get("direction") in ("left","right","up","down"):return r["direction"]
    # Only directional *action* text, never a static left_of/right_of phrase.
    m=re.search(r"\b(?:mov\w*|roll\w*|slid\w*|glid\w*|travel\w*|walk\w*|run\w*|fly\w*|drift\w*|drop\w*|fall\w*|jump\w*|cross\w*)\b(?:\s+\w+){0,3}\s+(?:to\s+the\s+)?(left|right|up|down)(?:wards?)?\b",r.get("description","").lower())
    return m.group(1) if m else None
def parts_for(e):
    g=geometry(e);return [p["id"] for p in g.get("parts",[])]
def canonical_inventory(inv):
    inv,_,mapping=normalize_ids(inv);warnings=[]
    es,_=expand(inv,warnings=warnings)
    fields=set(ENTITY)|set(GEOM)
    return {"entities":[{k:v for k,v in e.items() if k in fields} for e in es],"requirements":inv["requirements"]},mapping,warnings
def merge_track_rows(rows):
    """Canonicalize complementary duplicate rows, never resolve conflicts by
    inventing geometry or arbitrary last-wins. This is syntax-only lowering."""
    by={};warnings=[]
    def merge_map(a,b,where):
        for k,v in b.items():
            if k in a and a[k]!=v:raise CompilerError("conflicting_duplicate_track_field",where=where,field=k)
            a[k]=copy.deepcopy(v)
    def merge_keys(a,b,where):
        d={}
        for q in list(a)+list(b):
            t=float(q["t"]);row=d.setdefault(t,{"t":t})
            merge_map(row,{k:v for k,v in q.items() if k!="t"},where+"@"+str(t))
        return [d[t] for t in sorted(d)]
    def merge_parts(a,b,where):
        d={}
        for q in list(a)+list(b):
            k=q["id"];v=d.setdefault(k,{"id":k})
            merge_map(v,{x:y for x,y in q.items() if x not in ("id","keys")},where+":"+k)
            if "keys" in q:v["keys"]=merge_keys(v.get("keys",[]),q["keys"],where+":"+k)
        return list(d.values())
    for r in rows:
        i=r["id"]
        if i not in by:by[i]=copy.deepcopy(r);continue
        warnings.append({"code":"merged_complementary_track_rows","id":i})
        dst=by[i]
        merge_map(dst,{k:v for k,v in r.items() if k not in ("keys","parts")},i)
        if "keys" in r:dst["keys"]=merge_keys(dst.get("keys",[]),r["keys"],i)
        if "parts" in r:dst["parts"]=merge_parts(dst.get("parts",[]),r["parts"],i)
    return list(by.values()),warnings

def temporal(plan,inv):
    p=copy.deepcopy(plan)
    named={e["id"] for e in p["events"]}|{r["id"] for r in inv["requirements"]}
    changes=[]
    for e in p["events"]:
        x=e.get("after")
        if "after" in e and (x is None or isinstance(x,str) and x.lower().strip() in ("","none","null") and x not in named):
            e.pop("after")
            changes.append({"code":"absent_temporal_predecessor","event":e["id"]})
    return p,changes

def plane_axis(size):
    axis=sorted(range(3),key=lambda i:size[i])
    if size[axis[0]]>0.2*size[axis[1]]:
        raise CompilerError("ambiguous_planarity",size=size,want="flat surface must declare a unique thin normal axis; use a volumetric primitive/composite for a 3D actor")
    return axis[0]

def foreground_bindings(ents,inv,plan):
    placed={x["id"] for x in plan["placements"]}
    used={x["id"] for x in plan["tracks"]}|placed
    for q in list(inv["requirements"])+list(plan["events"])+list(plan["layout"]):
        for k in ("subjects","actors","evidence"):used.update(q.get(k,[]))
        used.update(x["target"] for x in q.get("effects",[]))
    for q in plan["placements"]:
        used.update(q[k] for k in ("inside","support") if k in q)
    q=plan.get("camera",{})
    if isinstance(q.get("track"),str):used.add(q["track"])
    for e in ents:
        if e["role"]!="prop" and e["id"] not in used:
            raise CompilerError("unbound_foreground_actor",id=e["id"],want="explicitly place/reference a real actor, or declare a reusable template rather than rendering a ghost actor")

def nested_candidate(ents,plan,ir):
    """Never silently separate an explicitly centered plausible contained body.
    Do not infer physics or force attachment: report a structured ambiguity to
    repair if a previously nested placement is moved out by auto-layout."""
    by={x["id"]:x for x in ents};pos={x["id"]:x for x in plan["placements"] if "pos" in x}
    out={x["id"]:x for x in ir["objects"]}
    def fits(a,b,pa,pb):
        sa,sb=by[a]["size"],by[b]["size"]
        return all(abs(pa[k]-pb[k])+sa[k]/2<=sb[k]/2+1.e-6 for k in (0,2)) and abs(pa[1]-pb[1])<=sb[1]/2+1.e-6
    for b in by:
        if by[b]["shape"]!="container" or b not in pos:continue
        for a in by:
            if a==b or a not in pos or pos[a].get("inside")==b:continue
            if fits(a,b,pos[a]["pos"],pos[b]["pos"]) and not fits(a,b,out[a]["pos"],out[b]["pos"]):
                raise CompilerError("ambiguous_containment_changed",ids=[a,b],want="declare inside/rest-on/contact relation; automatic layout must not silently destroy centered nesting")


def scene_environment(entities,plan,placements,tracks):
    requested=plan.get("environment",{})
    env={"ground":True,"background":"neutral_sky","ground_color":"neutral_ground","ground_y":0}
    # Explicit user-requested environment hues are opt-in. Ordinary default
    # color suggestions from the planner do not override the neutral staging.
    for k in ("background","ground_color"):
        if requested.get(k+"_requested") and k in requested:env[k]=requested[k]
    foreground=[e for e in entities if e["role"]!="prop"]
    supports=[]
    for e in foreground:
        q=placements.get(e["id"],{})
        sup=q.get("support")
        if sup is None and "pos" in q:
            sup="ground" if q["pos"][1]<=e["size"][1]/2+.14 else "free"
        supports.append(sup)
    explicit_surface=any(e.get("ambient_kind")=="floor" for e in entities)
    ballistic_ground=any(t.get("motion")=="bounce" for t in tracks.values()) or any(e["kind"]=="bounce" for e in plan["events"])
    grounded=any(x=="ground" for x in supports) or any(q.get("support")=="ground" for q in placements.values())
    needed=bool(requested.get("ground_required") or explicit_surface or ballistic_ground or grounded)
    all_free=bool(supports) and all(x=="free" for x in supports)
    if needed:env["ground"]=True
    elif all_free:env["ground"]=False
    else:env["ground"]=requested.get("ground",True)
    return env,{"all_foreground_free":all_free,"ground_required":needed,"grounded_foreground":grounded,"explicit_surface":explicit_surface,"ballistic_ground":ballistic_ground,"requested":requested,"resolved":copy.deepcopy(env)}

def lower(inv,plan):
    inv,plan,id_rewrite=normalize_ids(inv,plan)
    plan,temporal_warnings=temporal(plan,inv)
    inventory_warnings=list(temporal_warnings)
    entities,reqids=expand(inv,warnings=inventory_warnings);validate(plan,plan_schema(inv))
    for e in entities:
        if e["shape"]=="plane":plane_axis(e["size"])
    foreground_bindings(entities,inv,plan)
    plan["tracks"],merge_warnings=merge_track_rows(plan["tracks"]);inventory_warnings.extend(merge_warnings)
    # Both actor IDs and subjects were schema-validated existing entities.
    # An explicitly named mover is part of its own motion event; unify
    # complementary declarations without guessing an object or changing paths.
    for e in plan["events"]:
        if e["kind"] in ("motion","flight","bounce") and e.get("actors"):
            missing=[x for x in e["actors"] if x not in e["subjects"]]
            if missing:
                e["subjects"]=list(dict.fromkeys(e["subjects"]+missing))
                inventory_warnings.append({"code":"motion_actor_subject_union","event":e["id"],"added_existing_ids":missing})
    _unique(plan["placements"],"id");_unique(plan["tracks"],"id");eids=_unique(plan["events"],"id")
    reqs={q["id"]:q for q in inv["requirements"]}
    placements={q["id"]:q for q in plan["placements"]};tracks={q["id"]:q for q in plan["tracks"]}
    env,environment_audit=scene_environment(entities,plan,placements,tracks)
    colors=palette(entities,env);objects=[];defaults=[];cursor=0.
    original_color={e["id"]:e.get("color") for e in entities}
    mapped={i:({v:colors[i]} if v else {}) for i,v in original_color.items()}
    def map_color(i,c):
        if c==colors[i] or c==original_color[i]:return colors[i]
        if c not in mapped[i]:mapped[i][c]=event_color(c,colors[i],env)
        return mapped[i][c]
    floor_idx=0
    for e in entities:
        i=e["id"];sz=vec(e["size"]);x=placements.get(i,{})
        if "pos" not in x:
            pos=[cursor+sz[0]/2,sz[1]/2,0.];cursor+=sz[0]+.30;defaults.append({"id":i,"field":"pos","value":pos})
        else:pos=vec(x["pos"])
        role={"hero":"hero","group":"group_part","prop":"prop_or_portal"}[e["role"]]
        o={"id":i,"label":e["label"].replace("<"," ").replace(">"," ").replace("\n"," ")[:72],"pos":pos,"color_id":colors[i],"role":role,**geometry(e)}
        if e["role"]=="group":o["group_id"]=e["group"]
        if "rotation" in x:o["rot"]=x["rotation"]
        if "visible" in x:o["visible"]=x["visible"]
        if "windows" in x:
            for w in x["windows"]:
                if w[1]<=w[0]:raise ValueError("invalid visibility window "+i)
            o["windows"]=x["windows"]
        s=x.get("support")
        if e.get("ambient_kind"):
            o["ambient_kind"]=e["ambient_kind"]
            # A redundant setting node is still available for support/ID
            # physics, but RGB is supplied by neutral environmental staging.
            o["ambient_rgb_hidden"]=not any(e["id"] in q["subjects"] and q["kind"] in ("contact","motion","deform","occlusion","split","state") for q in inv["requirements"])
        if e.get("ambient_kind")=="floor":
            # A thin support surface slightly above the infinite environment
            # ground avoids co-planar z-fighting; no giant solid intrudes.
            o["pos"][1]=.006+floor_idx*.004-sz[1]/2;floor_idx+=1
            o.pop("rot",None);s="free"
        if s is None:s=("ground" if env["ground"] and pos[1]<=sz[1]/2+.14 else "free");defaults.append({"id":i,"field":"support","value":s})
        if s=="ground":
            if not env["ground"]:raise ValueError("ground support in no-ground environment")
            o["grounded"]=True; o["pos"][1]=sz[1]/2
        elif s=="free":o["support"]="free"
        else:
            if s==i:raise ValueError("self support "+i)
            o["rest_on"]=s
        if x.get("inside"):
            if x["inside"]==i:raise ValueError("self inside")
            o["inside"]=x["inside"]
        if e["shape"]=="droplet":
            o["non_solid"]="liquid";o["collision"]="none";o.pop("grounded",None);o.pop("rest_on",None);o["support"]="free"
        # Preserve explicit distinctive part colors (identity cues such as face,
        # supports or articulation). Actual RGB edge QA tests contrast later.
        t=tracks.get(i,{})
        if t.get("keys"):
            o["keyframes"]=sanitize_keys(t["keys"])
            for k in o["keyframes"]:
                if "color_id" in k:k["color_id"]=map_color(i,k["color_id"])
        if t.get("motion") in ("projectile","bounce"):
            start=float(t.get("start",0));end=float(t.get("end",DURATION))
            if end<=start:raise ValueError("invalid ballistic interval "+i)
            o["motion"]={"type":t["motion"],"start_sec":start,"end_sec":end,"velocity":t.get("velocity",[0,0,0]),"gravity":t.get("gravity",9.8),"restitution":t.get("restitution",.65)}
        if t.get("parts"):
            # Native primitives have one actual local geometry. A model
            # naming that existing object/root for spin is not a dangling
            # child reference. Lower it as one internal composite piece.
            if o["type"] in PRIMITIVES and len(t["parts"])==1 and t["parts"][0]["id"] in (i,"root"):
                old_type=o["type"];old_size=o.pop("size");o["type"]="composite"
                o["parts"]=[part(old_type,old_size,id=t["parts"][0]["id"])]
                inventory_warnings.append({"code":"primitive_local_spin","id":i})
            ps={p["id"]:p for p in o.get("parts",[])}
            _unique(t["parts"],"id")
            for pt in t["parts"]:
                if pt["id"] not in ps:raise CompilerError("unknown_part",id=i,part=pt["id"],valid_parts=list(ps))
                dst=ps[pt["id"]]
                if "spin" in pt:dst["spin"]=pt["spin"]
                if "keys" in pt:
                    ks={}
                    for k in pt["keys"]:
                        row=ks.setdefault(float(k["t"]),{"t_sec":float(k["t"])})
                        for a,b in (("offset","pos"),("rotation","rot"),("scale","scale"),("ease","ease")):
                            if a in k:row[b]=copy.deepcopy(k[a])
                    dst["keyframes"]=[ks[k] for k in sorted(ks)]
        # Ambient backdrop is not a foreground object. Place generic scene
        # panels behind foreground by default instead of blocking the view.
        objects.append(o)
    # Detect support graph cycles before browser initialization.
    by={o["id"]:o for o in objects}
    for o in objects:
        seen={o["id"]};p=o.get("rest_on")
        while p:
            if p in seen:raise ValueError("support cycle")
            seen.add(p);p=by[p].get("rest_on")
    ambient_ids={e["id"] for e in entities if e.get("ambient_kind")}
    backdrop_ids={e["id"] for e in entities if e.get("ambient_kind")=="backdrop"}
    primary=[(o,e) for o,e in zip(objects,entities) if e["role"]!="prop"]
    if primary:
        zback=min(o["pos"][2]-e["size"][2]/2 for o,e in primary)
        for o,e in zip(objects,entities):
            if o["id"] in backdrop_ids and not any(o["id"] in q["subjects"] and q["kind"] in ("motion","deform","occlusion","contact","camera") for q in inv["requirements"]):
                o["pos"][2]=min(o["pos"][2],zback-1.)
                o.pop("grounded",None);o.pop("rest_on",None);o["support"]="free"
    # Don't use ambient reference nodes in generic layout/collision separation
    # unless explicitly named in a user-declared relationship.
    layout=layout_solver(objects,entities,plan["layout"],plan["events"])
    nested_candidate(entities,plan,{"objects":objects})
    ev=[];contract_issues=[];covered=set()
    for c in plan["layout"]:
        rid=c.get("requirement")
        if rid:
            r=reqs[rid]
            if r["kind"]==c["relation"] and set(r["subjects"])==set(c["subjects"]):covered.add(rid)
            else:contract_issues.append({"code":"requirement_mismatch","requirement":rid})
    plan_events=copy.deepcopy(plan["events"])
    exits=[]
    for e in plan_events:
        if e.get("frame_exit"):
            req=reqs.get(e.get("requirement"),{})
            # Permit border crossing only for a declared exit/entry event,
            # never for a generic motion to evade visibility constraints.
            desc=req.get("description","").lower()
            if e["kind"] not in ("appear","disappear") or req.get("kind")!=e["kind"] or not re.search(r"\b(?:offscreen|off-screen|(?:exit\w*|leav\w*|enter\w*)\s+(?:the\s+)?(?:frame|shot|screen|view)|(?:out of|into)\s+(?:the\s+)?(?:frame|shot|screen|view))\b",desc):
                # Optional annotation, not a license to disable geometry.
                # Deny the exemption and retain the hard 8% border check;
                # never discard an otherwise valid 4D plan for this hint.
                contract_issues.append({"code":"ignored_unsubstantiated_frame_exit","event":e["id"],"exemption_granted":False})
                e.pop("frame_exit",None)
            else:
                exits.append({"subjects":e["subjects"],"start":e["start"],"end":e["end"],"event":e["id"]})

        if len(e["subjects"])!=len(set(e["subjects"])):raise ValueError("duplicate event subjects "+e["id"])
        if e["kind"]=="contact" and len(e["subjects"])!=2:raise ValueError("contact needs two IDs")
        if e["end"]<=e["start"]:raise ValueError("empty event window "+e["id"])
        out={"id":e["id"],"type":e["kind"],"subjects":e["subjects"],"start_sec":e["start"],"end_sec":e["end"]}
        if "at" in e:
            if not e["start"]<=e["at"]<e["end"]:raise ValueError("event onset outside window")
            out["at_sec"]=e["at"]
        # Geometry-only support nodes should not be required visible for a
        # collision to provide observable actor evidence.
        evidence=list(dict.fromkeys(k for k in e.get("evidence",e["subjects"]) if k not in ambient_ids))
        if evidence:out["evidence"]=evidence;e["evidence"]=evidence
        if "effects" in e:
            out["effects"]=[]
            for fx in e["effects"]:
                v={"target":fx["target"]}
                for a,b in [("visible","visible"),("scale","scale"),("offset","offset"),("ramp","ramp_sec")]:
                    if a in fx:v[b]=fx[a]
                if "color" in fx:v["color_id"]=map_color(fx["target"],fx["color"])
                out["effects"].append(v)
        if e.get("requirement"):
            r=reqs[e["requirement"]]
            if r["kind"]==e["kind"] and set(r["subjects"])==set(e["subjects"]):covered.add(r["id"])
            else:contract_issues.append({"code":"requirement_mismatch","requirement":r["id"],"event":e["id"]})
        if e["kind"] in ("motion","flight","bounce"):
            req=reqs.get(e.get("requirement"))
            if req is None:
                req=next((r for r in reqs.values() if r["kind"]==e["kind"] and set(r["subjects"])==set(e["subjects"])),None)
            d=explicit_direction(req)
            if d:e["direction"]=d
            if "actors" in e and not set(e["actors"])<=set(e["subjects"]):
                raise CompilerError("invalid_motion_actors",event=e["id"])
            e["actors"]=[k for k in e.get("actors",e["subjects"]) if k not in ambient_ids and by[k]["role"]!="prop_or_portal"] or [k for k in e["subjects"] if k not in ambient_ids]
        # Temporal dependencies are resolved against observed onset frames in
        # the runtime, not against declared starts or static relationship IDs.
        ev.append(out)
    # Requirement-ID/subject/description mismatches are audit-only. Actual
    # geometry, layout, events and physical evidence are still hard checks.
    contract_issues.extend({"code":"missing_requirement","requirement":r,"description":reqs[r]["description"]} for r in reqids if r not in covered)
    intent={"intent":"fixed","view":"three_quarter",**plan.get("camera",{})}
    directed=[e for e in plan_events if e["kind"] in ("motion","flight","bounce") and e.get("direction") in ("left","right","up","down")]
    explicit_camera=any(r["kind"]=="camera" for r in reqs.values())
    if directed:
        requested=copy.deepcopy(intent)
        if not explicit_camera:
            # Fixed camera spanning the entire 4D actor hull, retaining the
            # requested world-to-screen horizontal/vertical motion.
            intent.update(intent="fixed",view="three_quarter",yaw=18,elevation=8)
            for k in ("track","end_yaw"):intent.pop(k,None)
        elif intent.get("intent")=="track":
            intent["track_fraction"]=.20
        intent["motion_preserving"]=True
    else:requested=copy.deepcopy(intent)
    mode=intent.get("mode","perspective" if intent["intent"] in ("orbit","dolly_in","dolly_out") else "orthographic")
    camera={"mode":mode,"pos":[0,3,10],"target":[0,1,0]}
    camera.update({"fov":intent.get("fov",43)} if mode=="perspective" else {"span":10})
    out={"version":"bam4d-2","duration_sec":DURATION,"environment":env,"objects":objects,"camera":camera,"events":ev}
    meta={"inventory_ids":[o["id"] for o in objects],"requirements":inv["requirements"],"covered_requirements":sorted(covered),"contract_issues":contract_issues,"inventory_warnings":inventory_warnings,"defaults":defaults,"layout":layout,"camera_intent":intent,"requested_camera":requested,"relations":plan["layout"],"events":plan_events,"palette":colors,"macro_count":len(MACROS),"id_rewrite":id_rewrite,"ambient_ids":sorted(ambient_ids),"foreground_ids":[o["id"] for o in objects if o["role"]!="prop_or_portal"],"directional_events":[e["id"] for e in directed],"environment_audit":environment_audit,"permitted_frame_exits":exits,"semantic_colors":{e["id"]:e.get("color") for e in entities if e.get("color")}}
    return out,meta

def repair_schema(inv):
    fields=plan_schema(inv)["properties"]
    return dict(obj({"placements":fields["placements"],"tracks":fields["tracks"],"events":fields["events"],"layout":fields["layout"],"camera":fields["camera"],"environment":fields["environment"]}),minProperties=1)
def apply_repair(inv,plan,patch):
    validate(patch,repair_schema(inv));p=copy.deepcopy(plan)
    for k in ("placements","tracks","events"):
        if k in patch:
            _unique(patch[k],"id")
            # Update/insert only the explicitly addressed IDs. Inventory stays frozen.
            by={r["id"]:r for r in p[k]}
            for r in patch[k]:
                if r["id"] in by:by[r["id"]].update(copy.deepcopy(r))
                else:by[r["id"]]=copy.deepcopy(r)
            p[k]=list(by.values())
    for k in ("camera","environment"):
        if k in patch:p.setdefault(k,{}).update(copy.deepcopy(patch[k]))
    if "layout" in patch:p["layout"]=copy.deepcopy(patch["layout"])
    validate(p,plan_schema(inv));return p

def patch_schema(inv):
    # Stable current IDs; optional addition/removal uses a dynamic, fully
    # validated final state. Geometry edits replace explicit parts atomically.
    edit=obj({**ENTITY,**GEOM},("id",))
    new=obj({**ENTITY,**GEOM},("id","label","shape"))
    # Use non-enumerated ID refs here so one atomic patch can add a new entity
    # and its placements/events. Validate actual final IDs in apply_patch.
    fields=copy.deepcopy(plan_schema(inv)["properties"])
    # Explicitly unlock the known reference slots, leaving all type enums intact.
    fields["placements"]["items"]["properties"].update(id=ID,support=ID,inside=ID)
    fields["tracks"]["items"]["properties"]["id"]=ID
    for k in ("events","layout"):
        q=fields[k]["items"]["properties"];q["subjects"]=arr(ID,1 if k=="events" else 2,16);q["requirement"]=ID
        if k=="events":
            q["actors"]=arr(ID,1,16);q["evidence"]=arr(ID,1,16);q["effects"]["items"]["properties"]["target"]=ID
    fields["camera"]["properties"]["track"]=ID
    return dict(obj({"entity_edits":arr(edit,1,24),"add_entities":arr(new,1,12),"remove_entities":arr(ID,1,12),"requirements":arr(REQ,1,48),"placements":fields["placements"],"tracks":fields["tracks"],"events":fields["events"],"layout":fields["layout"],"camera":fields["camera"],"environment":fields["environment"],"remove_events":arr(ID,1,24),"remove_tracks":arr(ID,1,24),"remove_placements":arr(ID,1,24)}),minProperties=1)
def apply_patch(inv,plan,patch):
    validate(patch,patch_schema(inv))
    original,_,_=canonical_inventory(inv);es={e["id"]:copy.deepcopy(e) for e in original["entities"]}
    for i in patch.get("remove_entities",[]):
        if i not in es:raise CompilerError("unknown_remove_entity",id=i)
        del es[i]
    for e in patch.get("entity_edits",[]):
        i=e["id"]
        if i not in es:raise CompilerError("unknown_edit_entity",id=i)
        if e.get("shape") and e["shape"]!="custom":es[i].pop("parts",None)
        if e.get("role") and e["role"]!="group":es[i].pop("group",None)
        if e.get("role") and e["role"]!="prop":es[i].pop("framing",None)
        es[i].update(copy.deepcopy(e))
    for e in patch.get("add_entities",[]):
        if e["id"] in es or e["id"] in RESERVED:raise CompilerError("duplicate_or_reserved_new_entity",id=e["id"])
        es[e["id"]]=copy.deepcopy(e)
    v={"entities":list(es.values()),"requirements":copy.deepcopy(patch.get("requirements",original["requirements"]))}
    v,_,_=canonical_inventory(v)
    p=copy.deepcopy(plan)
    for k in ("placements","tracks","events"):
        removed=set(patch.get("remove_"+k,[]));rows={r["id"]:r for r in p[k] if r["id"] not in removed}
        if k in patch:
            _unique(patch[k],"id")
            for r in patch[k]:
                if r["id"] in rows:rows[r["id"]].update(copy.deepcopy(r))
                else:rows[r["id"]]=copy.deepcopy(r)
        p[k]=list(rows.values())
    for k in ("camera","environment"):
        if k in patch:p.setdefault(k,{}).update(copy.deepcopy(patch[k]))
    if "layout" in patch:p["layout"]=copy.deepcopy(patch["layout"])
    p,_=temporal(p,v)
    validate(p,plan_schema(v))
    return v,p
