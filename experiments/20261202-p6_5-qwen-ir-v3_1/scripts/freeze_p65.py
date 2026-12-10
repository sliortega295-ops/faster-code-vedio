"""Freeze P6.5's matched protocol and no-leak style/route selection before GPU use."""
from common import *
import collections
OLD=X.parent/"20261201-p6-qwen-ir-v3"
P5=X.parent/"20261201-p5-video-first-holdout"
ARM_MAP={"raw_one_shot":"raw_one_shot","v2_frozen":"v2_frozen","v2_nocut":"v2_nocut","v2_nocut_2shot":"v2_nocut_2shot","v3_0_best4":"v3_best4"}
SUPPLEMENTAL={"v3_0_n1":"v3_n1"}
def freeze():
    dest=X/"configs/p6_manifest.json"
    if dest.exists():
        m=read(dest);assert m["stage"]=="P6.5";return m
    prior=read(OLD/"reports/frozen_protocol.json");src=OLD/"configs/p6_manifest.json"
    assert sha(src)==prior["manifest_sha256"]==sha(X/"configs/predecessor_manifest.json")
    assert all(sha(OLD/f)==h for f,h in prior["source_hashes"].items())
    old=read(src);rows=[]
    for original in old["rows"]:
        r=dict(original);p=Path(r["prompt_path"]);assert sha(p)==r["prompt_sha256"]
        dest_prompt=X/"configs/prompts"/(r["id"]+".txt");dest_prompt.parent.mkdir(parents=True,exist_ok=True);dest_prompt.write_bytes(p.read_bytes());r["prompt_path"]=str(dest_prompt)
        rows.append(r)
    assert len(rows)==24 and collections.Counter(r["difficulty"] for r in rows)=={"Medium":12,"Hard":8,"E0":4}
    p5=read(P5/"reports/p5_summary.json")
    assert not any(r.get("generation_status")=="PENDING" for r in p5["rows"])
    pure={r["pilot"]:r for r in p5["rows"] if r["method"]=="pure"}
    route=[]
    for r in rows:
        if r["source_stage"]!="P5":continue
        pid=r["id"];g=P5/"reports/gates"/(pid+".json");v=pure[pid]["video"];z=read(g)
        assert z["source_video_sha256"]==v["sha256"] and z["pilot"]==pid
        # Failure-Diff text is deliberately NOT copied into the new frozen route plan.
        route.append({"pilot":pid,"gate_source":str(g),"gate_sha256":sha(g),"gate_pass":bool(z["gate_pass"]),"gate_status":z["status"],"gate_seconds":z.get("gate_seconds"),"gate_usage":z.get("gate_usage"),"pure_video_sha256":v["sha256"],"failure_diff_injected":False})
    write(X/"configs/route_gate_manifest.json",{"status":"PASS","rows":route,"source_p5_summary_sha256":sha(P5/"reports/p5_summary.json"),"selection":"P5 frozen gate, no re-gating or Failure-Diff injection"})
    # Quota and sort fixed before v3.1 output; selection uses only frozen Pure
    # failures, not v3.0 or v3.1 performance. Diversify the two Hard subdomains.
    quotas=[("spatial_relationships",1),("motion_binding",1),("generative_numeracy",2),("VGIF",2),("PhyGen",2)]
    style=[]
    for cat,n in quotas:
        rs=[r for r in rows if r["source_stage"]=="P5" and (r.get("category")==cat or r["benchmark"]==cat) and pure[r["id"]]["generation_status"]=="PASS" and not pure[r["id"]]["strict_pass"]]
        rs.sort(key=lambda r:(str(r.get("selection_rank","")),r["id"]));assert len(rs)>=n,cat
        selected=[rs[0]]
        if n==2:
            def sub(r):
                c=r.get("category")
                return c.get("macro_domain",c.get("main_category")) if isinstance(c,dict) else c
            second=next((r for r in rs[1:] if sub(r)!=sub(rs[0])),rs[1]);selected.append(second)
        for r in selected:
            v=pure[r["id"]]["video"];assert sha(v["path"])==v["sha256"]
            style.append({"pilot":r["id"],"category":cat,"pure_video":v,"pure_source_job":pure[r["id"]]["id"]})
    assert len(style)==8 and len({r["pilot"] for r in style})==8
    proto={**old["protocol"],"arms":[*ARM_MAP,"v3_n1","v3_best4"],"supplemental_arms":list(SUPPLEMENTAL),"arm_labels":{"v3_0_best4":"v3.0 B4 (frozen)","v3_0_n1":"v3.0 N1 (frozen)","v3_n1":"v3.1 N1","v3_best4":"v3.1 B4"},
        "primary_compile":"selected candidate compiles without LLM inventory or plan repair; deterministic parts/template normalization is compiler behavior; report assisted and any-unassisted separately",
        "primary_acceptance":"world + exact original projection + actual-signal v3.1 extension; requirement strings are audit-only, genuine temporal order is hard",
        "inventory_repair_max_per_candidate":1,"plan_repair_max_per_selected_candidate":1,"style_quotas":dict(quotas),"excluded_physical_gpu_ids":[6],"handoff":"predecessor all 144 terminal + done receipt + natural supervisor exit + cleanup after phase1 + no predecessor-owned GPU/process",
        "route_only":"counterfactual frozen gate; accepted -> original Pure, rejected/unavailable gate -> Direct v3.1 or Direct closed; no Failure-Diff injected; no new routing video generation"}
    m={**old,"stage":"P6.5","frozen_at":now(),"rows":rows,"style_cases":style,"protocol":proto,"predecessor_manifest_sha256":sha(src),"source_p5_summary_sha256":sha(P5/"reports/p5_summary.json")}
    write(X/"configs/p6_manifest.json",m);print("frozen",len(rows),"cases, style",[(r["category"],r["pilot"]) for r in style]);return m
def inherit():
    # Called solely after the handoff guard. Preserve every historical receipt.
    m=read(X/"configs/p6_manifest.json");done=read(OLD/"reports/phase1_done.json")
    assert done["status"]=="PASS" and done["rows"]==144
    hashes={}
    for dst,src in {**ARM_MAP,**SUPPLEMENTAL}.items():
        for q in m["rows"]:
            pid=q["id"];p=OLD/"reports/coding"/f"p6__{src}__{pid}.json";r=read(p)
            assert r["status"] in ("PASS","FAIL","BLOCKED")
            h=sha(p);hashes[str(p)]=h
            dest=X/"reports/coding"/f"p6__{dst}__{pid}.json"
            z={**r,"arm":dst,"id":f"p6__{dst}__{pid}","inherited_source_id":r["id"],"inherited_source":str(p),"inherited_sha256":h}
            if dest.exists():assert read(dest)==z
            else:write(dest,z)
            # Reuse existing independent visual audit; never rescore history.
            v=OLD/"reports/proxy_review"/(r["id"]+".json")
            if v.exists():
                rv=read(v);out=X/"reports/proxy_review"/(z["id"]+".json")
                write(out,{**rv,"job":z["id"],"inherited_source":str(v),"inherited_sha256":sha(v)})
    receipt={"status":"PASS","at":now(),"predecessor_phase1_done_sha256":sha(OLD/"reports/phase1_done.json"),"inherited_main_rows":len(ARM_MAP)*24,"inherited_supplemental_rows":len(SUPPLEMENTAL)*24,"source_hashes":hashes,"predecessor_summary_sha256":sha(OLD/"reports/p6_summary.json"),"source_receipts_unchanged":all(sha(p)==h for p,h in hashes.items())}
    assert receipt["source_receipts_unchanged"] and len(hashes)==144
    write(X/"reports/predecessor_sealed.json",receipt);return receipt
if __name__=="__main__":freeze()
