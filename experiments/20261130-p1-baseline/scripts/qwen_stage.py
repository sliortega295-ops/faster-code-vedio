from common import *
from gpu_supervisor import snapshot,choose,ours
from eval_local import AXES,MODEL,evaluate_axis,api,CFG,VIEW_FPS
import argparse,signal,threading,concurrent.futures,fcntl,socket,secrets,sys

def available_runs():
    result=[]
    for p in sorted((X/"reports/runs").glob("*.json")):
        if ".attempt" in p.name: continue
        z=read(p)
        if z.get("status")=="PASS" and z.get("worker",{}).get("video"):
            result.append(z)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--follow",action="store_true")
    p.add_argument("--workers",type=int,default=4);p.add_argument("--only-job")
    a=p.parse_args()
    lock=(X/"logs/qwen_stage.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    done=X/"reports/generation_stage_done.json"
    def runs(): return [r for r in available_runs() if not a.only_job or a.only_job==r["id"]]
    def unfinished():
        for r in runs():
            for axis in AXES:
                j=X/"artifacts/evaluation"/r["id"]/f"{axis}.judgment.json"
                if not j.exists() or read(j).get("status")!="PASS": yield r,axis
    while not list(unfinished()):
        if not a.follow or done.exists():
            print("No unscored generated video; no server started",flush=True);return 0
        time.sleep(10)
    pre,cards=choose(1);c=cards[0];idx=c["index"];uuid=c["uuid"]
    # Only a private, loopback endpoint; pick a free port and never use other services.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    key=secrets.token_urlsafe(32)
    url=f"http://127.0.0.1:{port}"
    env=os.environ.copy();env.update(CUDA_DEVICE_ORDER="PCI_BUS_ID",CUDA_VISIBLE_DEVICES=str(idx),VLLM_API_KEY=key,VLLM_RPC_BASE_PATH="artifacts/tmp",VLLM_USE_FLASHINFER_SAMPLER="0",VLLM_HOST_IP="127.0.0.1")
    for name in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_PORT","MASTER_ADDR"): env.pop(name,None)
    prior=list((X/"reports").glob("qwen_server_attempt*.json"))
    serial=max([int(x.stem.split("attempt")[1]) for x in prior]+[0])+1
    rec_path=X/"reports"/f"qwen_server_attempt{serial}.json"
    latest=X/"reports/qwen_server.json"
    log=X/"logs"/f"qwen_server_attempt{serial}.log"
    samples=X/"logs"/f"qwen_server_attempt{serial}.gpu.jsonl"
    command=[sys.executable,str(X/"scripts/vllm_cli.py"),"serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(port),
        "--served-model-name",MODEL,"--tensor-parallel-size","1","--gpu-memory-utilization","0.88",
        "--max-model-len","65536","--max-num-seqs",str(a.workers),"--max-num-batched-tokens","16384",
        "--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling",
        "--limit-mm-per-prompt",json.dumps({"image":30,"video":2}),
        "--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2"]
    rec={"attempt":serial,"status":"RUNNING","preflight":pre,"gpu_ids":[idx],"gpu_uuid":uuid,"port":port,
        "command":command,"model_path":str(D/"models/Qwen3.8-27B"),"model":MODEL,"video_requested_fps":VIEW_FPS,"log":str(log),
        "gpu_samples":str(samples),"started_at":now(),"worker_concurrency":a.workers,"rpc_base_path_relative_to_p1":"artifacts/tmp","flashinfer_sampler":False}
    write(rec_path,rec);write(latest,rec)
    start=time.perf_counter();dead=threading.Event();monitor_stop=threading.Event()
    peak=[0];conflicts=[];seen=set();proc=None;mt=None;pool=None
    def belongs(pid):
        if not proc: return False
        if ours(pid,proc.pid): return True
        # Recognize actual multiprocessing descendants if their launcher changed group.
        for _ in range(30):
            if pid==proc.pid: return True
            try:
                s=Path(f"/proc/{pid}/status").read_text()
                pp=int(next(line.split()[1] for line in s.splitlines() if line.startswith("PPid:")))
            except (FileNotFoundError,PermissionError,StopIteration,ValueError): return False
            if pp<=1 or pp==pid: return False
            pid=pp
        return False
    def monitor():
        try:
            with samples.open("w") as f:
                while not monitor_stop.is_set():
                    s=snapshot();rows=[r for r in s["gpus"] if r["uuid"]==uuid]
                    apps=[r for r in s["compute_apps"] if r["uuid"]==uuid]
                    for z in rows: peak[0]=max(peak[0],z["used_mib"])
                    for v in apps:
                        if belongs(v["pid"]): seen.add(v["pid"])
                    nonown=[v for v in apps if v["pid"] not in seen and Path(f"/proc/{v['pid']}").exists()]
                    f.write(json.dumps({"at":s["at"],"gpus":rows,"compute_apps":apps})+"\n");f.flush()
                    if nonown:
                        conflicts.extend(nonown)
                        print(now(),"Foreign process appeared on evaluated GPU; stopping our Qwen server",nonown,flush=True)
                        dead.set()
                        try: os.killpg(proc.pid,signal.SIGTERM)
                        except ProcessLookupError: pass
                        return
                    if proc.poll() is not None:
                        dead.set();return
                    monitor_stop.wait(1.5)
        except Exception as e:
            rec["monitor_error"]=record_error(e);dead.set()
    def on_signal(sig,frame): raise KeyboardInterrupt(f"signal {sig}")
    signal.signal(signal.SIGTERM,on_signal);signal.signal(signal.SIGHUP,on_signal)
    complete=[];submitted=set()
    try:
        with log.open("w") as lf:
            proc=subprocess.Popen(command,cwd=X,env=env,stdout=lf,stderr=subprocess.STDOUT,start_new_session=True)
        rec["server_pid"]=proc.pid;write(rec_path,rec);write(latest,rec)
        print(now(),"Qwen launch",f"GPU {idx}",f"port {port}",f"PID {proc.pid}",flush=True)
        mt=threading.Thread(target=monitor,daemon=True);mt.start()
        while True:
            if proc.poll() is not None or dead.is_set(): raise RuntimeError(f"vLLM exited during startup (returncode {proc.poll()}); {log}")
            if time.perf_counter()-start>900: raise TimeoutError("vLLM startup exceeded 900 seconds")
            try:
                m=api(url+"/v1/models",key,timeout=3)
                if m["http_status"]==200 and any(q["id"]==MODEL for q in m["body"]["data"]): break
            except (OSError,ValueError,KeyError): pass
            time.sleep(2)
        rec["startup_seconds"]=time.perf_counter()-start
        rec["ready_at"]=now();rec["models_endpoint"]=m["body"]
        write(rec_path,rec);write(latest,rec)
        print(now(),"Qwen ready",rec["startup_seconds"],flush=True)
        pool=concurrent.futures.ThreadPoolExecutor(max_workers=a.workers)
        pending={}
        while True:
            if dead.is_set() or proc.poll() is not None: raise RuntimeError(f"vLLM server stopped prematurely; {log}")
            for r,axis in list(unfinished()):
                k=(r["id"],axis)
                if k in submitted: continue
                if len(pending)>=a.workers: break
                submitted.add(k)
                pending[pool.submit(evaluate_axis,r,axis,url,key)]=k
            if pending:
                finished,_=concurrent.futures.wait(pending,timeout=3,return_when=concurrent.futures.FIRST_COMPLETED)
                for f in finished:
                    k=pending.pop(f);v=f.result();complete.append({"job":k[0],"axis":k[1],"status":v["status"],
                        "score":v.get("score"),"error":v.get("error",{}).get("message")})
            else:
                if not a.follow or done.exists(): break
                time.sleep(5)
        rec["status"]="PASS" if all(z["status"]=="PASS" for z in complete) else "PARTIAL"
    except BaseException as e:
        rec["status"]="FAIL";rec["error"]=record_error(e);print(rec["error"]["traceback"],flush=True)
    finally:
        # Always stop the service that this supervisor actually created.
        if proc:
            try: os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            try: proc.wait(timeout=25)
            except subprocess.TimeoutExpired:
                try: os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                proc.wait(timeout=10)
            for _ in range(15):
                s=snapshot()
                lingering=[v["pid"] for v in s["compute_apps"] if v["uuid"]==uuid and (belongs(v["pid"]) or (v["pid"] in seen and ours(v["pid"],proc.pid)))]
                if not lingering: break
                time.sleep(1)
            if lingering:
                try: os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                time.sleep(2)
            rec["server_returncode"]=proc.poll()
        monitor_stop.set()
        if mt: mt.join(timeout=5)
        if pool: pool.shutdown(wait=True,cancel_futures=True)
        post=snapshot()
        remain=[v for v in post["compute_apps"] if v["uuid"]==uuid and (belongs(v["pid"]) or (proc and v["pid"] in seen and ours(v["pid"],proc.pid)))]
        rec.update(postflight=post,own_gpu_processes_remaining=remain,peak_vram_mib_sampled=peak[0],foreign_process_conflicts=conflicts,
                   completed_requests=complete,finished_at=now(),process_wall_seconds=time.perf_counter()-start)
        if remain: rec["status"]="FAIL"
        write(rec_path,rec);write(latest,rec)
        print(now(),"Qwen stage ended",rec["status"],"requests",len(complete),"remaining own GPU processes",remain,flush=True)
    return int(rec["status"]!="PASS")
if __name__=="__main__": raise SystemExit(main())

