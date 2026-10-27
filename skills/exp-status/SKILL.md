---
name: exp-status
description: Answer "what's the status" for rebecca's TPU experiments (runs, the shared pool, TPUs, the controller and the NRP trial) with one read-only command, instead of sweeping logs by hand. Use for any status or "is X running" question.
---

# Experiment status

1. Run `exp-status`, which is read-only and takes about 5 s. For structured data, run `exp-status --json`.
2. Report from its output. Give each task's TPU, phase, latest measured step out of the total, and how old the evidence is. Flag any `!!` warnings first.
3. Dig further only where the output shows a problem:
   - a failure without progress, or a stale code version;
   - evidence over 1 h old on a placed run;
   - low disk.

   Then read that run's supervisor or controller log, and its failure folder if it has one. The run directories are listed in `/home/rebecca/controller/status/sources.json`.
4. Board-only experiments appear without local evidence. For those, use the `jobman-run-status` board command from AGENTS.md.

Rules that still apply:

- A live process or scheduler flag is not progress. Only an increasing measured step or a growing completed count is.
- Count rebecca TPUs only.
- Never read credential files.

When a new run starts, add it to `sources.json` (kinds: `rlvr`, `supervisor`, `nrp`) so that both the status command and the hourly digest see it. To check the change, run `exp-status`. The tests are in `/home/rebecca/controller/status/test_status.py`.

For the hourly digest, see `/home/rebecca/controller/status/README.md`. Its log is `digest-log.md` in the same folder.
