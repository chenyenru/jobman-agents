---
name: gemma4-26b-a4b-aime-europe-exception
description: The gemma4-26b-a4b pretrained AIME completion eval may use europe-west4 v6e-8 (user 2026-10-27); outputs stay in the Europe bucket
metadata:
  type: feedback
---
User 2026-10-27, "yes use that": the gemma4-26b-a4b-base-aime26-completion-20261026 eval may run on europe-west4 v6e-8 slots that no other experiment owns, as well as us-east5. It's an exception to [[no-cross-region-test-staging]], like the Qwen distillation's.

- Each Europe v6e-8 runs one TP8 engine.
- Job files go to gs://rebecca_europe_west4/evals/...; only per-sample scores (no generated text, apart from the inspection job's heads and tails) go to the controller.
- The user also approved deleting the distillation's cached Qwen3.8-27B model on hosts when this eval's setup is short on disk.

**Why:** us-east5 v6e-32s kept getting preempted within 15–30 minutes, and every v5p was gone.
**How to apply:** this applies to this eval only. Ask before extending Europe to any other eval.
