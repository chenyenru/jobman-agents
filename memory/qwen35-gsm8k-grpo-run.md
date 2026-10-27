---
name: qwen35-gsm8k-grpo-run
description: Qwen3.5-4B GSM8K GRPO = exact mirror of the Gemma base-start recipe (budget-instrumented); has priority on east5-a v5p-64; DeepScaleR paused for it
metadata:
  type: project
---
2026-10-12: Jobman `qwen35-4b-base-gsm8k-grpo-20261012`, supervisor `qwen35-gsm8k-supervisor.service`, run dir
/home/rebecca/qwen35-4b-gsm8k-grpo-20261012, code ~/repo/sft-rl-code-qwen35-gsm8k (branch qwen35-gsm8k-grpo, not pushed),
experiments/qwen3.5-4b/gsm8k-grpo. Recipe mirrors gemma4 stopturn4096-fp32 (same 233 batches, beta 0.05 "kl", ratio-1
objective because Gemma stored no old logps, logits/0.9, MaxText RL warmup-cosine, vendored cc79eb8 rewards).

User chose "take priority": central capacity_reservations for east5-v5p64-extra-20260915:0 now names this run;
Qwen3.5 DeepScaleR (`qwen35-4b-base-deepscaler-grpo-20261009`) is PAUSED via launch-state.json `paused` key (durable step 42);
its supervisor stays active. Resume DeepScaleR by removing the key and restoring config.before-qwen35-gsm8k-reservation-20261012.json's
reservation once this run completes.

**Why:** cross-family comparison for the GSM8K SFT-vs-RL budget work ([[gsm8k-budget-metrics]]).
**How to apply:** check supervisor-status.json + Jobman board; BUDGET_METRICS in coordinator.log; W&B yec01764/qwen35-gsm8k-grpo.
Related: [[qwen35-deepscaler-grpo-run]].

SFT follow-on: `qwen35-4b-base-gsm8k-cot6144-sft-20261012` (experiments/qwen3.5-4b/gsm8k-cot6144-sft, supervisor
`qwen35-gsm8k-sft-supervisor.service`, run dir /home/rebecca/qwen35-4b-gsm8k-cot6144-sft-20261012) mirrors the Gemma cot6144 SFT;
user order: runs on the same v5p-64 only after the GRPO run's Jobman lifecycle is COMPLETED (supervisor gate), no board assignment until then.

2026-10-12 later: user moved the SFT to a us-east5-b **v6e-64** (candidates us-east5-b-v6e64-one-20261012:0, us-east5-v6e-64-machine:0,
board-assigned to the SFT), no longer after the GRPO run; layout fsdp16 x tp4. User also asked to save the "token distribution":
per-sequence token counts + per-token target logp/entropy/top-5 per update (worker/token_stats.py) -> .npz per update in
gs://rebecca_east5/qwen35-gsm8k-cot6144-sft/qwen35-4b-gsm8k-cot6144-sft-r1/token-distribution/.
SFT v6e-32 fallback (user 2026-10-12): after the 2 v6e-64 slots, the SFT may claim the paused DeepScaleR run's us-east5-b
v6e-32 slots (its board assignment) only while DeepScaleR's lifecycle is PAUSED; reservations untouched. Layouts in recipe.json
`layouts` (v6e-64 fsdp16xtp4 pdbs .25; v6e-32 fsdp8xtp4 pdbs .5). If DeepScaleR is resumed, the fallback switches off automatically.
2026-10-12 ~11:00: the first SFT attempts died because token_stats called jax.process_index() at import, before MaxText's
jax.distributed.initialize (fixed 933677a; regression test). Europe: user asked for a SEPARATE SFT run in europe-west4 and chose
to pause Gemma base-start (gemma4-26b-a4b-gsm8k-grpo-base-start-20260912-r1, unit gemma-rlvr-v6e16-step2-resume-20260920 disabled,
lifecycle PAUSED) for its v6e-16 slot europe-west4-v6e16-extra-20260915:0. Run `qwen35-4b-base-gsm8k-cot6144-sft-euw4-20261012`,
SFT_SITE=europe-west4 (recipe.json `sites`, worker/site_config.py: placement-only overrides), unit qwen35-gsm8k-sft-euw4-supervisor.service,
run dir /home/rebecca/qwen35-4b-gsm8k-cot6144-sft-euw4-20261012, v6e-16 fsdp16 pdbs 1, base checkpoint converted in-region to
gs://rebecca_europe_west4/afterpretraining/qwen3.5-4b/base-maxtext-1001bb4d (supervisor phase CONVERTING_BASE_CHECKPOINT).

2026-10-14: steps measured ~17-18 min (not 3-4), so user approved bucket commits EVERY step (checkpoint_policy.py
BUCKET_INTERVAL 4->1, commit 1aa3257 + README 3576846; 194 objects/52 GB per commit, +~40 s/step). Applied via
`launch.py redeploy` (stop after the step-92 bucket commit, restage, resume). Gotcha: the coordinator stops after ANY
step once stop-after-step exists, and the supervisor imports bucket_due, so restart qwen35-gsm8k-supervisor.service
only AFTER a redeploy has resumed (an early restart would time the stop on the new interval and lose steps).
Jobman experiment note is overwritten by each launch, so durable record is the README.

2026-10-15: user asked to resume DeepScaleR after this run completes. Transient user unit
`qwen35-deepscaler-resume-after-gsm8k` runs /home/rebecca/qwen35-4b-deepscaler-grpo-20261009/resume-after-gsm8k.py
(log + .result.json beside it): on launch-state completed + durable 233 -> GSM8K W&B sync + lifecycle COMPLETED, central
v5p-64 reservation back to DeepScaleR, board v5p-64 moved GSM8K -> front of DeepScaleR, DeepScaleR launch-state
resource_id=v5p-64 + `paused` removed, lifecycle ACTIVE. Transient = lost on controller reboot (re-arm if so).
This run's supervisor never sets Jobman COMPLETED itself.

2026-10-16: v5p-64 deleted 10-15 17:52 at durable step 212; replacement QR stuck WAITING_FOR_RESOURCES. User allowed
v6e-32 fallback + asked to try v5p-32/v6e-64. Commit 47167e7: HOSTS_BY_ACCELERATOR (per_worker(fn, identity)),
topology v5p-32 (fsdp4xtp4 pdbs2) and v6e-64 (fsdp16xtp4 pdbs.5, rollout_groups 2); protocol 4e877ac8 (pred 2f9edbf0).
Board: DeepScaleR's 13 v6e-32 slots MOVED to GSM8K after the v5p-64 (backup + v6e32-fallback-borrowed.json in the GSM8K
run dir); handoff script returns them. v5p-32 (east5-v5p32-extra-20260915:0) and v6e-64 (us-east5-b-v6e64-one-20261012:0)
NOT added: both in use by gemma4-behavior-sampling-east5-20261009 inference (asked user).
