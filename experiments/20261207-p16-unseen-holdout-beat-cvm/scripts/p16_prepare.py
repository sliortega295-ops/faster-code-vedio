"""Prepare isolated CPU workspaces and exact frozen protocol input queues."""
from common import *
from p16_contract import verify,P5,P13
import shutil,sys,ast
def job(c,kind,method,seed=42):
    sid=f"p16__{kind}__{c['id']}"
    return {"id":sid,"pilot":c["id"],"difficulty":"Medium","benchmark":"T2V-CompBench","category":c["category"],"stratum":c["stratum"],"method":method,"backbone":"none" if kind in ("pure","fork") else "qwen","type":"pure" if kind in ("pure","fork") else "ref","seed":seed,"steps":20 if kind!="fork" else 10,"keep":0 if kind in ("pure","fork") else 5,"prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"output":str(X/"artifacts/videos"/sid/"candidate.mp4"),"receipt":str(X/"reports/runs"/(sid+".json"))}
def guard_task(tid,card,command,result):
    return dict(id=tid,preferred_card=card,command=[str(x) for x in command],result=str(result))
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    m=verify();rows=m["rows"];proto=read(X/"configs/native_protocol.json")
    compat=read(P5/"configs/p5_manifest.json")
    compat["stage"]="P16";compat["rows"]=rows;compat["frozen_at"]=m["frozen_at"];compat["selection"]={"stage":"P16","manifest_sha256":sha(X/"configs/holdout12_manifest.json"),"note":"New holdout, exact P5 objective/evaluation protocol copied."};compat["matrix"]={"tasks":12,"stage":"P16"}
    # Do not expose P5 old prompts to any P16 coding process through input rows.
    write(X/"configs/p5_manifest.json",compat);write(X/"configs/pilot_20_manifest.json",compat)
    ad=read(P5/"configs/evaluation_adapter.json");ad["phygen_explicit"]={};write(X/"configs/evaluation_adapter.json",ad)
    native=[];pure_jobs=[];gate_inputs=[];bam=[];cvm=[]
    for i,c in enumerate(rows):
        p=job(c,"pure","pure20");f=job(c,"fork","fj_k8_j2")
        native.append({**c,"pure_job":p,"preview_jobs":[f],"parity_case":i==0})
        pure_jobs.append(p)
        gate_inputs.append({"case":c["id"],"method":"fj_k8_j2","prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"receipt":f["receipt"]})
        bam.append({k:c[k] for k in ("id","prompt","prompt_path","prompt_sha256")})
        jid=f"p16__cvm__qwen__{c['id']}"
        j={"id":jid,"pilot":c["id"],"difficulty":"Medium","benchmark":"T2V-CompBench","method":"cvm","backbone":"qwen","type":"ref","prompt_path":c["prompt_path"],"prompt_sha256":c["prompt_sha256"],"seed":42}
        cvm.append(j);write(X/"configs/render_jobs"/(jid+".json"),j)
    write(X/"configs/p16_native_manifest.json",{**proto,"cases":native,"status":"FROZEN","native_policy":"true snapshot resume for every Pure20; fixed first task continuous20 latent+RGB parity; only specified Fork preview; no Direct8 or x0 arm","seed":42,"shape":[WIDTH,HEIGHT,FRAMES,FPS]})
    write(X/"configs/render_jobs.json",pure_jobs)
    write(X/"configs/coding_inputs.json",bam);write(X/"configs/coding_jobs.json",cvm);write(X/"configs/gate_inputs.json",gate_inputs)
    # Import exact P9 module in its separate one-level directory. Core P15
    # scripts remain byte-identical; no module name collision.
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
    print(q.stdout.strip())
    hs={}
    for j in cvm:
        w=X/"artifacts/coding"/j["id"]/"workspace";assert (w/"prompt.txt").read_bytes()==Path(j["prompt_path"]).read_bytes()
        hs[j["id"]]={str(p.relative_to(w)):sha(p) for p in w.rglob("*") if p.is_file()}
    write(X/"reports/p9_workspace_admission.json",{"status":"PASS","at":now(),"workspace_initial_hashes":hs,"exact_prompts":12,"no_model_calls":True,"frozen_sources_sha256":sha(X/"reports/p9_freeze_verification.json")})
    # Deterministically partition remaining native and gate+BAM queues into
    # 2-case resident groups; slot affinity is only scheduling, never data.
    def native_task(name,cases,card):
        f=X/"configs/native_groups"/(name+".json");write(f,[r["id"] for r in cases])
        return guard_task(name,card,[X/"scripts/env.sh","cvm","python","-B",X/"scripts/p16_native_worker.py","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/native_groups"/(name+".json"))
    write(X/"configs/native_smoke_tasks.json",[native_task("native_parity",[rows[0]],ALLOWED[0])])
    rem=rows[1:];tasks=[native_task(f"native_slot_{i}",rem[i*2:i*2+2],ALLOWED[i]) for i in range((len(rem)+1)//2)]
    write(X/"configs/native_tasks.json",tasks)
    tasks=[]
    for i,card in enumerate(ALLOWED):
        f=X/"configs/bam_gate_groups"/f"bam_gate_slot_{i}.json";write(f,[bam[j] for j in range(2*i,2*i+2)])
        tasks.append(guard_task(f.stem,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p16_qwen_worker.py","--mode","gate_bam","--group",f,"--card","@CARD@","--worker-id","@WORKER@"],X/"reports/bam_gate_groups"/(f.stem+".json")))
    write(X/"configs/bam_gate_tasks.json",tasks)
    tasks=[]
    for i,card in enumerate(ALLOWED):
        tid=f"cvm_replica_{i}"
        tasks.append(guard_task(tid,card,[X/"scripts/env.sh","qwen","python","-B",X/"scripts/p16_qwen_worker.py","--mode","cvm_service","--group",X/"configs/coding_jobs.json","--card","@CARD@","--worker-id","@WORKER@","--service-slot",tid],X/"reports/cvm_service_groups"/(tid+".json")))
    write(X/"configs/cvm_service_tasks.json",tasks)
    write(X/"reports/cpu_input_preparation.json",{"status":"PASS","at":now(),"manifest_sha256":sha(X/"configs/holdout12_manifest.json"),"native_tasks":len(native),"bam_prompt_only":len(bam),"cvm_prompt_only":len(cvm),"gate_tasks":len(gate_inputs),"first_parity_case":rows[0]["id"],"workspace_admission_sha256":sha(X/"reports/p9_workspace_admission.json"),"no_model_calls":True})
    print("P16 PREPARED 12/12 prompt-only jobs",flush=True)
if __name__=="__main__":main()
