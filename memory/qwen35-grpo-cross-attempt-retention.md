---
name: qwen35-grpo-cross-attempt-retention
description: Qwen3.5 GRPO supervisors delete superseded earlier-attempt bucket checkpoints only after an observed verification; restore points recorded in <run-dir>/checkpoint-retention
metadata:
  node_type: memory
  type: project
  originSessionId: 8c557e4f-2fc9-4440-84bc-72a8a41eaf23
  modified: 2026-10-16T19:16:17.695Z
---

Since 2026-10-16 both Qwen3.5 GRPO supervisors (DeepScaleR, GSM8K) run retention.py. It records each attempt's restore point create-once in `<run-dir>/checkpoint-retention/attempts/` (mirrored as `<run_id>/RESTORE_POINT.json`). It marks a start point verified when the next attempt's coordinator passes it. After that it deletes closed attempts' step folders, keeping the latest two verified checkpoints, everything newer and pinned steps. Deletions are logged in deletions.jsonl.

**Why:** each preemption left ~55 GB in an orphan `<run_id>/` folder; daily-budget pressure, see [[daily-gcp-budget-cap]]. The user approved a manual Tier 1 cleanup on 2026-10-16 (`~/storage-cleanup-20261016/`) and kept GSM8K 211–214, so supervisor restarts deliberately delete nothing.

**How to apply:** `retention.py plan` to dry-run, `retention.py apply` only with user OK. GSM8K 211-213 were deleted with user OK on 2026-10-16; GSM8K now holds 214, 215, 232, 233. Related: [[qwen35-deepscaler-grpo-run]], [[qwen35-gsm8k-grpo-run]].
