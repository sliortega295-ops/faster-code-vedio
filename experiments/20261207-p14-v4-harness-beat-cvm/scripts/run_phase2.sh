#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/phase2_controller.lock; flock -n 9 || exit 1
cleanup() { python3 -B scripts/p14_finalize_cleanup.py || true; }
trap cleanup EXIT
python3 -B scripts/p14_prepare_phase2.py render || exit 1
python3 -B scripts/p14_guarded_batch.py --name phase2 --tasks configs/phase2_tasks.json
if [ -f reports/STOP ]; then exit 1; fi
python3 -B -c "import json; assert json.load(open('reports/phase2_cleanup.json'))['status']=='PASS'" || exit 1
python3 -B scripts/p14_prepare_phase2.py eval || exit 1
python3 -B scripts/p14_guarded_batch.py --name eval --tasks configs/eval_tasks.json
cleanup
trap - EXIT
python3 -B scripts/p14_report.py
