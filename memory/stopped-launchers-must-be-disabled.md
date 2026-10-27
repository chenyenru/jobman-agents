---
name: stopped-launchers-must-be-disabled
description: "Controller launchers stopped without disabling came back on reboot and saturated the 4-core controller VM; stop with `disable --now`"
metadata:
  node_type: memory
  type: project
  originSessionId: c1e4e6b2-7e32-439a-b619-fedeeada4864
  modified: 2026-10-12T03:07:00.778Z
---

On 2026-10-10, 14 controller launchers (fleet dispatch timer, central recovery, gemma publication/eval/upload,
math autostart, etc.) were stopped but left enabled (record: `controller/stopped-launchers-20261010.tsv`).
A reboot at 2026-10-11 23:46 UTC restarted them all, and the `gcloud tpu-vm list/describe` calls that
`fleet_dispatch.py --launch` makes every 30 s pushed load to ~11 on 4 cores. The user couldn't
connect to the controller and kept rebooting it, which brought the launchers back each time.
On 2026-10-12 all of them were stopped and disabled (`controller/stopped-launchers-20261012.tsv` lists their prior state).
`jobman-central-recovery` starts per-workload `recovery_unit`s from its config.json (e.g.
`gemma-grpo-v5p64-recovery.service`) even when they are disabled.

**Why:** a stop that doesn't survive a reboot can make the controller unreachable.
**How to apply:** when retiring a controller unit, use `systemctl --user disable --now`, and check
whether central recovery would restart it. If load is high, check for revived launchers before rebooting again.
The auto-mode classifier blocks me from stopping these units, so the user must run the command.
