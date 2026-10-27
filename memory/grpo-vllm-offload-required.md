---
name: grpo-vllm-offload-required
description: tunix shard_input (no global_shape) silently scores the wrong rows on multi-host meshes where a host's batch shards are not leading (v5p-64 FSDP16xTP2) -> KL~10 at step 1; fixed by gemma_shard_input_fix (jax.device_put). offload=true kept as the proven path
metadata:
  type: project
---

Every Gemma 4 GRPO run that ever trained a step (base-start v5p-64, all stopturn v6e-32 attempts)
used `rl_offload_to_cpu=true`. The v5p-64 layout's `offload=False` was first exercised by the fp32
smoke on zhuangl-v5p-64 (2026-10-01): reference per-token logprobs went to -29 nats from a random
position onward in ~half the rows of later microbatches (hosts 1,3,5,7 only), giving KL~10 at step 1.
A forward-only diagnostic on the same 128 sequences was clean in fp32 and bf16 (identical to 4
decimals), so the corruption comes from vLLM staying resident during the trainer's forward passes.

**Why:** with offload=false, vLLM weights + KV cache stay live on the same chips while the trainer
computes; something in that coexistence clobbers the reference forward's buffers. Not fp32-related.

**How to apply:** keep `offload=True` in `layouts.py` for every layout; treat KL != 0 at step 1 of a
fresh start as a red flag (policy == reference there). Smoke/diag tooling lives in
`grpo-gsm8k-20260912/stopturn4096-fp32-smoke-c1-20261001/` and `…-diag-…`; handoff in
`grpo-gsm8k-20260912/STATUS.md`. See [[gemma-grpo-fp32-restart]].

**Root cause (2026-10-02, confirmed):** NOT residency and NOT fp32. tunix `sft/sharding_utils.shard_input`
uses `jax.make_array_from_process_local_data(sharding, x)` without `global_shape`, so a host-replicated
128-row batch is re-stacked as per-host local slices; `rl_cluster` then takes `[0:128]`. On meshes where a
host's batch shards are not the leading ones (v5p-64 FSDP16xTP2: even hosts hold shards 0-15, odd 16-31),
rows 64-127 are another host's rows 0-63 -> reference/old logprobs of completions 0-63 stored on rows
64-127 (byte-identical microbatches, "garbage" starting exactly at completion i's length = pad tokens).
Fix: `gemma_shard_input_fix.py` places host-replicated batches with `jax.device_put`. Detect it with:
microbatch k+1 ref logps == microbatch k, or KL != 0 at step 1 of a fresh start.

**How to apply:** keep the fix installed in every entry on multi-host meshes; any new layout should be
smoke-checked for KL ~ 0 at step 1 before production. Codex review found the missing global_shape.
