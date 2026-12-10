"""Small durable artifacts only; SHA256 verify all transferred bytes."""
from pathlib import Path
import subprocess,json,hashlib,datetime,shlex,time,sys
L=Path(__file__).resolve().parents[1];R="experiments/20261208-p19-cross-renderer-generality"
S="/tmp/bam4d-scratch/CodeVideoBench/p13-ssh/socket";SSH=["ssh","-S",S,"-o","BatchMode=yes","-o","ConnectTimeout=25"]
DIRS=("scripts","configs","reports","artifacts/figures","artifacts/inputs")
FILTERED=("artifacts/depth","artifacts/eden_inputs","artifacts/vendor")
KEEP={"receipt.json","preview.png","coding_adapter.json","three.module.js"}
EXC=("__pycache__","*.pyc","*.partial","*.running","*.lock","*.tmp","STOP","qwen_endpoint.json","qwen_endpoints","gpu_reservation*","private_endpoints","local_sync_receipt.json")
NEED=("configs/p19_manifest.json","reports/p19_freeze_verification.json","reports/cpu_preflight.json","reports/p19_execution_contract.json","reports/p19_smoke_test.json","reports/p19_cross_renderer_report.md","reports/p19_summary.json","reports/p19_per_task.csv","reports/cleanup.json","reports/stage_done.json","reports/input_integrity.json","artifacts/figures/p19_cross_renderer_holdout_grid.png","artifacts/figures/p19_eden_insight1_ablation.png")
def run(a,**kw):return subprocess.run(a,check=True,text=True,timeout=600,**kw)
def sync(final=False):
 for d in DIRS+FILTERED:
  if not final and d in ("scripts","artifacts/inputs",*FILTERED):continue
  (L/d).mkdir(parents=True,exist_ok=True)
  arg=["rsync","-a"]+["--exclude="+x for x in EXC]
  if d in FILTERED:arg+=["--include=*/"]+["--include="+x for x in sorted(KEEP)]+["--exclude=*"]
  run(arg+["-e"," ".join(SSH),"h200:"+R+"/"+d+"/",str(L/d)+"/"])
def verify():
 code="""from pathlib import Path
import hashlib,json,fnmatch
dirs=%r;filtered=%r;patterns=%r;keep=%r
q={}
for d in dirs+filtered:
 for p in Path(d).rglob('*'):
  if not p.is_file() or any(fnmatch.fnmatch(x,pat) for x in p.parts for pat in patterns) or (d in filtered and p.name not in keep):continue
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  q[str(p)]={'sha256':h.hexdigest(),'bytes':p.stat().st_size}
print(json.dumps(q))
"""%(DIRS,FILTERED,EXC,KEEP)
 q=json.loads(run(SSH+["h200","cd "+shlex.quote(R)+" && PYTHONDONTWRITEBYTECODE=1 python3 -B -c "+shlex.quote(code)],stdout=subprocess.PIPE).stdout);bad=[]
 for p,z in q.items():
  a=L/p
  if not a.is_file() or a.stat().st_size!=z["bytes"]:bad.append(p);continue
  h=hashlib.sha256()
  with a.open("rb") as f:
   for b in iter(lambda:f.read(1048576),b""):h.update(b)
  if h.hexdigest()!=z["sha256"]:bad.append(p)
 missing=[p for p in NEED if p not in q];z={"status":"PASS" if not bad and not missing else "FAIL","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"verified":len(q)-len(bad),"remote_files":len(q),"bad":bad,"required_missing":missing,"sha256_ledger":q,"raw_videos_and_weights_remain_remote":True}
 (L/"reports/local_sync_receipt.json").write_text(json.dumps(z,indent=2)+"\n")
 print("P19 SYNC",z["status"],z["verified"],"/",len(q),flush=True);return int(z["status"]!="PASS")
def main():
 if "--monitor" not in sys.argv:sync(True);return verify()
 while True:
  try:
   sync()
   if (L/"reports/stage_done.json").exists():sync(True);return verify()
  except Exception as e:print("P19 sync retry",str(e)[:300],flush=True)
  time.sleep(90)
if __name__=="__main__":raise SystemExit(main())
