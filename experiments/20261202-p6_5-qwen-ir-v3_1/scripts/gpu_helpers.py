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
    return [r for r in s["gpus"] if r["index"] != 6 and r["used_mib"] == 0 and not r["util_pct"] and r["uuid"] not in used]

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

