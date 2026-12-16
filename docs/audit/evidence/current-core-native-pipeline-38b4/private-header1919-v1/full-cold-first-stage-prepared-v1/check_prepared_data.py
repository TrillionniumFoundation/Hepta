"""Validate the prepared observer against retained bytes only; never run it."""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path
import stat
import time
import zipfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = Path('/tmp/runtime-private-header-construct1919-result-49852873575')
MEMBERS = ORIGINAL / 'readback-v1/members'
SOURCE = '352d4edc034859c31fc18eb33c47b36e7d79ee65'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def content_pin(raw):
    return {k: v for k, v in pin(raw).items() if k != 'git_blob'}

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def value(source, name):
    rows = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
            and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    assert len(rows) == 1, name
    return ast.literal_eval(rows[0].value)

def main():
    started = time.monotonic_ns()
    observer = (ROOT / 'observer/observe_native_cold_post.py').read_text()
    before = (ROOT / 'RETAINED_OBSERVER.py').read_text()
    edits = json.loads((ROOT / 'EDITS.json').read_bytes())
    reconstructed = observer
    for edit in reversed(edits):
        assert reconstructed.count(edit['new']) == edit['count']
        reconstructed = reconstructed.replace(edit['new'], edit['old'])
    assert reconstructed == before
    original = json.loads((MEMBERS / 'observation/RESULT.json').read_bytes())
    assert original['status'] == 'PASS' and original['source_head'] == value(observer, 'HEAD') == SOURCE
    assert original['source_tree'] == value(observer, 'TREE')
    assert original['source_before']['files'] == original['source_after']['files'] == value(observer, 'COUNT') == 11465
    assert original['source_before']['source_bytes'] == value(observer, 'SOURCE_BYTES') == 727659582
    for name, expected in value(observer, 'ORIGINAL_PINS').items():
        assert content_pin((MEMBERS / name).read_bytes()) == expected, name
    content = json.loads(gzip.decompress((MEMBERS / 'observation/SOURCE_BEFORE.json.gz').read_bytes()))
    assert content == json.loads(gzip.decompress((MEMBERS / 'observation/SOURCE_AFTER.json.gz').read_bytes()))
    assert len(content) == 11465 and sum(row['bytes'] for row in content) == 727659582
    by_path = {row['path']: row for row in content}

    manifest_raw = (ORIGINAL / 'readback-v1/MANIFEST.json').read_bytes()
    assert pin(manifest_raw) == value(observer, 'MANIFEST_PIN')
    manifest = json.loads(manifest_raw)
    assert manifest['archive'] == value(observer, 'ARTIFACT_PIN')
    assert manifest['member_count'] == value(observer, 'ARCHIVE_MEMBERS') == 2051
    assert manifest['expanded_bytes'] == value(observer, 'ARCHIVE_BYTES') == 466899580
    manifest_rows = {row['path']: row for row in manifest['members']}
    with zipfile.ZipFile(ORIGINAL / 'original.zip') as archive:
        infos = archive.infolist()
        assert len(infos) == len(manifest_rows) == 2051
        assert sum(info.file_size for info in infos) == 466899580
        for info in infos:
            row = manifest_rows[info.filename]
            assert set(row) == {'path', 'bytes', 'sha256', 'git_blob', 'mode', 'archive_mode', 'compressed_bytes', 'crc32'}
            assert (info.file_size, info.compress_size, info.CRC, info.external_attr >> 16) == (
                row['bytes'], row['compressed_bytes'], row['crc32'], row['archive_mode'])
            assert stat.S_ISREG(row['archive_mode']) and stat.S_IMODE(row['archive_mode']) == row['mode']
            assert row['mode'] in (0o400, 0o500, 0o644)
    # This check uses central metadata only. Two earlier complete original readers
    # provide all member CRC/SHA/Git receipts; no second product run is implied.

    selected = {'pin', 'encoded', 'read_json', 'check_original_source_physical'}
    nodes = [n for n in ast.parse(observer).body if isinstance(n, ast.FunctionDef) and n.name in selected]
    assert len(nodes) == 4
    namespace = {'hashlib': hashlib, 'json': json, 'gzip': gzip, 'Path': Path, 'stat': stat,
                 'COUNT': 11465, 'ORIGINAL_PRODUCT': Path(original['source']),
                 'RESTORED': Path('/data-only-original'), 'report': {}}
    physical_files = {str(namespace['RESTORED'] / 'observation' / (label + '_PHYSICAL.json.gz')):
                      (MEMBERS / 'observation' / (label + '_PHYSICAL.json.gz')).read_bytes()
                      for label in ('SOURCE_BEFORE', 'SOURCE_AFTER')}
    namespace['retain'] = lambda path: physical_files[str(path)]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<four-observer-pure-data-functions>', 'exec'), namespace)
    check = namespace['check_original_source_physical']
    check(original, content)
    accepted = copy.deepcopy(namespace['report']['original_source_physical_readback'])
    cases = []
    source_name = content[0]['path']
    original_physical = {key: json.loads(gzip.decompress(raw)) for key, raw in physical_files.items()}
    original_files = dict(physical_files)

    def rejects(name, mutate_snapshot=None, mutate_report=None, mutate_rows=None):
        candidate = copy.deepcopy(original)
        candidate_rows = copy.deepcopy(content)
        physical_files.clear()
        physical_files.update(original_files)
        if mutate_snapshot is not None:
            for key, label in (('source_before', 'SOURCE_BEFORE'), ('source_after', 'SOURCE_AFTER')):
                path = str(namespace['RESTORED'] / 'observation' / (label + '_PHYSICAL.json.gz'))
                snapshot = copy.deepcopy(original_physical[path])
                mutate_snapshot(snapshot, key)
                raw = encoded(snapshot)
                compressed = gzip.compress(raw, mtime=0)
                physical_files[path] = compressed
                declaration = candidate[key]['physical_source']
                declaration.update(content_pin(raw), compressed=content_pin(compressed))
        if mutate_report is not None:
            mutate_report(candidate)
        if mutate_rows is not None:
            mutate_rows(candidate_rows)
        try:
            check(candidate, candidate_rows)
        except (AssertionError, KeyError, ValueError):
            cases.append({'name': name, 'rejected': True})
        else:
            raise AssertionError('Accepted corrupted original data: ' + name)

    rejects('missing full-source physical row', lambda s, k: s.pop(source_name))
    rejects('boolean stamp field', lambda s, k: s[source_name].__setitem__(0, True))
    rejects('non-regular physical mode', lambda s, k: s[source_name].__setitem__(5, stat.S_IFDIR | 0o644))
    rejects('multiple file links', lambda s, k: s[source_name].__setitem__(7, 2))
    rejects('original after inode changed', lambda s, k: s[source_name].__setitem__(1, s[source_name][1] + (1 if k == 'source_after' else 0)))
    source_key = next(path for path in original['captured_inputs_before'] if Path(path).is_relative_to(namespace['ORIGINAL_PRODUCT']))
    rejects('captured original inode differs', mutate_report=lambda r: r['captured_inputs_before'][source_key]['physical_stamp'].__setitem__(1, r['captured_inputs_before'][source_key]['physical_stamp'][1] + 1))
    rejects('original physical declaration omitted', mutate_report=lambda r: r['source_before'].pop('physical_source'))
    physical_files.clear()
    physical_files.update(original_files)
    check(original, content)

    preparation = json.loads((MEMBERS / 'inputs/preparation/report.json').read_bytes())
    assert preparation['passed'] and preparation['base_commit'] == SOURCE
    assert preparation['changed_sources'] == preparation['changed_development_artifacts'] == []
    expected_profiles = {
        'ndu_construction_profile': 'current-base-ndu-v1',
        'source_phase_recipe_profile': 'current-source-length-frame-v1',
        'qualification_factory_profile': 'current-word-factory-v1',
        'reference_vm_profile': 'current-guarded-word-v1',
        'core_component_profile': 'current-budgeted-core-components-v1',
        'core_pipeline_profile': 'current-core-native-pipeline-v1',
        'private_header_profile': 'private-header-core-native-pipeline-v1',
    }
    assert {key: preparation[key] for key in expected_profiles} == expected_profiles
    build = json.loads((MEMBERS / 'build/qualification.json').read_bytes())
    exported = json.loads((MEMBERS / 'export/qualification.json').read_bytes())
    assert build['passed'] and exported['passed']
    assert build['source_head'] == exported['source_head'] == SOURCE
    assert build['source_count'] == exported['current_source_count'] == 1919
    assert build['installed_count'] == len(build['installed']) == 53
    assert len(build['stages']) == 7 and build['total_nodes'] == 5049
    assert exported['source_bytes'] == value(observer, 'NATIVE_SOURCE_BYTES') == 352285107
    assert [row['mode'] for row in exported['cases']] == [0, 1]

    support_raw = (ROOT / 'HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
    assert pin(support_raw)['git_blob'] == by_path['docs/HIA_SELFHOST_CORE_SUPPORT.json']['git_blob']
    support = json.loads(support_raw)
    cold = support['native_cold_qualification']
    assert cold['qualification_wall_limit_seconds'] == 180 and cold['cleanup_wall_limit_seconds'] == 3
    assert len(cold['phase_plan_catalog']) == 60 and sum(r['node_count'] for r in cold['phase_plan_catalog']) == 479890
    scheduler = dict(phase_workers=2, archive_workers=1, max_pending_archives=2, max_unsealed_phases=4)
    assert cold['scheduler'] == scheduler
    assert len(support['source_identity']['files']) == 1918
    post_raw = (ROOT / 'POST_PLAN.json').read_bytes()
    assert pin(post_raw)['git_blob'] == by_path['examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json']['git_blob']
    post = json.loads(post_raw)
    assert post['release_format'] == 'collection' and len(post['stages']) == 1
    assert sum(row['flags'] == 1 for row in post['publications']) == 9
    assert value(observer, 'STAGES') == (('full-cold', 360),)
    assert value(observer, 'AGGREGATE_OBSERVER_SECONDS') == 660
    assert "'--release-format', 'auto', '--stop-after-cold'" in observer
    product = Path('/tmp/runtime-private-header-construct1919-001/inputs/tools/hia_native_cold_chain.py').read_bytes()
    assert pin(product) == {'bytes': 40341, 'sha256': 'fb49df0f0c99de6b39368c4465fd937c7997cd16e18e93dec27d40459e7f11cb',
                            'git_blob': '2a173b1f21d6c168be659f4da62b59d543ada94e'}
    product_ast = ast.parse(product)
    main_node = next(n for n in product_ast.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    stop_nodes = [n for n in ast.walk(main_node) if isinstance(n, ast.If)
                  and ast.dump(n.test, include_attributes=False) == ast.dump(
                      ast.parse('args.stop_after_cold', mode='eval').body, include_attributes=False)]
    assert len(stop_nodes) == 1
    stop = stop_nodes[0]
    stop_fields = {k.arg for n in ast.walk(stop) if isinstance(n, ast.Call)
                   and ast.unparse(n.func) == 'report.update' for k in n.keywords}
    assert stop_fields == {'passed', 'qualification_scope', 'installed_whole_source_rebuild_passed',
                           'native_product_construction_installation_and_rebuild', 'remaining_scope'}
    assert any(isinstance(n, ast.Return) for n in stop.body)
    source_flag_lines = [n.lineno for n in ast.walk(main_node) if isinstance(n, ast.keyword) and n.arg == 'source_pins_preserved']
    assert len(source_flag_lines) == 1 and source_flag_lines[0] > stop.end_lineno
    assert any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'check_sources'
               and stop.lineno - 10 <= n.lineno < stop.lineno for n in ast.walk(main_node))
    peak_names = {'peak_phase_workers', 'peak_archive_workers', 'peak_pending_archives', 'peak_unsealed_phases'}
    assert peak_names <= {n.value for n in ast.walk(main_node) if isinstance(n, ast.Constant) and type(n.value) is str}
    assert "assert 'source_pins_preserved' not in inner" in observer
    assert "{key: inner['scheduler'][key] for key in scheduler_limits} == scheduler_limits" in observer
    result = {'schema': 'hepta.audit.full-cold-first-stage-prepared-data.v1', 'status': 'PASS',
              'observer': pin(observer.encode()), 'source': SOURCE,
              'original_physical_admission': accepted, 'negative_controls': cases,
              'original_artifact': manifest['archive'], 'original_members': 2051,
              'actual_source_files': 11465, 'actual_source_bytes': 727659582,
              'normal_profiles': expected_profiles, 'native_source_count': 1919,
              'contract_source_count': 1918, 'construct_stages': 7, 'construct_nodes': 5049,
              'installed_assets': 53, 'phases': 60, 'phase_nodes': 479890, 'scheduler': scheduler,
              'existing_product_entry': pin(product), 'post_plan_data_read_only': pin(post_raw),
              'existing_stop_after_cold_fields': sorted(stop_fields),
              'post_stage_only_source_pins_flag_line': source_flag_lines[0],
              'existing_stop_line': stop.lineno, 'scheduler_peak_fields_preserved': sorted(peak_names),
              'full_observer_executed': False, 'project_imports': False,
              'native_executed': False, 'cold_qualified': False, 'installation_executed': False,
              'elapsed_ns': time.monotonic_ns() - started}
    (ROOT / 'DATA_RESULT.json').write_bytes(encoded(result))
    print(json.dumps({'status': result['status'], 'original_physical_files': 11465,
                      'captured_original_sources': accepted['captured_sources'],
                      'rejections': len(cases), 'elapsed_ns': result['elapsed_ns']}, sort_keys=True))

if __name__ == '__main__':
    main()
