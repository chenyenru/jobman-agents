---
name: gemma4-posttraining98k-sft-run
description: "Gemma 4 26B-A4B base PostTraining9.8k math SFT retry (618 updates, seq 8192) registered 2026-10-20; supervisor waits for idle unreserved us-east5 capacity"
metadata:
  node_type: memory
  type: project
  originSessionId: 86c9d679-bead-4d64-afd8-98818c502c91
  modified: 2026-10-20T09:50:05.241Z
---

Experiment `gemma4-26b-a4b-posttraining98k-sft-20261020`, unit `gemma4-pt98k-sft-supervisor.service`, run dir
`/home/rebecca/gemma4-posttraining98k-sft-20261020`, code in worktree `repo/sft-rl-code-gemma4-pt98k` (branch
`gemma4-posttraining98k-sft`, experiments/gemma4-26b-a4b/posttraining98k-sft). User choices 2026-10-20: 26B-A4B base (PT),
batch 32 / lr 1e-5 / 2 epochs = 618 updates, eval 445 held-out greedy 8192 + AIME 2024+2025 16384 (eval/manifest-v1.json).

**Why:** retry of the failed Gemma-3 1B 9.8k SFT (≈50 updates of 262K packed tokens) designed so base-vs-SFT is measurable.
**How to apply:**
- The 9.8k targets are short under Gemma 4: median 574 tokens, max 8,191. The "8K–14K traces" belonged to the old 8.8K set.
- Layouts are v5p-64/v6e-32 (fsdp16×tp2) and v5p-32 (fsdp16). v6e-16 OOMs at 8192.
- 2-host slices mix epochs: the 2-epoch HF stream has 2 shards, so `split_dataset_by_node` gives each host one epoch. run_train refuses fewer than 3 loading hosts.
- Checkpoints: 114.8 GiB of full state every 103 updates, measured at update 103; the save took ~37 s. 6 in all is ~690 GiB, about $0.46/day while all are kept. Ask the user before pruning ([[daily-gcp-budget-cap]]).
- Orbax writes _CHECKPOINT_METADATA when a save starts; a checkpoint is committed only once commit_timestamp_nsecs is set (the supervisor checks this since a1eec65).
- 2026-10-20 launch: the user stopped RL-Zero r2 and gave the us-east5-a v5p-64 to this run. First step 11:02 UTC, ~8 s per update. W&B yec01764/gemma4-posttraining98k-sft/cjixk3cu shows "failed" until the final sync (offline-sync artifact).
- Eval runner built and registered 2026-10-20: [[gemma4-pt98k-eval-runner]] (manifest v2 pins its hashes). See [[keep-capacity-requests-reassign-only]], [[rlzero-beta0-run]].

**2026-10-20 outcome**
- The production run COMPLETED 618 updates at 12:34 UTC. Final checkpoint `.../gemma4-26b-a4b-pt98k-sft-r1/checkpoints/1236`; W&B finished.
- **tunix's default LatestN(3) deleted the update-103/206/309 checkpoints.** Only trainer steps 824/1030/1236 survive. Fixed in 97f23c5: run_train keeps all and refuses any other policy.
- The user chose to regenerate 103 and 309 with the `regen309` variant: env SFT_VARIANT, unit `gemma4-pt98k-sft-regen309.service`, run dir `regen309/`, run name `...-r1-regen309`, identical training stopped at update 309.
- To run it first, the user had the step153 eval (`gemma4-sft80-rlvr-step153-eval-20261004`) stopped and PAUSED. Its unit is disabled. It should resume after regen309, but that collides with the user's "keep the v5p-64 reserved for the SFT": the eval controller ignores reservations and would take that slot again. **Ask the user before resuming it.**
- The user said to keep the v5p-64 reserved for this experiment afterwards. The step153 eval controller ignores that reservation, which is how it took the slot.
