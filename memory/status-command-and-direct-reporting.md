---
name: status-command-and-direct-reporting
description: "Answer status questions with `exp-status` (skill exp-status); an hourly digest session pushes changes; run sessions push-notify the user directly instead of relaying through a coordinator thread"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 791a198e-9d37-4500-b905-5261b37393de
  modified: 2026-10-23T03:55:03.656Z
---

On 2026-10-23 the user said: "make one status command. have scheduled digest. let sessions report to me directly." They had been returning to one coordinator thread just to have it check on subthreads.

- **Status:** `exp-status` (`~/.local/bin`, which runs `/home/rebecca/controller/status/status.py`) is read-only and takes about 5 s. It covers the controller (disk, recovery service), every registered run, the pool, TPUs per zone, and the NRP trial. `--json` prints the same as structured data. The skill is `~/.claude/skills/exp-status`. Register each new run in `sources.json` there.
- **Digest:** the detached top-level session "Hourly experiment digest" (local_0121db8b-2fd4-4db6-ab3e-85f9ef0b26b4, Sonnet) runs `exp-status --digest` at :07 every hour, chaining one-shot CronCreate jobs so it never hits the 7-day expiry. It pushes a notification only when there are events. Log: `controller/status/digest-log.md`. App scheduled tasks don't work on this SSH host.
- **Direct reporting:** run sessions (OpenR1 SFT, RLVR A/B/C, NRP, the RL-Zero GSM8K eval) PushNotification the user on milestones, completion, decisions and blockers, but not on routine progress. They message the coordinator only for cross-run capacity or pool questions. Coordinator-started sessions are detached so their turn notes don't flood the coordinator.

**Why:** relaying through one long thread cost the user attention and filled that thread's context, and it was compacted once.

**How to apply:**
- For any status question, run `exp-status` first, and dig only into what it flags.
- When starting a run session, tell it to push-notify the user directly and to register its run in `sources.json`.
- Keep coordinator threads short, and start a fresh one once a thread gets long. Durable state lives in Jobman notes, run READMEs and memory.

Related: [[pool-tpus-per-region]], [[controller-disk-headroom]].
