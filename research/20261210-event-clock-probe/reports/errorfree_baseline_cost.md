# Descriptive systems-paper sensitivity, not a repaired baseline

The original BAM efficiency result may survive fixing the poor CVM context
admission, but its reported quality advantage cannot be inferred to survive.
The read-only audit uses P18's frozen master32 summaries, P9's exported
per-model-call usage (including rejected attempts), and P16/P18 final CVM
coding receipts. Select the **posthoc descriptive subset** where CVM delivered
and the inspected receipt counters have zero model-error calls and complete
input/output usage coverage.

| Comparison subset | N | Known coding tokens CVM / BAM | Ratio of service-time sums* | CVM / BAM objective |
|---|---:|---:|---:|---:|
| All common delivered | 28 | 451.8K / 38.5K (11.75×) | 1.81× | .624 / .638 |
| Zero-error, complete-usage inspected receipts | 16 | 441.4K / 38.5K (11.45×) | 1.50× | .646 / .558 |
| Medium only, same zero-error subset | 11 | 477.3K / 32.7K (14.60×) | 1.74× | .666 / .605 |

*Service numbers are sums of separately accounted phases, not newly measured
identical-resource end-to-end wall-clock experiments. Selection by successful
delivery and error counters is not randomized. P16/P18 final receipts may
omit failed earlier ownership/resume attempts. Token amounts are known
recorded usage only; no unknown usage is imputed. The subgroup is not
evidence that eliminating HTTP/context errors *causally changes* quality
or cost by the shown amounts.

Engineering conclusion: even the inspected clean-call subset shows a large
coding-token difference, so there may be a viable quality-constrained
efficiency paper. But it would be intellectually dishonest to use the full
delivery-adjusted advantage alone to say BAM dominates an error-free CVM.
The same subgroup has worse measured objective, and the service advantage
is much smaller than the token ratio. A corrected, resource-matched CVM
baseline with equivalent delivery and uncertainty is still required.
