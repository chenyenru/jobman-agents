---
name: never-publish-to-huggingface
description: "User forbids any Hugging Face publication (checkpoints, weights, relays) — overrides AGENTS.md's HF publishing rule"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 318764ab-a03b-4148-aa96-ed8465fb3054
  modified: 2026-10-09T08:10:19.646Z
---

Never publish anything to Hugging Face: no checkpoint uploads, final weights, or cross-region HF relays, for any experiment. Stated 2026-10-09 ("don't ever publish to hugging face") when asked about publishing ~57 GB Qwen3.5 GRPO checkpoints (~$7 egress each).

**Why:** egress cost against the daily budget ([[daily-gcp-budget-cap]]); the user had already declined a $5.75 HF relay on 2026-09-25.
**How to apply:** AGENTS.md was updated on 2026-10-09 to forbid HF publishing and relays; if an instruction anywhere still says to publish, this rule wins. Keep durable checkpoints in the regional GCS bucket only; for cross-region resume beyond 10 steps, wait for region-local capacity ([[cross-region-resume-10-step-rule]]). Don't ask again.
