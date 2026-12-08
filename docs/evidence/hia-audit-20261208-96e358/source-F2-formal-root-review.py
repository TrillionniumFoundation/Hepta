from pathlib import Path
import hashlib, json, re, tarfile

ROOT = Path('/tmp/hia-verifier-F2-formal-evidence-96e358-v3')
FILES = ROOT / 'complete'
PREP = Path('/tmp/hia-verifier-F2-formal-preparation-96e358-v2')
HEAD = '4ef0a2d360187b0ff05ed23257e071ff2ee25305'
TREE = '094e7bd9a8a12a75df110fc4195bd55a16bc3371'
PARENT = 'e8be82adc12824b0193fb544a5d74f2df086263f'

def strict(raw):
    def pairs(rows):
        d = {}
        for key, value in rows:
            assert key not in d, key
            d[key] = value
        return d
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def owner(d):
    assert d['complete'] is True and d['observed_echild'] is True
    assert d['external_operator_unit_cleanup_required'] is False
    for key in ('live_children_killed', 'remaining_direct_children', 'errors', 'interrupted_signals'):
        assert d[key] == [], (key, d[key])

def tree_id(leaves):
    root = {}
    for path, value in leaves.items():
        parts = path.split('/')
        assert not path.startswith('/') and '..' not in parts
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = value
    def walk(node):
        rows = [(name.encode(), '40000', walk(value), True)
                if isinstance(value, dict) else (name.encode(), *value, False)
                for name, value in node.items()]
        rows.sort(key=lambda x: x[0] + (b'/' if x[3] else b''))
        raw = b''.join(mode.encode()+b' '+name+b'\0'+bytes.fromhex(oid)
                       for name, mode, oid, _ in rows)
        return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return walk(root)

archive = (ROOT / 'EVIDENCE.tar.xz').read_bytes()
assert pin(archive) == {'bytes': 2275920, 'sha256': '968541ed655ac744065187ea722ee62e04d8ee4f5f70eb8b044d5920f3b7c4a8'}
readback_raw = (ROOT / 'READBACK.json').read_bytes()
assert pin(readback_raw) == {'bytes': 23004, 'sha256': '84285e4d2099efb8d127ec52c13a43f766fa40e50398b0d86c17bb74d5691a1d'}
readback = strict(readback_raw)
expected = readback['evidence_files']
assert len(expected) == 58
members = {}
json_count = 0
with tarfile.open(ROOT / 'EVIDENCE.tar.xz', 'r:xz') as tar:
    for item in tar.getmembers():
        assert item.isfile() and not item.issym() and not item.islnk()
        assert item.name in expected and item.name not in members, item.name
        raw = tar.extractfile(item).read()
        assert pin(raw) == expected[item.name], item.name
        assert raw == (FILES / item.name).read_bytes(), item.name
        members[item.name] = raw
        if item.name.endswith('.json'):
            strict(raw)
            json_count += 1
assert set(members) == set(expected)
r = strict(members['RESULT.json'])
assert pin(members['RESULT.json']) == {'bytes': 38150, 'sha256': '626b5bafc10668ecd2a6d404fb153f947e317814e19ee2ea16f6ad680dcd6366'}
assert r['passed'] is True and r['all_original_verification_blocks_passed'] is True
assert (r['source_head'], r['source_tree'], r['source_parent']) == (HEAD, TREE, PARENT)
assert r['original_job_budget_seconds'] == 900 and 0 < r['elapsed_seconds'] < 900
assert r['all_source_bytes_modes_head_staged_index_unchanged'] is True
assert r['fresh_native_helpers_unchanged'] is True
assert r['git_before'] == r['git_after']
assert r['git_before']['parents'] == [PARENT]
for suffix in ('json', 'staged', 'index', 'commit'):
    assert members['INPUTS-before.'+suffix] == members['INPUTS-after.'+suffix]
commit = members['INPUTS-before.commit']
assert hashlib.sha1(b'commit '+str(len(commit)).encode()+b'\0'+commit).hexdigest() == HEAD
headers = commit.split(b'\n\n', 1)[0].splitlines()
assert [x[7:].decode() for x in headers if x.startswith(b'parent ')] == [PARENT]
assert [x[5:].decode() for x in headers if x.startswith(b'tree ')] == [TREE]
source = strict(members['INPUTS-before.json'])
assert source['head'] == HEAD and source['tree'] == TREE
source_rows = source['files']
assert len(source_rows) == len({x['path'] for x in source_rows}) == 9324
assert sum(x['bytes'] for x in source_rows) == 600281253
source_map = {x['path']: x for x in source_rows}
leaves = {x['path']: (x['git_mode'], x['git_blob']) for x in source_rows}
assert tree_id(leaves) == TREE
staged = {}
for row in members['INPUTS-before.staged'].rstrip(b'\0').split(b'\0'):
    meta, path = row.split(b'\t', 1)
    mode, blob, stage = meta.decode().split()
    assert stage == '0' and path.decode() not in staged
    staged[path.decode()] = (mode, blob)
assert staged == leaves
baseline_raw = (PREP / 'FORMAL_BASELINE.json').read_bytes()
assert pin(baseline_raw) == r['baseline']
baseline = strict(baseline_raw)
for path, identity in baseline['critical_source_pins'].items():
    assert {k: source_map[path][k] for k in ('bytes', 'sha256')} == identity
assert baseline['workflow'] == r['workflow_pin']
assert r['python_identity']['dependencies'] == baseline['dependencies']
assert r['operator_python_requirement'] == '3.14.4'
assert len(r['steps']) == 7
for i, step in enumerate(r['steps']):
    original = members[f'original-step-{i:02d}.sh']
    actual = members[f'step-{i:02d}.sh']
    assert pin(original) == {k: baseline['run_blocks'][i][k] for k in ('bytes', 'sha256')}
    assert original == (PREP / f'original-step-{i:02d}.sh').read_bytes()
    assert actual == ((PREP / 'operator-step-00.sh').read_bytes() if i == 0 else original)
    assert pin(actual) == {k: step['script'][k] for k in ('bytes', 'sha256')}
    assert step['exit_code'] == 0
    assert step['started_after_seconds'] + step['elapsed_seconds'] < 900
    owner(step['process_ownership'])
owner(r['process_cleanup_before_source_reread'])
owner(r['terminal_process_ownership'])
ids = []
for i, field, gate in [(3, 'scalar_gate', baseline['method_gates'][0]),
                       (5, 'machine_gate', baseline['method_gates'][1])]:
    log = members[f'step-{i:02d}.stderr'].decode()
    actual = re.findall(r'^test_\S+ \(([^\n]+)\) \.\.\. ok$', log, re.M)
    assert actual == gate['methods'] == r['formal_domains'][field]['methods']
    assert len(actual) == len(set(actual)) == gate['expected_count']
    assert re.search(r'\nRan '+str(len(actual))+r' tests in [0-9.]+s\n\nOK\n?$', log)
    ids.extend(actual)
assert len(ids) == len(set(ids)) == 100
inventory = strict(members['tmp/hia-formal-inventory/report.json'])
assert inventory['models'] == baseline['models'] == r['formal_domains']['models']
assert len(inventory['models']) == 7
assert sorted(inventory['theorems']) == sorted(baseline['theorems'])
assert len(inventory['theorems']) == inventory['theorem_count'] == 114
assert {a for v in inventory['theorems'].values() for a in v} <= {'Classical.choice', 'Quot.sound', 'propext'}
assert inventory['positive']['returncode'] == 0
assert inventory['negative_mutations'] and all(x['returncode'] != 0 for x in inventory['negative_mutations'])
for name, rel in baseline['owner_reports'].items():
    raw = members['tmp/'+rel]
    doc = strict(raw)
    assert pin(raw) == {k: r['formal_domains']['owner_reports'][name][k] for k in ('bytes', 'sha256')}
    assert doc['status'] == ('kernel_checked_abstract_models' if name == 'inventory' else 'passed')
    if name != 'initialization':
        assert doc['ok'] is True
cold = strict(members['tmp/hia-formal-cold.json'])
dist = strict(members['tmp/hia-formal-cold.native-cold/distribution.json'])
assert cold['status'] == 'NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode'] == 0
assert (cold['qualification_wall_limit_seconds'], cold['cleanup_wall_limit_seconds']) == (180, 3)
assert cold['wall_elapsed_ns'] < 183 * 10**9
assert len(cold['checks']) == 14 and all(v is True for v in cold['checks'].values())
assert len(cold['qualification_families']) == 19
assert all(v == {'original': True, 'modified': True} for v in cold['qualification_families'].values())
assert len(cold['phases']) == 60 and len({x['id'] for x in cold['phases']}) == 60
assert all(x['returncode'] == 0 and x['cleanup_complete'] is True and x['sealed'] is True for x in cold['phases'])
assert len(cold['source_manifest']) == 1911
assert all(source_map[k]['sha256'] == v for k, v in cold['source_manifest'].items())
assert len(cold['generation_sha256']) == 3 and len(set(cold['generation_sha256'])) == 1
assert cold['modified_generation_sha256'][1] == cold['modified_generation_sha256'][2]
assert cold['modified_generation_sha256'][0] != cold['modified_generation_sha256'][1]
assert dist['passed'] is True and dist['cold_fresh'] is True
assert dist['scope'] == 'cold_only' and dist['native_distribution_qualified'] is False
assert dist['source_count'] == 1911
assert [(x['name'], x['executed'], x['wall_limit_seconds'], x['cleanup_wall_limit_seconds'])
        for x in dist['stages']] == [('bootstrap', True, 360, 3), ('cold', True, 360, 3)]
assert {k:dist['cold'][k] for k in ('bytes', 'sha256')} == pin(members['tmp/hia-formal-cold.json'])
for environment, folder in [('HEPTA_HIA_CNF_MANIFEST', 'cnf'), ('HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST', 'decoder')]:
    helper = r['native_helper_manifests'][environment]
    assert len(helper['files']) == 12
    prefix = f'tmp/formal-native-{folder}/'
    for name, raw in members.items():
        if name.startswith(prefix):
            assert pin(raw) == helper['files'][name[len(prefix):]]
    build = strict(members[prefix+'build.json'])
    manifest = strict(members[prefix+'manifest.json'])
    assert build['cold_report_sha256'] == pin(members['tmp/hia-formal-cold.json'])['sha256']
    assert build['manifest'] == manifest
    assert manifest['compiler_sha256'] == cold['generation_sha256'][2]
    assert manifest['image_sha256'] == helper['files'][manifest['image_path']]['sha256']
loaded = strict(members['tmp/hia-safe-core-loaded/report.json'])
assert loaded['expected_head'] == HEAD
assert loaded['source_before'] == loaded['source_after']
for flag in ('absolute_safety_proved', 'whole_language_soundness_proved', 'whole_native_stack_qualified',
             'execution_authorized_by_formal_receipt', 'current_product_execution_qualified', 'github_actions_execution'):
    assert r[flag] is False
review = {
    'schema': 'hepta.audit.F2-formal-root-independent-complete-readback.v1',
    'source_head': HEAD, 'source_tree': TREE, 'sole_parent': PARENT,
    'archive': {**pin(archive), 'members': len(members)},
    'strict_json_documents': json_count, 'result': pin(members['RESULT.json']),
    'all_archive_members_match_full_local_original_bytes_and_pins': True,
    'source_files': 9324, 'source_bytes': 600281253,
    'source_manifest': pin(members['INPUTS-before.json']),
    'source_domain_independently_reconstructs_exact_Git_tree': True,
    'full_raw_commit_reconstructs_exact_F2_and_sole_parent': True,
    'source_manifest_staged_and_index_before_after_equal': True,
    'seven_original_blocks_preserved_with_only_reviewed_install_prerequisite_adaptation': True,
    'all_original_100_method_ids_and_order_equal_baseline': True,
    'method_groups': [6, 94], 'unique_methods': 100, 'skips': 0,
    'models': 7, 'exact_original_theorem_names': 114,
    'all_five_owners_have_expected_success_schema': True,
    'fresh_cold': {'input_files': 1911, 'phases': 60, 'families_original_and_modified': 19,
                   'checks': 14, 'inner_seconds': 180, 'inner_cleanup_seconds': 3,
                   'bootstrap_and_cold_outer_seconds_each': 360, 'outer_cleanup_seconds_each': 3,
                   'source_pins_equal_current_F2': True},
    'fresh_helpers': 'all archived JSON bytes and cross-pins verified; remote reader reports all 24 helper files rehashed',
    'root_locally_read_all_helper_binary_images': False,
    'all_phase_and_two_final_owners_ECHILD_no_live_kill': True,
    'elapsed_seconds': r['elapsed_seconds'], 'original_job_budget_seconds': 900,
    'whole_language_soundness_proved': False, 'absolute_safety_proved': False,
    'default_native_distribution_qualified': False, 'current_product_execution_qualified': False,
    'prior_two_wrapper_failed_attempts_retained': True,
}
(ROOT / 'ROOT-INDEPENDENT-REVIEW.json').write_text(json.dumps(review, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(review, ensure_ascii=False, indent=2))
