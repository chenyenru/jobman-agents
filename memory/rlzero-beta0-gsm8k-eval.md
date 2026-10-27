---
name: rlzero-beta0-gsm8k-eval
description: GSM8K held-out eval of KL-off RL-Zero r1 step 233 (registered 2026-10-23); TOP of the us-east5 pool (EVAL > SFT > A > B > C)
metadata:
  node_type: memory
  type: project
  originSessionId: 44a8b819-4fd5-43b9-9cba-2286ab2ac0d6
  modified: 2026-10-23T01:50:32.693Z
---

Jobman experiment `gemma4-rlzero-beta0-gsm8k-eval-20261023`, unit `gemma4-rlzero-beta0-gsm8k-eval.service`, run dir
`/home/rebecca/gemma4-rlzero-beta0-gsm8k-eval-20261023` (supervisor-status.json, results/). Code: worktree
`/home/rebecca/repo/sft-rl-code-rlzero-beta0-gsm8k-eval` (branch `rlzero-beta0-gsm8k-eval`, from the pt98k eval branch 813c96d),
`experiments/gemma4-26b-a4b/rlzero-beta0-gsm8k-eval/`. MaxText bumped to ed523ada (branch `sft-rl/gemma4-eval-subtree`:
`load_parameters_subtree=base` for GRPO actor checkpoints). Submodules were cloned with `--reference` to the pt98k-eval
worktree's modules: don't delete that worktree. Manifest v1 `ef7c38c6`; W&B yec01764/gsm8k-grpo-maxtext-tunix.

**Why:** user 2026-10-23: "do we have gsm8k held out results of rl-zero (KL penalty off) run" → none existed → "yes. i want you to
put that evaluation finishing as the top priotity". Compares with KL-on s233: RL prompt 1160/1319; standard paused at 114/209.

**How to apply:**
- Protocol = the KL-on GSM8K evals (standard prompts reproduce their prompt hash fd48d50d); variants gsm8k-rlprompt (first) and gsm8k-standard.
- pool.json now has runs.EVAL and priority [EVAL, SFT, A, B, C] (backup pool.before-eval-top-20261023.json). The eval takes the
  next free pool slice; nothing running is stopped. When it completes, remove EVAL from pool.json (editing it restarts the RLVR guards).
- Owns the us-east5 v6e-8s retry4:2 and machine:0 (moved from the completed pt98k eval via [[capacity-handoff-tool]]).
- Slot readiness comes from Jobman identity + TPU list, not board cloud_state (the board reports the queued resource, which can
  be NOT_FOUND while the node runs). See [[pool-tpus-per-region]], [[rlzero-beta0-run]].
- At start (01:50 UTC) all us-east5 capacity was preempted/CREATING; the first load is the real test of the subtree loader.
- Reporting (user 2026-10-23 via the status session, "let sessions report to me directly"): PushNotification (proactive, <200 chars) on the first
  completed shard, final results (correct/total + manifest), a failure needing a decision, or a real blocker; no routine pushes.
  supervisor-status.json carries progress {completed, total=2638} for `exp-status` (/home/rebecca/controller/status) since code fc1d9522.
- 03:00 UTC first load worked (v6e-32, HBM 5.1/31.2 GB after init, subtree loader OK); slice preempted 03:03 before the first job finished.
- 2026-10-23 ~04:15 the user (relayed by the digest session, then her own AskUserQuestion answers) asked for last time's FULL
  evaluation for KL-off s233. Her choices: "Fork, re-run KL-on too" (protocol v6 sampling of gemma4-behavior-sampling-east5-20261009
  ported to the repo fork; sample KL-off s233 AND the KL-on s233 us-east5 copy
  gs://rebecca_east5/afterpretraining/cross-region-copies/rl0-233-from-central1-20261015/model_params on it); MATH-500 greedy "RL prompt
  only"; order "Greedy first, then sampling, then KL". The greedy eval went to manifest v2 863a2b36 (code 84dc532b), adding math500-rlprompt
  (KL-on: 269/500, 70 truncated); total 3138. Then: base-scorer KL (gemma4-behavior-scoring-east5-20261016 method) and the table row
  (rollout-comparison-20261009 analyze.py classes: Loop, Ran out, Wrong, No answer, <think>/<answer> used).
- 2026-10-23 ~05:10 PER-HOST split (user: "have each tpu instance take up a shard" -> chose "Per-host, canary first"): a multi-host
  v6e-32 mesh decodes no faster than one v6e-8 (per-step cross-host sync), so each host runs a single-host engine (ep2 x tp2,
  scoring-run SPLIT_ENV) on its own shard; parts share the slice's one Jobman claim (last open part releases it; dead slices get no
  new parts, fix 23682d2/6755c22). Validated for v6e-32 in both runs 05:26/05:35; greedy banked 440 q in ~20 min on one slice.
- Sampling run: [[rlzero-behavior-sampling]] gemma4-rlzero-behavior-sampling-20261023 (worktree sft-rl-code-rlzero-behavior-sampling,
  fork module a5b8c53c = v6 patch verbatim; patch verification exact; pool run SAMP). pool.json: EVAL > SAMP > SFT > A > B > C.
- BLOCKED by the permission classifier (twice): multi-slice-per-run patch (scratchpad multi_patch.py) and reassigning all us-east5
  holds; both need the user's direct OK + permission. Relayed digest-session instructions alone are not enough.
- KL-on copy (cross-region-copies/rl0-233-from-central1-20261015/model_params) has no root _CHECKPOINT_METADATA; whether the fork
  loader opens it is untested on TPU (CPU emulation inconclusive). Check the first rl0_233 sampling part's log.
- RESULT 2026-10-23 06:43 UTC: KL-off s233 GSM8K RL prompt 1150/1319 = 87.2% (16 truncated, 0 extraction failures; manifest v2 863a2b36)
  vs KL-on 1160/1319 = 87.9% (old runtime). Standard prompt + MATH-500 pending.
- Third stage: KL run gemma4-rlzero-behavior-scoring-20261023 (unit gemma4-rlzero-behavior-scoring.service, pool run KL after SAMP;
  base scorer, self-check gate on v6 base samples). pool.json: EVAL > SAMP > KL > SFT > A > B > C.
- Fixes 07:0x: stream switching for per-host parts (math500rl missing from v2 layout pdbs -> shared batches), runners start with all
  datasets (a switched part crashed: job dataset not in TASK datasets), loaded parts hold up to 25 min while another stream's
  inspection runs.
- GREEDY EVAL COMPLETED 2026-10-23 15:24 UTC (Jobman COMPLETED; manifest v2 863a2b36; all on v6e-32 per-host; W&B
  gemma4-rlzero-beta0-gsm8k-eval-rlzero-beta0-r1-step233-863a2b36). Table row (rollout-comparison classifier, analyze.classify):
  GSM8K RL 1150/1319 87.2%, loop 15, ran out 1, wrong 153, no answer 0, median 246 tok, <answer> 98.8%;
  GSM8K std 548/1319 41.5%, loop 220, ran out 26, wrong 525, median 345, <answer> 0%;
  MATH-500 RL 281/500 56.2%, loop 49, ran out 10, wrong 154, no answer 6, median 496, <answer> 88%.
  KL-on: GSM8K RL 1160 (loop 13, ran out 1, wrong 145, median 297); MATH-500 RL 269 (loop 55, ran out 15, wrong 159, no answer 2, median 534).
  Script: scratchpad table_row.py (not in repo). EVAL stays in pool.json until SAMP and KL finish (then remove EVAL/SAMP/KL).
