#!/usr/bin/env bash
# Small derived evidence only. Never copy model weights or raw videos off H200.
set -euo pipefail
L="$(cd "$(dirname "$0")/.." && pwd)"
R='BAM4D_WORKSPACE/experiments/20261203-p7-small-renderer-pilot'
C=/tmp/bam4d-scratch/CodeVideoBench/p7/ctl
SSH=(ssh -o BatchMode=yes -o ConnectTimeout=25 -o ControlMaster=auto -o ControlPersist=900 -o ControlPath="$C" h200)
until "${SSH[@]}" "cd \"\$HOME/$R\" && test -f reports/controller_done.json && python3 -c 'import json; x=json.load(open(\"reports/p7_summary.json\")); assert x[\"status\"] != \"IN_PROGRESS\" and len(x.get(\"figures\", [])) == 8' && test -f reports/gpu_release.json"; do
    sleep 40
done
"${SSH[@]}" "cd \"\$HOME/$R\" && tar -cf - reports/p7_report.md reports/p7_summary.json reports/p7_case_results.csv reports/source_provenance.json reports/controller_done.json reports/gpu_release.json reports/depth_polarity.json reports/assets_fun.json reports/assets_vace.json reports/assets_sdedit.json configs/p7_manifest.json configs/p7_vace_adapter_amendment.json artifacts/figures" | tar -xf - -C "$L"
python3 "$L/scripts/plot_tradeoffs.py"
# Final receipt verifies expected number of contact sheets and output summary.
python3 - "$L" <<'PY'
from pathlib import Path
import json,sys,datetime
x=Path(sys.argv[1]);s=json.loads((x/"reports/p7_summary.json").read_text());imgs=list((x/"artifacts/figures").glob("*_paired.png"));assert len(imgs)==8
(x/"reports/local_sync.json").write_text(json.dumps({"status":"PASS","summary_status":s["status"],"paired_figures":len(imgs),"tradeoff_figure":str(x/"artifacts/figures/p7_tradeoffs.png"),"at":datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+"\n")
PY
