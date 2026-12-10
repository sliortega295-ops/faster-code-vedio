#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/phase1_controller.lock; flock -n 9
scripts/env.sh cvm python -B scripts/p14_norm_reconcile.py
python3 -B scripts/p14_prepare_norm.py
python3 -B scripts/p14_guarded_batch.py --name phase1_norm --tasks configs/phase1_norm_tasks.json
scripts/env.sh cvm python -B scripts/p14_phase1_audit.py --version v4.1-norm
