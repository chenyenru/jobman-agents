---
name: capacity-handoff-tool
description: "Reassign Jobman TPU slots between experiments with controller/capacity-handoff/capacity_handoff.py (board + central reservation under one lock), not ad-hoc scripts"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 791a198e-9d37-4500-b905-5261b37393de
  modified: 2026-10-21T17:26:23.890Z
---

To move a capacity slot between experiments, use `/home/rebecca/controller/capacity-handoff/capacity_handoff.py`. Run `move --to --unit --from --note RID...`, then `check`. It updates the board assignment and the central `capacity_reservations` (`controller/central-recovery-20260920/config.json`) together under the board `request_lock`. It checks ownership in both registries, refuses slots with active claims, and writes exclusive backups and a journal.

**Why:** the 2026-10-21 Codex and Fable reviews flagged my one-off assign/lend/return scripts. They edited the central config outside the lock, which races the RLVR `queue_gate`, and they overwrote reservation owners without checking. The user approved fixing this ("do 1 and 3").

**How to apply:**
- For any user-approved slot reassignment, run the tool, then `check`.
- Quote the user in `--note`.
- Capacity requests are never touched, in line with [[keep-capacity-requests-reassign-only]].
- The old scripts in `gemma4-posttraining98k-sft-20261020/eval/` are marked SUPERSEDED. Keep them as a record and don't reuse them.
