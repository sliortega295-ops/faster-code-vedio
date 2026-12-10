"""Only missing P5 VLM receipts; use P6-owned identical Qwen endpoint if needed.
No successful prior receipt is replaced."""
from pathlib import Path
import sys,os,json,concurrent.futures
p6=Path(__file__).resolve().parents[1];p5=p6.parent/"20261201-p5-video-first-holdout"
# Use exact P5 adapter and media code with its original project context.
sys.path.insert(0,str(p5/"scripts"))
import common,qwen_api
assert common.X==p5
qwen_api.endpoint=lambda:json.loads((p6/"configs/qwen_endpoint.json").read_text())
from vlm_follow import final,JOBS
def one(j):
    r=common.read(j["receipt"])
    if r["status"]!="PASS" or r.get("reused_pure"):return
    e=p5/"reports/evaluation"/(j["id"]+".json")
    if e.exists() and common.read(e).get("status")=="PASS":return
    final(j,r)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for f in concurrent.futures.as_completed([ex.submit(one,j) for j in JOBS]):f.result()
