# P16 — Grounded visual diagnosis and final evidence audit
Images: the actual CPU proxy sheets and decoded output f0/62/123 sheets, examined before reading final score numbers. The frozen final frames, objective receipts and blind reviews are then connected below; three sampled frames alone cannot prove full dynamics. No coding, renders, routes, sample IDs, or scoring formulas were changed after inspection.

## Interpretation of the generalization result
- Holdout-only all-delivery objective 0.669 vs CVM 0.435, paired delta 0.233, 95% CI [0.050916084804170536, 0.43038221686355227]; common-valid 9 delta 0.124, CI [-0.05336694486620888, 0.3373027723254132]. Delivery advantage is substantial, but common-valid superiority is a positive point estimate with CI crossing zero.
- BAM 12/12 vs CVM 9/12 delivery; strict 9/12 vs 6/12. CVM's failed three numeracy tasks contribute to all-delivery improvement. On common 9, original score W/T/L = 4/1/4; no broad per-sample dominance claim. Appearance common delta +0.250, CI [0.05555555555555555, 0.4166666666666667]. Pure remains strongest unconditional appearance (0.922).
- Category boundary: Spatial BAM 0.999 and CVM 0.998 (ceiling); Motion 0.422 vs 0.160 (clear numerical gain, 4/4 vs 2/4 strict); Count BAM 0.586 vs Pure 0.641, not a blanket count-quality win. CVM Count only 1/4 delivered, so its all-delivery 0.148 is mostly reliability, not paired count quality.
- Independent cross-label count-box sensitivity is archived separately; it does not replace original objective. Calibrated metric has invalid tracking cases; valid denominators must stay visible. Invalid-or-missing-as-zero sensitivity for all12: pure=0.526 (valid 10/12), cvm=0.435 (valid 9/12), bam=0.669 (valid 12/12), route_full=0.596 (valid 10/12), route_draft=0.641 (valid 10/12). This is not the frozen valid-only calibrated mean.

## Provider-cost and timing audit
- CVM: 412 total calls, 250 provider-receipted core-usage calls; exactly 162 HTTP 400 context-admission rejects, no other unknown calls or unreceipted attempts. Every rejection has 65,536 max context vs requested 20,000 output and at least 45,537 input. The frozen loop is retained; rejected calls have no usage and are never imputed as zero. BAM: 117 calls, zero unknown core usage.
- Known provider-reported totals: CVM 5,344,510 vs BAM 478,048; 11.18x ratio. This is a reported-usage ratio only; the stricter complete-all-attempt-usage flag remains false for CVM, not concealed. See provider_usage_admission_audit.json.
- Matched common-9 delivered service: CVM 1648.2s vs BAM 905.5s = 1.82x. Coding active/union wall 1242.3s vs 501.7s = 2.48x. All12 incurred service speedup incl. failed coding: 1.47x. These are actual component-service sums, with waiting for shared cards excluded as scheduling delay, not a controlled simultaneous throughput experiment.
- The exact frozen baseline is intentionally not repaired after context-overflow failures; the three missing deliveries are genuine bounded-loop failures. All historic P1–P15 artifacts and copied source bytes remain untouched.

## Routing and Draft Pareto
- Gate: 5 TP, 4 TN, 2 FP, 1 FN. Accuracy 9/12=0.75, F1 0.769, FPR 0.333, FNR 0.167, Spearman 0.506. Average gate wall 6.65s, reported gate tokens 4414; zero coding on PASS does not mean zero gate cost.
- Two false accepts against objective strict: tc_motion_0067 and tc_motion_0085, both endpoint/track-validity failures while final blind VLM says 1.0. One false reject: tc_motion_0173, prompt rest failure beyond direction-only scorer. This is a real independent Gate-vs-metric gap, not a legitimate reason to change truth after seeing results.
- 4A actual mean NFE 30.333 (nominal 29.500); failed probe paths actually cost 42, not 40. 4B 25.333 = 36.7% fewer than standalone40. 4B original 0.641, 9/12 strict, App 0.833, vs standalone 0.669, 9/12 strict, App 0.688. It improves appearance and cost, trades off slight point objective; not Pareto dominance over every metric.
- Escalated matched n=5 Draft−Full20: objective 0.109, 95% CI [-0.09106806021984493, 0.4125]; App -0.025, CI [-0.1125, 0.0375]; Nat -0.200, CI [-0.6, 0.0]. With every escalation left out in turn, mean task deltas: tc_spatial_0088=0.136, tc_motion_0115=0.131, tc_motion_0173=0.138, tc_count_0162=0.175, tc_count_0066=-0.036. Apple correction strongly drives the apparent Draft win; do not claim universally better drafts.

## All 12 prompt-specific observations (no task-specific fixes)

### tc_spatial_0175 — A tractor plowing on the right of a farmhouse
- Proxy CVM: Recognizable farmhouse, tractor, field and progressively plowed rows; at f123 farmhouse edge is partly cropped.
- Proxy frozen v4.2: Two clearly separated actors on neutral floor; tractor moves from far right towards the farmhouse. House is a grey box/conical red roof; no field furrows visible in these frames. At f123 tractor approaches/visually overlaps right edge of house.
- Real frames, Pure: Photoreal tractor plowing to the right of farmhouse, clear throughout sampled frames.
- Real frames, CVM: Coherent CG house left and tractor right, emerging brown plowed strip; house partly cropped.
- Real frames, BAM: Recognizable farmhouse and tractor, but very sparse grey studio background and small vehicle; right-side relation survives, field richness and plowing detail much weaker.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.996 / 1.000 / 0.998 / 0.996 / 0.996. Both coded arms get the right relation in 16/16 scored frames. BAM 0.998 vs CVM 1.000 is effectively a ceiling tie in practice, but frozen Appearance drops to 0.188 vs Pure 1.000. Prompt requires plowing, not only a right-side tractor; the neutral floor suppresses field/furrow semantics. Direct route correctly retains Pure.

### tc_spatial_0186 — A penguin waddling on the right of a box.
- Proxy CVM: Distinct box left, recognizable black/white penguin right, changing gait.
- Proxy frozen v4.2: Red box left; a very thin green humanoid-like figure moving right rather than a visually recognizable penguin. Separation clear, but identity and size vulnerable.
- Real frames, Pure: Photoreal penguin right of box on snow, waddle visible.
- Real frames, CVM: Recognizable large penguin right of box in simplified outdoor scene.
- Real frames, BAM: Very small green upright bird-like animal on grey floor, red cube left; requested black/white penguin identity and scale poorly conveyed, though right-side relation persists.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.902 / 1.000 / 1.000 / 0.902 / 0.902. Both coded arms get 1.000 and 16/16 detections, despite BAM's extremely simplified green penguin. The objective checks detector identity and spatial relation, not species-faithful color/silhouette. BAM Appearance 0.312 vs CVM 0.375 vs Pure 1.000 contradicts any claim that minimal geometry guarantees realism. Route correctly avoids unnecessary coding.

### tc_spatial_0011 — A gorilla sitting on the left side of a vending machine in a forest
- Proxy CVM: Forest, dark rounded seated gorilla left, detailed vending machine right; clear side-by-side layout.
- Proxy frozen v4.2: Grey geometric part assembly left, red vending machine right, no forest environment; gorilla head/limbs look detached/block-like and overlap machine edge in projection. Layout right/left is visible but semantics weak.
- Real frames, Pure: Gorilla left of vending machine in a forest, touches machine; sitting posture mostly readable.
- Real frames, CVM: Stylized CG forest, dark gorilla left and realistic-looking vending display right.
- Real frames, BAM: Much more realistic forest appearance than proxy, recognizable gorilla and machine; first sample partly occluded by foreground tree. Mid/end left-right order clear.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.921 / 1.000 / 0.997 / 0.921 / 0.921. All three preserve correct layout. H3 reconstructs a recognizable gorilla plus forest from the crude BAM proxy (Appearance 0.688 vs CVM 0.312). This is evidence that micro/detail simplification can work on some scenes, not a guarantee for all identities. Pure App 1.000 remains strongest; route correct.

### tc_spatial_0088 — A girl walking on the left of an elephant
- Proxy CVM: Recognizable girl left and elephant right with trunk and leg geometry; green outdoor context, near right edge.
- Proxy frozen v4.2: Thin green biped left and red four-legged composite right; elephant-specific trunk/ears not recognizable in the sampled views. Open separation, visible shapes small.
- Real frames, Pure: Photoreal elephant left, girl right: opposite requested relation.
- Real frames, CVM: Correct girl left, recognizable elephant right, cartoon outdoors.
- Real frames, BAM: Small girl left and small red elephant-like animal right, plus cropped giant realistic elephant legs/tusks on right. Visible evidence of inconsistent subject scale/extra elephant-like identity.
- Real frames, 4B: Similar cropped giant elephant, red small animal looks less elephant-like (rounded dog/bull-like body in sampled frames), girl left.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.400 / 0.992 / 1.000 / 1.000 / 1.000. Pure visually reverses girl/elephant relation; DINO records 0/16 correct (0.400), even though blind VLM gives 1.000. Gate catches reversed layout. BAM Full/Draft get objective 1.000, but sampled output contains a toy red animal plus a giant cropped elephant. Blind 0.500/0.375 corroborates semantic degradation. Explicit case of relation score not ensuring identity/scale/count; cannot call a fully faithful solution.

### tc_motion_0067 — An egg rolling from the left to right on the table
- Proxy CVM: Egg rolls over brown tabletop left-to-right; no egg visible in f123 sample, suggests trajectory exits frame.
- Proxy frozen v4.2: Small red egg-like ellipsoid traverses left-to-right over a clearly visible green flat table, remains in-frame at f123. Sparse geometry and unrealistic colors.
- Real frames, Pure: Realistic egg crossing table, clear in middle, not visibly complete at beginning/end.
- Real frames, CVM: Middle sample recognizable egg on tabletop, egg absent at f0/f123 samples.
- Real frames, BAM: Red egg-like sphere translates over green thin table, visible all three samples; apparent gloss and unrealistic green stage remain; rotation cannot be proven from stills.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.000 / 0.677 / 0.000 / 0.000. Pure and CVM score 0: Pure has 0 valid background tracks, CVM has tracked signed dx=-2.06px. Both have a plausible rolling egg in the middle and blind score 1.000. BAM's full-trajectory fit keeps the small egg visible: 297 background tracks, corrected dx=+579.36px, score 0.677 and strict pass. Gate PASS is a false accept against frozen strict objective, not necessarily a visual-task failure; Pure calibrated score is NA, not a recovered numeric success. The routed arms lose this BAM gain.

### tc_motion_0115 — A tractor moves left across the field, its large tires leaving deep defined tracks in the soil.
- Proxy CVM: Large tractor moves right-to-left across brown field; wheels and changing furrows/tracks visible.
- Proxy frozen v4.2: Small green tractor-like macro moves right-to-left on red tapered flat strip; no clear deep tire furrows in sampled frames, but displacement and static floor reference clear.
- Real frames, Pure: Realistic tractor and farm field; center position changes little despite intended leftward motion, soil tracks not prominent.
- Real frames, CVM: CG tractor moves from right towards left; pronounced furrows emerge.
- Real frames, BAM: Realistic tractor and environment, but source-proxy red strip turns field bright red at end; actor stays near center in samples despite clear leftward motion in CPU proxy.
- Real frames, 4B: Similar red terrain artifact and central tractor, visually close to Full20 arm; no inference of equal scores.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.322 / 0.053 / 0.053 / 0.072. Pure moves in the wrong measured direction (+53.56px, score 0). CVM correct dx=-275.55px, score 0.322. BAM proxy moves left clearly, but final H3 tracks/centers tractor; corrected dx=-45.11px (Full), -61.58px (Draft), only 0.053/0.072. Red soil is visible source-color bleed. Both satisfy weak strict direction threshold; displacement magnitude and appearance semantics not preserved. Distinguish downstream control loss from initial compiler motion failure.

### tc_motion_0085 — A toy car drives from left to right, passing miniature buildings and trees
- Proxy CVM: Detailed town road, trees and toy car; car visible around f62, absent at both f0/f123 (edge exits).
- Proxy frozen v4.2: Small red car passes left-to-right by two small block buildings and two trees; all three samples show car inside frame, clear displacement. Sparse background and small size.
- Real frames, Pure: Realistic toy car moves left to right in miniature town, left cropped at start and absent by end.
- Real frames, CVM: Stylized town road, car in center at f62, not seen f0/f123.
- Real frames, BAM: Recognizable toy objects and car moving across frame, all three samples show foreground; subject stays tiny against grey surroundings.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / 0.000 / 0.646 / 0.000 / 0.000. Pure and CVM zero on frozen tracker validity (Pure background visible=0; CVM 240 but target tracking invalid). Actual car crosses and leaves view, and blind VLM gives both 1.000. BAM keeps actor and static mini buildings/trees in view; 204 background tracks, dx=+553.19px, score 0.646. A second false accept of a strict-objective failure by Gate, but endpoint-related metric validity is a confounder. Both routed arms discard this gain.

### tc_motion_0173 — A balloon descends downward from the mid-air, leaving it to rest on the sandy beach.
- Proxy CVM: Red balloon with tether descends in sandy beach context, rests near ground by end.
- Proxy frozen v4.2: Tiny red sphere descends towards thin green plane; no clear balloon tether or beach semantics. At f123 sphere looks below or past the plane's visible right edge; pose/contact review needed.
- Real frames, Pure: Green balloon descends over realistic sandy beach but still appears airborne at f123.
- Real frames, CVM: Red balloon descends and appears to settle on beach, clear target and shadow.
- Real frames, BAM: Small red balloon descends against grey scene with flat green patch; endpoint appears close to plane, but beach and resting contact not convincing. Exact physical contact not resolved by samples.
- Real frames, 4B: Very similar grey background/green patch and small descending red balloon, shadow visible.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.532 / 0.318 / 0.311 / 0.311 / 0.305. Pure score 0.532 and strict direction pass, yet balloon is still suspended at last sample and Gate correctly flags missing rest in preview. Thus a false reject relative to the direction-only frozen truth can be semantically sensible. BAM Full/Draft 0.311/0.305, correct downward tracking but green patch replaces beach and appearance 0.250. CVM provides more faithful beach/rest behavior, blind 1.000 vs BAM 0.625/0.500. Environment and contact not captured by motion-only score.

### tc_count_0033 — Two motorcycles glide down the highway.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Two dark block/vehicle-like composites remain separated; weak motorcycle silhouette/road semantics; f0-f123 positions shift.
- Real frames, Pure: Two recognizable riders/motorcycles on highway in all samples.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Highway and motorcycles realistic; first sample only one clearly visible, mid/end two, partial overlap or disappearance initially.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 1.000 / NA / 0.812 / 1.000 / 1.000. CVM hits frozen 60-turn failure (415,925 known tokens) and delivers nothing. Pure reliably shows two motorcycles and scores 1.000. BAM photorealism is excellent, but exact visible count occurs 13/16 frames (0.8125), consistent with initial overlap. Gate correctly preserves Pure and avoids both coding cost and count degradation.

### tc_count_0162 — One cat lounges in the garden, and two birds swoop overhead.
- Proxy CVM: Cat lounging in garden; two recognizable birds appear f62 but not in sampled f0/f123; may be outside view.
- Proxy frozen v4.2: One tiny dark quadruped and two red/green tiny bird-like entities; overhead movement visible at all three samples but identity/detail and relative vertical separation weaken at end.
- Real frames, Pure: Cat in garden at first; camera looks upward and cat disappears, two birds briefly seen, final sky only.
- Real frames, CVM: Cat remains on grass; two birds at f62 but not clearly both visible at endpoints.
- Real frames, BAM: Cat remains visible across frame samples, red/green birds seen overhead more clearly toward end; realistic garden.
- Real frames, 4B: Similar realistic garden with cat and birds; bird visibility/position differences, end right bird partly cropped. First sample birds not visible.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.562 / 0.594 / 0.656 / 0.656 / 0.500. Pure camera switches from cat to sky, cat/birds co-visible only 4/16 strict frames. CVM 0.594, BAM Full 0.656, Draft 0.500; two birds exactly detected only 5/16 for BAM Full and 0/16 for Draft. Cat stays visible, but tiny birds and stylized/flattened aerial entities remain a bottleneck. Gate FAIL on draft mechanical-looking flying entities is directionally useful, but its diagnostic text is not the objective ground truth. No guarantee Draft preserves fine identity information.

### tc_count_0070 — Three pandas munch bamboo in the garden.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Three grey quadruped-looking composites with three contrasting colors on snouts; animal count legible at samples, panda black/white face and bamboo/munching not visually clear.
- Real frames, Pure: Three clearly recognizable pandas eating bamboo in all shown frames.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Photoreal pandas and bamboo, initially three bodies; at f62 animal overlaps/edge crop, by f123 only two clear faces/bodies.
- Real frames, 4B: PASS, same Pure video.
- Original objective (Pure / CVM / BAM / 4A / 4B): 1.000 / NA / 0.562 / 1.000 / 1.000. CVM fails 60 turns (973,811 known tokens). Pure keeps three pandas for all 16 sampled frames. BAM correctly proxies three bodies but H3 changes/crops/overlaps them (exact count 9/16, objective 0.5625); blind review flags missing third animal. Gate correct PASS preserves prior. This is a final-renderer count/occlusion failure, not missing IR entity count.

### tc_count_0066 — Three apples rolling over the grass.
- Proxy CVM: No delivered proxy, exact frozen P9 60-turn failure.
- Proxy frozen v4.2: Three separated red spheres clearly translate left-to-right over neutral tiled floor; round fruit and count legible, grass absent. Samples alone do not establish rolling rotation.
- Real frames, Pure: One apple centered across three shown frames, clearly fails requested three in these samples.
- Real frames, CVM: No video (frozen coding failure).
- Real frames, BAM: Realistic apples/grass; three front apples f0/f62, some smaller distant fruit at f0, by f123 crop shows two prominent apples.
- Real frames, 4B: Three apples clearer throughout samples, right apple partly clipped late; more faithful visible count in these selected frames.
- Original objective (Pure / CVM / BAM / 4A / 4B): 0.000 / NA / 0.312 / 0.312 / 1.000. CVM fails 60 turns (261,356 known tokens). Pure shows only one apple (0.000). BAM Full proxies three but generates background extra apples/late cropped apples (exact count 5/16, 0.3125), blind 0.5625. Draft same proxy/seed with different mosaic achieves exact 3 in all 16 frames and blind 1.000. Strong individual counterexample to any universally superior Full20 reference; the small n=5 Draft gain is partly driven by this single case.

## Engineering recovery and sealed scope
- First VLM evaluation attempt failed before any VLM scoring call: legacy Hard evaluator import asserted the wrong compatibility pilot manifest. Restored the exact original SHA-pinned P15/P5 legacy manifest in P16 only. CPU import plus real 16/8-frame extraction smoke passed; all 76 original/calibrated objective receipts retained, 76 VLM/style receipts subsequently completed. Exact P16 Holdout, P5 Medium manifest, scoring code, render queue, provider model, source freeze, and historical files unchanged. See eval_import_compatibility_recovery.json.
- Shared GPU ownership guard yielded both eval cards to foreign jobs when they appeared; prior attempts archived. Final cleanup PASS, physical 0MiB/0% verified on GPU4 and GPU7; no foreign PID ever signaled; GPU0/6 excluded. This is a single-seed n=12 heldout result with the full P16 frozen method, not a benchmark-wide or multiple-seed guarantee.
