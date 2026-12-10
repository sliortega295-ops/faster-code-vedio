"""Prospective general compiler contract checks. CPU-only evidence, never used
by the frozen measured P14 v4.1-norm arm. No benchmark task/answer lookup."""
from ir_v4_norm import lower as frozen_lower, normalize_ids, expand, CompilerError
import copy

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

def lower(inv,plan):
    iv,pl,_=normalize_ids(inv,plan)
    pl,changes=temporal(pl,iv)
    ents,_=expand(iv,warnings=[])
    for e in ents:
        if e["shape"]=="plane":plane_axis(e["size"])
    foreground_bindings(ents,iv,pl)
    ir,meta=frozen_lower(iv,pl)
    nested_candidate(ents,pl,ir)
    meta["prospective_contract_audit"]=changes
    return ir,meta
