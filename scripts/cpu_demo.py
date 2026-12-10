#!/usr/bin/env python3
"""Portable CPU wrapper around the *unchanged* P15 v4.2 algorithm.

No model calls, CUDA, remote commands, dataset download, or agent JS execution.
The original frozen scripts remain untouched; paths are satisfied in a temporary
workspace. The optional local video check is not the upstream cvm.check_video.
"""
import argparse
import base64
import copy
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "experiments/20261207-p15-v42-beat-cvm/scripts"
VENDOR = ROOT / "third_party/three.module.js"


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def safe_output(path):
    p = Path(path).resolve()
    if p.is_relative_to(ROOT / "experiments") or p.is_relative_to(ROOT / "provenance"):
        raise ValueError("Use a new output directory, never a frozen research directory")
    if p.exists() and any(p.iterdir()):
        raise ValueError(f"Output directory is not empty: {p}")
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_inputs(args):
    if args.task:
        s = next((s for s in read(ROOT / "examples/frozen_scenes.json")["scenes"] if s["task"] == args.task), None)
        if s is None:
            raise ValueError(f"Unknown frozen task {args.task}")
        return read(ROOT / s["final_inventory"]["path"]), read(ROOT / s["final_plan"]["path"]), ROOT / s["final_ir"]["path"]
    inv = args.inventory or ROOT / "examples/synthetic/inventory.json"
    plan = args.plan or ROOT / "examples/synthetic/plan.json"
    return read(inv), read(plan), None


def setup_workspace(path, tokenizer):
    # Relative layout required by common.py and v42_runner.py.
    base = Path(path)
    stage = base / "experiments" / "cpu-demo"
    code = stage / "scripts"
    code.mkdir(parents=True)
    for name in ("common.py", "ir_v42.py", "v42_runner.py", "bam_runner.py",
                 "bam4d_v42_runtime.js", "v42_prompts.py", "p15_cpu_preflight.py"):
        shutil.copy2(FROZEN / name, code / name)
    vendor = stage / "artifacts/vendor"
    vendor.mkdir(parents=True)
    (vendor / "three.module.js").symlink_to(VENDOR)
    tools = base / "tools/bin"
    tools.mkdir(parents=True)
    for tool in ("ffmpeg", "ffprobe"):
        executable = shutil.which(tool)
        if not executable:
            raise RuntimeError(f"Install {tool} and put it on PATH")
        (tools / tool).symlink_to(Path(executable).resolve())
    if tokenizer:
        model = base / "models/Qwen3.8-27B"
        model.mkdir(parents=True)
        (model / "tokenizer.json").symlink_to(Path(tokenizer).resolve(strict=True))
    sys.path.insert(0, str(code))
    return stage


def use_chrome(runner, chrome):
    if not chrome:
        return
    candidate = shutil.which(chrome) or chrome
    if not Path(candidate).is_file():
        raise FileNotFoundError(chrome)
    original = runner.browser
    def launch(pw, server):
        browser_type = type(pw.chromium)
        original_launch = browser_type.launch
        def configured(self, *a, **kw):
            kw.setdefault("executable_path", str(Path(candidate).resolve()))
            return original_launch(self, *a, **kw)
        with patch.object(browser_type, "launch", configured):
            return original(pw, server)
    runner.browser = launch


def encode_proxy(runner, ir_path, output):
    """Run the exact fitted scene and RGB runtime; check native shape locally."""
    import common
    from playwright.sync_api import sync_playwright
    server = runner.V4Server()
    start = time.perf_counter()
    dest = output / "proxy.mp4"
    partial = output / "proxy.partial.mp4"
    p = None
    try:
        with sync_playwright() as pw:
            browser, page, errors = runner.browser(pw, server)
            try:
                compiled = page.evaluate("i=>window.BAM.compile(i)", read(ir_path))
                if not compiled["ok"]:
                    raise ValueError(compiled)
                page.evaluate("window.BAM4.initEvents()")
                first, last, again = page.evaluate("ids=>window.BAM4.frames(ids)", [0, 123, 0])
                assert first == again, "non-deterministic seek"
                cmd = [shutil.which("ffmpeg"), "-v", "error", "-y", "-f", "image2pipe",
                       "-vcodec", "png", "-framerate", "24", "-i", "pipe:0", "-an",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-threads", "2",
                       "-crf", "19", str(partial)]
                p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                for start_frame in range(0, common.FRAMES, 8):
                    frames = list(range(start_frame, min(start_frame + 8, common.FRAMES)))
                    for png in page.evaluate("ids=>window.BAM4.frames(ids)", frames):
                        p.stdin.write(base64.b64decode(png, validate=True))
                p.stdin.close()
                if p.wait(timeout=120):
                    raise RuntimeError("FFmpeg returned a failure")
                if errors:
                    raise RuntimeError(errors)
                meta = common.probe(partial)
                common.check_shape(meta)
                assert meta["audio_streams"] == 0
                partial.replace(dest)
                meta["path"] = str(dest)
                write(output / "portable_render.json", {
                    "status": "PASS", "scope": "CPU demo only",
                    "metadata_check": "PASS", "official_cvm_check_video": "NOT_RUN",
                    "deterministic_seek": True, "video": meta,
                    "seconds": time.perf_counter() - start,
                    "ir_sha256": common.sha(ir_path)})
            finally:
                browser.close()
    finally:
        if p is not None and p.poll() is None:
            p.terminate()
            p.wait(timeout=15)
        server.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["lower", "validate", "preflight"], default="validate")
    ap.add_argument("--out", type=Path, required=True, help="a new, empty output folder")
    ap.add_argument("--inventory", type=Path)
    ap.add_argument("--plan", type=Path)
    ap.add_argument("--task", help="optional ID from examples/frozen_scenes.json")
    ap.add_argument("--tokenizer", type=Path, help="original Qwen tokenizer.json, for exact diagnostic counts")
    ap.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium"),
                    help="optional local Chromium binary; otherwise Playwright browser")
    ap.add_argument("--video", action="store_true", help="encode 124-frame demo proxy after validation")
    a = ap.parse_args()
    if bool(a.inventory) != bool(a.plan):
        ap.error("--inventory and --plan must be supplied together")
    if a.task and a.inventory:
        ap.error("choose either --task or explicit inventory/plan")
    out = safe_output(a.out)
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    if a.mode == "lower":
        sys.path.insert(0, str(FROZEN))
        from ir_v42 import lower
        inventory, plan, _ = get_inputs(a)
        ir, meta = lower(inventory, plan)
        write(out / "pre_camera_ir.json", ir)
        write(out / "lower_meta.json", meta)
        print("PASS: exact frozen IR lowering (camera fitting not run)")
        return 0
    with tempfile.TemporaryDirectory(prefix="bam4d-cpu-") as temp:
        stage = setup_workspace(temp, a.tokenizer)
        import common
        import v42_runner as runner
        use_chrome(runner, a.chrome)
        # Only a portable demo, never benchmark accounting. Geometry checks are
        # unchanged. Without the real tokenizer use a conservative UTF-8 byte
        # count solely for the bounded diagnostic formatter.
        if not a.tokenizer:
            runner.tok = lambda text: len(text.encode("utf-8"))
        write(out / "demo_protocol.json", {
            "gpu_used": False, "model_calls": 0, "data": "frozen or synthetic IR",
            "diagnostic_count": "original Qwen tokenizer" if a.tokenizer else "UTF-8 byte upper bound (demo only)",
            "browser": Path(a.chrome).name if a.chrome else "playwright managed",
            "frozen_algorithm": "P15 v4.2", "benchmark_reproduction_claim": False})
        if a.mode == "preflight":
            import p15_cpu_preflight as preflight
            preflight.browser = runner.browser
            preflight.main()
            shutil.copytree(stage / "artifacts/figures/cpu_preflight_v42", out / "figures")
            shutil.copy2(stage / "reports/cpu_preflight_v42.json", out / "cpu_preflight_v42.json")
            print("PASS: frozen CPU invariants; see", out)
            return 0
        inventory, plan, frozen_ir = get_inputs(a)
        result = runner.run(inventory, plan, out)
        if not result.get("compile_ok") or result.get("status") != "PASS":
            print("FAIL:", result.get("diagnostics"), result.get("error"))
            return 1
        # For archived scenes, use the stored fitted IR for the media replay.
        # Separate re-validation receipts retain the current browser's result.
        replay_ir = frozen_ir or out / "lowered_ir.json"
        if a.video:
            encode_proxy(runner, replay_ir, out)
        else:
            review = runner.render(replay_ir, out / "review", "review")
            if review["status"] != "PASS":
                print("Review render failed")
                return 1
        print(json.dumps({k: result.get(k) for k in ("status", "compile_ok", "dual_pass", "gate_pass", "diagnostics")}, ensure_ascii=False))
        return 0

if __name__ == "__main__":
    raise SystemExit(main())
