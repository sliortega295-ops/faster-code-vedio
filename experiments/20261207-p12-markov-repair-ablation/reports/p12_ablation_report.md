# Stage P12 — Stateless repair & hierarchical verification ablation
Sealed 2026-12-07T10:17:37.034907+00:00 (UTC). **PARTIAL** · 100/100 repair arms, 120/120 intended conditions. H3 generation: **NOT RUN**.
**Scientific execution: PASS.** All 100 repair arms and all 120 main conditions completed; 106 unique executable states were blind-reviewed. **Own GPU cleanup: PASS.** The controller's literal simultaneous physical-zero check was not observed because unrelated jobs took over released cards; the original PARTIAL status is retained rather than falsified. See cleanup_owned_audit.json and cleanup_controller_raw.json.

## Frozen protocol and validity
- 20 paired tasks: 12 Medium T2V-CompBench + 4 VGIF + 4 PhyGen. Every arm starts from the same sample_00 inventory, plan, validation_0. One initially unexecutable task (phy_026) never receives a stale image.
- Frozen v3.1 runtime and P6.5 inputs SHA256-verified before and after. All repair requests: Qwen3.8-27B, seed 42, temperature 0.5, low reasoning, strict repair schema, max 3 rounds. A5 audit temp0/nonthinking is separately billed.
- Fixed task data appears exactly once in every request; A1/A3 add prior user and assistant turns, A2/A4 retain only current state. Rejected compile patch retains matching prior plan and preview. VLM arms select last executable, symbolic arms deliver best frozen symbolic rank (P6.5 convention, no private score injected into the VLM arms); A5 audits the symbolic selection, then accepts a successful visual patch. The within-feedback memory comparisons are isolated; cross-feedback contrasts compare stopping/selection policy as well. A common last-executable sensitivity is provided below.
- Independent prompt-only frozen rubric over fresh 8 CPU SwiftShader frames [0,18,35,53,70,88,105,123], temperature 0/nonthinking; deduplicated by full fitted IR SHA256 + task prompt hash (never by arm). No review feedback in repair. Strict pass prereg: all three axes ≥3. Non-executable counts as zero delivered quality, not a VLM score. Technical missing review is NA, never silently zero.
## Mandatory smoke gate
- API image_url + structured_outputs + reasoning_effort=low: **True**; independent 8-frame review: PASS. The fixed-state 3-request transport diagnostic is separate from actual natural early-stop arms:
- Engineering recovery: a logging-only repeated-image alias bug was fixed before the missing API request; all 5 natural smoke arms, blind reviews and actual probe receipts were retained. Initial service shutdown verified PASS, then the verified smoke gate was replayed without resampling. See recovery_smoke_logging/.
| Probe | Input r1 / r2 / r3 | Images r1 / r2 / r3 | R3/R1 | Gate |
|---|---:|---:|---:|---|
| A1 history VLM | 2,003 / 2,680 / 3,368 | 1 / 2 / 3 | 1.68 | PASS |
| A2 stateless VLM | 2,003 / 2,003 / 2,003 | 1 / 1 / 1 | 1.00 | PASS |
| A3 history symbolic | 1,940 / 2,658 / 3,461 | 0 / 0 / 0 | 1.78 | PASS |
| A4 stateless symbolic | 1,940 / 1,940 / 1,940 | 0 / 0 / 0 | 1.00 | PASS |
**Identical first-round request audit:** A1_stateful_vlm__A2_stateless_vlm: 20/20 byte-equivalent request hashes, 4/20 same response bytes; A3_stateful_sym__A4_stateless_sym: 20/20 byte-equivalent request hashes, 4/20 same response bytes; A4_stateless_sym__A5_stateless_hier: 20/20 byte-equivalent request hashes, 5/20 same response bytes. Different generated responses despite the same seeded request are retained; scheduling/batch nondeterminism is not filtered away.
## 1. Quality (20 paired tasks, delivery denominator)
| Arm | Compile | World | Projection | Dual | Extended | Gate | Mean failed groups (exec n) | Blind score (reviewed/unexec/missing) | Strict pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R0 initial | 19/20 | 7/20 | 9/20 | 5/20 | 2/20 | 0/20 | 14.89 (19) | 0.383 (19/1/0) | 3/20 |
| A1 history VLM | 19/20 | 7/20 | 8/20 | 4/20 | 2/20 | 0/20 | 15.00 (19) | 0.412 (19/1/0) | 3/20 |
| A2 stateless VLM | 19/20 | 7/20 | 8/20 | 4/20 | 3/20 | 0/20 | 15.16 (19) | 0.429 (19/1/0) | 4/20 |
| A3 history symbolic | 19/20 | 12/20 | 10/20 | 8/20 | 3/20 | 2/20 | 12.95 (19) | 0.450 (19/1/0) | 3/20 |
| A4 stateless symbolic | 19/20 | 13/20 | 10/20 | 9/20 | 4/20 | 4/20 | 12.63 (19) | 0.471 (19/1/0) | 4/20 |
| A5 hierarchical | 19/20 | 9/20 | 9/20 | 5/20 | 4/20 | 2/20 | 13.42 (19) | 0.408 (19/1/0) | 2/20 |
| Arm | Medium blind / strict | Hard blind / strict | Content / Layout / Action (reviewed only, each /4) |
|---|---:|---:|---:|
| R0 initial | 0.444 / 3/12 | 0.292 / 0/8 | 1.63 / 2.00 / 1.21 |
| A1 history VLM | 0.486 / 3/12 | 0.302 / 0/8 | 1.68 / 2.21 / 1.32 |
| A2 stateless VLM | 0.507 / 4/12 | 0.312 / 0/8 | 1.84 / 2.21 / 1.37 |
| A3 history symbolic | 0.556 / 3/12 | 0.292 / 0/8 | 1.84 / 2.32 / 1.53 |
| A4 stateless symbolic | 0.576 / 4/12 | 0.312 / 0/8 | 1.95 / 2.42 / 1.58 |
| A5 hierarchical | 0.486 / 2/12 | 0.292 / 0/8 | 1.74 / 2.16 / 1.26 |
## 2. All repair + audit cost (arithmetic mean per task unless stated)
Input includes cached input, which is a subset. Reasoning is a subset of output, not added twice. Known sums and provider coverage are in JSON/CSV; no absent usage is imputed. R0 generation cost is frozen and excluded from *incremental* repair cost. Parallel service time is not sum of per-task wall times.
| Arm | Input | Cached input | Output | Reasoning | Total | Calls / images (all 20) | Mean rounds | Mean wall s | Regressions / compile breaks / patch errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 history VLM | 5,110 | 0 | 3,427 | 2,978 | 8,537 | 40 / 63 | 2.00 | 176.6 | 4 / 0 / 0 |
| A2 stateless VLM | 3,740 | 0 | 4,173 | 3,855 | 7,913 | 41 / 38 | 2.05 | 215.9 | 7 / 0 / 2 |
| A3 history symbolic | 8,045 | 0 | 8,750 | 7,608 | 16,795 | 57 / 0 | 2.85 | 440.5 | 9 / 0 / 0 |
| A4 stateless symbolic | 4,723 | 0 | 10,770 | 8,896 | 15,494 | 56 / 0 | 2.80 | 534.2 | 12 / 0 / 1 |
| A5 hierarchical | 5,325 | 0 | 11,445 | 9,554 | 16,769 | 74 / 35 | 2.75 | 563.3 | 14 / 0 / 3 |
- Wall times include measured CPU compilation, validation and preview preparation for every arm, plus service queueing; pure VLM arms' symbolic assertions run for common outcome measurement only, never for selection/feedback. Their deployable latency could omit those evaluative checks. See cpu_validation in JSON (separate world/projection/extended sums).
- Main repair + audit: 268 HTTP attempts, 1,310,147 known total tokens; input/output/total usage complete = True, per-field receipt coverage: {'input_tokens': 268, 'cached_input_tokens': 268, 'output_tokens': 268, 'reasoning_tokens': 267, 'total_tokens': 268}.
- Independent review: 106 HTTP attempts, 461,574 known total tokens; input/output/total usage complete = True, per-field receipt coverage: {'input_tokens': 106, 'cached_input_tokens': 106, 'output_tokens': 106, 'reasoning_tokens': 106, 'total_tokens': 106}.
- Additional fixed-state smoke (r1 reuse not rebilled): 8 HTTP attempts, 31,370 known total tokens; input/output/total usage complete = True, per-field receipt coverage: {'input_tokens': 8, 'cached_input_tokens': 8, 'output_tokens': 8, 'reasoning_tokens': 8, 'total_tokens': 8}.
## 3. Context scaling (natural stopping preserved)
Each cell is mean billed input for that repair round (n reaching round with known usage); retries, if any, billed. R3/R1 averages within tasks that actually reached all three rounds. The fixed-state smoke above isolates history growth without survivor bias.
| Arm | R1 | R2 | R3 | Within-task R3/R1 (n) |
|---|---:|---:|---:|---:|
| A1 history VLM | 1,777 (n=20) | 3,033 (n=11) | 3,700 (n=9) | 2.06 (9) |
| A2 stateless VLM | 1,777 (n=20) | 1,844 (n=11) | 1,898 (n=10) | 1.02 (10) |
| A3 history symbolic | 1,630 (n=20) | 2,858 (n=19) | 4,111 (n=18) | 2.29 (18) |
| A4 stateless symbolic | 1,630 (n=20) | 1,681 (n=19) | 1,761 (n=17) | 1.01 (17) |
| A5 hierarchical | 1,630 (n=20) | 1,693 (n=20) | 2,184 (n=15) | 1.24 (15) |
- Matched full-3 tasks, A1_stateful_vlm__A2_stateless_vlm: n=8; A1 history VLM R3/R1=2.07; A2 stateless VLM R3/R1=1.00
- Matched full-3 tasks, A3_stateful_sym__A4_stateless_sym: n=16; A3 history symbolic R3/R1=2.32; A4 stateless symbolic R3/R1=1.01
**Complexity interpretation:** with bounded IR/diagnostics and fixed image resolution, fresh per-call context is O(1) in the round index, and total input O(R); growing history is O(R) per call and O(R²) cumulatively, assuming roughly bounded turns. R≤3 demonstrates actual token accounting and fixed-state growth, not an empirical proof of an asymptotic law or exact conditional independence of all past information.
## 4. Paired effects (second arm minus first)
Paired 10,000-replicate task bootstrap, descriptive 95% percentile CI; n=20 development/holdout mixture, no multi-seed evidence; no hypothesis multiplicity adjustment. Cost reduction uses complete billed-known total; report coverage above.
| Contrast | Blind delta [95% CI] | W/T/L | Strict Δ /20 | Dual Δ /20 | Gate Δ /20 | Input token saving | Total token saving | Wall saving |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 history VLM → A2 stateless VLM | 0.017 [-0.025, 0.062] | 3/16/1 | +1 | +0 | +0 | 26.8% | 7.3% | -22.2% |
| A3 history symbolic → A4 stateless symbolic | 0.021 [-0.004, 0.046] | 6/12/2 | +1 | +1 | +2 | 41.3% | 7.7% | -21.3% |
| A4 stateless symbolic → A5 hierarchical | -0.063 [-0.142, 0.008] | 3/9/8 | -2 | -4 | -2 | -12.7% | -8.2% | -5.4% |
| A2 stateless VLM → A5 hierarchical | -0.021 [-0.088, 0.046] | 3/11/6 | -2 | +1 | +2 | -42.4% | -111.9% | -160.9% |
| A1 history VLM → A5 hierarchical | -0.004 [-0.054, 0.042] | 4/11/5 | -1 | +1 | +2 | -4.2% | -96.4% | -218.9% |
| A2 stateless VLM → A4 stateless symbolic | 0.042 [-0.042, 0.129] | 7/10/3 | +0 | +5 | +4 | -26.3% | -95.8% | -147.5% |
| A1 history VLM → A3 history symbolic | 0.038 [-0.017, 0.117] | 4/14/2 | +0 | +4 | +2 | -57.4% | -96.7% | -149.4% |
## 5. Symbolic vs independent visual disagreement
| Arm | Dual P / VLM P | Dual P / VLM F | Dual F / VLM P | Dual F / VLM F | Gate P / VLM F | Unknown |
|---|---:|---:|---:|---:|---:|---:|
| R0 initial | 2 | 3 | 1 | 14 | 0 | 0 |
| A1 history VLM | 2 | 2 | 1 | 15 | 0 | 0 |
| A2 stateless VLM | 2 | 2 | 2 | 14 | 0 | 0 |
| A3 history symbolic | 2 | 6 | 1 | 11 | 2 | 0 |
| A4 stateless symbolic | 3 | 6 | 1 | 10 | 3 | 0 |
| A5 hierarchical | 1 | 4 | 1 | 14 | 2 | 0 |
- A5 pre-audit symbolic selection: 6/20 dual pass, 2/20 extended gate pass; 16 visual-guided repair calls. Audit-only bill: 19 calls, 8,303 total known tokens (already included in A5 row).
- A5: 19 audit calls, 19 valid, 16 flags; among audited, 17 fail independent pre-audit review, 15 caught, 0 become strict-pass after repair. Among symbolic gate-pass but pre-audit blind-fail: 2 cases; 2 flagged, 0 fixed to strict-pass. Flagged cases: score improves 2, worsens 4, mean paired Δ -0.000.
- A5 audit uses four frames and the same frozen model as the *separate* eight-frame review, so it is arm-blind and context-independent but not an independent model or human ground truth.
### Selection-policy sensitivity (no extra coding)
- A3 history symbolic: symbolic-best mean 0.450 vs last-executable 0.475; 9/20 differ, last strict 4/20.
- A4 stateless symbolic: symbolic-best mean 0.471 vs last-executable 0.463; 8/20 differ, last strict 3/20.
## 6. Failures retained (no rerolls)
- 3 unsuccessful HTTP/model receipts; 6 patch/parser outcomes; 5 unexecutable delivered arms. All known provider tokens included.
  - `artifacts/arms/A4_stateless_sym/vg_sample_0085/round_2/llm/attempt_01/model_receipt.json`: HTTP 200, finish=length, output tokens=16000; ModelError: model finish=length empty=True.
  - `artifacts/arms/A5_stateless_hier/vg_sample_0141/round_3/llm/attempt_01/model_receipt.json`: HTTP 200, finish=length, output tokens=16000; ModelError: model finish=length empty=False.
  - `artifacts/arms/A5_stateless_hier/vg_sample_0085/round_2/llm/attempt_01/model_receipt.json`: HTTP 200, finish=length, output tokens=16000; ModelError: model finish=length empty=False.
- phy_026 frozen inventory includes an entity named `ground` and a placement with support='ground'. Frozen ir_v3.py checks self-support before treating the reserved ground sentinel; the original diagnostic is `self support ground`. No per-task compiler exception or edited initial state was allowed. All remaining invalid attempts keep their actual diagnostics; no image sent until executable. Failed delivery is counted as zero only for the delivery score.
## 7. Verdict and limitations
- memory within VLM: 7.3% total token saving, Δ blind 0.017 (better point estimate). CI overlaps zero; not evidence of formal equivalence/noninferiority.
- memory within symbolic: 7.7% total token saving, Δ blind 0.021 (better point estimate). CI overlaps zero; not evidence of formal equivalence/noninferiority.
- semantic audit beyond symbolic: -8.2% total token saving, Δ blind -0.063 (lower point estimate). CI overlaps zero; not evidence of formal equivalence/noninferiority.
- hierarchical vs stateless VLM: -111.9% total token saving, Δ blind -0.021 (lower point estimate). CI overlaps zero; not evidence of formal equivalence/noninferiority.
- If initial compilation is still invalid after two symbolic repairs, A5 may spend its final repair slot on compile-only correction without a fabricated visual audit; such cases are explicitly marked in the individual receipts.
- Do not claim environment-independent sufficient-state theorem: a rejected patch, semantically wrong inventory, or unseen temporal evidence may matter. In particular, inventory/IDs are frozen for all arms: a plan-only repair cannot replace a wrong entity identity or invent an omitted entity. This experiment estimates the incremental repair-memory and feedback-policy effects in this frozen IR, Qwen version, task set, and budget. It cannot establish final video generation quality or human preference; H3 was deliberately excluded.
- Pure VLM and symbolic feedback use different observation/stop policies by design; A5 additionally pays one audit plus at most one visual-guided patch. Report both benefits and negative/regressive cases. Early stop causes unbalanced round cohorts; fixed-state probe and matched subset should accompany the natural curves.
## Reproducibility / shutdown
- Full input integrity: PASS (321 hashed read-only files); cleanup: FOREIGN_OR_NONZERO_AFTER_OWN_RELEASE, leased GPUs [1, 2, 3, 4, 5, 7]; all owned processes gone = True, exact zero = False.
- Frozen Qwen weight SHA256 accounting: PASS (18 shards). CPU environment/guard preflight: PASS.
- Main table/individual receipts: p12_summary.json, p12_per_task.csv, arms/*.json, blind_mapping.json; raw request/response receipts on remote. Figures: ../artifacts/figures/p12_markov_ablation.png and p12_visual_compare.png.

### Independent cleanup identity audit
- 130 recorded P12 launch identities checked: **0 live owned identities, 0 owned compute applications**. Foreign apps found on released cards: [1, 2, 3, 4]. No signals were sent by this post-release audit. Raw controller snapshot retained unchanged.

## Paper decision (evidence, not a positive-result requirement)
- **Stateless context:** SUPPORTED on this budget: fixed-state A2/A4 exactly flat; matched-three-round stateful input ratios 2.07 and 2.32 versus stateless 1.00 and 1.01.
- **Total cost:** Modest benefit only: A2 vs A1 input -26.8%, total -7.3%; A4 vs A3 input -41.3%, total -7.7%. Reasoning/output increased and measured mean wall +22.2%/+21.3%, so no latency-speedup claim.
- **Quality:** Primary delivery point estimates +0.017/+0.021; paired 95% intervals cross zero. Under common last-executable selection, A3=0.475 vs A4=0.463 (ranking reverses). No formal no-harm/noninferiority established. Identical R1 requests but only 4/20 matching response bytes in each memory pair; independent seeded server calls are not deterministic.
- **Hierarchical:** NOT SUPPORTED as deployed repair policy: A5 0.408/2 strict vs A4 0.471/4 strict, +8.2% total tokens and +5.4% mean wall. It detected 15/17 audited blind failures (16 flags total), but 0 became strict passes; among flagged, 2 improved and 4 worsened, mean change ≈0. Two extended-gate-pass blind failures both flagged, neither fixed.
- **Next method:** Use A4 as quality-oriented point-estimate arm; A2 as cheaper Pareto arm. Keep a semantic audit as diagnostic signal only until a separately validated repair/acceptance policy demonstrates real net gain. Do not claim hierarchical VLM repair outperforms pure symbolic. A next experiment should share round-1 patch execution across matched pairs or use multiple seeds, and prespecify a semantic noninferiority margin; no extra GPU work launched.
- **Reasoning unknown:** Exactly one truncated A4/vg_sample_0085/r2 call lacks a provable reasoning-subset count; its 4089 input + 16000 output = 20089 total tokens are fully accounted. All 382 input/output/total counts known.
