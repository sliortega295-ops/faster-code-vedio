# Reference-video row selection • four CPU fixtures

These four previously used T2V-CompBench prompts are for debugging. They do not constitute an unseen test set. Each has six controlled renders and one original geometry mask stack. There are no H3 outputs or answer keys here.

1. Install NumPy, then run `python -B scripts/check_inputs.py` in this directory. ffprobe enables an additional header check. SHA-256 hashes and frame counts are recorded in the accompanying receipts.
2. Load `artifacts/<case>/id.npz` with `allow_pickle=False`. Array `ids` is uint8 [124,544,960]. 0 = background, 255 = ground, other IDs identify objects in `meta.json`. Events use seconds at 24 fps. These masks come from the original 4D geometry. The box, path, and graph variants have different visible support.
3. For the optional packed-layout integration test, use CodeVideoModel commit `404e03d67c2977b441622ce94411470bb84984a8` on PYTHONPATH with its pinned diffusers commit `90b4e34e79a86ec5e7f2437634fe95ecd2108796`. Run `CUDA_VISIBLE_DEVICES="" python -B scripts/test_h3_select.py`. Set H3_ROOT for real checkpoint configuration, or leave it unset for a fixture. TEST_OUT may point to a new JSON file.

The video rows correspond to a 37 × 17 × 30 grid sorted by time, y and x. The time bins use the native nominal RoPE widths, with no assertion about learned VAE receptive fields. The row gather keeps image prompts, positions, text, generated video and audio rows. This test checks CPU packing with synthetic latents only. Row count and mask coverage do not measure quality or wall time. The six views reuse fitted scenes and cannot establish savings from selecting a representation before coding.

## Shared server setup

The optional `scripts/cache_h3.py --root /dedicated/project` verifies the upstream manifest and downloader in `deps/CodeVideoModel` without fetching weights. Only an explicit `--download` opts into the pinned public snapshot, approximately 196 GiB. It uses a shared lock, supports resuming, checks each file and then uses the original upstream helper to localize the index. Keep model storage outside Git. No CUDA worker is started.

`context/p20_aggregate.json` provides only the aggregate statistics for the corrected baseline. The comparison uses the historical receipts independently of this CPU pilot. The objective noninferiority criterion was not met.
