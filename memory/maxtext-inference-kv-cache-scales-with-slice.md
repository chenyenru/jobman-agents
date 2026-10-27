---
name: maxtext-inference-kv-cache-scales-with-slice
description: "MaxText OfflineEngine decode batch = per_device_batch_size × devices and the KV cache is sharded on tensor only, so a config that fits v6e-8 OOMs on v6e-32 unless per_device_batch_size is scaled down"
metadata: 
  node_type: memory
  type: project
  originSessionId: 383f339e-67c0-4ef7-81d9-55d524501b7a
  modified: 2026-09-23T14:01:05.687Z
---

In the Gemma 4 eval runtime (MaxText OfflineEngine, `gemma4-eval-minishards-20260919`), `max_concurrent_decodes = int(per_device_batch_size * mesh.size)` and the inference logical axis rules leave `cache_batch`/`cache_sequence` unsharded (`cache_heads` → tensor only). Moving the v6e-8 config (per_device_batch_size=1, fsdp=1, ep=4, tp=2, 8192 ctx) to a v6e-32 (fsdp=4) quadrupled the KV cache per chip and failed at `init_decode_state` with `RESOURCE_EXHAUSTED ... 131M free (HBM0)` on 2026-09-23 — the failure looked like a checkpoint-load problem but was the cache allocation right after it.

**Why:** the eval worker feeds 8 questions per shard (`BATCH=8`), so anything above decode batch 8 is wasted HBM; the v6e-32 eval path had never run successfully before, so the config was unvalidated.

**How to apply:** on larger slices pass a fractional `per_device_batch_size` so `per_device_batch_size × devices == BATCH` (0.25 on v6e-32; MaxText accepts floats). Don't assume a bigger slice only adds capacity — check what scales with `mesh.size` first. Related: [[cross-region-resume-10-step-rule]].

**Limit (2026-10-05/10-15):** the fractional fix only works if decode batch stays a multiple of fsdp×ep. With 2 KV heads tp ≤ 2, so a whole v6e-32 needs batch ≥ 16 (OOM) and a whole v6e-64 needs batch ≥ 32 (~88 GB KV/chip): no whole-slice v6e-32/64 layout exists for the 8,192-token Gemma 4 sampling/eval runtime. The sub-slice split also failed ([[v6e32-split-subslice-failed]]). Use v6e-8/16 or v5p, or shard the cache on batch (code change) first.
