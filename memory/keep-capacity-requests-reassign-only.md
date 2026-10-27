---
name: keep-capacity-requests-reassign-only
description: Never stop/delete Jobman TPU capacity requests (queues/holds); the only allowed change is which experiment a capacity is associated with
metadata:
  node_type: memory
  type: feedback
  originSessionId: 595abb76-a7de-4d72-86a7-be3b03ec4f89
  modified: 2026-10-10T06:18:50.796Z
---

All of rebecca's Jobman TPU capacity requests (capacity-hold queues, queued resources, `refresh-*`/`suspended-refresh-*`, asia/europe/central2 holds) must keep requesting capacity. Do not `jobman queue stop` them (that deletes the TPU) or trim them from `jobman-all-ongoing-recovery`'s target list. When experiments change, only change the experiment ↔ capacity association (board `assigned_resource_ids`, reservations, adapter candidate lists).

**Why:** user, 2026-10-10: "i want the tpu capacity to continue requesting. the only thing we should be changing is the experiment a capacity is associated to."

**How to apply:** when pausing/finishing an experiment, reassign its capacity to an active experiment rather than releasing it; when auditing launchers, stopping a workload launcher is fine but capacity holders and the spot re-requester stay. Related: [[follow-jobman-tpu-replacements]], [[tpu-health-checks-rebecca-only]].
