from common import *
def main():
 pre=read(X/"reports/cpu_preflight.json");assert pre["status"]=="PASS"
 rows=read(X/"configs/coding_inputs.json");assert len(rows)==20
 tasks=[]
 for i,c in enumerate(ALLOWED):
  f=X/"configs/dynamic_groups"/f"replica_{i}.json";write(f,rows)
  tasks.append({"id":f"replica_{i}","preferred_card":c,"command":[str(X/"scripts/env.sh"),"qwen","python","-B",str(X/"scripts/p14_qwen_dynamic.py"),"--mode","coding","--version","v4.1","--group",str(f),"--card","@CARD@","--worker-id","@WORKER@"],"result":str(X/"reports/coding_groups_v4.1"/(f.stem+".json"))})
 write(X/"configs/phase1_v41_dynamic_tasks.json",tasks);print("DYNAMIC P14 QUEUE",len(rows),"cases,",len(tasks),"replica slots",flush=True)
if __name__=="__main__":main()
