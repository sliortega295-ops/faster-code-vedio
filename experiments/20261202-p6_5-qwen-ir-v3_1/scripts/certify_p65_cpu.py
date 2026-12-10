"""Finalize CPU admission only with actual regression and replay receipts."""
from common import *
from freeze_p65 import freeze,OLD
import re
def certify():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    m=freeze()
    pre=read(X/"reports/cpu_precheck.json");tests=read(X/"reports/cpu_runtime_tests.json");replay=read(X/"reports/offline_replay.json")
    assert pre["status"]==tests["status"]==replay["status"]=="PASS"
    assert all(t["match"] for t in tests["tests"])
    unit={}
    for f in ("compiler_unittests.log","protocol_unittests.log","handoff_unittests.log"):
        s=(X/"logs"/f).read_text();n=re.search(r"Ran (\d+) tests?",s);assert n and s.rstrip().endswith("OK"),f
        unit[f]=int(n.group(1))
    prior=read(X/"reports/predecessor_frozen_protocol.json");assert all(sha(OLD/f)==h for f,h in prior["source_hashes"].items())
    assert sha(X/"scripts/bam4d.js")==prior["source_hashes"]["scripts/bam4d.js"]
    assert all(sha(r["prompt_path"])==r["prompt_sha256"] for r in m["rows"])
    stats=replay["statistics"];assert stats["n_candidates"]==96 and stats["predecessor_sources_and_raw_outputs_unchanged"]
    hashes={}
    for d in ("scripts","tests","configs"):
        for p in sorted((X/d).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc":
                hashes[str(p.relative_to(X))]=sha(p)
    hashes["artifacts/vendor/three.module.js"]=sha(X/"artifacts/vendor/three.module.js")
    changed={f:{"v3_0":h,"v3_1":hashes.get(f)} for f,h in prior["source_hashes"].items() if hashes.get(f)!=h}
    r={"status":"PASS","at":now(),"changed_frozen_inputs":changed,"unit_tests":unit,"headless_tests":len(tests["tests"]),"headless_pass":sum(t["match"] for t in tests["tests"]),"offline_replay":stats,"old_sources_unchanged":True,"gpu_visible":"","gpu_model_validation":"NOT_RUN","manifest_sha256":sha(X/"configs/p6_manifest.json"),"source_hashes":hashes,"phase2_no_gpu_until_gate":True,"excluded_gpu_ids":[6]}
    write(X/"reports/frozen_protocol.json",{"status":"PASS","at":now(),"manifest_sha256":r["manifest_sha256"],"source_hashes":hashes,"phase2_no_gpu_until_gate":True})
    write(X/"reports/cpu_ready.json",r)
    print("CPU_READY PASS",unit,"headless",r["headless_pass"],"replay",stats["new_stage1_valid"],stats["new_accepted_on_saved"],"hashes",len(hashes),flush=True)
if __name__=="__main__":certify()
