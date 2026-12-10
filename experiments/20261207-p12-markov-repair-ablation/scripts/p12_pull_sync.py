"""Stage-local mirror of small durable P12 evidence. Never fetch model weights,
private endpoint secrets, raw large logs, or any unrelated directories."""
import subprocess,time,json,hashlib
from pathlib import Path
L=Path(__file__).resolve().parents[1];R="experiments/20261207-p12-markov-repair-ablation"
REMOTE="h200:"+R
NAMES=["reports/p12_ablation_report.md","reports/p12_summary.json","reports/p12_per_task.csv","reports/cleanup.json","reports/stage_done.json","reports/input_integrity_final.json","reports/smoke_gate.json","artifacts/figures/p12_markov_ablation.png","artifacts/figures/p12_visual_compare.png","configs/p12_manifest.json","configs/read_only_sha256.json"]
def run(cmd):return subprocess.run(cmd,check=True,stdout=subprocess.PIPE,text=True).stdout
def sync():
    (L/"reports").mkdir(exist_ok=True);(L/"artifacts/figures").mkdir(parents=True,exist_ok=True)
    run(["rsync","-a","--exclude=controller.lock","--exclude=*.partial",REMOTE+"/reports/",str(L/"reports")+"/"])
    run(["rsync","-a",REMOTE+"/artifacts/figures/",str(L/"artifacts/figures")+"/"])
    run(["rsync","-a","--include=p12_manifest.json","--include=read_only_sha256.json","--include=qwen_weights_sha256.json","--exclude=*",REMOTE+"/configs/",str(L/"configs")+"/"])
def verify():
    stage=json.loads((L/"reports/stage_done.json").read_text())
    if stage["status"]=="PASS":
        cmd="cd "+R+" && sha256sum "+" ".join(NAMES)
        vals=run(["ssh","-o","BatchMode=yes","h200",cmd])
        hashes={}
        for line in vals.splitlines():
            h,p=line.split(maxsplit=1);local=(L/p).read_bytes();assert hashlib.sha256(local).hexdigest()==h,p;hashes[p]=h
        z={"status":"PASS","stage_status":stage["status"],"files":hashes}
    else:z={"status":"PARTIAL","stage_status":stage["status"],"note":"Failure/partial experiment receipts preserved and synchronized; do not present absent results as complete."}
    (L/"reports/local_sync_receipt.json").write_text(json.dumps(z,indent=2)+"\n");print(z["status"],"stage",stage["status"],flush=True)
def main():
    for _ in range(720):
        try:
            sync()
            if (L/"reports/stage_done.json").is_file():
                sync();verify();return
        except Exception as e:print("retry",str(e)[:240],flush=True)
        time.sleep(45)
    print("sync watcher timeout",flush=True)
if __name__=="__main__":main()
