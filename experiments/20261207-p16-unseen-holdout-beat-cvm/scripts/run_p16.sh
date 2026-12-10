#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
exec 9>logs/p16_controller.lock
flock -n 9
cleanup() { python3 -B scripts/p16_finalize_cleanup.py || true; }
trap cleanup EXIT
phase() {
  local name="$1" tasks="$2"
  echo "P16 phase $name $(date -u -Is)"
  if python3 -B -c "import json; assert json.load(open('reports/${name}_cleanup.json'))['status']=='PASS'; assert json.load(open('reports/${name}_done.json'))['status']=='PASS'" 2>/dev/null; then
    echo "P16 reusing completed phase $name"
    return
  fi
  if [[ -f "reports/${name}_cleanup.json" ]]; then
    local archive="reports/recovery_$(date -u +%s)_${name}"
    mkdir -p "$archive"
    cp "reports/${name}_cleanup.json" "$archive/"
    [[ ! -f "reports/${name}_done.json" ]] || cp "reports/${name}_done.json" "$archive/"
  fi
  python3 -B scripts/p16_dynamic_guard.py --name "$name" --tasks "$tasks"
  python3 -B -c "import json; assert json.load(open('reports/${name}_cleanup.json'))['status']=='PASS'; assert json.load(open('reports/${name}_done.json'))['status']=='PASS'"
}
python3 -B -c "import sys;sys.path.insert(0,'scripts');from p16_contract import verify;verify(gpu=True)"
phase native_parity configs/native_smoke_tasks.json
python3 -B -c "import json; z=json.load(open('reports/k8_parity.json')); assert z['status']=='PASS' and z['latent_video_equal'] and z['latent_audio_equal'] and z['raw_rgb_equal']"
phase native configs/native_tasks.json
scripts/env.sh cvm python -B scripts/p16_prepare_downstream.py mosaic
phase bam_gate configs/bam_gate_tasks.json
python3 -B scripts/p16_cvm_supervisor.py
scripts/env.sh cvm python -B scripts/p16_prepare_downstream.py render
phase phase2_render configs/phase2_render_tasks.json
scripts/env.sh cvm python -B scripts/p16_prescore_visual.py
python3 -B scripts/p16_prepare_downstream.py eval
phase eval configs/eval_tasks.json
cleanup
trap - EXIT
python3 -B scripts/p16_report.py
