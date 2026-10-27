---
name: tpu-health-checks-rebecca-only
description: "TPU health checks and fleet status must only count TPUs whose name contains \"rebecca\""
metadata: 
  node_type: memory
  type: feedback
  originSessionId: e019eddf-9c75-4de2-82e5-23daff68176c
  modified: 2026-09-21T04:17:12.995Z
---

When checking TPU health or fleet status, only consider TPUs whose name contains
`rebecca` (case-insensitive, matched on the last path segment of the node name).

**Why:** the `vision-mix` GCP project is shared. Other users' slices — seen as
`linrong-v6e-8_*` and `tpuswarm-v6e32-east5b-*` — otherwise land in the health
numbers and make the fleet look broken when nothing of the user's is wrong.

**How to apply:** discovery/launch paths already filter (`discover_v6e8.discover`,
`rebecca_capacity.matches`, the eval controller's `cloud()` and launch gates,
`idle_resume.ready_nodes`). The gap is the *reporting* layer: `board_status.py`
applies no name filter and reports whatever is in the Jobman DB, so registered
non-rebecca rows inflate `ABSENT` / `needs_verification` / `UNKNOWN` counts.
Before quoting fleet counts from the board, check for non-rebecca `tpu_name`
values. Also watch for state files that accumulate node-keyed entries without
pruning. See [[jobman-experiment-fleet-layout]].
