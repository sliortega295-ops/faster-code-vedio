"""Hard source freeze AFTER original and uniform-replay proxy QA, BEFORE H3."""
from common import *
import shutil
CORE=("ir_v42.py","bam4d_v42_runtime.js","v42_runner.py","v42_prompts.py","p15_coding.py","p15_reconcile.py","p15_transport.py","p15_qwen_dynamic.py","p15_reconcile_qwen.py","p15_qwen_entry.py","coding_model.py","qwen_api.py","p6_model.py","bam_runner.py","common.py","env.sh","p15_worker_admit.py","p15_phase1_audit.py")
MANIFEST=X/"reports/v42_frozen_manifest.json"
def main():
    if MANIFEST.exists():
        from p15_prepare_phase2 import verify_freeze
        verify_freeze()
        print("Existing V4.2 binary/source freeze verified; not changed.",flush=True)
        return
    assert not (X/"reports/STOP").exists()
    audit=read(X/"reports/phase1_proxy_audit_v42.json")
    assert audit["status"]=="PASS" and audit["version"]=="v4.2-frozen" and len(audit["per_case"])==20
    cpu=read(X/"reports/cpu_preflight_v42.json");assert cpu["status"]=="PASS" and cpu["mandatory_tests"]==9
    for field,p in (("compiler_sha256","ir_v42.py"),("runtime_sha256","bam4d_v42_runtime.js"),("prompt_sha256","v42_prompts.py")):assert cpu[field]==sha(X/"scripts"/p),field
    qa=X/"reports/phase1_manual_qa.md"
    assert qa.is_file() and qa.stat().st_size>600,"manual multi-case visual audit required"
    text=qa.read_text()
    assert all(c["task"] in text for c in audit["per_case"]),"QA must cover each frozen Dev-20 task"
    rec=read(X/"reports/compiler_norm_reconciliation.json");assert rec["status"]=="PASS" and rec["planned"]==20
    src={name:sha(X/"scripts"/name) for name in CORE}
    source_dir=X/"configs/versions/v4.2-final/scripts";source_dir.mkdir(parents=True,exist_ok=True)
    for name,dig in src.items():
        out=source_dir/name
        if not out.exists():shutil.copy2(X/"scripts"/name,out)
        assert sha(out)==dig,name
    selected={}
    def pin(p,h=None):
        if not p:return
        p=Path(p).resolve()
        actual=sha(p);assert h is None or actual==h,(str(p),h,actual)
        selected[str(p)]=actual
    for p in ("artifacts/vendor/three.module.js","configs/coding_inputs.json","configs/read_only_sha256.json","configs/route_contract.json","reports/cpu_preflight_v42.json","reports/source_amendment.json","reports/compiler_norm_reconciliation.json","reports/phase1_cleanup.json","reports/phase1_reconcile_cleanup.json","artifacts/figures/p15_v42_proxy_grid.png"):
        pin(X/p)
    manifest=read(X/"configs/p15_manifest.json")
    delivered=0
    for c in manifest["cases"]:
        p=X/"reports/coding/v4.2-frozen"/(c["id"]+".json")
        z=read(p);assert z["blind"]["status"] in ("PASS","UNEXECUTABLE")
        pin(p)
        if z["status"]=="PASS":
            delivered+=1
            for k in ("proxy","render_prompt","final_ir","preview"):
                q=z[k];pin(q["path"],q["sha256"])
            for k in ("final_inventory","final_plan"):
                pin(z[k])
            for k in ("fitted_ir","preview","rgb_qa"):
                q=z["selected_validation"].get(k)
                if q:pin(q["path"],q["sha256"])
        for k in ("style_ref","draft_ref"):
            q=c.get(k)
            if q:pin(q["path"],q["sha256"])
    z=dict(status="PASS",version="v4.2",coding_receipt_version="v4.2-frozen",at=now(),dev20_only=True,no_holdout_access=True,phase1_delivered=delivered,phase1_planned=20,phase1_audit_sha256=sha(X/"reports/phase1_proxy_audit_v42.json"),manual_visual_qa_sha256=sha(qa),manifest_sha256=sha(X/"configs/p15_manifest.json"),source_sha256=src,selected_sha256=selected,source_archive=str(source_dir),source_amendment=read(X/"reports/source_amendment.json"),independent_blind_review_not_used_for_selection=True,protocol="Hard source/selection freeze before H3; no new draws after phase 1.")
    write(MANIFEST,z)
    print("FROZEN",len(src),"source files",len(selected),"selected artifacts",delivered,"/20 executable",flush=True)
if __name__=="__main__":main()
