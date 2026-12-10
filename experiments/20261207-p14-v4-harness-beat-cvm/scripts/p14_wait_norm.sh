#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 8>logs/wait_norm.lock; flock -n 8
while [ ! -f reports/phase1_v41_dynamic_done.json ]; do
  [ ! -f reports/STOP ] || exit 75
  sleep 10
done
python3 -B - <<'PY'
import json,pathlib
assert json.load(open('reports/phase1_v41_dynamic_done.json'))['status']=='PASS'
assert json.load(open('reports/phase1_v41_dynamic_cleanup.json'))['status']=='PASS'
assert len(list(pathlib.Path('reports/coding/v4.1').glob('*.json')))==20
PY
scripts/env.sh cvm python -B scripts/p14_phase1_audit.py --version v4.1
bash scripts/run_phase1_norm.sh
