# Faster Code-to-Video · BAM-4D

**Bandwidth-Aligned Minimal Procedural Control for Fast Code-to-Video Generation**

Public research snapshot · frozen `BAM-4D v4.2` · experiments P1–P19

[中文说明](docs/README_zh.md) · [Method](docs/METHOD.md) · [Results & tables](docs/RESULTS.md) · [Experiments](docs/EXPERIMENTS.md) · [Gallery](docs/GALLERY.md) · [Reproduction](docs/REPRODUCIBILITY.md)

![BAM-4D system sketch](figures/method_overview.svg)

BAM-4D replaces expensive agent-authored rendering programs with compact, declarative
4D scene state and a trusted deterministic compiler. It specifies the geometry,
identities, layout, motion, camera and visible events needed for downstream video
guidance; it does not attempt to encode every photorealistic detail. The system
includes a stateful-vs-stateless verification study, bandwidth-sensitive RGB/ID
rendering, and optional early video probing with draft-style recycling.

## Main results

### 32 tasks, H3, seed 42 (P18)
12 Dev-Medium + 12 unseen Holdout-Medium + 8 Hard prompts. Both coding methods
use matched Full20 style mosaics; the routed system is reported separately.

| Method | Delivered | Task score (all 32) ↑ | Valid-only score ↑ | Strict pass ↑ | Appearance ↑ | Mean known coding tokens ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Pure H3 | 32/32 | 0.434 | 0.434 | 9/32 | 0.918 | 0 |
| CVM-Qwen + Full20 | 28/32 | 0.546 | 0.624 | 15/32 | 0.487 | 462.6K |
| **BAM v4.2 + Full20** | **32/32** | **0.634** | **0.634** | **20/32** | 0.643 | **40.8K** |
| Routed BAM (Fork@8+2 + Draft-Mosaic) | 32/32 | 0.523 | 0.523 | 15/32 | 0.730 | 29.2K |

**11.35× fewer known coding tokens than CVM-Qwen** on the Full32 benchmark.
On Medium24 alone: 0.691 all-task score vs CVM 0.538 and Pure H3 0.408,
20/24 strict passes vs 14/24 and 9/24 respectively.

The main metric mixes normalized Medium non-VLM scores and Hard task scores.
CVM coding non-deliveries count as zero in all-task means; appearance is
measured on delivered videos. Token compression is not a wall-clock speedup.
Standalone BAM remains below CVM on the Hard-8 physical subset.

### Generalization: untouched Holdout-12, three downstream seeds (P16/P18)

| Method | All-task task score (mean ± SD across seeds) | Strict passes /36 |
|---|---:|---:|
| Pure H3 | 0.574 ± 0.100 | 20 |
| CVM-Qwen | 0.477 ± 0.040 | 19 |
| **Frozen BAM v4.2** | **0.688 ± 0.031** | **26** |

Paired task-cluster bootstrap BAM − CVM: **+0.211**, 95% CI [+0.006, +0.429]
over all 12 tasks. On common valid-9: 0.711 vs 0.636; the paired confidence
interval includes zero. BAM beats CVM point estimates for every tested seed,
but does not beat Pure H3 on every seed. Coding was held fixed across seeds.

![Three-seed held-out robustness](experiments/20261208-p18-hard8-cvm-and-3seed-holdout/artifacts/figures/p18_holdout_3seed_robustness.png)

### Renderer reuse: H3, Wan2.1-Fun, EdenLive (P19)

Same frozen Holdout-12 proxy pool, no new coding. Native renderer settings and
conditioning adapters; not equal-compute comparisons.

| Renderer | Pure | CVM-Qwen | BAM v4.2 | BAM strict pass |
|---|---:|---:|---:|---:|
| MiniMax-H3 | 0.526 | 0.435 | 0.669 | 9/12 |
| Wan2.1-Fun 1.3B (depth) | 0.353 | 0.469 | 0.717 | 10/12 |
| EdenLive 5B (RGB) | unsupported | 0.372 | 0.571 | 9/12 |

All-task score. CVM's 3 failed deliveries are counted as zero in every
renderer. On the common delivered-9, all three BAM−CVM intervals include zero.
Wan's pure baseline uses the *same* Fun checkpoint, no control. Eden's frozen
checkpoint needs RGB/first-frame conditioning, and many outputs nearly copy
the abstract proxy; this is evidence of control reuse, not photorealism.

![Actual frozen Holdout videos across renderers](experiments/20261208-p19-cross-renderer-generality/artifacts/figures/p19_cross_renderer_holdout_grid.png)

## Three method components and evidence

| Component | Implementation | Experimental evidence |
|---|---|---|
| Compact scene IR + compiler | [ir_v42.py](experiments/20261207-p15-v42-beat-cvm/scripts/ir_v42.py), [runtime](experiments/20261207-p15-v42-beat-cvm/scripts/bam4d_v42_runtime.js), [prompts](experiments/20261207-p15-v42-beat-cvm/scripts/v42_prompts.py) | [P10 bandwidth probes](experiments/20261206-p10-bandwidth-science/reports/p10_part1_report.md), [P17 12×7 ablation](experiments/20261208-p17-insight1-e4-medium-scale/reports/p17_insight1_report.md), [P19](experiments/20261208-p19-cross-renderer-generality/reports/p19_cross_renderer_report.md) |
| Dual-Ruler validation + bounded stateless repair | [v42_runner.py](experiments/20261207-p15-v42-beat-cvm/scripts/v42_runner.py), [coding loop](experiments/20261207-p15-v42-beat-cvm/scripts/p15_coding.py) | [P12 five-arm study](experiments/20261207-p12-markov-repair-ablation/reports/p12_ablation_report.md), [P15 v4.2](experiments/20261207-p15-v42-beat-cvm/reports/p15_v42_report.md) |
| Fork-and-Jump routing + recycled mosaic | [fork sampler](experiments/20261206-p11-fork-jump-pilot/scripts/fork_worker.py), [online router](experiments/20261207-p13-insight3-medium-scale/scripts/p13_gate.py), [mosaic](experiments/20261207-p15-v42-beat-cvm/scripts/mosaic.py) | [P11 trajectory parity](experiments/20261206-p11-fork-jump-pilot/reports/p11_fork_jump_report.md), [P13 routing](experiments/20261207-p13-insight3-medium-scale/reports/p13_insight3_report.md) |

Important limits: P10 Part 2 was **not run** after the preregistered hold gate.
P12 supports flatter context growth, not automatic quality/latency gains;
the original hierarchical repair arm was not superior. P13's draft and routing
methods trade quality against compute. All of these negative results remain in
the repository.

## Quick start — no GPU, no API key, no model weights

Python 3.10+ recommended. Run the actual frozen compiler and verify the data:

```bash
python -B scripts/verify_snapshot.py
python -B -m unittest discover -s tests -v
python -B scripts/build_result_tables.py
python -B scripts/cpu_demo.py --mode lower --out runs/lowered
```

For headless Three.js validation and a real 124-frame proxy:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-cpu.txt
python -m playwright install chromium   # or use --chrome /path/to/chromium
# ffmpeg and ffprobe must also be available on PATH.
python scripts/cpu_demo.py --mode validate --video --out runs/proxy
```

The demo reuses the original P15 compiler and JavaScript runtime; it leaves all
frozen inputs untouched and never calls a language/video model. If the original
Qwen tokenizer is available, pass `--tokenizer /path/to/tokenizer.json` to
reproduce diagnostic token counting; otherwise the demo uses a conservative
byte bound. The portable MP4 check is local metadata validation, not a claim
that the external CVM check was run.

**Inspect the 32 real frozen scenes in 3D:** start a local static server
(`python -m http.server 8765 --bind 127.0.0.1`) and open
[`examples/viewer.html`](examples/viewer.html) at
http://127.0.0.1:8765/examples/viewer.html. This replays the real stored fitted
IR, not an image approximation. [Examples and matched output clips](examples/README.md).

## Repository layout

```text
experiments/     P1–P19 source, protocols, reports, CSVs, key figures
  ...p15-.../scripts/    exact SHA256-frozen v4.2 implementation
  ...p16-.../            untouched holdout and paired evidence
  ...p18-.../            complete 32-task and 3-seed results
  ...p19-.../            depth/RGB cross-renderer adapters and results
baselines/       frozen P9 CVM-Qwen harness (original-source hash provenance)
examples/        synthetic CPU input, index of 32 real IRs, code comparison,
                 replay viewer and matched video links
results/         compact recalculable main/seed/renderer/ablation CSVs
figures/         current method sketch and earlier explanatory diagrams
scripts/         offline verification, CPU/demo wrapper and table generation
tests/           CPU compiler tests including all 32 frozen scenes
provenance/      imported source vs export SHA256s and exclusions
third_party/     exact Three.js r160 module and its MIT license
docs/            methodology, result tables, reproduction and figure index
```

The original stage layout is kept for scientific traceability. Historical
machine-specific path references and private operational metadata in some
reports/scripts are sanitized in this publication copy; the original 18-file
v4.2 frozen source set is byte-identical. External model weights, complete
datasets, credentials, runtime logs, and the bulk video archive are not included.
The supplied receipts explicitly distinguish omitted media from delivered
outputs. Full GPU reproduction requires the original model and dataset access,
compatible environments, and authorized GPUs; see [Reproduction](docs/REPRODUCIBILITY.md).

**Status:** publicly readable research snapshot, not a finalized paper, an
unrestricted open-source license, or a universal renderer/physics guarantee.
