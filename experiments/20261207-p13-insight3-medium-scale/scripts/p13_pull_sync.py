"""Mirror only P13 small durable evidence, never weights/videos/private endpoints."""
import subprocess,time,json,hashlib,datetime,csv
from pathlib import Path
L=Path(__file__).resolve().parents[1];R="experiments/20261207-p13-insight3-medium-scale"
S="/tmp/bam4d-scratch/CodeVideoBench/p13-ssh/socket";SSH=["ssh","-o","BatchMode=yes","-o","ConnectTimeout=30","-S",S]
N=["reports/p13_insight3_report.md","reports/p13_summary.json","reports/p13_routing_28.csv","reports/p13_draft_mosaic_16.csv","reports/cleanup.json","reports/stage_done.json","reports/k8_parity.json","reports/input_integrity_final.json","artifacts/figures/p13_routing_comparison.png","artifacts/figures/p13_draft_mosaic_grid.png","configs/p13_manifest.json","configs/read_only_sha256.json"]
def run(a):return subprocess.run(a,check=True,text=True,stdout=subprocess.PIPE,timeout=180).stdout
def sync():
 for p in ("reports","artifacts/figures","configs"):(L/p).mkdir(parents=True,exist_ok=True)
 for p in ("reports","artifacts/figures","configs"):
  run(["rsync","-a","--exclude=controller.lock","--exclude=*.partial","--exclude=*.running","--exclude=qwen_endpoint*","-e"," ".join(SSH),"h200:"+R+"/"+p+"/",str(L/p)+"/"])
def verify():
 z=json.loads((L/"reports/stage_done.json").read_text());paths=[x for x in N if (L/x).is_file()]
 names=run(SSH+["h200","cd "+R+" && sha256sum "+" ".join(paths)]);h={}
 for ln in names.splitlines():
  a,p=ln.split(maxsplit=1);assert hashlib.sha256((L/p).read_bytes()).hexdigest()==a,p;h[p]=a
 status="PASS" if len(paths)==len(N) else "PARTIAL"
 t={"status":status,"remote_stage_status":z["status"],"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"files":h,"missing":[p for p in N if p not in paths]}
 (L/"reports/local_sync_receipt.json").write_text(json.dumps(t,indent=2)+"\n");print("SYNC",status,len(h),flush=True)
def main():
 for _ in range(720):
  try:
   sync()
   if (L/"reports/stage_done.json").exists():sync();verify();return
  except Exception as e:print("retry",str(e)[:300],flush=True)
  time.sleep(60)
if __name__=="__main__":main()
