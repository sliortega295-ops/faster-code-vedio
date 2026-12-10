"""Measured service/critical-path accounting; no multiplication of parallel times."""
from common import *
from report_common import num
def b4_split(c):
    candidates=[]
    for row in c.get("initial_candidates",[]):
        p=Path(row["folder"])/"initial.json"
        if p.exists():candidates.append(read(p))
    if not candidates:return {"coding_llm_critical_s":None,"gate_validation_s":None,"coding_other_s":None,"coding_excl_proxy_s":None}
    critical=max(candidates,key=lambda r:r["wall_seconds"])
    assert abs(critical["wall_seconds"]-c["logical_initial_parallel_seconds"])<.01
    sel=read(Path(next(r["folder"] for r in c["initial_candidates"] if r["sample"]==c["selected_sample"]))/"selected.json")
    llm=critical.get("model_cost",{}).get("model_seconds_sum");rep=sel.get("repair_cost",{}).get("model_seconds_sum",0)
    if not num(llm) or not num(rep):llm=None
    else:llm+=rep
    def val(r):
        if not isinstance(r,dict):return 0.
        v=r.get("validation")
        return float(v.get("wall_seconds",0)) if isinstance(v,dict) else 0.
    validation=val(critical)+val(sel.get("repaired"))
    total=c["logical_initial_parallel_seconds"]+c["logical_repair_seconds"]
    other=total-llm-validation if num(llm) else None
    if num(other) and other<-.05:
        # Keep the actual measured total; do not invent an additive split.
        other=None
    return {"coding_llm_critical_s":llm,"gate_validation_s":validation,"coding_other_s":other,"coding_excl_proxy_s":total,"aggregate_parallel_model_s":c.get("model_cost",{}).get("model_seconds_sum"),"critical_candidate":critical["sample"],"historic_coding_wall_s":c["coding_wall_seconds"],"historic_proxy_wall_s":c.get("render_wall_seconds")}
def v32_latency(j,r,pure):
    c=read(j["coding_receipt"]);q=read(c["v32_rgb_receipt"]);z=b4_split(c)
    h=pure.get("h3_service_seconds") or pure.get("h3_seconds")
    vals=[z["coding_excl_proxy_s"],q["wall_seconds"],r.get("h3_service_seconds"),h]
    z.update(pilot=j["pilot"],difficulty=j["difficulty"],method=j["method"],new_coding_calls=0,proxy_cpu_wall_s=q["wall_seconds"],proxy_render_core_s=q["render_seconds"],source_pure_h3_s=h,final_h3_service_s=r.get("h3_service_seconds"),final_h3_generation_s=r.get("h3_generation_seconds"),final_h3_amortized_load_s=r.get("h3_load_amortized_seconds"),style_preprocess_s=None,known_pipeline_service_s=sum(vals) if all(num(v) for v in vals) else None,token_input=c["model_cost"]["known_sums"].get("input_tokens"),token_cached=c["model_cost"]["known_sums"].get("cached_input_tokens"),token_output=c["model_cost"]["known_sums"].get("output_tokens"),token_reasoning=c["model_cost"]["known_sums"].get("reasoning_tokens"),token_coverage=c["model_cost"].get("coverage"),token_calls=c["model_cost"].get("calls"))
    return z
