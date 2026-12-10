# Reproducibility and release scope

## Fast offline verification

Run from repository root:

```bash
python -B scripts/verify_snapshot.py
python -B -m unittest discover -s tests -v
python -B scripts/build_result_tables.py
```

These commands do not access a GPU, network, or any provider key. The six
compiler tests exercise the actual v4.2 lowering code, including loading all
32 delivered frozen IR input pairs. They do not test downstream video quality.

The optional `scripts/cpu_demo.py` uses a disposable workspace laid out as
the original stage expected, loads the byte-identical trusted runtime and
Three.js module, and operates only on synthetic or supplied declarative IR.
It is deliberately separate from the historical harness. The original GPU
results are not regenerated. To run all nine frozen CPU invariants:

```bash
pip install -r requirements-cpu.txt
python -m playwright install chromium
# FFmpeg and FFprobe on PATH; optional exact Qwen tokenizer:
python scripts/cpu_demo.py --mode preflight --out runs/preflight
# Render a particular stored scene using its frozen fitted camera:
python scripts/cpu_demo.py --task tc_motion_0067 --video --out runs/example
```

Use `--tokenizer /path/to/Qwen3.8-27B/tokenizer.json` for the original
diagnostic-token measurements. If absent, the new demo uses a conservative
UTF-8-byte diagnostic bound; all geometry/visibility checks still use the
unchanged runtime. The demo encodes 960×544, 124 frames at 24 FPS with FFmpeg
and checks the dimensions, frame count, rate and absence of audio locally.
For an official CVM acceptance result use the original `v42_runner.py` in a
compatible external CVM installation. A local browser or FFmpeg version may
alter pixels or encoded bytes; this demo is not a claim of benchmark replay
parity on another machine.

## Historical source and evidence

- `experiments/<stage>/scripts/` preserves the recorded algorithm,
  evaluation, and experiment adapters in their actual stage layout.
- `provenance/source_manifest.json` records every imported file's original
  SHA256, release SHA256, size and exact-byte flag. The 18 frozen P15
  source files and Three.js r160 pass the original digest checks.
- Some archived path strings and non-scientific process metadata are
  sanitized in this private release. Where bytes differ, the manifest says
  so; any checksums nested in archived receipts refer to the original sealed
  artifacts. Do not compare a redacted report byte-for-byte with the original
  report SHA and call that a scientific drift. `verify_snapshot.py` checks
  both identities where appropriate.
- `examples/frozen_scenes.json` points to all 32 authentic scene inventories,
  plans, fitted IRs, render prompts and proxy MP4s. It keeps accepted and
  budget-exhausted cases. CVM's 28 delivered proxy MP4s and selected generated
  source files are also retained.
- Primary evaluation tables, original/corrected cost accounting, and
  per-condition receipts are retained. References to bulk video files or
  unavailable historical directories are provenance, not broken claims that
  all media or external dependencies were shipped.
- P9's corrected wall-clock accounting in
  [the supervision audit](../experiments/20261204-p9-supervision-audit/reports/p9_report_audited.md)
  takes precedence over the older latency table with overlapping intervals.
- This is a curated private collaboration copy. It omits full dataset
  mirrors, model weights, credentials, other researchers' process details,
  raw LLM transcripts, historical caches, and most raw videos. A sample of
  matched rendered output clips is included and indexed in Examples.

## Full video-generation research environment

The recorded historical scripts use a separate workspace layout:

```text
BAM4D_WORKSPACE/
  experiments/<original-stage-name>/scripts/
  experiments/<original-stage-name>/configs/
  experiments/<original-stage-name>/artifacts/vendor/three.module.js
  repos/{CodeVideoModel,MiniMax-H3,EdenLive,Coda,...}/
  models/{Qwen3.8-27B,MiniMax-H3-ref2va,Wan2.1-Fun-1.3B-Control,EdenLive,...}/
  datasets/{CodeVideoBench,T2V-CompBench,VGIF-Bench,PhyGenBench}/
  envs/{cvm,qwen,edenlive,coda,...}/
  tools/bin/{ffmpeg,ffprobe}
```

Use the upstream projects and models subject to their original licenses and
access requirements. The following repository revisions were observed
read-only on the research host when the snapshot was assembled (stage-specific
receipts provide the relevant historical hashes):

| External source | Git revision |
|---|---|
| [CodeVideoModel](https://github.com/code-video-model/CodeVideoModel) | `404e03d67c2977b441622ce94411470bb84984a8` |
| [MiniMax-H3](https://github.com/MiniMax-AI/MiniMax-H3) | `199b7d0e1fd95e7b3eafa8c15eca692534142427` |
| [EdenLive](https://github.com/VAST-AI-Research/EdenLive) | `2ea01626e6eaa32592a3b466d99d9739ceca35b0` |
| [Coda](https://github.com/FrankYang-17/Coda) | `757ccb0fb1afbff7fb73d8199f8b84b68d5885d9` |

The precise model-definition/checkpoint/adapter receipts are in P7/P19,
including the native Fun no-control branch and depth-polarity check.
The original H200 envs used Playwright 1.62.0, tokenizers 0.22.2,
NumPy 2.2.6, Pillow 12.3.0; the Qwen service included vLLM 0.24.0.
Do not execute historical host-specific coordinators verbatim on a shared
server. Adapt the external paths, runtime versions and GPU leasing rules
in an isolated *new* run. Do not overwrite experiment archives or signal
other users' processes. No GPU job launches automatically when cloning or
running the portable checks.

### Reproduction map

| Evidence | Configuration and code |
|---|---|
| Frozen v4.2/Qwen coding pipeline | [P15 sources](../experiments/20261207-p15-v42-beat-cvm/scripts/), [source freeze](../experiments/20261207-p15-v42-beat-cvm/reports/v42_frozen_manifest.json) |
| Untouched Holdout-12 protocols | [P16 manifest](../experiments/20261207-p16-unseen-holdout-beat-cvm/configs/holdout12_manifest.json), [sampling receipt](../experiments/20261207-p16-unseen-holdout-beat-cvm/reports/holdout12_sampling_receipt.json) |
| Main frozen CVM baseline | [P9 source archive](../baselines/cvm_qwen_frozen/), [original P9 hash receipt](../experiments/20261207-p16-unseen-holdout-beat-cvm/reports/p9_freeze_verification.json) |
| Non-VLM evaluation | [objective worker](../experiments/20261207-p15-v42-beat-cvm/scripts/objective_worker.py), [calibrated matching](../experiments/20261207-p15-v42-beat-cvm/scripts/calibrated_matching.py), [sensitivity](../experiments/20261207-p15-v42-beat-cvm/scripts/sensitivity.py) |
| Blind semantic/style review | [VLM adapters](../experiments/20261207-p15-v42-beat-cvm/scripts/p15_eval_dynamic.py), [Hard eval](../experiments/20261207-p15-v42-beat-cvm/scripts/evaluate_p3.py) |
| Renderer bandwidth and fidelity | [P10](../experiments/20261206-p10-bandwidth-science/), [P17](../experiments/20261208-p17-insight1-e4-medium-scale/), [P19](../experiments/20261208-p19-cross-renderer-generality/) |
| Fork-and-Jump and style recycling | [P11](../experiments/20261206-p11-fork-jump-pilot/), [P13](../experiments/20261207-p13-insight3-medium-scale/) |
| Downstream robustness | [P18](../experiments/20261208-p18-hard8-cvm-and-3seed-holdout/) |

No new public license is granted by this snapshot. External components retain
their respective terms; the bundled Three.js r160 build is MIT-licensed.
