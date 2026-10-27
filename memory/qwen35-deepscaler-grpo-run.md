---
name: qwen35-deepscaler-grpo-run
description: "Qwen3.5-4B-Base RL-zero GRPO on DeepScaleR (arXiv 2609.13443 Table 5, sync) — where the code, supervisor and state live; v6e-32 spot in us-east5-b"
metadata:
  node_type: memory
  type: project
  originSessionId: 318764ab-a03b-4148-aa96-ed8465fb3054
  modified: 2026-10-11T02:18:51.666Z
---

Started 2026-10-09 at the user's request: RL-zero GRPO of `Qwen/Qwen3.5-4B-Base` on DeepScaleR following arXiv 2609.13443 ("Never Giving Up") Table 5 **GRPO baseline** (user: "follow their setup for grpo" — no NGU), synchronous (user choice). Jobman experiment `qwen35-4b-base-deepscaler-grpo-20261009`.

- Code: worktree `~/repo/sft-rl-code-qwen35`, branch `qwen35-deepscaler-grpo` (not pushed), `experiments/qwen3.5-4b/deepscaler-grpo/`. MaxText submodule on branch `sft-rl/qwen35-dense` (dense Qwen3.5 decoder + conversion; not pushed).
- Controller supervisor: user unit `qwen35-grpo-supervisor.service`; state/status in `/home/rebecca/qwen35-4b-deepscaler-grpo-20261009/` (`launch-state.json` — set `paused` to stop auto-retries; `supervisor-status.json`).
- Converted checkpoint: `gs://rebecca_east5/afterpretraining/qwen3.5-4b/base-maxtext-1001bb4d/0/items`.
- Lessons: vLLM needs `use_mrope` (sections 11/11/10) in the engine's maxtext_config; trainer needs FSDP 8 × tensor 4 (248k vocab OOMs under data 8 × tensor 4); us-east5-b v6e-32s are spot and were all reclaimed within ~90 min on 2026-10-09.

- 2026-10-09 21:20 UTC: user said to run on the us-east5-a v5p-64 (`east5-v5p64-extra-20260915:0`) and preempt the Gemma4 GRPO there; minutes later spot reclaimed it. The resource is reserved for this run via central `config.json` `capacity_reservations` (`resource_id` form, added to `staging_reservations.py` so the reservation follows Jobman replacements); Gemma's v5p64 controller now skips reserved slices. Code supports v5p-64 (32-row update microbatches) and v6e-32; rollouts do 2 groups per engine batch. Protocol hash is now 5be1b0b4 with predecessor 299a5af5 (step-4 checkpoint still resumable).

- 2026-10-10: user said they are doing their experiments on Qwen3.5-4B-Base for now. The Gemma 4 DeepScaleR DAPO run (`gemma4-26b-a4b-deepscaler-dapo-20261008`) was paused at the user's request (lifecycle PAUSED, supervisor stopped+disabled; it never passed step 0 on spot v5p-32). Other intended work: behavior-sampling eval on the us-east5 v6e-8; geo3k on a standard node needs no recovery.

- 2026-10-11 operational lessons: (a) the v5p-64 reservation only holds while `qwen35-grpo-supervisor.service` is *active* — never `systemctl stop` it for maintenance (Gemma GRPO grabbed the slice in a 10-min gap); use `restart` only between ticks, or `launch.py redeploy` (request file) for code changes at a bucket boundary. (b) central recovery auto-restarts `gemma-grpo-v5p64-recovery.service` when inactive, so editing its controller-state after a stop gets overwritten. (c) Host tmpfs `run/ram-handoff` (160 GB) fills if old run ids' local snapshots accumulate; launch.py now clears them at each new run (7e4c2ab). (d) MaxText overrides JAX_COMPILATION_CACHE_DIR via `jax_cache_dir`; the trainer passes the shared gs:// cache (5433ba2) — update ~7 → ~3.5–4 min.
- Resident trainer+vLLM work is on branch `qwen35-grpo-resident` (worktree `~/repo/sft-rl-code-qwen35-resident`, smoke test `tools/resident_smoke.py`); untested — needs idle us-east5 capacity (see [[no-cross-region-test-staging]]).

**Why:** a later session must find the run and its supervisor without re-deriving the port.
**How to apply:** check `supervisor-status.json` and the Jobman board first; recovery is automatic. Related: [[sft-rl-code-repo]], [[tpu-health-checks-rebecca-only]].

- 2026-10-12: PAUSED (user) so [[qwen35-gsm8k-grpo-run]] goes first; the east5-a v5p-64 central reservation now names that run (backup config.before-qwen35-gsm8k-reservation-20261012.json). Durable step 42.
- 2026-10-16 storage prune (user): bucket checkpoints kept ONLY at steps 6, 24, 36, 42, 44 (gs://rebecca_east5/qwen35-deepscaler-grpo/<attempt>/step-000NN); steps 2, 4, 26, 28, 34, 40 deleted. Resume point stays durable 42 (44 also present).
- 2026-10-18: trainer JAX cache moved from gs:// to host-local + bucket MANIFEST.json (97a9ba8, user-approved redeploy; worker/jax_cache_sync.py). The gs:// cache cost ~895 List/update (~$0.55/day). Verify on the next placement via each host's `<run>/jax-cache-sync.json` and Monitoring (expect ~0 List at update start). gsm8k-grpo code and the qwen35-grpo-resident branch still use the gs:// pattern. Analysis: run dir jax-cache-gcs-cost-20261018.md.
- 2026-10-19 02:15 UTC: PREEMPTED by the user ("Preempt DeepScaleR now") for the KL-off RL-Zero replicate
  (`gemma4-26b-a4b-gsm8k-grpo-rlzero-beta0-fp32-r2-20261019`): stopped via `launch.py stop` at durable step 136. The east5-a v5p-64
  board assignment and central reservation now belong to that run. DeepScaleR's target is v6e-32 `us-east5-v6e32-five-20260914:3`;
  its supervisor is active and waits for its v6e-32s. Backups: launch-state.before-20261019-preempt-for-rlzero-r2.json and
  central config.before-20261019-preempt-for-rlzero-r2.json.

- **2026-10-20: CANCELLED by the user** ("cancel qwen3.5 deepscaler run"). Jobman lifecycle ABANDONED. `qwen35-grpo-supervisor.service`
  is stopped and disabled, and launch-state `paused` is set (backup launch-state.before-20261020-cancel.json). It was WAITING_FOR_CAPACITY
  with no claim. The latest durable step is 190 (verified; bucket checkpoints kept, nothing deleted). Its 13 v6e-32 board assignments moved to
  [[gemma4-posttraining98k-sft-run]] (board backup control-board.before-20261020-cancel.yaml; script cancel_20261020.py). Do not restart it.
