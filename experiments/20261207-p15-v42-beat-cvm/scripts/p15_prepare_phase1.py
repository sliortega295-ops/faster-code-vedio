from common import *
def main():
    pre=read(X/"reports/cpu_preflight_v42.json");inp=read(X/"reports/input_admission.json")
    assert pre["status"]==inp["status"]=="PASS" and pre["mandatory_tests"]==9
    for k,f in (("compiler_sha256","ir_v42.py"),("runtime_sha256","bam4d_v42_runtime.js"),("prompt_sha256","v42_prompts.py")):assert pre[k]==sha(X/"scripts"/f)
    rows=read(X/"configs/coding_inputs.json");assert len(rows)==20 and all(set(q)=={"id","prompt","prompt_path","prompt_sha256"} for q in rows)
    assert inp["coding_input_sha256"]==sha(X/"configs/coding_inputs.json")
    tasks=[]
    for i,c in enumerate(ALLOWED):
        f=X/"configs/dynamic_groups"/f"replica_{i}.json";write(f,rows)
        tasks.append({"id":f"replica_{i}","preferred_card":c,"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p15_qwen_dynamic.py"),"--mode","coding","--version","v4.2","--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/coding_groups_v4.2"/(f.stem+".json"))})
    write(X/"configs/phase1_tasks.json",tasks)
    # Explicit pre-generation source ledger. Later hard-freeze is after the
    # manual proxy inspection, but this current coding contract is fixed.
    files=["ir_v42.py","bam4d_v42_runtime.js","v42_runner.py","v42_prompts.py","p15_coding.py","p15_transport.py"]
    write(X/"reports/phase1_source_contract.json",{"status":"PASS","at":now(),"files":{f:sha(X/"scripts"/f) for f in files},"coding_input_sha256":inp["coding_input_sha256"],"initial_draws_per_case":4,"repair_budget":2,"one_current_visual_audit":True,"max_visual_patch":1,"no_historical_model_state":True})
    print("P15 PHASE1",len(rows),"fresh cases, dynamic slots",len(tasks),flush=True)
if __name__=="__main__":main()
