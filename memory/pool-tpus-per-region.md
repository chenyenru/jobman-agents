---
name: pool-tpus-per-region
description: "User wants TPUs pooled per region to maximize task throughput, not strictly assigned one slot per run; us-east5 pool priority is now just VEROSFT (2026-10-27); evals join first and leave on completion"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 791a198e-9d37-4500-b905-5261b37393de
  modified: 2026-10-22T10:42:54.114Z
---

The user said on 2026-10-22: "a tpu doesn't have to be strictly assigned to a task. i want maximize throughput on the task for one region." Treat a region's compatible TPUs as a shared pool. Any waiting run of the active task may use any READY, idle, unclaimed pool slice, still with one placement per run, and no running run is stopped to free a slice for another.

For the PostTraining9.8k RLVR runs, the user chose priority "Run A first" (A > B > C) for newly free slices. On 2026-10-22 they put the OpenR1-Math full SFT at the top ("Join pool first (SFT > A > B > C)"). On 2026-10-23 they put the KL-off RL-Zero r1 step-233 GSM8K eval first ("i want you to put that evaluation finishing as the top priotity"; reconfirmed to the coordinator: "I confirm"), so the order is EVAL > SFT > A > B > C. The current order lives in pool.json; `exp-status` prints it. By 2026-10-27 the priority is just VEROSFT (the Qwen3.8 distillation): EVAL, SFT, A, B and C left the list, and SAMP and KL were marked ABANDONED by the user ("mark these as abandoned"). One-off evals join first, as "next free slice", and leave on completion. They also chose to grow the us-east5 pool with the eval's v5p-32 and r2's v6e-64, using guarded 8,192-token layouts. The RLVR session implements this.

**Why:** fixed per-run slot assignments left READY TPUs idle while other runs waited (for example, B's spare three:1 while run C had no TPU).

**How to apply:**
- When proposing capacity moves, prefer pool membership over moving single slots between runs.
- Regions stay separate, because checkpoints and data are regional ([[cross-region-resume-10-step-rule]], [[no-cross-region-test-staging]]).
- Keep capacity requests in place ([[keep-capacity-requests-reassign-only]]), and use [[capacity-handoff-tool]] for ownership bookkeeping.
