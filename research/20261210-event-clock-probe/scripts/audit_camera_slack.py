#!/usr/bin/env python3
"""CPU-only camera-scale feasibility on the already-seen P17 scene cohort.

No benchmark labels or generated outcomes are available to the candidate
selector. The audit checks the frozen executable program's geometry/trajectory
and internal assertions, NOT equivalence to every unstated natural-language
intent. Each camera-only variant retains orientation and target trajectory.
No renderer quality claims follow from these source results.
"""
import argparse, copy, hashlib, json, os, pathlib, tempfile, sys, time
os.environ["CUDA_VISIBLE_DEVICES"]=""
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
ROOT=pathlib.Path(__file__).resolve().parents[1]
REPO=ROOT.parent.parent
P17=REPO/"experiments"/"20261208-p17-insight1-e4-medium-scale/reports/p17_summary.json"
FACTORS=(1.,.95,.85,1.15)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def read(p):return json.loads(p.read_text())
def camera_scaled(ir,factor):
    d=copy.deepcopy(ir)
    c=d["camera"]
    entries=[c]+c.get("keyframes",[])
    if c["mode"]=="orthographic":
        for e in entries:
            if "span" in e:e["span"]*=factor
    elif c["mode"]=="perspective":
        for e in entries:
            if "pos" in e and "target" in e:
                e["pos"]=[y+factor*(x-y) for x,y in zip(e["pos"],e["target"])]
    else:raise ValueError("unknown camera mode")
    assert {k:v for k,v in d.items() if k!="camera"}=={k:v for k,v in ir.items() if k!="camera"}
    return d

def error_keys(x):
    return sorted({str(e.get("code")) for e in x.get("errors",[])})

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--repo",type=pathlib.Path,default=REPO)
    ap.add_argument("--out",type=pathlib.Path,default=ROOT/"reports/camera_slack_audit.json")
    a=ap.parse_args()
    repo=a.repo.resolve()
    sys.path.insert(0,str(repo/"scripts"))
    import cpu_demo as demo
    # Restrict to 12 frozen P17 scenes; these have no explicit camera framing
    # in the original prompt. Speaker directions are checked via frozen meta.
    p17=read(P17);assert p17["status"]=="PASS"
    lookup={s["task"]:s for s in read(repo/"examples/frozen_scenes.json")["scenes"]}
    cohort=[s["task"] for s in p17["rows"]]
    assert len(cohort)==12 and len(set(cohort))==12
    results=[]
    with tempfile.TemporaryDirectory(prefix="bam-event-clock-cpu-") as tmp:
        _=demo.setup_workspace(tmp,None)
        import v42_runner as runner
        from ir_v42 import lower
        from playwright.sync_api import sync_playwright
        demo.use_chrome(runner,"google-chrome")
        server=runner.V4Server()
        try:
            with sync_playwright() as pw:
                browser,page,errors=runner.browser(pw,server)
                try:
                    checked_gpu=page.evaluate("""()=>{const c=document.createElement('canvas');const gl=c.getContext('webgl2');const e=gl.getExtension('WEBGL_debug_renderer_info');return gl.getParameter(e.UNMASKED_RENDERER_WEBGL)}""")
                    assert "swiftshader" in checked_gpu.lower(),checked_gpu
                    for task in cohort:
                        s=lookup[task]
                        ir_path=repo/s["final_ir"]["path"];assert sha(ir_path)==s["final_ir"]["sha256"]
                        ir=read(ir_path);inv=read(repo/s["final_inventory"]["path"]);plan=read(repo/s["final_plan"]["path"])
                        _,meta=lower(inv,plan)
                        variants=[]
                        for factor in FACTORS:
                            t0=time.perf_counter()
                            candidate=camera_scaled(ir,factor)
                            # Navigate to a fresh context to avoid repeated WebGL instance leakage.
                            errors.clear()
                            page.reload(wait_until="load",timeout=120000)
                            page.wait_for_function("()=>!!window.BAM4",timeout=120000)
                            record=page.evaluate("""async ({ir,meta})=>{
                                const co=window.BAM.compile(ir);if(!co.ok)return {co};
                                window.BAM4.initEvents();
                                const w=window.BAM.world(),p=window.BAM.projection(),x=window.BAM4.extended(meta,w,p);
                                const trace=window.BAM4.trace().map(z=>z.nodes);
                                return {co,w:{pass:w.pass,errors:w.errors},p:{pass:p.pass,errors:p.errors,spatial:p.spatial,events:p.events},
                                        x:{pass:x.pass,errors:x.errors,border_margins:x.border_margins,measures:x.measures},
                                        trace};
                            }""",{"ir":candidate,"meta":meta})
                            if errors or not record["co"]["ok"]:
                                variants.append(dict(scale=factor,status="FAIL",errors=errors[:10],compile=record.get("co")))
                                continue
                            p,x,w=record["p"],record["x"],record["w"]
                            diam=[o["min_diam_px"] for o in p["spatial"] if o["min_diam_px"] is not None]
                            border=[o["border_margin"] for o in x["border_margins"]]
                            variants.append(dict(scale=factor,status="PASS",ir_sha=canon(candidate),
                                                 original_geometry_sha=canon({k:v for k,v in candidate.items() if k!="camera"}),
                                                 exact_program_state_trace_sha=canon(record["trace"]),
                                                 world_pass=w["pass"],projection_pass=p["pass"],extended_pass=x["pass"],
                                                 failed_codes=sorted(set(error_keys(w)+error_keys(p)+error_keys(x))),
                                                 min_visible_diameter=min(diam) if diam else None,
                                                 min_border_clearance=min(border) if border else None,
                                                 max_occlusion=max(o["max_occlusion"] for o in p["spatial"] if o["max_occlusion"] is not None) if diam else None,
                                                 spatial=p["spatial"],events=p["events"],border_margins=x["border_margins"],
                                                 cpu_seconds=time.perf_counter()-t0))
                        base=variants[0]
                        for v in variants:
                            v["source_admissible"]=False
                            if base["status"]==v["status"]=="PASS":
                                v["exact_world_trace_unchanged"]=v["exact_program_state_trace_sha"]==base["exact_program_state_trace_sha"]
                                v["no_new_internal_error_codes"]=set(v["failed_codes"])<=set(base["failed_codes"])
                                v["source_admissible"]=(v["exact_world_trace_unchanged"] and v["no_new_internal_error_codes"] and
                                    v["min_border_clearance"] is not None and v["min_border_clearance"]>=.08-1e-7 and
                                    v["min_visible_diameter"] is not None and v["min_visible_diameter"]>=32 and
                                    v["max_occlusion"]<=.90 and v["world_pass"] and v["projection_pass"])
                        valid=[v for v in variants if v["source_admissible"]]
                        chosen=max(valid,key=lambda v:(v["min_visible_diameter"],-abs(v["scale"]-1.))) if valid else None
                        results.append(dict(task=task,original_ir_sha256=sha(ir_path),camera_mode=ir["camera"]["mode"],
                                            selected_camera_scale=chosen["scale"] if chosen else None,
                                            variants=variants))
                        print(task,[(v["scale"],v.get("min_visible_diameter"),v.get("min_border_clearance"),v["source_admissible"]) for v in variants],flush=True)
                        a.out.write_text(json.dumps(dict(status="RUNNING",results=results),indent=2)+"\n")
                finally:
                    browser.close()
        finally:
            server.close()
    summ=dict(status="PASS_CPU_SOURCE_FEASIBILITY_ONLY",
              historical_p17_sha256=sha(P17),runtime_sha256=sha(repo/"experiments/20261207-p15-v42-beat-cvm/scripts/bam4d_v42_runtime.js"),
              scenes=len(results),arms=len(FACTORS),complete_variants=sum(v["status"]=="PASS" for r in results for v in r["variants"]),
              any_admissible=sum(r["selected_camera_scale"] is not None for r in results),
              nondefault_admissible_selection=sum(r["selected_camera_scale"] not in (None,1.) for r in results),
              exact_world_state_parity_all=all(v.get("exact_world_trace_unchanged",False) for r in results for v in r["variants"]),
              no_new_models_or_gpu=True,renderer_backend=checked_gpu,
              scope="Already-seen scenes; internal source geometry/pose checks and fixed constraints. Does not prove output quality, natural-language semantic equivalence or deployed method performance.",results=results)
    if summ["complete_variants"]!=len(cohort)*len(FACTORS):
        summ["status"]="PARTIAL_CPU_SOURCE_FEASIBILITY"
    a.out.write_text(json.dumps(summ,indent=2)+"\n")
    print({k:v for k,v in summ.items() if k!="results"},flush=True)
if __name__=="__main__":main()
