---
name: olmo3-countqa-retired
description: "User retired all olmo3 and countqa experiments on 2026-10-12; local dirs deleted, olmo3 recovery/monitor units disabled, but olmo3-named Jobman TPU capacity is kept for other experiments"
metadata:
  node_type: memory
  type: project
  originSessionId: 65048253-8905-4917-8ad3-c8fe500c155f
  modified: 2026-10-12T00:31:00.819Z
---

On 2026-10-12 the user said they no longer need any olmo3 or countqa experiments.
Deleted: ~/olmo3-* and ~/countqa* dirs; olmo3-step100-jobman-monitor and olmo3-host2-spot-recovery
units + their dirs in ~/repo/AfterPretraining/data/ (jobman_host2_repair_20260831, olmo3_*). Kept only
olmo3_base_math500_20260831/parsing_audit/dataset.json — curation/posttraining88k_v2/pipeline.py reads it
for MATH-500 decontamination. Also deleted olmo3-east5-shards / olmo3-west4-watcher units with their
watcher scripts, launchers and state in ~/controller (no olmo3 systemd units remain).

**Why:** disk cleanup; the user explicitly wants the TPU requests kept "for other experiments".

**How to apply:** do not resume/recover olmo3 work. Jobman queues with olmo3 names
(e.g. olmo3-v6e8-retry4-east5b-20260826, whose slots run hold tasks and Gemma 4 behavior
sampling) are capacity pools — keep them and only reassign, per [[keep-capacity-requests-reassign-only]].
