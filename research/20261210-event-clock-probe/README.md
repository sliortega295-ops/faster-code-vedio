# Exploratory research checkpoint: semantic scene-clock compilation

**CPU source contract and historical discovery only. No new H3 / Wan / Eden
generation, no claimed downstream improvement, no measured speedup.** The
published BAM-4D v4.2 main results and all earlier experiments are unchanged.
This branch is for collaborative falsification.

## Why this candidate

Reference-token sparsification as the central contribution is not pursued:
[PCRG](https://arxiv.org/abs/2611.22717) and
[CodecOPSD](https://arxiv.org/abs/2611.31184) already prune reference tokens in
MiniMax-H3-like stacks. [WorldDraft](https://arxiv.org/abs/2611.16217),
[ProxyGenBench](https://arxiv.org/abs/2611.34457),
[SceneAlign](https://arxiv.org/abs/2612.13012), and
[CodeV](https://arxiv.org/abs/2612.07890) make claims about generic proxy
granularity, structured specification search and executable scene planning
insufficient on their own.

Our candidate is to separate the scene's **required playback clock** from the
renderer’s **computational sampling clock**, using known typed event intervals
in the executable program. Allocate more samples to short required events,
fewer to admissible slack, render once at uniform computational time, and
map the generated video back to the original clock. Do not change the user's
specified timing. The potential novelty over
[ReTime/SPF](https://arxiv.org/abs/2604.22554) and
[DLFR-Gen](https://arxiv.org/abs/2504.12259) is hard event coverage constraints
known before generation, original-clock preservation, and a frozen black-box
renderer (no RoPE or DiT changes). This is **an open hypothesis**, not an
established novelty or performance claim.

## Reproducible evidence

- [Matched historical P17/P19 response audit](reports/discovery_notes.md):
  120 existing outputs, 60 exact matching proxy hashes. Mere visual-material
  selection has limited headroom and weak predictability.
- [Camera and clock feasibility](reports/clock_and_camera_feasibility.md):
  48 CPU source variants across 12 frozen programs; tight camera changes
  largely fail border constraints. Six exact clock unit tests.
- [Historical event-trace reindexing](reports/event_clock_headroom.json):
  fixed 16-frame variant mapped back to 2, 4, 8 original frames, no new
  model generation or detector evaluation. Discovery only.
- [Actual CPU Three.js source test](artifacts/source_clock_demo/source_clock_receipt.json):
  four prior P10 program scenes, 496/496 uniform-render frames identical
  after the continuous-time seek adapter. For each, a 2-frame event is
  sampled in 16 computational frames and restored to the original two
  frames. This tests source event membership, not video diffusion behavior.
  The source sample roundtrip is lossy outside events (see the measured
  screen-center deviations).

![CPU clock and retrospective diagnostic](artifacts/figures/event_clock_headroom.png)

Run from this directory with Python 3.10+; the analysis needs NumPy and
matplotlib. The actual CPU Three.js checks also need Playwright, Pillow,
Chrome and FFmpeg (see the repository CPU-demo setup). Use SwiftShader, not
hardware GPU. The scripts read the tracked historical package, including its
path-redacted release receipts, and output only within this research folder
unless an explicit output path is supplied. Full original history remains
frozen.

```sh
python -B scripts/test_event_clock.py
python -B scripts/analyze_matched_response.py
python -B scripts/audit_stage_separation.py
python -B scripts/audit_event_clock_headroom.py
python -B scripts/plot_event_clock.py
CUDA_VISIBLE_DEVICES='' python -B scripts/audit_camera_slack.py
CUDA_VISIBLE_DEVICES='' python -B scripts/render_source_clock_demo.py
```

A decision requires an independent matched-seed GPU experiment comparing
uniform timing, motion/semantic-progress-based retiming, event-contract
retiming, and sham output-only retiming, all measured in the **original**
time coordinate. Important motion distractors, short low-motion events and
simultaneous events must be included. The initial disjoint-window allocator
rejects overlap; the separate endpoint-DAG certificate below handles it. See the failure criteria in the feasibility note. The
reduced-internal-frame-count speedup arm is a separate untested hypothesis.

## Exact minimum-budget extension (CPU-only)

`scripts/overlap_clock.py` writes every event quota and local sampling floor
as a forward difference constraint on integer temporal endpoints. The longest
path in that DAG proves the minimum number of internal frame bins necessary
for those specified source constraints, and its labels attain that minimum.
Overlapping windows can share samples. A deterministic feasible fixed-budget
schedule then reduces rate distortion via legal exchanges; global optimality
of that second smoothing stage is not claimed.

`python -B scripts/test_overlap_clock.py` compares the exact minimum against
40 small brute-force instances and verifies overlapping interval roundtrips
and infeasibility. `python -B scripts/demo_overlap_budget.py` produces the
certificate examples in [overlap_budget_certificate.json](reports/overlap_budget_certificate.json)
(113 bins for two overlapping events versus 125 for two disjoint events in
the specified toy conditions). These are conditional mathematical source
coverage results, not empirical minimum bandwidth or guarantees of diffusion
adherence. The threshold and motion-rate floor still require calibration.

The additional [P10 level audit](reports/p10_level_predictability.json)
(`python -B scripts/audit_e1_level_predictability.py`) records all 8 block
curves, including nonmonotonicities. The largest spatial level is a tied or
unique best in only 5/8 blocks, largest temporal level in 6/8.

## Native length boundary and proposed falsification gate

A read-only inspection of the installed H3 pipeline establishes that the
existing 124-frame evaluation protocol is already the minimum supported
native length (5–15 seconds after frame alignment). The VAE uses 17*n+5
pixel frames and 5*n+2 temporal latent positions; at the frozen 960x544
canvas, a 124-frame target has 18,870 video token rows. There is no supported
native-frame reduction on those five-second tasks. See
[native-length audit](reports/native_length_boundary.md) and
[source hashes and shape arithmetic](reports/native_length_audit.json).
A true acceleration claim would require a *separate* longer-program
experiment with measured matched playback quality and runtime.

[Proposed screening protocol](configs/proposed_event_clock_pilot.json)
specifies four independent event families, two paired seeds and three
equal-native-budget renderer arms (24 planned new renders), plus a
CPU-only sham control. It is a proposal, **not executed or frozen for
generation yet**; thresholds and detector/human-review details must be
finalized before any new outputs are viewed.

The [content-only scheduling limit](reports/contract_blind_gap.json)
(`python -B scripts/audit_contract_blind_gap.py`) gives a conditional
information/resource counterexample: same underlying source trace, two
declared critical-event alternatives, same local rate floors and endpoint
partition. Each contract alone fits in 124 bins (minimum 114); their union
requires at least 126. No single content-only clock on identical pixels
can satisfy both specified quotas. These are illustrative assumed source
constraints, **not calibrated neural-video thresholds**. In particular,
a prompt-conditioned visual scheduler can distinguish task intent and
must be a strong competing baseline in any fresh experiment.

## Negative applicability test on all 32 frozen real programs

[Real event prevalence audit](reports/real_event_prevalence.md):
32 v4.2 programs, 76 declared windows (64 non-hold), exact source trace
and visibility replay, measured RGB temporal-change including event
boundaries. Only 5/32 scenes contain any non-hold event shorter than 16
frames; none of the 12 prior holdout scenes do. Five of the eight short
events have zero contiguous visible evidence in the existing projection
checks. Only two short visible-evidence windows have below-median RGB
change, and their actual semantic action is not independently verified.
This **negative applicability finding constrains the proposed mechanism**
to event-rich authored programs, rather than supporting a universal
video-generation improvement. No global inverse correlation of semantic
importance and motion has been shown.

![Real source-event audit](artifacts/figures/real_event_prevalence.png)

`CUDA_VISIBLE_DEVICES='' python -B scripts/audit_real_event_prevalence.py`
replays all frozen source geometry in CPU SwiftShader and analyzes the
hash-verified existing proxy videos. An independent replay from this
public checkout matched every numerical scene row and summary exactly.
`python -B scripts/plot_real_event_prevalence.py` draws the diagnostic.

A separate [systems sensitivity audit](reports/errorfree_baseline_cost.md)
rechecks the original efficiency-paper fallback on the same sealed data.
Even the posthoc 16 delivered tasks with zero model-error calls and complete
usage in the inspected CVM receipts retain 11.45× known-token compression,
but only 1.50× additive service-time ratio, and BAM has *lower* objective
(.558 vs .646). This is neither a corrected baseline nor causal evidence;
a resource-matched, repaired-context-admission run is necessary.
`python -B scripts/audit_errorfree_baseline_cost.py` reproduces the
descriptive figures from the exported historical reports.

## CPU preflight for a fair CVM baseline

[Context-admission feasibility](reports/cvm_context_admission_preflight.md):
the actual installed Qwen multimodal processor reproduced 24/24 historical
successful input counts exactly on selected P9/P16 requests. Eight selected
context-rejected requests were CPU-compacted to fit the unchanged 65,536
service context and strict 20,000 completion reserve, pinning current
task/newest exchange. Nine historical accepted prompts were above that
strict reserve; this is a conservative new policy, not a proof every such
old prompt rejected. No live new coding calls have been made. This is
baseline-fairness infrastructure, not a new method result.

## Research decision after independent critique
The temporal-clock hypothesis is parked for the existing short-video
workload, not proposed for the main paper. The next defensible study is
backbone- and context-admission-controlled cost versus actual quality,
plus the distinction between reusable program state and semantic
transmission across renderer interfaces.

[Cross-renderer evaluator disagreement](reports/renderer_evaluator_disagreement.json)
replays P19: for BAM on the same 12 requested scenes, objective strict
passes are 9/10/9 on H3/Wan/Eden, whereas independent blind strict passes
are 7/5/2. The overlap of objective-pass and blind-fail is 3/9, 5/10,
and 7/9 respectively. These are **disagreement rates, not independently
adjudicated errors**. Keep common-delivery comparisons, interface differences
and near-copy appearance explicit. The strongest next experiment is a
new, resource-matched baseline run with validated context admission,
complete cost receipts and independently verified output quality.
