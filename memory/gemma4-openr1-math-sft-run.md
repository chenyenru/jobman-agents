---
name: gemma4-openr1-math-sft-run
description: One full-data OpenR1-Math-220k SFT on Gemma 4 26B-A4B (grid-first order; checkpoints = learning curve + RL-arm starts); user choices 2026-10-22; ACTIVE since 2026-10-22, waiting for unreserved us-east5 capacity
metadata:
  node_type: memory
  type: project
  originSessionId: 45f503bd-4717-4321-b7d0-4799b46c1be2
  modified: 2026-10-22T11:52:01.271Z
---

Experiment `gemma4-26b-a4b-openr1-math-sft-20261022`, code in worktree `/home/rebecca/repo/sft-rl-code-openr1-math-sft` (branch `openr1-math-full-sft`, from gemma4-posttraining98k-sft 97f23c5):
`experiments/gemma4-26b-a4b/openr1-math-sft/` (run) and `experiments/openr1-math-sft-data/build_data.py` (model-agnostic data).
Run dir `/home/rebecca/gemma4-openr1-math-sft-20261022`; data `/home/rebecca/openr1-math-sft-20261022/data/build-L16384/`.
Unit `gemma4-openr1-math-sft-supervisor.service` (written, not started until the user confirms the launch).

User choices 2026-10-22: Gemma 4 26B-A4B base first (Qwen later on the same data/order); seq 16384; the PostTraining9.8k
recipe (batch 32, lr 1e-5, AdamW b2 .95 wd .1) with **linear warmup 3% then linear decay to 0** (asked what OLMo/Open-R1 use:
both linear; MaxText wsd 0.03/0.97 linear, final 0); **1 epoch, single-pass grid arms**; grid SFT sizes **2,496/4,992/9,984**
(updates 78/156/312; pool stays 10,000, 16 RL-only); retention **"Pinned + epoch ends + latest 2"** (pinned 78/156/312/624/1248 + final;
deletes only under this run's checkpoint prefix, logged).

**Why:** replaces separate nested-subset SFT runs for the SFT/RL ratio grid ([[sft-rl-domain-mix-plan]]).
**How to apply:**
- Data facts: only ~70% of default-split problems have a Math-Verify-true trace (the rest are Llama-judge-only); decontamination
  uses Olmo 3's rule (>=50% of the eval item's 8-grams, ignore mostly-1-char grams) + exact; AIME 2026 is the negative control.
  A raw any-8-gram rule removed ~6% incl. 69 false AIME-2026 hits. 500 stratified problems are held out for eval.
- The user deleted the controller's 150 GB relay disk (rebecca-checkpoint-relay-east5) on 2026-10-22; root disk is tight (~5 GB free).
- Capacity: idle unreserved us-east5 only; on 2026-10-22 all compatible slots were RLVR-reserved or NOT_FOUND ([[pool-tpus-per-region]]).
- v6e-32 at 16384 is unmeasured; an OOM before progress marks the layout failed.
- Built + registered 2026-10-22 (commit d7d984c, not pushed): 62,560 rows = 1,955 updates; train.jsonl 54ee5588 at
  gs://rebecca_east5/openr1-math-sft-data/L16384-54ee5588f57f9070/ (also order/grid-pool-10k/heldout-openr1-500/manifest);
  65,106/93,733 problems verified, 767 dupes, 84 contaminated, 500 held out. Launched 2026-10-22 ~12:30 UTC (user: "Launch: unreserved slots only"): Jobman ACTIVE, unit enabled, supervisor WAITING_FOR_CAPACITY (all compatible east5 slots RLVR-reserved or NOT_FOUND).
- AIME 2026 is NOT a clean negative control: problem 1 is verbatim in an OpenR1 aops_forum row (removed; report AIME 2026 with/without #1).
- pkill/pgrep -f "<script> --raw" matches the watcher shells' own command lines: use PID files.
- 2026-10-22 (relayed by the coordinating session): user chose "Join pool first (SFT > A > B > C)". Commit 86d4225: the
  supervisor follows the RLVR pool protocol (pool.json/pool.lock/pool-state/SFT.json, RLVR pool_choice verbatim) once
  pool.json lists runs["SFT"]; usable v5p-64/v5p-32/v6e-32 (v6e-32 guarded), no v6e-64 (tp4 > 2 KV heads, 75% filler).
  Nominal RLVR owners stay on board/central; the claim names the SFT. Data-order residual is per accelerator.
- Pool live 2026-10-22 21:42 UTC: pool.json priority [SFT, A, B, C], runs.SFT listed by the RLVR session (local_46d0250d);
  SFT.json intents verified. Commit 33a6880 (code_sha 1470036e): waiting=false when no layout usable, failed attempt w/o
  progress skips its slot 10 min, 3 pre-start errors release the slot. No capacity_handoff moves (nominal owners stay).
- 2026-10-23 00:42 UTC first attempt (v6e-32 five:0) died in create_device_mesh: the 4x8 v6e-32 torus needs
  allow_split_physical_axes=true for fsdp16 x tp2 (the pt98k recipe listed v6e-32 but never ran it). Fixed 6d3f581 (layout
  extra_args, placement only); v6e-32 re-enabled with the unit stopped (launch-state layout_reenabled). Memory at 16k still unmeasured.
- 2026-10-23 01:32 UTC TRAINING on v6e-32 five:3 (run bc693181): 16k FITS on v6e-32 fsdp16xtp2 (split axes); ~5.39 s per
  16-row microbatch (every 5th 6.5 s) = ~11.2 s/update (faster than the 17-19 s v5p-64 guess) -> ~6.1 h + saves for 1,955.
  Data-order residual 262,144 = 16 x 16384 exactly; loading hosts [0,2,4,6].
- 2026-10-23 01:43 UTC the v6e-32 spot slice was PREEMPTED at update 27 (before the first save at 39): restart from base.
  Whole us-east5 pool NOT_FOUND afterwards. Pool priority now EVAL > SFT > A > B > C (user put the RL-Zero GSM8K eval first,
  2026-10-23); the supervisor reads it per tick, no change needed. Startup cost per placement ~17 min (setup + 5.5 min compile).
- 2026-10-23 ~03:52 UTC the raw OpenR1 parquets and pass1-cache were deleted in the controller disk-full cleanup; build
  outputs (train/order/grid-pool/heldout) remain locally + in the bucket. A rebuild = re-download at e4e141ec (raw-files.json) + ~1.5 h pass 1.
- Reporting (user 2026-10-23, [[side-sessions-report-directly]]): PushNotification on first committed/restore-verified checkpoint,
  each pinned checkpoint (78/156/312/624/1248), completion, failure needing a decision, blocker; coordinator only for
  capacity/pool questions. Run is in /home/rebecca/controller/status/sources.json (exp-status).
- 2026-10-23 ~04:05 UTC a second v6e-32 (five:4) was preempted during runtime setup; the setup-status SSH hung 900 s. Fixed
  19176f1 (180 s probe cap, 60-min setup deadline, per-claim pre-start count; code_sha 339d0903). Still waiting, EVAL first.
- 2026-10-23 05:33 UTC FIRST CHECKPOINT committed: checkpoints/78 (update 39), save 44 s, just before a spot preemption
  (pushed to the user). 5 v6e-32 preemptions/deletions by 06:20; next attempt resumes from update 39. The supervisor's
  committed list only updates on TRAINING ticks, so read _CHECKPOINT_METADATA directly when checking.
- COMPLETED at optimizer 1955 (checkpoint folder 3910). Folder names are TRAINER steps = 2 x optimizer (pinned opt
  78/156/312/624/1248 = folders 156/312/624/1248/2496). 2026-10-25 cost cut deleted folders 1872/2106/3822 (old verified/
  restore points; 345.6 GiB), logged in checkpoint-deletions.jsonl. Kept: pinned five, 3900, final 3910.
  Later 10-25: pinned folders 156/312/624/1248/2496 stripped to weights only (optimizer_state deleted, 392 GiB) — they are
  no longer resume points; RL arms/evals use model_params. Final 3910 and 3900 still full-state.

