---
name: controller-archive-storage-map
description: Where old experiment folders and controller code went in the 2026-10-27 vis-della migration prep; read the storage map before restoring or cloning
metadata:
  node_type: memory
  type: reference
  originSessionId: 61e578d2-163e-4e36-a541-18933f6ff89e
  modified: 2026-10-27T21:47:05.981Z
---

Storage map (read first): `gs://rebecca_east5/controller-archive-20261027/README.md`, local copy `/home/rebecca/controller/STORAGE-MAP.md`.

- 72 old experiment folders archived 2026-10-27 as `gs://rebecca_east5/controller-archive-20261027/<folder>.tar.zst` (sha256-verified readback; `MANIFEST.jsonl`, `EXCLUDED-FILES.txt` alongside). Restore only inside us-east5.
- Code to clone on vis-della instead of copying `~/repo`: sft-rl-code worktree branches + `wip/main-deepscaler-dapo-20261027`; maxtext/tunix `sft-rl/keep/<branch>`; jobman `wip/controller-snapshot-20261027` (the code the controller actually ran).
- The user is moving the controller to vis-della; only active folders (listed in the map) go there. Local copies of archived folders were not deleted as of 2026-10-27.

- Agent files (AGENTS.md, this memory folder, exp-status skill, storage map) are also in the private repo `chenyenru/jobman-agents` (created 2026-10-27); install steps in its README.

Related: [[controller-disk-headroom]], [[daily-gcp-budget-cap]], [[sft-rl-code-repo]].
