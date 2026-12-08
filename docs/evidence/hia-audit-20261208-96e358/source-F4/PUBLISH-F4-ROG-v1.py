from pathlib import Path
from hashlib import sha1, sha256
import json, os, re, subprocess, time, traceback

src = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-native05-successor-v2/source')
out = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-publication-rog-v1')
out.mkdir(mode=0o700)
head = '017242f1b0464149237165772a1d83fb01fbe3ca'
tree = 'd363c81b38d4b4ad4eb09f8cc648956382b67df1'
old = '17cd3de53a8da933cbe3425a3e5e11c2469c747e'
old_tree = 'af2d4aac2771c2867d3b4ab1657e191ef795f538'
branch = 'refs/heads/codex/hia-native-safety-convergence-20261208-96e358'
url = 'https://github.com/TrillionniumFoundation/Hepta.git'
started = time.monotonic(); deadline = started + 180
env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_TRACE', 'GIT_TRACE_PACKET', 'GIT_TRACE_CURL', 'GIT_CURL_VERBOSE'):
    env.pop(key, None)
def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
def run(args, raw=None):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError('publication attempt bound expired')
    return subprocess.run(args, cwd=src, env=env, input=raw, capture_output=True, timeout=left)
def git(*args):
    row = run(['/usr/bin/git', '--no-replace-objects', *args])
    assert row.returncode == 0 and row.stderr == b'', (args, row.returncode, row.stderr)
    return row.stdout
def ref(label):
    row = run(['/usr/bin/git', '--no-replace-objects', 'ls-remote', '--refs', url, branch])
    (out / (label + '.stdout')).write_bytes(row.stdout)
    (out / (label + '.stderr')).write_bytes(row.stderr)
    assert row.returncode == 0, (label, row.returncode, row.stderr)
    rows = row.stdout.decode().splitlines()
    assert len(rows) == 1
    commit, actual_ref = rows[0].split('\t')
    assert actual_ref == branch and re.fullmatch('[0-9a-f]{40}', commit)
    return commit

report = {'schema': 'hepta.audit.normal-git-derived-candidate-publication.v1', 'repository': url, 'source': str(src), 'head': head, 'tree': tree, 'sole_parent': old, 'branch': branch, 'expected_old_ref': old, 'normal_existing_authentication_only': True, 'main_ref_not_targeted': True, 'product_protocols_executed': False, 'push_attempted': False, 'errors': []}
try:
    assert git('rev-parse', 'HEAD').decode().strip() == old
    assert git('write-tree').decode().strip() == old_tree
    assert git('status', '--porcelain=v1') == b''
    index_before = pin((src / '.git/index').read_bytes())
    pack = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-from-S4.thin.pack').read_bytes()
    assert pin(pack) == {'bytes':3698, 'sha256':'b81b4ed645ea758c6788dc499df1d57a30d8a5e6ef79e9d0068c3fa0bade8e58'}
    imported = run(['/usr/bin/git','--no-replace-objects','index-pack','--stdin','--fix-thin'], raw=pack)
    assert imported.returncode == 0 and imported.stderr == b'', (imported.returncode, imported.stderr)
    report['imported_thin_pack'] = pin(pack)
    report['index_pack_stdout'] = imported.stdout.decode()
    raw = git('cat-file', 'commit', head)
    assert pin(raw) == {'bytes':881,'sha256':'29232598c318ad98f93c4f93f5ca1c5655bcc36877a185b5ca03c43a211d8c8a'}
    assert sha1(b'commit ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == head
    assert [line for line in raw.split(b'\n\n', 1)[0].splitlines() if line.startswith(b'parent ')] == [('parent ' + old).encode()]
    assert raw.splitlines()[0] == ('tree ' + tree).encode()
    (out / 'COMMIT.raw').write_bytes(raw)
    inputs_raw = Path('/home/qian-qi/hia-audit-96e358051fdd-backend-F4-PUBLISH-INPUTS.json').read_bytes()
    assert pin(inputs_raw) == {'bytes': 46836, 'sha256': 'ec57ee60b58eb0a019ead7e45bac15c635b27de2fbb8ff6a7c91a2a320146cbb'}
    inputs = json.loads(inputs_raw)
    expected_pins = {
        'native_result': {'bytes':38910,'sha256':'926afb6dcf4d8fb147715c9ce6f378dc95bfe0f5724cbd4af74627bb12cfdf20'},
        'native_terminal': {'bytes':732,'sha256':'d297d5a8c27974cb1064fbfa15437e8ba2e1b390baecf77d1737f62a8eea1ad0'},
        'publication': {'bytes':2118,'sha256':'66954ee81362f6e1e76039572adc7c2db800458e1ae587957785831740d1ecd1'},
        'commit_result': {'bytes':1250,'sha256':'fe57fe18b60976f59f04c4e9cc77a854ec9e9f338319ef5bb11ff33c9ef3a5da'},
    }
    assert set(inputs) == set(expected_pins)
    for key, expected in expected_pins.items():
        assert pin(inputs[key].encode()) == expected
    gate, terminal = json.loads(inputs['native_result']), json.loads(inputs['native_terminal'])
    publication, commit = json.loads(inputs['publication']), json.loads(inputs['commit_result'])
    assert terminal['job_id'] == '1a25763eca3-e37d-1e1c2' and terminal['state'] == 'succeeded' and terminal['exit_code'] == 0
    assert all(terminal[k] is True for k in ('output_complete','output_durable','terminal_publication_confirmed'))
    assert terminal['timed_out'] is False and terminal['cancelled'] is False
    assert gate['passed'] is True and gate['head'] == old and gate['tree'] == old_tree
    assert gate['aggregate_seconds'] <= 1200 and gate['original_aggregate_budget_seconds'] == 1200
    assert gate['source_before'] == gate['source_after'] and gate['source_before']['files'] == 9324 and gate['source_before']['file_bytes'] == 600290683
    assert len(gate['phases']) == 15 and all(r['status'] == 'PASSED' and r['exit_code'] == 0 and r['timed_out'] is False for r in gate['phases'])
    owners = [r['process_ownership'] for r in gate['phases']] + [gate['terminal_process_ownership'], gate['terminal_process_ownership_before_source_seal']]
    assert all(r['complete'] is True and r['observed_echild'] is True and not r['live_children_killed'] and not r['remaining_direct_children'] and not r['errors'] for r in owners)
    assert publication['native_source_derivation_passed'] is True and publication['tree'] == tree and publication['parents'] == [old] and publication['delivery_members'] == 13
    assert commit['head'] == head and commit['tree'] == tree and commit['parents'] == [old] and commit['commit'] == pin(raw)
    report['native_source_gate'] = expected_pins['native_result']
    report['candidate_publication'] = expected_pins['publication']
    report['source_worktree_head'] = old
    report['source_worktree_tree'] = old_tree
    report['remote_before'] = ref('ref-before')
    assert report['remote_before'] == old, 'candidate ref moved; do not replace another writer'
    command = ['/usr/bin/git', '--no-replace-objects', '-c', 'core.hooksPath=/dev/null', '-c', 'credential.interactive=false', 'push', '--porcelain', '--force-with-lease=' + branch + ':' + old, url, head + ':' + branch]
    report['command'] = command
    (out / 'REQUEST.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    report['push_attempted'] = True
    result = run(command)
    report['push_exit_code'] = result.returncode
    (out / 'push.stdout').write_bytes(result.stdout)
    (out / 'push.stderr').write_bytes(result.stderr)
    report['push_stdout'] = pin(result.stdout); report['push_stderr'] = pin(result.stderr)
    report['remote_after'] = ref('ref-after')
    assert result.returncode == 0 and report['remote_after'] == head, 'normal Git publication did not complete successfully'
    assert git('rev-parse', 'HEAD').decode().strip() == old and git('write-tree').decode().strip() == old_tree
    assert git('status', '--porcelain=v1') == b'' and git('cat-file', 'commit', head) == raw
    assert pin((src / '.git/index').read_bytes()) == index_before
    report['source_active_index_unchanged'] = True
    report['passed'] = True
except BaseException:
    report['passed'] = False
    report['errors'].append(traceback.format_exc())
finally:
    report['elapsed_seconds'] = time.monotonic() - started
    (out / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
print(json.dumps({'passed': report['passed'], 'output': str(out), 'push_attempted': report['push_attempted'], 'result': pin((out / 'RESULT.json').read_bytes())}, sort_keys=True))
raise SystemExit(0 if report['passed'] else 1)
