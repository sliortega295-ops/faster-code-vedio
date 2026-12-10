"""Historical + new wall/service decomposition backed only by recorded receipts."""
from common import *
import math,statistics
P5=X.parent/"20261201-p5-video-first-holdout"
P65=X.parent/"20261202-p6_5-qwen-ir-v3_1"
P8=X.parent/"20261204-p8-v32-main20"
def num(x):return type(x) in (int,float) and math.isfinite(x)
def sm(xs):return sum(xs) if all(num(x) for x in xs) else None
def receipt_for(r):
    root=P5 if r["method"] in ("pure","v2_qwen","v2_closed") else P65
    p=root/"reports/runs"/(r["id"]+".json")
    return p if p.exists() else None
def source_paths(rows):
    ps=set()
    for r in rows:
        if r["method"] not in ("pure","v2_qwen","v2_closed","v3","v3_style"):continue
        p=receipt_for(r)
        if p is None:continue
        ps.add(p);w=read(p).get("worker",{})
        if not w.get("coding_receipt"):continue
        c=Path(w["coding_receipt"])
        if not c.exists():continue
        ps.add(c);d=read(c)
        if d.get("render_receipt") and Path(d["render_receipt"]).is_file():ps.add(Path(d["render_receipt"]))
        for q in d.get("attempts",[]):
            if q.get("validation") and Path(q["validation"]).is_file():ps.add(Path(q["validation"]))
    return sorted(ps)
def residual(total,*parts):
    z=sm(parts)
    return max(0.,total-z) if num(total) and num(z) and total-z>=-.05 else None
def historical(rows,b4):
    b4={r["pilot"]:r for r in b4};pure={r["pilot"]:r for r in rows if r["method"]=="pure"}
    result=[]
    for r in rows:
        method=r["method"]
        if method not in ("pure","v2_qwen","v2_closed","v3","v3_style"):continue
        p=receipt_for(r);w=read(p).get("worker",{}) if p else {};cpath=w.get("coding_receipt");c=read(cpath) if cpath and Path(cpath).exists() else {}
        source_s=(pure[r["pilot"]].get("h3_service_seconds") or pure[r["pilot"]].get("h3_seconds")) if method=="v3_style" else 0.
        z={"pilot":r["pilot"],"difficulty":r["difficulty"],"method":method,"generation_status":r["generation_status"],"historical_source":str(p) if p else None,"coding_receipt":cpath,"coding_status":c.get("status"),"source_pure_h3_s":source_s,"final_h3_service_s":r.get("h3_service_seconds"),"final_h3_generation_s":w.get("generation_seconds"),"final_h3_amortized_load_s":(r["h3_seconds"]-r["h3_service_seconds"]) if all(num(r.get(k)) for k in ("h3_seconds","h3_service_seconds")) else None,
            "coding_llm_critical_s":None,"proxy_cpu_wall_s":None,"gate_validation_s":None,"coding_other_s":None,"full_coding_wall_s":None,"known_pipeline_service_s":None,"token_input":None,"token_cached":None,"token_output":None,"token_reasoning":None,"token_coverage":{},"token_calls":None}
        if method=="pure":
            z.update(coding_status="NOT_REQUIRED",coding_llm_critical_s=0.,proxy_cpu_wall_s=0.,gate_validation_s=0.,coding_other_s=0.,full_coding_wall_s=0.,token_input=0,token_cached=0,token_output=0,token_reasoning=0,token_calls=0,validation_note="No coding, proxy or gate required for direct Pure H3")
        elif method.startswith("v2") and c:
            cost=c["model_cost"];ts=cost["tokens"];wall=c.get("coding_wall_seconds");llm=cost.get("model_seconds_sum")
            vpaths=sorted({a["validation"] for a in c.get("attempts",[]) if a.get("validation")})
            vtimes=[read(v).get("wall_seconds") if Path(v).exists() else None for v in vpaths]
            val=sm(vtimes);rp=c.get("render_receipt");render=read(rp).get("wall_seconds") if rp and Path(rp).exists() else None
            if c.get("status")!="PASS" and not vpaths:val=None
            z.update(coding_llm_critical_s=llm,gate_validation_s=val,proxy_cpu_wall_s=render,proxy_render_core_s=c.get("proxy_render_seconds"),coding_other_s=residual(wall,llm,val,render),full_coding_wall_s=wall,token_input=ts.get("input_tokens_known_sum"),token_cached=ts.get("cached_input_tokens_known_sum"),token_output=ts.get("output_tokens_known_sum"),token_reasoning=ts.get("reasoning_tokens_known_sum"),token_coverage={k:ts.get(k+"_known_turns") for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")},token_calls=cost.get("attempted_model_calls"),usage_reported_calls=cost.get("usage_reported_calls"),validation_note="Recorded v2 validation-attempt walls, final proxy render wall; visual model decision included in LLM; other/uninstrumented work residual; missing values stay NA")
        elif method in ("v3","v3_style"):
            # All these methods reused the exact frozen B4 candidates.
            b=b4.get(r["pilot"],{});wall=b.get("historic_coding_wall_s")
            for k in ("coding_llm_critical_s","gate_validation_s","aggregate_parallel_model_s","token_input","token_cached","token_output","token_reasoning","token_coverage","token_calls"):z[k]=b.get(k)
            render=b.get("historic_proxy_wall_s")
            z.update(full_coding_wall_s=wall,proxy_cpu_wall_s=render,proxy_render_core_s=c.get("render_seconds"),coding_other_s=residual(wall,z["coding_llm_critical_s"],z["gate_validation_s"],render),validation_note="B4 critical path (slowest parallel initial candidate + actual chosen repair); not aggregate GPU request wall")
        z["known_pipeline_service_s"]=sm([z["full_coding_wall_s"],source_s,z["final_h3_service_s"]])
        result.append(z)
    return result
COMPONENTS=("coding_llm_critical_s","proxy_cpu_wall_s","gate_validation_s","coding_other_s","source_pure_h3_s","final_h3_service_s","final_h3_generation_s","final_h3_amortized_load_s","known_pipeline_service_s")
def aggregate(rows):
    out=[]
    for subset in ("Medium","Hard","All"):
        for method in ("pure","v2_qwen","v2_closed","v3","v3_style","v32_final","cvm_qwen_medium"):
            rs=[r for r in rows if r["method"]==method and (subset=="All" or subset==r["difficulty"])]
            if not rs:continue
            z={"method":method,"subset":subset,"planned_rows":len(rs)}
            for k in COMPONENTS+("token_input","token_cached","token_output","token_reasoning"):
                vals=[r[k] for r in rs if num(r.get(k))];z[k+"_mean"]=statistics.mean(vals) if vals else None;z[k+"_n"]=len(vals)
            out.append(z)
    return out
def paired_means(paired):
    # Restrict compression/time ratios to paired, delivered/comparable cases.
    out={}
    for u,v,name in (("cvm_tokens_known","bam_tokens_known","coding_tokens_known"),("cvm_known_service_s","bam_known_service_s","pipeline_service_seconds")):
        pairs=[(r[u],r[v]) for r in paired if r["cvm_coding"]=="PASS" and (name=="coding_tokens_known" or r["cvm_video"]=="PASS") and num(r.get(u)) and num(r.get(v)) and r[v]>0]
        a=sum(x for x,y in pairs);b=sum(y for x,y in pairs)
        out[name]={"n":len(pairs),"cvm_mean":a/len(pairs) if pairs else None,"bam_mean":b/len(pairs) if pairs else None,"ratio_of_sums_cvm_over_bam":a/b if b else None}
    return out
def new_cvm_ledgers(jobs):
    calls=[];renders=[];audit=[]
    fields=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
    for j in jobs:
        jid=j["id"];base=X/"artifacts/coding"/jid/"turns";c=read(j["coding_receipt"]);raw=[]
        for p in sorted(base.rglob("model_receipt.json")):
            rec=read(p);use=rec.get("usage") or {};r={"pilot":j["pilot"],"job":jid,"turn":p.parts[-3] if p.parent.name.startswith("attempt_") else p.parent.name,"attempt":p.parent.name,"status":rec.get("status"),"receipt":str(p),"sha256":sha(p),"wall_seconds":rec.get("wall_seconds"),"finish_reason":rec.get("finish_reason"),"reasoning_basis":use.get("reasoning_count_basis"),"error":rec.get("error"),**{k:use.get(k) for k in fields}}
            calls.append(r);raw.append(r)
        unreceipted=[str(p) for p in sorted(base.glob("turn_*/attempt_*")) if p.is_dir() and not (p/"model_receipt.json").is_file()]
        m=c.get("model_cost",{});t=m.get("tokens",{})
        for k in fields:
            vals=[r[k] for r in raw if type(r.get(k))==int];expected=t.get(k+"_known_sum")
            if expected is not None:assert sum(vals)==expected,(jid,k,sum(vals),expected)
        if m.get("attempted_model_calls") is not None:assert len(raw)==m["attempted_model_calls"]
        audit.append({"pilot":j["pilot"],"calls_with_receipts":len(raw),"unreceipted_attempts":unreceipted,"known_sum_reconciled":True})
        for a in c.get("render_records",[]):renders.append({"pilot":j["pilot"],"job":jid,**a})
    return calls,renders,audit
def launch_windows():
    def row(stage,folder):
        rs=[read(p) for p in sorted(folder.glob("*.json"))]
        rs=[r for r in rs if r.get("started_at") and r.get("finished_at")]
        if not rs:return {"stage":stage,"launches":0}
        stamp=datetime.datetime.fromisoformat
        spent=[(r,(stamp(r["finished_at"])-stamp(r["started_at"])).total_seconds()) for r in rs]
        return {"stage":stage,"launches":len(rs),"first_launch":min(r["started_at"] for r in rs),"last_exit":max(r["finished_at"] for r in rs),"active_window_seconds":(max(stamp(r["finished_at"]) for r in rs)-min(stamp(r["started_at"]) for r in rs)).total_seconds(),"gpu_allocation_wall_seconds":sum(t for r,t in spent if r.get("card") is not None),"yielded_gpu_wall_seconds":sum(t for r,t in spent if r.get("card") is not None and r.get("status")=="YIELDED"),"failed_gpu_wall_seconds":sum(t for r,t in spent if r.get("card") is not None and r.get("status")=="FAIL"),"yielded_launches":sum(r.get("status")=="YIELDED" for r in rs),"failed_launches":sum(r.get("status")=="FAIL" for r in rs)}
    return [row("P8 new H3 and scoring",P8/"reports/launches"),row("P9 CVM coding",X/"reports/coding_launches"),row("P9 new H3 and scoring",X/"reports/launches")]
