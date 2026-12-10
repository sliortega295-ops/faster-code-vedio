#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/phase1_controller.lock; flock -n 9
python3 -B scripts/p14_prepare_dynamic.py
python3 -B scripts/p14_dynamic_guard.py --name phase1_v41_dynamic --tasks configs/phase1_v41_dynamic_tasks.json
