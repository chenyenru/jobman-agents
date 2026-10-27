---
name: qwen38-vero-sft-distillation
description: Qwen3.8-27B teacher traces on Vero-600k chart_ocr + spatial_action; target = 60k distinct solved prompts per domain after filtering
metadata:
  type: project
---
Run dir /home/rebecca/qwen38-27b-vero-sft-traces-20261024 (unit qwen38-27b-vero-sft-traces, pool run VEROSFT, top of us-east5 pool).

2026-10-26 user corrected the target: "choose a larger subset first, run distillation, and filter so that the resulting is 60k" -> 60k DISTINCT prompts per domain with >=1 correct well-formatted trace, ~20% margin, proportional per source after the filter (shortfalls filled from high-yield sources in the same domain). That required ~all rows, so manifest v6 (5b595ae3) distills every one of the 200k rows (extend.json, 160k new prompts, 3 x 16k; weak sources "same as now"). Filtering happens at SFT export, together with the canonical action-format rewrite for aitw/mind2web.

**Why:** spatial yields are low (jigsaw 2D 14%, aitw/mind2web ~25% before top-ups), so spatial lands near 60k with little margin and jigsaw/aitw/mind2web stay under their proportional share.
**How to apply:** report solved-prompt counts per domain/source, not raw traces; don't publish to HF. Related: [[gemma4-e4b-aime26-repro]].
