"""Verify the frozen evidence and publish ONLY the authorized local report revision."""
from pathlib import Path
import csv
import hashlib
import json
import math
import os
import stat
import tempfile
from datetime import datetime, timezone

A = Path(__file__).resolve().parents[1]
B = A.parent
R = A / "reports"
P9 = B / "20261204-p9-cvm-medium12-cost"
BACKUP = A / "artifacts/evidence/original_synced"
REMOTE = "experiments/20261204-p9-cvm-medium12-cost"


def read(p):
    return json.loads(p.read_text())


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_manifest(root, allow_archived_report=False):
    manifest = root / "reports/sync_manifest.json"
    files = read(manifest)["files"]
    result = {"path": str(root), "manifest_sha256": sha(manifest), "manifest_files": len(files), "same_path_hash_matches": 0, "archived_original_matches": 0, "mismatches": []}
    for name, expected in files.items():
        path = root / name
        if path.is_file() and sha(path) == expected:
            result["same_path_hash_matches"] += 1
        elif allow_archived_report and name == "reports/p9_report.md" and sha(BACKUP / "p9_report.md") == expected:
            result["archived_original_matches"] += 1
        else:
            result["mismatches"].append(name)
    assert not result["mismatches"], result
    return result


def verify_timing():
    tables = {}
    for name in ("p9_latency_breakdown_corrected.csv", "p9_all_methods_latency_corrected.csv", "p9_latency_component_means_corrected.csv"):
        rows = list(csv.DictReader((R / name).open()))
        fields = [k for k in rows[0] if k.endswith("_s") or k.endswith("_s_mean")]
        values = [float(r[k]) for r in rows for k in fields if r[k]]
        assert all(math.isfinite(v) and v >= 0 for v in values), name
        tables[name] = {"rows": len(rows), "nonempty_time_values": len(values), "negative_or_nonfinite_values": 0}
    rows = list(csv.DictReader((R / "p9_latency_breakdown_corrected.csv").open()))
    errs = []
    for r in rows:
        f = lambda k: float(r[k])
        errs.extend([
            abs(f("llm_recorded_request_wall_s") + f("cpu_render_wall_s") + f("other_active_wait_and_overhead_s") - f("active_worker_wall_s")),
            abs(f("active_worker_wall_s") + f("between_worker_gap_s") - f("first_launch_to_last_exit_s")),
        ])
        if r["final_h3_service_s"]:
            errs.append(abs(f("active_worker_wall_s") + f("source_pure_h3_s") + f("final_h3_service_s") - f("paired_observed_active_service_sum_s")))
    assert len(rows) == 12 and max(errs) < 0.001
    return {"tables": tables, "maximum_reconstruction_error_s": max(errs), "all_components_nonnegative": True}


def verify_scores():
    original = read(P9 / "reports/p9_main_summary.json")
    corrected = read(R / "p9_main_summary_corrected.json")
    assert original["rows"] == corrected["rows"]
    cvm = [r for r in original["rows"] if r["method"] == "cvm_qwen_medium"]
    delivered = [r for r in cvm if r["generation_status"] == "PASS"]
    failed = [r for r in cvm if r["generation_status"] != "PASS"]
    assert len(cvm) == 12 and len(delivered) == 11 and [r["pilot"] for r in failed] == ["tc_count_0109"]
    scores = [r["original_score"] for r in delivered]
    valid, all12 = sum(scores) / 11, sum(scores) / 12
    reported = next(r for r in corrected["delivery_adjusted_main_table"] if r["method"] == "cvm_qwen_medium")
    assert math.isclose(valid, reported["original_score_mean_valid"], abs_tol=1e-12)
    assert math.isclose(all12, reported["original_score_delivery_adjusted_zero_missing"], abs_tol=1e-12)
    return {"original_score_rows_unchanged": len(original["rows"]), "cvm_attempted": 12, "cvm_delivered": 11, "cvm_undelivered": ["tc_count_0109"], "cvm_valid_mean": valid, "cvm_delivery_adjusted_mean": all12, "frozen_status": original["status"], "revised_audit_status": corrected["audit_status"]}


def main():
    local = read(R / "local_original_integrity.json")
    remote = read(R / "remote_original_integrity.json")
    assert local["status"] == remote["status"] == "PASS"
    assert local["verified_files"] == remote["verified_files"] == 189
    assert local["original_sync_manifest_sha256"] == remote["manifest_sha256"] == sha(P9 / "reports/sync_manifest.json")
    assert remote["frozen_source_count"] + remote["frozen_local_input_count"] == 470
    assert remote["evaluation_receipts_verified"] == 44
    assert remote["gpu_release"] == remote["coding_gpu_release"] == "PASS"
    assert not remote["frozen_mismatches"] and remote["no_old_job_launch"]
    for name in ("sync_manifest.json", "controller_done.json", "local_sync.json"):
        assert sha(BACKUP / name) == sha(P9 / "reports" / name), name
    original_hash = local["original_report_sha256"]
    archived = BACKUP / "p9_report.md"
    assert sha(archived) == original_hash
    before = check_manifest(P9, allow_archived_report=True)
    historical = [check_manifest(B / d) for d in ("20261204-p7_5-h3-fullframe-ref", "20261204-p8-v32-main20")]
    timing = verify_timing()
    scores = verify_scores()
    report = P9 / "reports/p9_report.md"
    revision = R / "p9_report_audited.md"
    new_hash = sha(revision)
    assert sha(report) in (original_hash, new_hash), "Unexpected report edit; do not overwrite"

    # The user explicitly requested revision of this local report. All original
    # synced files, JSON/CSV/receipts, and remote artifacts remain untouched.
    if sha(report) == original_hash:
        fd, tmp = tempfile.mkstemp(prefix=".p9_report_audit_", dir=report.parent)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(revision.read_bytes())
                f.flush()
                os.fsync(f.fileno())
            os.chmod(tmp, stat.S_IMODE(report.stat().st_mode))
            os.replace(tmp, report)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    assert sha(report) == new_hash
    after = check_manifest(P9, allow_archived_report=True)
    assert after["same_path_hash_matches"] == 188 and after["archived_original_matches"] == 1
    assert sha(BACKUP / "p9_report.md") == original_hash
    artifacts = {}
    for path in sorted(A.rglob("*")):
        if path.is_file() and path != R / "audit_seal.json" and "__pycache__" not in path.parts:
            artifacts[str(path.relative_to(A))] = {"sha256": sha(path), "bytes": path.stat().st_size}
    seal = {
        "status": "SEALED_WITH_ONE_CODING_FAILURE",
        "at_utc": datetime.now(timezone.utc).isoformat(),
        "original_remote_campaign_status": "PARTIAL",
        "scope": "CPU-only / local derived report revision; remote read-only evidence collection. No GPU jobs, model inference, rendering, or evaluation reruns.",
        "remote_original_path": REMOTE,
        "verified_original_sync_files_before_audit": 189,
        "original_sync_manifest_sha256": local["original_sync_manifest_sha256"],
        "verified_frozen_inputs": 470,
        "verified_delivered_videos": 11,
        "verified_evaluation_receipts": 44,
        "historical_gpu_release_receipts": {"coding": "PASS", "generation_and_evaluation": "PASS"},
        "before_publication_manifest": before,
        "after_publication_manifest": after,
        "unchanged_historical_local_manifests": historical,
        "intentional_local_report_revision": {"path": str(report), "new_sha256": new_hash, "original_sha256": original_hash, "original_backup": str(archived), "remote_report_unchanged": True},
        "timing_verification": timing,
        "score_verification": scores,
        "audit_artifact_count": len(artifacts),
        "audit_artifact_manifest": artifacts,
    }
    (R / "audit_seal.json").write_text(json.dumps(seal, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: v for k, v in seal.items() if k != "audit_artifact_manifest"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
