#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/phase1_controller.lock; flock -n 9
python3 -B -c "import json; assert json.load(open('reports/phase1_cleanup.json'))['status']=='PASS'"
mkdir -p reports/initial_phase1
cp reports/phase1_proxy_audit_v42.json reports/phase1_proxy_audit_v42.md reports/initial_phase1/
cp artifacts/figures/p15_v42_proxy_grid.png artifacts/figures/p15_v42_proxy_grid_initial.png
scripts/env.sh cvm python -B scripts/p15_reconcile.py
python3 -B scripts/p15_prepare_reconcile.py
python3 -B scripts/p15_dynamic_guard.py --name phase1_reconcile --tasks configs/phase1_reconcile_tasks.json
scripts/env.sh cvm python -B scripts/p15_phase1_audit.py --version v4.2-frozen
