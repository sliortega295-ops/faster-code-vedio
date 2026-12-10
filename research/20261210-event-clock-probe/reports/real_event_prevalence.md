# Critical negative finding: original benchmark seldom contains brief events

All 32 frozen v4.2 programs (Dev20 + Holdout12) and their proxy videos were
hash checked. A fresh CPU SwiftShader pass replayed the exact fitted
geometry and computed actual half-resolution ID-mask visibility and screen
centroid traces. Adjacent RGB frame change from the frozen proxy is a cheap
motion/content density proxy. Its within-scene midrank includes transitions
entering and leaving each event; interior-only ranks are also retained. No
new generated-video outputs, external answers or scores are used.

| Observation | Result |
|---|---:|
| Declared event windows | 76 |
| Non-hold event windows | 64 |
| Non-hold duration <16 source frames | 8 events in 5/32 scenes |
| Non-hold duration <8 source frames | 1 event in 1/32 scenes |
| Short (<16f) events with ≥8 contiguous visible-evidence frames | 3/8; 3/32 scenes |
| Short events with zero contiguous visible-evidence frames | 5/8 |
| Holdout12 scenes with any <16f event | 0/12 |
| Illustrative 16-bin minimum for non-hold events, .8 local floor, feasible | 31/32 scenes |

The last row is largely vacuous: most existing events already last much
longer than 16 frames, and the quota is an illustrative source sampling
constraint rather than a calibrated neural guarantee. Sixteen is NOT
the measured true minimum, and zero visible evidence cannot be fixed by
retiming alone. The old benchmark's event definitions are agent-authored;
some plan events encode prolonged holds rather than brief physical contact.

Scene-median RGB temporal-change rank is 0.50 for both motion (28 scenes,
45 events) and state/contact/deform (12 scenes, 19 events). Scene-median
visible centroid speed differs (75.45 vs 41.83 px/s), but this is descriptive,
not evidence for globally inverse semantic importance: a trajectory event
can itself be critical and centroid speed misses rotation and color changes.
The two short visible-evidence windows in the low-RGB-change half are:
- VGIF 0141, settle: 12f, 12f valid evidence, RGB rank .458,
  RGB density 0.295× clip average, centroid speed 6.95 px/s.
- VGIF 0161, scan: 12f, 12f valid evidence, RGB rank .053,
  density 0.002× clip average, centroid speed 0.00 px/s.

The latter could be a missing semantic action masquerading as a visible
object; visual action correctness must be independently audited. One
short deform window (PhyGen 026 impact) actually has high motion
(195.29 px/s, density 1.35×), and most other brief windows are not visible
according to the old ruler. Thus do NOT claim a broad negative correlation
or that semantic clock compilation solves the present Medium-24 tasks.

Verdict: timing-contract allocation remains a narrowly testable hypothesis
for *explicit event-rich executable programs*. It is not yet justified as
the main explanation of the previous general Code-to-Video speedups.
A new independently specified event workload and prompt-aware visual
scheduler baseline would be required. The contract-blind certificate is
mathematically valid under its specified quotas, but empirical scope and
profitability are the real open questions.
