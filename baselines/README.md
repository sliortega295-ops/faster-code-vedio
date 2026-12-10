# Baseline implementation and comparison map

- [Frozen CVM-Qwen harness](cvm_qwen_frozen/): 36 original source files
  verified against the P16/P9 freeze. The release manifest records the
  original hashes and the site-redacted source copies.
- [Earlier Coda-DaVinci adapter](../experiments/20261130-p3-baselines-e0/scripts/coda_coding.py)
  and [E0 results](../experiments/20261130-p3-baselines-e0/reports/p3_e0_cost_accounting.md).
- [Pure H3 native sampling / fork implementation](../experiments/20261206-p11-fork-jump-pilot/scripts/fork_worker.py).
- [P7 small-renderer adapters](../experiments/20261203-p7-small-renderer-pilot/scripts/),
  [P19 Wan depth](../experiments/20261208-p19-cross-renderer-generality/scripts/p19_fun_worker.py)
  and [Eden RGB](../experiments/20261208-p19-cross-renderer-generality/scripts/p19_eden_batch.py).

The official third-party source projects are not copied into this repository.
See [reproduction requirements](../docs/REPRODUCIBILITY.md). Baseline
architectures, budgets and scores are preserved; no baseline is silently
dropped or replaced by a faster but different method. The current main
comparison uses both delivery-adjusted and valid-only scores.
