#!/usr/bin/env bash
set -uo pipefail
X="$(cd "$(dirname "$0")/.." && pwd)"
cd "$X"
export CUDA_VISIBLE_DEVICES=""
manifest="$X/configs/p10_manifest.json"
if [ -f "$X/configs/p10_manifest_effective.json" ]; then manifest="$X/configs/p10_manifest_effective.json"; fi
echo "$(date -u +%FT%TZ) P10 Phase B: Part 1 ONLY"
scripts/env.sh system python3 -B scripts/controller.py --manifest "$manifest"
rc=$?
echo "$(date -u +%FT%TZ) controller exit=$rc"
if [ -f reports/phase_b_terminal.json ] && [ -f reports/cleanup.json ]; then
  scripts/env.sh qwen python -B scripts/objective.py --workers 10 >logs/objective_cpu.log 2>&1
  orc=$?
  scripts/env.sh system python3 -B scripts/report.py --manifest "$manifest" >logs/report.log 2>&1
  rrc=$?
else
  orc=125
  rrc=125
fi
export STAGE_RC="$rc" OBJECTIVE_RC="$orc" REPORT_RC="$rrc"
scripts/env.sh system python3 -B - <<'PY'
from common import *
x=load(X/"reports/p10_part1_summary.json");cl=load(X/"reports/cleanup.json")
write(X/"reports/stage_done.json",dict(stage="P10",part=1,at=now(),status="SEALED" if x.get("status")=="SEALED" and cl.get("status")=="PASS" and int(os.environ["REPORT_RC"])==0 else "PARTIAL",controller_exit=int(os.environ["STAGE_RC"]),objective_exit=int(os.environ["OBJECTIVE_RC"]),report_exit=int(os.environ["REPORT_RC"]),generation_passed=x.get("generated"),cleanup=cl.get("status"),part2_queued=False,report_sha256=sha(X/"reports/p10_part1_report.md") if (X/"reports/p10_part1_report.md").exists() else None))
PY
echo "$(date -u +%FT%TZ) P10 Part1 STOP. No Part2 execution."
