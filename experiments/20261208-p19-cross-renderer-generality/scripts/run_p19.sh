#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/p19_controller.lock
flock -n 9
cleanup() { python3 -B scripts/p19_cleanup.py; }
trap 'cleanup || true' EXIT
phase() {
 local n="$1"
 echo "P19 phase $n $(date -u -Is)"
 if python3 -B -c "import json;assert json.load(open('reports/${n}_cleanup.json'))['status']=='PASS';assert json.load(open('reports/${n}_done.json'))['status']=='PASS'" 2>/dev/null; then echo "P19 reuse completed $n";return;fi
 if [[ -f "reports/${n}_cleanup.json" ]]; then
  local ar="reports/recovery_$(date -u +%s)_$n"
  mkdir -p "$ar";cp "reports/${n}_cleanup.json" "$ar/"
  [[ ! -f "reports/${n}_done.json" ]] || cp "reports/${n}_done.json" "$ar/"
 fi
 python3 -B scripts/p19_dynamic_guard.py --name "$n" --tasks "configs/${n}_tasks.json"
 python3 -B -c "import json;assert json.load(open('reports/${n}_cleanup.json'))['status']=='PASS';assert json.load(open('reports/${n}_done.json'))['status']=='PASS'"
}
python3 -B scripts/p19_contract.py --gpu
phase smoke
if [[ ! -f reports/p19_smoke_test.json ]]; then python3 -B scripts/p19_smoke_validate.py;fi
phase wan
phase eden
python3 -B scripts/p19_prepare_eval.py
python3 -B scripts/p19_prescore_visual.py
phase eval
cleanup
trap - EXIT
python3 -B scripts/p19_report.py
