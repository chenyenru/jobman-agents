---
name: zhuangl-v5p-64-released
description: zhuangl-v5p-64 (us-central1-a) was released 2026-10-04 but re-granted to rebecca on 2026-10-09; usable again
metadata:
  node_type: memory
  type: project
  originSessionId: d4810e2a-a413-4329-b052-bf75401b306a
  modified: 2026-10-09T05:54:40.652Z
---

zhuangl-v5p-64 (us-central1-a, v5p-64 = 8 hosts x 4 chips, instance id 3244262602847385061) is shared capacity owned by someone else. It was released on 2026-10-04 after the fp32 GRPO run and its evals; rebecca's data on all 8 hosts was deleted then (only `~/.ssh` and default dotfiles kept). On 2026-10-09 the user said "i have zhuangl-v5p-64 again" — it is usable for rebecca work again (first planned use: Qwen3-VL Geo3K on v5p-64).

**Why:** it's lent capacity that comes and goes; availability depends on the user's word, not on Jobman state.

**How to apply:**
- Treat it as granted as of 2026-10-09, but expect it may be returned again; check with the user if it's been a while.
- Its old Jobman resource `rebecca-explicit-7d8a02f95418:0` was marked RELEASED and `explicit_nodes_approved=false` was set in the fp32 plan — re-registration is needed before Jobman will schedule on it.
- Workers were wiped: venvs, models, datasets must be restaged. It's in us-central1 — use `rebecca_central1`, never copy from east5 buckets.
- The node-only rollout cache archive is in rebecca_central1: `node-archive-20261004-zst`.

Related: [[gemma-grpo-fp32-restart]], [[tpu-health-checks-rebecca-only]]
