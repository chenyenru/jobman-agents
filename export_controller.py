#!/usr/bin/env python3
"""Build the two cut-over repos from this controller (MIGRATION-VIS-DELLA.md, Phase 2 steps 3 and 4). Reads only; never
stops a unit. Run it again at the real cut-over: each run replaces the trees and commits only what changed.

  jobman-controller/  controller/, experiments/<folder>/ (code and small configs), systemd/, bin/, jobman-test-fixtures/
  jobman-state/       local-state-jobman/ (jobman.db snapshot, control board, small JSON, queue snapshots, live job inputs)
                      experiments/<folder>/... resume-state files that hold claim tokens

Both repos are private. jobman-state holds Jobman claim tokens: never print it. Secret-looking filenames are never copied;
a content scan blocks the commit when it finds a credential pattern. `deps-missing.tsv` lists home paths that exported
code names, that exist here, and that aren't exported (check those before Phase 3).
usage: export_controller.py [--out DIR] [--commit]
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
STATE = HOME / '.local/state/jobman'
SMALL = 256 * 1024
CODE_SUFFIXES = {'.py', '.sh', '.yaml', '.yml', '.toml', '.md', '.service', '.timer', '.cfg', '.ini'}
CODE_MAX = 1024 * 1024  # larger "code" files here are audit dumps, not code
SKIP_DIRS = {'venv', '.venv', 'tmp', 'logs', 'results', 'generations', 'outputs', '__pycache__', '.git', 'wandb', 'jax_cache', 'failures',
             'provenance', 'source-bundles', 'restart-inputs', 'node_modules', '.pytest_cache'}
SKIP_DIR_WORDS = ('backup', 'venv', 'site-packages')
BACKUP_NAME = re.compile(r'\.before|before-|\.bak$|\.orig$|~$|\.pre-')
SECRET_NAME = re.compile(r'^\.?(env|netrc|token|secrets?|credentials?|passwords?|api[-_]?key|hf[-_]token|wandb[-_](key|token)|claim[-_]token)'
                         r'(\.(txt|json|ya?ml|env))?$|\.env$|\.(pem|p12|key|pfx|jks)$|^id_(rsa|ed25519|ecdsa)|service[-_]account.*\.json$|'
                         r'^adc\.json$|application_default_credentials', re.I)
CREDENTIAL = re.compile(r'hf_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|'
                        r'-----BEGIN [A-Z ]*PRIVATE KEY-----|"private_key"\s*:|ya29\.[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|xox[bpa]-[A-Za-z0-9-]{20,}|'
                        r'WANDB_API_KEY\s*[=:]\s*[\'"]?[0-9a-f]{40}')
CLAIM = re.compile(rb'claim_token')
DATA_SUFFIXES = {'.json', '.yaml', '.yml', '.toml'}
# Files a supervisor needs that the size and suffix rules would drop (sha256-checked at startup, or staged to TPUs).
EXTRA = [
    'qwen38-27b-vero-sft-traces-20261024/code/selection.jsonl', 'qwen38-27b-vero-sft-traces-20261024/code/extend.json',
    'qwen38-27b-vero-sft-traces-20261024/code/resample.json', 'qwen38-27b-vero-sft-traces-20261024/code/resample2.json',
    'qwen38-27b-vero-sft-traces-20261024/code/topup.json', 'qwen38-27b-vero-sft-traces-20261024/code/vero_reward',
    'qwen38-27b-vero-sft-traces-20261024/code/prompts', 'grpo-gsm8k-20260912/tpu_inference-0.0.0.post2.tar.gz',
    'gsm8k-distilled-6144-20260916/gemma/data/train.jsonl',
    'gsm8k-budget-metrics-20261012/instrumentation',  # fp32 and Qwen3.5 preflights compare against it
] + [f'gemma4-26b-gsm8k-20260911/model-assets/{n}' for n in ('config.json', 'generation_config.json', 'model.safetensors.index.json',
                                                             'processor_config.json', 'tokenizer.json', 'tokenizer_config.json')]
# Resume points over the size limit; they go to jobman-state with the claim-token files.
BIG_STATE = ['qwen38-27b-vero-sft-traces-20261024/supervisor-state.json']
NOT_DEPS = ('.ssh', '.netrc', '.venvs', '.cache', '.config/gcloud', '.local/bin', 'repo', 'snap', '.claude', '.codex', 'jax_cache', 'wandb',
            'bucket', 'qwen38-vero-sft', 'qwen38-chartqa', 'qwen35-gsm8k-grpo', 'grpo-gsm8k-runtime')


def active_folders():
  """Kept folders from the 2026-10-27 storage map, plus folders named by a unit file, the status sources, the pool or central recovery."""
  text = (HOME / 'controller/STORAGE-MAP.md').read_text()
  names = set(re.findall(r'`([^`/]+)`', text.split('## 2.')[1].split('## 3.')[0]))
  pat = re.compile(re.escape(str(HOME)) + r'/([^/\s\'"]+)')
  sources = [*(HOME / '.config/systemd/user').glob('*.service'), *(HOME / '.config/systemd/user').glob('*.timer'),
             HOME / 'controller/status/sources.json', HOME / 'grpo-gsm8k-20260912/pt98k-rlvr-20261020/pool.json',
             HOME / 'controller/central-recovery-20260920/config.json']
  for f in sources:
    names |= set(pat.findall(f.read_text(errors='replace')))
  return sorted(n for n in names if (HOME / n).is_dir() and not n.startswith('.') and n not in ('repo', 'snap'))


def wanted(path, rel_parts):
  if any(p in SKIP_DIRS or any(w in p for w in SKIP_DIR_WORDS) for p in rel_parts[:-1]):
    return False
  name = path.name
  if BACKUP_NAME.search(name) or path.is_symlink():
    return False
  if path.suffix in CODE_SUFFIXES:
    return path.stat().st_size <= CODE_MAX
  return path.suffix == '.json' and path.stat().st_size <= SMALL


class Export:
  def __init__(self, out):
    self.out = out
    self.code = out / 'jobman-controller'
    self.state = out / 'jobman-state'
    self.secret_names, self.claim_files, self.credential_hits, self.copied = [], [], [], {}
    db = sqlite3.connect(f'file:{STATE / "jobman.db"}?mode=ro', uri=True)
    self.tokens = {r[0].encode() for q in ('SELECT claim_token FROM external_runs', 'SELECT current_claim_token FROM experiment_shards')
                   for r in db.execute(q) if r[0]}
    db.close()
    self.token_re = re.compile(rb'(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])')

  def reset(self, repo):
    repo.mkdir(parents=True, exist_ok=True)
    for child in repo.iterdir():
      if child.name != '.git':
        shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()

  def put(self, src, dest):
    if SECRET_NAME.search(src.name):
      self.secret_names.append(str(src))
      return
    raw = src.read_bytes()
    if CREDENTIAL.search(raw.decode('utf-8', 'replace')):
      self.credential_hits.append(str(src))
      return
    has_token = (src.suffix in DATA_SUFFIXES and CLAIM.search(raw)) or any(m in self.tokens for m in self.token_re.findall(raw))
    if dest.is_relative_to(self.code) and has_token:
      self.claim_files.append(str(src))
      dest = self.state / dest.relative_to(self.code)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    self.copied[str(src)] = dest

  def tree(self, src, dest, select=wanted):
    for folder, dirs, files in os.walk(src):
      rel = Path(folder).relative_to(src)
      dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not any(w in d for w in SKIP_DIR_WORDS)]
      for name in files:
        path = Path(folder) / name
        if select(path, (*rel.parts, name)):
          self.put(path, dest / rel / name)

  def build(self):
    self.reset(self.code)
    self.reset(self.state)
    folders = active_folders()
    for name in folders:
      self.tree(HOME / name, self.code / ('controller' if name == 'controller' else f'experiments/{name}'))
    for rel in EXTRA:
      src = HOME / rel
      dest = self.code / 'experiments' / rel
      if src.is_dir():
        self.tree(src, dest, select=lambda p, parts: not p.is_symlink() and '__pycache__' not in parts)
      elif src.exists():
        self.put(src, dest)
    for rel in BIG_STATE:
      if (HOME / rel).exists():
        self.put(HOME / rel, self.state / 'experiments' / rel)
    for unit in sorted((HOME / '.config/systemd/user').iterdir()):
      if unit.is_file() and unit.suffix in ('.service', '.timer'):
        self.put(unit, self.code / 'systemd' / unit.name)
    for name, src in (('exp-status', HOME / 'controller/status/status.py'), ('safe-local-log-cleanup.py', HOME / '.local/bin/safe-local-log-cleanup.py'),
                      ('prune-disposable-dirs.sh', HOME / '.local/bin/prune-disposable-dirs.sh')):
      self.put(src.resolve(), self.code / 'bin' / name)
    for src in sorted((HOME / 'repo/jobman/tests/fixtures/board_capacity').glob('*.sh')):
      self.put(src, self.code / 'jobman-test-fixtures/board_capacity' / src.name)
    self.jobman_state()
    (self.code / 'FOLDERS.json').write_text(json.dumps(folders, indent=1) + '\n')
    return folders

  def jobman_state(self):
    dest = self.state / 'local-state-jobman'
    dest.mkdir(parents=True, exist_ok=True)
    live = sqlite3.connect(f'file:{STATE / "jobman.db"}?mode=ro', uri=True)
    snapshot = sqlite3.connect(dest / 'jobman.db')
    live.backup(snapshot)  # consistent copy; the live database and its WAL are not touched
    snapshot.close()
    live.close()
    for f in sorted(STATE.iterdir()):
      if f.is_file() and not BACKUP_NAME.search(f.name) and (f.name == 'control-board.yaml' or (f.suffix == '.json' and f.stat().st_size <= SMALL)):
        self.put(f, dest / f.name)
    for snap in sorted(STATE.glob('queues/*/snapshots')):
      self.tree(snap, dest / snap.relative_to(STATE), select=lambda p, parts: not p.is_symlink())
    db = sqlite3.connect(f'file:{STATE / "jobman.db"}?mode=ro', uri=True)
    live_jobs = [r[0] for r in db.execute("SELECT snapshot_dir FROM jobs WHERE status NOT IN ('CANCELLED','FAILED','SUCCEEDED')")]
    db.close()
    for snap in live_jobs:
      src = Path(snap)
      if src.is_dir() and src.is_relative_to(STATE):
        self.tree(src, dest / src.relative_to(STATE), select=lambda p, parts: not p.is_symlink())

  def missing_deps(self):
    """Home paths named in exported code that exist here but weren't exported."""
    covered = {Path(s) for s in self.copied}
    pat = re.compile(re.escape(str(HOME)) + r'/[\w.+/-]+')
    rows = {}
    for src, dest in self.copied.items():
      if Path(dest).suffix not in ('.py', '.sh', '.service', '.timer', '.json', '.yaml', '.toml') or not Path(dest).is_relative_to(self.code):
        continue
      for ref in set(pat.findall(Path(src).read_text(errors='replace'))):
        p = Path(ref.rstrip('.'))
        rel = p.relative_to(HOME)
        if not rel.parts or rel.parts[0] in NOT_DEPS or str(rel).startswith(NOT_DEPS) or not p.exists():
          continue
        if p.is_file() and p not in covered and not p.is_relative_to(STATE):
          rows.setdefault(str(p), set()).add(str(Path(src).relative_to(HOME)))
    return rows


def git(repo, *args):
  return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, text=True).stdout


def commit(repo, message):
  if not (repo / '.git').exists():
    git(repo, 'init', '-q', '-b', 'main')
  git(repo, 'add', '-A')
  if not git(repo, 'status', '--porcelain'):
    return 'unchanged'
  author = ['-c', 'user.name=rebecca', '-c', 'user.email=rebecca946487@gmail.com']
  subprocess.run(['git', *author, '-C', str(repo), 'commit', '-q', '-m', message], check=True)
  return git(repo, 'log', '--oneline', '-1').strip()


def size(repo):
  return sum(f.stat().st_size for f in repo.rglob('*') if f.is_file() and '.git' not in f.parts)


def main(argv=None):
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument('--out', type=Path, default=HOME / 'migration-export')
  ap.add_argument('--commit', action='store_true')
  ap.add_argument('--message', default='Controller snapshot')
  args = ap.parse_args(argv)
  ex = Export(args.out)
  folders = ex.build()
  deps = ex.missing_deps()
  with open(args.out / 'deps-missing.tsv', 'w') as fh:
    for path, users in sorted(deps.items()):
      fh.write(f'{path}\t{os.path.getsize(path)}\t{",".join(sorted(users))[:500]}\n')
  print(f'folders {len(folders)}; files copied {len(ex.copied)}')
  print(f'jobman-controller {size(ex.code) / 1e6:.1f} MB; jobman-state {size(ex.state) / 1e6:.1f} MB')
  print(f'secret-looking filenames left out ({len(ex.secret_names)}):', *ex.secret_names[:40], sep='\n  ')
  print(f'claim-token files moved to jobman-state ({len(ex.claim_files)}):', *ex.claim_files[:40], sep='\n  ')
  print(f'credential patterns found, files left out ({len(ex.credential_hits)}):', *ex.credential_hits, sep='\n  ')
  print(f'home paths named by exported code but not exported: {len(deps)} (deps-missing.tsv)')
  free = shutil.disk_usage(args.out).free
  print(f'disk free {free / 1e9:.1f} GB')
  if args.commit:
    if free < 8.1e9:
      sys.exit('not committing: the controller would go under 8 GB free (memory controller-disk-headroom)')
    if ex.credential_hits:
      sys.exit('not committing: credential patterns found (see above)')
    print('jobman-controller:', commit(ex.code, args.message))
    print('jobman-state:', commit(ex.state, args.message))


if __name__ == '__main__':
  main()
