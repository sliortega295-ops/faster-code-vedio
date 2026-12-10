"""Only durable P15 evidence, not remote video/model payloads or credentials."""
import subprocess,time,json,hashlib,datetime
from pathlib import Path
L=Path(__file__).resolve().parents[1];R="experiments/20261207-p15-v42-beat-cvm"
S="/tmp/bam4d-scratch/CodeVideoBench/p13-ssh/socket";SSH=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=30","-S",S]
N=["reports/p15_v42_report.md","reports/p15_summary.json","reports/p15_per_task.csv","reports/cleanup.json","reports/stage_done.json","reports/cpu_preflight_v42.json","reports/input_integrity_final.json","reports/v42_frozen_manifest.json","reports/phase1_proxy_audit_v42.json","reports/phase1_proxy_audit_v42.md","reports/phase1_manual_qa.md","artifacts/figures/p15_v42_proxy_grid.png","artifacts/figures/p15_v42_vs_cvm_final.png","configs/p15_manifest.json","configs/read_only_sha256.json","configs/route_contract.json","configs/render_jobs.json"]
def run(a):return subprocess.run(a,check=True,text=True,stdout=subprocess.PIPE,timeout=180).stdout
def sync():
 for p in ("reports","artifacts/figures","configs"):
  (L/p).mkdir(parents=True,exist_ok=True)
  run(["rsync","-a","--exclude=controller.lock","--exclude=*.partial","--exclude=*.running","--exclude=qwen_endpoint*","--exclude=__pycache__","-e"," ".join(SSH),"h200:"+R+"/"+p+"/",str(L/p)+"/"])
def verify():
 z=json.loads((L/"reports/stage_done.json").read_text());paths=[x for x in N if (L/x).is_file()]
 names=run(SSH+["h200","cd "+R+" && sha256sum "+" ".join(paths)]);h={}
 for ln in names.splitlines():
  a,p=ln.split(maxsplit=1);assert hashlib.sha256((L/p).read_bytes()).hexdigest()==a,p;h[p]=a
 t={"status":"PASS" if len(h)==len(N) else "PARTIAL","remote_stage_status":z["status"],"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"files":h,"missing":[p for p in N if p not in paths]}
 (L/"reports/local_sync_receipt.json").write_text(json.dumps(t,indent=2)+"\n");print("P15 SYNC",t["status"],len(h),flush=True)
def main():
 for _ in range(720):
  try:
   sync()
   if (L/"reports/stage_done.json").exists():sync();verify();return
  except Exception as e:print("retry",str(e)[:300],flush=True)
  time.sleep(60)
if __name__=="__main__":main()
