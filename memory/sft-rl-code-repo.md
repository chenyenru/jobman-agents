---
name: sft-rl-code-repo
description: "Research repo chenyenru/sft-rl-code (private) holds MaxText/tunix SFT+RL experiments; library fixes go in fork branches sft-rl/main, not runtime monkeypatches."
metadata:
  node_type: memory
  type: project
  originSessionId: ee98bafd-273d-4987-9b59-fc1792d34907
  modified: 2026-10-09T13:34:54.683Z
---

Created 2026-10-08/09 at the user's request: a private GitHub research repo for MaxText/tunix work, `chenyenru/sft-rl-code` (local `~/repo/sft-rl-code`).

- Submodules: `third_party/maxtext` → private `chenyenru/maxtext` (a mirror of upstream history, not a GitHub fork, so it can stay private); `third_party/tunix` → existing `chenyenru/tunix`.
- Each fork has `sft-rl/pinned` (exact upstream commit the Gemma 4 GRPO runs used: MaxText cc79eb8b, tunix c4ec573d) and `sft-rl/main` (one commit per fix on top).
- The first fork commits replaced grpo-gsm8k `runtime_patch.py` plus the shard_input monkeypatch; tunix shard_input is now scoped by `host_replicated=True` so SFT keeps per-host semantics.
- tpu-inference (0.0.0.post2 sdist) is not forked; its patches live in `patches/tpu_inference.py`.
- Experiments go under `experiments/<model>/<experiment>/`. Per the user's choice, Jobman/ops code goes in the main repo, not a private configs submodule.
- Local full clones used for pushing: `~/repo/_upstream/{maxtext,tunix}-full`. The partial clones (`blob:none`) can't push, and git 2.34 has no `--refetch`.

- 2026-10-09: the 200-step DAPO run (shard `main`) was launched under the user unit `gemma4-deepscaler-dapo-supervisor.service` (`supervise.py`; status at `/home/rebecca/gemma4-deepscaler-dapo-20261008/runs/main/supervisor-status.json`). It retries with the commits pinned at first launch (`heads` in supervisor-state.json), so later repo edits do not reach the run. Push forks with `git -C ~/repo/_upstream/tunix-full push git@github.com:chenyenru/tunix.git ...`; that clone's `origin` is google/tunix.
- 2026-10-09: the DAPO recipe was verified on the us-east5 v5p-32 (run 6e467b5e, 4 updates, exit 0); the Jobman experiment gemma4-26b-a4b-deepscaler-dapo-20261008 is PAUSED until the user approves the 200-step run. Launch with `experiments/.../deepscaler-dapo/launch.py stage|setup|start|status|stop|collect`. Hard-won facts: vLLM KV pages are 16/32 tokens; vLLM must be offloaded during training (training needs 56 GB of scratch); entry.py checks 205 settings against the GSM8K reference; W&B is offline on the hosts and synced from the controller (no credentials on the TPUs).

**Why:** the user wants the experiments in one reviewable research repo built on top of tunix and MaxText, not loose experiment folders.
**How to apply:** put new library changes in fork commits, then bump the submodule. The DAPO recipe for Gemma 4 ([[gemma-grpo-fp32-restart]] lineage) lives at `experiments/gemma4-26b-a4b/deepscaler-dapo/`, and its recipe was agreed on 2026-10-09: 16 prompts per step, 8 prompts × 16 samples per update (2 updates per step), ±1 reward, 10 resample rounds then pad, a 200-step block, eval every 50 steps.
