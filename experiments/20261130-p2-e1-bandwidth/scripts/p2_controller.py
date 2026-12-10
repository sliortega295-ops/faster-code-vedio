from common import *
from p2_jobs import specs,current,ready,run_path,available_runs,eval_pass
from gpu_helpers import snapshot,idle,ours,stop_child
import signal,fcntl,argparse,collections

def env_for(idx):
    e=os.environ.copy();e.update(CUDA_DEVICE_ORDER="PCI_BUS_ID",CUDA_VISIBLE_DEVICES=str(idx))
    for k in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_ADDR","MASTER_PORT"):e.pop(k,None)
    return e
def main():
    p=argparse.ArgumentParser();p.add_argument("--eval-only",action="store_true");p.add_argument("--qwen-workers",type=int,default=12)
    a=p.parse_args();lock=(X/"logs/gpu_controller.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    jobs=specs();pending=[] if a.eval_only else [j for j in jobs if current(j)["status"]!="PASS"]
    if a.eval_only:assert all(current(j)["status"]=="PASS" for j in jobs)
    marker=X/"reports/generation_done.json";write(marker,{"done":False,"started_at":now()})
    running={};qwen=None;qwen_attempts=0;qwen_workers=a.qwen_workers;qwen_rc=None;failed=[];start=time.perf_counter()
    controller=X/"reports/gpu_controller.json";rec={"status":"RUNNING","started_at":now(),"events":[],"initial_gpu_snapshot":snapshot()}
    def event(msg,**kw):
        e={"at":now(),"event":msg,**kw};rec["events"].append(e);write(controller,rec);print(e,flush=True)
    def all_eval():return all(current(j)["status"]=="PASS" and eval_pass(j) for j in jobs)
    def free():
        s=snapshot();used=set(running)
        if qwen and qwen["proc"].poll() is None:used.add(qwen["gpu"])
        return s,[g for g in idle(s) if g["index"] not in used]
    def launch_qwen(c,pre):
        nonlocal qwen_attempts,qwen
        qwen_attempts+=1;idx=c["index"];serial=len(list((X/"logs").glob("qwen_launch*.log")))+1
        log=X/"logs"/f"qwen_launch{serial}.log"
        cmd=["bash",str(X/"scripts/p2_env.sh"),"qwen","python",str(X/"scripts/p2_qwen_worker.py"),"--follow","--workers",str(qwen_workers),"--gpu-id",str(idx)]
        with log.open("w") as f:proc=subprocess.Popen(cmd,env=env_for(idx),cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        qwen={"proc":proc,"gpu":idx,"log":str(log),"uuid":c["uuid"]}
        event("qwen_launch",gpu=idx,pid=proc.pid,workers=qwen_workers,log=str(log),preflight=pre)
    def launch(j,c,pre):
        idx=c["index"];jid=j["id"];rd=X/"reports/runs"
        n=max([int(q.name.split(".attempt")[1].split(".")[0]) for q in rd.glob(f"{jid}.attempt*.json")]+[0])+1
        stem=f"{jid}.attempt{n}";worker=rd/f"{stem}.worker.json";dest=rd/f"{stem}.json";latest=run_path(j)
        out=Path(j["output"]);out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists():out=out.with_name(f"candidate-attempt{n}.mp4")
        log=X/"logs"/f"{stem}.log";sample=X/"logs"/f"{stem}.gpu.jsonl"
        envname="cvm" if j["type"]=="h3" else "edenlive";worker_script="p2_h3_worker.py" if j["type"]=="h3" else "p2_eden_worker.py"
        cmd=["bash",str(X/"scripts/p2_env.sh"),envname,"python",str(X/"scripts"/worker_script),"--job",str(X/"configs/jobs"/(jid+".json")),"--output",str(out),"--receipt",str(worker)]
        r={**j,"attempt":n,"status":"RUNNING","gpu_count":1,"gpu_ids":[idx],"gpu_uuid":c["uuid"],"preflight":pre,"command":cmd,"logs":str(log),"gpu_samples":str(sample),"started_at":now()}
        with log.open("w") as f:p=subprocess.Popen(cmd,env=env_for(idx),cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        r["worker_pid"]=p.pid;write(dest,r);write(latest,r)
        running[idx]={"job":j,"proc":p,"r":r,"dest":dest,"latest":latest,"worker":worker,"file":sample.open("w"),"start":time.perf_counter(),"peak":0,"samples":0,"collision":[]}
        event("generation_launch",job=jid,gpu=idx,pid=p.pid,attempt=n)
    def reap(idx,e,s):
        r=e["r"];p=e["proc"];r["returncode"]=p.wait();e["file"].close()
        r.update(finished_at=now(),process_wall_seconds=time.perf_counter()-e["start"],peak_vram_mib_max_card=e["peak"],
                 peak_vram_mib_simultaneous_sum=e["peak"],gpu_sample_count=e["samples"],foreign_process_conflicts=e["collision"],postflight=s)
        if e["worker"].exists():r["worker"]=read(e["worker"])
        remain=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"] and ours(v["pid"],p.pid)]
        if remain:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            time.sleep(2);s=snapshot();remain=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"] and ours(v["pid"],p.pid)]
        r["own_gpu_processes_remaining"]=remain
        r["status"]="PASS" if r["returncode"]==0 and r.get("worker",{}).get("status")=="PASS" and not e["collision"] and not remain else "FAIL"
        write(e["dest"],r);write(e["latest"],r);del running[idx]
        event("generation_finished",job=r["id"],gpu=idx,status=r["status"],seconds=r["process_wall_seconds"],peak_mib=e["peak"],
              error=r.get("worker",{}).get("error",{}).get("message"),remaining=remain)
        if r["status"]!="PASS":
            if e["collision"] and not remain:pending.insert(0,e["job"])
            else:failed.append(r["id"])
    def on_signal(sig,frame):raise KeyboardInterrupt(f"signal {sig}")
    signal.signal(signal.SIGTERM,on_signal);signal.signal(signal.SIGHUP,on_signal)
    last_wait=0
    try:
        event("start",pending=len(pending),qwen_workers=qwen_workers)
        while True:
            s=snapshot()
            for idx,e in list(running.items()):
                p=e["proc"];r=e["r"];rows=[g for g in s["gpus"] if g["uuid"]==r["gpu_uuid"]];apps=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"]]
                e["file"].write(json.dumps({"at":s["at"],"gpus":rows,"compute_apps":apps})+"\n");e["file"].flush();e["samples"]+=1
                e["peak"]=max(e["peak"],max([g["used_mib"] for g in rows]+[0]))
                if p.poll() is None:
                    foreign=[v for v in apps if not ours(v["pid"],p.pid)]
                    if foreign:
                        e["collision"]=foreign;event("foreign_process_stop_own",job=r["id"],gpu=idx,foreign=foreign);stop_child(p)
                if p.poll() is not None:reap(idx,e,snapshot())
            if qwen and qwen["proc"].poll() is not None:
                qwen_rc=qwen["proc"].returncode
                event("qwen_exit",gpu=qwen["gpu"],returncode=qwen_rc,log=qwen["log"])
                if qwen_rc and qwen_workers>4:qwen_workers=8 if qwen_workers>8 else 4
                qwen=None
            finished=not pending and not running
            if finished and not read(marker).get("done"):
                write(marker,{"done":True,"at":now(),"generation_status":{j["id"]:current(j)["status"] for j in jobs}})
                event("all_generation_terminal",pass_count=sum(current(j)["status"]=="PASS" for j in jobs),failed=failed)
            if qwen is None and qwen_attempts<3 and not all_eval():
                pre,slots=free()
                if slots and (len(slots)>=2 or running or finished):
                    launch_qwen(slots[-1],pre)
            while pending:
                j=next((j for j in pending if ready(j)),None)
                if j is None:break
                pre,slots=free()
                if not slots:break
                pending.remove(j);launch(j,slots[0],pre)
            if not pending and not running and read(marker).get("done"):
                if qwen is None:
                    if all_eval() or qwen_attempts>=3 or (qwen_rc==0 and failed):break
            if time.perf_counter()-last_wait>60:
                print(now(),"progress",f"pending={len(pending)} ready={sum(ready(j) for j in pending)} active={len(running)} gen_pass={sum(current(j)['status']=='PASS' for j in jobs)} failed={len(failed)}",flush=True);last_wait=time.perf_counter()
            time.sleep(1.2)
        rec["status"]="PASS" if all_eval() else "PARTIAL"
    except BaseException as e:
        rec["status"]="FAIL";rec["error"]=record_error(e);print(rec["error"]["traceback"],flush=True)
    finally:
        for idx,e in list(running.items()):stop_child(e["proc"]);reap(idx,e,snapshot())
        if qwen and qwen["proc"].poll() is None:
            try:os.killpg(qwen["proc"].pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:qwen["proc"].wait(timeout=50)
            except subprocess.TimeoutExpired:stop_child(qwen["proc"])
        rec.update(finished_at=now(),wall_seconds=time.perf_counter()-start,final_gpu_snapshot=snapshot(),
                   generation_status={j["id"]:current(j)["status"] for j in jobs},eval_all_pass=all_eval())
        write(controller,rec);print(now(),"P2 GPU controller",rec["status"],flush=True)
    return int(rec["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())

