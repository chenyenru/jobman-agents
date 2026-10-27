---
name: gemma4-pt98k-rlvr-runs
description: "(CANCELLED 2026-10-26) PostTraining9.8k RLVR beta-0 GRPO runs A (SFT309, 309 steps), B (SFT103, 515), C (base RL-Zero, 618) sharing one us-east5 TPU pool (pool.json, priority A > B > C) since 2026-10-22"
metadata:
  node_type: memory
  type: project
  originSessionId: 3f362a17-3794-41e9-bcc1-f12f58ee829e
  modified: 2026-10-21T20:58:25.715Z
---

Two Jobman experiments: `gemma4-26b-a4b-pt98k-sft309-rlvr-beta0-20261020` (A) and `...-pt98k-sft103-rlvr-beta0-20261020` (B, queued
behind A). Run dirs `grpo-gsm8k-20260912/pt98k-sft{309,103}-rlvr-beta0-20261020`, shared build/evidence in
`grpo-gsm8k-20260912/pt98k-rlvr-20261020` (README.md has the full design). Units `gemma4-pt98k-sft{309,103}-rlvr.service`.
Registered ACTIVE 2026-10-20; units written but not started.

**Why:** user wants SFT vs SFT→RL at equal prompts seen (SFT updates + RL steps = 618 × 32), mirroring the GSM8K 80+153 design, β = 0.

**How to apply:**
- RL step k = the exact 32 rows of SFT update start+k. The order was verified against the SFT logs: total_weights minus
  predicted completion tokens = 131072 on all 1,236 microbatches. The entry disables grain's shuffle and guards each step.
- Reward = eval primary grader answers.py (reference or canonical answer) 1.0 + eval format_ok 0.1. 8192 = 2048 + 6144.
  Train micro 4, KV 2304×256.
- 2026-10-21: the user approved the hand-off.
  - The eval was paused, the slot moved to run A, and both units started. The eval session re-activated the eval for its
    own v6e-32s only.
  - Attempt 380113789447 validated the pipeline to step 1, then was stopped to fix the KV cache: vLLM uses 16-token blocks
    at max_model_len 8448, so the layout now uses 36,864 blocks.
  - The reward now strips the trailing stop string before scoring.
  - Run A restarted fresh as attempt e6a821992612 at 02:04 UTC. It trained at ~6.2 min/step to step 49, then was
    preempted at 08:13 UTC.
- 2026-10-21 review fixes, at the user's "do 1 and 3": run A was held until code-review fixes landed.
  - Fixes: lifecycle gating, replaced instances, confirmed stops, persisted blocks, exact data-order multiset, restore
    identity from the worker, terminal restore and completion, a loud reward grader.
  - Reviews: Fable and Codex re-reviewed, Codex confirmed no blockers left; 48 tests per run.
  - The stale-vLLM-after-restore finding does not apply: tunix's actor offload plus the shared-backbone map syncs vLLM.
    r1 was unaffected; the explicit sync stays as protection.
  - Run A re-enabled ~21:00 UTC, waiting for the v5p-64 replacement to resume from checkpoint 45.
- Retention: the user approved "Latest 3 + every 50th" on 2026-10-20: keep the latest 3, every 50th step, the final step,
  and anything verified or pinned; delete only after a newer checkpoint commits; log every deletion. This is an exception
  to AGENTS.md's keep-all-unverified rule for these runs only.
  - Enabled 2026-10-21 ~21:10 UTC after the user approved in this session: "i allow deletes under
    gs://rebecca_east5/gemma4-posttraining98k-rlvr/".
  - The controller deletes superseded checkpoints, at most 3 per tick, logged in checkpoint-deletions.jsonl.
  - Run A's first deletions (5–30) happen at its resume.
  - Checkpoints are ~256 GiB every 5 steps, so keeping all would exceed the [[daily-gcp-budget-cap]]. Related: [[gemma4-posttraining98k-sft-run]], [[gemma4-pt98k-eval-runner]],
  [[keep-capacity-requests-reassign-only]].
- 2026-10-22: run C (RL-Zero from the base, 618 steps) added; all three run in parallel on guarded v6e-32 layouts.
- 2026-10-22 ~11:00 UTC shared pool ([[pool-tpus-per-region]], [[capacity-handoff-tool]]; user: "a tpu doesn't have to be strictly assigned to a task. i want maximize
  throughput on the task for one region"; "Run A first"; "Add v5p-32 and v6e-64").
  - Pool: `grpo-gsm8k-20260912/pt98k-rlvr-20261020/pool.json`, 16 us-east5 slots. The board/central owner is only
    nominal; any run claims any slot.
  - Placement: under `pool.lock` with `pool-state/<run>.json` intents. Preference v5p-64 > v6e-64 > v6e-32 > v5p-32.
  - The v5p-32 came from the completed eval and the v6e-64 from PAUSED r2, which needs capacity when it resumes.
  - Do not hand these slots to other experiments without the user.
  - Never edit a run dir's controller.py in place: the guard restarts the unit on any change, so a half-done edit goes
    live. Develop in a scratch copy, then copy into A and run `make_plans.py`, which copies to B and C.
- 2026-10-22 ~12:45 UTC cold-start cut (user: "yes, pursue the cold-start cut").
  - Fast init: `gemma_bounded_init.py` zero-fills only Params that are replaced before use: by the checkpoint restore,
    or for vLLM `layers_N` by the first coverage-checked sync.
  - Regional compile cache: `compile_cache.py`, objects at `gs://rebecca_east5/gemma4-posttraining98k-rlvr/compile-cache/<key>/<run>.tar`.
  - Before the cut: about 65 min to learner init on a fresh v6e-32.
  - Fixed the same day: the restore-guard fingerprint did a jnp.sum on host-offloaded params and aborted every host
    (MegaScale host collective). Never run XLA programs on offloaded params; use numpy on local shards.
  - Background waiters: `pgrep -f '<pattern>'` matches the waiter shell itself, so it never exits. Wait on the real PID
    with `kill -0`.
- 2026-10-22 15:17: v6e-32 at 8192 now fits.
  - Fix: the fp32 Adam moments go to pinned host during the accumulation microsteps (`offload_optimizer_for_accumulate`).
    tunix calls update_actor once per microbatch, so the optimizer is recovered only at sync_weights.
  - Validated: B step 1 (HBM 19.39/31.24 GiB), and A step 46 from the v5p-64 checkpoint 45.
  - No reference model at beta 0.
  - The vLLM plugin is the separately installed top-level `maxtext_vllm_adapter`: patch that class, not only
    `maxtext.integration.vllm.*`.
- 2026-10-23 cost cut (user approved 3c + 3d): every-50th milestones are kept weights-only. plan.json
  `retention.milestone_weights_only`; controller `strip_plan`/`strip_optimizer_state`/`apply_milestone_strips` delete a
  milestone's optimizer_state/ once it leaves the full-state keep set (latest 3, final, pinned, two newest verified, live
  restore point). Also runs with no attempt. Stripped steps are never restore points. A and B step 50 stripped (~84 GiB left each).
  Latest-3 unchanged (user did not approve latest-2). Record: /home/rebecca/storage-cleanup-20261023/CANDIDATES.md.
- 2026-10-25 (user "RLVR keep latest 2"): policy LATEST2_EVERY50_VERIFIED_PINNED, keep_latest=2, and retention now also runs
  with no attempt (pending/held/blocked). A step 115 and C step 13 deleted by hand because all three units had been stopped
  at 23:05 UTC with Jobman lifecycle PAUSED (not by the cost session; do not restart them without the user).
  Tests: the `ctl` fixture blocks the real GCS client — before that, a test with every step "committed" reached the real
  bucket (tried A step 307: nothing there). Keep any new retention test on fakes.
- **2026-10-26 CANCELLED by the user ("cancel RLVR A, B, and C runs")** at A 118/309, B 104/515, C 15/618. Jobman lifecycle
  ABANDONED; units stopped+disabled; A/B/C removed from pool.json priority (backup pool.before-cancel-abc-20261026.json).
  The Qwen3.8 trace supervisor's resume_paused() now only resumes experiments still PAUSED (guard added, backup
  supervisor.py.before-cancel-guard), so its completion will not reactivate them. Checkpoints (~3.3 TB in
  gs://rebecca_east5/gemma4-posttraining98k-rlvr/) and central capacity_reservations naming A/B/C were left for the user to decide.
  Same day, user "Keep final weights only": deleted 2.8 TB; kept model_params only for A 50/100/118, B 50/100/104, C 15 (~580 GiB). Not resumable.

