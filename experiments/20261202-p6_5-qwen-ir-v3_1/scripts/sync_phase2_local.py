"""Transfer small final reports/figures to the user's requested local folder."""
import os,sys,time,json,hashlib,subprocess,tempfile,tarfile,pathlib,shutil,fcntl,datetime
L=pathlib.Path(__file__).resolve().parents[1]
REMOTE="~/BAM4D_WORKSPACE/experiments/20261202-p6_5-qwen-ir-v3_1"
SSH=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=10","h200"]
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def emit(x):
    p=L/"reports/phase2_local_sync.json";tmp=p.with_suffix(".partial");tmp.write_text(json.dumps(x,indent=2,ensure_ascii=False)+"\n");tmp.replace(p)
def remote_manifest():
    code=r'''import pathlib,json,hashlib
p=pathlib.Path("reports/phase2_override_finished.json")
if not p.exists():
 print(json.dumps({"status":"WAIT_REMOTE_FINISH"}));raise SystemExit
z=json.loads(p.read_text())
names=["reports/p6_5_report.md","reports/p6_5_summary.json","reports/phase2_gate.json","reports/phase2_admission.json","reports/phase2_override_finished.json","reports/phase2_verification.json","reports/phase2_validator_audit.json","reports/phase2_route_only.json","reports/phase2_style_pairs.json","reports/cleanup.json","reports/phase2_override_reporting_protocol.json"]
files=[pathlib.Path(f) for f in names if pathlib.Path(f).is_file()]
files+=sorted(pathlib.Path("artifacts/figures").glob("*.png"))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps({"status":"READY","remote_final_status":z["status"],"files":{str(f):{"sha256":digest(f),"bytes":f.stat().st_size} for f in files}}))
'''
    cmd="cd "+REMOTE+" && python3 - <<'PY_REMOTE'\n"+code+"\nPY_REMOTE"
    b=subprocess.check_output(SSH+[cmd],text=True,timeout=60)
    return json.loads(b)
def fetch(m):
    items=m["files"];assert items
    assert all((p.startswith("reports/") or p.startswith("artifacts/figures/")) and ".." not in pathlib.PurePosixPath(p).parts for p in items)
    scratch=L/"artifacts/tmp";scratch.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="phase2-sync-",dir=scratch) as d:
        d=pathlib.Path(d);arc=d/"bundle.tar"
        with arc.open("wb") as f:
            p=subprocess.run(SSH+["cd "+REMOTE+" && tar -cf - --files-from=-"],input="\n".join(items)+"\n",text=True,stdout=f,stderr=subprocess.PIPE,timeout=300,check=True)
        with tarfile.open(arc,"r:") as t:
            members=t.getmembers();assert set(x.name for x in members)==set(items)
            for x in members:
                assert x.isfile() and x.size==items[x.name]["bytes"],x.name
                y=d/x.name;y.parent.mkdir(parents=True,exist_ok=True)
                with t.extractfile(x) as i,y.open("wb") as o:shutil.copyfileobj(i,o)
                assert sha(y)==items[x.name]["sha256"]
        for rel in items:
            src=d/rel;dest=L/rel;dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_name(dest.name+".sync-partial");shutil.copy2(src,tmp);tmp.replace(dest)
        assert all(sha(L/p)==v["sha256"] for p,v in items.items())
    emit({"status":"PASS","at":now(),"remote_final_status":m["remote_final_status"],"files":items,"destination":str(L)})
def main():
    lock=(L/"logs/phase2_sync.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (L/"logs/phase2_sync.pid").write_text(str(os.getpid()))
    while True:
        try:
            m=remote_manifest()
            if m["status"]=="READY":fetch(m);print(now(),"synced",len(m["files"]),"final files",flush=True);return
            emit({"status":"WAIT_REMOTE_FINISH","at":now()})
        except Exception as e:emit({"status":"RETRY","at":now(),"error":str(e)[:400]});print(now(),"retry",str(e)[:200],flush=True)
        time.sleep(30)
if __name__=="__main__":main()
