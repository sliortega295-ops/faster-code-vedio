#!/usr/bin/env bash
set -uo pipefail
X="$(cd "$(dirname "$0")/.." && pwd)";cd "$X";export CUDA_VISIBLE_DEVICES=""
while [ ! -f reports/part_a_done.json ]; do sleep 3; done
echo "$(date -u +%FT%TZ) P11 Part A terminal"
if ! scripts/env.sh system python3 -B -c 'from common import *;assert read(X/"reports/part_a_done.json")["status"]=="PASS" and read(X/"reports/parity_acceptance.json")["status"]=="PASS"'; then
 echo "HELD: Part A or parity incomplete. No downstream GPU work started.";exit 2
fi
scripts/env.sh qwen python -B scripts/prepare_b.py
rc=$?
if [ "$rc" != 0 ]; then echo "HELD: CPU draft preparation failed";exit "$rc";fi
scripts/env.sh system python3 -B scripts/guarded_batch.py --name part_b_eval --tasks configs/part_b_eval_tasks.json
b=$?
scripts/env.sh system python3 -B scripts/final_cleanup.py
c=$?
scripts/env.sh system python3 -B scripts/report.py
d=$?
echo "$(date -u +%FT%TZ) P11_STOPPED B=$b cleanup=$c report=$d"
exit "$d"
