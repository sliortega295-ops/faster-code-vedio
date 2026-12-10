#!/usr/bin/env python3
"""Offline integrity check: imported source bytes, release bytes, scene artifacts."""
import hashlib
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

def read(p):
    return json.loads(p.read_text())

def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    release = read(ROOT/"provenance/source_manifest.json")
    for rel, record in release["files"].items():
        p = ROOT/rel
        assert p.is_file() and sha(p)==record["sha256"], f"Missing or changed: {rel}"
        if record["byte_identical"]:
            assert record["sha256"]==record["source_sha256"], rel
    frozen = release["v42_frozen_sources_verified"]
    for name, h in frozen.items():
        assert sha(ROOT/"experiments/20261207-p15-v42-beat-cvm/scripts"/name)==h
    assert sha(ROOT/"third_party/three.module.js") == release["three_r160_sha256"]
    scenes=read(ROOT/"examples/frozen_scenes.json")["scenes"]
    assert len(scenes)==32
    for row in scenes:
        for k in ("final_inventory","final_plan","final_ir","proxy","render_prompt"):
            a=row[k]
            assert sha(ROOT/a["path"])==a["sha256"], (row["task"],k)
    matched=read(ROOT/"examples/full32_matched_inputs.json")["cases"]
    assert len(matched)==32 and sum(x["cvm_proxy"] is not None for x in matched)==28
    for row in matched:
        for k in ("cvm_proxy","style_ref","original_prompt"):
            a=row.get(k)
            if a:
                assert sha(ROOT/a["path"])==a["sha256"], (row["task"],k)
    details=Counter(r["kind"] for r in release["files"].values())
    print(json.dumps({"status":"PASS","imported_files":len(release["files"]),
                      "frozen_v42_files":len(frozen),"frozen_scenes":len(scenes),"matched_full20_refs":32,"matched_cvm_proxies":28,
                      "kinds":dict(details)},indent=2))

if __name__=="__main__":
    main()
