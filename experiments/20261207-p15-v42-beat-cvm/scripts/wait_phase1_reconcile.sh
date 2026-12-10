#!/usr/bin/env bash
# A CPU-only handoff. The GPU phase is never joined or interrupted; only
# after its own cleanup and audit prove completion does reconciliation run.
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 8>logs/phase1_reconcile_waiter.lock
flock -n 8
echo "P15 waiting for original coding cleanup+audit" "$(date -u -Is)"
while [[ ! -f reports/STOP ]]; do
  if python3 -B - <<'PY'
import json
from pathlib import Path
try:
 a=json.load(open('reports/phase1_cleanup.json')); b=json.load(open('reports/phase1_proxy_audit_v42.json'))
 assert a['status']=='PASS' and b['status']=='PASS' and b['version']=='v4.2'
 assert len(list(Path('reports/coding/v4.2').glob('*.json')))==20
except (OSError,ValueError,KeyError,AssertionError):raise SystemExit(1)
PY
  then
    if flock -n logs/phase1_controller.lock true; then
      echo "P15 original Phase1 handoff ready" "$(date -u -Is)"
      exec bash scripts/run_phase1_reconcile.sh
    fi
  fi
  sleep 12
done
echo "STOP present; not starting reconciliation"
