#!/usr/bin/env bash
set -e
X="$(cd "$(dirname "$0")/.." && pwd)"
cd "$X"
export CUDA_VISIBLE_DEVICES=""
mkdir -p logs reports
# Keep one P13 coordinator; phase guards manage only the processes they launch.
exec 9>reports/controller.lock
flock -n 9 || exit 41
echo "$(date -u +%FT%TZ) P13 coordinator start" 
if [ ! -e configs/p13_manifest.json ]; then bash scripts/env.sh system python3 -B scripts/p13_freeze.py; fi
bash scripts/env.sh system python3 -B scripts/p13_guarded_batch.py --name part_a --tasks configs/part_a_tasks.json
# The continuation is independently CPU-prepared while the first resident queue runs.
while [ ! -f configs/continuation_ready ]; do
  [ ! -f reports/STOP ] || exit 75
  sleep 5
done
bash scripts/p13_continue.sh
