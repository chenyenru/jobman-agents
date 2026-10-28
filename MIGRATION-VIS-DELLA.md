# Moving the Jobman controller to vis-della

Written 2026-10-28 by the session on the old controller
(`rebecca-us-east5-jobman-controller-2`, GCP project `vision-mix`, zone
us-east5-a, user `rebecca`, home `/home/rebecca`). The target is vis-della,
user `rc1254`, home `/home/rc1254`. Follow it in order. Phases 1 and 3 are
safe to do any time. Phase 2 is the cut-over and needs the user's explicit
go-ahead, because the old controller is still running live supervisors.

## 0. Ground rules (read first)

- **Only one controller may run supervisors at a time.** Two controllers
  would double-launch onto the same TPUs and fight over Jobman claims. Do not
  enable any supervisor, recovery service or timer on vis-della until the
  user confirms the old controller's units are stopped (Phase 2).
- **Never read, print or copy credential files** (gcloud credentials, ADC
  JSON, SSH private keys, `.netrc`, W&B/HF tokens, `*.env`). The user types
  secrets in themselves. Diagnose auth problems from error messages.
- **Never copy checkpoints, model weights or datasets to vis-della.** They
  stay in their regional GCS buckets and TPUs read them directly. Anything
  vis-della downloads from GCP is billed internet egress (~$0.12/GB).
  rebecca's GCP spend must stay under $10/day (target under $5).
- **Never publish anything to Hugging Face.**
- **Never stop or delete Jobman TPU capacity holds**, and don't delete the
  old VM. Both are the user's decisions.
- `AGENTS.md` and `memory/` (in this repo) are the standing rules. Read
  `AGENTS.md` and `memory/MEMORY.md` before acting.

## Phase 1: prepare vis-della (safe now)

### 1.1 Check the host can run a controller

```bash
loginctl show-user "$USER" -p Linger      # need Linger=yes for systemd --user services to survive logout
systemctl --user status --no-pager | head  # does a user systemd instance exist?
checkquota 2>/dev/null || df -h "$HOME"    # home quota; controller needs ~20 GB
```

If `Linger=no` or there is no user systemd, stop and tell the user.
Princeton's vis/login nodes may not allow long-running background services.
The user needs to confirm with Princeton Research Computing (or pick another
host) before Phase 2. Don't work around it with `nohup` loops.

### 1.2 GitHub access

All code repos are private under the GitHub account `chenyenru`.

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_github -C "rc1254@vis-della jobman"   # let the user run this and choose the passphrase
cat ~/.ssh/id_ed25519_github.pub   # public half only: give this to the user
```

The user adds that public key at GitHub → Settings → SSH and GPG keys on the
`chenyenru` account. Then add to `~/.ssh/config`:

```
Host github.com
  IdentityFile ~/.ssh/id_ed25519_github
  IdentitiesOnly yes
```

Check with `ssh -T git@github.com` (it should greet `chenyenru`).

### 1.3 Clone this repo and link the agent files

```bash
git clone git@github.com:chenyenru/jobman-agents.git ~/jobman-agents
cd ~/jobman-agents && git switch -c vis-della     # path rewrites live here until cut-over
```

Rewrite home paths, **only outside `storage/`**. The storage map records the
old controller's layout on purpose.

```bash
cd ~/jobman-agents
grep -rlI --exclude-dir=.git --exclude-dir=storage -e '/home/rebecca' -e '-home-rebecca' . \
  | xargs sed -i -e 's#/home/rebecca#/home/rc1254#g' -e 's#-home-rebecca#-home-rc1254#g'
grep -rnI --exclude-dir=.git --exclude-dir=storage '/home/rebecca' . || echo "no old paths left"
git commit -am "Rewrite home paths for vis-della (/home/rc1254)"
git push -u origin vis-della
```

Do **not** replace the bare word `rebecca`. It is part of TPU names
(`rebecca-jobman-...`; the rule "count TPUs whose name contains rebecca" must
keep working), the bucket `gs://rebecca_east5`, the old VM name and memory
slugs. Keep the `vis-della` branch separate from `main` until Phase 2: the
old controller reads `main` through symlinks and still needs `/home/rebecca`.

Link (back up anything already there):

```bash
MEM=~/.claude/projects/-home-rc1254/memory
B=~/agent-files-backup-$(date +%Y%m%d); mkdir -p "$B" ~/.claude/skills ~/.claude/projects/-home-rc1254
for p in ~/AGENTS.md "$MEM" ~/.claude/skills/exp-status; do [ -e "$p" ] && [ ! -L "$p" ] && mv "$p" "$B/"; done
ln -sfn ~/jobman-agents/AGENTS.md ~/AGENTS.md
ln -sfn ~/jobman-agents/memory "$MEM"
ln -sfn ~/jobman-agents/skills/exp-status ~/.claude/skills/exp-status
```

Memory edits then land in `~/jobman-agents/memory`. Commit and push them so
every controller sees them.

### 1.4 Tooling

- **uv + Python 3.12** (the old controller used uv 0.11 and CPython 3.12.13):
  `curl -LsSf https://astral.sh/uv/install.sh | sh`, then `uv python install 3.12`.
- **Google Cloud SDK** in the user's home (no root):
  install it to `~/google-cloud-sdk` with the standard tarball installer.
  The old controller ran SDK 590.0.1.
- **Code** (clone, don't copy):

```bash
mkdir -p ~/repo && cd ~/repo
git clone -b wip/controller-snapshot-20261027 git@github.com:chenyenru/jobman.git      # exact Jobman code the old controller ran
git clone --recurse-submodules git@github.com:chenyenru/sft-rl-code.git
for b in openr1-math-full-sft:sft-rl-code-openr1-math-sft gemma4-posttraining98k-sft:sft-rl-code-gemma4-pt98k \
         gemma4-posttraining98k-sft-eval:sft-rl-code-gemma4-pt98k-eval rlzero-behavior-sampling:sft-rl-code-rlzero-behavior-sampling \
         rlzero-beta0-gsm8k-eval:sft-rl-code-rlzero-beta0-gsm8k-eval qwen35-grpo-resident:sft-rl-code-qwen35-resident \
         qwen35-deepscaler-grpo-jax-cache-manifest:sft-rl-code-qwen35-jaxcache; do
  git -C sft-rl-code worktree add "../${b#*:}" "${b%%:*}" && git -C "${b#*:}" submodule update --init
done
git clone git@github.com:chenyenru/qwen3vl-tpu.git     # only if Qwen3-VL work resumes
```

  `sft-rl-code` main's uncommitted work is on branch
  `wip/main-deepscaler-dapo-20261027`. The maxtext/tunix fork commits the
  worktree branches need are on `sft-rl/keep/<branch>`, so
  `submodule update` should find them.
- **Jobman venv**:

```bash
uv venv ~/.venvs/jobman-v4 --python 3.12
uv pip install --python ~/.venvs/jobman-v4/bin/python -e ~/repo/jobman pytest
mkdir -p ~/.local/bin && ln -sfn ~/.venvs/jobman-v4/bin/jobman ~/.local/bin/jobman
jobman --help | head -3
```

  Experiment venvs (for example the one `qwen38-27b-vero-sft-traces` uses at
  `gemma4-posttraining98k-sft-20261020/eval/venv`) can't be copied. Rebuild
  each one from its folder's requirements when that run is moved.

### 1.5 GCP credentials (the user does this)

The old controller authenticated as the VM's built-in compute service account
through the metadata server. That doesn't exist off GCP. The user runs:

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project vision-mix
```

Read-only checks the agent may run afterwards:

```bash
gcloud compute tpus tpu-vm list --zone europe-west4-a --format='value(name,state)' | grep rebecca
gcloud storage cat gs://rebecca_east5/controller-archive-20261027/README.md | head -5
```

TPU SSH: TPU VMs have external IPs and the `default-allow-ssh` firewall rule
allows port 22 from anywhere, so `gcloud compute tpus tpu-vm ssh` works from
vis-della. The first SSH creates `~/.ssh/google_compute_engine` and adds its
public key to the project (OS Login or project metadata). That changes the
shared project, so ask the user before the first one.

W&B: the user runs `wandb login` themselves. HF: only for downloads, user-set
token, never uploads.

## Phase 2: cut-over (only with the user's explicit go-ahead)

### 2.1 On the old controller (done by the old-controller session, not by you)

1. Stop **and disable** the live units. Stopped-but-enabled units come back
   on reboot. The units active on 2026-10-28:
   - services: `jobman-board`, `jobman-all-ongoing-recovery`,
     `gemma-grpo-fp32-budget-rerun`, `qwen35-gsm8k-sft-euw4-supervisor`,
     `qwen38-27b-vero-sft-traces`
   - timers: `jobman-board-activity`, `jobman-board-reconcile`,
     `jobman-four-experiments-observe`, `eval-availability-verify`,
     `gemma-cot6144-availability`, `cloud-log-cleanup`, `safe-cache-cleanup`

   Stopping a supervisor does not stop training already running on a TPU.
   It only pauses automatic recovery until vis-della takes over, so keep the
   gap short.
2. Upload a migration bundle to `gs://rebecca_east5/controller-migration-<date>/`
   (same region as the VM, so free), one `.tar.zst` per item plus a
   `MANIFEST.jsonl` with sha256:
   - `controller/` (~0.6 GB): central recovery, capacity handoff, status/digest code and configs. **Not in git**, so this is the only copy.
   - `~/.local/state/jobman/` (~250 MB): the Jobman board, `jobman.db`, assignments. **This is the experiment record.**
   - `~/.config/systemd/user/` (112 unit files, 96 reference home paths)
   - `~/.local/bin/exp-status` and `~/.local/bin/safe-local-log-cleanup.py`
   - the ~40 active experiment folders listed in `storage/controller-archive-20261027/STORAGE-MAP.md` §2 (~14 GB; they contain supervisor code that isn't in git). Leave out `venv/`, `tmp/` and cache subfolders.
   - Leave out any file whose name looks like a secret, as was done for the archive.

### 2.2 On vis-della

1. Download and verify (~15 GB is ~$2 of egress; do it on a day with no other big GCP spend):

```bash
D=gs://rebecca_east5/controller-migration-<date>
mkdir -p ~/migration && cd ~/migration
gcloud storage cp "$D/MANIFEST.jsonl" .
gcloud storage cp "$D/*.tar.zst" .
python3 - <<'PY'
import hashlib, json, os
bad = 0
for r in map(json.loads, open("MANIFEST.jsonl")):
    f = os.path.basename(r["object"]); h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    if h != r["sha256"]: bad += 1; print("BAD", f)
print("bad:", bad)
PY
for f in *.tar.zst; do zstd -dc "$f" | tar -xf - -C ~; done    # adjust if the bundle stores other roots
```

2. Rewrite home paths in what was extracted (back up first):

```bash
cd ~ && tar -czf ~/pre-rewrite-backup.tgz controller .local/state/jobman .config/systemd/user
grep -rlI -e '/home/rebecca' controller .local/state/jobman .config/systemd/user .local/bin/exp-status <active folders> \
  | xargs sed -i 's#/home/rebecca#/home/rc1254#g'
```

   `jobman.db` is SQLite, so `sed` must not touch it. Check
   `sqlite3 ~/.local/state/jobman/jobman.db .dump | grep -c /home/rebecca`.
   If that's nonzero, back up the file and rewrite with `UPDATE ... SET col = replace(col,'/home/rebecca','/home/rc1254')`
   per affected table/column. Script shebangs that point at
   `/home/rebecca/.venvs/...` become `/home/rc1254/.venvs/...`, so those venvs
   must exist (1.4).
3. Merge the `vis-della` branch of jobman-agents into `main` and push. The old
   controller is retired by then, so its paths no longer matter.
4. `systemctl --user daemon-reload`. Then enable units **one at a time**,
   only those in the 2.1 list, starting with `jobman-board` and
   `jobman-all-ongoing-recovery`. Skip `cloud-log-cleanup` (it cleans the old
   VM's GCP logs) unless the user wants it. The other ~100 unit files belong
   to finished or cancelled runs. Leave them disabled.
5. Per AGENTS.md: after (re)starting a controller, confirm its status file
   reports the new `controller.code_sha`. Run each supervisor's
   `test_preflight.py` where one exists.

## Phase 3: check it worked

- `exp-status` runs and shows fresh evidence ages with no `!!` warnings
  beyond known ones; `jobman board` serves on 127.0.0.1:8787.
- Each enabled supervisor's status file heartbeat advances. For running
  experiments, the **latest measured optimizer step or completed-example
  count increases**. A live process alone is not progress.
- Every enabled unit is still `active` after logging out and back in (linger).
- `gcloud compute tpus tpu-vm list` shows the same rebecca TPUs the old board
  had. No duplicate placements for any logical run.
- After 24 h, have the user check GCP billing. Egress to vis-della replaces
  free in-region traffic. The old VM received ~14 GB/day, which would be up
  to ~$1.65/day if that pattern continues. Keep total spend under $10/day.
- Keep the old VM (with units disabled) until vis-della has run cleanly for
  1–2 days. Deleting it is the user's decision.

## What must not move

| Item | Why |
|---|---|
| gcloud creds, ADC, SSH private keys, `.netrc`, W&B/HF tokens, `*.env` | Credentials. Create fresh on vis-della; the user enters them. |
| 7 files in `storage/controller-archive-20261027/EXCLUDED-FILES.txt` | Possible secrets. They exist only on the old VM. |
| Checkpoints, weights, datasets, bucket contents | Stay in their regional buckets. Egress cost and regional rules. |
| The 72 archived folders | Stay in `gs://rebecca_east5/controller-archive-20261027/`. Restore only inside us-east5. |
| `~/.venvs`, `~/.cache`, `jax_cache`, `repo/_upstream`, `.local/share/uv` | Rebuild or re-clone. Venvs aren't portable. |
| Jobman claim tokens inside the state | Move with the state, but never print them. |

## Known gaps

- `AGENTS.md` cites
  `~/.codex/skills/jobman-run-status/scripts/board_status.py` and a list of
  supervisor units (`jobman-central-recovery.service` and others) that don't
  exist or aren't active even on the old controller. Use `exp-status` and
  `jobman board`, and update AGENTS.md once the vis-della unit set is final.
- Whether vis-della allows long-running services (1.1) is unconfirmed.
- Phase 2.1's bundle hasn't been made yet. Ask the user to have the
  old-controller session make it when they're ready to cut over.
