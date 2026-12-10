"""CPU-only exact interval accounting for the sealed P9 case/attempt ledgers."""
from pathlib import Path
import json,csv,datetime,collections,statistics,math
A=Path(__file__).resolve().parents[1];B=A.parent;P=B/"20261204-p9-cvm-medium12-cost";R=A/"reports"
def load(p):return json.loads(Path(p).read_text())
def save(p,z):Path(p).write_text(json.dumps(z,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
def csvout(p,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with Path(p).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
def ts(s):return datetime.datetime.fromisoformat(s).timestamp()
def span(r):
    a,b=ts(r["started_at"]),ts(r["finished_at"]);assert b>=a
    return a,b
def union(xs):
    result=[]
    for a,b in sorted(xs):
        assert b>=a
        if result and a<=result[-1][1]:result[-1]=(result[-1][0],max(b,result[-1][1]))
        else:result.append((a,b))
    return result
def measure(xs):return sum(b-a for a,b in union(xs))
def intersect(a,b):
    return union([(max(x,u),min(y,v)) for x,y in a for u,v in b if min(y,v)>max(x,u)])
def subtract(a,b):
    out=[]
    for x,y in union(a):
        u=x
        for l,r in union(b):
            if r<=u or l>=y:continue
            if l>u:out.append((u,min(l,y)))
            u=max(u,r)
            if u>=y:break
        if u<y:out.append((u,y))
    return out
def utc(t):return datetime.datetime.fromtimestamp(t,tz=datetime.timezone.utc).isoformat()
def intervals_rows(xs):return [{"start":utc(a),"end":utc(b),"seconds":b-a} for a,b in xs]
def errkind(c):
    e=c.get("error") or "";e=str(e)
    if "maximum context length" in e:return "context_limit_http400"
    if c.get("finish_reason")=="abort":return "service_abort"
    if c.get("finish_reason")=="length":return "length_truncated"
    if "HTTP 502" in e or "HTTP 503" in e or "HTTP 504" in e or c.get("infrastructure_interruption"):return "transport"
    return "valid" if c["status"]=="PASS" else "other_model_or_transport_error"
def mean_valid(xs):
    q=[x for x in xs if isinstance(x,(int,float)) and math.isfinite(x)]
    return statistics.mean(q) if q else None
def main():
    raw=load(A/"artifacts/evidence/raw_timing.json")
    original=load(P/"reports/p9_main_summary.json")
    launch=[load(f) for f in (P/"reports/coding_launches").glob("*.json")]
    ready=[]
    for r in launch:
        if r.get("card") is None or not r.get("ready_at") or not r.get("finished_at"):continue
        end=min(ts(r["finished_at"]),ts(r["draining_at"])) if r.get("draining_at") else ts(r["finished_at"])
        if end>=ts(r["ready_at"]):ready.append((ts(r["ready_at"]),end))
    ready=union(ready)
    bam={r["pilot"]:r for r in original["latency"] if r["method"]=="v32_final"}
    orig_cvm={r["pilot"]:r for r in original["latency"] if r["method"]=="cvm_qwen_medium"}
    # Physical timestamps are used for the entire exclusive interval decomposition.
    # Monotonic receipt durations are retained separately as the original instrumented service sums.
    rows=[];details=[]
    for j in raw["jobs"]:
        pid=j["pilot"];jid=j["job"];c=load(P/"reports/coding"/(jid+".json"))
        workers=sorted([r for r in launch if r.get("job")==jid],key=lambda r:r["started_at"])
        assert workers and all(r.get("finished_at") for r in workers)
        W=union([span(r) for r in workers]);lo,hi=W[0][0],W[-1][1];active=measure(W);elapsed=hi-lo;gap=measure(subtract([(lo,hi)],W))
        calls=[r for r in raw["calls"] if r["job"]==jid]
        assert len(calls)==c["model_cost"]["attempted_model_calls"]
        msum=sum(r["wall_seconds"] for r in calls)
        assert abs(msum-c["model_cost"]["model_seconds_sum"])<1e-6
        # Check the on-disk render receipts against the final coding receipt;
        # preserve a distinct interrupted render if present, never double-count.
        seen=set();renders=[]
        for q in c["render_records"]+j["raw_render_records"]:
            key=(q["started_at"],q["finished_at"],q.get("source_sha256"),q["mode"])
            if key not in seen:renders.append(q);seen.add(key)
        I=union([span(r) for r in calls]);J=union([span(r) for r in renders])
        outside_model=measure(subtract(I,W));outside_cpu=measure(subtract(J,W))
        assert outside_model<.015 and outside_cpu<.015,(pid,outside_model,outside_cpu)
        M=intersect(I,W);C=intersect(J,W)
        overlap=intersect(M,C)
        assert measure(overlap)<.015,(pid,measure(overlap))
        # If the timestamps overlap by any amount, make the buckets exclusive
        # explicitly instead of clipping a negative residual.
        C_ex=subtract(C,M);other_intervals=subtract(W,union(M+C_ex))
        llm=measure(M);cpu=measure(C_ex);other=measure(other_intervals)
        other_no_ready=measure(subtract(other_intervals,ready))
        other_with_ready=measure(intersect(other_intervals,ready))
        assert abs(other-other_no_ready-other_with_ready)<1e-4
        assert min(llm,cpu,other,gap)>=0 and abs(active-llm-cpu-other)<1e-4 and abs(elapsed-active-gap)<1e-4
        original_wall=c["wall_seconds"];recorded_render=c["render_seconds_sum"];old=p=orig_cvm[pid]
        orig_other=original_wall-msum-recorded_render
        final_interval=ts(c["finished_at"])-ts(c["started_at"])
        checkpointed_before_resume=original_wall-final_interval
        prior=measure([span(w) for w in workers[:-1]])
        toks=c["model_cost"]["tokens"];token=toks["input_tokens_known_sum"]+toks["output_tokens_known_sum"]
        for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens"):
            values=[a["usage"][k] for a in calls if a.get("usage") and isinstance(a["usage"].get(k),int)]
            assert sum(values)==toks[k+"_known_sum"] and len(values)==toks[k+"_known_turns"],(pid,k)
        final=old["final_h3_service_s"];pure=old["source_pure_h3_s"]
        delivered=old["generation_status"]=="PASS";assert delivered==(c["status"]=="PASS")
        row={"pilot":pid,"method":"cvm_qwen_medium","coding_status":c["status"],"generation_status":old["generation_status"],"worker_sessions":len(workers),"original_checkpoint_based_coding_wall_s":original_wall,"original_report_other_coding_s":orig_other,"checkpointed_prior_active_s_approx":checkpointed_before_resume,"observed_prior_worker_wall_s":prior,"omitted_or_boundary_prior_wall_s_approx":prior-checkpointed_before_resume if len(workers)>1 else 0.0,"active_worker_wall_s":active,"llm_recorded_request_wall_s":llm,"cpu_render_wall_s":cpu,"gate_validation_s":None,"other_active_wait_and_overhead_s":other,"other_overlap_no_ready_qwen_s":other_no_ready,"other_overlap_ready_qwen_s":other_with_ready,"between_worker_gap_s":gap,"first_launch_to_last_exit_s":elapsed,"timestamp_model_sum_s":measure(I),"monotonic_model_receipt_sum_s":msum,"monotonic_render_receipt_sum_s":sum(q["wall_seconds"] for q in renders),"render_records":len(renders),"unreceipted_attempts":len(j["unreceipted_attempts"]),"overlap_llm_cpu_s":measure(overlap),"out_of_worker_receipt_s":outside_model+outside_cpu,"model_attempts":len(calls),"model_successes":c["model_cost"]["successful_model_calls"],"model_error_counts":dict(collections.Counter(errkind(q) for q in calls)),"coding_tokens_known":token,"token_input":toks["input_tokens_known_sum"],"token_output":toks["output_tokens_known_sum"],"token_cached":toks["cached_input_tokens_known_sum"],"token_reasoning_known":toks["reasoning_tokens_known_sum"],"token_reasoning_coverage":toks["reasoning_tokens_known_turns"],"source_pure_h3_s":pure if delivered else None,"final_h3_service_s":final,"paired_instrumented_service_sum_s":llm+cpu+pure+final if delivered else None,"paired_observed_active_service_sum_s":active+pure+final if delivered else None,"paired_elapsed_with_gaps_service_sum_s":elapsed+pure+final if delivered else None,"bam_logical_coding_and_proxy_s":bam[pid]["coding_excl_proxy_s"]+bam[pid]["proxy_cpu_wall_s"],"bam_instrumented_service_sum_s":bam[pid]["coding_llm_critical_s"]+bam[pid]["gate_validation_s"]+bam[pid]["proxy_cpu_wall_s"]+bam[pid]["source_pure_h3_s"]+bam[pid]["final_h3_service_s"] if delivered else None,"bam_logical_service_sum_s":bam[pid]["known_pipeline_service_s"] if delivered else None,"bam_tokens":bam[pid]["token_input"]+bam[pid]["token_output"],"first_worker_launch":utc(lo),"last_worker_exit":utc(hi)}
        rows.append(row)
        details.append({"pilot":pid,"worker_records":workers,"worker_intervals":intervals_rows(W),"model_intervals":intervals_rows(M),"cpu_intervals":intervals_rows(C_ex),"other_intervals":intervals_rows(other_intervals),"between_worker_gaps":intervals_rows(subtract([(lo,hi)],W)),"original_coding_wall_s":original_wall,"checkpointed_prior_active_s_approx":checkpointed_before_resume,"active_worker_wall_s":active})
    paired=[q for q in rows if q["generation_status"]=="PASS"];assert len(paired)==11
    def agg(qs,left,right):
        a=[q[left] for q in qs if q[left] is not None and q[right] is not None];b=[q[right] for q in qs if q[left] is not None and q[right] is not None];assert len(a)==len(b)
        return {"n":len(a),"cvm_mean":mean_valid(a),"bam_mean":mean_valid(b),"cvm_over_bam_ratio_of_sums":sum(a)/sum(b) if b and sum(b)>0 else None}
    agg_cost={"tokens_delivered_pairs":agg(paired,"coding_tokens_known","bam_tokens"),"tokens_all12_attempted":agg(rows,"coding_tokens_known","bam_tokens"),"coding_active_wall_delivered_pairs":agg(paired,"active_worker_wall_s","bam_logical_coding_and_proxy_s"),"coding_active_wall_all12_attempted":agg(rows,"active_worker_wall_s","bam_logical_coding_and_proxy_s"),"instrumented_service_delivered_pairs":agg(paired,"paired_instrumented_service_sum_s","bam_instrumented_service_sum_s"),"active_service_delivered_pairs":agg(paired,"paired_observed_active_service_sum_s","bam_logical_service_sum_s"),"elapsed_including_gaps_delivered_pairs":agg(paired,"paired_elapsed_with_gaps_service_sum_s","bam_logical_service_sum_s")}
    def stats(qs):
        return {k:mean_valid([q[k] for q in qs]) for k in ("active_worker_wall_s","llm_recorded_request_wall_s","cpu_render_wall_s","other_active_wait_and_overhead_s","between_worker_gap_s","first_launch_to_last_exit_s","coding_tokens_known")}
    z={"status":"PASS","definition":"CVM active worker wall = union of controller-observed per-case process lifetimes; mutually exclusive UTC model-request intervals, CPU render intervals and uninstrumented active remainder. Inter-worker gaps are separate. No clamp, no invented compute duration. Includes process startup/exit polling, host/wait time when worker alive. Historical BAM B4 logical critical path is not the same as real campaign elapsed time; service-sum comparisons have explicit scope.","rows":rows,"paired_aggregate":agg_cost,"cvm_attempted12_means":stats(rows),"cvm_delivered11_means":stats(paired),"original_negative_cases":[q["pilot"] for q in rows if q["original_report_other_coding_s"]<0],"max_timestamp_vs_monotonic_model_delta_s":max(abs(q["timestamp_model_sum_s"]-q["monotonic_model_receipt_sum_s"]) for q in rows),"max_outside_worker_s":max(q["out_of_worker_receipt_s"] for q in rows),"details":details}
    save(R/"p9_cost_audit.json",z)
    clean_keys=("pilot","method","coding_status","generation_status","worker_sessions","active_worker_wall_s","llm_recorded_request_wall_s","cpu_render_wall_s","gate_validation_s","other_active_wait_and_overhead_s","other_overlap_no_ready_qwen_s","other_overlap_ready_qwen_s","between_worker_gap_s","first_launch_to_last_exit_s","source_pure_h3_s","final_h3_service_s","paired_instrumented_service_sum_s","paired_observed_active_service_sum_s","paired_elapsed_with_gaps_service_sum_s","coding_tokens_known","token_input","token_output","token_cached","token_reasoning_known","model_attempts","model_successes","model_error_counts","first_worker_launch","last_worker_exit")
    clean=[{k:q[k] for k in clean_keys} for q in rows]
    assert all(v>=0 for q in clean for v in q.values() if isinstance(v,(int,float)))
    csvout(R/"p9_latency_breakdown_corrected.csv",clean)
    csvout(R/"p9_legacy_timing_discrepancies.csv",[{k:q[k] for k in ("pilot","original_checkpoint_based_coding_wall_s","original_report_other_coding_s","observed_prior_worker_wall_s","checkpointed_prior_active_s_approx","omitted_or_boundary_prior_wall_s_approx","active_worker_wall_s")} for q in rows])
    csvout(R/"p9_paired_cost_corrected.csv",[{"pilot":q["pilot"],"delivery":q["generation_status"],"cvm_tokens":q["coding_tokens_known"],"bam_tokens":q["bam_tokens"],"cvm_active_coding_s":q["active_worker_wall_s"],"bam_logical_coding_proxy_s":q["bam_logical_coding_and_proxy_s"],"cvm_instrumented_service_s":q["paired_instrumented_service_sum_s"],"bam_instrumented_service_s":q["bam_instrumented_service_sum_s"],"cvm_active_service_s":q["paired_observed_active_service_sum_s"],"bam_logical_service_s":q["bam_logical_service_sum_s"],"cvm_elapsed_including_gaps_service_s":q["paired_elapsed_with_gaps_service_sum_s"]} for q in rows])
    print("negative original",z["original_negative_cases"])
    print("pid original other | corrected active llm cpu other gap")
    for q in rows:print(q["pilot"],*[round(q[k],2) for k in ("original_report_other_coding_s","active_worker_wall_s","llm_recorded_request_wall_s","cpu_render_wall_s","other_active_wait_and_overhead_s","between_worker_gap_s")])
    print("AGG",json.dumps(agg_cost,indent=2))
if __name__=="__main__":main()
