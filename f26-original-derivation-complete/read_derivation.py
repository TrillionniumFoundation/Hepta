"""Independently bind original F26 derivation bytes. Never execute an artifact."""
from pathlib import Path
import base64
import hashlib
import io
import json
import struct
import sys
import tarfile
import time
import zipfile

sys.dont_write_bytecode = True
from decode_cold_receipts import decode_owner, source_manifest

ROOT = Path(__file__).resolve().parent
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
SOURCE = '/home/runner/work/Hepta/Hepta'
OUTPUT = '/home/runner/work/_temp/hia-native-source-derivation/'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def smallpin(raw):
    return {key: value for key, value in pin(raw).items() if key != 'git_blob'}


def load(path):
    return json.loads((ROOT/path).read_bytes())


def validate_git_tree(obj):
    assert not obj['truncated']
    rows = obj['tree']
    assert len({r['path'] for r in rows}) == len(rows)
    groups = {}
    expected = {'': obj['sha']}
    for row in rows:
        parent, unused, name = row['path'].rpartition('/')
        assert name and row['type'] in ('blob', 'tree')
        groups.setdefault(parent, []).append((name, row))
        if row['type'] == 'tree':
            expected[row['path']] = row['sha']
    for parent, group in groups.items():
        group.sort(key=lambda item: (item[0] + ('/' if item[1]['type'] == 'tree' else '')).encode())
        raw = b''.join((row['mode'].lstrip('0')+' '+name).encode()+b'\0'+bytes.fromhex(row['sha'])
                       for name, row in group)
        actual = hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert actual == expected[parent], (parent, actual, expected[parent])
    return len(groups)


def identity(value):
    assert value == {'head': HEAD, 'tree': TREE, 'tracked_status': ''}, value


def main():
    start = time.monotonic_ns()
    assert pin((ROOT/'generate_hia_cold_replay_owner.py').read_bytes())['git_blob'] == '37283df71cac4ed842bd8545f56c7ee159452094'
    assert pin((ROOT/'hia_native_cold_construct.py').read_bytes())['git_blob'] == '952e3022e13613439926a1a5dc3a9c1a9ff4321e'
    trees = load('native-original-trees.json')
    extra = load('native-extra-trees.json')
    tree_count = sum(validate_git_tree(obj) for obj in trees.values())
    assert trees['root']['sha'] == TREE
    git = {}
    for prefix, obj in trees.items():
        if prefix != 'root':
            assert git[prefix]['sha'] == obj['sha'], prefix
        for row in obj['tree']:
            path = (prefix+'/' if prefix != 'root' else '')+row['path']
            if path in git:
                assert git[path] == row
            git[path] = row
    for prefix, obj in extra.items():
        assert git[prefix]['sha'] == obj['sha']
        tree_count += validate_git_tree(obj)
        for row in obj['tree']:
            path = prefix+'/'+row['path']
            if path in git:
                assert git[path]['sha'] == row['sha'] and git[path]['mode'] == row['mode']
            git[path] = row
    native = load('frozen-native-tree.json')
    assert native['sha'] == git['native']['sha']
    tree_count += validate_git_tree(native)
    for row in native['tree']:
        git['native/'+row['path']] = row

    inventories = {kind: {r['path']: r for r in load(kind+'/all-raw-members.json')}
                   for kind in ('delivery', 'evidence')}
    evidence = zipfile.ZipFile(ROOT/'evidence.zip')
    delivery = zipfile.ZipFile(ROOT/'delivery.zip')
    original_readback = {kind: load(kind+'/full-readback.json') for kind in inventories}
    for kind, obj in original_readback.items():
        assert obj['passed'] and obj['all_raw_member_bytes_crc_sha_git_verified']
        assert obj['member_count'] == len(inventories[kind])
        assert obj['raw_bytes'] == sum(r['bytes'] for r in inventories[kind].values())

    selected_reads = {}

    def read(name, kind='evidence'):
        raw = (evidence if kind == 'evidence' else delivery).read(name)
        actual = pin(raw)
        row = inventories[kind][name]
        assert all(actual[key] == row[key] for key in actual), (kind, name)
        selected_reads[kind+'/'+name] = actual
        return raw

    reports = {name: json.loads(read(name)) for name in (
        'authoring/report.json', 'bootstrap.export.json', 'build/qualification.json',
        'frontend/qualification.json', 'preparation/report.json', 'preseed/report.json')}
    assert all(value['passed'] is True for value in reports.values())
    for name in ('authoring/report.json', 'bootstrap.export.json', 'frontend/qualification.json'):
        identity(reports[name]['source_before'])
        identity(reports[name]['source_after'])
    identity(json.loads(read('source-identity.json')))

    captured = json.loads(read('source-input/report.json'))
    identity(captured['source_before']); identity(captured['source_after'])
    assert captured['all_git_blob_and_descriptor_bytes_verified'] is True
    source_raw = read('source-input/source-manifest.hiasxm')
    assert smallpin(source_raw) == captured['manifest']
    sources = source_manifest(source_raw)
    assert len(sources) == len(captured['files']) == 1897
    assert list(sources) == [r['path'] for r in captured['files']]
    for row in captured['files']:
        expected = git[row['path']]
        assert (row['git_blob'], row['git_mode'], row['bytes']) == (expected['sha'], expected['mode'], expected['size'])
        assert sources[row['path']] == {'bytes': row['bytes'], 'sha256': row['sha256']}
    authority_raw = (ROOT/'frozen-native-authority.json').read_bytes()
    authority = json.loads(authority_raw)
    assert pin(authority_raw)['git_blob'] == git['docs/HIA_NATIVE_SOURCE_AUTHORITY.json']['sha']
    assert smallpin(authority_raw) == captured['authority']
    assert authority['schema'] == 'hepta.hia.native-source-authority.v1'
    assert authority['paths'] == list(sources)
    assert source_raw == (ROOT/'same-head-formal-source-manifest.hiasxm').read_bytes()
    assert source_raw == read('preparation/source-manifest.hiasxm') == read('build/toolchain/source.manifest.hiasxm')
    prep = reports['preparation/report.json']
    assert prep['base_commit'] == HEAD and prep['source_count'] == 1897
    assert prep['source_manifest'] == captured['manifest']
    assert prep['source_authority'] == captured['authority']
    assert prep['phase_count'] == 60 and prep['qualification_nodes'] == 479882
    assert prep['changed_sources'] == [] and prep['plan_regeneration_twice_exact'] is True
    before, after = (json.loads(read('preparation/'+which+'-source-pins.json')) for which in ('before', 'after'))
    assert len(before) == len(after) == 1899 and set(before) == set(after)
    assert {k: before[k] for k in sources} == {k: after[k] for k in sources} == sources
    assert json.loads(read('preparation/source-manifest.json')) == {k: r['sha256'] for k, r in sources.items()}
    development = {}
    assert set(before)-set(sources) == set(prep['development_plan_artifacts'])
    for path, row in prep['development_plan_artifacts'].items():
        member = 'preparation/development-plans/'+path
        raw = read(member)
        assert row['path'] == OUTPUT+member
        assert smallpin(raw) == {'bytes': row['bytes'], 'sha256': row['sha256']} == after[path]
        development[path] = {'raw_member': member, 'actual_original_bytes': pin(raw),
                             'before_pin': before[path], 'after_pin': after[path]}
    assert set(prep['changed_development_artifacts']) == set(development)
    assert len(prep['calls']) == 9
    for call in prep['calls']:
        assert call['returncode'] == 0
        for stream in ('stdout', 'stderr'):
            assert smallpin(read('preparation/'+call['label']+'.'+stream)) == call[stream]
    contract_raw = read('preparation/native-contract-producer.stdout')
    assert smallpin(contract_raw) == prep['native_contract'] == sources['docs/HIA_SELFHOST_CORE_SUPPORT.json']
    assert pin(contract_raw)['git_blob'] == git['docs/HIA_SELFHOST_CORE_SUPPORT.json']['sha']
    contract = json.loads(contract_raw)
    contract_files = contract['source_identity']['files']
    assert len(contract_files) == 1896
    assert contract_files == {name: row['sha256'] for name, row in sources.items()
                              if name != 'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
    producer = prep['native_producer']
    assert smallpin(read(producer['path'].removeprefix(OUTPUT))) == {k: producer[k] for k in ('bytes', 'sha256')}

    seeds = reports['preseed/report.json']
    assert len(seeds['invocations']) == 53 and len(seeds['sources']) == 14
    for name, row in seeds['sources'].items():
        assert row == sources[name]
    for index, call in enumerate(seeds['invocations']):
        assert call['returncode'] == 0
        for stream, report_key in (('stdin', 'input'), ('stdout', 'stdout'), ('stderr', 'stderr')):
            member = f"preseed/calls/{index:03d}-{call['label']}.{stream}.bin"
            assert smallpin(read(member)) == call[report_key]
        executable = call['executable'].removeprefix(OUTPUT)
        assert executable != call['executable']
        assert smallpin(read(executable)) == call['executable_pin']

    build = reports['build/qualification.json']
    owner_raw = read('build/toolchain/process-owner.receipt')
    owner = decode_owner(owner_raw)
    assert owner['status'] == 0 and owner['leader_exit'] == 0
    assert smallpin(owner_raw) == build['owner_receipt']
    assert owner['nested_elapsed_ns'] == build['native_nested_ns']
    assert owner['cleanup_elapsed_ns'] == build['native_cleanup_ns']
    assert build['native_qualification_limit_seconds'] == 180
    assert build['native_cleanup_limit_seconds'] == 3
    assert build['returncode'] == 0 and build['source_head'] == HEAD
    assert build['source_count'] == 1897 and build['installed_count'] == 47
    assert build['current_source_hashes_preserved'] is True
    assert build['no_python_or_host_compiler_descendant'] is True
    stdout = read('build/stdout.bin')
    assert stdout == read('build/toolchain/build.receipt') and len(stdout) == 128
    assert stdout[:8] == b'HIATBOK1'
    assert smallpin(stdout) == build['stdout'] and stdout.hex() == build['stdout_hex']
    assert not read('build/stderr.bin')
    tool_raw = read('build/toolchain/toolchain.manifest.hiasxm')
    tools = source_manifest(tool_raw)
    assert len(tools) == 47 and smallpin(tool_raw) == build['tool_manifest']
    assert struct.unpack_from('<7Q', stdout, 8) == (1, 7, 1897, 47, len(source_raw), len(tool_raw), 0)
    assert stdout[64:96] == hashlib.sha256(source_raw).digest()
    assert stdout[96:128] == hashlib.sha256(tool_raw).digest()
    for name, row in build['installed'].items():
        assert smallpin(read('build/toolchain/'+name)) == row
    assert set(build['installed']) == set(tools)
    assert build['installed'] == tools
    plan = json.loads(read('preparation/development-plans/examples/hia_bootstrap/cold_build_plans/build-plan.json'))
    assert len(plan['stages']) == len(build['stages']) == 7 and plan['maximum_stage_imports'] <= 64
    stage_details = []
    for stage, original in zip(build['stages'], plan['stages']):
        ordinal = stage['id']
        assert original['id'] == ordinal and original['nodes'] == stage['nodes']
        assert original['name'] == stage['name'] and original['plan_sha256'] == stage['plan_sha256']
        name = f"examples/hia_bootstrap/cold_build_plans/{ordinal:02d}-{stage['name']}.hiacases"
        assert sources[name] == {'bytes': original['plan_bytes'], 'sha256': original['plan_sha256']}
        response = load(f"original-plan-git/{ordinal:02d}-{stage['name']}.json")
        assert response['encoding'] == 'base64' and response['sha'] == git[name]['sha']
        encoded = ''.join(response['content'].splitlines())
        plan_raw = base64.b64decode(encoded, validate=True)
        assert pin(plan_raw)['git_blob'] == response['sha']
        assert smallpin(plan_raw) == sources[name]
        assert plan_raw[:8] == b'HIAQPL01'
        assert struct.unpack_from('<Q', plan_raw, 8)[0] == stage['nodes']
        receipt = read(f'build/toolchain/build-evidence/s{ordinal}/driver.receipt')
        journal_name = f'build/toolchain/build-evidence/s{ordinal}/evidence.hiaqj'
        journal = read(journal_name)
        assert smallpin(receipt) == stage['receipt'] and smallpin(journal) == stage['journal']
        assert len(receipt) == 64 and receipt[:8] == b'HIAQOK01'
        assert struct.unpack_from('<3Q', receipt, 8) == (stage['nodes'], original['plan_bytes'], len(journal))
        assert receipt[32:] == hashlib.sha256(journal).digest()
        stage_details.append({'id': ordinal, 'name': stage['name'], 'nodes': stage['nodes'],
                              'plan_input_captured_original_pin': sources[name],
                              'plan_input_frozen_git_blob': git[name]['sha'],
                              'complete_frozen_git_plan_bytes': pin(plan_raw),
                              'plan_bytes_origin': 'Exact frozen F26 Git blob via base64; not regenerated and not claimed as an additional original Actions artifact member.',
                              'original_receipt': pin(receipt), 'complete_original_journal': pin(journal),
                              'all_raw_journal_bytes_read': True,
                              'journal_semantic_records_not_replayed_or_independently_decoded': True})
    assert sum(row['nodes'] for row in stage_details) == build['total_nodes'] == 4852

    manifest = json.loads(read('delivery-manifest.json', 'delivery'))
    identity(manifest['source'])
    assert manifest['whole_cold_qualified'] is False and manifest['whole_native_delivery_qualified'] is False
    assert manifest['source_derivation_only'] is True
    tar_raw = read('delivery.tar', 'delivery')
    assert smallpin(tar_raw) == manifest['archive']
    delivery_rows, changes = [], []
    with tarfile.open(fileobj=io.BytesIO(tar_raw), mode='r:') as archive:
        members = archive.getmembers()
        assert len(members) == 13 and all(m.isfile() for m in members)
        assert {m.name for m in members} == set(manifest['files'])
        for member in members:
            raw = archive.extractfile(member).read()
            row = manifest['files'][member.name]
            assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
            assert member.mode == row['mode']
            expected = git[member.name]
            assert row['git_mode'] == expected['mode']
            changed = row['git_blob'] != expected['sha']
            if changed:
                changes.append({'path': member.name, 'before_blob': expected['sha'], 'before_bytes': expected['size'],
                                'after_blob': row['git_blob'], 'after_bytes': len(raw)})
            delivery_rows.append({'path': member.name, **row, 'equals_frozen_f26_blob': not changed})
    assert {r['path'] for r in changes} == {'native/bootstrap/linux-x86_64/manifest.json',
                                          'native/frontend/linux-x86_64/manifest.json'}
    for name, report_pin in manifest['reports'].items():
        assert smallpin(read(name)) == report_pin
    assert set(manifest['reports']) == set(reports)
    elapsed = time.monotonic_ns()-start
    report = {
        'schema': 'hepta.f26.original-derivation-independent-root-binding.v1',
        'passed': True, 'source_head': HEAD, 'source_tree': TREE,
        'run_id': 47348539893, 'job_id': 145094542134,
        'all_raw_original_artifact_readback': original_readback,
        'original_reports': {name: selected_reads['evidence/'+name] for name in reports},
        'complete_git_subtrees_recomputed': tree_count,
        'native_source_count': 1897, 'native_source_bytes': sum(r['bytes'] for r in sources.values()),
        'source_manifest': pin(source_raw), 'source_authority': pin(authority_raw),
        'all_1897_capture_git_blobs_modes_sizes_bound_to_frozen_tree': True,
        'all_1897_input_manifest_bytes_equal_preparation_construction_and_original_formal': True,
        'native_contract': pin(contract_raw), 'native_contract_1896_source_map_plus_self_exact': True,
        'preparation_validation_pin_count': 1899, 'unchanged_native_pins': 1897,
        'current_original_development_plan_preservation': development,
        'historical_D21_missing_original_development_plans_not_repaired_retroactively': True,
        'preseed_original_invocations': 53, 'preseed_complete_stdin_stdout_stderr_streams_bound': 159,
        'preparation_original_calls_and_both_streams_bound': 9,
        'build_owner': owner, 'construction_outer_wall_elapsed_ns': build['wall_elapsed_ns'],
        'construction_observer_budget_seconds': 360,
        'installed_tool_count': 47, 'installed_all_complete_bytes_match_native_tool_manifest': True,
        'original_stage_count': 7, 'original_construction_nodes': 4852, 'stages': stage_details,
        'delivery_archive': pin(tar_raw), 'delivery_files': delivery_rows,
        'only_changes_from_frozen_f26': changes,
        'complete_selected_byte_reads': selected_reads,
        'scope': 'Original source derivation and seven-stage construction only; not the sixty-phase full cold gate.',
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'source_qualification_catalog_60_phases_479882_nodes_is_not_execution_of_that_gate': True,
        'native_artifacts_executed_by_this_reader': False, 'product_refs_published': False,
        'elapsed_ns': elapsed}
    (ROOT/'independent-binding-report.json').write_text(json.dumps(report, sort_keys=True, indent=2)+'\n')
    print(json.dumps({'passed': True, 'native_sources': 1897, 'stages': 7, 'nodes': 4852,
                      'delivery_inputs': 13, 'changed_manifests': 2,
                      'nested_ns': owner['nested_elapsed_ns'], 'cleanup_ns': owner['cleanup_elapsed_ns'],
                      'actual_selected_complete_reads': len(selected_reads), 'elapsed_ns': elapsed}))


if __name__ == '__main__':
    main()
