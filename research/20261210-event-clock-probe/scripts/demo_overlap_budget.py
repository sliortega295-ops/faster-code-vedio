#!/usr/bin/env python3
import json
from pathlib import Path
from dataclasses import asdict
from fractions import Fraction
from event_clock import Event
from overlap_clock import certify,schedule
cases=[
 ('overlap_pair',124,[Event(60,64,16,'contact'),Event(62,66,16,'state')],Fraction(4,5)),
 ('separated_pair',124,[Event(45,49,16,'contact'),Event(80,84,16,'state')],Fraction(4,5)),
 ('three_brief_events_strict_rate',124,[Event(30,32,16,'one'),Event(60,62,16,'two'),Event(90,92,16,'three')],Fraction(9,10)),
 ('sparse_low_motion',124,[Event(60,62,16,'contact')],Fraction(1,2))]
rows=[]
for name,n,es,f in cases:
 c=certify(n,es,f)
 row={'name':name,'source_frames':n,'rate_floor':str(f),'events':[asdict(e) for e in es],
      'minimum_sample_budget':c.minimum,'critical_path':c.critical_path,'original_budget_feasible':c.minimum<=n}
 if c.minimum<=n:
  clock=schedule(c,es,n);row['fixed_budget_clock']=asdict(clock);row['verified_events']=clock.audit(es)
 rows.append(row)
 print(name,c.minimum,row['original_budget_feasible'])
out=Path(__file__).resolve().parents[1]/"reports/overlap_budget_certificate.json"
out.write_text(json.dumps({'status':'PASS_CPU_EXACT_INTERVAL_CERTIFICATE','scope':'sample coverage lower bound given selected quotas and rate floors; not video model guarantees','examples':rows},indent=2)+'\n')
