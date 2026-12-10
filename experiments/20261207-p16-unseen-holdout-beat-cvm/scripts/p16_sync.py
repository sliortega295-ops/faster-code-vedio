"""Durable evidence only, never credentials or remote raw model/video payloads."""
from pathlib import Path
import subprocess,json,hashlib,datetime,shlex,time,sys
L=Path(__file__).resolve().parents[1];R="experiments/20261207-p16-unseen-holdout-beat-cvm"
S="/tmp/bam4d-scratch/CodeVideoBench/p13-ssh/socket";SSH=["ssh","-S",S,"-o","BatchMode=yes","-o","ConnectTimeout=25"]
DIRS=("scripts","cvm_p9","configs","reports","artifacts/figures")
EXC=["__pycache__","*.pyc","*.partial","*.running","*.lock","*.tmp","STOP","qwen_endpoint.json","qwen_endpoints","gpu_reservation*","private_endpoints"]
NEED=["reports/v42_freeze_verification.json","reports/p9_freeze_verification.json","reports/holdout12_sampling_receipt.json","configs/holdout12_manifest.json","reports/cpu_preflight.json","reports/p16_holdout_report.md","reports/p16_summary.json","reports/p16_per_task.csv","reports/cleanup.json","reports/stage_done.json","artifacts/figures/p16_holdout_proxy_grid.png","artifacts/figures/p16_holdout_final_grid.png"]
def call(a,**kw):return subprocess.run(a,check=True,text=True,timeout=240,**kw)
def sync(final=False):
 for d in DIRS:
  if not final and d in ("scripts","cvm_p9"):continue
  (L/d).mkdir(parents=True,exist_ok=True)
  args=["rsync","-a"]+["--exclude="+f for f in EXC]+["-e"," ".join(SSH),"h200:"+R+"/"+d+"/",str(L/d)+"/"]
  call(args)
def verify():
 code="""from pathlib import Path
import hashlib,json,fnmatch
dirs=%r;patterns=%r
q={}
for d in dirs:
 for p in Path(d).rglob('*'):
  if not p.is_file() or any(fnmatch.fnmatch(x,pat) for x in p.parts for pat in patterns):continue
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  q[str(p)]={'sha256':h.hexdigest(),'bytes':p.stat().st_size}
print(json.dumps(q))
"""%(DIRS,EXC)
 b=call(SSH+["h200","cd "+shlex.quote(R)+" && PYTHONDONTWRITEBYTECODE=1 python3 -B -c "+shlex.quote(code)],stdout=subprocess.PIPE).stdout;ledger=json.loads(b)
 bad=[]
 for p,q in ledger.items():
  f=L/p
  if not f.is_file() or f.stat().st_size!=q["bytes"]:bad.append(p);continue
  h=hashlib.sha256()
  with f.open('rb') as s:
   for b in iter(lambda:s.read(1048576),b''):h.update(b)
  if h.hexdigest()!=q["sha256"]:bad.append(p)
 missing=[p for p in NEED if p not in ledger]
 z={"status":"PASS" if not bad and not missing else "FAIL","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"verified":len(ledger)-len(bad),"remote_files":len(ledger),"bad":bad,"required_missing":missing,"sha256_ledger":ledger,"remote_raw_media_not_copied":True}
 (L/"reports/local_sync_receipt.json").write_text(json.dumps(z,indent=2)+"\n");print("P16 FINAL SYNC",z["status"],z["verified"],"/",len(ledger),flush=True)
 return int(z["status"]!="PASS")
def main():
 if "--monitor" not in sys.argv:sync(True);return verify()
 while True:
  try:
   sync()
   if (L/"reports/stage_done.json").exists():sync(True);return verify()
  except Exception as e:print("P16 sync retry",str(e)[:300],flush=True)
  time.sleep(60)
if __name__=="__main__":raise SystemExit(main())
