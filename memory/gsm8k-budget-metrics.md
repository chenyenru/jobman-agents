---
name: gsm8k-budget-metrics
description: GSM8K SFT-vs-RL compute budget (chip-h/FLOPs/tokens) in gsm8k-budget-metrics-20261012; instrumented RL re-run pending; production GRPO controllers steal reserved TPUs
metadata:
  node_type: memory
  type: project
  originSessionId: ee180be7-6121-4d3a-88b7-d16a3f56b3c6
  modified: 2026-10-12T01:41:03.670Z
---

2026-10-12: per-arm budget for every GSM8K SFT/RL run is in /home/rebecca/gsm8k-budget-metrics-20261012/BUDGET.md
(backfill/*.json with measured/derived/estimated tags; instrumentation/ hooks for tunix GRPO + MaxText SFT).
Headline: RL base ~685 productive v5p chip-h vs CoT-SFT ~19 v6e chip-h; FLOPs gap only ~5x (1.2x incl. R1 teacher).

Instrumented re-run: grpo-gsm8k-20260912/budget-rerun-fp32-v5p64-20261012, Jobman
gemma4-26b-a4b-gsm8k-grpo-fp32-budget-rerun-20261012, unit gemma-grpo-fp32-budget-rerun.service, PENDING_CAPACITY.
SFT re-run has no auto-launch adapter (hand-driven chain; runtime venv deleted 10-09).

**Why:** user wants SFT and RL compared on a fair budget axis (post-training budget definition work).
**How to apply:** production GRPO controllers' launch() removes the target TPU from other experiments'
assigned_resource_ids — when cloning one, keep the `reserved_elsewhere` guard so idle-but-reserved capacity is
not taken. See [[keep-capacity-requests-reassign-only]], [[never-publish-to-huggingface]].
