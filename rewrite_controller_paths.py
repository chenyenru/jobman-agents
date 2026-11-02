#!/usr/bin/env python3
"""Move controller paths to the new home; leave TPU paths alone (MIGRATION-VIS-DELLA.md, Phase 3 step 2).

TPU logins and their home stay `rebecca`, whichever account runs the controller. A blanket replace would point
TPU-side paths at a home that doesn't exist there, change files whose sha256 is checked or staged, and force a restage.

- Skipped: files staged to TPUs or hash-checked (TPU_SIDE_FILES, GRPO_STAGED, VERO_STAGED, STAGED_BY_JOBMAN), and records (*.log, *.jsonl, RECORD_SUFFIXES).
- Jobman queue configs: only controller fields change (remote.ssh_key, remote.files[].source, bootstrap[].script).
  remote.files[].destination, storage.mount and environment run on the TPU and keep their values. config_hash is untouched.
- Everything else: every occurrence changes except the TPU-only directories in TPU_ONLY_DIRS (state files mix both).

Dry run by default; --apply writes. A file's permission bits are kept. Reports what still names the old home.
usage: rewrite_controller_paths.py [--apply] [--new-home DIR] [--db jobman.db] PATH...
"""
import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

# Built from parts: Phase 1.3 rewrites this repo's literal home paths, and that must not turn this tool into a no-op.
TPU_HOME = '/home/' + 'rebecca'
TPU_ONLY_DIRS = ('bucket', 'qwen38-vero-sft', 'qwen38-chartqa', 'qwen35-gsm8k-grpo', 'grpo-gsm8k-runtime')
TPU_SIDE_FILES = {
    'qwen38-27b-vero-sft-traces-20261024/code': {'host_setup.sh', 'manifest.json', 'make_manifest.py'},
    'budget-rerun-fp32-v5p64-20261012': {'plan.json', 'prepare_and_run.sh', 'exec_plan.py', 'gemma_production_entry_20260919.py',
                                         'recipe-files.json', 'maxtext_source.py', 'maxtext-source-manifest.json'},
}
# Every file a grpo-gsm8k run's bundle() stages to its TPU, in any direct child of GRPO_DIR. Run plans pin entry_sha256, and preflights
# byte-compare recipe-files.json with the run they were cloned from (2026-11-02 rehearsal: rewriting these broke 5 entry hashes).
GRPO_DIR = 'grpo-gsm8k-20260912'
GRPO_STAGED = {'plan.json', 'recipe-files.json', 'prepare_and_run.sh', 'exec_plan.py', 'materialize.py', 'tracked_entry.py', 'layouts.py',
               'regional_restore.py', 'budget_metrics.py', 'memory_diagnostic.py', 'memory_kind_transfer.py', 'gemma_production_entry_20260919.py',
               'gemma_bounded_init.py', 'gemma_direct_sync_guard.py', 'gemma_grpo_budget.py', 'gemma_intermediate_cache.py',
               'gemma_production_kernel_contract.py', 'gemma_production_safe_transfer.py', 'gemma_rollout_audit.py', 'gemma_rollout_ownership.py',
               'gemma_serial_residency.py', 'gemma_shard_input_fix.py', 'gemma_split_train_step.py'}
# Vero-style supervisors (a code/ folder with host_setup.sh) run these on the TPU host; host_setup.sh is part of the bundle key.
VERO_STAGED = {'host_setup.sh', 'manifest.json', 'make_manifest.py'}
STAGED_BY_JOBMAN = re.compile(r'/snapshots/[^/]+/bootstrap/|/jobs/[^/]+/input/|/maxtext-overlay/')  # run on the TPU; queue digests and
# maxtext-source-manifest.json hashes cover these
RECORD_SUFFIXES = ('.log', '.jsonl', '.gz', '.tar', '.zst', '.db', '.db-wal', '.db-shm', '.sqlite')
QUEUE_CONTROLLER_KEY = re.compile(r'^\s*(?:- )?(?:ssh_key|source|script):\s')
QUEUE_SHAPE = re.compile(r'^remote:\s*$', re.M)
OLD = re.compile(re.escape(TPU_HOME) + r'(?![\w-])')
KEEP = re.compile(re.escape(TPU_HOME) + '/(?:' + '|'.join(map(re.escape, TPU_ONLY_DIRS)) + r')(?![\w.-])')


def replace(text, new_home):
  """Every occurrence of the old home except the TPU-only directories."""
  keep = {m.start() for m in KEEP.finditer(text)}
  return OLD.sub(lambda m: m.group(0) if m.start() in keep else new_home, text)


def rewrite_queue_yaml(text, new_home):
  return ''.join(replace(line, new_home) if QUEUE_CONTROLLER_KEY.match(line) else line for line in text.splitlines(keepends=True))


def is_queue_config(path, text):
  return path.name == 'queue.yaml' or (path.suffix in ('.yaml', '.yml') and bool(QUEUE_SHAPE.search(text)))


def is_tpu_side(path):
  if STAGED_BY_JOBMAN.search(str(path)):
    return True
  if path.name in GRPO_STAGED and path.parent.parent.name == GRPO_DIR:
    return True
  if path.name in VERO_STAGED and path.parent.name == 'code' and (path.parent / 'host_setup.sh').exists():
    return True
  return any(path.name in names and str(path.parent).endswith(folder) for folder, names in TPU_SIDE_FILES.items())


def rewrite_file_text(path, text, new_home):
  return rewrite_queue_yaml(text, new_home) if is_queue_config(path, text) else replace(text, new_home)


def rewrite_queue_json(raw, new_home):
  """queues.config_json: same fields as the queue YAML, and the compact form Jobman stores."""
  config = json.loads(raw)
  remote = config.get('remote') or {}
  if remote.get('ssh_key'):
    remote['ssh_key'] = replace(remote['ssh_key'], new_home)
  for item in remote.get('files') or []:
    if item.get('source'):
      item['source'] = replace(item['source'], new_home)
  for step in config.get('bootstrap') or []:
    if step.get('script'):
      step['script'] = replace(step['script'], new_home)
  return json.dumps(config, separators=(',', ':'), ensure_ascii=False)


def rewrite_task_json(raw, new_home):
  """jobs.task_json: `run` holds the snapshot's script (controller) and the job's TPU environment; only the script moves."""
  task = json.loads(raw)
  run = task.get('run')
  if isinstance(run, dict) and run.get('script'):
    run['script'] = replace(run['script'], new_home)
  return json.dumps(task, ensure_ascii=False)


def rewrite_db(path, new_home, apply):
  db = sqlite3.connect(path)
  changed = {}
  fields = {('queues', 'config_json'): rewrite_queue_json, ('jobs', 'task_json'): rewrite_task_json}
  for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
    for column in [c[1] for c in db.execute(f'PRAGMA table_info("{table}")')]:
      fn = fields.get((table, column), replace)
      rows = db.execute(f'SELECT rowid, "{column}" FROM "{table}" WHERE "{column}" LIKE ?', (f'%{TPU_HOME}%',)).fetchall()
      for rowid, value in rows:
        new = fn(value, new_home)
        if new != value:
          changed[f'{table}.{column}'] = changed.get(f'{table}.{column}', 0) + 1
          if apply:
            db.execute(f'UPDATE "{table}" SET "{column}" = ? WHERE rowid = ?', (new, rowid))
  if apply:
    db.commit()
  db.close()
  return changed


def walk(root):
  root = Path(root)
  if root.is_file():
    yield root
    return
  for folder, dirs, files in os.walk(root):
    dirs[:] = [d for d in dirs if d != '.git' and d != '__pycache__']
    for name in files:
      yield Path(folder) / name


def rewrite_tree(roots, new_home, apply):
  changed, skipped, remaining = [], [], {}
  for root in roots:
    for path in walk(root):
      if path.is_symlink() or path.suffix in RECORD_SUFFIXES:
        continue
      raw = path.read_bytes()
      if TPU_HOME.encode() not in raw or b'\0' in raw:
        continue
      if is_tpu_side(path):
        skipped.append(str(path))
        continue
      try:
        text = raw.decode()
      except UnicodeDecodeError:
        skipped.append(str(path))
        continue
      new = rewrite_file_text(path, text, new_home)
      if new != text:
        changed.append(str(path))
        if apply:
          mode = path.stat().st_mode
          os.chmod(path, mode | 0o200)
          path.write_text(new)
          os.chmod(path, mode)
      left = len(OLD.findall(new))
      if left:
        remaining[str(path)] = left
  return changed, skipped, remaining


def main(argv=None):
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  ap.add_argument('paths', nargs='+')
  ap.add_argument('--new-home', default=str(Path.home()))
  ap.add_argument('--db')
  ap.add_argument('--apply', action='store_true')
  args = ap.parse_args(argv)
  if args.new_home == TPU_HOME:
    sys.exit(f'--new-home is the TPU home {TPU_HOME}: nothing to do on this account')
  changed, skipped, remaining = rewrite_tree(args.paths, args.new_home, args.apply)
  verb = 'rewrote' if args.apply else 'would rewrite'
  print(f'{verb} {len(changed)} files')
  print(f'TPU-side or unreadable, left as is ({len(skipped)}):')
  for path in skipped:
    print(' ', path)
  print(f'files still naming {TPU_HOME} after rewrite ({len(remaining)}), expected to be TPU-side values:')
  for path, count in sorted(remaining.items()):
    print(f'  {count:5d} {path}')
  if args.db:
    print(f'{verb} DB rows:', json.dumps(rewrite_db(args.db, args.new_home, args.apply), sort_keys=True))


if __name__ == '__main__':
  main()
