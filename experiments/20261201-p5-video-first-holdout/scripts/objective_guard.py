from common import *
from perf_h3 import guarded
import argparse
p=argparse.ArgumentParser();p.add_argument("--card",type=int,required=True);p.add_argument("--smoke",action="store_true");a=p.parse_args()
cmd=["bash","scripts/p4_env.sh","cvm","python","scripts/objective_worker.py","--card",str(a.card)]
if a.smoke:cmd.append("--smoke")
r=guarded(cmd,a.card,X/"logs"/("objective_smoke.log" if a.smoke else "objective_worker.log"))
write(X/"reports"/("objective_smoke_guard.json" if a.smoke else "objective_guard.json"),r)
raise SystemExit(r["returncode"])
