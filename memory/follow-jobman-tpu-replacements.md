---
name: follow-jobman-tpu-replacements
description: "When rebecca names a Jobman-requested TPU, its recovery replacements (new names) count as the same TPU — granted 2026-10-02 for the R1-KL run"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 76c872b2-fd83-4d6a-89fb-71c96274359a
  modified: 2026-10-02T21:57:43.413Z
---

On 2026-10-02 rebecca approved running gemma4-gsm8k-r1-kl-20261002 on "the europe-west v6e-8 i requested via jobman, even if the name changes". Spot preemption had replaced the named TPU (…r2e25837… → r0f4e1df… → rc353ae4… → r662f5095…), and the auto-mode classifier blocked moving to the new name until she approved.

**Why:** Jobman's recovery service recreates spot slices under new `…extra--r<label>` names. A hard-coded TPU name stalls the run.

**How to apply:** Resolve the current node through the old→new edges in `/home/rebecca/queue-recovery-20260914/recover-all-ongoing-journal.json`. Record the authorization in the experiment's `authorization.json`. The grant was explicit only for that experiment, so confirm before assuming it for new ones.
