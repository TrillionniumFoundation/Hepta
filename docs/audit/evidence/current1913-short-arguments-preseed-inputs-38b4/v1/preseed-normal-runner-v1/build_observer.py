"""Assemble an audit-only observer; this script does not import or run product code."""
import ast
import hashlib
import json
import zipfile
from pathlib import Path

BASE = Path('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/after/observe_native_prepare.py')
HERE = Path(__file__).resolve().parent
old = BASE.read_text()
nodes = ast.parse(old)
lines = old.splitlines(True)
functions = {n.name: ''.join(lines[n.lineno - 1:n.end_lineno]) + '\n'
             for n in nodes.body if isinstance(n, ast.FunctionDef)}
with zipfile.ZipFile('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/original-normal-prepare.zip') as archive:
    oldseed = json.loads(archive.read('inputs/preseed-original-report.json'))
    oldobservation = archive.read('inputs/preseed-original-observation.json')
assert hashlib.sha256(oldobservation).hexdigest() == '261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104'
assert json.loads(oldobservation)['limits'] == {
    'kill_wait_seconds': 3, 'original_native_invocation_seconds': 30,
    'outer_preparation_seconds': 600, 'term_wait_seconds': 3}
expected_sources = dict(oldseed['sources'])
expected_sources['examples/hia_bootstrap/cold_qualification_driver.hepta'] = {
    'bytes': 376461, 'sha256': 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'}
root_rows = [{k: row[k] for k in ('name', 'bytes', 'sha256')}
             for row in oldseed['historical_bootstrap_inputs']]
start = old.index('    begin, timed = time.monotonic(), False\n')
end = old.index("    raw = (PREPARATION / 'report.json').read_bytes()\n", start)
owner = old[start:end]
assert len(owner.encode()) == 1347
assert hashlib.sha256(owner.encode()).hexdigest() == '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'
config_path = HERE / 'BOUND_INPUTS.json'
config = json.loads(config_path.read_text()) if config_path.exists() else {
    'root_transport': None, 'source_control': None}
top = '''"""Observe fresh native preseed and normal preparation on fixed narrow-journal source.

Both native stages execute their original modules with their original budgets.
Historical roots are transported as immutable data. Prior execution is not reused.
This observer grants no cold, ordinary release, publication or installation qualification.
"""
from pathlib import Path
from copy import deepcopy
import argparse, binascii, gzip, hashlib, importlib.metadata, io, json, os, platform, re, signal
import stat, subprocess, sys, time, traceback, urllib.parse, urllib.request, zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--audit-root', required=True, type=Path)
parser.add_argument('--evidence', required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
OUT = args.evidence.absolute()
TMP = OUT.parent / 'tmp'
SUPPLIER = OUT / 'inputs'
PRESEED = OUT / 'fresh-preseed'
PREPARATION = OUT / 'preparation'
HEAD = '866adb290d6ccabdec3313cb3f3430ad92e734a2'
TREE = 'aab19b64e1359ff0d25f32a062ed77f3deec60e2'
PROFILE = 'current-composition-ndu-v1'
SOURCE_PHASE_PROFILE = 'current-source-length-frame-v1'
FACTORY_PROFILE = 'current-word-factory-v1'
RUNNER_BRANCH = 'audit/hia-866-fresh-preseed-normal-actions-38b4-v1'
RUNNER_FILES = ('.github/workflows/hia-fresh-preseed-normal.yml', 'observe_native_prepare.py')
PREPARATION_OWNER_PIN = {'bytes': 1347, 'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'}
ROOT_RECEIPT_PIN = {'bytes': 2059, 'sha256': 'be2029ae3dc8301a852db910ba4ef02b0424951941fc6f2a8464c4ecb321258e',
                    'git_blob': '2254b7c3c626ee9773fbf4d17011c5b9e41787d5'}
SOURCE_CONTROL_HEAD = '89a6276dc94fbec028ad584979e037be607b6d51'
SOURCE_CONTROL_TREE = '78a5b2b0f145a97c34b0c8fb0fd4c1e99ccf020f'
SOURCE_CONTROL_RUN = 49510551679
SOURCE_CONTROL_JOB = 152423863871
SOURCE_CONTROL_FILES = (
    'RESULT.json', 'SOURCE_BEFORE.json.gz', 'SOURCE_AFTER.json.gz',
    'SOURCE_BEFORE.commit', 'SOURCE_AFTER.commit', 'RUNNER_BEFORE.json',
    'RUNNER_AFTER.json', 'HIA_NATIVE_SOURCE_AUTHORITY.json',
    'runner/observe_current1913.py', 'runner/.github/workflows/hia-current1913-source.yml',
    'stdout.bin', 'stderr.bin')
SOURCE_TEST_SELECTORS = (
    'tests.test_hia_cold_small_records', 'tests.test_hia_cold_lz_dictionary',
    'tests.test_hia_cold_journal_raw_bypass', 'tests.test_hia_cold_codec_word_reductions',
    'tests.test_hia_cold_driver_frame', 'tests.test_hia_cold_codec_loops',
    'tests.test_hia_cold_bulk_word.ColdBulkWordScopeTests.test_driver_only_put_changes_and_original_partial_trap_order_remains')
EXPECTED_CALL_LABELS = (
    'release-source-dependencies', 'release-stage-recipes', 'worker-native-authority',
    'source-qualification-phases', 'native-contract-producer', 'worker-native-authority-check',
    'source_release_cold_admit-check', 'cold_report_admit-check',
    'release-stage-recipes-check', 'source-qualification-phases-check', 'release-contract-check')
'''
top += 'BOUND_INPUTS = ' + repr(config) + '\n'
top += 'ROOT_ROWS = ' + repr(root_rows) + '\n'
top += 'EXPECTED_SEED_SOURCES = ' + repr(expected_sources) + '\n'
top += 'EXPECTED_SEED_CALLS = ' + repr(tuple(row['label'] for row in oldseed['invocations'])) + '\n'
top += 'EXPECTED_PRODUCTS = ' + repr(tuple(sorted(oldseed['products']))) + '\n'
initialization = old[old.index('if OUT.exists() or TMP.exists():'):old.index('def pin(raw):')]
top += initialization
report = '''
report = {'schema': 'hepta.audit.fresh-preseed-normal-preparation-actions.v1',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'source_phase_recipe_profile': SOURCE_PHASE_PROFILE,
    'qualification_factory_profile': FACTORY_PROFILE, 'source_control_tests_reexecuted': False,
    'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
    'native_preparation_attempted': False, 'prior_preseed_execution_reused': False,
    'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
    'prior_qualification_transferred': False, 'calls': [],
    'limits': {'original_native_preseed_invocation_seconds': 30, 'original_module_seconds': 120,
               'original_contract_producer_seconds': 30, 'outer_preseed_seconds': 600,
               'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
runner_before = None
captured = {}
allowed = set()
authority_raw = None
fresh_seed = None
'''
kept = ['pin', 'git_at', 'git', 'save', 'state', 'stamp', 'ordinary', 'capture',
        'retain', 'require', 'canonical', 'blob', 'runner_snapshot', 'setup_runner']
pieces = []
for name in kept:
    text = functions[name]
    if name == 'capture':
        text = text.replace('len(rows) == 11239', 'len(rows) == 11246')
        text = text.replace("record['source_bytes'] == 704285344", "record['source_bytes'] == 704629685")
    pieces.append(text)
helpers = '\n'.join(pieces)
extra = r'''
def download_bound_zip(label, declaration, names):
    require(type(declaration) is dict and set(declaration) == {
        'commit', 'path', 'bytes', 'sha256', 'git_blob'}, label + ' transport is UNBOUND')
    require(re.fullmatch(r'[0-9a-f]{40}', declaration['commit']) is not None,
            label + ' transport commit is not fixed')
    path = declaration['path']
    require(type(path) is str and not Path(path).is_absolute()
            and all(part not in ('', '.', '..') for part in path.split('/')),
            label + ' public path is unsafe')
    require(type(declaration['bytes']) is int and 0 < declaration['bytes'] <= 16 * 1024 * 1024,
            label + ' ZIP is outside its bound')
    url = ('https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/' +
           declaration['commit'] + '/' + path)
    with urllib.request.urlopen(urllib.request.Request(url, headers={
            'User-Agent': 'Hepta-fixed-preseed-input-reader'}), timeout=30) as response:
        raw = response.read(declaration['bytes'] + 1)
    require(pin(raw) == {key: declaration[key] for key in ('bytes', 'sha256')}
            and blob(raw) == declaration['git_blob'], label + ' transport bytes differ')
    archive_path = SUPPLIER / (label + '.zip')
    with archive_path.open('xb') as stream:
        stream.write(raw)
    retain(archive_path, declaration)
    root = SUPPLIER / label
    root.mkdir(mode=0o700)
    members = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == len(names) and {item.filename for item in infos} == set(names),
                label + ' transport member inventory differs')
        require(sum(item.file_size for item in infos) <= 32 * 1024 * 1024,
                label + ' expanded transport exceeds its bound')
        for item in infos:
            name = item.filename
            require(not item.is_dir() and not item.flag_bits & 1
                    and ((item.external_attr >> 16) & 0o170000) in (0, stat.S_IFREG),
                    label + ' transport contains a nonregular member')
            value = archive.read(item)
            require(len(value) == item.file_size
                    and binascii.crc32(value) & 0xffffffff == item.CRC,
                    label + ' member CRC or length differs')
            target = root / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(value)
            os.chmod(target, 0o500 if label == 'original-roots' and name != 'original-roots.json' else 0o400)
            retain(target, pin(value))
            members[name] = {**pin(value), 'git_blob': blob(value)}
    report.setdefault('transport_inputs', {})[label] = {
        'archive': dict(declaration), 'members': members,
        'old_execution_reused': False, 'new_physical_custody': True}
    return root

def read_source_control():
    root = download_bound_zip('source32', BOUND_INPUTS['source_control'], SOURCE_CONTROL_FILES)
    raw = ordinary(root / 'RESULT.json')[0]
    result = json.loads(raw)
    require(result['schema'] == 'hepta.audit.current1913-short-arguments-actions-source-controls.v1'
            and result['passed'] is True and result['source_only'] is True
            and result['source_unchanged'] is True and result['runner_unchanged'] is True,
            'source32 did not complete its original gate')
    require(result['source_head'] == HEAD and result['source_tree'] == TREE
            and result['source_count'] == 11246 and result['source_bytes'] == 704629685
            and result['expected_tests'] == 32 and result['test_seconds'] == 180
            and result['cleanup_seconds'] == result['cleanup_escalation_seconds'] == 3,
            'source32 source or budgets differ')
    require(all(result[name] is False for name in (
        'native_executed', 'native_construct_qualified', 'whole_cold_qualified',
        'whole_native_delivery_qualified')), 'source32 has an expanded qualification claim')
    require(tuple(result['all_test_selectors']) == SOURCE_TEST_SELECTORS,
            'source32 selectors differ')
    test = result['test']
    require(test['returncode'] == 0 and test['timeout'] is False and test['group_terminal'] is True
            and test['echild'] is True and test['waitpid'] is None
            and test['tests'] == 32 and test['skipped'] == 0,
            'source32 owner or test terminal differs')
    for name in ('stdout', 'stderr'):
        require(pin(ordinary(root / (name + '.bin'))[0]) == test[name],
                'source32 original stream differs')
    stderr = ordinary(root / 'stderr.bin')[0]
    require(re.findall(rb'Ran (\d+) tests? in', stderr) == [b'32']
            and re.search(rb'\nOK\n?$', stderr) is not None,
            'source32 complete original output does not record 32 passing tests')
    require(result['source_before'] == result['source_after'], 'source32 original snapshots differ')
    rawmaps = []
    for label in ('SOURCE_BEFORE', 'SOURCE_AFTER'):
        zipped = ordinary(root / (label + '.json.gz'))[0]
        data = gzip.decompress(zipped)
        require(pin(zipped) == result['source_before']['map_gzip']
                and pin(data) == result['source_before']['map'], 'source32 snapshot pins differ')
        rows = json.loads(data)
        require(len(rows) == 11246 and sum(row['bytes'] for row in rows.values()) == 704629685,
                'source32 full source denominator differs')
        require(all(row['nlink'] == 1 and row['git_mode'] in ('100644', '100755')
                    and row['mode'] == (0o755 if row['git_mode'] == '100755' else 0o644)
                    and type(row['physical']) is list and len(row['physical']) == 9
                    for row in rows.values()), 'source32 physical or mode fields differ')
        commit_raw = ordinary(root / (label + '.commit'))[0]
        require(blob(commit_raw, 'commit') == HEAD
                and pin(commit_raw) == result['source_before']['commit']
                and commit_raw == git('cat-file', 'commit', HEAD),
                'source32 complete actual commit bytes differ')
        rawmaps.append(data)
    require(rawmaps[0] == rawmaps[1], 'source32 full original physical maps differ')
    for label in ('RUNNER_BEFORE', 'RUNNER_AFTER'):
        record = json.loads(ordinary(root / (label + '.json'))[0])
        require(record == result[label.lower()] and record['head'] == SOURCE_CONTROL_HEAD
                and record['tree'] == SOURCE_CONTROL_TREE, 'source32 original runner identity differs')
    require(result['runner_before'] == result['runner_after'], 'source32 original runner changed')
    environment = result['environment']
    require(environment['trigger_head'] == SOURCE_CONTROL_HEAD
            and str(environment['run_id']) == str(SOURCE_CONTROL_RUN)
            and str(environment['run_attempt']) == '1',
            'source32 original Actions run differs')
    for name, expected in result['runner_before']['files'].items():
        actual = ordinary(root / 'runner' / name)[0]
        require(pin(actual) == {key: expected[key] for key in ('bytes', 'sha256')}
                and blob(actual) == expected['git_blob'], 'source32 runner source bytes differ')
    require(ordinary(root / 'HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
            == ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0],
            'source32 actual authority is different')
    report['source_control_input'] = {'run_id': SOURCE_CONTROL_RUN, 'job_id': SOURCE_CONTROL_JOB,
        'runner_head': SOURCE_CONTROL_HEAD, 'path': str(root / 'RESULT.json'), **pin(raw),
        'tests': 32, 'reexecuted': False, 'native_qualification_transferred': False,
        'original_physical_fields_compared_only_within_original_gate': True}
    return rows

def project_original_roots():
    names = tuple(row['name'] for row in ROOT_ROWS) + ('original-roots.json',)
    root = download_bound_zip('original-roots', BOUND_INPUTS['root_transport'], names)
    raw = ordinary(root / 'original-roots.json')[0]
    require(pin(raw) == {key: ROOT_RECEIPT_PIN[key] for key in ('bytes', 'sha256')}
            and blob(raw) == ROOT_RECEIPT_PIN['git_blob'], 'complete original root receipt differs')
    original = json.loads(raw)
    require(original['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
            and original['historical_qualification_reused'] is False
            and [{key: row[key] for key in ('name', 'bytes', 'sha256')}
                 for row in original['bootstrap']] == ROOT_ROWS,
            'fixed original seven root declarations differ')
    require(canonical(original) == raw, 'original root receipt serialization differs')
    selected = deepcopy(original)
    for actual, wanted in zip(selected['bootstrap'], ROOT_ROWS):
        target = root / wanted['name']
        retain(target, wanted)
        actual['path'] = str(target)
    inverse = deepcopy(selected)
    for actual, prior in zip(inverse['bootstrap'], original['bootstrap']):
        actual['path'] = prior['path']
    require(canonical(inverse) == raw, 'seven root locator projection is not completely reversible')
    projected_raw = canonical(selected)
    target = SUPPLIER / 'root-transport-locators.json'
    with target.open('xb') as stream:
        stream.write(projected_raw)
    os.chmod(target, 0o400)
    retain(target, pin(projected_raw))
    report['initial_root_transport'] = {
        'original': {'path': str(root / 'original-roots.json'), **ROOT_RECEIPT_PIN},
        'projected': {'path': str(target), **pin(projected_raw), 'git_blob': blob(projected_raw)},
        'path_fields_changed': 7, 'all_non_path_fields_unchanged': True,
        'complete_inverse_matches_original': True, 'old_qualification_reused': False}
    return target

def physical_source_snapshot(label, source_rows):
    physical = {}
    for row in source_rows:
        raw, info = ordinary(SOURCE / row['path'])
        require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                and blob(raw) == row['git_blob'], 'source changed before preseed: ' + row['path'])
        physical[row['path']] = stamp(info)
    data = canonical(physical)
    packed = gzip.compress(data, mtime=0)
    target = OUT / (label + '.json.gz')
    with target.open('xb') as stream:
        stream.write(packed)
    return {'path': str(target), 'files': len(physical), **pin(data),
            'compressed': pin(packed)}

def validate_fresh_preseed():
    raw = ordinary(PRESEED / 'report.json')[0]
    value = json.loads(raw)
    require(value['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
            and value['passed'] is True and value['source'] == str(SOURCE)
            and value['current_source_pins_preserved'] is True,
            'fresh original preseed did not complete')
    require(all(value[name] is False for name in (
        'whole_cold_qualified', 'whole_native_delivery_qualified',
        'target_or_successor_compiler_used', 'historical_qualification_reused')),
        'fresh preseed has an expanded qualification claim')
    require(value['sources'] == EXPECTED_SEED_SOURCES, 'fresh preseed complete 16 input sources differ')
    require(tuple(row['label'] for row in value['invocations']) == EXPECTED_SEED_CALLS,
            'fresh original 61 invocation inventory differs')
    require(tuple(sorted(value['products'])) == EXPECTED_PRODUCTS,
            'fresh original six inventory products differ')
    require(value['driver']['path'] == str(SOURCE / 'tools/hia_native_cold_preseed.py')
            and pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0])
            == {key: value['driver'][key] for key in ('bytes', 'sha256')},
            'fresh preseed author does not belong to actual source')
    require(value['initial_root_receipt']['path'] == str(SUPPLIER / 'root-transport-locators.json')
            and pin(ordinary(SUPPLIER / 'root-transport-locators.json')[0])
            == {key: value['initial_root_receipt'][key] for key in ('bytes', 'sha256')},
            'fresh preseed did not consume the original-root locator manifest')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
             for row in value['historical_bootstrap_inputs']] == ROOT_ROWS,
            'fresh preseed replaced an original root')
    require([row['name'] for row in value['initial_roots']] == [row['name'] for row in ROOT_ROWS],
            'fresh current-root inventory or order differs')
    current_roots = {row['name']: row for row in value['initial_roots']}
    for original in ROOT_ROWS:
        if original['name'] not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            require({key: current_roots[original['name']][key] for key in ('name', 'bytes', 'sha256')}
                    == original, 'one of the five unchanged roots differs')
    for name, expected in value['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    for number, call in enumerate(value['invocations']):
        require(call['returncode'] == 0, 'fresh native preseed invocation failed')
        prefix = PRESEED / 'calls' / ('%03d-' % number + call['label'])
        for suffix, field in (('.stdin.bin', 'input'), ('.stdout.bin', 'stdout'), ('.stderr.bin', 'stderr')):
            retain(prefix.with_suffix(suffix), call[field])
        require(call['stderr'] == pin(b''), 'fresh native preseed emitted stderr')
        executable = Path(call['executable'])
        require(executable.is_relative_to(PRESEED), 'fresh preseed invoked an external executable')
        retain(executable, call['executable_pin'])
    for row in value['historical_bootstrap_inputs'] + value['initial_roots']:
        path = Path(row['path'])
        require(path.is_relative_to(PRESEED), 'fresh preseed root escaped its output')
        retain(path, row)
    for name, row in value['products'].items():
        path = Path(row['path'])
        require(path == PRESEED / 'products' / name, 'fresh preseed product locator differs')
        retain(path, row)
    derivation = value['current_root_derivations']['hia-cold-qualification-driver']
    require(derivation['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
            and derivation['source'] == EXPECTED_SEED_SOURCES[derivation['source_path']]
            and derivation['independent_complete_byte_comparison'] is True
            and derivation['whole_cold_qualification_claimed'] is False,
            'fresh qualification driver construction or full comparison differs')
    require(derivation['product'] == {key: current_roots['hia-cold-qualification-driver'][key]
                                    for key in ('bytes', 'sha256')},
            'fresh driver derivation does not bind the actual current root')
    require(pin(ordinary(SOURCE / 'tools/generate_hia_cold_qualification_driver.py')[0])
            == {key: derivation['independent_reference_author'][key] for key in ('bytes', 'sha256')},
            'fresh driver comparison used a different current author')
    owner_derivation = value['current_root_derivations']['hia-cold-process-owner']
    require(owner_derivation['schema'] == 'hepta.hia.current-owner-root-derivation.v1'
            and owner_derivation['helper_source_head'] == HEAD
            and owner_derivation['native_profile'] == 'v1'
            and owner_derivation['whole_cold_qualification_claimed'] is False
            and all(owner_derivation[name] is True for name in (
                'historical_complete_byte_comparison', 'independent_complete_byte_comparison',
                'native_stdout_selected', 'policy_source_generation_equal', 'unchanged_packer_source'))
            and owner_derivation['product'] == {key: current_roots['hia-cold-process-owner'][key]
                                               for key in ('bytes', 'sha256')},
            'fresh owner construction or complete comparison differs')
    for name, expected in owner_derivation['authoring_inputs'].items():
        retain(SOURCE / name, expected, identity=False)
    retain(PRESEED / 'report.json', pin(raw))
    report['fresh_preseed'] = {'path': str(PRESEED / 'report.json'), **pin(raw),
        'invocations': 61, 'sources': 16, 'inventory_products': 6,
        'initial_roots': 7, 'current_root_derivations': value['current_root_derivations'],
        'whole_cold_qualified': False, 'prior_execution_reused': False}
    report['fresh_preseed_passed'] = True
    return value
'''
preseed_function = '''
def run_fresh_preseed(root_receipt):
    OUT = globals()['OUT'] / 'preseed-owner'
    OUT.mkdir(mode=0o700)
    report['fresh_preseed_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_preseed',
            '--source', str(SOURCE), '--output', str(PRESEED),
            '--root-receipt', str(root_receipt)]
''' + owner
# Keep the complete normal-preparation invocation, acceptance and failure handling.
normal_start = old.index("    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',")
normal_end = old.index('except BaseException:\n', normal_start)
normal = old[normal_start:normal_end]
normal = normal.replace("json.loads(locator_raw)['products']['hia-source-contract']",
                        "fresh_seed['products']['hia-source-contract']")
normal = "    report['native_preparation_attempted'] = True\n    save()\n" + normal
finally_body = old[normal_end:]
main = '''
try:
    setup_runner()
    require(type(BOUND_INPUTS['root_transport']) is dict
            and type(BOUND_INPUTS['source_control']) is dict,
            'fresh native preparation inputs are UNBOUND')
    runner_before = runner_snapshot('RUNNER_BEFORE')
    report['runner_before'] = runner_before
    own_raw = ordinary(AUDIT / 'observe_native_prepare.py')[0]
    marker = b'    begin, timed = time.monotonic(), False\\n'
    starts = [match.start() for match in re.finditer(re.escape(marker), own_raw)]
    require(len(starts) == 2 and all(pin(own_raw[at:at + 1347]) == {
        key: PREPARATION_OWNER_PIN[key] for key in ('bytes', 'sha256')} for at in starts),
        'the two original 600+3+3 process owner blocks differ')
    report['original_preseed_and_preparation_owner'] = PREPARATION_OWNER_PIN
    controlled = read_source_control()
    root_receipt = project_original_roots()
    report['state_before'] = state(SOURCE)
    require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
            and report['state_before']['status'] == '', 'actual source Git state differs')
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    actual = {row['path']: {key: row[key] for key in ('bytes', 'sha256', 'git_blob')} |
              {'git_mode': row['mode']} for row in before}
    selected = {name: {key: row[key] for key in ('bytes', 'sha256', 'git_blob', 'git_mode')}
                for name, row in controlled.items()}
    require(actual == selected, 'source32 original complete content/mode map differs from actual input')
    report['source_control_actual_map_matches'] = True
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    require(pin(authority_raw) == {'bytes': 114992, 'sha256':
        '08f2fa3ea89c9e0cc62570c21c9a216d2a170a4f6493a380a1d26a55d7c16e2c'},
        'actual normal-author authority bytes differ')
    authority = json.loads(authority_raw)
    require(set(authority) == {'paths', 'schema'} and len(authority['paths']) == 1913
            and authority['paths'] == sorted(set(authority['paths'])), 'authority domain differs')
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json',
        'examples/hia_bootstrap/cold_plans/reference-core.json',
        'examples/hia_bootstrap/cold_plans/reference-exports.json',
        'examples/hia_bootstrap/cold_plans/original-exports.json',
        'examples/hia_bootstrap/cold_plans/modified-exports.json',
        'examples/hia_bootstrap/cold_report_admit.hepta'}
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': 1913, **pin(authority_raw)}
    report['preseed_source_physical_before'] = physical_source_snapshot('PRESEED_PHYSICAL_BEFORE', before)
    first_error = None
    preseed_after_error = None
    try:
        run_fresh_preseed(root_receipt)
        fresh_seed = validate_fresh_preseed()
    except BaseException:
        first_error = sys.exc_info()
    finally:
        try:
            if (PRESEED / 'report.json').is_file():
                partial_raw = ordinary(PRESEED / 'report.json')[0]
                report['original_preseed_terminal_report'] = {
                    'path': str(PRESEED / 'report.json'), **pin(partial_raw)}
        except BaseException:
            preseed_after_error = sys.exc_info()
            report['preseed_report_read_error'] = traceback.format_exc()
        try:
            preseed_after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', True)
            require(preseed_after == before and state(SOURCE) == report['state_before'],
                    'preseed changed current source bytes or Git state')
            report['preseed_source_physical_after'] = physical_source_snapshot(
                'PRESEED_PHYSICAL_AFTER', preseed_after)
            first_physical = report['preseed_source_physical_before']
            final_physical = report['preseed_source_physical_after']
            require({k: v for k, v in first_physical.items() if k != 'path'} ==
                    {k: v for k, v in final_physical.items() if k != 'path'},
                    'preseed changed actual source physical identity')
            report['preseed_source_unchanged'] = True
        except BaseException:
            if preseed_after_error is None:
                preseed_after_error = sys.exc_info()
            report['preseed_source_after_error'] = traceback.format_exc()
            report['preseed_source_unchanged'] = False
    if first_error is not None:
        raise first_error[1].with_traceback(first_error[2])
    if preseed_after_error is not None:
        raise preseed_after_error[1].with_traceback(preseed_after_error[2])
'''
after = top + report + '\n' + helpers + '\n' + extra + '\n' + preseed_function + '\n' + main + normal + finally_body
ast.parse(after)
assert after.count(owner) == 2
assert old[old.index('except BaseException:\n', normal_start):] == finally_body
after_path = HERE / 'after' / 'observe_native_prepare.py'
after_path.parent.mkdir(parents=True, exist_ok=True)
after_path.write_text(after)
(HERE / 'before').mkdir(exist_ok=True)
(HERE / 'before' / 'observe_native_prepare.py').write_text(old)
print(json.dumps({'bytes': len(after.encode()), 'sha256': hashlib.sha256(after.encode()).hexdigest(),
                  'owner_bytes': len(owner), 'owner_copies': after.count(owner),
                  'source_execution': False, 'native_execution': False,
                  'bound_inputs': config}, sort_keys=True))

