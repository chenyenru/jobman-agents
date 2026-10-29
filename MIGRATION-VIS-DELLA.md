# Moving the Jobman controller to vis-della (no-egress plan)

Written 2026-10-28 on the old controller (`rebecca-us-east5-jobman-controller-2`,
GCP project `vision-mix`, zone us-east5-a, user `rebecca`, home
`/home/rebecca`). The target is vis-della: user `rc1254`, home `/home/rc1254`.

The user's decisions (2026-10-28):
- The controller moves **fully** to vis-della.
- **Only code goes over GitHub.** Nothing is downloaded from GCP in bulk.
- **All outputs stay in the bucket.**
- **Controllers on vis-della read only small status files.**

Phases 1 and 4 are safe to do any time. Phases 2 and 3 are the cut-over and
need the user's explicit go-ahead, because the old controller is still running
live supervisors.

## 0. Ground rules

- **Egress is the main constraint.** Every byte that leaves Google Cloud for
  vis-della is billed (~$0.12/GB). That covers SSH output from TPU VMs, TPU
  API responses and any `gcloud` download. Bytes going *into* GCP from
  vis-della (SSH commands, code pushed to TPUs) are free. Section 5 is the
  budget; stay inside it.
- **vis-della makes no Cloud Storage calls at all, metadata included** (user,
  2026-10-28). No `gcloud storage` (cat/cp/ls/rsync/describe), `gsutil`,
  `google-cloud-storage` client calls or `gcsfuse` on the controller. Bucket
  work runs on a TPU VM in the bucket's region, inside an SSH script the
  controller already runs, and only an exit code or a short line comes back.
  TPU API calls (`gcloud compute tpus ...`) are allowed within section 5.
  See `memory/vis-della-no-bucket-reads.md`.
- **Never download outputs, logs, generations, checkpoints, weights or
  datasets to vis-della.** They stay in their regional buckets. TPU workers
  read and write buckets directly, in-region. No `gcloud storage cp` / `rsync`
  / `scp` / `gcsfuse` from GCP to vis-della, and no `tpu-vm scp` *from* a TPU.
- **Only one controller may run supervisors at a time.** Two controllers
  would double-launch onto the same TPUs and fight over Jobman claims. Don't
  enable any supervisor, recovery service or timer on vis-della until the
  user confirms the old controller's units are stopped (Phase 2).
- **Never read, print or copy credential files** (gcloud credentials, ADC
  JSON, SSH private keys, `.netrc`, W&B/HF tokens, `*.env`). The user enters
  secrets themselves. Diagnose auth problems from error messages.
- **Never publish anything to Hugging Face.** Never stop or delete Jobman TPU
  capacity holds. Don't delete the old VM. Those are the user's decisions.
- **Read the standing rules first:** `AGENTS.md` and `memory/MEMORY.md` in
  this repo.

## Phase 1: prepare vis-della (safe now, no egress)

### 1.1 Check the host can run a controller

```bash
loginctl show-user "$USER" -p Linger      # need Linger=yes for systemd --user services to survive logout
systemctl --user status --no-pager | head  # does a user systemd instance exist?
checkquota 2>/dev/null || df -h "$HOME"    # needs ~5 GB (code + venvs); no data lives here
```

If `Linger=no`, or there's no user systemd, stop and tell the user. Princeton
vis/login nodes may not allow long-running background services. The user
must confirm with Princeton Research Computing, or pick another host, before
Phase 3. Don't work around it with `nohup` loops.

### 1.2 GitHub access

All repos are private under the GitHub account `chenyenru`.

1. The user runs this, choosing the passphrase themselves:
   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_github -C "rc1254@vis-della jobman"
   ```
2. They add `~/.ssh/id_ed25519_github.pub` (the public half only) at GitHub →
   Settings → SSH and GPG keys on `chenyenru`.
3. Add this to `~/.ssh/config`:
   ```
   Host github.com
     IdentityFile ~/.ssh/id_ed25519_github
     IdentitiesOnly yes
   ```
4. Check with `ssh -T git@github.com`. It should greet `chenyenru`.

### 1.3 Clone jobman-agents, rewrite paths, link the agent files

```bash
git clone git@github.com:chenyenru/jobman-agents.git ~/jobman-agents
cd ~/jobman-agents && git switch -c vis-della     # keep path rewrites off main until cut-over
grep -rlI --exclude-dir=.git --exclude-dir=storage -e '/home/rebecca' -e '-home-rebecca' . \
  | xargs sed -i -e 's#/home/rebecca#/home/rc1254#g' -e 's#-home-rebecca#-home-rc1254#g'
grep -rnI --exclude-dir=.git --exclude-dir=storage '/home/rebecca' . || echo "no old paths left"
git commit -am "Rewrite home paths for vis-della (/home/rc1254)" && git push -u origin vis-della
```

- **Leave `storage/` alone.** It records the old layout on purpose.
- **Don't replace the bare word `rebecca`.** It's in TPU names (`rebecca-jobman-...`;
  the rule "count TPUs whose name contains rebecca" must keep working), the bucket
  `gs://rebecca_east5`, the old VM name and memory file names.
- **Keep `vis-della` off `main` until Phase 3.** The old controller reads
  `main` through symlinks and still needs `/home/rebecca`.

Link the files, backing up anything already there:

```bash
MEM=~/.claude/projects/-home-rc1254/memory
B=~/agent-files-backup-$(date +%Y%m%d); mkdir -p "$B" ~/.claude/skills ~/.claude/projects/-home-rc1254
for p in ~/AGENTS.md "$MEM" ~/.claude/skills/exp-status; do [ -e "$p" ] && [ ! -L "$p" ] && mv "$p" "$B/"; done
ln -sfn ~/jobman-agents/AGENTS.md ~/AGENTS.md
ln -sfn ~/jobman-agents/memory "$MEM"
ln -sfn ~/jobman-agents/skills/exp-status ~/.claude/skills/exp-status
```

Memory edits then land in `~/jobman-agents/memory`. Commit and push them.

### 1.4 Tooling (installs come from the internet, not GCP: no egress)

**uv and Python 3.12** (the old controller used uv 0.11 and CPython 3.12.13):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12
```

**Google Cloud SDK:** install it to `~/google-cloud-sdk` with the standard
tarball installer. The old controller ran 590.0.1.

**Code repos:**
```bash
mkdir -p ~/repo && cd ~/repo
git clone -b vis-della git@github.com:chenyenru/jobman.git      # the old controller's snapshot + bucket-region check moved onto the TPU
git clone --recurse-submodules git@github.com:chenyenru/sft-rl-code.git
for b in openr1-math-full-sft:sft-rl-code-openr1-math-sft gemma4-posttraining98k-sft:sft-rl-code-gemma4-pt98k \
         gemma4-posttraining98k-sft-eval:sft-rl-code-gemma4-pt98k-eval rlzero-behavior-sampling:sft-rl-code-rlzero-behavior-sampling \
         rlzero-beta0-gsm8k-eval:sft-rl-code-rlzero-beta0-gsm8k-eval qwen35-grpo-resident:sft-rl-code-qwen35-resident \
         qwen35-deepscaler-grpo-jax-cache-manifest:sft-rl-code-qwen35-jaxcache; do
  git -C sft-rl-code worktree add "../${b#*:}" "${b%%:*}" && git -C "${b#*:}" submodule update --init
done
```
- `sft-rl-code` main's uncommitted work is on `wip/main-deepscaler-dapo-20261027`.
- The maxtext/tunix fork commits these branches need are on `sft-rl/keep/<branch>`.

**Jobman venv:**
```bash
uv venv ~/.venvs/jobman-v4 --python 3.12
uv pip install --python ~/.venvs/jobman-v4/bin/python -e ~/repo/jobman pytest
mkdir -p ~/.local/bin && ln -sfn ~/.venvs/jobman-v4/bin/jobman ~/.local/bin/jobman
jobman --help | head -3
```

Experiment venvs are rebuilt from requirements when each run moves. Never copy
them.

### 1.5 GCP credentials (the user does this)

The old controller signed in as the VM's built-in service account through the
metadata server, which doesn't exist off GCP. The user runs:

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project vision-mix
```

Check you may run afterwards (TPU API metadata, a few KB). Don't add a
`gcloud storage` check: vis-della makes no GCS calls.
```bash
gcloud compute tpus tpu-vm list --zone=- --format='value(name.basename(),name.segment(3),state)' | grep rebecca
```

**TPU bucket permission:** Jobman's bucket-region check runs on the TPU, so the
TPU's service account needs `storage.buckets.get`. Verified 2026-10-28: Jobman
TPUs run as `289186856710-compute@developer.gserviceaccount.com` (project role
`roles/editor`, scope `devstorage.read_write`). Jobman's
`bucket_region_check_script` printed `REGION_OK` on worker 0 of a us-east5-b
v6e-32 (`gs://rebecca_east5`) and of a europe-west4-a v6e-8
(`gs://rebecca_europe_west4`).

**TPU SSH:** TPU VMs have external IPs, and the `default-allow-ssh` firewall
rule allows port 22, so `gcloud compute tpus tpu-vm ssh` works from vis-della.
The first SSH adds a public key to the shared project, so ask the user first.

**W&B:** the user runs `wandb login`. Training workers log to W&B from the
TPUs, not through the controller.

## Phase 2: cut-over on the old controller (old-controller session, with the user's go-ahead)

You don't do this part. The user asks the session on the old controller.
It's listed so you know what will arrive.

1. **Stop and disable** the live units (a stopped-but-enabled unit returns on
   reboot). Active on 2026-10-28:
   - **Services:** `jobman-board`, `jobman-all-ongoing-recovery`,
     `gemma-grpo-fp32-budget-rerun`, `qwen35-gsm8k-sft-euw4-supervisor`,
     `qwen38-27b-vero-sft-traces`
   - **Timers:** `jobman-board-activity`, `jobman-board-reconcile`,
     `jobman-four-experiments-observe`, `eval-availability-verify`,
     `gemma-cot6144-availability`, `cloud-log-cleanup`, `safe-cache-cleanup`

   Training already running on TPUs continues. Only automatic recovery pauses,
   so keep the gap short.
2. **Outputs to the bucket (in-region, free).** Tar the non-code contents of
   the ~40 active folders (generations, status snapshots, results, logs;
   ~14 GB) to `gs://rebecca_east5/controller-outputs-<date>/`, one
   `<folder>.tar.zst` each, with a `MANIFEST.jsonl` (sha256). Do this the same
   way as the 2026-10-27 archive. Never download these on vis-della.
3. **Code to a new private repo `chenyenru/jobman-controller`** (~100 MB, ~1¢ of egress):
   - `controller/`: central recovery, capacity handoff, status/digest code and
     configs. Not in git anywhere else.
   - `experiments/<folder>/` for each active folder: code and config only
     (`*.py *.sh *.yaml *.yml *.toml *.md`, small `*.json` configs ≤256 KB),
     excluding `venv/ .venv/ tmp/ logs/ results/ generations/ outputs/
     __pycache__/`.
   - `systemd/`: the unit files from `~/.config/systemd/user/`.
   - `bin/`: `exp-status`, `safe-local-log-cleanup.py`.
   - `jobman-test-fixtures/board_capacity/`: the 3 `*.sh` files from
     `~/repo/jobman/tests/fixtures/board_capacity/` (`managed-hold.sh`,
     `regional-hold.sh`, `retry-hold.sh`). Jobman's `.gitignore` (`*.sh`) keeps
     them out of git, and 24 Jobman tests fail without them (vis-della, 2026-10-28).
   - Secret-looking filenames are left out, and the push is scanned for tokens first.
   - **Exception, `qwen38-27b-vero-sft-traces-20261024` (added 2026-10-29):** its
     supervisor sha256-checks `code/selection.jsonl` (10 MB), `code/extend.json`
     (8.4 MB), `code/resample.json` (2.0 MB) and `code/topup.json` (347 KB) against
     `code/manifest.json` at startup, so the size rule above would stop it from
     starting. Push those four byte-for-byte, along with `code/vero_reward/` and `code/prompts/`.
     Its resume point `supervisor-state.json` (~3.7 MB, contains claim tokens)
     goes in `jobman-state` (step 4), not this repo. Details: memory
     `qwen38-vero-sft-distillation`.
4. **Live Jobman state to a separate private repo `chenyenru/jobman-state`.**
   After `PRAGMA wal_checkpoint(TRUNCATE)` on `jobman.db` (~11 MB), push it with
   `control-board.yaml` and the small JSON assignment and observation files
   (~15 MB total). This is the experiment record. It contains Jobman claim
   tokens, so never print them. Old backups in that folder stay on the old VM.

## Phase 3: cut-over on vis-della (after Phase 2 is confirmed)

1. **Clone (no egress):**
   ```bash
   git clone git@github.com:chenyenru/jobman-controller.git ~/jobman-controller
   git clone git@github.com:chenyenru/jobman-state.git ~/jobman-state
   ```
2. **Lay it out where the code expects it**, then rewrite paths:
   - `~/controller` → `~/jobman-controller/controller` (symlink)
   - each `~/<folder>` → `~/jobman-controller/experiments/<folder>`
   - `~/.local/state/jobman` → a copy of `~/jobman-state` (a copy, so live
     writes don't dirty the repo)
   - unit files copied into `~/.config/systemd/user/`
   - `bin/*` linked into `~/.local/bin/`

   ```bash
   grep -rlI '/home/rebecca' ~/jobman-controller ~/.local/state/jobman ~/.config/systemd/user \
     | xargs sed -i 's#/home/rebecca#/home/rc1254#g'
   sqlite3 ~/.local/state/jobman/jobman.db .dump | grep -c /home/rebecca
   ```
   `sed` must not touch `jobman.db`. If the count is nonzero, back up the file,
   then `UPDATE … SET col = replace(col,'/home/rebecca','/home/rc1254')` for
   each affected table and column. Commit the path rewrite in
   `jobman-controller` on a `vis-della` branch.
3. **Egress audit before enabling anything.** Search the code that will run:
   ```bash
   grep -rnE '\b(rsync|scp)\b|tpu-vm scp|gcloud storage|gsutil|gcsfuse|storage\.Client|google\.cloud(\.| import )storage|gcsfs|tf\.io\.gfile|tail -n ?[0-9]{3,}|cat .*\.(log|jsonl)' \
     ~/jobman-controller ~/repo/jobman/jobman --include='*.py' --include='*.sh' | grep -v test_
   ```
   Two kinds of hit must change before their unit is enabled:
   - **Any GCS call that runs on the controller**, metadata included. Move it
     into an SSH script on a TPU in the bucket's region and read back only the
     exit code or a short line.
   - **Anything that moves data from GCP to vis-della.** Have the TPU write a
     small status JSON and read only that, with a hard size cap (section 5).

   A hit inside a script that runs *on* a TPU (staged and run over SSH) is
   fine. So are copies vis-della → TPU and TPU ↔ bucket. Record each change in
   the experiment record.

   Known so far (old controller's full scan, 2026-10-28). Controller-side GCS
   calls that must change:
   - **Jobman queue start/prepare:** done on Jobman branch `vis-della` (commit
     2ac5009). The bucket-region check moved onto the TPU prepare script as
     `bucket_region_check_script`.
   - **`jobman-all-ongoing-recovery` will crash on startup.**
     `queue-recovery-20260914/recover_all_ongoing.py:120–125` calls
     `CloudRuntime(cfg).validate_bucket_region()`, which 2ac5009 removed, so it
     raises `AttributeError`. Delete that startup check: the TPU-side check
     enforces the same rule at launch. (`recover_v6e32.py:42` makes the same
     call but never runs for this unit. About 15 one-off scripts in that folder
     also call it; none is run by a unit.) Nothing else in this unit reads GCS.
   - **`qwen35-gsm8k-sft-euw4-supervisor`:** GCS calls and output download
     fixed on sft-rl-code branch `qwen35-gsm8k-sft-vis-della` (commits 717273e
     and 415aecb, built on `b7322f1`), checked out at
     `~/repo/sft-rl-code-qwen35-gsm8k`.
     - Every GCS call now runs on a TPU (`tpu_shell`). In `cmd_collect`, each
       host checks the bucket region and uploads its own files to
       `run-outputs/<run_id>/worker-NN/`, and worker 0 counts the
       token-distribution files. One short line per host comes back.
     - The live supervisor (old controller, PID 2878994) runs `b7322f1`
       exactly: `code_sha` `e1a7fc2814a2c6b6`, and the deleted worktree's
       index matches `b7322f1` (old controller check, 2026-10-29). It has two
       bugs, both fixed on the vis-della branch:
       - `rl.HOSTS_BY_ACCELERATOR` has no `v6e-16`, so once its v6e-16 is READY
         and idle, `cmd_select` raises `KeyError: 'v6e-16'` every tick and never
         launches. (The 10-17 run got to step 7 because its process started
         before `47167e7` switched `per_worker` to that table.)
       - The completion checksum appends `_CHECKPOINT_METADATA` to a URI that
         already ends in it. It raises after `cmd_collect`, so
         `completion_ready` is never saved and every tick re-collects.
     - For the live run on the old controller, branch
       `qwen35-gsm8k-sft-euw4-hotfix` (commit b172aab, `code_sha`
       `0c15f4ce0064d2dd`) is `b7322f1` plus only those two fixes, with tests.
       Deploying it means restarting the unit on the old VM: the old
       controller's job, with the user's go-ahead.
     - Egress left in this supervisor (SSH, not GCS): `cmd_sync_wandb` tars
       every host's offline W&B folder down to the controller every 10
       minutes, and `collect_failure` pulls ~350 KB of log tails per host per
       failure. Both break the 64 KB rule in section 5. Fixing the W&B sync
       means syncing from the TPU, which needs W&B credentials there: that's
       the user's call.
     - `cmd_stage` copies `RECIPE['train_jsonl']` from the controller to the
       TPUs (ingress, free), so that file has to exist on vis-della.
   - **`qwen38-27b-vero-sft-traces`:** `supervisor.py:763` (`collect`) and
     `:1145` (`retry_uploads`) still download for jobs dispatched before the
     2026-10-28 restart (code `8bbc3046`). Delete that legacy branch so a
     summary with no upload location is an error, not a download.
   - **Jobman `jobman board recommend`:** fixed on Jobman's `vis-della` branch
     (commit 59f48b8). The live bucket probe is gone; the recommender no longer
     checks bucket locality, and TPU prepare stays the hard gate. The board
     command allowlist no longer permits any `gcloud storage` command.
   - **`controller/four-experiments-20260905/rlvr_validation_controller.py:265`**
     `exact_bucket_location()`: a controller-side `buckets describe`, reached
     only from that script's own `run()`. No live unit runs it; move it onto a
     TPU before anyone does.

   No GCS calls (scanned): `controller/status/` (incl. `exp-status`),
   `controller/capacity-handoff/`, `gemma-grpo-fp32-budget-rerun`, and the
   timers `jobman-four-experiments-observe`, `eval-availability-verify`,
   `gemma-cot6144-availability`, `cloud-log-cleanup`, `safe-cache-cleanup`,
   `jobman-board-reconcile`. GCS use that runs on TPUs, which is fine: the qwen35
   `worker/token_stats.py`, `rlvr_recovery.py:296–310`, the fp32 rerun's
   `controller.py:287`, the Vero `runner.py` and its compile-cache commands, and
   Jobman's prepare script.
4. **Merge `vis-della` into `main`** in jobman-agents and push.
5. **Enable units one at a time,** only those in the Phase 2 list, starting with
   `jobman-board` and `jobman-all-ongoing-recovery`. Skip `cloud-log-cleanup`
   (it cleans the old VM's GCP logs). Leave the other ~100 unit files (finished
   or cancelled runs) disabled.
6. **Confirm the new code is running** (per AGENTS.md): after starting each
   controller, check its status file reports the new `controller.code_sha`.
   Run each supervisor's `test_preflight.py` where one exists.

## Phase 4: check it worked

- `exp-status` runs and shows fresh evidence ages, with no unexpected `!!` warnings.
- `jobman board` serves on 127.0.0.1:8787.
- Each enabled supervisor's heartbeat advances. For running experiments the
  **measured optimizer step or completed-example count increases**. A live
  process alone is not progress.
- Every enabled unit is still `active` after logging out and back in.
- `gcloud compute tpus tpu-vm list` shows the same `rebecca` TPUs the old board
  had, with no duplicate placements.
- The egress meter (section 5) stays under budget for 24 h, and the user's GCP
  billing agrees.
- Keep the old VM (units disabled) until vis-della has run cleanly for
  1–2 days. Deleting it is the user's decision.

## 5. Egress budget

| Item | Budget | Notes |
|---|---|---|
| One-time code push from the old VM to GitHub | ≤ 150 MB (~$0.02) | Phase 2 steps 3–4. Clones on vis-della come from GitHub: no GCP egress. |
| One-time bulk downloads to vis-della | **0** | Outputs go to the bucket instead. |
| Ongoing controller reads (SSH output + TPU API responses) | **target ≤ 300 MB/day (~$0.04), hard cap 1 GB/day (~$0.12)** | No GCS calls from vis-della at all, so GCS adds nothing here. |

**Rules that keep it there:**
- Each status read is over SSH and capped at 64 KB:
  `ssh ... 'head -c 65536 status.json'`. Status that lives in a bucket is read
  by the TPU, which passes back only the capped result.
- Log peeks are `tail -n 50` or fewer, piped through `head -c 65536`, and
  only when diagnosing.
- No polling faster than every 5 minutes per worker.
- Example: 10 workers × 64 KB × every 5 min ≈ 185 MB/day.

**Meter:** route every GCP→vis-della read (SSH output, TPU API calls) through
one helper that appends `timestamp, source, bytes` to
`~/controller/state/egress-<YYYYMMDD>.tsv`.
- **At 1 GB in a UTC day:** the helper refuses new reads, recovery falls back
  to TPU API metadata calls (TPU list/describe), and you notify the user.
- **Over 300 MB/day for two days running:** tell the user which source is
  using it.

Comparison: the old VM received ~14 GB/day. That pattern from vis-della would
be ~$1.65/day, which is why the caps and the audit in Phase 3 step 3 matter.
The user's overall GCP spend limit is under $10/day, target under $5.

## What must not move

| Item | Why |
|---|---|
| Outputs, logs, generations, checkpoints, weights, datasets | Stay in regional buckets; vis-della never downloads them. |
| gcloud creds, ADC, SSH private keys, `.netrc`, W&B/HF tokens, `*.env` | Credentials. Create fresh on vis-della; the user enters them. |
| 7 files in `storage/controller-archive-20261027/EXCLUDED-FILES.txt` | Possible secrets. They exist only on the old VM. |
| 72 archived folders | Stay in `gs://rebecca_east5/controller-archive-20261027/`. Restore only inside us-east5. |
| `~/.venvs`, `~/.cache`, `jax_cache`, `repo/_upstream`, Jobman state backups | Rebuild or re-clone; old backups stay on the old VM. |

## Known gaps

- `AGENTS.md` cites `~/.codex/skills/jobman-run-status/scripts/board_status.py`
  and a supervisor unit list (`jobman-central-recovery.service` and others)
  that don't exist or aren't active even on the old controller. Use
  `exp-status` and `jobman board`, and update AGENTS.md once the vis-della unit
  set is final.
- vis-della (della-vis2) has `Linger=yes`: the user enabled it on 2026-10-28.
  Whether Princeton allows a long-running controller there is unconfirmed;
  ask Taiming Lu or cses@princeton.edu.
- The egress meter helper doesn't exist yet. Build it in Phase 3 step 3,
  before enabling units.
- Phase 2 hasn't happened. `jobman-controller` and `jobman-state` don't exist
  yet. They're created by the old-controller session when the user starts the
  cut-over.
