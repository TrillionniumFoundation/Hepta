"""Validate the entire original normal-prepare artifact without native execution."""
from pathlib import Path, PurePosixPath
from hashlib import sha256, sha1
import base64
import gzip
import json
import os
import stat
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path('/tmp/hia-current-integration-38b4/source')
HEAD = 'df7efdb10f957ae8ecd411ad0f353abf8e6919ea'
TREE = '76f94c3ed8b6b706c780cd29398f90732cc1992d'
PREPARED_TREE = '4631ffb3b1c0f1459361e0c22c1bf33d5c4dc94b'
LABELS = ['release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
          'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
          'source_release_cold_admit-check', 'cold_report_admit-check', 'release-stage-recipes-check',
          'source-qualification-phases-check', 'release-contract-check']
started = time.monotonic()

def obj(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()

def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'git_blob': obj('blob', raw)}

def check(raw, expected):
    actual = pin(raw)
    assert all(actual[k] == expected[k] for k in ('bytes', 'sha256'))
    assert 'git_blob' not in expected or actual['git_blob'] == expected['git_blob']

def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def git(*args, data=None, env=None):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(REPO), *args], input=data, env=env)

archive_raw = (ROOT / 'original-normal-prepare.zip').read_bytes()
check(archive_raw, {'bytes': 5955340, 'sha256': '56e1c752dc13527553c60886380cbdff9622ffde00a58d001d696a2e80759037',
                    'git_blob': 'c84339bde03619098606fa6ef19641513640d810'})
members, manifest = {}, []
with zipfile.ZipFile(ROOT / 'original-normal-prepare.zip') as archive:
    infos = archive.infolist()
    assert len(infos) == len({i.filename for i in infos}) == 127
    assert sum(i.file_size for i in infos) == 15013745
    for info in infos:
        path = PurePosixPath(info.filename)
        assert not path.is_absolute() and '..' not in path.parts and '\\' not in info.filename
        assert not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16)
        raw = archive.read(info)
        assert len(raw) == info.file_size
        members[info.filename] = raw
        manifest.append({'path': info.filename, **pin(raw), 'crc32': info.CRC,
                         'compressed_bytes': info.compress_size, 'zip_mode': info.external_attr >> 16})
    assert archive.testzip() is None
outer = json.loads(members['RESULT.json'])
inner = json.loads(members['preparation/report.json'])
assert outer['status'] == 'PASS' and inner['passed'] is True
assert outer['source_head'] == inner['base_commit'] == HEAD
assert outer['before_source_tree'] == TREE and outer['prepared_tree'] == PREPARED_TREE
assert outer['native_source_count'] == inner['source_count'] == 1913
assert outer['normal_preparation_calls'] == 11 and inner['phase_count'] == 60
assert outer['qualification_factory_profile'] == inner['qualification_factory_profile'] == 'current-word-factory-v1'
assert inner['ndu_construction_profile'] == 'current-composition-ndu-v1'
assert inner['source_phase_recipe_profile'] == 'current-source-length-frame-v1'
assert inner['plan_regeneration_twice_exact'] and not inner['target_or_successor_compiler_used']
for key in ('whole_cold_qualified', 'whole_native_delivery_qualified', 'prior_qualification_transferred',
            'source_control_tests_reexecuted', 'preseed_reexecuted'):
    assert outer[key] is False
assert inner['whole_cold_qualified'] is False and inner['whole_native_delivery_qualified'] is False
assert not outer['postflight_errors']
for key in ('head_index_unchanged', 'authority_unchanged', 'runner_unchanged', 'preseed_unchanged',
            'all_changes_within_original_native_prepare_outputs', 'all_captured_inputs_attempted'):
    assert outer[key] is True
assert outer['limits'] == {'original_module_seconds': 120, 'original_contract_producer_seconds': 30,
                           'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}
assert len(outer['calls']) == 1
call = outer['calls'][0]
assert call['returncode'] == 0 and not call['timed_out']
assert call['leader_reaped'] and call['process_group_absent'] and call['echild']
for channel in ('stdout', 'stderr'):
    check(members[channel], call[channel])
assert [row['label'] for row in inner['calls']] == LABELS
owners = []
for row in inner['calls']:
    name = 'preparation/' + row['label']
    owner_raw = members[name + '.owner.json']
    owner = json.loads(owner_raw)
    assert row['returncode'] == owner['returncode'] == 0 and owner['timed_out'] is False
    assert all(row['process_ownership'][k] == v for k, v in owner.items())
    assert sha256(owner_raw).hexdigest() == row['process_ownership']['receipt_sha256']
    assert sha256(members[name + '.owner.json.request.json']).hexdigest() == owner['request_sha256']
    assert owner['qualification_seconds'] == (30 if row['label'] == 'native-contract-producer' else 120)
    assert owner['cleanup_seconds'] == 3 and row['process_ownership']['preparation_completed']
    cleanup = owner['cleanup']
    assert cleanup['complete'] and cleanup['observed_echild'] and cleanup['leader_reaped']
    assert not cleanup['remaining_direct_children'] and not cleanup['errors'] and not cleanup['deadline_exceeded']
    assert owner['historical_descendant_inventory_complete'] is False
    for channel in ('stdout', 'stderr'):
        check(members[name + '.' + channel], row[channel])
    owners.append({'label': row['label'], 'owner': pin(owner_raw),
                   'qualification_seconds': owner['qualification_seconds'], 'cleanup_ns': cleanup['elapsed_ns']})

before_raw = gzip.decompress(members['SOURCE_BEFORE.json.gz'])
after_raw = gzip.decompress(members['SOURCE_AFTER.json.gz'])
check(before_raw, outer['source_before'])
check(after_raw, outer['source_after'])
before, after = json.loads(before_raw), json.loads(after_raw)
assert len(before) == len(after) == 11239
assert [x['path'] for x in before] == [x['path'] for x in after]
assert sum(x['bytes'] for x in before) == 704285344
assert sum(x['bytes'] for x in after) == 704286500
base = json.loads((ROOT.parent / 'composition-v2/TREE_ENTRIES.json').read_bytes())
assert [{'path': x['path'], 'mode': x['mode'], 'sha': x['git_blob'], 'bytes': x['bytes']} for x in before] == base
controls = json.loads((ROOT / 'CONTROL_PINS.json').read_bytes())
for name, expected in controls.items():
    check(members['inputs/current-source-controls/' + name], expected)
control_raw = gzip.decompress(members['inputs/current-source-controls/BEFORE-source.json.gz'])
control_map = json.loads(control_raw)
assert {x['path']: {k: x[k] for k in ('bytes', 'sha256', 'git_blob')} | {'git_mode': x['mode']} for x in before} == control_map
assert git('rev-parse', 'HEAD').decode().strip() == HEAD and git('status', '--porcelain=v1') == b''
for source, expected in [('DRIVER.py', 'after/observe_native_prepare.py'),
                         ('runner/observe_native_prepare.py', 'after/observe_native_prepare.py'),
                         ('runner/.github/workflows/hia-normal-prepare-df7.yml', 'after/.github/workflows/hia-normal-prepare-df7.yml')]:
    assert members[source] == (ROOT / expected).read_bytes()
assert members['RUNNER_BEFORE.json'] == members['RUNNER_AFTER.json']
runner = json.loads(members['RUNNER_BEFORE.json'])
assert runner['head'] == '01b3e0f8a31c926309f28934d8530837445f25c8'
assert runner['tree'] == '476ca4e8c326ed41aa9b25db8a367af49d1501b8'
for path, expected in outer['captured_inputs_before'].items():
    actual = outer['captured_inputs_after'][path]
    assert actual['pin'] == expected['pin']
    assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp']
assert set(outer['captured_inputs_before']) == set(outer['captured_inputs_after'])

before_by_path = {x['path']: x for x in before}
after_by_path = {x['path']: x for x in after}
changes = [{'path': a['path'], 'before': b, 'after': a} for b, a in zip(before, after) if b != a]
assert changes == outer['changed_sources'] and len(changes) == 15
assert {n.removeprefix('generated/') for n in members if n.startswith('generated/')} == {x['path'] for x in changes}
for row in changes:
    check(members['generated/' + row['path']], row['after'])
authority_raw = git('cat-file', 'blob', HEAD + ':docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
assert sha256(authority_raw).hexdigest() == '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'
authority = json.loads(authority_raw)['paths']
sources = json.loads(members['preparation/source-manifest.json'])
assert set(sources) == set(authority) and len(sources) == 1913
assert all(after_by_path[name]['sha256'] == digest for name, digest in sources.items())
after_pins = json.loads(members['preparation/after-source-pins.json'])
assert len(after_pins) == 1915
assert set(after_pins) == set(authority) | {'examples/hia_bootstrap/cold_build_plans/build-plan.json',
                                         'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
assert all({k: after_by_path[name][k] for k in ('bytes', 'sha256')} == expected for name, expected in after_pins.items())
check(members['generated/docs/HIA_SELFHOST_CORE_SUPPORT.json'], inner['native_contract'])
check(members['preparation/source-manifest.hiasxm'], inner['source_manifest'])

def tree_digest(rows):
    root = {}
    for row in rows:
        node = root
        pieces = row['path'].split('/')
        for piece in pieces[:-1]:
            node = node.setdefault(piece, {})
        node[pieces[-1]] = (row['mode'], row['git_blob'])
    def visit(node):
        raw = b''
        for name in sorted(node, key=lambda n: n + '/' if isinstance(node[n], dict) else n):
            item = node[name]
            mode, digest = ('40000', visit(item)) if isinstance(item, dict) else item
            raw += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(digest)
        return obj('tree', raw)
    return visit(root)
assert tree_digest(before) == TREE and tree_digest(after) == PREPARED_TREE
index = ROOT / 'reader-prepared.index'
assert not index.exists()
env = dict(os.environ, GIT_INDEX_FILE=str(index))
git('read-tree', TREE, env=env)
for row in changes:
    raw = members['generated/' + row['path']]
    sha = git('hash-object', '-w', '--stdin', data=raw).decode().strip()
    assert sha == row['after']['git_blob']
    git('update-index', '--add', '--cacheinfo', row['after']['mode'], sha, row['path'], env=env)
assert git('write-tree', env=env).decode().strip() == PREPARED_TREE
assert git('rev-parse', 'HEAD').decode().strip() == HEAD and git('status', '--porcelain=v1') == b''

out = ROOT / 'original'
assert not out.exists()
for name, raw in members.items():
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    assert path.read_bytes() == raw
artifact_manifest = {'artifact': pin(archive_raw), 'members': manifest, 'member_count': 127,
                     'expanded_bytes': 15013745, 'original_archive_unchanged': True}
(ROOT / 'ARTIFACT_MANIFEST.json').write_bytes(canonical(artifact_manifest))
entries = [{'path': x['path'], 'mode': x['mode'], 'sha': x['git_blob'], 'bytes': x['bytes']} for x in after]
(ROOT / 'PREPARED_TREE_ENTRIES.json').write_bytes(canonical(entries))
payload = [{'path': row['path'], 'mode': row['after']['mode'], 'pin': pin(members['generated/' + row['path']]),
            'encoding': 'base64', 'content': base64.b64encode(members['generated/' + row['path']]).decode()} for row in changes]
(ROOT / 'GENERATED_PUBLICATION_FILES.json').write_bytes(canonical(payload))
result = {'schema': 'hepta.audit.normal-prepare-complete-original-reader.v1', 'status': 'PASS',
          'source': HEAD, 'before_tree': TREE, 'prepared_tree': PREPARED_TREE, 'files': 11239,
          'prepared_bytes': 704286500, 'changed_files': len(changes), 'native_authority_files': 1913,
          'original_run': 49470703658, 'original_job': 152290028619, 'original_attempt': 1,
          'artifact': pin(archive_raw), 'artifact_members': 127, 'artifact_expanded_bytes': 15013745,
          'outer': pin(members['RESULT.json']), 'inner': pin(members['preparation/report.json']),
          'original_outer_seconds': outer['wall_seconds'], 'original_prepare_seconds': call['wall_seconds'],
          'all_members_full_read_and_crc_checked': True, 'original_wide_integers_preserved': True,
          'complete_before_and_after_maps_verified': True, 'tree_independent_merkle_and_git_index_equal': True,
          'source_tests_reexecuted': False, 'normal_prepare_reexecuted': False, 'native_executed': False,
          'original_normal_calls': owners, 'qualification_factory_profile': 'current-word-factory-v1',
          'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
          'reader_seconds': time.monotonic() - started}
(ROOT / 'FULL_ORIGINAL_READBACK.json').write_bytes(canonical(result))
print(json.dumps({key: result[key] for key in ('status', 'prepared_tree', 'files', 'prepared_bytes', 'changed_files',
                                             'artifact_members', 'reader_seconds', 'native_executed')}))
