#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/p17_controller.lock
flock -n 9
cleanup(){ python3 -B scripts/p17_cleanup.py || true; }
trap cleanup EXIT
python3 -B scripts/p17_contract.py --gpu
python3 -B scripts/p17_dynamic_guard.py --name eval --tasks configs/eval_recovery_objective_only_tasks.json
python3 -B -c "import json; assert json.load(open('reports/eval_cleanup.json'))['status']=='PASS'; assert json.load(open('reports/eval_done.json'))['status']=='PASS'"
cleanup
trap - EXIT
scripts/env.sh system python3 -B scripts/p17_report.py
