from p15_common import *
from gpu_supervisor import snapshot,idle,ours,stop_child
import argparse,signal,fcntl
from collections import deque

def env_for(idx):
    v=os.environ.copy();v["CUDA_DEVICE_ORDER"]="PCI_BUS_ID";v["CUDA_VISIBLE_DEVICES"]=str(idx)
    for k in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_ADDR","MASTER_PORT"):v.pop(k,None)
    return v
def all_eval_pass():
    from pathlib import Path
    for j in jobs15():
        p=X/"artifacts/evaluation"/j["id"]
        for a in ("Structure","Style","Quality","prompt_anchored_structure"):
            f=p/f"{a}.judgment.json"
            if not f.exists() or read(f).get("status")!="PASS":return False
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument("--eval-only",action="store_true");a=p.parse_args()
    prepare_dirs();proto=read(C15/"protocol.json");assert proto["status"]=="PASS"
    lock=(L15/"controller.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    marker=R15/"generation_done.json"
    specs=list(jobs15())
    def current(j):
        path=R15/(j["id"]+".json")
        return read(path) if path.exists() else {"status":"NOT_RUN"}
    queue=deque([] if a.eval_only else [j for j in specs if current(j)["status"]!="PASS"])
    if a.eval_only:assert all(current(j)["status"]=="PASS" for j in specs)
    write(marker,{"done":False,"started_at":now()})
    running={};qwen=None;qwen_started=False;qwen_exit=None;fatal=False;start=time.perf_counter()
    receipt={"status":"RUNNING","started_at":now(),"initial_gpu_snapshot":snapshot(),"events":[],"mode":"one Turbo video process per idle H200; one resident Qwen GPU, dynamic dispatch"}
    controller=R15/"controller.json"
    def event(msg,**data):
        line={"at":now(),"event":msg,**data};receipt["events"].append(line);write(controller,receipt)
        print(line,flush=True)
    def free():
        s=snapshot();occupied=set(running)
        if qwen is not None and qwen["proc"].poll() is None:occupied.add(qwen["gpu"])
        return s,[r for r in idle(s) if r["index"] not in occupied]
    def launch_qwen(c,pre):
        nonlocal qwen_started,qwen
        idx=c["index"];attempt=len(list(L15.glob("qwen_stage_launch*.log")))+1
        log=L15/f"qwen_stage_launch{attempt}.log"
        cmd=["bash",str(X/"scripts/p1_env.sh"),"qwen","python",str(X/"scripts/p15_qwen_worker.py"),"--follow","--workers","4","--gpu-id",str(idx)]
        with log.open("w") as f:
            proc=subprocess.Popen(cmd,env=env_for(idx),cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        qwen={"proc":proc,"gpu":idx,"log":str(log),"uuid":c["uuid"]};qwen_started=True
        event("qwen_launch",gpu=idx,pid=proc.pid,log=str(log),preflight=pre)
    def launch(j,c,pre):
        idx=c["index"];jid=j["id"]
        n=max([int(p.name.split(".attempt")[1].split(".")[0]) for p in R15.glob(f"{jid}.attempt*.json")]+[0])+1
        prefix=f"{jid}.attempt{n}"
        worker=R15/f"{prefix}.worker.json";dest=R15/f"{prefix}.json";latest=R15/f"{jid}.json"
        base=P15/"videos"/j["case"];base.mkdir(parents=True,exist_ok=True)
        out=base/f"keep{j['keep']}.mp4"
        if out.exists():out=base/f"keep{j['keep']}-attempt{n}.mp4"
        log=L15/f"{prefix}.log";samples=L15/f"{prefix}.gpu.jsonl"
        cmd=["bash",str(X/"scripts/p1_env.sh"),"cvm","python",str(X/"scripts/p15_turbo_worker.py"),"--case",j["case"],"--keep-steps",str(j["keep"]),"--seed","42","--output",str(out),"--receipt",str(worker)]
        result={**j,"attempt":n,"status":"RUNNING","gpu_ids":[idx],"gpu_count":1,"gpu_uuid":c["uuid"],"preflight":pre,
                "command":cmd,"logs":str(log),"gpu_samples":str(samples),"started_at":now()}
        with log.open("w") as f:proc=subprocess.Popen(cmd,env=env_for(idx),cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        result["worker_pid"]=proc.pid;write(dest,result);write(latest,result)
        running[idx]={"job":j,"proc":proc,"result":result,"dest":dest,"latest":latest,"worker":worker,
                      "samples":samples.open("w"),"start":time.perf_counter(),"peak":0,"n":0,"collisions":[]}
        event("turbo_launch",job=jid,gpu=idx,pid=proc.pid,attempt=n)
    def reap(idx,entry,s):
        nonlocal fatal
        j=entry["job"];r=entry["result"];p=entry["proc"];r["returncode"]=p.wait();entry["samples"].close()
        r.update(finished_at=now(),process_wall_seconds=time.perf_counter()-entry["start"],
             peak_vram_mib_max_card=entry["peak"],peak_vram_mib_simultaneous_sum=entry["peak"],gpu_sample_count=entry["n"],
             foreign_process_conflicts=entry["collisions"],postflight=s)
        if entry["worker"].exists():r["worker"]=read(entry["worker"])
        remain=[x for x in s["compute_apps"] if x["uuid"]==r["gpu_uuid"] and ours(x["pid"],p.pid)]
        if remain:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            time.sleep(2);s=snapshot();remain=[x for x in s["compute_apps"] if x["uuid"]==r["gpu_uuid"] and ours(x["pid"],p.pid)]
        r["own_gpu_processes_remaining"]=remain
        r["status"]="PASS" if r["returncode"]==0 and r.get("worker",{}).get("status")=="PASS" and not entry["collisions"] and not remain else "FAIL"
        write(entry["dest"],r);write(entry["latest"],r);del running[idx]
        event("turbo_finished",job=j["id"],gpu=idx,status=r["status"],seconds=r["process_wall_seconds"],peak_mib=entry["peak"],
              remaining=remain,error=r.get("worker",{}).get("error",{}).get("message"))
        if r["status"]!="PASS":
            if entry["collisions"] and not remain:queue.appendleft(j)
            else:fatal=True
    def signal_handler(sig,frame):raise KeyboardInterrupt(f"signal {sig}")
    signal.signal(signal.SIGTERM,signal_handler);signal.signal(signal.SIGHUP,signal_handler)
    try:
        event("start",pending=[j["id"] for j in queue])
        while True:
            s=snapshot()
            for idx,entry in list(running.items()):
                r=entry["result"];p=entry["proc"]
                rows=[g for g in s["gpus"] if g["uuid"]==r["gpu_uuid"]];apps=[v for v in s["compute_apps"] if v["uuid"]==r["gpu_uuid"]]
                entry["samples"].write(json.dumps({"at":s["at"],"gpus":rows,"compute_apps":apps})+"\n");entry["samples"].flush();entry["n"]+=1
                entry["peak"]=max(entry["peak"],max([g["used_mib"] for g in rows]+[0]))
                if p.poll() is None:
                    foreign=[v for v in apps if not ours(v["pid"],p.pid)]
                    if foreign:
                        entry["collisions"]=foreign
                        event("foreign_gpu_process_stop_own_job",job=r["id"],gpu=idx,foreign=foreign)
                        stop_child(p)
                if p.poll() is not None:reap(idx,entry,snapshot())
            if qwen is not None and qwen["proc"].poll() is not None:
                qwen_exit=qwen["proc"].returncode
                event("qwen_worker_finished",gpu=qwen["gpu"],returncode=qwen_exit,log=qwen["log"])
                qwen=None
            gen_finished=(not queue or fatal) and not running
            if gen_finished and not read(marker).get("done",False):
                write(marker,{"done":True,"at":now(),"generation_status":{j["id"]:current(j)["status"] for j in specs}})
                event("generation_finished",all_pass=all(current(j)["status"]=="PASS" for j in specs))
            if not qwen_started and not all_eval_pass():
                pre,slots=free()
                # If one idle card is all we have, reserve it for generation
                # until another appears or generation is complete.
                if slots and (len(slots)>=2 or running or gen_finished):
                    launch_qwen(slots[-1],pre)
            # Re-read nvidia-smi immediately before each independent allocation.
            while queue and not fatal:
                pre,slots=free()
                if not slots:break
                launch(queue.popleft(),slots[0],pre)
            gen_finished=(not queue or fatal) and not running
            if gen_finished and read(marker).get("done",False):
                if qwen is None and (qwen_started or all_eval_pass() or (fatal and not available_runs15())):break
            if not running and queue and not fatal and qwen is None:
                print(now(),"waiting for genuinely idle H200",flush=True)
            time.sleep(1.2)
        receipt["status"]="PASS" if all(current(j)["status"]=="PASS" for j in specs) and all_eval_pass() and qwen_exit in (None,0) else "PARTIAL"
    except BaseException as e:
        receipt["status"]="FAIL";receipt["error"]=record_error(e);print(receipt["error"]["traceback"],flush=True)
    finally:
        for idx,entry in list(running.items()):
            stop_child(entry["proc"]);reap(idx,entry,snapshot())
        if qwen is not None and qwen["proc"].poll() is None:
            try:os.killpg(qwen["proc"].pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:qwen["proc"].wait(timeout=50)
            except subprocess.TimeoutExpired:stop_child(qwen["proc"])
        receipt.update(finished_at=now(),wall_seconds=time.perf_counter()-start,final_gpu_snapshot=snapshot(),
                       generation_status={j["id"]:current(j)["status"] for j in specs},evaluation_all_pass=all_eval_pass())
        write(controller,receipt)
        print(now(),"P1.5 controller",receipt["status"],flush=True)
    return int(receipt["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())

