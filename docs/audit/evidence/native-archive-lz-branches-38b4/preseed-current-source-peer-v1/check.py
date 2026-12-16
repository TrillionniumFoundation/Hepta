"""Read current preseed compatibility and restore original historical roots.

No source generation, project imports, native product or installed entry runs.
"""
from pathlib import Path
import ast
import copy
import hashlib
import io
import json
import os
import stat
import zipfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parent / 'root-vm-current-profile-001'
SOURCE = ROOT / 'source'
PRESEED = ROOT / 'preseed-inputs'
INPUTS = {}

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def read(p, expected=None):
    st = p.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    raw = p.read_bytes()
    assert stamp(st) == stamp(p.lstat())
    if expected is not None:
        assert all(pin(raw)[key] == value for key, value in expected.items() if key in pin(raw)), str(p)
    row = {'path': str(p), **pin(raw), 'physical': stamp(st)}
    assert str(p) not in INPUTS or INPUTS[str(p)] == row
    INPUTS[str(p)] = row
    return raw

def save(name, raw, mode=0o600):
    p = HERE / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(raw)
    p.chmod(mode)
    assert p.read_bytes() == raw
    return {'path': str(p), **pin(raw), 'mode': mode}

def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def assignments(raw):
    values = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                pass
    return values

def main():
    os.umask(0o077)
    observer_path = HERE / 'observe_native_construct_export.original.py'
    observer = read(observer_path)
    assert pin(observer)['git_blob'] == 'c29614ecd7974224a924f35195175255bf5c0419'
    definitions = assignments(observer)
    assert b"assert owner['helper_source_head'] == PREPARED_FROM" in observer
    assert b"assert prep['passed'] and prep['base_commit'] == PREPARED_FROM" in observer
    prepare = read(SOURCE / 'tools/hia_native_cold_prepare.py')
    preseed_author = read(SOURCE / 'tools/hia_native_cold_preseed.py')
    owner_helper = read(SOURCE / 'tools/hia_cold_owner_source_root.py')
    normal_construct = read(SOURCE / 'tools/hia_native_cold_construct.py')
    assert b'for name, expected in preseed["sources"].items():' in prepare
    assert b'assert pin((source / name).read_bytes()) == expected, ("changed preseed source", name)' in prepare
    assert b'for name, expected in seeds["sources"].items():' in normal_construct
    assert b'helper_source_head' not in prepare
    owner_constants = assignments(owner_helper)
    assert owner_constants['HISTORICAL_OWNER_PIN'] == (169691, 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6')
    assert b'require(identity(historical) == HISTORICAL_OWNER_PIN' in owner_helper
    raw = read(PRESEED / 'report.json', {'git_blob': '10b052516f05e558812e1f015930b4142d7c9c60'})
    original_raw = read(PRESEED / 'original-report.json', definitions['PRESEED_PIN'])
    transport_raw = read(PRESEED / 'READBACK.json')
    current, original, transport = (json.loads(b) for b in (raw, original_raw, transport_raw))
    assert current['passed'] and not current['target_or_successor_compiler_used']
    assert not current['whole_cold_qualified'] and not current['whole_native_delivery_qualified']
    assert not current['historical_qualification_reused']
    assert current['sources'] == original['sources'] == definitions['EXPECTED_SEED_SOURCES']
    assert len(current['sources']) == 16 and len(current['invocations']) == 61
    restored = copy.deepcopy(current)
    assert len(transport['locator_changes']) == 13
    for change in transport['locator_changes']:
        obj = restored
        for key in change['json_path'][:-1]:
            obj = obj[key]
        key = change['json_path'][-1]
        assert obj[key] == change['after']
        obj[key] = change['before']
    assert restored == original
    sources = []
    for name, expected in sorted(current['sources'].items()):
        body = read(SOURCE / name, expected)
        sources.append({'path': name, 'expected': expected, 'actual': pin(body), 'equal': True})
    roots = []
    assert len(current['initial_roots']) == 7 and len(current['products']) == 6
    for row in [*current['initial_roots'], *current['products'].values()]:
        body = read(Path(row['path']), row)
        roots.append({'path': row['path'], 'name': row.get('name', Path(row['path']).name), **pin(body)})
    author_inputs = dict(current['current_root_derivations']['hia-cold-process-owner']['authoring_inputs'])
    driver_author = current['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    author_inputs['tools/generate_hia_cold_qualification_driver.py'] = driver_author
    for name, expected in author_inputs.items():
        read(SOURCE / name, expected)
    old_owner_head = current['current_root_derivations']['hia-cold-process-owner']['helper_source_head']
    assert old_owner_head == '27cf72205df9af0c740f13c1f54acc078ee2b0df'
    sync_raw = read(BASE / 'assembly-normal-author-sync-001/READBACK.json', {'git_blob': 'd200376d1cc2a7aac0d30edcadbedec99de3f759'})
    sync = json.loads(sync_raw)
    bulk_author = read(BASE / 'assembly-normal-author-sync-001/source/tools/generate_hia_seed_front_bulk.py', {'git_blob': 'bd71df0b1a9f0bc88385727d67d2cc0e59c41cfc'})
    modules = assignments(bulk_author)['MODULES']
    output_scope = {'tools/generate_hia_core_admission.py', 'tools/generate_hia_seed_front_bulk.py',
                    'examples/hia_bootstrap/core_admission.hepta', 'examples/hia_bootstrap/seed_front_bulk/source_map.json'}
    output_scope.update('examples/hia_bootstrap/seed_front_bulk/' + rel for rel in modules)
    assert not set(current['sources']).intersection(output_scope)
    assert not sync['scalar_fast_path_included'] and sync['bulk']['whole_hia_byte_equal']
    archive_path = BASE / 'construct-original-recovery-001/original.zip'
    archive_raw = read(archive_path, {'git_blob': 'a5cb7020a2b63c638f0abf73f8f0a3f36d24d1ac'})
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as outer:
        normal_raw = outer.read('inputs/public/normal/actions-original.zip')
    expected_zip = definitions['PUBLIC_INPUTS']['normal/actions-original.zip']
    assert pin(normal_raw) == {k: expected_zip[k] for k in pin(normal_raw)}
    historical = {row['name']: row for row in original['historical_bootstrap_inputs']}
    historical_rows, receipt_changes = [], []
    with zipfile.ZipFile(io.BytesIO(normal_raw)) as inner:
        assert len(inner.infolist()) == definitions['NORMAL_ARCHIVE_MEMBER_COUNT'] == 343
        receipt_raw = inner.read('inputs/root-transport-locators.json')
        assert pin(receipt_raw)['bytes'] == original['initial_root_receipt']['bytes']
        assert pin(receipt_raw)['sha256'] == original['initial_root_receipt']['sha256']
        original_receipt = json.loads(receipt_raw)
        receipt = copy.deepcopy(original_receipt)
        assert [r['name'] for r in receipt['bootstrap']] == list(assignments(preseed_author)['ROOT_NAMES'])
        for row in receipt['bootstrap']:
            name = row['name']
            body = inner.read('fresh-preseed/bootstrap/' + name)
            assert {k: pin(body)[k] for k in ('bytes', 'sha256')} == {k: historical[name][k] for k in ('bytes', 'sha256')}
            assert {k: row[k] for k in ('bytes', 'sha256')} == {k: historical[name][k] for k in ('bytes', 'sha256')}
            saved = save('historical-roots/' + name, body, mode=0o500)
            historical_rows.append({'name': name, 'member': 'fresh-preseed/bootstrap/' + name, **saved})
            receipt_changes.append({'name': name, 'before': row['path'], 'after': saved['path']})
            row['path'] = saved['path']
    check = copy.deepcopy(receipt)
    for row, change in zip(check['bootstrap'], receipt_changes):
        assert row['name'] == change['name'] and row['path'] == change['after']
        row['path'] = change['before']
    assert check == original_receipt
    old_receipt = save('original-root-transport-locators.json', receipt_raw)
    new_receipt = save('root-transport-locators.json', encode(receipt))
    for path, observed in list(INPUTS.items()):
        p = Path(path)
        assert stamp(p.lstat()) == observed['physical']
        assert pin(p.read_bytes()) == {k: observed[k] for k in pin(b'')}
    report = {
        'schema': 'hepta.preseed-current-source-binding.peer.v1',
        'status': 'PREPARE_INPUTS_COMPATIBLE_CONSTRUCT_REQUIRES_CURRENT_PRESEED',
        'current_sources_all_16_exact': sources, 'current_13_products_full_bytes': roots,
        'current_report': pin(raw), 'original_report': pin(original_raw),
        'all_13_locator_changes_inverse_equal_original_json': True,
        'synchronized_author_possible_outputs': sorted(output_scope), 'preseed_source_intersection': [],
        'prepare_input_acceptance': 'Existing report and 13 products may be consumed as immutable historical inputs while the 16 exact source pins and actual producer bytes continue to match. This is not preseed regeneration or qualification for the new source.',
        'construct_binding_blocker': {'old_helper_source_head': old_owner_head,
            'original_observer': pin(observer),
            'required_equalities': ['owner.helper_source_head == PREPARED_FROM', 'prep.base_commit == PREPARED_FROM'],
            'meaning': 'A preparation at a new source HEAD cannot be joined to the old owner derivation through the unchanged complete construct observer. Run the ordinary fresh preseed from the selected new committed source; do not edit old report tags.'},
        'historical_root_constraint': {'required_owner': list(owner_constants['HISTORICAL_OWNER_PIN']),
            'current_preseed_owner_is_historical_input': False,
            'reason': 'The current preseed directory contains derived owner 171178 bytes; fresh derivation requires the original historical owner 169691 bytes.'},
        'recovered_normal_zip': pin(normal_raw), 'original_root_receipt': old_receipt,
        'root_locator_receipt': new_receipt, 'root_locator_changes': receipt_changes,
        'all_seven_locator_changes_inverse_equal_original_json': True, 'historical_roots': historical_rows,
        'minimal_normal_commands_not_executed': [
            ['python', '-B', '-m', 'tools.hia_native_cold_preseed', '--source', '<selected-new-committed-source>',
             '--output', '<fresh-empty-preseed-output>', '--root-receipt', new_receipt['path']],
            ['python', '-B', '-m', 'tools.hia_native_cold_prepare', '--source', '<same-selected-source>',
             '--base', '<actual-selected-HEAD>', '--preseed', '<fresh-preseed-output>', '--output', '<fresh-empty-prepare-output>',
             '--ndu-profile', 'current-composition-ndu-v1', '--source-phase-profile', 'current-source-length-frame-v1',
             '--qualification-factory-profile', 'current-word-factory-v1', '--reference-vm-profile', 'current-guarded-word-v1']],
        'normal_scope': 'The existing preseed CLI has no selected-role continuation: retain its ordinary 61-invocation/16-source/six-product inventory and fresh current driver+owner derivation, with the original owners and per-call limits. Consume actual new receipts, then ordinary prepare/packaging/fixed-source gates; unchanged artifact bytes do not replace current provenance.',
        'all_read_inputs_physical_and_bytes_unchanged': True,
        'inputs': sorted(INPUTS.values(), key=lambda r: r['path']),
        'native_calls': 0, 'source_generation_calls': 0, 'installed_entry_executed': False,
        'historical_qualification_reused': False, 'whole_cold_qualified': False}
    result = save('READBACK.json', encode(report))
    print(json.dumps({'result': result, 'sources': len(sources), 'products': len(roots),
                      'historical_roots': len(historical_rows), 'root_receipt': new_receipt,
                      'status': report['status']}, sort_keys=True))

if __name__ == '__main__':
    main()
