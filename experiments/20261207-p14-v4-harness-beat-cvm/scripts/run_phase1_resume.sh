#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/phase1_controller.lock; flock -n 9
python3 -B scripts/p14_prepare_phase1.py --version v4.1 --tag phase1_v41_resume
python3 -B scripts/p14_guarded_batch.py --name phase1_v41_resume --tasks configs/phase1_v41_resume_tasks.json
