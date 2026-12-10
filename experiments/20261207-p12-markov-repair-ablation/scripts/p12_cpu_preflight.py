"""Environment and process-guard tests, no CUDA use."""
from common import *
from p12_orchestrator import conflict_owned
from owned_process import ident,Owned,classify_guard
import sys,importlib.metadata as md
def check():
    versions={}
    for obj,pkgs in (("qwen",["vllm","jsonschema","Pillow","tokenizers"]),("cvm",["playwright","Pillow","tokenizers"])):
        code="import importlib.metadata as m,json; print(json.dumps({x:m.version(x) for x in "+repr(pkgs)+"}))"
        s=subprocess.check_output([str(D/"envs"/obj/"bin/python"),"-c",code],text=True,env={**os.environ,"CUDA_VISIBLE_DEVICES":""})
        versions[obj]=json.loads(s)
    versions["system"]=json.loads(subprocess.check_output(["/usr/bin/python3","-c","import matplotlib,PIL,numpy,json; print(json.dumps(dict(matplotlib=matplotlib.__version__,Pillow=PIL.__version__,numpy=numpy.__version__)))"],text=True))
    assert versions["qwen"]["vllm"]=="0.24.0"
    # Process-identity/pid race, never issue signals to a foreign process.
    p=subprocess.Popen(["sleep","20"],start_new_session=True)
    o=Owned(p);uuid="GPU-MOCK";g={"index":3,"uuid":uuid,"used_mib":12,"util_pct":0}
    def snap(apps):return {"gpus":[g],"compute_apps":[{"uuid":uuid,"pid":i,"used_mib":1} for i in apps],"unreadable_cards":[]}
    try:
        assert conflict_owned(snap([p.pid]),3,o,uuid) is None
        foreign=conflict_owned(snap([os.getpid()]),3,o,uuid)
        assert foreign["foreign_apps"][0]["pid"]==os.getpid() and classify_guard(foreign)[0]=="YIELD_FOREIGN"
        assert classify_guard(conflict_owned(snap([]),3,o,uuid))[0]=="DRIVER_INIT_JITTER"
        o.stop(.2);p.wait()
        assert ident(p.pid) is None
        # Our exited PID in a stale NVML snapshot must not be reclassified as foreign.
        assert conflict_owned(snap([p.pid]),3,o,uuid) is None
    finally:
        o.stop(.2)
    rr=read(X/"artifacts/cpu_preflight/blind_render/render.json");assert rr["status"]=="PASS" and "SwiftShader" in rr["renderer"] and len(rr["frames"])==8
    v={"status":"PASS","versions":versions,"read_only_frozen_file_count":len(read(X/"configs/read_only_sha256.json")["files"]),"fresh_cpu_render":rr,"guard_unit_tests":["owned recognized","live foreign immediate yield","small init jitter no false kill","stale exited owned PID not foreign"],"notes":"jsonschema validated in qwen; frozen v3.1 CPU runtime uses its own schema subset (no jsonschema dependency). matplotlib uses system Python. No installs into shared environments.","at":now()};write(X/"reports/cpu_preflight.json",v);print(v["status"],versions)
if __name__=="__main__":check()
