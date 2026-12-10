from common import *
import argparse,signal,fcntl
from collections import defaultdict

def snapshot():
    args=["nvidia-smi","--query-gpu=index,uuid,memory.used,utilization.gpu","--format=csv,noheader,nounits"]
    rows=[]
    for line in subprocess.check_output(args,text=True).splitlines():
        v=[s.strip() for s in line.split(",")]
        if len(v)!=4: continue
        rows.append(dict(index=int(v[0]),uuid=v[1],used_mib=int(v[2]),util_pct=int(v[3])))
    apps=[]
    args=["nvidia-smi","--query-compute-apps=gpu_uuid,pid,used_gpu_memory","--format=csv,noheader,nounits"]
    for line in subprocess.check_output(args,text=True).splitlines():
        v=[s.strip() for s in line.split(",")]
        if len(v)==3:
            apps.append(dict(uuid=v[0],pid=int(v[1]),used_mib=int(v[2]) if v[2].isdigit() else None))
    return {"at":now(),"gpus":rows,"compute_apps":apps}

def idle(s):
    used={p["uuid"] for p in s["compute_apps"]}
    return [r for r in s["gpus"] if not r["used_mib"] and not r["util_pct"] and r["uuid"] not in used]

def choose(max_cards):
    while True:
        a=snapshot()
        cards=idle(a)
        if not cards:
            print(now(),"No idle GPU; waiting for shared GPU",flush=True)
            time.sleep(20);continue
        sel=cards[:max_cards]
        b=snapshot()
        available={r["index"] for r in idle(b)}
        if not all(r["index"] in available for r in sel): continue
        # When two cards become idle between samples, use both for H3.
        sel=idle(b)[:max_cards]
        return b,sel

def ours(pid,group):
    try: return os.getpgid(pid)==group
    except ProcessLookupError: return False
    except PermissionError: return False

def stop_child(proc):
    if proc.poll() is None:
        try: os.killpg(proc.pid,signal.SIGTERM)
        except ProcessLookupError: pass
        try: proc.wait(timeout=25)
        except subprocess.TimeoutExpired:
            try: os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            proc.wait()

def jobs():
    for case in CASES:
        for keep in (0,5): yield {"type":"h3","case":case,"keep":keep,"id":f"h3__{case}__keep{keep}"}
    for case in CASES: yield {"type":"edenlive","case":case,"id":f"edenlive__{case}"}

def run(job):
    family=job["type"];case=job["case"];jid=job["id"]
    rd=X/"reports/runs";rd.mkdir(exist_ok=True)
    latest=rd/f"{jid}.json"
    if latest.exists() and read(latest).get("status")=="PASS":
        print("skip already valid",jid,flush=True)
        return True
    n=max([int(p.name.split(".attempt")[1].split(".")[0]) for p in rd.glob(f"{jid}.attempt*.json")]+[0])+1
    prefix=f"{jid}.attempt{n}"
    dest=rd/f"{prefix}.json";wr=rd/f"{prefix}.worker.json"
    pre,cards=choose(2 if family=="h3" else 1)
    ids=[x["index"] for x in cards];uuids={x["uuid"] for x in cards}
    env=os.environ.copy()
    env["CUDA_DEVICE_ORDER"]="PCI_BUS_ID"
    env["CUDA_VISIBLE_DEVICES"]=",".join(map(str,ids))
    for k in ("RANK","WORLD_SIZE","LOCAL_RANK","MASTER_PORT","MASTER_ADDR"): env.pop(k,None)
    cmd=["bash",str(X/"scripts/p1_env.sh"),"cvm" if family=="h3" else "edenlive","python",str(X/"scripts"/("h3_worker.py" if family=="h3" else "eden_worker.py")),"--case",case,"--receipt",str(wr)]
    if family=="h3":
        out=X/"artifacts/h3"/case/f"keep{job['keep']}.mp4"
        if out.exists(): out=out.with_name(f"keep{job['keep']}-attempt{n}.mp4")
        cmd+=["--keep-steps",str(job["keep"]),"--seed","42","--text-device","cuda:1" if len(ids)==2 else "cuda:0",
              "--generation-device","cuda:0","--output",str(out)]
    else:
        out=X/"artifacts/edenlive"/case
        if out.exists() and any(out.iterdir()): out=out.with_name(f"{case}-attempt{n}")
        cmd+=["--output-dir",str(out)]
    log=X/"logs"/f"{prefix}.log";samples=X/"logs"/f"{prefix}.gpu.jsonl"
    result={**job,"attempt":n,"status":"RUNNING","preflight":pre,"gpu_ids":ids,"gpu_uuids":[c["uuid"] for c in cards],
            "gpu_count":len(cards),"command":cmd,"logs":str(log),"gpu_samples":str(samples),"started_at":now()}
    write(dest,result);write(latest,result)
    print(now(),"launch",jid,"GPU",ids,"attempt",n,flush=True)
    peaks={i:0 for i in ids};peak_sum=0;count=0;collisions=[]
    clock=time.perf_counter()
    proc=None
    try:
        with log.open("w") as lf, samples.open("w") as sf:
            proc=subprocess.Popen(cmd,cwd=X,env=env,stdout=lf,stderr=subprocess.STDOUT,start_new_session=True)
            result["worker_pid"]=proc.pid
            write(dest,result);write(latest,result)
            while proc.poll() is None:
                s=snapshot()
                rows=[v for v in s["gpus"] if v["uuid"] in uuids]
                apps=[v for v in s["compute_apps"] if v["uuid"] in uuids]
                collisions=[v for v in apps if not ours(v["pid"],proc.pid) and Path(f"/proc/{v['pid']}").exists()]
                sf.write(json.dumps({"at":s["at"],"gpus":rows,"compute_apps":apps})+"\n");sf.flush()
                count+=1
                for v in rows: peaks[v["index"]]=max(peaks[v["index"]],v["used_mib"])
                peak_sum=max(peak_sum,sum(v["used_mib"] for v in rows))
                if collisions:
                    print(now(),"Another process entered a selected GPU; releasing own job",jid,collisions,flush=True)
                    stop_child(proc)
                    break
                try: proc.wait(timeout=1.0)
                except subprocess.TimeoutExpired: pass
            result["returncode"]=proc.wait()
    except BaseException as e:
        result["runner_error"]=record_error(e)
        if proc: stop_child(proc)
    finally:
        result.update(process_wall_seconds=time.perf_counter()-clock,finished_at=now(),
            peak_vram_mib_by_physical_gpu={str(i):v for i,v in peaks.items()},
            peak_vram_mib_max_card=max(peaks.values(),default=0),peak_vram_mib_simultaneous_sum=peak_sum,
            gpu_sample_count=count,foreign_process_conflicts=collisions)
        if wr.exists():
            result["worker"]=read(wr)
        result["status"]="PASS" if not collisions and result.get("returncode")==0 and result.get("worker",{}).get("status")=="PASS" else "FAIL"
        # Our process group is ours alone, even if a later user has claimed a just-released card.
        after=snapshot()
        lingering=[v for v in after["compute_apps"] if v["uuid"] in uuids and proc and ours(v["pid"],proc.pid)]
        if lingering:
            try: os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            time.sleep(2)
            after=snapshot()
            lingering=[v for v in after["compute_apps"] if v["uuid"] in uuids and ours(v["pid"],proc.pid)]
        result["postflight"]=after
        result["own_gpu_processes_remaining"]=lingering
        write(dest,result);write(latest,result)
        print(now(),jid,result["status"],"duration",round(result["process_wall_seconds"],2),"peak MiB",peak_sum,"remaining",lingering,flush=True)
    return result["status"]=="PASS"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--family",choices=["h3","edenlive","all"],default="all")
    p.add_argument("--only",help="run one job ID")
    p.add_argument("--continue-on-failure",action="store_true")
    a=p.parse_args()
    lock_path=X/"logs/gpu_supervisor.lock"
    with lock_path.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bad=[]
        for j in jobs():
            if a.family not in ("all",j["type"]) or a.only and j["id"]!=a.only: continue
            if not run(j):
                bad.append(j["id"])
                if not a.continue_on_failure: break
        print("gpu stage finished", "failed:"+str(bad) if bad else "PASS",flush=True)
        return bool(bad)
if __name__=="__main__": raise SystemExit(main())

