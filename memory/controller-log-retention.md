---
name: controller-log-retention
description: "Controller root-disk log caps (2026-10-15): gcloud debug logs hourly cleanup with 6h retention, journald SystemMaxUse=500M; gcloud file logging deliberately left on"
metadata:
  node_type: memory
  type: project
  originSessionId: 5175ed43-4465-41cd-8c71-5f041c53eca7
  modified: 2026-10-15T06:28:49.757Z
---

On 2026-10-15 the controller root disk (49 GB) hit 95% and TPU staging failed with ENOSPC. The user approved:
- gcloud debug logs (~2.2 GB/day, ~90k files/day, from Jobman's constant `gcloud compute tpus` calls): file logging was **kept on** by user choice. `cloud-log-cleanup.timer` now runs hourly at :30 UTC. `~/.local/bin/safe-local-log-cleanup.py` deletes `*.log` files with mtime older than 6h (`RETENTION`), including inside today's directory. Steady state is ~0.5 GB.
- journald: `/etc/systemd/journald.conf.d/50-size-cap.conf` sets `SystemMaxUse=500M`. rsyslog was left unchanged (weekly rotation, 4 copies kept).
- Backups of the old daily versions are in `~/.local/state/cloud-log-cleanup/` (`*.daily-20261015.bak`, `units-daily-20261015.bak/`).

**Why:** Supervisors write status JSON to the root disk, so a full disk breaks experiment recovery.
**How to apply:** If the disk fills again, check `last-run.json` in that state dir and `journalctl --disk-usage` first. Disabling gcloud file logging (`core/disable_file_logging`) is the user-declined alternative; ask before switching.
