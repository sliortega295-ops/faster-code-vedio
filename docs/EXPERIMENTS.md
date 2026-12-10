# Experiment catalogue

All historical stages are kept separate; this is a curated evidence/source mirror, not a new combined run. Some early stages were pilots, contained engineering failures, or had held phases. No failed sample or adverse comparison is reclassified as a success. P18 and P19 are the current primary main and cross-renderer results.

| Stage | Purpose | Report | Source / provenance |
|---|---|---|---|
| P1 | Official CVM/Pure H3/EdenLive baseline and 22-case source statistics | [Report](../experiments/20261130-p1-baseline/reports/p1_report.md) | [Stage](../experiments/20261130-p1-baseline/) |
| P1.5 | 8-step Turbo vs 20-step, same cases | [Report](../experiments/20261130-p1-baseline/reports/p1_5_8step_vs_20step.md) | [Stage](../experiments/20261130-p1-baseline/) |
| P2 | Proxy simplification and empirical pixel/time probes | [Report](../experiments/20261130-p2-e1-bandwidth/reports/p2_e1_report.md) | [Stage](../experiments/20261130-p2-e1-bandwidth/) |
| P3 | Frozen 20-Pilot and Pure H3 pass rate; E0 CVM/Coda cost | [Report](../experiments/20261130-p3-baselines-e0/reports/p3_pass_rate_20.md) | [Stage](../experiments/20261130-p3-baselines-e0/) |
| P4 | Initial BAM-4D 20-Pilot and E0 ablations | [Report](../experiments/20261130-p4-pilot-method/reports/p4_pilot_report.md) | [Stage](../experiments/20261130-p4-pilot-method/) |
| P4.5 | Role-aware groups, grounding and structured repair v2 | [Report](../experiments/20261201-p4_5-bam4d-v2/reports/p4_5_report.md) | [Stage](../experiments/20261201-p4_5-bam4d-v2/) |
| P5 | Difficulty strata and initial Video-First/Failure-Diff | [Report](../experiments/20261201-p5-video-first-holdout/reports/p5_report.md) | [Stage](../experiments/20261201-p5-video-first-holdout/) |
| P6 | Compiler-offloaded v3 initial engineering audit | [Report](../experiments/20261201-p6-qwen-ir-v3/reports/p6_report.md) | [Stage](../experiments/20261201-p6-qwen-ir-v3/) |
| P6.5 | v3.1 repairs, semantic review and downstream style tests | [Report](../experiments/20261202-p6_5-qwen-ir-v3_1/reports/p6_5_report.md) | [Stage](../experiments/20261202-p6_5-qwen-ir-v3_1/) |
| P7 | Small renderer feasibility and geometric depth | [Report](../experiments/20261203-p7-small-renderer-pilot/reports/p7_report.md) | [Stage](../experiments/20261203-p7-small-renderer-pilot/) |
| P7.5 | Full-frame vs mosaic style references | [Report](../experiments/20261204-p7_5-h3-fullframe-ref/reports/p7_5_report.md) | [Stage](../experiments/20261204-p7_5-h3-fullframe-ref/) |
| P8 | v3.2 view/rendering change and full Dev20 | [Report](../experiments/20261204-p8-v32-main20/reports/p8_main_report.md) | [Stage](../experiments/20261204-p8-v32-main20/) |
| P9 | CVM-Qwen Medium12 raw report (see corrected cost audit) | [Report](../experiments/20261204-p9-cvm-medium12-cost/reports/p9_report.md) | [Stage](../experiments/20261204-p9-cvm-medium12-cost/) |
| P9 audit | Corrected non-overlapping wall-clock cost and failure analysis | [Report](../experiments/20261204-p9-supervision-audit/reports/p9_report_audited.md) | [Stage](../experiments/20261204-p9-supervision-audit/) |
| P10 | 512 generated videos, controlled bandwidth/fidelity; Part 2 held | [Report](../experiments/20261206-p10-bandwidth-science/reports/p10_part1_report.md) | [Stage](../experiments/20261206-p10-bandwidth-science/) |
| P11 | Fork preview and exact trajectory resume parity | [Report](../experiments/20261206-p11-fork-jump-pilot/reports/p11_fork_jump_report.md) | [Stage](../experiments/20261206-p11-fork-jump-pilot/) |
| P12 | 20-task five-arm stateless/history and hierarchy ablation | [Report](../experiments/20261207-p12-markov-repair-ablation/reports/p12_ablation_report.md) | [Stage](../experiments/20261207-p12-markov-repair-ablation/) |
| P13 | 28-task independent Gate and 16 forced mosaic pairs | [Report](../experiments/20261207-p13-insight3-medium-scale/reports/p13_insight3_report.md) | [Stage](../experiments/20261207-p13-insight3-medium-scale/) |
| P14 | General compiler/harness v4 failure-driven iteration | [Report](../experiments/20261207-p14-v4-harness-beat-cvm/reports/p14_v4_report.md) | [Stage](../experiments/20261207-p14-v4-harness-beat-cvm/) |
| P15 | Dev20 and final SHA256-frozen v4.2 | [Report](../experiments/20261207-p15-v42-beat-cvm/reports/p15_v42_report.md) | [Stage](../experiments/20261207-p15-v42-beat-cvm/) |
| P16 | Brand-new untouched Holdout12 | [Report](../experiments/20261207-p16-unseen-holdout-beat-cvm/reports/p16_holdout_report.md) | [Stage](../experiments/20261207-p16-unseen-holdout-beat-cvm/) |
| P17 | 12 real scenes × 7 controlled rendering arms | [Report](../experiments/20261208-p17-insight1-e4-medium-scale/reports/p17_insight1_report.md) | [Stage](../experiments/20261208-p17-insight1-e4-medium-scale/) |
| P18 | Complete Full32 and 3-seed robustness | [Report](../experiments/20261208-p18-hard8-cvm-and-3seed-holdout/reports/p18_report.md) | [Stage](../experiments/20261208-p18-hard8-cvm-and-3seed-holdout/) |
| P19 | Open-weight depth + independent RGB renderer generality | [Report](../experiments/20261208-p19-cross-renderer-generality/reports/p19_cross_renderer_report.md) | [Stage](../experiments/20261208-p19-cross-renderer-generality/) |

## Supporting records

[P1.5 detailed JSON](../experiments/20261130-p1-baseline/reports/p1_5_8step_vs_20step.json) · [22-case code statistics](../experiments/20261130-p1-baseline/reports/cvb_code_stats.json)

[P3 E0 coding/latency comparison](../experiments/20261130-p3-baselines-e0/reports/p3_e0_cost_accounting.md) · [P4.5 E0 table](../experiments/20261201-p4_5-bam4d-v2/reports/p4_5_e0_comparison.csv)

[P9 corrected per-task cost table](../experiments/20261204-p9-supervision-audit/reports/p9_latency_breakdown_corrected.csv) · [P9 root causes](../experiments/20261204-p9-supervision-audit/reports/four_case_diagnosis.md)

[P10 hold gate](../experiments/20261206-p10-bandwidth-science/reports/part1_gate.json) · [P12 claim and protocol audit](../experiments/20261207-p12-markov-repair-ablation/reports/p12_summary.json)

[Frozen v4.2 source manifest](../experiments/20261207-p15-v42-beat-cvm/reports/v42_frozen_manifest.json) · [Holdout sampling receipt](../experiments/20261207-p16-unseen-holdout-beat-cvm/reports/holdout12_sampling_receipt.json) · [P19 visual audit](../experiments/20261208-p19-cross-renderer-generality/reports/p19_visual_audit.md)

See [Results](RESULTS.md) for recomputed headline tables and [provenance](../provenance/source_manifest.json) for original and exported SHA256s.
