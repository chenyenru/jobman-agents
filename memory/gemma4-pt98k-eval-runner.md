---
name: gemma4-pt98k-eval-runner
description: "Eval runner/supervisor for the Gemma 4 PostTraining9.8k SFT (manifest v2, 445 held-out + AIME); registered 2026-10-20, waits for idle us-east5 capacity"
metadata:
  node_type: memory
  type: project
  originSessionId: 8ac3ace4-b558-4ee9-9238-930e2a65fe07
  modified: 2026-10-21T00:56:14.976Z
---

Jobman experiment `gemma4-26b-a4b-posttraining98k-sft-eval-20261020`. It was registered and the unit started on 2026-10-20.

- Unit: `gemma4-pt98k-eval-supervisor.service`, running the eval venv's python.
- Worktree and branch: `/home/rebecca/repo/sft-rl-code-gemma4-pt98k-eval`, branch `gemma4-posttraining98k-sft-eval`. The SFT supervisor runs from its own worktree and bundles that worktree's HEAD, so it stays untouched.
- Run dir: `/home/rebecca/gemma4-posttraining98k-sft-20261020/eval`, holding status, results, the venv with the pinned graders, and register.py.
- Manifest v3 (`6944dc19…`) is in force. It is v2 (`10f14e96…`) with the SFT checkpoint list changed: tunix's keep-latest-3 retention deleted r1's 206/412/618, so updates 103 and 309 now come from `gemma4-26b-a4b-pt98k-sft-r1-regen309/checkpoints/{206,618}` and update 618 from `r1/checkpoints/1236`.
- The manifest pins the evaluator files. The supervisor refuses to start if a pinned file changes, so any change to runner/protocol/score/host_setup needs a new manifest version.
- A checkpoint counts as committed only when `_CHECKPOINT_METADATA` has a non-null commit_timestamp_nsecs. Orbax writes the file when a save starts.

**Why:** this eval measures whether the SFT helps (see [[gemma4-posttraining98k-sft-run]]). It uses the repo's fork, as the user asked ([[evals-use-repo-maxtext-tunix]]).

**How to apply:**
- **Inspection gate.** Base step 0 runs held-out questions 0–15 first. Read `results/base-step0/inspection.md`, then write `inspection-approved.json` there. SFT checkpoints go ahead on the automatic checks.
- **Topologies.** v6e-8, v6e-16 (held-out only), v5p-16/32/64. v5p-32/64 are left to the SFT while it waits. v6e-32 is excluded in manifest v3 (OOM at batch 16; tp4 exceeds the 2 KV heads). On 2026-10-20 the user chose "v6e-32s + adapt the eval", and the eval-runner session is adding a tp2 / decode-batch-8 layout in a new manifest.
- **us-east5 v6e-8 capacity, 2026-10-21.** The user said "move this [eval] to the v6e-8s i have in us-east5" and "Stop helper, eval now". All us-east5 v6e-8 slots now belong to the eval on both the board and the central reservations (`eval/assign_east5_v6e8_20261021.py`): machine-7 (`us-east5-v6e-8-machine:0`), olmo3-retry4 :2/:3, refresh-extra x2 :0/:1, and suspended-refresh x3 :0/:1/:2. They came from the finished behavior-sampling-east5 run. The base-sampling helper's session on machine-7 was yielded. The v5p-64 went to RLVR run A. **Only machine-7 and olmo3-retry4 :2 are real capacity.** They are the only ones enrolled in all-ongoing recovery with cloud queued resources. The other six are stale Jobman rows with queued resources NOT_FOUND, checked 2026-10-21. Of those, retry4:3 still shows an old olmo3 CAPACITY_HOLD job link and machine:2 an olmo3 board-resource assignment. Both are moot.
- **v6e-32 lent, 2026-10-21.** Manifest-v5 v6e-32 OOMed at engine init (HLO temporaries 32.57G > 31.24G, 01:18). Both v6e-32 layouts are disabled, and the eval-runner session was asked for a fix. Slot three-20261020:0 is lent to the base-sampling helper, on the board and in the reservation (`eval/lend_v6e32_three0_to_helper_20261021.py`). It returns to the eval after the fix, with the user's OK. Returned 02:0x UTC after the v7 fix (user: "Back to the eval"), via `eval/return_v6e32_three0_to_eval_20261021.py`. The helper's session there was preempted first.
- **Eval COMPLETE 2026-10-22 ~09:55.** All 4 checkpoints are final. On 2026-10-22 its 13 v6e-32 slots moved to the RLVR runs (user: "Both runs, in parallel"): run A got five:0-4 and extra:0; run B got three:0-2, two-20261016:0/1 and two-20261021:0/1. The eval keeps its v6e-8 slots and the v5p-32.
- **Two more v6e-32 slots, 2026-10-21 20:24.** The user said "assign the two v6e-32 to the eval". `us-east5-b-v6e32-two-20261021:0/:1` belong to the new queue. They were quota-blocked (us-east5-b 40 queued-resource limit) when assigned.
- **r1 slices, 2026-10-21 ~17:00.** RL-Zero r1 completed (233/233). The user said "give the slices to the Eval": `east5-v5p32-extra-20260915:0` (v5p-32) and `us-east5-b-v6e32-two-20261016:0/:1` moved to the eval, on the board and the reservations (`eval/assign_r1_slices_to_eval_20261021.py`).
- **More v6e-32 slots, 2026-10-21 03:00.** The user said "yes to the eval for now". `us-east5-v6e32-five-20260914:0-4` and `us-east5-b-v6e32-extra-20260915:0` moved from the completed SFT to the eval, on both the board and the reservations (`eval/assign_sft_v6e32_to_eval_20261021.py`). SFT-618 held-out is first in the eval queue.
- **v6e-32 capacity, 2026-10-20.** Queue `us-east5-b-v6e32-three-20261020` (3 spot v6e-32, enrolled in all-ongoing recovery). Its slots are assigned to this eval on both the board and the central reservations (`eval/assign_v6e32_three_20261020.py`). The user freed the quota by deleting three `yufeng-v6e-32-*` TPUs themselves.
- **Checkpoints.** SFT checkpoints (item `model_params`) are queued automatically once committed.
- **Code changes.** After editing supervisor.py, restart the unit and check that `controller.code_sha` in supervisor-status.json changes.
- **Capacity, 2026-10-20.** At the user's request the us-east5-a v5p-64 (`east5-v5p64-extra-20260915:0`) was moved to the eval, on both the board and the central reservation (take_v5p64_20261020.py). The user said: "after [the 9.8k RLVR continuation, session local_46d0250d] is done preparing, stop the eval for the continuation run." To do that, set the eval's Jobman lifecycle to PAUSED; the supervisor then stops at once and closes its claim. Then move the board and central reservation to the RLVR experiment.
- **RLVR hand-off, 2026-10-20 22:3x UTC.** The RLVR continuation is prepared, but its session's permission check blocked both the v5p-64 move and starting its supervisors, so the user has to decide. Keep the eval running until then; do not do that session's hand-off for it. Once the user gives the go:
  - set the eval to PAUSED;
  - then that session runs `/home/rebecca/grpo-gsm8k-20260912/pt98k-rlvr-20261020/take_v5p64.py`, giving the v5p-64 to run A `gemma4-26b-a4b-pt98k-sft309-rlvr-beta0-20261020` (unit `gemma4-pt98k-sft309-rlvr.service`). Run B (sft103) waits for A.
- **Layouts.** Manifest v5 (`5d684671…`) is in force. v4 cut batches after a v5p-64 OOM at batch 32 × 9,216; measured 48 GB in use at batch 16. v5 added a guarded v6e-32 layout with the KV cache sharded on batch (fork e1ffe26d). The us-east5-b v6e-32 slots three-20261020:0/1/2 are assigned to the eval, and the first READY one gets the layout probe.
- **Base inspection, 2026-10-20 22:46 UTC.** Approved: held-out 0–15 scored 6/16 on both graders, 5 truncated, with no cache corruption.
  - **Protocol issue:** the base model often appends `\n<|turn>user\n<question>` before stopping. `<|turn>` (id 105) is not a stop in the fixed protocol [106, 1], so the repeated question is part of the scored text and the base is penalised. 8 of 16 outputs contain it.
  - Cutting at the first 105 after the fact (exact under greedy decoding) changes strict 6→9; primary stays at 6.
  - The protocol is unchanged. Whether to report a disclosed cut-at-`<|turn>` sensitivity score is the user's decision, and it needs no regeneration.
- **2026-10-21 00:43 UTC.** The RLVR session paused the eval, with the user's approval, and took the v5p-64. By then base held-out 0–111 had been collected.
  - I resumed the eval (ACTIVE) on its own capacity: the three us-east5-b v6e-32s and one v6e-8. The v5p-64 is reserved for the RLVR, so it is never taken.
  - Manifest v6 (`3c6fa8ab…`) adds the user-approved turn-cut sensitivity score (cut before the first `<|turn>`, id 105), next to the pre-registered primary scores and with McNemar under both.
  - At 112 rows: primary 19 vs 20 cut, strict 19 vs 24 cut, and 40/112 rows have a fake turn.
- **Measured HBM** (Gemma 4 26B-A4B, OfflineEngine, tp2, cache replicated except on tensor), after engine init:
  - v5p-64 at 16 × 9,216: 48.1 of 95.7 GB.
  - v5p-64 at 32 × 9,216: OOM.
  - v6e-8 at 4 × 9,216: 17.5 of 31.2 GB.
  - This works out to about 310 KB of KV cache per position per chip, with weights at about 2 GB per chip on 32 chips and about 6 GB on 8. The generate program needs about 2 GB on top. v6e-8 AIME at 4 × 17,408 is predicted at about 29.7 of 31.2 GB.
- **Real capacity.** From 2026-10-21 the eval has at most two us-east5 v6e-8s (machine-7, and olmo3-retry4:2) plus the three v6e-32s. The other v6e-8 rows are stale NOT_FOUND entries.
- **v6e-32 probe OOM, 2026-10-21 01:18 UTC.** It failed during load (from_pretrained built its decode-batch cache replicated). Diagnosed a MaxEngine leak with it: an eager, unsharded decode-batch cache stayed on device 0, so chip 0 held params + 3 × cache on every topology.
  - Both are fixed in fork db29bf3a, under manifest v7 (`fe932b08…`).
  - Guarded verdicts now hold only for a layout signature (layout entry + MaxText commit), so the v6e-32 probe is re-armed.
  - Corrected memory model per chip: params + 1 × KV cache, about 110 KB per position per chip with tp2.
- **Slot :0 is lent.** `us-east5-b-v6e32-three-20261020:0` is lent to the base-sampling helper until the user moves it back; don't move it.
- **v6e-32 validated, 2026-10-21 06:28 UTC** (manifest v8, same-hardware control, the user's choice).
  - Split vs unsplit cache on the same v6e-32: 14/16 prefix matches, so it passes.
  - v6e-32 vs v5p-64, same layout (hardware only): 12/16, the same as the failed probe. Cross-hardware near-tie flips explain the probe failure.
  - Per-question outputs therefore depend on the hardware generation. Disclose this next to the paired McNemar results; every job's accelerator is in jobs/*.meta.json.
  - At 06:29 SFT-618 held-out started on v6e-32 extra-20260915:0. Queue order lives in the run-dir queue-order.json (user-approved).
- **Interim, 2026-10-21 17:05 UTC.** Held-out, SFT-618 vs base: primary 140 vs 43/445 (McNemar p=3e-23); strict 136 vs 52; turn-cut sensitivity 140 vs 46 and 136 vs 63.
  - Base outputs: 233 truncated, format 0. SFT-618: format 422/445, no language mixing.
  - Capacity pool: eleven v6e-32 slots plus the r1 v5p-32 (batch 8; batch 32 would fit if the user asks).
- **Base step 0 final, 2026-10-22 04:19 UTC.**
  - Held-out: primary 43/445, strict 52; turn-cut 46/63.
  - AIME 2024: 0/30. AIME 2025: 0/30.
  - W&B run gemma4-pt98k-eval-base-step0-5d684671; bucket gs://rebecca_east5/gemma4-posttraining98k-sft/eval/8fcdaccdb13f/base-step0/.
  - The empty W&B runs (v2 10f14e96, v3 6944dc19) are tagged superseded.
- **Complete, 2026-10-22 09:55 UTC.** The Jobman experiment is COMPLETED and the unit is stopped and disabled.
  - Held-out primary: base 43, SFT 103 → 131, 309 → 140, 618 → 140 (McNemar p ≤ 7e-19).
  - AIME: at most 2/60 for every checkpoint, so SFT does not help on AIME.
  - Results table is in the eval-branch README (813c96d); comparison.json is in the bucket.
