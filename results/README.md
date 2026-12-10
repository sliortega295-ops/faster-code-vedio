# Compact result tables

These CSVs are derived from the sealed stage summaries, with summary/CSV
consistency checks in [build_result_tables.py](../scripts/build_result_tables.py).

| File | Scope |
|---|---|
| [main_32.csv](main_32.csv) | P18 seed-42 Full32 and cohort/category breakdown |
| [holdout_3seed.csv](holdout_3seed.csv) | P18 all-12 and common-9, per-seed and pooled |
| [cross_renderer.csv](cross_renderer.csv) | P19 H3/Wan/Eden, all-12 and common-9 |
| [rendering_ablation.csv](rendering_ablation.csv) | P17 H3 and P19 Eden controlled source fidelity |

Full per-task tables, paired intervals, and raw scientific receipts remain in
the respective experiment folders. Missing evaluation values are blank
rather than fabricated. See [RESULTS.md](../docs/RESULTS.md) for tables with
denominators, limitations, and the paired-interval interpretation.

To rebuild these tables:

```bash
python -B scripts/build_result_tables.py
```
