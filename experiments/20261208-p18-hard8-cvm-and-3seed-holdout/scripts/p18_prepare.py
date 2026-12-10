"""Exact Hard prompt-only P9 workspaces and new seed native jobs."""
from common import *
from p18_contract import verify

def job(c,arm,seed):
    sid=f"p18__{arm}__s{seed}__{c['id']}"
    return dict(id=sid,pilot=c["id"],difficulty=c["difficulty"],benchmark=c["benchmark"],category=c["category"],stratum=c.get("stratum",c["category"]),method=arm,backbone="none" if arm=="pure" else "qwen",type="pure" if arm=="pure" else "ref",seed=seed,steps=20,keep=0 if arm=="pure" else 5,prompt_path=c["prompt_path"],prompt_sha256=c["prompt_sha256"],output=str(X/"artifacts/videos"/sid/"candidate.mp4"),receipt=str(X/"reports/runs"/(sid+".json")))
def guard_task(tid,card,command,result):
    return dict(id=tid,preferred_card=card,command=[str(x) for x in command],result=str(result))
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    m=verify()
    assert not (X/"reports/p18_execution_contract.json").exists()
    cvm=[]
    for c in m["hard"]:
        jid=f"p18__cvm__qwen__{c['id']}"
        # Legacy admission flag only. P9 never uses it in model input.
        j=dict(id=jid,pilot=c["id"],difficulty="Medium",actual_difficulty="Hard",benchmark=c["benchmark"],method="cvm",backbone="qwen",type="ref",prompt_path=c["prompt_path"],prompt_sha256=c["prompt_sha256"],seed=42)
        cvm.append(j);write(X/"configs/render_jobs"/(jid+".json"),j)
    write(X/"configs/coding_jobs.json",cvm)
    prep_script="""
import sys,json
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p/'cvm_p9'))
from cvm_coding import prep,get_job
from coding_model import ROOT,LOCAL
assert ROOT==p and not LOCAL
jobs=json.load(open(p/'configs/coding_jobs.json'))
for j in jobs:prep(get_job(j['id']))
print('P9 workspaces ready',len(jobs))
"""
    q=subprocess.run([str(D/"envs/cvm/bin/python"),"-B","-c",prep_script,str(X)],env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1"},cwd=X,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    print(q.stdout.strip(),flush=True)
    hs={}
    for j in cvm:
        w=X/"artifacts/coding"/j["id"]/"workspace"
        assert (w/"prompt.txt").read_bytes()==Path(j["prompt_path"]).read_bytes()
        assert not (w/"entry.json").exists()
        hs[j["id"]]={str(p.relative_to(w)):sha(p) for p in w.rglob("*") if p.is_file()}
    write(X/"reports/p9_workspace_admission.json",{"status":"PASS","at":now(),"workspace_initial_hashes":hs,"exact_prompts":8,"no_model_calls":True,"frozen_sources_sha256":sha(X/"reports/p18_freeze_verification.json")})
    native=[job(c,"pure",s) for s in m["new_seeds"] for c in m["holdout"]]
    assert len(native)==24
    write(X/"configs/native_jobs.json",native)
    write(X/"configs/render_jobs.json",native)
    tasks=[]
    for i,card in enumerate(ALLOWED):
        f=X/"configs/native_slots"/f"native_slot_{i}.json";write(f,native)
        tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","cvm","python","-B",X/"scripts/p18_h3_dynamic.py","--mode","pure","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/native_groups"/(f.stem+".json")))
    write(X/"configs/native_tasks.json",tasks)
    tasks=[]
    for i,card in enumerate(ALLOWED):
        tid=f"cvm_replica_{i}"
        tasks.append(guard_task(tid,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p18_qwen_worker.py","--mode","cvm_service","--group",X/"configs/coding_jobs.json","--card","@CARD@","--worker-id","@WORKER@","--service-slot",tid],X/"reports/cvm_service_groups"/(tid+".json")))
    write(X/"configs/cvm_service_tasks.json",tasks)
    write(X/"reports/cpu_input_preparation.json",{"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/p18_manifest.json"),"native_new":24,"cvm_prompt_only":8,"holdout_new_coding":0,"workspace_admission_sha256":sha(X/"reports/p9_workspace_admission.json"),"no_model_calls":True})
    print("P18 CPU input preparation PASS")
if __name__=="__main__":main()
