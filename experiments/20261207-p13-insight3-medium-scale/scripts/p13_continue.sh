#!/usr/bin/env bash
set -e
cd "$(cd "$(dirname "$0")/.." && pwd)"
export CUDA_VISIBLE_DEVICES=""
fail() {
  rc="$?"
  if [ "$rc" != 0 ]; then
    echo "$(date -u +%FT%TZ) P13 continuation error $rc" >&2
    bash scripts/env.sh system python3 -B scripts/p13_finalize_cleanup.py || true
    python3 - "$rc" <<'PY'
import json,sys,pathlib,datetime
p=pathlib.Path('reports/stage_done.json')
if not p.exists():p.write_text(json.dumps({'status':'PARTIAL','error':'continuation exited '+sys.argv[1],'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cleanup':json.load(open('reports/cleanup.json'))['status'] if pathlib.Path('reports/cleanup.json').exists() else 'UNKNOWN'},indent=2)+'\n')
PY
  fi
}
trap fail EXIT
if [ ! -f configs/part_b_tasks.json ]; then bash scripts/env.sh system python3 -B scripts/p13_prepare_b.py; fi
bash scripts/env.sh system python3 -B scripts/p13_guarded_batch.py --name part_b --tasks configs/part_b_tasks.json
if [ ! -f configs/eval_tasks.json ]; then bash scripts/env.sh system python3 -B scripts/p13_prepare_eval.py; fi
# Report valid scientific failures truthfully rather than silently treating a
# missing calibration/response as a successful score.
bash scripts/env.sh system python3 -B scripts/p13_guarded_batch.py --name eval --tasks configs/eval_tasks.json || true
bash scripts/env.sh system python3 -B scripts/p13_finalize_cleanup.py || true
bash scripts/env.sh system python3 -B scripts/p13_report.py
