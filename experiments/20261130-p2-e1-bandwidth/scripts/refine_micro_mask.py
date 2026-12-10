from common import *
import math,shutil
def protect_composite_groups(data):
    """Keep moving assemblies made entirely of tiny pieces if their collective extent is primary.
    Uses only runtime hierarchy, transforms, geometry/salience; no case names or manual tags."""
    visible=[r for r in data["objects"] if r["is_mesh"] and r["visible_frames"]>0 and not r["shadow_decal"]]
    threshold=data["world_diag_threshold"];hidden=set(data["hide_paths"])
    def micro(r):
        return (r["world_diag_max"]<threshold and r["projected_px_max"]<48) or (r["instance_count"]>=64 and r["instance_geom_diag_max"]<threshold and not r["world_dynamic"] and not r["instance_dynamic"])
    groups=[];restored=set()
    for r in data["objects"]:
        if r["is_mesh"] or not (r["local_dynamic"] or r["visibility_dynamic"]):continue
        desc=[z for z in visible if z["path"].startswith(r["path"]+".")]
        if len(desc)<2 or not all(micro(z) for z in desc):continue
        centers=[z["first_world"][12:15] for z in desc]
        span=math.sqrt(sum((max(c[i] for c in centers)-min(c[i] for c in centers))**2 for i in range(3)))+max(z["world_diag_max"] for z in desc)
        if span>=threshold:
            new={z["path"] for z in desc}&hidden
            if new:
                restored|=new;groups.append({"group":r["path"],"mesh_count":len(desc),"recovered_mesh_count":len(new),"estimated_collective_extent":span})
    data["hide_paths"]=sorted(hidden-restored)
    data["protected_paths"]=sorted(set(data["protected_paths"])|restored)
    data["hide_reasons"]={k:v for k,v in data["hide_reasons"].items() if k not in restored}
    data["composite_group_protection"]={"recovered_paths":sorted(restored),"groups":groups,"policy":"protect all visible mesh descendants of a local-motion/visibility-changing group if all descendants individually qualify as micro but collective center span plus max mesh extent is >= scene-diagonal threshold"}
    data["policy"]="2.5% world scene diagonal + max projected footprint<48px, except independent motion/color/visibility, largest primary mesh per moving group and collectively primary moving assemblies made from many micro meshes; static dense instanced microdetail per-instance size"
    return data
if __name__=="__main__":
    # This QA refinement must occur before any affected model job is submitted.
    import p2_jobs
    jobs=p2_jobs.specs();diag=X/"artifacts/render_qa/pre_refinement"
    amended=[]
    for f in sorted((X/"artifacts/proxies/A").glob("*/inventory.json")):
        data=read(f);old=set(data["hide_paths"])
        if "composite_group_protection" in data:raise RuntimeError("Already amended")
        new=protect_composite_groups(data);case=data["case"];base=f.parent
        changed=old!=set(new["hide_paths"])
        nonmesh=read(base/"L0/render.json")["stats"]["after"]["nonmesh_renderables"]["max"]>0
        invalid_levels=[2,3] if changed else [2] if nonmesh else []
        if invalid_levels:
            affected=[j for j in jobs if j["case"]==case and j["level"] in [f"L{i}" for i in invalid_levels]]
            assert all(p2_jobs.current(j)["status"]=="NOT_RUN" for j in affected),("Do not amend after affected generation",case,affected)
        out=diag/case;out.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,out/"inventory_v1.json")
        write(f,new)
        for level in invalid_levels:shutil.move(str(base/f"L{level}"),str(out/f"L{level}"))
        amended.append({"case":case,"before_hide_count":len(old),"after_hide_count":len(new["hide_paths"]),"groups":new["composite_group_protection"]["groups"],"rerender_levels":invalid_levels})
    path=X/"scripts/render_case.py";s=path.read_text();s=s.replace("from common import *","from common import *\nfrom refine_micro_mask import protect_composite_groups",1)
    s=s.replace("    write(path,data)\n    print(case,", "    data=protect_composite_groups(data);hide=data['hide_paths'];protected=data['protected_paths']\n    write(path,data)\n    print(case,",1)
    path.write_text(s)
    path=X/"scripts/render_runtime.js";s=path.read_text();oldstr="}else if(this.level>=2&&(o.isLine||o.isPoints||o.isSprite))"
    assert oldstr in s;path.write_text(s.replace(oldstr,"}else if(this.level===3&&(o.isLine||o.isPoints||o.isSprite))"))
    proto=X/"configs/protocol.json";p=read(proto)
    p["render"]["l2"]+="; protect collectively primary moving assemblies made of individually micro meshes, and retain nonmesh lines/sprites/points at L2"
    p["render"]["amendments"]=[{"at":now(),"reason":"Source-only visual QA found that a tiled moving primary surface could vanish under a per-mesh threshold. General hierarchy/collective extent correction applied to every case before affected L2/L3 generation, without candidate or evaluation feedback. Only physical-grounding mask changed; preserve event-carrying lines at L2.","cases":amended,"archived":str(diag)}]
    write(proto,p);write(X/"reports/render_refinement.json",p["render"]["amendments"][0]);print(amended,flush=True)
