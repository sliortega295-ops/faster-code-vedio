#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/p17_controller.lock
flock -n 9
cleanup(){ python3 -B scripts/p17_cleanup.py || true; }
trap cleanup EXIT
phase(){
 local name="$1" tasks="$2"
 echo "P17 phase $name $(date -u -Is)"
 if python3 -B -c "import json; assert json.load(open('reports/${name}_cleanup.json'))['status']=='PASS'; assert json.load(open('reports/${name}_done.json'))['status']=='PASS'" 2>/dev/null; then
  echo "P17 reusing completed phase $name"
  return
 fi
 if [[ -f "reports/${name}_cleanup.json" ]];then
  local d="reports/recovery_$(date -u +%s)_$name";mkdir -p "$d";cp "reports/${name}_cleanup.json" "$d/";[[ ! -f "reports/${name}_done.json" ]] || cp "reports/${name}_done.json" "$d/"
 fi
 python3 -B scripts/p17_dynamic_guard.py --name "$name" --tasks "$tasks"
 python3 -B -c "import json; assert json.load(open('reports/${name}_cleanup.json'))['status']=='PASS'; assert json.load(open('reports/${name}_done.json'))['status']=='PASS'"
}
python3 -B scripts/p17_contract.py --gpu
phase phase2_render configs/phase2_render_tasks.json
scripts/env.sh system python3 -B scripts/p17_prescore_visual.py
scripts/env.sh system python3 -B scripts/p17_prepare_gpu.py eval
phase eval configs/eval_tasks.json
cleanup
trap - EXIT
scripts/env.sh system python3 -B scripts/p17_report.py
