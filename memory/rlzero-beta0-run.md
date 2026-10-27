---
name: rlzero-beta0-run
description: KL-off (beta=0) RL-Zero GSM8K GRPO run registered 2026-10-16; us-east5 only, priority over the budget re-run, ckpt every 5
metadata:
  type: project
---

Experiment `gemma4-26b-a4b-gsm8k-grpo-rlzero-beta0-fp32-20261016`, dir `grpo-gsm8k-20260912/rlzero-beta0-fp32-20261016`,
unit `gemma-grpo-rlzero-beta0-fp32.service`. RL-Zero recipe with only `rl.grpo_beta=0.0` (rewards +1.0 correct, +0.1 format,
unchanged), budget hooks kept, checkpoints every 5 steps keep 2 in rebecca_east5. Layouts v5p-64 > v5p-32 > v6e-32, us-east5 only.

**Why:** user 2026-10-16 asked for a KL-off R1-Zero run; chose "wait for us-east5", "KL-off run first", "every 5 steps", "keep budget hooks".
zhuangl-v5p-64 was offered and declined.

**How to apply:** the budget re-run ([[gsm8k-budget-metrics]]) yields to it via `yields_to_priority()` while this run waits.
The format investigation found beta is probably not the main cause of RL-Zero's T=1 format breakdown (inherited base tail,
top-k/top-p training vs untruncated eval, no stop incentive), so this run is a clean beta ablation, not a format fix.

2026-10-18/19: v5p-32 and v6e-64 (new, unvalidated FSDP16xCP2xTP2 micro 2 layout) added; r1 launched on the v5p-32 on 10-19 00:58.
A replicate r2 (`rlzero-beta0-fp32-r2-20261019`, same seed, v5p-64 only) took over the us-east5-a v5p-64 from Qwen3.5 DeepScaleR by
user decision ([[qwen35-deepscaler-grpo-run]]).

2026-10-20 10:49–10:53 UTC: **r2 PAUSED by the user** ("stop RL-Zero r2 now and give the v5p-64 to the SFT").
- Its controller is stopped and disabled. All 8 workers were confirmed stopped at 10:51 (during step 41). The claim is closed.
- It resumes from the committed step-40 checkpoint (`.../r2-20261019/checkpoints/actor/40`).
- `east5-v5p64-extra-20260915:0` moved to [[gemma4-posttraining98k-sft-run]] on the board and in the central `capacity_reservations` (backups `config.before-20261020-v5p64-to-pt98k-sft.json` and the SFT run dir's `control-board.before-v5p64-20261020.yaml`).
- r2 still holds the v6e-64 `us-east5-b-v6e64-one-20261012:0` on the board. Resuming r2 needs re-enabling the unit and a slice.
- r1 kept training on the v5p-32.

2026-10-21: r1 finished all 233 steps at 06:55 UTC, with its final checkpoint verified (completion.json). Its slots went to the PostTraining9.8k checkpoint eval at the user's request: the v5p-32 east5-v5p32-extra:0 and the v6e-32s us-east5-b-v6e32-two-20261016:0/:1. r2 is still PAUSED at step 40, its resume checkpoint, and keeps the v6e-64 v6e64-one.
- 2026-10-26: r2's step-40 optimizer_state was deleted for cost (user "Strip r2 optimizer"). r2 can no longer resume; continuing it means a fresh restart. Weights at actor/40/model_params remain.

