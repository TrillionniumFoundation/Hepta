"""Prepare a fixed first-stage observer by reversible source changes only."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = (ROOT / 'RETAINED_OBSERVER.py').read_text()
assert len(OLD.encode()) == 41012
assert hashlib.sha1(b'blob 41012\0' + OLD.encode()).hexdigest() == 'bf7cf1d6e8b34b04f020dde2d67b916ea77ce4ef'
text = OLD
edits = []

def replace(old, new, count=1, reason=''):
    global text
    assert old != new and text.count(old) == count, (reason, text.count(old), count, old[:100])
    text = text.replace(old, new)
    edits.append(dict(old=old, new=new, count=count, reason=reason))

def binding(name, value):
    tree = ast.parse(text)
    nodes = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    assert len(nodes) == 1, name
    segment = ast.get_source_segment(text, nodes[0])
    replace(segment, name + ' = ' + value, reason='actual fixed input: ' + name)

def literal(name, value):
    binding(name, repr(value))

replace('''"""Consume actual same-source construction through the original full chain.

This external observer restores original artifact bytes with explicit new physical
custody, then invokes the complete unmodified cold/post/release/install main once.
No preparation, preseed, construction, or export entry is re-executed.
"""''', '''"""Qualify the first full cold stage from actual same-source construction.

This external observer restores the complete original artifact with new physical
custody, then calls the unmodified product main with its existing --stop-after-cold.
All 60 phases and original deadlines remain; no later release or installation runs.
No preparation, preseed, construction, or export entry is re-executed.
"""''', reason='explicit existing first-stage product mode')

for name, value in {
    'HEAD': '352d4edc034859c31fc18eb33c47b36e7d79ee65',
    'TREE': '6af70ab8737fd0326fb34ca4b0a5728c84902939',
    'COUNT': 11465, 'SOURCE_BYTES': 727659582,
    'AUTHORITY_SHA256': '8f6c00e4c2db454dce8c5a1ecc8a1d536cdfa6689e589b97c09e53f511dd9c35',
    'RUNNER_BRANCH': 'audit/hia-private-header1919-full-cold-only-38b4-v1',
    'ORIGINAL_RUN': 49852873575, 'ORIGINAL_JOB': 153616697758,
    'ORIGINAL_RUNNER': '75677f3e5d15143928b7c5696de6fe2a05869e1d',
    'ARTIFACT_ID': 17027807379,
    'ARTIFACT_PIN': {'bytes': 111495575, 'git_blob': 'bc2adca859ca28cfd5a6b6d2a34a53b2340d65e8',
                     'sha256': '4a30feab898b3b38bd45d228c84d85fc8ebd0c3c7331c533ce96219f2a29eb8a'},
    'ARCHIVE_MEMBERS': 2051, 'ARCHIVE_BYTES': 466899580,
    'CUSTODY_COMMIT': 'a248ff36db1630fdf9f0b182b956ae9715d9b310',
    'CUSTODY_PREFIX': 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/construct-export-originals-v1/',
    'MANIFEST_PIN': {'bytes': 767085, 'sha256': '788919b0bb2303fdcfe65ac2103e7ee5163eee0bd1f04f1aa3a3bca89b65bcda',
                     'git_blob': '9d9883688a861c7849d86d3859acd76f77adc35f'},
    'ORIGINAL_PINS': {
        'observation/RESULT.json': {'bytes': 1874877, 'sha256': '32374ff0a8d51f746f74655ce179c97ea259a39c9cc9619b8557f749bd8a4bf4'},
        'build/qualification.json': {'bytes': 19634, 'sha256': '622070853ce470745a3d15be7c4e979a5b6a54e0d11185e4e082e25a6a88f621'},
        'export/qualification.json': {'bytes': 2787, 'sha256': '0bd24004142125194274b649e437238c1a3c1db4ea4a9f66148731a775ea5a17'},
        'inputs/preparation/report.json': {'bytes': 40204, 'sha256': 'b910668455c7b2ec802364e9abfcdf83b816cb28dd2800bdcfaf81b5d597cea5'},
    },
    'NATIVE_SOURCE_BYTES': 352285107,
    'AGGREGATE_OBSERVER_SECONDS': 660,
    'STAGES': (('full-cold', 360),),
}.items():
    literal(name, value)
binding('ORIGINAL_SUPPLIER', "Path('/home/runner/work/_temp/hia-private-header1919-construct-export-49852873575-1/evidence')")

replace("schema='hepta.audit.exact-native-cold-post-actions.v1'", "schema='hepta.audit.exact-native-cold-first-stage-actions.v1'", reason='new explicit observation scope')
replace("    whole_cold_qualified=False, whole_native_delivery_qualified=False,\n", "    whole_cold_qualified=False, whole_native_delivery_qualified=False,\n    ordinary_native_release_install_verify_rebuild_passed=False,\n", reason='unexecuted later stages stay false')
replace("    scope='Original same-source 60-phase cold and ordinary post/release/install/rebuild; whole Worker and final retirement remain separate.',", "    scope='Original same-source full 60-phase cold compiler only. Post-bootstrap, release, installation, rebuild, whole Worker and retirement are not executed.',", reason='scope')
replace("aggregate_basis='5100 seconds sum of unchanged stage observers plus 300 seconds for their ordinary Python readbacks; no inner limit is extended.'", "aggregate_basis='Unchanged full-cold stage observer 360 seconds plus the retained 300 seconds for ordinary Python readbacks; original native 180+3 unchanged.'", reason='only first-stage aggregate')

replace("    rows, errors = [], []\n    for entry in git('ls-tree'", "    rows, errors, physical = [], [], {}\n    for entry in git('ls-tree'", reason='capture complete physical map')
replace("            row['actual_mode'] = actual['mode']\n", "            row['actual_mode'] = actual['mode']\n            physical[name] = list(actual['physical_stamp'])\n", reason='same-read physical stamp')
replace("    return rows, summary\n\n\ncaptured = {}", """    physical_raw = encoded(physical)
    physical_name = label + '_PHYSICAL.json.gz'
    compressed = gzip.compress(physical_raw, mtime=0)
    (OUT / physical_name).write_bytes(compressed)
    summary['physical_source'] = dict(path=physical_name, files=len(physical),
        fields=['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink'],
        compressed=pin(compressed), **pin(physical_raw))
    if label == 'SOURCE_BEFORE':
        report['source_physical_before'] = summary['physical_source']
    elif label == 'SOURCE_AFTER':
        initial = report['source_physical_before']
        report['source_physical_unchanged'] = (not errors and len(physical) == COUNT and
            all(summary['physical_source'][key] == initial[key]
                for key in ('files', 'fields', 'bytes', 'sha256')))
        if not report['source_physical_unchanged']:
            report['source_modified'] = True
        assert report['source_physical_unchanged'], 'complete source physical identities changed'
    else:
        raise AssertionError('Unexpected complete source capture label: ' + label)
    return rows, summary


captured = {}""", reason='retain and compare actual new runner full physical maps')

replace("CUSTODY_PREFIX + 'readback/MANIFEST.json'", "CUSTODY_PREFIX + 'readback-v1/MANIFEST.json'", reason='actual original manifest locator')
replace("row['zip_mode']", "row['archive_mode']", count=3, reason='actual original manifest wire field')
replace("            row = rowmap[name]\n            assert info.file_size", "            row = rowmap[name]\n            assert set(row) == {'path', 'bytes', 'sha256', 'git_blob', 'mode',\n                                'archive_mode', 'compressed_bytes', 'crc32'}\n            assert info.file_size", reason='complete actual manifest row schema')
replace("            mode = stat.S_IMODE(row['archive_mode'])\n", "            mode = stat.S_IMODE(row['archive_mode'])\n            assert mode == row['mode']\n", reason='cross-check both original mode fields')

helper = '''def check_original_source_physical(original, source_rows):
    paths = {row['path']: row for row in source_rows}
    assert len(paths) == COUNT
    snapshots = []
    for key, label in (('source_before', 'SOURCE_BEFORE'), ('source_after', 'SOURCE_AFTER')):
        declaration = original[key]['physical_source']
        assert declaration['path'] == label + '_PHYSICAL.json.gz'
        assert declaration['files'] == COUNT
        assert declaration['fields'] == ['dev', 'ino', 'bytes', 'mtime_ns', 'ctime_ns', 'mode', 'uid', 'nlink']
        compressed = retain(RESTORED / 'observation' / declaration['path'])
        assert pin(compressed) == declaration['compressed']
        raw = gzip.decompress(compressed)
        assert pin(raw) == {k: declaration[k] for k in ('bytes', 'sha256')}
        snapshot = read_json(raw)
        assert encoded(snapshot) == raw and set(snapshot) == set(paths)
        for name, values in snapshot.items():
            assert type(values) is list and len(values) == 8
            assert all(type(value) is int and value >= 0 for value in values)
            expected = paths[name]
            assert values[2] == expected['bytes'] and values[7] == 1
            assert stat.S_ISREG(values[5]) and stat.S_IMODE(values[5]) == expected['actual_mode']
        snapshots.append(snapshot)
    assert snapshots[0] == snapshots[1]
    checked = 0
    for path, captured_row in original['captured_inputs_before'].items():
        current = Path(path)
        if current.is_relative_to(ORIGINAL_PRODUCT):
            name = current.relative_to(ORIGINAL_PRODUCT).as_posix()
            assert name in paths
            expected = paths[name]
            assert captured_row['physical_stamp'] == snapshots[0][name]
            assert all(captured_row[key] == expected[key] for key in ('bytes', 'sha256', 'git_blob'))
            assert captured_row['mode'] == expected['actual_mode']
            checked += 1
    assert checked > 0
    report['original_source_physical_readback'] = dict(files=COUNT, captured_sources=checked,
        before=original['source_before']['physical_source'],
        after=original['source_after']['physical_source'],
        actual_original_full_maps_equal=True, old_physical_identity_transferred=False)


'''
replace('def admit_original_inputs(authority):', helper + 'def admit_original_inputs(authority):', reason='read actual original full physical maps')
replace("    assert source_maps[0] == source_maps[1] == before\n", "    assert source_maps[0] == source_maps[1] == before\n    check_original_source_physical(original, source_maps[0])\n", reason='original physical evidence admission')
replace("    assert build['passed'] and exported['passed'] and preparation['passed']\n", "    assert build['passed'] and exported['passed'] and preparation['passed']\n    assert preparation['base_commit'] == HEAD and preparation['source'] == str(SOURCE)\n    assert preparation['changed_sources'] == preparation['changed_development_artifacts'] == []\n    assert preparation['core_component_profile'] == 'current-budgeted-core-components-v1'\n    assert preparation['core_pipeline_profile'] == 'current-core-native-pipeline-v1'\n    assert preparation['private_header_profile'] == 'private-header-core-native-pipeline-v1'\n", reason='actual 1919 normal same-head profile and zero-change admission')
for old, new in (
    ("build['source_count'] == exported['current_source_count'] == 1914", "build['source_count'] == exported['current_source_count'] == 1919"),
    ("len(sources) == 1914", "len(sources) == 1919"),
    ("len(source_pins) == 1916", "len(source_pins) == 1921"),
    ("build['installed_count'] == 50", "build['installed_count'] == 53"),
    ("build['total_nodes'] == 4955", "build['total_nodes'] == 5049"),
    ("native_paths=1914", "native_paths=1919"),
    ("installed_images=50", "installed_images=53"),
    ("len(authority_raw) == 115076", "len(authority_raw) == 115403"),
    ("len(authority['paths']) == 1914", "len(authority['paths']) == 1919"),
    ("inner['source_count'] == 1914", "inner['source_count'] == 1919"),
):
    replace(old, new, reason='actual 1919 source and construct counts')
replace("            '--release-format', 'auto']", "            '--release-format', 'auto', '--stop-after-cold']", reason='existing first-stage product option only')
replace("'original-full-cold-post-chain'", "'original-full-cold-only-chain'", count=2, reason='first-stage observation label')
replace("""    assert inner['source_pins_preserved'] and inner['native_product_construction_installation_and_rebuild']
    assert inner['installed_whole_source_rebuild_passed']
    assert inner['ordinary_release']['sha256'] == inner['installed_rebuild']['sha256']
    report['whole_cold_qualified'] = True
    report['ordinary_native_release_install_verify_rebuild_passed'] = True
    report['installed_rebuild_scope'] = 'Installed native tool reconstructs the same exported source with the same current B3/cold; independent rebuild from only installed source is a separate gate.'
    report['native_chain_summary'] = dict(phases=EXPECTED_PHASES, nodes=EXPECTED_NODES,
        cold=inner['cold'], generations=inner['generations'], source_count=inner['source_count'],
        ordinary_release=inner['ordinary_release'], installation=inner['installation'],
        installed_rebuild=inner['installed_rebuild'])""", """    assert 'source_pins_preserved' not in inner
    assert inner['qualification_scope'] == 'NATIVE_COLD_COMPILER_ONLY'
    assert inner['native_product_construction_installation_and_rebuild'] is False
    assert inner['installed_whole_source_rebuild_passed'] is False
    assert inner['production_activated'] is False and inner['whole_stack_rewritten_in_hia'] is False
    assert not any(name in inner for name in ('ordinary_release', 'installation', 'installed_rebuild', 'post_bootstrap'))
    scheduler_limits = dict(phase_workers=2, archive_workers=1,
        max_pending_archives=2, max_unsealed_phases=4)
    assert {key: inner['scheduler'][key] for key in scheduler_limits} == scheduler_limits
    assert 1 <= inner['scheduler']['peak_phase_workers'] <= 2
    assert inner['scheduler']['peak_archive_workers'] == 1
    assert 0 <= inner['scheduler']['peak_pending_archives'] <= 2
    assert 1 <= inner['scheduler']['peak_unsealed_phases'] <= 4
    report['whole_cold_qualified'] = True
    report['ordinary_native_release_install_verify_rebuild_passed'] = False
    report['native_chain_summary'] = dict(phases=EXPECTED_PHASES, nodes=EXPECTED_NODES,
        cold=inner['cold'], generations=inner['generations'], source_count=inner['source_count'],
        scheduler=inner['scheduler'], qualification_scope=inner['qualification_scope'])""", reason='accept only full cold, no later-stage result or qualification')

def segments(source):
    return {n.name: ast.get_source_segment(source, n) for n in ast.parse(source).body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef))}

original_functions, current_functions = segments(OLD), segments(text)
changed = [name for name in original_functions if original_functions[name] != current_functions[name]]
assert changed == ['capture', 'fetch_member_manifest', 'restore_original', 'admit_original_inputs'], changed
assert set(current_functions) - set(original_functions) == {'check_original_source_physical'}
tail = '\nfinally:\n    errors = []'
assert OLD[OLD.index(tail):] == text[text.index(tail):]
inverse = text
for edit in reversed(edits):
    assert inverse.count(edit['new']) == edit['count'], edit['reason']
    inverse = inverse.replace(edit['new'], edit['old'])
assert inverse == OLD
out = ROOT / 'observer'
out.mkdir(exist_ok=True)
(out / 'observe_native_cold_post.py').write_text(text)
(ROOT / 'EDITS.json').write_text(json.dumps(edits, indent=2, sort_keys=True) + '\n')
(ROOT / 'SOURCE.diff').write_text(''.join(difflib.unified_diff(OLD.splitlines(True), text.splitlines(True),
    fromfile='retained/observe_native_cold_post.py', tofile='candidate/observe_native_cold_post.py')))

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())

result = dict(schema='hepta.audit.full-cold-first-stage-source-preparation.v1', status='PASS',
    original=pin(OLD.encode()), candidate=pin(text.encode()), edits=len(edits),
    original_functions=len(original_functions), unchanged_functions=[n for n in original_functions if n not in changed],
    changed_functions=changed, added_function='check_original_source_physical',
    original_complete_finally_and_exit_bytes=len(OLD[OLD.index(tail):].encode()),
    entire_source_inverse_exact=True, product_source_changed=False, observer_executed=False,
    native_executed=False, cold_qualification=False, installation_executed=False,
    inner_limits=dict(native=180, cleanup=3, stage_observer=360, external_observer=660),
    phases=60, nodes=479890, phase_workers=2)
(ROOT / 'STATIC.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps(result, sort_keys=True))
