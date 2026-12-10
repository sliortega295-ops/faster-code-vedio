# BAM-4D method: from prompt to controlled video

The authoritative implementation is the [P15 SHA256-frozen v4.2 source set](../experiments/20261207-p15-v42-beat-cvm/scripts/).
The [freeze receipt](../experiments/20261207-p15-v42-beat-cvm/reports/v42_frozen_manifest.json)
records its original code hashes. P16 generalization used the same code.

![Method diagram](../figures/method_overview.svg)

## A. What to specify — compact 4D IR, not a full graphics program

The Qwen coding model first produces an **inventory** (IDs, entities and generic
geometry/templates), then a **plan** (placements, constraints, motion tracks,
camera intent and explicit events). The plan schema is derived from the
inventory, which limits invalid references. A trusted compiler expands
templates and typed composites into ordinary Three.js objects, solves relative
placement, applies support snapping, preserves semantic colors when possible,
and fits a motion-preserving camera. There is no asset library keyed by
benchmark IDs or prompt strings. A compact IR is scene-specific; the schema,
compiler, and rendering runtime are shared.

- [Schema and compiler](../experiments/20261207-p15-v42-beat-cvm/scripts/ir_v42.py):
  `inventory_schema`, `plan_schema`, `lower`, `geometry`,
  `layout_solver`, `scene_environment`, `apply_patch`.
- [Frozen prompt protocol](../experiments/20261207-p15-v42-beat-cvm/scripts/v42_prompts.py).
- [Deterministic Three.js runtime](../experiments/20261207-p15-v42-beat-cvm/scripts/bam4d_v42_runtime.js):
  time-indexed transforms, child-part motion, semantic materials and camera/ID
  projection. v4.2 separates RGB appearance from ID-buffer measurements.
- [32 actual final inventory/plan/IR/proxy pairs](../examples/frozen_scenes.json).

The current RGB pass uses a neutral backdrop, finite neutral floor references
where appropriate, Lambert shading and foreground-only procedural texture.
The ID-mask channel preserves geometry/camera as required by the validation
contract. Empirical bandwidth thresholds (32 px, 8 frames in the P2 H3 setup)
are engineering calibration points, not universal hard physical laws.
P10's larger controlled study included identity-critical geometric counterexamples
and stopped at Part 1. P17/P19 demonstrate the scene- and renderer-dependent
visual fidelity tradeoff.

## B. How to verify and repair — symbolic first, bounded current-state feedback

- **Ruler 1:** deterministic world-space checks: compilation, finite poses,
  support, unintended interpenetration, event windows, visibility/frustum and
  camera consistency. These are assertions, not a complete physics engine.
- **Ruler 2:** offline half-resolution Color-ID masks inspect visible subject
  and group union sizes, occlusion and duration. v4.2 adds border, actual RGB
  contrast and directional displacement audits. Intentional contacts/occlusions
  and background roles have explicit exemptions.
- **Candidate selection:** four independently seeded two-stage candidates;
  CPU compilation and assertions rank them. All initial calls count toward
  coding cost. Selection is not free model inference.
- **Stateless repairs:** prompt + current inventory/plan + compact diagnostics,
  no accumulated turns or old images. At most two symbolic edits followed by
  at most one current-preview audit and one visual-guided repair. The repair
  may update geometry or trajectory but is accepted only under the
  non-regression guard. Executable yet gate-failing outputs are marked as
  budget-exhausted rather than silently counted as accepted.

See [v42_runner.py](../experiments/20261207-p15-v42-beat-cvm/scripts/v42_runner.py),
[p15_coding.py](../experiments/20261207-p15-v42-beat-cvm/scripts/p15_coding.py),
and [P12 methods, quality and negative results](../experiments/20261207-p12-markov-repair-ablation/reports/p12_ablation_report.md).
The O(1) description refers to dependence on the number of past repair rounds
for a bounded current-state request. It is not a claim of constant total task
cost, and P12 did not establish semantic noninferiority or latency speedup.

![P12 measured repair ablation](../experiments/20261207-p12-markov-repair-ablation/artifacts/figures/p12_markov_ablation.png)

## C. How to allocate video compute — early probing and appearance recycling

Run the native H3 trajectory for eight denoising steps, fork two jump steps to
make a preview, and evaluate a generic online Gate from the prompt and eight
sampled frames. A passing branch resumes its saved native trajectory; a failing
branch can use the draft as the source of a shuffled, blurred style mosaic
while writing the 4D IR and rendering the proxy. For downstream H3, the
structural video guides the early five steps and the style reference remains.

The policy is `Route-only`: do not inject failure-diff benchmark answers into
the coding prompt. Full20 style mosaics are the matched standalone-quality
condition; Draft-Mosaic is the optional compute-saving condition. Fork branch
and native resume are distinct: a Fork@8+2 PASS costs 22 DiT calls, a FAIL
with Draft-Mosaic + 20-step conditioned rendering costs 30 calls. When a FAIL
finishes the native trajectory for Full20, actual fork overhead is also billed.
Policy-accounted NFE is not the same as measured end-to-end seconds.

- [P11 fork code](../experiments/20261206-p11-fork-jump-pilot/scripts/fork_worker.py)
  and [trajectory parity report](../experiments/20261206-p11-fork-jump-pilot/reports/p11_fork_jump_report.md).
- [P13 independent online gate and matched routing](../experiments/20261207-p13-insight3-medium-scale/scripts/p13_gate.py).
- [Exact mosaic recipe](../experiments/20261207-p15-v42-beat-cvm/scripts/mosaic.py).
- [P13 routing/draft results](../experiments/20261207-p13-insight3-medium-scale/reports/p13_insight3_report.md).

![Fork-and-Jump visual evidence](../experiments/20261206-p11-fork-jump-pilot/artifacts/figures/p11_preview_grid.png)

## Baselines and renderer adapters

The [P9 frozen CVM harness](../baselines/cvm_qwen_frozen/) is the exact original
source set recovered and checked against P16's freeze records; some of the
36 source files contain site-path redactions in this collaboration copy,
and original/source release SHA256s are recorded separately. The original
CVM tool/prompt budget is not retuned for the comparison.

[Coda-DaVinci and early CVM adapters](../experiments/20261130-p3-baselines-e0/scripts/)
are retained alongside the [E0 cost accounting](../experiments/20261130-p3-baselines-e0/reports/p3_e0_cost_accounting.md).
These are earlier pilot conditions, not substitutions for the current 32-task
main table.

Cross-renderer P19 uses [geometric depth extraction](../experiments/20261208-p19-cross-renderer-generality/scripts/p19_depth.py)
and [Wan Fun](../experiments/20261208-p19-cross-renderer-generality/scripts/p19_fun_worker.py)
or [Eden RGB](../experiments/20261208-p19-cross-renderer-generality/scripts/p19_eden_batch.py)
from the same frozen IR/code pool. No renderer is fine-tuned.
