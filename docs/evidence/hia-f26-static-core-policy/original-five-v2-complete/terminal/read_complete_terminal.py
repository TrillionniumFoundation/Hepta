#!/usr/bin/env python3
"""Read existing original-five evidence only; never import or execute product code."""
import ast
import hashlib
import json
from pathlib import Path
import re
import time
import yaml

HERE = Path(__file__).resolve().parent
IDENTITY = HERE.parent / 'identity'
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
JOB = '1a241a2b71a-e37d-a291'
BASE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1'
OUT = BASE + '/original-five-steps-v2'
BEGIN = time.monotonic_ns()


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def read(name):
    return (HERE / name).read_bytes()


def data(name, *, error=False):
    obj = json.loads(read(name))
    if 'status' in obj:
        assert obj['status'] == 'fulfilled', name
        obj = obj['value']
    if not error:
        assert obj.get('isError') is False, (name, obj.get('isError'))
    blocks = [x['text'] for x in obj['content'] if x['type'] == 'text']
    assert len(blocks) == 1, name
    return json.loads(blocks[0])


def files(name):
    obj = data(name)
    assert obj['truncated'] is False
    rows = obj['files']
    assert len({x['path'] for x in rows}) == len(rows)
    by_name = {}
    for row in rows:
        raw = row['text'].encode('utf-8')
        assert row['eof'] is True and row['version']
        assert row['size'] == len(raw)
        assert row['sha256'] == hashlib.sha256(raw).hexdigest()
        name = Path(row['path']).name
        assert name not in by_name
        by_name[name] = (raw, row)
    return by_name


actual = files('terminal-12-raw.json')
assert set(actual) == {'result.json', 'request.json'} | {
    f'step-{step}.{stream}' for step in range(7, 12) for stream in ('stdout', 'stderr')}
result = json.loads(actual['result.json'][0])
request = json.loads(actual['request.json'][0])
assert result['source_head'] == request['source_head'] == HEAD
assert result['source_tree'] == request['source_tree'] == TREE
for flag in ('all_8602_source_files_unchanged', 'all_five_frozen_commands_passed',
             'cold_and_index_unchanged', 'complete', 'source_git_clean', 'source_head_unchanged'):
    assert result[flag] is True, flag
assert result['whole_original_ci_qualified'] is False
assert result['whole_worker_qualified'] is False
assert request['diagnostic_outer_seconds'] == 3600
assert request['original_cold_qualification_seconds'] == 180
assert request['original_cold_cleanup_seconds'] == 3
assert request['original_individual_step_timeout_minutes'] is None
assert request['historical_qualification_reused'] is False
assert request['new_isolated_fresh_cold'] is True
assert request['source_path'] == BASE + '/frozen-source'
assert 'TMPDIR' not in request['environment']
assert request['environment']['PATH'] == BASE + '/package-venv-v1/bin:/usr/bin:/bin'
assert type(result['elapsed_ns']) is int and 0 < result['elapsed_ns'] < 3600 * 10**9
assert result['elapsed_ns'] == 2244337528817

driver_raw = read('run_original_five_v2.py')
old_driver_raw = read('previous-output-only-driver.py')
assert pin(driver_raw)['git_blob'] == '2846a104239becbf3eb1ba806b37ce7f903e0a17'
assert pin(old_driver_raw)['git_blob'] == '3970fa203bac4059d36332f4923355300cd7c254'
old_line = b"OUT = BASE / 'original-five-steps-v1'"
new_line = b"OUT = BASE / 'original-five-steps-v2'"
assert old_driver_raw.count(old_line) == driver_raw.count(new_line) == 1
assert driver_raw.replace(new_line, old_line) == old_driver_raw
driver_file = files('actual-driver-raw.json')
assert len(driver_file) == 1
assert driver_file['run_original_five_v2.py'][0] == driver_raw
module = ast.parse(driver_raw)
spec = ast.literal_eval(next(n.value for n in module.body if isinstance(n, ast.Assign)
                            and any(isinstance(t, ast.Name) and t.id == 'SPEC' for t in n.targets)))
assert [row['ci_step'] for row in spec['rows']] == list(range(7, 12))
assert request['workflow'] == {k: v for k, v in spec.items() if k != 'rows'}
workflow_raw = read('original-workflow.yml')
assert pin(workflow_raw)['git_blob'] == spec['workflow_git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
assert pin(workflow_raw)['sha256'] == spec['workflow_sha256']
workflow = yaml.safe_load(workflow_raw)
scripts = files('original-scripts-raw.json')
assert set(scripts) == {f'step-{n}.sh' for n in range(7, 12)}
assert len(result['steps']) == len(request['steps']) == len(spec['rows']) == 5
step_rows = []
last_end = request['started_ns']
for recorded, requested, declared in zip(result['steps'], request['steps'], spec['rows']):
    number = declared['ci_step']
    expected = {key: value for key, value in declared.items() if key != 'script'}
    assert requested == expected
    for key, value in expected.items():
        assert recorded[key] == value, (number, key)
    script = scripts[f'step-{number}.sh'][0]
    assert script == declared['script'].encode('utf-8')
    original_step = workflow['jobs']['native']['steps'][declared['yaml_step_zero_based']]
    assert script == original_step['run'].encode('utf-8')
    assert original_step.get('timeout-minutes') == declared['step_timeout_minutes'] is None
    assert hashlib.sha256(script).hexdigest() == declared['script_sha256']
    assert recorded['command'] == ['/bin/bash', '--noprofile', '--norc', '-e', '-o', 'pipefail',
                                   OUT + f'/step-{number}.sh']
    assert recorded['status'] == 'SUCCESS' and recorded['returncode'] == 0
    assert recorded['source_git_clean'] is recorded['source_head_unchanged'] is True
    assert all(type(recorded[k]) is int for k in ('started_ns', 'completed_ns', 'elapsed_ns'))
    assert last_end <= recorded['started_ns'] <= recorded['completed_ns']
    assert 0 < recorded['elapsed_ns'] < 3600 * 10**9
    last_end = recorded['completed_ns']
    for stream in ('stdout', 'stderr'):
        raw, remote = actual[f'step-{number}.{stream}']
        assert recorded[stream] == {'bytes': len(raw), 'path': remote['path'],
                                    'sha256': hashlib.sha256(raw).hexdigest()}
    step_rows.append({'ci_step': number, 'original_yaml_zero_based': declared['yaml_step_zero_based'],
                      'script': pin(script), 'returncode': recorded['returncode'],
                      'elapsed_ns': recorded['elapsed_ns'],
                      'stdout': pin(actual[f'step-{number}.stdout'][0]),
                      'stderr': pin(actual[f'step-{number}.stderr'][0])})
assert sum(x['elapsed_ns'] for x in result['steps']) <= result['elapsed_ns']

process_request = json.loads(read('process-request.json'))
assert process_request == {'host': 'rog', 'executable': '/usr/bin/python3',
                           'args': ['-I', '-B', BASE + '/run_original_five_v2.py'],
                           'cwd': BASE + '/frozen-source', 'timeout_seconds': 3600,
                           'idempotency_key': 'hia-f26-original-five-run-a0c846c577cc-v2'}
terminal = data('terminal-status.json')
assert terminal['job_id'] == JOB
assert terminal['state'] == 'succeeded' and terminal['exit_code'] == 0
for flag in ('output_complete', 'output_durable', 'terminal_publication_confirmed'):
    assert terminal[flag] is True, flag
for flag in ('automatic_retry', 'cancelled', 'timed_out'):
    assert terminal[flag] is False, flag
assert terminal['log_bytes'] == {'stdout': {'seen': 3665, 'stored': 3665},
                                 'stderr': {'seen': 0, 'stored': 0}}
assert terminal['log_errors'] == {'stdout': None, 'stderr': None}
assert terminal['log_synced'] == {'stdout': True, 'stderr': True}
assert terminal['log_truncated'] == {'stdout': False, 'stderr': False}
stream_outputs = {'stdout': b'', 'stderr': b''}
for name in ('launcher-read-initial.json', 'launcher-read-terminal.json'):
    obj = data(name)
    assert obj['job_id'] == JOB
    for which in ('stdout', 'stderr'):
        row = obj[which]
        raw = bytes.fromhex(row['bytes_hex'])
        assert raw.decode('utf-8') == row['text']
        assert row['offset'] == len(stream_outputs[which])
        assert row['next_offset'] == row['offset'] + len(raw)
        assert row['next_offset'] <= row['size']
        stream_outputs[which] += raw
last_read = data('launcher-read-terminal.json')
assert all(last_read[k]['eof'] is True and last_read[k]['next_offset'] == last_read[k]['size']
           for k in ('stdout', 'stderr'))
assert len(stream_outputs['stdout']) == 3665 and stream_outputs['stderr'] == b''
messages = [json.loads(line) for line in stream_outputs['stdout'].splitlines()]
assert len(messages) == 11
for offset, row in enumerate(result['steps']):
    started, completed = messages[offset * 2:offset * 2 + 2]
    assert started == {'name': row['name'], 'stage': 'started', 'step': row['ci_step']}
    assert completed == {'elapsed_ns': row['elapsed_ns'], 'returncode': 0, 'stage': 'completed',
                         'status': 'SUCCESS', 'stderr': row['stderr'], 'stdout': row['stdout'],
                         'step': row['ci_step']}
assert messages[-1] == {k: v for k, v in result.items() if k != 'steps'}

identity_raw = (IDENTITY / 'independent-identity-readback.json').read_bytes()
assert pin(identity_raw)['git_blob'] == '2c24165324125536090c6e5ed733f65a32a8da00'
identity = json.loads(identity_raw)
assert identity['passed'] is True and identity['head'] == HEAD and identity['tree'] == TREE
assert identity['phases'] == 60 and identity['nodes'] == 479882 and identity['source_entries'] == 1897
assert identity['all_original_14_checks_true'] is True
assert identity['limits']['all_original_five_terminal_evaluated'] is False  # earlier report remains historical
indices = files('cold-index-step7-raw.json')
assert set(indices) == {'hia-cold.generations.json', 'step-7.stdout'}
assert indices['step-7.stdout'][0] == actual['step-7.stdout'][0]
cold_raw = (IDENTITY / 'cold-report.json').read_bytes()
assert pin(cold_raw) == identity['cold_report']
authority = result['steps'][0]['cold_authority']
for name, raw in [('hia-cold.json', cold_raw), ('hia-cold.generations.json', indices['hia-cold.generations.json'][0])]:
    path = OUT + '/runtime/' + name
    assert authority[path] == {'bytes': len(raw), 'path': path, 'sha256': hashlib.sha256(raw).hexdigest()}
assert {x['domain'] for x in identity['owners']} == {'toolchain', 'cold'}
for owner in identity['owners']:
    assert owner['original_request_success'] is True
    assert owner['original_request_timeout'] is False
    assert owner['final_children_empty_and_kernel_ECHILD'] is True
    assert owner['all_PID_starttime_identity_reap_pairs_exact'] is True
    assert owner['header']['request_seconds'] == 180
    assert owner['header']['cleanup_budget_ns'] == 3 * 10**9
    assert owner['request_wall_ns'] < 180 * 10**9 and owner['cleanup_wall_ns'] < 3 * 10**9

stderr11 = actual['step-11.stderr'][0].decode('utf-8')
assert 'Traceback (most recent call last):' not in stderr11 and '\nFAILED' not in stderr11
unittest_results = re.findall(r'Ran (\d+) tests? in ([0-9.]+)s\n\nOK(?:\n|$)', stderr11)
assert [int(x[0]) for x in unittest_results] == [28, 1, 4, 5, 6, 9, 9, 1, 3]
stdout11 = actual['step-11.stdout'][0].decode('utf-8')
completion_lines = stdout11.splitlines()[-17:]
assert completion_lines[0].startswith('10 exact constructor completions and failure prefixes;')
assert completion_lines[-1] == '124 exact batch edit input, precedence and publication comparisons'
assert any(x == '29 exact canonical files and publication receipts; semantic refusal, symlink parent, competing writers and no overwrite' for x in completion_lines)
assert any(x.startswith('15 byte-exact profile refusals and 14 rendered/published primitive assemblies;') for x in completion_lines)

subtree_stream = data('subtree-read.json')['stdout']
subtree_bytes = bytes.fromhex(subtree_stream['bytes_hex'])
assert subtree_bytes.decode('utf-8') == subtree_stream['text']
assert subtree_stream['offset'] == 0 and subtree_stream['next_offset'] == len(subtree_bytes)
assert subtree_stream['eof'] is True
subtree = json.loads(subtree_bytes)
assert subtree['job'] == JOB and subtree['root_pid'] == 1684090
assert subtree['complete_observation'] is False and subtree['bytes_read'] == 0 and subtree['nodes'] == []
assert "No such file or directory: '/proc/1684090'" in subtree['error']
assert subtree['read_only'] is True and subtree['qualification_result_changed'] is False
for key in ('environment_read', 'native_executed', 'ptrace_used', 'signals_sent'):
    assert subtree[key] is False

report = {
    'schema': 'hia.f26.original-five-v2.complete-terminal-independent-readback.v1',
    'passed': True, 'reader_data_only': True, 'product_or_artifact_executed': False,
    'head': HEAD, 'tree': TREE, 'host': 'rog', 'job': JOB,
    'original_workflow': pin(workflow_raw), 'actual_driver': pin(driver_raw),
    'only_driver_change': 'fresh output suffix v1 to v2; exact whole inverse to 3970fa203bac4059d36332f4923355300cd7c254',
    'five_scripts_exact_original_yaml_bytes': True,
    'raw_files': {name: {**pin(raw), 'remote_path': row['path'], 'remote_version': row['version'], 'eof': row['eof']}
                  for name, (raw, row) in sorted(actual.items())},
    'steps': step_rows, 'whole_elapsed_ns': result['elapsed_ns'], 'outer_budget_seconds': 3600,
    'terminal': terminal,
    'launcher_stdout': pin(stream_outputs['stdout']), 'launcher_stderr': pin(stream_outputs['stderr']),
    'complete_launcher_events_match_all_five_and_result': True,
    'source_8602_identity_and_cleanliness_assertions_passed': True,
    'cold_generation_index': pin(indices['hia-cold.generations.json'][0]),
    'cold_and_installed_independent_identity_report': pin(identity_raw),
    'cold_and_installed_identity_data_commit': 'ff88ff0578b29222ec49deb07d00842fdc513748',
    'original_native_owners': identity['owners'],
    'installed_package': identity['installed_package'],
    'installed_catalog': identity['installed_catalog'],
    'compiler_generation_and_installed_rebuild': identity['compiler_generation_and_installed_rebuild'],
    'source_build_and_installed_rebuild': identity['source_build_and_installed_rebuild'],
    'sourcekit_and_installed_rebuild': identity['sourcekit_and_installed_rebuild'],
    'unittest_runs_step11': [{'count': int(count), 'elapsed_seconds_original_text': seconds, 'result': 'OK'}
                             for count, seconds in unittest_results],
    'final_original_nominal_completion_lines': completion_lines,
    'cleanup_evidence': {
        'original_wrapper_terminal_exit0_and_complete_streams': True,
        'explicit_native_owner_ECHILD': ['toolchain', 'cold'],
        'original_wrapper_has_explicit_ECHILD_field': False,
        'post_terminal_original_main_pid_absent_read_only_observation': subtree,
        'post_terminal_subtree_members_observed': False,
        'additional_systemctl_query': 'launch_unknown then private job directory ENOENT; no unit properties observed; not retried as a launch',
        'TasksCurrent_zero_or_cgroup_empty_independently_observed': False,
    },
    'prior_evidence_preserved': {
        'first_five_failed_missing_jsonschema': True,
        'first_two_dependency_download_timeouts': True,
        'successful_host_dependency_repair_commit': '83bbdce43ba8e543838d5617f0de906741bf7741',
        'dependency_repair_report': 'ea5b91aec8897d2a386b824e6cb08b446d43a21a',
    },
    'scope': {
        'exact_ROG_original_five_terminal_passed': True,
        'all_GitHub_CI_qualified': False,
        'F26_source33_manifest_omission_closed_here': False,
        'Runtime_R8_R9_or_production_installation_qualified': False,
        'specialized_Worker43_or_dynamic_address_alias_tests_run': False,
        'live_controller_loaded_ELF_observed': False,
        'all_60_cold_archive_full_payloads_transported_here': False,
        'installed_binary_full_payloads_transported_here': False,
        'budgets_or_original_test_scripts_changed': False,
    },
    'all_input_files': {path.name: pin(path.read_bytes()) for path in sorted(HERE.iterdir())
                        if path.is_file() and path.name != 'independent-terminal-readback.json'},
    'reader_elapsed_ns': time.monotonic_ns() - BEGIN,
}
output = HERE / 'independent-terminal-readback.json'
with output.open('xb') as stream:
    stream.write((json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8'))
print(json.dumps({'passed': True, 'report': str(output), **pin(output.read_bytes()),
                  'elapsed_ns': report['reader_elapsed_ns'], 'original_five_elapsed_ns': result['elapsed_ns']}, sort_keys=True))
