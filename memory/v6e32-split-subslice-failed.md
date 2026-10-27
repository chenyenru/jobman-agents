---
name: v6e32-split-subslice-failed
description: "Splitting a v6e-32 into two 4-host process groups (TPU_PROCESS_BOUNDS=2,2,1) failed TPU init and each attempt preceded a Google maintenance event; don't retry"
metadata:
  node_type: memory
  type: project
  originSessionId: 595abb76-a7de-4d72-86a7-be3b03ec4f89
  modified: 2026-10-10T22:20:42.208Z
---

2026-10-10, behavior-sampling eval (Gemma 4 26B-A4B, 8,192 context): a v6e-32 cannot run it as one process group (decode batch >= 16 needs ~44 GB KV per chip), and one 4-chip host needs ~35 GB per chip. Tried two independent halves (workers 0-3 / 4-7; HOST_BOUNDS 2,4,1, so each half is 4x4 chips) with TPU_PROCESS_BOUNDS=2,2,1, TPU_CHIPS_PER_PROCESS_BOUNDS=2,2,1, TPU_PROCESS_ADDRESSES=<4 internal IPs>:8476, CLOUD_TPU_TASK_ID=k, TPU_VISIBLE_CHIPS=0,1,2,3. Hosts 4-7 initialized; hosts 0-3 failed both times (SLICE_FAILURE_CHIP_DRIVER_ERROR, then TPU_RET_CHECK index_on_host 0 vs 1). Each slice had a Google maintenance event 3-6 min later (one PREEMPTED, one UNHEALTHY_MAINTENANCE). v6e-32 was removed from the eval's PLACEMENTS.

Jobman also refuses two live claims on one TPU (external_partition_overlap_insert trigger; partition claims exist only for v6e-64 and not alongside the same experiment's other placements).

**Why:** avoid re-deriving this and avoid damaging shared spot capacity (these v6e-32s are Qwen3.5's fallback).
**How to apply:** don't propose v6e-32 sub-slicing again without new evidence; v6e-16 (batch 8) is the smallest-HBM-per-chip v6e option for this eval. Related: [[maxtext-inference-kv-cache-scales-with-slice]], [[qwen35-deepscaler-grpo-run]].

**New evidence (2026-10-15):** a *single-host* split works. On the us-east5-b v6e-64 (16 hosts x 2x2 chips) host 0 initialized alone as 1 process / 4 chips with TPU_PROCESS_BOUNDS=1,1,1, TPU_CHIPS_PER_PROCESS_BOUNDS=2,2,1, TPU_VISIBLE_CHIPS=0,1,2,3, TPU_PROCESS_ADDRESSES=localhost:8476, CLOUD_TPU_TASK_ID=0 (pinned eval runtime, jax 0.11.0, libtpu 0.0.44): ICI all-reduce exact, matmul ok, devices released, slice stayed READY/HEALTHY with the same id 9+ min later. Concurrent multi-host fan-out and the model at 4 chips are still untested. The multi-host halves remain unproven (likely host-geometry mismatch).
