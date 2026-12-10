"""Final, stable, SHA-bound evidence sync; raw remote videos/models stay remote."""
from pathlib import Path
import subprocess,json,hashlib,datetime,shlex
L=Path(__file__).resolve().parents[1]
R="experiments/20261207-p15-v42-beat-cvm"
S="/tmp/bam4d-scratch/CodeVideoBench/p13-ssh/socket"
ssh=["ssh","-S",S,"-o","BatchMode=yes","-o","ConnectTimeout=25"]
dirs=["scripts","configs","reports","artifacts/figures"]
def call(args,**kw):return subprocess.run(args,check=True,text=True,**kw)
def main():
    for d in dirs:
        (L/d).mkdir(parents=True,exist_ok=True)
        call(["rsync","-a","--exclude=__pycache__","--exclude=*.pyc","--exclude=*.partial","--exclude=*.running","--exclude=*.lock","--exclude=STOP","-e"," ".join(ssh),"h200:"+R+"/"+d+"/",str(L/d)+"/"])
    code="""import os,json,hashlib
from pathlib import Path
roots=%r
a={}
for d in roots:
 for p in Path(d).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts or p.name=='STOP' or p.suffix in ('.pyc','.partial','.running','.lock'):continue
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
  a[str(p)]={'sha256':h.hexdigest(),'bytes':p.stat().st_size}
print(json.dumps(a))
"""%dirs
    remote=call(ssh+["h200","cd "+shlex.quote(R)+" && PYTHONDONTWRITEBYTECODE=1 python3 -B -c "+shlex.quote(code)],stdout=subprocess.PIPE)
    ledger=json.loads(remote.stdout);bad=[]
    for name,z in ledger.items():
        p=L/name
        if not p.is_file() or p.stat().st_size!=z['bytes']:
            bad.append(name);continue
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        if h.hexdigest()!=z['sha256']:bad.append(name)
    must=['reports/cpu_preflight_v42.json','reports/v42_frozen_manifest.json','reports/phase1_proxy_audit_v42.md','reports/phase1_manual_qa.md','reports/p15_v42_report.md','reports/p15_summary.json','reports/p15_per_task.csv','reports/cleanup.json','reports/stage_done.json','artifacts/figures/p15_v42_proxy_grid.png','artifacts/figures/p15_v42_vs_cvm_final.png']
    missing=[p for p in must if p not in ledger]
    z={'status':'PASS' if not bad and not missing else 'FAIL','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'remote':R,'local':str(L),'files_verified':len(ledger)-len(bad),'remote_files':len(ledger),'bad':bad,'missing_required':missing,'ledger':ledger,'remote_videos_not_copied':True}
    (L/'reports/local_sync_receipt.json').write_text(json.dumps(z,indent=2)+'\n')
    print(z['status'],z['files_verified'],'/',len(ledger),'files; required missing',missing,'bad',bad)
    return int(z['status']!='PASS')
if __name__=='__main__':raise SystemExit(main())
