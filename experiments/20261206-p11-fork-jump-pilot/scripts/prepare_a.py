from common import *
m=read(X/"configs/p11_manifest.json");assert len(m["cases"])==6
tasks=[dict(id=c["id"],preferred_card=c["preferred_card"],command=[str(X/"scripts/env.sh"),"cvm","python","-B",str(X/"scripts/fork_worker.py"),"--card","@CARD@","--case",c["id"]],result=str(X/"reports/part_a"/(c["id"]+".json"))) for c in m["cases"]]
write(X/"configs/part_a_tasks.json",tasks)
