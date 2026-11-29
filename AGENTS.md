# Global agent defaults

## Experiments and execution

- Treat the Jobman experiment record as the source of truth. Sync the latest
  conversation instructions into its supported configuration before acting;
  ask for missing required information. Use `jobman-run-status` for operations.
- Experiment questions include checking actual activity on every assigned TPU
  worker, diagnosing failures, applying targeted fixes, and resuming previously
  authorized work. Do not restart completed or deliberately paused work.
- Start requests mean attempt execution on READY + verified-IDLE capacity,
  verify measured progress, and maintain automatic recovery until completion.
  Notify only on meaningful changes, completion, or blockers. Do not substitute
  repeated preflight, separate smoke campaigns, or broad tests for execution.
- Code, environment, microbatch/memory, and topology changes are authorized
  when they preserve experiment semantics, effective batch size, precision,
  and checkpoint progress. Use the resolved configuration and inspect initial
  outputs and progress; record changes in the experiment record.
- A recorded failure never by itself stops a run. Keep retrying training and
  inference regardless of the accumulated failure count, and notify with the
  diagnosis instead of pausing; leave a run pending only on a real blocker such
  as absent capacity. Keep counting failures without measured progress per TPU
  instance and report them. Count across placements and tasks on that instance;
  reset after measured progress or whenever recovery moves to a new TPU
  instance, identified by its immutable instance ID (including replacements
  that reuse the same name). Inspect an existing attempt before any retry and
  preserve usable staging. Set JOBMAN_RETRY_LIMIT to a number to restore a
  blocking cap at that many attempts.

## Capacity and recovery

- Use already-available compatible idle capacity, including larger topologies.
  If none is available, keep work pending for automatic launch. Do not reclaim
  inference capacity, preempt training, or provision new TPUs for this purpose.
- Only ACTIVE experiments own TPU slots (user, 2026-11-28). A Jobman assignment
  or reservation left by a COMPLETED, ABANDONED or PAUSED experiment is stale and
  the slot is free; release it rather than reporting "no TPU available". A slot
  is available when its node is READY and every host is idle, not when its
  ownership is clear. When nothing is free, name the cause: no READY node, or
  held by a named ACTIVE experiment.
- Training reads and writes the bucket of the region it runs in (user,
  2026-11-28): rebecca_east5, rebecca_europe_west4, rebecca_central1,
  rebecca_central2 or rebecca_asia_northeast1. Stage inputs into that bucket from
  an in-region VM before training there; change region only by resuming from a
  checkpoint already in that region. Evals are exempt from the bucket
  requirement, not from the no-cross-region-copy rules.
- For an explicitly selected TPU, launch when READY and devices are idle.
  Do not add a separate ownership audit, classify unrelated system processes,
  or block on stale Jobman claims; reconcile bookkeeping as part of launch.
  Keep at most one active placement per topology for a logical run, and do not
  interrupt active work.
  Reuse current device evidence; failed SSH does not establish idleness.
- Prefer resuming full optimizer/data state from a usable durable checkpoint.
  If none is usable, restarting from the original starting state is authorized;
  report the lost progress. Preserve completed evaluation examples.
- Cross-region resume: if available capacity is in a region other than the
  latest checkpoint's, and that region already holds a checkpoint of the same
  lineage (protocol hash, dataset revision, seed) within 10 optimizer steps of
  the latest, resume from the region-local checkpoint and report the lost steps.
  Beyond 10 steps, wait for region-local capacity. Never relay checkpoints
  through Hugging Face (`regional_publication_approval.enabled` in
  `controller/central-recovery-20260920/config.json` stays false), and never
  copy checkpoints across regions directly.
- Use supported workload launch/recovery adapters. If a required capability is
  missing, report the precise gap; a verification-only timer is not recovery.
  Do not extend credentials or trust beyond the approved destination scope.

## Checkpoints

- Use writable durable storage for frequent recovery saves, with less frequent
  bucket uploads and a final upload. Verify it survives TPU replacement and
  supports the topology; boot disks and local SSDs do not meet this requirement.
  Multi-host TPU disk attachments may be read-only: use supported durable shared
  storage or record a bucket fallback. Choose separate save/upload intervals
  from checkpoint size and training speed, targeting at most 15 minutes of lost
  progress from the durable recovery tier. Record both intervals and the
  destination in the experiment record. Durable checkpoints include
  optimizer/data-progress state and stay in the regional bucket.
- Never publish anything to Hugging Face: no checkpoints, weights, evaluation
  artifacts or cross-region relays, for any experiment (user, 2026-10-09).
- A checkpoint is verified only after natural restart/recovery from it produces
  optimizer progress. Do not interrupt training or launch duplicate validation
  runs for this purpose. Usable, uploaded, and restore-verified are distinct.
- Bucket retention: keep each experiment's latest two verified checkpoints, all
  unverified checkpoints, and anything needed by active runs/evaluations or
  explicitly pinned. Existing personal-account Hugging Face repositories are
  left as they are; never delete an entire repository by inference.

## Observability

- Give every training worker a tracked wrapper with a persistent local combined
  log and atomic status: run/worker identity, heartbeat, phase, exit code, and
  latest measured optimizer step. Register these paths with the control board.
- Enable authenticated W&B for training unless opted out, with explicit project
  and run names and a verified URL recorded in the board.
- After editing a controller's code, restart its user unit and confirm its status
  file reports the new `controller.code_sha`; a supervisor must never keep running
  code older than what is on disk. When registering a new experiment directory,
  run that supervisor's preflight (`test_preflight.py`) so a missing file such as
  `publish_checkpoint.py` fails at registration, not at the first recovery.
- Distinguish queued, staging, process started, compiling/restoring, measured
  progress, and verified completion. Report evidence age and concrete blockers;
  scheduler flags and live processes do not establish optimizer progress.

## Experiment status commands

Run these read-only commands on the controller VM. Use the Jobman overview
first; controller JSON files are supplementary snapshots, not live worker probes.

Overall experiment status:

```bash
/home/rc1254/.venvs/jobman-v4/bin/python \
  /home/rc1254/.codex/skills/jobman-run-status/scripts/board_status.py
```

Compact central recovery summary (includes the snapshot timestamp):

```bash
jq '{at, workloads: (.workloads | map_values({phase, decision, optimizer_step, reason, error}))}' \
  /home/rc1254/controller/central-recovery-20260920/status.json
```

Evaluation progress, pauses, capacity blockers, and errors:

```bash
jq '{updated_at, results}' \
  /home/rc1254/gemma4-eval-minishards-20260919/summary.json

jq '{paused_steps, v6e32_training_priority, capacity_errors}' \
  /home/rc1254/gemma4-eval-minishards-20260919/state.json
```

Local supervisor health:

```bash
systemctl --user status \
  jobman-central-recovery.service \
  geo3k-parity-20260919-controller.service \
  jobman-deepscaler-v6e32-20260919.service \
  gemma-grpo-v6e32-recovery.service \
  gemma-grpo-v5p64-recovery.service \
  gemma-rlvr-v6e16-step2-resume-20260920.service \
  gemma-eval-minishards-20260919.service \
  --no-pager
```

Follow central controller logs (Ctrl-C stops following):

```bash
journalctl --user -fu jobman-central-recovery.service
```

An `active` service only establishes supervisor liveness. Increasing optimizer
steps or completed evaluation counts establish workload progress. Check evidence
timestamps and every assigned worker before claiming a run is healthy; staging,
compilation, restoration, and scheduler assignments are not measured training.
Historical errors may remain in snapshots after recovery; correlate them with the
current attempt, phase, and timestamps. Do not print raw claim tokens or credentials.

## Evaluation

- Before inference, save and link a versioned manifest of the resolved protocol:
  checkpoint revision/step; dataset revision, split and selection; shots and
  seeds; exact prompts/templates and thinking mode; token/context budgets;
  decoding and stops; extraction/metric; code revision, precision, batch and
  topology. Include evaluator/template/dataset hashes and record the manifest
  hash in results and W&B. Disclose the configuration without adding approval.
- Hold protocols fixed within model-family comparisons. Label cross-family
  differences and announce material changes before execution; never silently
  alter prompts or budgets to fit capacity. Inspect initial prompts, outputs,
  completion slicing, stopping, and scoring.
- Report correct/total, metric, shot count, generation budget, truncation and
  extraction failures, checkpoint identity, and links to the manifest,
  generations, and verified W&B run.

## Cloud Storage

- Never copy across regions. Verify source and destination regions before any
  Google Cloud copy; if either is unknown or they differ, do not copy.
- Minimize Class A operations: use deterministic names, manifests, direct
  metadata reads, and create-once writes. Avoid recurring listings, recursive
  scans/globs on gcsfuse, and repeated publication; caching does not remove
  listing costs.
- Keep transient logs/files local and frequent checkpoints on the durable
  recovery tier. Upload less frequent recovery snapshots and final artifacts.
  Aggregate small objects only when
  safely resumable; do not weaken recovery or increase expected recomputation
  cost without authorization. Explain material storage/durability tradeoffs.
