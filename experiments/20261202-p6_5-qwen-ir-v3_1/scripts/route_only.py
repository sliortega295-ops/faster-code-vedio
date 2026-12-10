"""Retrospective pure routing with the *frozen* P5 gate, no Diff and no new videos."""
from common import *
import statistics
def combine(pure,direct,gate):
    """A Gate error fails closed. All score/cost fields retain missing values."""
    accept=gate["gate_status"]=="PASS" and gate["gate_pass"]
    chosen=pure if accept else direct
    coding=0 if accept else direct.get("coding_tokens")
    cs=0.0 if accept else direct.get("coding_seconds")
    correction=0.0 if accept else direct.get("h3_service_seconds")
    usage=gate.get("gate_usage")
    gate_tokens=(sum(usage[k] for k in ("input_tokens","output_tokens")) if usage and all(isinstance(usage.get(k),(int,float)) for k in ("input_tokens","output_tokens")) else (0 if usage is None and pure["difficulty"]=="Medium" else None))
    parts=[pure.get("h3_service_seconds"),gate.get("gate_seconds"),cs,correction]
    return {"pilot":pure["pilot"],"difficulty":pure["difficulty"],"routed_to":"pure" if accept else direct["method"],"gate_pass":accept,
            "generation_status":chosen.get("generation_status","NOT_RUN"),"original_score":chosen.get("original_score"),"strict_pass":chosen.get("strict_pass"),"calibrated_score":chosen.get("calibrated_score"),"calibrated_pass":chosen.get("calibrated_pass"),"coding_tokens":coding,"gate_tokens":gate_tokens,"coding_seconds":cs,"pure_service_seconds":parts[0],"gate_seconds":parts[1],"correction_h3_service_seconds":correction,
            "known_service_seconds":sum(x for x in parts if isinstance(x,(float,int))),"complete_service_seconds":sum(parts) if all(isinstance(x,(float,int)) for x in parts) else None,"failure_diff_injected":False}
def calc(rows):
    n=len(rows)
    val=[r["original_score"] for r in rows if isinstance(r.get("original_score"),(int,float))]
    cal=[r["calibrated_score"] for r in rows if isinstance(r.get("calibrated_score"),(int,float))]
    tok=[r["coding_tokens"] for r in rows if isinstance(r.get("coding_tokens"),(int,float))]
    service=[r["complete_service_seconds"] for r in rows if isinstance(r.get("complete_service_seconds"),(int,float))]
    gt=[r["gate_tokens"] for r in rows if isinstance(r.get("gate_tokens"),(int,float))]
    return {"n":n,"valid_score_n":len(val),"mean_score":statistics.mean(val) if val else None,"strict_pass_n":sum(r.get("strict_pass") is True for r in rows),"calibrated_n":len(cal),"calibrated_mean":statistics.mean(cal) if cal else None,"calibrated_pass_n":sum(r.get("calibrated_pass") is True for r in rows),
            "pure_retained_n":sum(r.get("routed_to")=="pure" for r in rows),"coding_known_n":len(tok),"known_coding_tokens_sum":sum(tok) if tok else None,"gate_tokens_known_n":len(gt),"known_gate_tokens_sum":sum(gt) if gt else None,"complete_service_n":len(service),"complete_service_sum":sum(service) if service else None,"known_service_sum":sum(r["known_service_seconds"] for r in rows)}
def derive(phase2):
    manifest=read(X/"configs/route_gate_manifest.json")
    idx={(r["pilot"],r["method"]):r for r in phase2}
    rows=[]
    for gate in manifest["rows"]:
        pid=gate["pilot"];pure=idx.get((pid,"pure"))
        if not pure:continue
        assert pure["video"]["sha256"]==gate["pure_video_sha256"] and sha(gate["gate_source"])==gate["gate_sha256"]
        for arm in ("v3","v2_closed"):
            d=idx.get((pid,arm),{"pilot":pid,"difficulty":pure["difficulty"],"method":arm,"generation_status":"NOT_RUN"})
            # Non-routed Direct reference; no gate or extra Pure generation.
            for meth,r in (("direct_"+arm,d),):
                parts=[r.get("coding_seconds"),r.get("h3_service_seconds")]
                rows.append({"method":meth,"pilot":pid,"difficulty":pure["difficulty"],"routed_to":arm,"generation_status":r.get("generation_status","NOT_RUN"),"original_score":r.get("original_score"),"strict_pass":r.get("strict_pass"),"calibrated_score":r.get("calibrated_score"),"calibrated_pass":r.get("calibrated_pass"),"coding_tokens":r.get("coding_tokens"),"gate_tokens":0,"known_service_seconds":sum(x for x in parts if isinstance(x,(int,float))),"complete_service_seconds":sum(parts) if all(isinstance(x,(int,float)) for x in parts) else None,"failure_diff_injected":False})
            q=combine(pure,d,gate);q["method"]="route_"+arm;rows.append(q)
        t=pure.get("h3_service_seconds")
        rows.append({"method":"pure","pilot":pid,"difficulty":pure["difficulty"],"routed_to":"pure","generation_status":pure.get("generation_status"),"original_score":pure.get("original_score"),"strict_pass":pure.get("strict_pass"),"calibrated_score":pure.get("calibrated_score"),"calibrated_pass":pure.get("calibrated_pass"),"coding_tokens":0,"gate_tokens":0,"known_service_seconds":t or 0,"complete_service_seconds":t,"failure_diff_injected":False})
    groups=[]
    for tier in ("Medium","Hard","All20"):
        for arm in ("pure","direct_v3","route_v3","direct_v2_closed","route_v2_closed"):
            rs=[r for r in rows if r["method"]==arm and (tier=="All20" or r["difficulty"]==tier)]
            if rs:groups.append({"tier":tier,"method":arm,**calc(rs)})
    return {"status":("DERIVED" if all(r.get("generation_status") in ("PASS","FAIL","SKIP") for r in rows if r.get("method")=="direct_v3") else "PARTIAL_DERIVED") if rows else "NOT_RUN","source":"frozen P5 gate and matched direct results; counterfactual, not a newly executed pipeline","cost_definition":"sum of warm H3 service, gate wall, actual Coding (including proxy render), and correction H3 service; excludes one-time model loads; missing component => incomplete; Coding tokens and gate tokens separate","rows":rows,"groups":groups}
