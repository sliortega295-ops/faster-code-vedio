# Source check: native duration is already at the H3 minimum

On 2026-12-10 the installed H3 modular-pipeline source and checkpoint
configuration were inspected read-only on H200, without loading a model.
The existing frozen P10 runner uses 124 pixel frames at 24 fps and asserts
37 temporal VAE latents and 18,870 proxy video rows at 960x544. This is not
exactly a universal four-frame/one-latent conversion: H3's aligned pixel
frame count is 17*n+5, and the temporal latent count is 5*n+2. Spatial VAE
stride 16 followed by DiT spatial patch size 2 yields 32px token stride.

The native duration validation in before_denoise.py enforces 5–15 seconds
after alignment. Therefore **124 frames is the shortest supported native
length under the inspected standard interface**. A 107-frame request is
below the minimum; requesting fewer frames or skipping validation in a
custom adapter does not constitute supported model acceleration.

For a future long authored-program test, a length of 243 frames
(10.125 s, 72 latent time positions, 36,720 video rows) or 345 frames
(14.375 s, 102 latent time positions, 52,020 video rows) could in principle
be compared against 124 frames (37 positions, 18,870 video rows) and
original-clock restoration, *if* measured event/motion/appearance fidelity
survives. These are shape arithmetic, not measured speedup or feasibility.
No latency extrapolation is warranted. The existing CVM H3 proxy adapter
itself requires a fixed frame count, so a new isolated variable-length
adapter and identity-clock parity checks are needed. Audio is part of the
packed denoising sequence; ignoring/retiming it is not audio-video
semantic preservation.

This boundary forces a clean scope:
- on existing five-second benchmarks, test quality at equal native compute;
- for speed, use independent longer sparse-event programs and compare
  native-length uniform/motion-aware/semantic scheduling at matched output
  time and quality. This is a NEW workload, not a re-label of P1–P19.
- treat event-bin quotas as source guarantees, not latent occupancies or
  renderer correctness guarantees. Calibrate duration and phase empirically
  on distinct scenes.

H200 at 15:47 UTC: all eight GPUs still reported nonzero occupancy. No GPU
was leased; no new model call ran.
