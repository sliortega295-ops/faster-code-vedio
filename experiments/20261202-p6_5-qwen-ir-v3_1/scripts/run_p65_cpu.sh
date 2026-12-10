#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export CUDA_VISIBLE_DEVICES="" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
python3 scripts/build_v3_runtime.py > logs/build_v31.log 2>&1
# Test the compiler and protocol in the validated remote environment.
python3 -m unittest discover -s tests -p 'test_ir_v3.py' > logs/compiler_unittests.log 2>&1
python3 -m unittest discover -s tests -p 'test_protocol.py' > logs/protocol_unittests.log 2>&1
bash scripts/p4_env.sh cvm python tests/test_cpu_runtime.py > logs/cpu_runtime_tests.log 2>&1 &
P=$!
bash scripts/p4_env.sh cvm python scripts/replay_v30.py > logs/offline_replay.log 2>&1 &
R=$!
set +e
wait "$P";a=$?
wait "$R";b=$?
set -e
python3 - "$a" "$b" <<'PY'
import json,sys,datetime,pathlib
p=pathlib.Path("reports/cpu_precheck.json");a,b=map(int,sys.argv[1:]);r={"status":"PASS" if a==0 and b==0 else "FAIL","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"unittests":"PASS","runtime_exit":a,"replay_exit":b,"gpu_visible":""};p.write_text(json.dumps(r,indent=2)+"\n");print(r)
PY
test "$a" -eq 0 && test "$b" -eq 0
