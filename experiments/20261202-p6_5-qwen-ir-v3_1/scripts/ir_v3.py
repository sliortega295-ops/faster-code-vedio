"""BAM-4D v3: compact two-stage intent, generic procedural geometry, deterministic lowering.
No dataset IDs, asset lookup, prompt-specific rules or model-generated executable code.
All arithmetic is independent of benchmark labels. v2 remains the frozen execution backend.
"""
import copy, math, re
from collections import defaultdict


DURATION=124/24
MAX_T=5.168
FPS=24
W,H=960,544
PALETTE=dict(red=0xe52b39,orange=0xf47e24,yellow=0xffd53d,lime=0x9acb32,green=0x27b34d,teal=0x139c97,cyan=0x16cfe5,blue=0x3263df,navy=0x223d7e,purple=0x8048c9,pink=0xf04fa9,white=0xf1f3f3,black=0x272a34,gray=0x828991,brown=0x975735,tan=0xd5b481,silver=0xb4c2d0,cream=0xffe8ba)
PRIMITIVES=("box","sphere","cylinder","capsule","cone","plane")
MACROS=PRIMITIVES+("biped","quadruped","winged","wheeled","container","lever","droplet","ring","stack")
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
COLOR=en(PALETTE)
PART=obj({"shape":en(PRIMITIVES),"size":PV,"pos":V,"rotation":V,"color":COLOR},("shape","size"))
GEOM={"shape":en(SHAPES),"size":PV,"parts":{**arr(PART,1,36),"description":"Only specify parts when shape is custom. Omit parts for all built-in primitives and macros."}}
ENTITY={"id":ID,"label":TXT,"role":en(ROLES),"group":ID,"color":COLOR}
def inventory_schema():
    template=obj({"id":ID,**GEOM},("id","shape"))
    entity=obj({**ENTITY,**GEOM},("id","label","shape"))
    member=obj({**ENTITY,**GEOM},("id","label"))
    instance=obj({"template":{**ID,"description":"A declared template id or a built-in macro name. Alternatively supply inline shape/size."},**GEOM,"members":arr(member,1,32)},("members",))
    req=obj({"id":ID,"kind":en(EVENTS+RELATIONS),"subjects":arr(ID,1,16),"description":{"type":"string","minLength":1,"maxLength":180}},("id","kind","subjects","description"))
    return obj({"templates":arr(template,0,20),"entities":arr(entity,0,48),"instances":arr(instance,0,20),"requirements":arr(req,1,48)},("entities","requirements"))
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
def expand(inv,*,warnings=None):
    """Expand instances without mutating the model output. Geometry fallback is
    deterministic; it never interprets a benchmark label as a special asset."""
    validate(inv,inventory_schema())
    audit=[] if warnings is None else warnings
    templates={x["id"]:x for x in inv.get("templates",[])}
    _unique(inv.get("templates",[]),"id")
    entities=copy.deepcopy(inv["entities"])
    for batch in inv.get("instances",[]):
        ref=batch.get("template")
        if ref in templates:
            geom={k:v for k,v in templates[ref].items() if k!="id"}
        elif ref in MACROS:
            geom={"shape":ref}
        else:
            # An explicit inline geometry wins; otherwise the generic box is
            # a transparent, bounded fallback instead of an invented asset.
            geom={"shape":"box"}
            if ref is not None:
                audit.append({"code":"unknown_template_fallback","template":ref,"members":[m["id"] for m in batch["members"]],"default_shape":"box","inline_overrides":True})
            elif "shape" not in batch and not all("shape" in m for m in batch["members"]):
                raise ValueError("instance needs template or inline shape")
        geom.update({k:v for k,v in batch.items() if k in GEOM})
        entities.extend(copy.deepcopy({**geom,**m}) for m in batch["members"])
    if not 1<=len(entities)<=48:raise ValueError("expanded entity count outside 1..48")
    ids=_unique(entities,"id");reqids=_unique(inv["requirements"],"id")
    for e in entities:
        if e["shape"]=="custom" and not e.get("parts"):raise ValueError("custom missing parts: "+e["id"])
        if e["shape"]!="custom" and "parts" in e:
            audit.append({"code":"redundant_parts_ignored","id":e["id"],"shape":e["shape"],"part_count":len(e["parts"])})
            e.pop("parts")
        e.setdefault("size",[1.,1.,1.]);e.setdefault("role","hero")
        if e["role"]=="group":e.setdefault("group",e["id"])
        elif "group" in e:raise ValueError("group only for group role: "+e["id"])
    if not any(x["role"]!="prop" for x in entities):raise ValueError("no key entities")
    for r in inv["requirements"]:
        if not set(r["subjects"])<=ids or len(set(r["subjects"]))!=len(r["subjects"]):raise ValueError("requirement has invalid/duplicate subjects: "+r["id"])
        if r["kind"] in RELATIONS+("contact",) and len(r["subjects"])<2:raise ValueError("pair/group requirement needs >=2 subjects: "+r["id"])
    return entities,sorted(reqids)
def plan_schema(inv):
    es,rs=expand(inv);ids=sorted(x["id"] for x in es);ref=en(ids);req=en(rs)
    place=obj({"id":ref,"pos":V,"rotation":V,"support":en(["ground","free",*ids]),"inside":ref,"visible":BOOL,"windows":arr(arr(TIME,2,2),1,16)},("id",))
    key=obj({"t":TIME,"pos":V,"rotation":V,"scale":PV,"color":COLOR,"visible":BOOL,"ease":en(["linear","smooth","step"])},("t",))
    track=obj({"id":ref,"keys":arr(key,1,24),"motion":en(["keys","projectile","bounce"]),"start":TIME,"end":TIME,"velocity":V,"gravity":{"type":"number","minimum":0,"maximum":100},"restitution":{"type":"number","minimum":0,"maximum":1}},("id",))
    layout=obj({"relation":en(RELATIONS),"subjects":arr(ref,2,16),"gap":{"type":"number","minimum":0,"maximum":10},"requirement":req,"start":TIME,"end":TIME},("relation","subjects"))
    effect=obj({"target":ref,"visible":BOOL,"color":COLOR,"scale":PV,"offset":V,"ramp":TIME},("target",))
    event=obj({"id":ID,"kind":en(EVENTS),"subjects":arr(ref,1,16),"requirement":req,"start":TIME,"end":TIME,"at":TIME,"evidence":arr(ref,1,16),"effects":arr(effect,0,16),"signal":en(SIGNALS),"direction":en(DIRECTIONS),"after":ID},("id","kind","subjects","start","end"))
    camera=obj({"intent":en(["fixed","track","pan","orbit","dolly_in","dolly_out"]),"view":en(["front","back","left","right","three_quarter","top"]),"mode":en(["orthographic","perspective"]),"yaw":{"type":"number","minimum":-180,"maximum":180},"elevation":{"type":"number","minimum":-10,"maximum":85},"end_yaw":{"type":"number","minimum":-180,"maximum":180},"track":ref,"fov":{"type":"number","minimum":25,"maximum":70}})
    env=obj({"ground":BOOL,"ground_color":COLOR,"background":COLOR})
    return obj({"placements":arr(place,0,48),"tracks":arr(track,0,48),"layout":arr(layout,0,64),"events":arr(event,1,48),"camera":camera,"environment":env},("placements","tracks","layout","events"))
def vec(x):return [float(y) for y in x]
def mul(a,b):return [float(a[i])*float(b[i]) for i in range(3)]
def part(shape,size,pos=(0,0,0),rot=None):
    d={"type":shape,"size":list(size),"pos":list(pos)}
    if rot is not None:d["rot"]=list(rot)
    return d

def macro_parts(shape):
    """15 generic primitives/macros. The non-primitives use normalized bounding envelopes.
    Coordinates are (width, height, depth). No specific car/airplane/animal asset.
    """
    p=part
    if shape in PRIMITIVES:return [p(shape,[1,1,1])]
    if shape=="biped":
        return [p("sphere",[.27,.19,.32],[0,.4,0]),p("capsule",[.39,.39,.38],[0,.09,0]),
                *[p("capsule",[.13,.37,.14],[s*.285,.075,0],[0,0,s*16]) for s in (-1,1)],
                *[p("capsule",[.15,.37,.17],[s*.12,-.30,0]) for s in (-1,1)],
                *[p("box",[.16,.075,.26],[s*.12,-.462,.06]) for s in (-1,1)]]
    if shape=="quadruped":
        return [p("sphere",[.56,.37,.66],[0,.07,-.05]),p("sphere",[.31,.28,.25],[0,.18,.35]),
                *[p("capsule",[.12,.38,.14],[s*.19,-.30,z]) for s in (-1,1) for z in (-.26,.2)],
                p("capsule",[.12,.13,.33],[0,.14,-.41],[15,0,0])]
    if shape=="winged":
        return [p("sphere",[.27,.38,1.0]),p("sphere",[.18,.25,.19],[0,.15,.25]),
                *[p("box",[.43,.07,.28],[s*.285,0,-.02],[0,s*18,0]) for s in (-1,1)],
                *[p("box",[.22,.06,.18],[s*.16,.035,-.40],[0,s*12,0]) for s in (-1,1)],
                p("box",[.06,.32,.17],[0,.20,-.39]),
                *[p("capsule",[.11,.16,.23],[s*.25,-.10,-.02],[90,0,0]) for s in (-1,1)]]
    if shape=="wheeled":
        return [p("box",[.86,.45,.88],[0,.06,0]),p("box",[.60,.25,.45],[0,.36,0]),
                *[p("cylinder",[.15,.32,.32],[s*.43,-.30,z],[0,0,90]) for s in (-1,1) for z in (-.30,.30)]]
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
    raise ValueError("invalid macro "+shape)

def geometry(e):
    if e["shape"] in PRIMITIVES:return {"type":e["shape"],"size":vec(e["size"])}
    if e["shape"]=="custom":
        parts=[]
        for q in e["parts"]:
            r=part(q["shape"],q["size"],q.get("pos",[0,0,0]),q.get("rotation"))
            if q.get("color"):r["color_id"]=q["color"]
            parts.append(r)
    else:
        parts=macro_parts(e["shape"])
        # Each macro is parameterized by the scene's envelope size.
        for q in parts:
            q["size"]=mul(q["size"],e["size"]);q["pos"]=mul(q["pos"],e["size"])
    return {"type":"composite","parts":parts}

def rgb(c):
    x=PALETTE[c];return [(x>>16)&255,(x>>8)&255,x&255]
def contrast(a,b):
    x,y=rgb(a),rgb(b);return math.sqrt(sum((u-v)**2 for u,v in zip(x,y)))
def palette(entities,env):
    forbidden=[env["background"]]+([env["ground_color"]] if env["ground"] else [])
    chosen={};used=[];groups={}
    for e in sorted(entities,key=lambda q:(q["role"]=="prop",q["id"])):
        pref=e.get("color");group=e.get("group")
        if group and group in groups and not pref:
            chosen[e["id"]]=groups[group];continue
        allowed=[c for c in PALETTE if all(c!=b and contrast(c,b)>=65 for b in forbidden)]
        if not allowed:raise ValueError("no contrasted colors")
        def score(c):
            minbg=min(contrast(c,b) for b in forbidden)
            neighbor=min((contrast(c,u) for u in used),default=240)
            return min(neighbor,135)*2+min(minbg,180)+ (90 if c==pref and neighbor>=65 else 0)
        c=max(allowed,key=lambda c:(score(c),-list(PALETTE).index(c)))
        chosen[e["id"]]=c
        if e["role"]!="prop":used.append(c)
        if group:groups.setdefault(group,c)
    return chosen
def event_color(preferred,initial,env):
    blocked=[env["background"]]+([env["ground_color"]] if env["ground"] else [])
    pool=[c for c in PALETTE if c!=initial and all(c!=b and contrast(c,b)>=65 for b in blocked)]
    if preferred in pool and contrast(preferred,initial)>=65:return preferred
    return max(pool,key=lambda c:min(contrast(c,initial),min(contrast(c,b) for b in blocked)))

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

def lower(inv,plan):
    inventory_warnings=[]
    entities,reqids=expand(inv,warnings=inventory_warnings);validate(plan,plan_schema(inv))
    _unique(plan["placements"],"id");_unique(plan["tracks"],"id");eids=_unique(plan["events"],"id")
    reqs={q["id"]:q for q in inv["requirements"]}
    placements={q["id"]:q for q in plan["placements"]};tracks={q["id"]:q for q in plan["tracks"]}
    env={"ground":True,"background":"gray","ground_color":"tan",**plan.get("environment",{})}
    env["ground_y"]=0
    colors=palette(entities,env);objects=[];defaults=[];cursor=0.
    original_color={e["id"]:e.get("color") for e in entities}
    mapped={i:({v:colors[i]} if v else {}) for i,v in original_color.items()}
    def map_color(i,c):
        if c==colors[i] or c==original_color[i]:return colors[i]
        if c not in mapped[i]:mapped[i][c]=event_color(c,colors[i],env)
        return mapped[i][c]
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
        if s is None:s=("ground" if env["ground"] and pos[1]<=sz[1]/2+.14 else "free");defaults.append({"id":i,"field":"support","value":s})
        if s==i:raise ValueError("self support "+i)
        if s=="ground":
            if not env["ground"]:raise ValueError("ground support in no-ground environment")
            o["grounded"]=True; o["pos"][1]=sz[1]/2
        elif s=="free":o["support"]="free"
        else:o["rest_on"]=s
        if x.get("inside"):
            if x["inside"]==i:raise ValueError("self inside")
            o["inside"]=x["inside"]
        if e["shape"]=="droplet":
            o["non_solid"]="liquid";o["collision"]="none";o.pop("grounded",None);o.pop("rest_on",None);o["support"]="free"
        # Parts cannot become indistinguishable from floor/background.
        for p in o.get("parts",[]):
            if p.get("color_id") and any(contrast(p["color_id"],c)<65 for c in [env["background"],env["ground_color"]]):
                p.pop("color_id")
        t=tracks.get(i,{})
        if t.get("keys"):
            o["keyframes"]=sanitize_keys(t["keys"])
            for k in o["keyframes"]:
                if "color_id" in k:k["color_id"]=map_color(i,k["color_id"])
        if t.get("motion") in ("projectile","bounce"):
            start=float(t.get("start",0));end=float(t.get("end",DURATION))
            if end<=start:raise ValueError("invalid ballistic interval "+i)
            o["motion"]={"type":t["motion"],"start_sec":start,"end_sec":end,"velocity":t.get("velocity",[0,0,0]),"gravity":t.get("gravity",9.8),"restitution":t.get("restitution",.65)}
        objects.append(o)
    # Detect support graph cycles before browser initialization.
    by={o["id"]:o for o in objects}
    for o in objects:
        seen={o["id"]};p=o.get("rest_on")
        while p:
            if p in seen:raise ValueError("support cycle")
            seen.add(p);p=by[p].get("rest_on")
    layout=layout_solver(objects,entities,plan["layout"],plan["events"])
    ev=[];contract_issues=[];covered=set()
    for c in plan["layout"]:
        rid=c.get("requirement")
        if rid:
            r=reqs[rid]
            if r["kind"]==c["relation"] and set(r["subjects"])==set(c["subjects"]):covered.add(rid)
            else:contract_issues.append({"code":"requirement_mismatch","requirement":rid})
    for e in plan["events"]:
        if len(e["subjects"])!=len(set(e["subjects"])):raise ValueError("duplicate event subjects "+e["id"])
        if e["kind"]=="contact" and len(e["subjects"])!=2:raise ValueError("contact needs two IDs")
        if e["end"]<=e["start"]:raise ValueError("empty event window "+e["id"])
        out={"id":e["id"],"type":e["kind"],"subjects":e["subjects"],"start_sec":e["start"],"end_sec":e["end"]}
        if "at" in e:
            if not e["start"]<=e["at"]<e["end"]:raise ValueError("event onset outside window")
            out["at_sec"]=e["at"]
        if "evidence" in e:out["evidence"]=list(dict.fromkeys(e["evidence"]))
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
        # Temporal dependencies are resolved against observed onset frames in
        # the runtime, not against declared starts or static relationship IDs.
        ev.append(out)
    # Requirement-ID/subject/description mismatches are audit-only. Actual
    # geometry, layout, events and physical evidence are still hard checks.
    contract_issues.extend({"code":"missing_requirement","requirement":r,"description":reqs[r]["description"]} for r in reqids if r not in covered)
    intent={"intent":"fixed","view":"front",**plan.get("camera",{})}
    mode=intent.get("mode","perspective" if intent["intent"] in ("orbit","dolly_in","dolly_out") else "orthographic")
    camera={"mode":mode,"pos":[0,3,10],"target":[0,1,0]}
    camera.update({"fov":intent.get("fov",43)} if mode=="perspective" else {"span":10})
    out={"version":"bam4d-2","duration_sec":DURATION,"environment":env,"objects":objects,"camera":camera,"events":ev}
    meta={"inventory_ids":[o["id"] for o in objects],"requirements":inv["requirements"],"covered_requirements":sorted(covered),"contract_issues":contract_issues,"inventory_warnings":inventory_warnings,"defaults":defaults,"layout":layout,"camera_intent":intent,"relations":plan["layout"],"events":plan["events"],"palette":colors,"macro_count":len(MACROS)}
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
