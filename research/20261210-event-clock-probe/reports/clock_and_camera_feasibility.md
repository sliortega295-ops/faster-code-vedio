# Observable degrees of freedom: CPU feasibility and a concrete alternative

## 1. Camera-only slack on frozen real programs

`audit_camera_slack.py` uses the original v4.2 Three.js runtime and all 12
P17 scene IRs. The 4 camera-scale factors (1.0, 0.95, 0.85, 1.15) were declared
before execution. Orientation, camera target trajectory, all object geometry,
event definitions, motion and materials were otherwise unchanged. Chromium's
WebGL backend was verified to be SwiftShader; all 48 CPU validation runs were
successful. Exact framewise program-state/pose traces are equal to each
baseline, independently of the camera transformation.

Admissibility requires the existing world/projection checks, no new internal
error codes, >=8% border clearance, >=32px visible diameter, <=90% unintended
occlusion. This checks internal executable predicates only, not every possible
implicit user intent.

- 11/12 have at least one admissible source; 10/12 select a non-default scale,
  but almost all select the tiny 0.95 change.
- Raising minimum visible diameter by **3.93px on average** among the 11
  admissible cases, only 1 scene crosses from <48 to >=48px; none cross 96px.
- The 0.85 tight-camera option fails admission on all 12; typical border
  clearance drops from 12% to 5.3%.
- Four-girls painting example has nonmonotone minimum diameter on zoom,
  consistent with foreground overlap: 71.0px at 1.0, 47.4px at 0.95.
- Therefore a trivial camera zoom optimiser is unlikely to yield major gains.
  Larger changes would require solving genuine predicate conflicts / varying
  unconstrained world positions, and must not alter specified relations.

See `camera_slack_audit.json`. This is CPU source feasibility, not a video
renderer experiment.

## 2. Candidate: immutable program, nonuniform computational scene clock

Rather than violate a specified elapsed time to meet the renderer's visibility
heuristic, define a strictly monotone piecewise map $g(t)$ from the original
scene clock to a separate computational clock. Evaluate the same state machine,
trajectories, and camera at $g^{-1}(u)$ when making the native proxy; generate
a video at uniform computational times $u$; only then demap output positions
to original playback time $t$. Rewrite an explicitly specified timestamp in
the conditioning prompt only through the known map; always evaluate against
original prompt and timeline.

At a fixed N=124 internal-frame budget, allocate e.g. 16 frame bins to a
short 2-frame event and compress slack in non-event intervals. The prototype
minimizes a separable convex rate distortion over disjoint intervals subject
to integer frame allocations, exact event-window minima and a lower bound on
non-event sampling rate. It rejects unsupported overlapping windows and
infeasible budgets rather than weakening constraints. Six CPU tests passed.
It guarantees exact time-bin event membership on the source trace, NOT
pixel equality after compression and NOT event correctness after diffusion.

Closest works: ReTime/Semantic Progress Function (2604.22554, SIGGRAPH 2026)
changes temporal RoPE based on semantic embeddings of a prior generation to
change pacing; DLFR-Gen (2504.12259, ICCV 2025) merges target latents during
denoising according to motion frequency; DLFR-VAE (2502.11897) uses content-
complexity-dependent compression. These occupy general temporal adaptation.
Potential distinction would need to be hard, explicit scene-event sampling
requirements, original playback-time restoration, no model-internal change,
and better preservation of low-motion semantic events than visually inferred
rate scheduling. Mere replacement of motion importance by IR scores would
not suffice as novelty.

## 3. P10 retrospective headroom (not a new method result)

In P10's 8 block × 2 seed temporal cohort, sixteenth-frame events were
generated separately under a longer source event window. Reindex those saved
16-frame output event predictions onto each original short interval with a
predefined map (same onset and total 124-frame budget). Fixed reindexing, no
output-dependent alignment or selection.

| Original event duration | Original IoU | Mapped 16f trace IoU | Delta, descriptive scene CI |
|---|---:|---:|---:|
| 2 | 0.0237 | 0.1893 | +0.1656 [+.0466,+.3022] |
| 4 | 0.1403 | 0.2095 | +0.0692 [-.0696,+.2229] |
| 8 | 0.1992 | 0.2462 | +0.0470 [-.0827,+.1859] |

This retrospective diagnostic only indicates a possible effect and very low
absolute event recovery. Longer P10 variants did not globally retime background
or actor trajectories; the script remaps saved predictions, not actual warped
input/output pixels. No model run, independent test or visual quality result.
Actual source-warp-to-video-to-inverse-warp experiments are required.

## 4. Minimal candidate falsification protocol (not yet run)

Use new event-rich programs with independent source contracts, not the P10
calibration blocks. Explicitly include low-motion crucial state events and
high-motion irrelevant distractors, plus sequential and simultaneous events.
Before seeing outcomes, freeze map, renderer config and evaluation on the
original clock. Compare uniform clock, equal-budget RGB-motion/semantic
progress warp, event-clock warp, and a sham output-only warp of the uniform
baseline. Use two matched noise seeds. First validate exact source state
retiming and original event timing; then quantify event IoU, precision/recall,
onset, all non-event trajectories/identity, motion naturalness and actual
service seconds. No posthoc timestamp editing, no selection by test scores.
A separate reduced-native-frame-length experiment is needed for a raw
acceleration claim. Otherwise the claim is success per equal render budget,
not raw speedup.

H200 live preflight found all eight cards occupied; GPU generation remains
NOT_RUN. Old P1–P19 files were not changed.

## 5. Fresh CPU source manipulation was subsequently verified

Using the unchanged P10 synthetic scene source and a two-line continuous
seek adapter, we rendered four already-seen source programs (one per event
category: lift, occlude, color, shift). Uniform playback gives 496/496
byte-identical raw frame PNGs relative to the original discrete seek. Each
two-frame event becomes sixteen computational frames and demaps to the same
original two frame indices. Restored source center RMSE is 1.34–1.38px,
max 3px, as expected from finite resampling. Twelve real CPU proxy images-
to-video sequences are stored with hashes and frame counts. No external
video model was used. The optimized clock can move event onset in internal
time; the earlier retrospective diagnostic had kept onset fixed, so these
are distinct tests. Neither establishes improved final-video semantics.
