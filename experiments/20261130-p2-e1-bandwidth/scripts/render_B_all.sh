#!/usr/bin/env bash
set -euo pipefail
lane() {
  local cpu="$1"; shift
  local bcase
  for bcase in "$@"; do
    env CUDA_VISIBLE_DEVICES="" taskset -c "$cpu" bash scripts/p2_env.sh cvm python scripts/render_case.py --kind B --case "$bcase" > "logs/render_B_${bcase}_fixed_trajectory.log" 2>&1
  done
}
lane 48-59 spatial_d016 spatial_d096 temporal_f04 & p1=$!
lane 60-71 spatial_d032 spatial_d160 temporal_f08 & p2=$!
lane 72-83 spatial_d064 temporal_f02 temporal_f16 & p3=$!
wait "$p1"; wait "$p2"; wait "$p3"
