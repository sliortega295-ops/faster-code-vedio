"""Re-shard only the undelivered frozen H3 jobs after a guarded scheduler stop.
Never resample coding, alter inputs, or repeat a successful matched arm.
"""
from common import *
from gpu_helpers import snapshot,idle
import argparse

def prepare(exclude):
    assert set(exclude)<=set(ALLOWED)
    a=read(X/"reports/phase2_admission.json")
    assert a["status"]=="PASS" and sha(a["phase1_audit_path"])==a["phase1_audit_sha256"]
    stop=read(X/"reports/phase2_done.json")
    clean=read(X/"reports/phase2_cleanup.json")
    assert clean["status"]=="PASS" and clean["all_own_processes_gone"]
    jobs=read(X/"configs/render_jobs.json")
    valid=[];remaining=[]
    for j in jobs:
        c=read(j["coding_receipt"])
        assert c["status"]=="PASS"
        assert sha(c["proxy"]["path"])==c["proxy"]["sha256"]
        assert sha(j["style_ref"]["path"])==j["style_ref"]["sha256"]
        assert sha(j["prompt_path"])==j["prompt_sha256"]
        r=load(j["receipt"])
        if r.get("status")=="PASS":
            w=r["worker"]
            assert sha(w["video"]["path"])==w["video"]["sha256"]
            assert [x["proxy_rows"] for x in w["step_trace"]]==[18870]*5+[0]*15
            assert w["style_reference"]["sha256"]==j["style_ref"]["sha256"]
            valid.append(j["id"])
        else:remaining.append(j)
    cards=[g["index"] for g in idle(snapshot()) if g["index"] not in exclude]
    if not cards:cards=[i for i in ALLOWED if i not in exclude]
    n=min(len(remaining),len(cards));groups=[[] for _ in range(n)]
    for i,j in enumerate(remaining):groups[i%n].append(j)
    configs=[]
    tag="ref_recovery"
    for i,js in enumerate(groups):
        gid=f"{tag}_{i}";f=X/"configs/ref_groups_recovery"/(gid+".json");write(f,js)
        configs.append(dict(id=gid,preferred_card=cards[i],command=[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/p14_ref_group.py"),"--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],result=str(X/"reports/ref_groups"/(gid+".json"))))
    write(X/"configs/phase2_recovery_tasks.json",configs)
    write(X/"reports/phase2_recovery_plan.json",dict(status="PASS",reason="guard yielded repeatedly on externally reoccupied card; re-shard only missing frozen jobs after own phase cleanup",at=now(),prior_phase_status=stop["status"],reused_completed=valid,remaining=[j["id"] for j in remaining],original_render_jobs_sha256=sha(X/"configs/render_jobs.json"),excluded_temporarily=exclude,groups=[t["id"] for t in configs],candidate_cards=cards))
    print("PHASE2 RECOVERY",len(valid),"verified complete",len(remaining),"remaining," ,n,"groups",cards,flush=True)

def guard(name,taskfile,exclude):
    import p14_guarded_batch as b
    import gpu_helpers as g
    import sys
    # More restrictive than the original set; does not relax any admission
    # condition or process-identity ownership guard.
    allowed=tuple(x for x in ALLOWED if x not in exclude)
    assert allowed and 0 not in allowed and 6 not in allowed
    b.ALLOWED=allowed;g.ALLOWED=allowed
    sys.argv=[sys.argv[0],"--name",name,"--tasks",taskfile]
    b.main()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=("prepare","guard"))
    ap.add_argument("--exclude",nargs="*",type=int,default=[])
    ap.add_argument("--name",default="phase2_recovery")
    ap.add_argument("--tasks",default="configs/phase2_recovery_tasks.json")
    a=ap.parse_args()
    assert set(a.exclude)<=set(ALLOWED)
    if a.mode=="prepare":prepare(a.exclude)
    else:guard(a.name,a.tasks,a.exclude)
if __name__=="__main__":main()
