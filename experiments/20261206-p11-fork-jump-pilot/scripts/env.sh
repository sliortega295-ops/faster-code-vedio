#!/usr/bin/env bash
set -e
X="$(cd "$(dirname "$0")/.." && pwd)"
D="$(cd "$X/../.." && pwd)"
mode="$1"; shift
if [ "$mode" != "system" ]; then source "$D/scripts/activate.sh" "$mode"; fi
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
export TMPDIR="$X/artifacts/tmp" XDG_CACHE_HOME="$X/artifacts/cache"
export HF_HOME="$XDG_CACHE_HOME/hf" TORCH_HOME="$XDG_CACHE_HOME/torch" TRITON_CACHE_DIR="$XDG_CACHE_HOME/triton"
export TORCHINDUCTOR_CACHE_DIR="$XDG_CACHE_HOME/inductor" CUDA_CACHE_PATH="$XDG_CACHE_HOME/cuda" VLLM_CACHE_ROOT="$XDG_CACHE_HOME/vllm"
export FLASHINFER_WORKSPACE_BASE="$XDG_CACHE_HOME/flashinfer" MPLCONFIGDIR="$XDG_CACHE_HOME/matplotlib"
export PYTHONPATH="$X/scripts:$D/repos/CodeVideoModel"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME" "$CUDA_CACHE_PATH" "$HF_HOME"
cd "$X"
exec "$@"
