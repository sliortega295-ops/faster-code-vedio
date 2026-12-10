"""Retry only terminal transport failures; no reselection or valid score replacement."""
from evaluate_p3 import *
import argparse
p=argparse.ArgumentParser();p.add_argument("ids",nargs="+");a=p.parse_args()
jobs={j["id"]:j for j in read(X/"configs/render_jobs.json")}
def run(id):
 j=jobs[id];r=read(X/"reports/runs"/(id+".json"));e=read(X/"reports/evaluation"/(id+".json"))
 assert r["status"]=="PASS" and e["status"]=="FAIL",(id,r["status"],e["status"])
 return eval_run(j,r)
with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,len(a.ids))) as pool:list(pool.map(run,a.ids))
