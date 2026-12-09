"""Publish the already frozen raw F6 object through the existing local Git transport.

This is a publication recovery, not a product execution or qualification.
The remote lease, raw commit, failed first attempt, and local working source
are bound explicitly. Existing authentication and Git hooks remain in force.
"""
from pathlib import Path
import hashlib
import json
import os
import signal
import stat
import subprocess
import time
import traceback

ROOT = Path('/home/agent/hia-F6-normal-Git-publication-96e358')
REPO = Path('/home/agent/hia-release-coordinator-dev-96e358/repository')
OUT = ROOT / 'local-recovery-v1'
OLD = '4eb0ef02608b1c0bb5fb8069da6ed39d317eb8d2'
NEW = '63556a782010db777c3eca52e8484701366f7348'
TREE = 'ea319e286ff3cd5c87820136606ae92d5346ce2f'
REF = 'refs/heads/codex/hia-native-safety-convergence-20261208-96e358'
PACK = ROOT / 'candidate-from-S6.thin.pack'
RAW = Path('/home/agent/hia-S6-original-roots-materialization-v3-96e358/F6-result-v1/COMMIT.raw')
FAILURE = ROOT / 'failure-v1/RESULT.json'
EXPECTED = {
    PACK: (4454, 'cced246316d6560b49471f7fc539b2063335bbce1d7273e08daf9a75daffab4a'),
    RAW: (1287, '01b5f6417d887fafe5b476f979e7b6bc5e0fc14457452ce92640f34a79f8fff3'),
}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def read_fixed(path):
    before = path.stat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    raw = path.read_bytes()
    after = path.stat()
    assert (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    return raw

def save(name, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    with (OUT / name).open('xb') as stream:
        stream.write(data)
    return pin(data)

def working_snapshot():
    rows = {}
    for here, dirs, files in os.walk(REPO):
        dirs[:] = sorted(x for x in dirs if x != '.git')
        for name in sorted(files):
            p = Path(here) / name
            s = p.lstat()
            assert stat.S_ISREG(s.st_mode)
            rows[p.relative_to(REPO).as_posix()] = {
                **pin(read_fixed(p)), 'mode': stat.S_IMODE(s.st_mode),
                'physical': [s.st_dev, s.st_ino, s.st_nlink, s.st_mtime_ns, s.st_ctime_ns],
            }
    return rows

START = time.monotonic()
REPORT = {
    'schema': 'hepta.audit.actual-derived-F6-local-Git-publication-recovery.v1',
    'passed': False, 'published': False, 'head': NEW, 'tree': TREE,
    'sole_parent': OLD, 'candidate_ref': REF, 'expected_old': OLD,
    'native_execution': False, 'fresh_cold_qualified': False,
    'whole_worker_qualified': False, 'main_changed': False,
    'existing_normal_authentication_and_hooks': True,
    'credential_material_read_by_observer': False,
    'process_scope': 'direct subprocess and owned process group; no native-product strict-owner qualification claimed',
    'commands': [], 'errors': [], 'push_cap_seconds': 180,
}
ENV = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', PYTHONDONTWRITEBYTECODE='1')
GIT = ['git', '--no-replace-objects', '-C', str(REPO), '-c', 'maintenance.autoDetach=false', '-c', 'gc.autoDetach=false']

def git(label, args, cap=30, stdin=None):
    row = {'label': label, 'argv': [*GIT, *args], 'cap_seconds': cap, 'timed_out': False}
    REPORT['commands'].append(row)
    start = time.monotonic()
    with (OUT / (label + '.stdout')).open('xb') as stdout, (OUT / (label + '.stderr')).open('xb') as stderr:
        child = subprocess.Popen([*GIT, *args], stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                                 stdout=stdout, stderr=stderr, env=ENV, start_new_session=True)
        row['pid'] = child.pid
        try:
            child.communicate(stdin, timeout=cap)
        except subprocess.TimeoutExpired:
            row['timed_out'] = True
            os.killpg(child.pid, signal.SIGKILL)
            child.communicate(timeout=10)
        row['exit_code'] = child.returncode
    row['elapsed_seconds'] = time.monotonic() - start
    raw = read_fixed(OUT / (label + '.stdout'))
    row['stdout'] = pin(raw)
    row['stderr'] = pin(read_fixed(OUT / (label + '.stderr')))
    save(label + '.command.json', row)
    assert row['exit_code'] == 0 and not row['timed_out'], label + ' failed'
    return raw

def main():
    inputs = {}
    before = metadata = None
    OUT.mkdir(mode=0o700)
    try:
        for path, (size, digest) in EXPECTED.items():
            raw = read_fixed(path)
            assert pin(raw) == {'bytes': size, 'sha256': digest}
            inputs[path] = raw
        previous = read_fixed(FAILURE)
        inputs[FAILURE] = previous
        failed = json.loads(previous)
        assert failed['head'] == NEW and failed['tree'] == TREE and failed['expected_old'] == OLD
        assert not failed['passed'] and not failed['published'] and failed['remote_readback_exact_old']
        assert failed['source_terminal_unchanged'] and failed['source_Git_metadata_terminal_unchanged']
        assert failed['all_fixed_inputs_terminal_unchanged']
        REPORT['retained_prior_failure'] = {'path': str(FAILURE), **pin(previous)}
        raw = inputs[RAW]
        assert hashlib.sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == NEW
        header = raw.split(b'\n\n', 1)[0].splitlines()
        assert [v for v in header if v.startswith(b'tree ')] == [b'tree ' + TREE.encode()]
        assert [v for v in header if v.startswith(b'parent ')] == [b'parent ' + OLD.encode()]
        before = working_snapshot()
        REPORT['local_worktree_before'] = save('LOCAL-WORKTREE-before.json', before)
        metadata = {name: read_fixed(REPO / '.git' / name) for name in ('HEAD', 'index', 'config')}
        assert git('00-local-head', ['rev-parse', 'HEAD']) == (OLD + '\n').encode()
        git('01-import-exact-pack', ['index-pack', '--fix-thin', '--stdin'], cap=60, stdin=inputs[PACK])
        assert git('02-exact-raw-commit', ['cat-file', 'commit', NEW]) == raw
        assert git('03-exact-tree', ['rev-parse', NEW + '^{tree}']) == (TREE + '\n').encode()
        expected = (OLD + '\t' + REF + '\n').encode()
        assert git('04-expected-remote', ['ls-remote', '--refs', 'origin', REF], cap=60) == expected
        REPORT['expected_old_remote_confirmed'] = True
        REPORT['push_attempted'] = True
        try:
            git('05-push-same-raw', ['push', '--porcelain', '--force-with-lease=' + REF + ':' + OLD, 'origin', NEW + ':' + REF], cap=180)
            REPORT['push_command_succeeded'] = True
        finally:
            observed = git('06-remote-readback', ['ls-remote', '--refs', 'origin', REF], cap=60)
            REPORT['remote_readback_exact_new'] = observed == (NEW + '\t' + REF + '\n').encode()
            REPORT['remote_readback_exact_old'] = observed == expected
            REPORT['published'] = REPORT['remote_readback_exact_new']
        assert REPORT['published']
        REPORT['body_complete'] = True
    except BaseException:
        REPORT['errors'].append(traceback.format_exc())
    finally:
        try:
            if before is not None:
                after = working_snapshot()
                REPORT['local_worktree_after'] = save('LOCAL-WORKTREE-after.json', after)
                assert before == after
                REPORT['local_worktree_unchanged'] = True
            if metadata is not None:
                assert all(read_fixed(REPO / '.git' / name) == raw for name, raw in metadata.items())
                REPORT['local_HEAD_index_config_unchanged'] = True
            assert all(read_fixed(path) == raw for path, raw in inputs.items())
            REPORT['all_fixed_inputs_unchanged'] = True
        except BaseException:
            REPORT['errors'].append(traceback.format_exc())
        REPORT['elapsed_seconds'] = time.monotonic() - START
        REPORT['passed'] = bool(REPORT.get('body_complete') and REPORT['published'] and not REPORT['errors'])
        save('RESULT.json', REPORT)
        print(json.dumps({'passed': REPORT['passed'], 'published': REPORT['published'], 'elapsed_seconds': REPORT['elapsed_seconds'], 'errors': REPORT['errors']}), flush=True)
    raise SystemExit(0 if REPORT['passed'] else 1)

if __name__ == '__main__':
    main()
