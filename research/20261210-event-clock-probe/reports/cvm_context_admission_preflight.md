# Concrete next-step artifact: context-safe CVM admission, CPU preflight only

This is a fairness repair candidate, not a new BAM method and not a newly
measured CVM quality or efficiency result. The frozen P9/P16 harness used a
65,536-token local service limit and requested up to 20,000 completion tokens.
Old compaction was based on text characters and a fixed six-image history,
not the actual processed multimodal token count.

On H200, with CUDA_VISIBLE_DEVICES empty and both HF and Transformers
offline, the installed Qwen processor was loaded (no model weights).
From each of the twelve tasks in P9 and P16, choose the highest-input
successful call; also choose the first explicitly logged context-length
rejection per task where available. The CPU tokenizer+image preprocessor
used the exact historical template/effort and actual image bytes.

| Stage | Successful provider input counts matched exactly | Selected rejected requests that fit strict cap after compaction | CPU replay wall (excludes processor startup) |
|---|---:|---:|---:|
| P9 | 12/12 | 3/3 | 7.47s |
| P16 | 12/12 | 5/5 | 7.09s |
| Total | 24/24 | 8/8 | 14.56s |

Nine previously accepted high-input calls were above the conservative
45,536 processed-token input limit, despite having requested 20K maximum
output. Count parity is therefore separate from admission. The initial
strict-reserve preflight incorrectly conflated being historically accepted
with fitting the new full reserve; it was diagnosed and corrected. Do not
claim the older server uniformly rejected every prompt above 45,536.
It could complete short outputs even when the full requested completion
reserve did not fit. Qwen's model config supports 262,144 positions;
65,536 was the historical service setting, not the model's intrinsic
maximum. Feasibility/performance of a larger live context has NOT been
tested on this shared machine.

The new CPU function leaves all requests below the strict cap byte-content
unchanged; when necessary it removes oldest image parts, then oldest
whole exchanges, preserving original system/user task and newest exchange.
It never samples a new response, changes scene instructions, cuts a tool
call in half, or claims to reconstruct a lost conversation. If even pinned
context cannot fit, it fails closed. It keeps historical completion,
turn/refinement and model policy fixed in the proposed corrected baseline.
A higher-supported-context, resource-matched baseline should also be
considered; any compaction could itself affect task quality.

The script and sanitized receipts are provided; reproduction needs the
original private request archives and matching model processor. No raw
transcripts or credentials are included in the public research package.
A live service admission/usage parity check and fresh same-resource coding
pilot are prerequisites to calling this a repaired baseline result.

No GPU inference or historical edits occurred. Only the CPU preflight is
verified. No speedup, delivery improvement or new quality claim follows.
