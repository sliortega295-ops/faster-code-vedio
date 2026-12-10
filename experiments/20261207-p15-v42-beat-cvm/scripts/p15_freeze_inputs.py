"""Read-only Dev20 historical evidence admission; no held-out prompt access."""
from common import *
from mosaic import mosaic
from collections import Counter
P14=D/"experiments/20261207-p14-v4-harness-beat-cvm"
P13=D/"experiments/20261207-p13-insight3-medium-scale"
def main():
    p=X/"configs/p15_manifest.json";m=read(p)
    h=read(P14/"configs/p14_manifest.json");s=read(P14/"reports/p14_summary.json");r=read(P13/"reports/p13_summary.json")
    assert s["status"]==r["status"]=="PASS" and read(P14/"reports/stage_done.json")["scientific_complete"]
    assert s["version"]=="v4.1-norm" and r["k8_parity"]["status"]=="PASS"
    old={c["id"]:c for c in h["cases"]};dev=set(old);assert len(dev)==20
    assert set(c["id"] for c in m["cases"])==dev
    rows={q["task"]:q for q in s["rows"]};routes={q["task"]:q for q in r["routing_rows"] if q["task"] in dev}
    draft={q["task"]:q for q in r["draft_pairs"] if q["task"] in dev}
    ledger={}
    def add(path,expected=None):
        path=Path(path);assert path.is_file(),str(path)
        k=str(path);z=ledger.get(k)
        if z:
            assert expected is None or z["sha256"]==expected,(k,expected,z);return z
        dig=sha(path);assert expected is None or dig==expected,(k,expected,dig)
        z=dict(sha256=dig,bytes=path.stat().st_size);ledger[k]=z;return z
    # The previous P14 read-only ledger was verified at its seal. Verify it
    # again without visiting any new dataset prompt or changing prior files.
    for q,z in read(P14/"configs/read_only_sha256.json").items():add(q,z["sha256"])
    for f in (P14/"configs/p14_manifest.json",P14/"reports/p14_summary.json",P14/"reports/stage_done.json",P14/"reports/cleanup.json",P14/"reports/posthoc_generic_cpu/receipt.json",P14/"configs/p14_execution_sources.sha256",P13/"reports/p13_summary.json",P13/"reports/k8_parity.json",P13/"reports/stage_done.json",P13/"scripts/mosaic.py",P13/"configs/p13_manifest.json"):add(f)
    assert sha(X/"scripts/mosaic.py")==sha(P13/"scripts/mosaic.py")
    # All compiler/runtime source provenance is included, separately from
    # model checkpoint metadata and evaluation weights.
    for q in (P14/"configs/versions/v4.1-norm").iterdir():
        if q.is_file():add(q)
    for q in (P14/"scripts/posthoc_generic").iterdir():
        if q.is_file() and q.suffix in (".py",".js"):add(q)
    coding=read(X/"configs/coding_inputs.json");assert len(coding)==20 and {x["id"] for x in coding}==dev
    assert all(set(x)=={"id","prompt","prompt_path","prompt_sha256"} for x in coding)
    routes_out=[];derived=[];reuse=[];proof=None
    for c in m["cases"]:
        id=c["id"];b=old[id];q=routes[id];hist=rows[id]
        assert c["prompt"]==b["prompt"] and c["prompt_sha256"]==b["prompt_sha256"] and c["history_methods"]==hist["methods"]
        assert c["route"]["decision"]==q["router"]["R4_fjk8j2_gate"] and c["route"]["gate"]==q["gates"]["fj_k8_j2"]
        pth=Path(c["prompt_path"]);add(pth,c["prompt_sha256"]);assert pth.read_text()==c["prompt"]
        add(c["style_ref"]["path"],c["style_ref"]["sha256"]);add(c["entry_path"])
        # All reused paired evidence is re-hashed, not score-selected.
        for k,z in c["history_methods"].items():
            if not z:continue
            for fld in ("video","proxy","fitted_ir"):
                v=z.get(fld)
                if v:add(v["path"],v["sha256"])
            if z.get("coding_receipt"):add(z["coding_receipt"])
        v=c["history_methods"]["v4"];p14j=next(y for y in read(P14/"configs/render_jobs.json") if y["pilot"]==id)
        add(p14j["receipt"]);jid=p14j["id"]
        for fld in ("evaluation","style_eval",*(("objective","objective_calibrated") if c["difficulty"]=="Medium" else ())):
            add(P14/"reports"/fld/(jid+".json"))
        rt=c["route"];gate=rt["gate"];dec=rt["decision"];prev=rt["preview"]["video"];pure=rt["pure20_video"]
        assert gate["status"]=="PASS" and bool(gate["pass"])==bool(dec["fail_closed_pass"])
        assert gate["video_sha256"]==prev["sha256"] and pure["sha256"]==c["history_methods"]["pure"]["video"]["sha256"]
        add(gate["receipt"]);add(prev["path"],prev["sha256"]);add(pure["path"],pure["sha256"])
        rr=read(gate["receipt"]);assert rr["status"]=="PASS" and rr["video_sha256"]==prev["sha256"]
        # P13 baked PNGs exist for exactly 16 earlier downstream pairs. Three
        # escalated PhyGen cases need deterministic CPU-only derivatives of
        # the already sealed Fork previews, not newly sampled videos.
        passed=bool(dec["fail_closed_pass"])
        if c["draft_ref"]:
            v=c["draft_ref"];add(v["path"],v["sha256"]);assert v["source_video_sha256"]==prev["sha256"]
            if proof is None:
                check=mosaic(prev,X/"artifacts/draft_mosaic_qa/reference.png")
                assert check["sha256"]==v["sha256"],(check,v)
                proof={"status":"PASS","task":id,"byte_equal":True,"sha256":v["sha256"],"generator_sha256":sha(X/"scripts/mosaic.py")}
            c["draft_ref_origin"]="P13_SEALED_PNG";c["draft_mosaic_cpu_s"]=draft[id]["draft_mosaic_cpu_s"]
            if not passed:reuse.append(id)
        elif not passed:
            t=time.perf_counter();v=mosaic(prev,X/"artifacts/draft_mosaic"/id/"reference.png");c["draft_mosaic_cpu_s"]=time.perf_counter()-t
            c["draft_ref"]=v;c["draft_ref_origin"]="P15_CPU_DERIVATIVE_OF_SEALED_P13_FORK_PREVIEW";derived.append(id)
        else:c["draft_ref_origin"]="NOT_NEEDED_PASS"
        assert passed or c["draft_ref"]
        nfe=22 if passed else 30
        assert dec["total_nfe_if_every_referral_gets_20step_ref"]==nfe
        routes_out.append({"task":id,"route":"PASS_REUSE_PURE" if passed else "FAIL_CODE","fixed_decision":passed,"first_round_nfe":dec["first_round_nfe"],"total_dit_nfe":nfe,"p13_first_round_core_s":dec["first_round_resident_core_seconds"],"p13_gate_wall_s":dec["gate_wall_seconds"],"p13_first_plus_gate_s":dec["first_round_plus_gate_seconds"],"p13_parity_basis":"P13 calibration case latent+raw-RGB equality; PASS uses existing frozen Pure20 equivalent, not new per-task resumed execution","gate_receipt":gate["receipt"],"gate_video_sha256":prev["sha256"],"pure20_sha256":pure["sha256"],"draft_origin":c["draft_ref_origin"],"draft_sha256":c["draft_ref"]["sha256"] if c["draft_ref"] else None})
    for z in m["model_stats"]:
        f=Path(z["path"]);assert f.is_file() and f.stat().st_size==z["size"] and f.stat().st_mtime_ns==z["mtime_ns"],str(f)
    assert proof and len(routes_out)==20 and len(reuse)==14 and len(derived)==3 and sum(x["fixed_decision"] for x in routes_out)==3
    m.update(status="INPUT_FROZEN",at=now(),frozen_hash_count=len(ledger),route_contract_count={"pass":3,"fail":17,"sealed_draft_reused":len(reuse),"new_cpu_draft_derivatives":len(derived)})
    write(p,m);write(X/"configs/read_only_sha256.json",ledger);write(X/"configs/route_contract.json",routes_out)
    write(X/"reports/input_admission.json",{"status":"PASS","at":now(),"historical_files_verified":len(ledger),"dev20_only":True,"manifest_sha256":sha(p),"coding_input_sha256":sha(X/"configs/coding_inputs.json"),"routes":Counter(x["route"] for x in routes_out),"sealed_drafts_reused":reuse,"new_cpu_only_draft_refs":derived,"mosaic_equivalence_proof":proof,"no_new_gpu_work":True,"pass_equivalence_limitation":"P13 parity proof on a calibration case; P15 uses sealed Pure20 outputs with P13 R4 NFE/time accounting, not a claim of per-task resumed measurements"})
    print("P15 INPUT ADMISSION",len(ledger),"hashes,",len(reuse),"sealed style refs,",len(derived),"CPU derivatives; 3 PASS / 17 FAIL",flush=True)
if __name__=="__main__":main()
