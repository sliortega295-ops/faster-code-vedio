#!/usr/bin/env python3
"""A precise source-level limit of content-only sampling.

Two tasks share the same executable scene/time trace and rate floors but
designate different events as critical. The union of both requested
quotas is infeasible at the common budget. A policy that only sees the
same pixels (no contract) cannot choose a clock satisfying both. This
theorem is conditional on these sample minima, not learned renderer
performance. A prompt-aware visual scheduler remains an essential rival.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
from event_clock import Event
from overlap_clock import certify, schedule

def audit():
    rows = {}
    for name, a, b in [("A_critical",16,1),("B_critical",1,16),("both_critical",16,16)]:
        es=[Event(24,28,a,"A"), Event(84,88,b,"B")]
        c=certify(124,es,Fraction(4,5))
        row={"source_edges":c.source_edges,"local_rate_lower_bounds":c.lower,
             "constraints":c.edges,"min_budget":c.minimum,
             "critical_path":c.critical_path,
             "feasible":c.minimum<=124}
        if row["feasible"]:
            clk=schedule(c,es,124)
            row.update(render_edges=clk.render_edges, event_audit=clk.audit(es))
        else:
            try:schedule(c,es,124)
            except ValueError as e:row.update(rejected=str(e))
            else:raise AssertionError("Infeasible allocation admitted")
        rows[name]=row
    assert rows["A_critical"]["min_budget"]==rows["B_critical"]["min_budget"]==114
    assert rows["both_critical"]["min_budget"]==126
    assert len({tuple(r["source_edges"]) for r in rows.values()})==1
    assert len({tuple(r["local_rate_lower_bounds"]) for r in rows.values()})==1
    return {"status":"PASS_CONDITIONAL_SOURCE_CERTIFICATE",
            "native_budget":124,"rate_floor":"4/5","world_trace_policy":"identical hypothetical program, same source endpoint partition; only required sample quotas differ",
            "rows":rows,
            "claim":"Every clock satisfying both task-specific event-quota contracts would have to satisfy their union, whose exact minimum is 126 > 124. Therefore no single content-only clock can satisfy both; each separately admits a 124-bin schedule.",
            "limits":"No new GPU runs. Quotas and rate floor illustrative, not a calibrated renderer theorem. A prompt-conditioned pixel/VLM sampler can distinguish the tasks and must be tested. Same scene-action trace is a stipulated construction, not a new natural video measurement."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=Path(__file__).resolve().parents[1]/"reports/contract_blind_gap.json")
    a=p.parse_args();r=audit()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(r,indent=2)+"\n")
    print(r["status"], {k:(v["min_budget"],v["feasible"]) for k,v in r["rows"].items()})
