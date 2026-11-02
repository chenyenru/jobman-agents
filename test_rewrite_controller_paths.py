import json
import sqlite3
import stat

import rewrite_controller_paths as tool

OLD = '/home/' + 'rebecca'
NEW = '/home/rc1254'


def test_controller_paths_move_and_tpu_dirs_stay():
  text = f"KEY='{OLD}/.ssh/key' RUN={OLD}/qwen38-27b-vero-sft-traces-20261024/results SRC={OLD}/qwen38-vero-sft/src/a BUCKET={OLD}/bucket/x"
  assert tool.replace(text, NEW) == (f"KEY='{NEW}/.ssh/key' RUN={NEW}/qwen38-27b-vero-sft-traces-20261024/results "
                                     f"SRC={OLD}/qwen38-vero-sft/src/a BUCKET={OLD}/bucket/x")


def test_similar_names_are_not_mistaken():
  assert tool.replace(f'{OLD}x {OLD}-y {OLD}/bucket-old {OLD}/qwen38-vero-sft-traces', NEW) == (
      f'{OLD}x {OLD}-y {NEW}/bucket-old {NEW}/qwen38-vero-sft-traces')


def test_queue_yaml_moves_only_controller_fields():
  text = (f'remote:\n  user: rebecca\n  ssh_key: {OLD}/.ssh/key\n  files:\n  - source: {OLD}/assets/a\n    destination: {OLD}/assets/a\n'
          f'storage:\n  mount: {OLD}/bucket\nenvironment:\n  OUT: {OLD}/out\nbootstrap:\n- script: {OLD}/boot.sh\n')
  out = tool.rewrite_queue_yaml(text, NEW)
  assert f'ssh_key: {NEW}/.ssh/key' in out and f'- source: {NEW}/assets/a' in out and f'- script: {NEW}/boot.sh' in out
  assert f'destination: {OLD}/assets/a' in out and f'mount: {OLD}/bucket' in out and f'OUT: {OLD}/out' in out


def test_db_keeps_tpu_fields_and_hash(tmp_path):
  path = tmp_path / 'jobman.db'
  db = sqlite3.connect(path)
  db.execute('CREATE TABLE queues(name TEXT, config_path TEXT, config_json TEXT, config_hash TEXT)')
  db.execute('CREATE TABLE jobs(id TEXT, snapshot_dir TEXT, task_json TEXT)')
  config = dict(remote=dict(user='rebecca', ssh_key=f'{OLD}/.ssh/key', files=[dict(source=f'{OLD}/a', destination=f'{OLD}/a')]),
                storage=dict(mount=f'{OLD}/bucket'), environment=dict(OUT=f'{OLD}/out'), bootstrap=[dict(script=f'{OLD}/boot.sh')])
  task = dict(run=dict(script=f'{OLD}/input/run.sh', environment=dict(MODEL=f'{OLD}/models/m')))
  db.execute('INSERT INTO queues VALUES (?,?,?,?)', ('q', f'{OLD}/.local/state/q.yaml', json.dumps(config), 'abc'))
  db.execute('INSERT INTO jobs VALUES (?,?,?)', ('j', f'{OLD}/.local/state/jobs/j', json.dumps(task)))
  db.commit()
  assert tool.rewrite_db(path, NEW, apply=False)['queues.config_json'] == 1
  assert OLD in db.execute('SELECT config_path FROM queues').fetchone()[0]  # dry run writes nothing
  tool.rewrite_db(path, NEW, apply=True)
  config_path, raw, digest = db.execute('SELECT config_path, config_json, config_hash FROM queues').fetchone()
  out = json.loads(raw)
  assert config_path.startswith(NEW) and digest == 'abc'
  assert out['remote']['ssh_key'] == f'{NEW}/.ssh/key' and out['remote']['files'] == [dict(source=f'{NEW}/a', destination=f'{OLD}/a')]
  assert out['storage']['mount'] == f'{OLD}/bucket' and out['environment']['OUT'] == f'{OLD}/out' and out['bootstrap'][0]['script'] == f'{NEW}/boot.sh'
  snapshot, task_raw = db.execute('SELECT snapshot_dir, task_json FROM jobs').fetchone()
  run = json.loads(task_raw)['run']
  assert snapshot.startswith(NEW) and run['script'] == f'{NEW}/input/run.sh' and run['environment']['MODEL'] == f'{OLD}/models/m'


def test_tree_skips_staged_files_records_and_keeps_modes(tmp_path):
  code = tmp_path / 'experiments/qwen38-27b-vero-sft-traces-20261024/code'
  code.mkdir(parents=True)
  (code / 'host_setup.sh').write_text(f'uv={OLD}/.local/bin/uv\n')
  (code / 'manifest.json').write_text(f'"{OLD}/x"\n')
  (code / 'supervisor.py').write_text(f"KEY='{OLD}/.ssh/key'\n")
  (code / 'selection.jsonl').write_text(f'{OLD}/y\n')
  snapshot = tmp_path / 'queue.yaml'
  snapshot.write_text(f'remote:\n  ssh_key: {OLD}/.ssh/key\nstorage:\n  mount: {OLD}/bucket\n')
  snapshot.chmod(0o400)
  changed, skipped, remaining = tool.rewrite_tree([tmp_path], NEW, apply=True)
  assert sorted(changed) == sorted([str(code / 'supervisor.py'), str(snapshot)])
  assert sorted(skipped) == sorted([str(code / 'host_setup.sh'), str(code / 'manifest.json')])
  assert (code / 'host_setup.sh').read_text() == f'uv={OLD}/.local/bin/uv\n' and (code / 'selection.jsonl').read_text() == f'{OLD}/y\n'
  assert (code / 'supervisor.py').read_text() == f"KEY='{NEW}/.ssh/key'\n"
  assert stat.S_IMODE(snapshot.stat().st_mode) == 0o400 and f'mount: {OLD}/bucket' in snapshot.read_text()
  assert remaining == {str(snapshot): 1}


def test_jobman_scripts_that_run_on_tpus_are_skipped(tmp_path):
  boot = tmp_path / 'queues/q/snapshots/abc/bootstrap/000.sh'
  run = tmp_path / 'jobs/j/input/run.sh'
  overlay = tmp_path / 'budget-rerun-fp32-v5p64-20261012/maxtext-overlay/src/maxtext/configs/c.yml'
  for f in (boot, run, overlay):
    f.parent.mkdir(parents=True)
    f.write_text(f'cd {OLD}/work\n')
  changed, skipped, _ = tool.rewrite_tree([tmp_path], NEW, apply=True)
  assert not changed and sorted(skipped) == sorted([str(boot), str(run), str(overlay)])
  assert boot.read_text() == f'cd {OLD}/work\n'


def test_refuses_to_run_as_the_tpu_home():
  try:
    tool.main(['--new-home', OLD, '/nonexistent'])
  except SystemExit as e:
    assert 'TPU home' in str(e)
  else:
    raise AssertionError('should refuse')


def test_grpo_and_vero_style_staged_files_are_skipped(tmp_path):
  run = tmp_path / 'experiments/grpo-gsm8k-20260912/rlzero-beta0-fp32-r2-20261019'
  run.mkdir(parents=True)
  for name in ('gemma_production_entry_20260919.py', 'recipe-files.json', 'plan.json', 'prepare_and_run.sh'):
    (run / name).write_text(f'"{OLD}/gemma4-26b-gsm8k-20260911/model-assets"\n')
  (run / 'controller.py').write_text(f"KEY='{OLD}/.ssh/key'\n")
  shared = run.parent / 'regional_plan.py'  # the GRPO folder itself is controller code
  shared.write_text(f"sys.path.insert(0,'{OLD}/controller')\n")
  code = tmp_path / 'experiments/gemma4-e4b-base-aime26-20261026/code'
  code.mkdir(parents=True)
  (code / 'host_setup.sh').write_text(f'uv={OLD}/.local/bin/uv\n')
  plain = tmp_path / 'other/code'
  plain.mkdir(parents=True)
  (plain / 'manifest.json').write_text(f'"{OLD}/x"\n')  # no host_setup.sh: not a Vero-style bundle
  changed, skipped, _ = tool.rewrite_tree([tmp_path], NEW, apply=True)
  assert sorted(changed) == sorted([str(run / 'controller.py'), str(shared), str(plain / 'manifest.json')])
  assert len(skipped) == 5 and (run / 'recipe-files.json').read_text() == f'"{OLD}/gemma4-26b-gsm8k-20260911/model-assets"\n'
