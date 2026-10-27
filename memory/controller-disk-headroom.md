---
name: controller-disk-headroom
description: Controller VM root disk (49G) filled briefly 2026-10-23 03:34 and silently halted TPU recovery; keep >8 GB free and check recovery after any ENOSPC
metadata:
  node_type: memory
  type: project
  originSessionId: 791a198e-9d37-4500-b905-5261b37393de
  modified: 2026-10-23T03:55:09.645Z
---

At 03:34:43–52 UTC on 2026-10-23 the controller's root disk (49 GB) filled briefly. In `recover_all_ongoing` (jobman-all-ongoing-recovery.service), the parent respawn loop died on an ENOSPC status write and was left waiting on its children. The unit still read "active", but 6 dead per-slot workers were never respawned, and its status file stopped updating. A preempted replacement TPU (three-20261020:2) went unrecovered until a manual restart at 03:48.

The fix: `concurrent_recovery.py` now catches OSError/ValueError around the status snapshot (backup `.before-enospc-20261023`), and the unit was restarted on code_sha a5535fe9ac2b2f82. After the incident, 5.7 GB was free (88% used). The cause of the spike wasn't found. The user opened a "Disk cleanup" session the same night.

**Why:** an "active" unit doesn't mean recovery is running. A stale `recover-all-ongoing-status.json` (`checked_at`) is the tell.

**How to apply:**
- `exp-status` flags free space under 8 GB and a recovery status older than 5 min. Act on either.
- After any ENOSPC, check every supervisor's status freshness, not just `systemctl is-active`.
- Deleting large dirs still needs the user's OK.

Related: [[controller-log-retention]], [[status-command-and-direct-reporting]].
