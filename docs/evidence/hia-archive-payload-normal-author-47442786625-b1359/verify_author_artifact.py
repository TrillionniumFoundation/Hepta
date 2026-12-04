"""Read the one completed A2 normal-author artifact; no product is executed."""
from pathlib import Path
import base64
import hashlib
import json
import re
import tarfile
import time


ROOT = Path(__file__).resolve().parent
MEMBERS = ROOT / 'members'
HEAD = 'abbe539b7883817b2f6478e22638dd673be6d41d'
TREE = 'ebf386d19841ae51e405b3e45b265696a30fb478'
REMOTE = '/home/runner/work/_temp/hia-archive-payload-source-authoring/'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_pin(raw):
    return {**pin(raw), 'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def document(name):
    return json.loads((MEMBERS / name).read_bytes())


def original_path(path):
    assert type(path) is str and path.startswith(REMOTE)
    name = path[len(REMOTE):]
    assert name and not name.startswith('/') and '..' not in Path(name).parts
    return name


def main():
    started = time.monotonic_ns()
    download = json.loads((ROOT / 'DOWNLOAD-READBACK.json').read_bytes())
    archive = (ROOT / 'ORIGINAL.zip').read_bytes()
    assert pin(archive) == {'bytes': 6706711, 'sha256': 'd4568311b17d3cac69d1b92e740ffb4db9af82e3b33b23de28f55c31e9646b9f'}
    assert download['head'] == HEAD and download['member_count'] == 249
    assert download['all_members_complete_crc_and_sha256_read'] is True
    assert download['expanded_bytes'] == 40215495
    inventory = {row['name']: row for row in download['members']}
    assert len(inventory) == 249
    reads = {}

    def read(name):
        raw = (MEMBERS / name).read_bytes()
        observed = pin(raw)
        assert observed == {key: inventory[name][key] for key in observed}
        reads[name] = observed
        return raw

    def doc(name):
        return json.loads(read(name))

    result = doc('native-source-authoring.json')
    source = doc('source-identity.json')
    outcomes = doc('ci-outcomes.json')
    preseed = doc('preseed/report.json')
    preparation = doc('preparation/report.json')
    custody = doc('original-roots/custody.json')
    assert source == {'head': HEAD, 'tree': TREE, 'tracked_status': ''}
    assert result['source'] == custody['source'] == source
    assert result['passed'] is preseed['passed'] is preparation['passed'] is True
    assert result['github_run_id'] == '47442786625' or result['github_run_id'] == 47442786625
    assert str(result['github_run_attempt']) == '1'
    assert result['changed_sources'] == preparation['changed_sources'] == [CONTRACT]
    assert result['changed_development_artifacts'] == preparation['changed_development_artifacts'] == []
    assert result['source_count'] == preparation['source_count'] == 1910
    assert result['phase_count'] == preparation['phase_count'] == 60
    assert result['qualification_nodes'] == preparation['qualification_nodes'] == 479882
    for record in (result, preseed, preparation, outcomes):
        assert record['whole_cold_qualified'] is False
        assert record['whole_native_delivery_qualified'] is False
    assert result['qualification_granted'] is outcomes['qualification_granted'] is False
    assert outcomes['expected_head'] == HEAD
    assert all(row == {'conclusion': 'success', 'outcome': 'success'} for row in outcomes['steps'].values())
    assert custody['historical_qualification_reused'] is preseed['historical_qualification_reused'] is False
    assert preparation['plan_regeneration_twice_exact'] is preparation['development_authoring'] is True
    assert preparation['frontend_vm_profile'] == 'inline-read-guarded-word-c2-v1'

    contract = read('authored/' + CONTRACT)
    native_stdout = read('preparation/native-contract-producer.stdout')
    log = (ROOT / 'JOB.log').read_bytes()
    assert git_pin(log) == {'bytes': 586488,
                           'sha256': 'dd98594b2e63cfa7601eaec0f30207dfdb951e3b895fcce173d70e353e76e708',
                           'git_blob': 'ccfb6a4d69d67a41c3203840517326e515261761'}
    matches = re.findall(rb'^\S+ HIA_NATIVE_AUTHORING_CONTRACT_PART (\d+)/(\d+) ([A-Za-z0-9+/=]+)$', log, re.M)
    assert len(matches) == 244
    assert [int(row[0]) for row in matches] == list(range(244))
    assert all(int(row[1]) == 244 for row in matches)
    log_contract = base64.b64decode(b''.join(row[2] for row in matches), validate=True)
    assert contract == native_stdout == log_contract == (ROOT / 'LOG-CONTRACT.json').read_bytes()
    assert git_pin(contract) == {'bytes': 373314,
                                'sha256': '5060f77a30084d26c5b48a696d5f3d3bbb1ca7003fd1832f3df68359cf2cfb3a',
                                'git_blob': 'ec48946e12a7c7e4467e308289c892e1f317adb6'}
    before_text = json.loads((ROOT / 'BEFORE-CONTRACT-CAPTURE.json').read_bytes())['content']
    before_contract, after_contract = json.loads(before_text), json.loads(contract)
    before_files, after_files = before_contract['source_identity']['files'], after_contract['source_identity']['files']
    assert len(before_files) == len(after_files) == 1909 and set(before_files) == set(after_files)
    changes = {name: {'before': before_files[name], 'after': after_files[name]}
               for name in before_files if before_files[name] != after_files[name]}
    assert changes == {'examples/hia_bootstrap/cold_master_archive.hepta': {
        'before': '3afc2d96297a65b45224f4aec37b196998afbc8c8cee5f610f8f85251919d253',
        'after': '34c643e5c0ffedaef1a4fbddb471d8297162de8f8cb232f8f901457dd72cf8c9'}}
    reconstructed = json.loads(before_text)
    reconstructed['source_identity']['files'] = after_files
    assert reconstructed == after_contract
    before_pins = doc('preparation/before-source-pins.json')
    after_pins = doc('preparation/after-source-pins.json')
    assert len(before_pins) == len(after_pins) == 1912 and set(before_pins) == set(after_pins)
    assert [key for key in before_pins if before_pins[key] != after_pins[key]] == [CONTRACT]
    assert before_pins[CONTRACT] == pin(before_text.encode()) and after_pins[CONTRACT] == pin(contract)
    manifest_raw = read('preparation/source-manifest.json')
    manifest = json.loads(manifest_raw)
    assert len(manifest) == 1910 and manifest.pop(CONTRACT) == pin(contract)['sha256']
    assert manifest == after_files
    manifest_wire = read('preparation/source-manifest.hiasxm')
    assert pin(manifest_wire) == preparation['source_manifest'] == result['source_manifest']
    assert preparation['source_authority'] == {'bytes': 115086, 'sha256': '6c78183b76f8e322552a43a31c5be2a3fa9cafd94ec64a939c06411d5e377e45'}
    required_checks = {'worker-native-authority-check', 'cold_report_admit-check',
                       'source_release_cold_admit-check', 'release-contract-check'}
    assert required_checks <= {row['label'] for row in preparation['calls']}

    roots = []
    assert len(custody['files']) == 7
    for row in custody['files']:
        raw = read('original-roots/' + row['name'])
        assert git_pin(raw) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert read('preseed/bootstrap/' + row['name']) == raw
        roots.append({'name': row['name'], **git_pin(raw)})
    assert pin(read('original-roots/original-roots.json')) == {
        key: preseed['initial_root_receipt'][key] for key in ('bytes', 'sha256')}
    for row in preseed['initial_roots']:
        assert pin(read(original_path(row['path']))) == {key: row[key] for key in ('bytes', 'sha256')}

    calls = []
    assert len(preseed['invocations']) == 53
    for index, row in enumerate(preseed['invocations']):
        assert row['returncode'] == 0
        assert type(row['wall_elapsed_ns']) is int and row['wall_elapsed_ns'] >= 0
        assert re.fullmatch(r'[A-Za-z0-9_-]+', row['label'])
        stem = f"preseed/calls/{index:03}-{row['label']}"
        for suffix, key in (('stdin', 'input'), ('stdout', 'stdout'), ('stderr', 'stderr')):
            assert pin(read(stem + '.' + suffix + '.bin')) == row[key]
        executable = original_path(row['executable'])
        assert pin(read(executable)) == row['executable_pin']
        calls.append({'sequence': index, 'label': row['label'], 'kind': 'original_preseed',
                      'returncode': row['returncode'], 'wall_elapsed_ns': row['wall_elapsed_ns'],
                      'complete_stdin_stdout_stderr_pins_match': True,
                      'original_executable_full_bytes_match': True})
    assert len(preparation['calls']) == 9
    for index, row in enumerate(preparation['calls']):
        assert row['returncode'] == 0
        assert type(row['wall_elapsed_ns']) is int and row['wall_elapsed_ns'] >= 0
        assert re.fullmatch(r'[A-Za-z0-9_-]+', row['label'])
        for stream in ('stdout', 'stderr'):
            assert pin(read('preparation/' + row['label'] + '.' + stream)) == row[stream]
        if row['label'] == 'native-contract-producer':
            assert pin(read('preparation/contract-producer-input.hiascg')) == row['input']
            assert pin(read(original_path(row['argv'][0]))) == {
                key: preparation['native_producer'][key] for key in ('bytes', 'sha256')}
        calls.append({'sequence': index, 'label': row['label'], 'kind': 'original_preparation',
                      'returncode': row['returncode'], 'wall_elapsed_ns': row['wall_elapsed_ns'],
                      'complete_stdout_stderr_pins_match': True})

    development = {}
    assert len(result['development_artifacts']) == 2
    for name, metadata in result['development_artifacts'].items():
        raw = read('development-artifacts/' + name)
        assert pin(raw) == before_pins[name] == after_pins[name]
        development[name] = git_pin(raw)
    tar_raw = read('authored-source.tar')
    with tarfile.open(MEMBERS / 'authored-source.tar', 'r') as archive_file:
        entries = archive_file.getmembers()
        assert len(entries) == 1 and entries[0].name == CONTRACT
        assert entries[0].isreg() and entries[0].mode == 0o644
        assert archive_file.extractfile(entries[0]).read() == contract
    control_log = read('archive-payload-source-controls.log').decode()
    assert len(re.findall(r'^test_.* \.\.\. ok$', control_log, re.M)) == 17
    assert 'Ran 17 tests in 0.843s\n\nOK\n' in control_log

    report = {
        'schema': 'hepta.hia.archive-payload-normal-author-original-readback.v1',
        'source': source, 'run': 47442786625, 'job': 145424555071, 'attempt': 1,
        'run_status': 'completed', 'run_conclusion': 'success',
        'artifact': {'id': 15899060714, 'name': 'hia-archive-payload-source-authoring-evidence',
                     **pin(archive), 'members': 249, 'expanded_bytes': 40215495,
                     'original_complete_crc_sha_readback': pin((ROOT / 'DOWNLOAD-READBACK.json').read_bytes())},
        'job_log': git_pin(log), 'three_way_complete_contract_bytes_equal': True,
        'ordered_log_parts': 244, 'contract': git_pin(contract),
        'old_contract': git_pin(before_text.encode()), 'only_source_identity_changes': changes,
        'all_other_contract_metadata_equal': True, 'source_identity_files': 1909,
        'manifest': pin(manifest_wire), 'manifest_json_projection': pin(manifest_raw),
        'manifest_source_count': 1910,
        'before_after_source_pins': {'files': 1912, 'only_changed': [CONTRACT]},
        'previous_seven_env_and_jobs_inputs_unchanged': True,
        'preseed_roots': roots, 'preseed_invocations': 53, 'preparation_calls': 9,
        'calls': calls, 'development_artifacts_unchanged': development,
        'phase_count': 60, 'qualification_nodes': 479882,
        'source_controls': {'count': 17, 'passed': 17, 'seconds_reported': 0.843,
                            'complete_log': pin(control_log.encode())},
        'original_reports': {name: reads[name] for name in [
            'native-source-authoring.json', 'preseed/report.json', 'preparation/report.json',
            'original-roots/custody.json', 'ci-outcomes.json']},
        'retained_member_readbacks': reads,
        'readback_observer': {'started_ns': started, 'ended_ns': time.monotonic_ns(),
                             'new_native_executions': 0, 'new_provider_calls': 0},
        'limits': [
            'This validates the one completed normal source-authoring episode and its complete captured bytes.',
            'All 53 original preseed and 9 preparation calls report returncode zero and their captured streams match.',
            'These reports do not contain 62 independent descendant ECHILD receipts; none are synthesized or inferred.',
            'The source-control and author result do not qualify the original native 180+3 cold gate or a delivery installation.',
            'Per-call elapsed fields are retained; their sum is not represented as complete economic cost or critical-path wall.',
        ],
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'historical_qualification_reused': False, 'complete_economic_cost': None,
    }
    destination = ROOT / 'VERIFIED-AUTHOR-READBACK.json'
    destination.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'report': git_pin(destination.read_bytes()), 'contract': report['contract'],
                      'three_way_equal': True, 'original_preseed_calls': 53,
                      'original_preparation_calls': 9, 'readback_members': len(reads),
                      'new_native_executions': 0, 'whole_cold_qualified': False}))


if __name__ == '__main__':
    main()
