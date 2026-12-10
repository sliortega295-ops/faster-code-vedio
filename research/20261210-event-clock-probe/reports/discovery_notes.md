# Round 1 — independent frozen-receipt reanalysis (discovery, not new holdout)

Question: is there measurable and potentially predictable response variation among
valid compilations of the same 4D state, sufficient to justify a new mechanism?

## Checked inputs
The executable audit asserts historical P17/P19 sealed status, P17
geometry/pose/ID equality, identical hashes for all 60 source variants across
both rendering stacks, original H3 video receipts and metrics, identical H3
seed/keep/style/render-prompt within each scene. 120 historical outputs, zero
new renders or model calls. SHA256s and exact per-arm scores are in
`matched_response_audit.json` and `matched_response_per_scene.csv`.
A0/A1/A2/A3 are the main comparison; A5 is sensitivity only, because dropping
contrast may erase important appearance cues. H3 uses Full20-Mosaic, whereas
Eden requires the proxy's own first frame. **These are different rendering
stacks, not an isolated architecture intervention.** Eden's near-copy behavior
makes its objective score insufficient as a quality measure.

| Stack | A0 | Best single fixed arm (posthoc) | Per-scene oracle (not deployable) | LOO fixed | LOO task-family |
|---|---:|---:|---:|---:|---:|
| H3 original objective | .6146 | .6566 | .7002 | .5868 | .6900 |
| Eden original objective | .4586 | .5053 | .5425 | .4428 | .4426 |

H3 LOO family minus A0: +.0754, scene-bootstrap CI [-.0047,+.2028];
strict 11/12 vs 10/12; blind task .7448 vs .7604; appearance .5521 vs .5312.
CPU proxy rendering 6.05s vs 3.93s. This is a descriptive posthoc discovery
only. P17's twelve cases have already informed development; LOO is not an
independent holdout. The max-of-four oracle improves H3 by only .0437 relative
to posthoc fixed best. It may reflect seed stochasticity and evaluator noise.

Among 72 within-scene unordered pairs of the four source variants, original
objective preferences disagree strictly across stacks on 19, agree strictly
on 16, one ties on 13, both tie on 24. For blind task score, 10 strict
oppositions vs 8 strict agreements. Neither proves a deployable renderer-
aware selector: same-stack LOO family loses on Eden, while cross-stack
transfer is not consistently worse. These are weak evidence for choosing
new calibration variables, not proof of calibrated compilation.

## Stage attribution and matched-seed/style variability
`stage_separation_audit.json` reads P15/P16/P18 without mutation.
On Medium24, source dual passes 22; source gate 13; independent source-
proxy blind strict passes 8; final objective strict passes 20. Of 22 dual
passes, 4 fail final objective. Of 16 source-proxy blind strict failures, 12
pass final objective. Proxy review vs final objective Spearman .330, vs final
blind .450. These are distinct rubrics, so disagreement is not a count of
causally corrected defects. Hard8 has no strict passes, and source score vs
final task score rho -.518 (tiny n, mixed protocols).
On P18's 12 held-out BAM scenes, with coding and proxy fixed and BOTH
downstream noise and seed-matched style mosaic varying, mean within-scene
three-seed range .2334 and sample SD .1247; 3/12 strict verdicts flip.
Pure12 range .2548/SD .1425, strict flips 3; CVM common9 range .1440/SD
.0749, strict flips 1. This variation is larger than the fixed-arm vs oracle
headroom in the P17 sample, which is a strong reason to require a seed-paired
replication before calling a renderer-specific effect predictable.

## Decision
Do not launch a full renderer autotuning study yet. The narrow four-arm
experiment gives a plausible response range but does not demonstrate a
robust selector or scientific advantage over fixed defaults. Candidate needs
a genuinely semantic, independently validated score rather than systematic
material selection. Shared H200 live preflight during this audit found no
eligible idle cards; no GPU work launched.
