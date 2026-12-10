"""Durable, read-only H200 watcher. Sync only derived evidence and receipts,
never models, raw videos, credentials or unrelated files."""
from pathlib import Path,PurePosixPath
import os,subprocess,sys,json,time,datetime,hashlib,tarfile,io,shlex,fcntl
L=Path(__file__).resolve().parents[1]
REMOTE='BAM4D_WORKSPACE/experiments/'+L.name
SSH=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=12','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','h200']
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def atomic(p,b):
    p=L/p;p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+f'.{os.getpid()}.partial');q.write_bytes(b);q.replace(p)
def write(p,v):atomic(Path(p),(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def remote(command,timeout=50):
    return subprocess.check_output(SSH+[f'cd "$HOME/{REMOTE}" && '+command],timeout=timeout,stderr=subprocess.STDOUT)
def allowed(p):
    q=PurePosixPath(p)
    if q.is_absolute() or any(k in ('..','.','') for k in q.parts):return False
    if len(q.parts)==2 and q.parts[0]=='configs' and q.name in ('scene_manifest.json','old_main_rows.json','route_gate_manifest.json','style_selection_policy.json','style_decision.json','render_jobs.json','stage_spec.json','coding_jobs.json','style_ref_manifest.json','source_provenance.json'):return True
    if len(q.parts)>=2 and q.parts[0]=='reports' and q.suffix in ('.json','.md','.csv'):return True
    if len(q.parts)==3 and q.parts[:2]==('artifacts','figures') and q.suffix=='.png':return True
    if len(q.parts)==4 and q.parts[:2]==('artifacts','fullframe_ref') and q.name=='reference.png':return True
    return False
def fetch_many(files):
    assert files and all(allowed(p) for p in files)
    raw=remote('tar -cf - -- '+' '.join(shlex.quote(p) for p in files),timeout=180)
    out={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tf:
        for m in tf:
            assert m.isfile() and m.name in files and m.name not in out,(m.name,m.type)
            b=tf.extractfile(m).read();assert sha(b)==files[m.name],m.name;out[m.name]=b
    assert set(out)==set(files)
    for p,b in out.items():atomic(Path(p),b)
def get_state():
    code='import json,pathlib; p=pathlib.Path("reports"); r=lambda n:json.loads((p/n).read_text()) if (p/n).exists() else None; print(json.dumps({"supervisor":r("supervisor.json"),"done":r("controller_done.json")}))'
    return json.loads(remote("python3 -c "+shlex.quote(code)))
def sync_final(done):
    b=remote("cat reports/sync_manifest.json")
    assert sha(b)==done["sync_manifest_sha256"]
    m=json.loads(b);files=m["files"];fetch_many(files)
    atomic(Path("reports/sync_manifest.json"),b);write("reports/controller_done.json",done)
    pics=[p for p in files if p.startswith("artifacts/figures/")]
    write("reports/local_sync.json",{"status":"PASS","at":now(),"remote_status":done["status"],"delivered":done["delivered"],"verified_files":len(files),"figures":pics,"sync_manifest_sha256":sha(b)})
def sync_preflight():
    names=['reports/cpu_preflight.json','reports/frozen_protocol.json','reports/fullframe_manifest.json','reports/p7_5_summary.json','reports/p7_5_report.md','reports/p7_5_case_results.csv','configs/render_jobs.json','configs/frozen_pairs.json','artifacts/figures/p75_reference_inputs.png']
    code='import json,hashlib; from pathlib import Path; files='+repr(names)+'; print(json.dumps({n:hashlib.sha256(Path(n).read_bytes()).hexdigest() for n in files}))'
    files=json.loads(remote("python3 -c "+shlex.quote(code)))
    fetch_many(files)
    mf=json.loads((L/"reports/fullframe_manifest.json").read_text())
    pics={f'artifacts/fullframe_ref/{r["pilot"]}/reference.png':r["reference"]["sha256"] for r in mf["rows"]}
    fetch_many(pics)
    write("reports/preflight_local_sync.json",{"status":"PASS","at":now(),"verified_files":len(files)+len(pics),"reference_images":len(pics)})
def main():
    if "--preflight" in sys.argv:sync_preflight();return
    (L/"logs").mkdir(exist_ok=True)
    lock=(L/"logs/sync.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (L/"logs/sync.pid").write_text(str(os.getpid())+"\n")
    failures=0
    while True:
        try:
            a=get_state();s=a["supervisor"];d=a["done"]
            if s:write("reports/supervisor.json",s)
            if d:
                sync_final(d);print(now(),"verified sync complete",d["status"],flush=True);return
            write("reports/local_sync.json",{"status":"WAITING_REMOTE","at":now(),"remote_status":s.get("status") if s else "NOT_STARTED","phase":s.get("phase") if s else None,"delivered":s.get("delivered") if s else 0,"sync_pid":os.getpid()})
            failures=0
        except Exception as e:
            failures+=1;write("reports/local_sync.json",{"status":"RETRYING","at":now(),"error":str(e)[:600],"consecutive_errors":failures,"sync_pid":os.getpid()});print(now(),"sync retry",str(e)[:600],flush=True)
        time.sleep(min(120,20+10*failures))
if __name__=="__main__":main()
