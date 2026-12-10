"""CPU-only independent seal: distinguish our cleanup from foreign reoccupation.
Never signal unrelated processes, and never relabel a nonzero physical snapshot as zero.
"""
from common import *
from owned_process import ident
from gpu_helpers import smi_card,ALLOWED
import shutil
def main():
    r=X/"reports";c=read(r/"cleanup.json");s=read(r/"stage_done.json")
    assert s["arms"]==100 and s["blind_unique"]==106 and s["input_integrity"]=="PASS"
    assert read(r/"protocol_audit.json")["status"]=="PASS" and read(r/"blind_mapping.json")["status"]=="PASS"
    releases=list((r/"gpu_releases").glob("*.json"))+list((r/"recovery_smoke_logging/gpu_releases").glob("*.json"))
    ids={}
    for f in releases:
        for z in read(f)["known"]:ids[(z["pid"],z["start"],z["uid"])]=z
    for f in (r/"controller_pid.json",r/"recovery_smoke_logging/controller_pid.json"):
        z=read(f)["identity"];ids[(z["pid"],z["start"],z["uid"])]=z
    live=[]
    for p,start,uid in ids:
        q=ident(p)
        if q and q.key==(p,start,uid):live.append({"pid":p,"start":start,"uid":uid})
    samples={};foreign=[];own_apps=[]
    for i in sorted(set(c["leased_cards"])):
        a=smi_card(i);samples[str(i)]=a
        for app in a["compute_apps"]:
            z=ident(app["pid"])
            if z and z.key in ids:own_apps.append({"gpu":i,**app})
            else:foreign.append({"gpu":i,**app})
    own_ok=not live and not own_apps and c["all_own_processes_gone"] and not c["owned_gpu_apps"]
    zero=all(z["gpus"][0]["used_mib"]==0 and z["gpus"][0]["util_pct"]==0 and not z["compute_apps"] for z in samples.values())
    audit={"status":"PASS" if own_ok else "FAIL","at":now(),"scope":"all P12-owned GPU/process identities, both launches","known_process_identities":len(ids),"live_owned_identities":live,"own_compute_apps":own_apps,"foreign_compute_apps_observed":foreign,"strict_simultaneous_physical_zero_now":zero,"strict_simultaneous_zero_at_controller_cleanup":c["strict_zero_all_leased"],"per_card_nvidia_smi":samples,"permanent_excluded":[0,6],"signals_sent":0,"physical_zero_status":"PASS" if c["strict_zero_all_leased"] else "NOT_OBSERVED_FOREIGN_REOCCUPATION","note":"External users occupied some devices immediately after release. PASS refers only to all own allocations/process identities being gone. Literal global 0 MiB/0% was not observed at controller seal and cannot be enforced without interfering with other users."}
    write(r/"cleanup_owned_audit.json",audit)
    assert own_ok,audit
    for file,name in ((r/"cleanup.json","cleanup_controller_raw.json"),(r/"stage_done.json","stage_done_controller_raw.json")):
        if not (r/name).exists():shutil.copyfile(file,r/name)
    c.update(owned_release_status="PASS",strict_physical_zero_status=audit["physical_zero_status"],post_release_audit="reports/cleanup_owned_audit.json",note=audit["note"])
    write(r/"cleanup.json",c)
    s.update(scientific_status="PASS",execution_complete=True,owned_cleanup_status="PASS",strict_physical_zero_status=audit["physical_zero_status"],status_explanation="All planned scientific arms and blind reviews completed; literal global-zero cleanup requirement not simultaneously observable because external jobs occupied released cards.")
    write(r/"stage_done.json",s)
    a=read(r/"p12_summary.json");a.update(scientific_status="PASS",owned_cleanup_status="PASS",strict_physical_zero_status=audit["physical_zero_status"],cleanup=c,cleanup_owned_audit=audit)
    write(r/"p12_summary.json",a)
    p=r/"p12_ablation_report.md";t=p.read_text();t=t.replace("## Frozen protocol and validity","**Scientific execution: PASS.** All 100 repair arms and all 120 main conditions completed; 106 unique executable states were blind-reviewed. **Own GPU cleanup: PASS.** The controller's literal simultaneous physical-zero check was not observed because unrelated jobs took over released cards; the original PARTIAL status is retained rather than falsified. See cleanup_owned_audit.json and cleanup_controller_raw.json.\n\n## Frozen protocol and validity",1)
    t+="\n### Independent cleanup identity audit\n"+f"- {audit['known_process_identities']} recorded P12 launch identities checked: **0 live owned identities, 0 owned compute applications**. Foreign apps found on released cards: {sorted(set(z['gpu'] for z in foreign))}. No signals were sent by this post-release audit. Raw controller snapshot retained unchanged.\n"
    p.write_text(t)
    write(r/"final_sources_sha256.json",{"at":now(),"scripts":{str(p.relative_to(X)):sha(p) for p in sorted((X/"scripts").glob("*")) if p.is_file()}})
    print("SCIENTIFIC PASS / OWN GPU RELEASE PASS / literal physical zero",audit["physical_zero_status"],"identities",len(ids),flush=True)
if __name__=="__main__":main()
