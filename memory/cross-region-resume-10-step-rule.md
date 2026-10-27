---
name: cross-region-resume-10-step-rule
description: "When capacity is in another region, resume from a region-local checkpoint if within 10 steps; beyond 10 steps wait for region-local capacity; the HF relay is permanently forbidden (user, 2026-10-09)"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: e32391ac-08bf-46d4-bac6-8edd6546502c
  modified: 2026-09-25T02:25:15.188Z
---

If an available TPU is in a different region from the latest checkpoint, resume
from the best checkpoint already in that TPU's region when it is within 10
optimizer steps of the latest (same protocol hash, dataset revision, seed), and
report the lost steps. That part still applies unmodified.

**2026-09-25 update — beyond 10 steps, do NOT auto-publish.** The "publish the
latest via the HF relay" half of this rule is suspended: publishing crosses onto
the public internet and costs real money (~$0.12/GB GCP egress; a 47 GiB DeepScaleR
checkpoint was quoted at ~$5.75), which the user had not weighed when this rule was
first written. The kill switch is `regional_publication_approval.enabled` in
`controller/central-recovery-20260920/config.json` (set to `false` 2026-09-25; gates
both `regional_bridge_dispatch.tick()` for training resumes and `eval_publication.dispatch()`
for eval checkpoints — both read it fresh every tick, no restart needed to take effect).
When a >10-step cross-region gap comes up, quote the checkpoint size and estimated
egress cost (GCS size × ~$0.12/GB) and ask before re-enabling or publishing manually.

**Why:** user asked "how much gcloud cost is it to publish the checkpoint to
huggingface since this is uploading the model to internet", then "let's prevent
future HF checkpoints for relaying" once the ~$5.75 estimate came back — cost
wasn't part of the original 2026-09-21 tradeoff (idle capacity now vs. hours of
waiting), and once it was visible the user chose not to keep paying it automatically.

**How to apply:** AGENTS.md (Capacity and recovery) also needs this caveat added.
DeepScaleR implements the region-local half in
`ngu-section5-20260916/east5-v6e32-20260919/region_local.py` (used by
`recover_capacity.py` and `deepscaler_recovery.py`); Gemma GRPO in the shared
`grpo-gsm8k-20260912/regional_plan.py` (`region_local_step`). With the relay
disabled, a workload beyond the 10-step gap just waits for region-local capacity
instead of publishing. See [[tpu-health-checks-rebecca-only]].

2026-10-09: the user said "don't ever publish to hugging face" — the relay is off permanently, not pending approval. See [[never-publish-to-huggingface]].
