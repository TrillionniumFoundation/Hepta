#!/usr/bin/env python3
"""Observe the explicit development module producer over real Rust MCP and SSH.

This additional experiment does not replace the existing complete pair gate.
It requires a fresh source-bound module installation and an explicitly allowed
disposable GitHub-hosted SSH fixture. No generated object is invoked.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback

FIXTURE_PATH = 'tests/hia_native_helper_mcp_integration.py'
CATALOG_SHA256 = '96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771'
PROFILE = 'module-built-classic-object-development-v1'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_fixture(runtime_source, expected):
    require(re.fullmatch(r'[0-9a-f]{40}', expected) is not None, 'full Runtime commit required')
    git = ['git', '--no-replace-objects', '-C', str(runtime_source)]
    require(subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True, timeout=15).strip() == expected,
            'Runtime checkout differs from the selected commit')
    path = runtime_source / FIXTURE_PATH
    require(path.resolve(strict=True) == path and path.is_file(), 'ordinary selected fixture required')
    raw = path.read_bytes()
    require(raw == subprocess.check_output([*git, 'show', expected + ':' + FIXTURE_PATH], timeout=15),
            'Runtime fixture differs from selected Git bytes')
    spec = importlib.util.spec_from_file_location('module_worker_runtime_fixture', path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper, sha256(raw).hexdigest()


def experiment_import_inventory(root):
    """Also bind the namespace-package imports used by this new producer."""
    git = ['git', '--no-replace-objects', '-C', str(root)]
    entries = subprocess.check_output([*git, 'ls-tree', '-r', '-z', 'HEAD', '--', 'experiments'])
    tracked = {}
    for row in entries.split(b'\0'):
        if not row:
            continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, blob = metadata.split(b' ')
        if kind == b'blob' and name.endswith(b'.py'):
            require(mode in (b'100644', b'100755'), 'ordinary tracked experiment source required')
            tracked[name.decode()] = blob.decode()
    directory = root / 'experiments'
    require(directory.is_dir() and not directory.is_symlink(), 'ordinary experiment namespace required')
    actual, pins = {}, {}
    for path in directory.rglob('*'):
        require(not path.is_symlink(), 'experiment import symlink refused')
        if path.is_dir():
            continue
        require(path.suffix.lower() not in ('.pyc', '.pyo', '.so', '.pyd'),
                'compiled experiment import shadow refused')
        if path.suffix == '.py':
            raw = path.read_bytes()
            name = path.relative_to(root).as_posix()
            actual[name] = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            pins[name] = sha256(raw).hexdigest()
    require(actual == tracked, 'experiment import source differs from exact Git tree')
    encoded = json.dumps(pins, sort_keys=True, separators=(',', ':')).encode()
    return {'files': len(pins), 'source_sha256': sha256(encoded).hexdigest()}


def selected_profile(session, policy, manifest_pin):
    compiler = session.read_json(session.manifest['profile_manifests']['compiler'])
    backend = session.read_json(session.manifest['profile_manifests']['backend'])
    producer = compiler.get('producer')
    require(type(producer) is dict and policy.same_json(producer, backend.get('producer'))
            and compiler.get('backend') == 'hia-selfhost'
            and producer['module_installation']['profile'] == policy.PROFILE
            and producer['module_installation']['manifest_sha256'] == manifest_pin
            and producer['module_installation']['qualification'] == 'development'
            and producer['compiler_cold_report_sha256'] is None
            and producer['module_installation']['scope']['full_cold_qualification_passed'] is False
            and producer['module_installation']['scope']['ordinary_cold_gate_replaced'] is False
            and backend.get('output_kinds') == ['object']
            and backend.get('core_schemas') == ['hepta.hia.program.v8'],
            'issued profiles do not bind the selected development object-only installation')
    return {'compiler': compiler, 'backend': backend, 'producer': producer}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('runtime', 'runtime-source', 'hepta', 'manifest', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('runtime-source', 'hepta-source', 'manifest-sha256'):
        parser.add_argument('--expected-' + name, required=True)
    parser.add_argument('--allow-disposable-sshd', action='store_true')
    args = parser.parse_args(argv)
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True, 'Python -I -B required')
    require(args.allow_disposable_sshd and os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('RUNNER_ENVIRONMENT') == 'github-hosted',
            'only the explicitly authorized disposable GitHub-hosted SSH fixture is admitted')
    require(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'Linux x86_64 required')
    os.umask(0o077)
    runtime, runtime_source, hepta, manifest = (path.resolve(strict=True) for path in
        (args.runtime, args.runtime_source, args.hepta, args.manifest))
    output = args.output.resolve()
    require(output.is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve()), 'runner temporary output required')
    output.mkdir(mode=0o700)
    private = output.with_name(output.name + '.private')
    private.mkdir(mode=0o700)
    state_root, inputs = private / 'worker-state', output / 'inputs'
    inputs.mkdir(mode=0o700)
    helper, fixture_sha = load_fixture(runtime_source, args.expected_runtime_source)
    report = {'schema': 'hepta.runtime.module-development-mcp-smoke.v1', 'status': 'STARTED',
        'checks': {}, 'transport_sessions': [], 'owner_observations': {},
        'scope': {'additional_to_original_pair_gate': True, 'original_checks_replaced': False,
            'transport': 'actual Rust stdio MCP to SSH-owned installed Python HIA worker',
            'selected_profile': PROFILE, 'development_only': True, 'object_only': True,
            'cold_report_sha256': None, 'full_cold_qualification_passed': False,
            'generated_object_invocations': 0, 'independent_refinement_proved': False,
            'fresh_replay_is_new_codegen': False,
            'fresh_replay_reruns_encoding_checker_or_solver': False,
            'fresh_replay_requalifies_foreign_backend_receipts': False,
            'default_profile_changed': False, 'production_deployed': False,
            'copied_state_grants_execution_authority': False},
        'client_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'reused_runtime_fixture_sha256': fixture_sha}
    (output / 'client.as-executed.py').write_bytes(Path(__file__).read_bytes())
    journal = (output / 'calls.jsonl').open('xb')
    ssh = transport = client = None
    active_config = None
    cleanup_errors = []
    started = time.monotonic_ns()
    env = helper.clean_environment()
    env['PYTHONDONTWRITEBYTECODE'] = '1'

    def save():
        report['elapsed_ns'] = str(time.monotonic_ns() - started)
        if client is not None:
            report['calls'] = client.records
        helper.write_json(output / 'report.json', report)

    def check_sources():
        require([helper.source_import_inventory(root) for root in (hepta, runtime_source)]
                == report['python_source_imports'], 'selected Python import bytes changed')
        require(experiment_import_inventory(hepta) == report['experiment_imports'],
                'selected experiment import bytes changed')

    def close_transport():
        nonlocal transport
        if transport is not None:
            active = transport
            observed = {'initialize': active.initialized, 'protocol': active.protocol_records,
                'stderr': active.stderr(), 'controller_state': active_config['state_dir'],
                'pid': active.process.pid}
            report['transport_sessions'].append(observed)
            try:
                active.close()
            finally:
                observed['returncode'] = active.process.poll()
                transport = None
                save()
            require(observed['returncode'] == 0, 'Rust MCP controller did not exit normally with zero status')

    def open_transport(config, name):
        nonlocal active_config, transport
        check_sources()
        path = output / name
        helper.write_json(path, config)
        active_config = config
        from tools.hia_agent_native_transport import MCPStdio
        transport = MCPStdio([str(runtime), 'mcp', '--path', str(output), '--runtime-config', str(path)],
                             cwd=runtime_source, env=ssh.env, timeout=180)

    def checked_call(tool, arguments):
        check_sources()
        response = transport.call(tool, arguments)
        check_sources()
        return response

    def keep_worker(label, call):
        value = helper.retain_selected_worker_report(transport, active_config, call,
            report['installation'], output, journal, directory_name='owner-' + label)
        report['owner_observations'][label] = value
        save()
        return value

    try:
        save()
        report['sources'] = {'runtime': helper.source_identity(runtime_source, args.expected_runtime_source),
                            'hepta': helper.source_identity(hepta, args.expected_hepta_source)}
        report['runtime_binary_sha256'] = helper.digest(runtime)
        report['python_source_imports'] = helper.prepare_source_imports(
            [hepta, runtime_source], private / 'qualification-import-cache')
        report['experiment_imports'] = experiment_import_inventory(hepta)
        sys.path.insert(0, str(hepta))
        from hepta import hia_module_compiler_producer as policy
        from tools.hia_agent_native_qualification import ToolClient, Session, add_program
        from tools.hia_selfhost_process_owner import run_owned
        selection = policy.ModuleSelection(manifest, args.expected_manifest_sha256)
        report['module_selection'] = selection.identity()
        command = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
            '--selfhost-module-profile', PROFILE, '--selfhost-compiler-manifest', str(manifest),
            '--selfhost-compiler-sha256', args.expected_manifest_sha256, '--installation-manifest']
        # run_owned retains its exact environment in the request capsule. Do
        # not copy the CI runner/controller environment into that artifact.
        installation_env = {'PATH': os.defpath, 'TMPDIR': str(private),
                            'PYTHONDONTWRITEBYTECODE': '1'}
        installed = run_owned(command, cwd=hepta, env=installation_env,
            stdout_path=output / 'installation.stdout.json', stderr_path=output / 'installation.stderr.raw',
            receipt_path=output / 'installation-owner.json', qualification_seconds=45)
        report['installation_owner'] = installed
        require(type(installed.get('returncode')) is int and installed['returncode'] == 0
                and installed['timed_out'] is False and installed['exit_observed_before_deadline'] is True
                and installed['cleanup']['complete'] is True and installed['cleanup']['observed_echild'] is True
                and installed['cleanup']['leader_reaped'] is True
                and installed['cleanup']['remaining_direct_children'] == [] and installed['cleanup']['errors'] == [],
                'installation discovery lacks normal completion under its original owned budget')
        require((output / 'installation.stderr.raw').read_bytes() == b'', 'installation discovery stderr differs')
        pins = json.loads((output / 'installation.stdout.json').read_bytes())
        require(set(pins) == {'worker_sha256', 'backend_sha256', 'catalog_sha256'}
                and all(re.fullmatch(r'[0-9a-f]{64}', value) for value in pins.values()),
                'installation did not return exact current identities')
        catalog_path = hepta / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
        require(pins['catalog_sha256'] == CATALOG_SHA256 == helper.digest(catalog_path)
                == helper.digest(runtime_source / 'src/mcp/hia_tool_catalog.json'), 'wire catalogs differ')
        report['installation'] = pins
        ssh = helper.DisposableSSH(private, output, env)
        ssh.start()
        config = {'state_dir': str(private / 'controller-state'),
            'controller_workspace_roots': [str(output)], 'hosts': {'loopback': {
                'execution_mode': 'operator', 'ssh_target': ssh.target, 'platform': 'linux',
                'remote_state_dir': str(private / 'owner-state'), 'allow_execute': True,
                'allow_write': True, 'allow_job_network': True, 'allow_detached_fallback': False,
                'allowed_read_path_prefixes': [str(hepta), str(output), str(private), str(manifest.parent),
                                                str(Path(sys.executable).parent), '/usr/bin'],
                'allowed_write_path_prefixes': [str(private), str(output)]}},
            'hia_worker': {'host': 'loopback', 'python_executable': sys.executable,
                'working_directory': str(hepta), 'state_root': str(state_root),
                'artifact_roots': [str(inputs)], **pins, 'timeout_seconds': 120,
                'memory_max_bytes': 1073741824, 'selfhost_module_profile': PROFILE,
                'selfhost_compiler_manifest': str(manifest),
                'selfhost_compiler_sha256': args.expected_manifest_sha256}}
        open_transport(config, 'runtime-config.json')
        report['tools_list'] = transport.list_tools()
        expected_tools = {tool['name'] for tool in json.loads(catalog_path.read_bytes())['tools']}
        require(len(expected_tools) == 12 and expected_tools <= {tool['name'] for tool in report['tools_list']},
                'actual Rust tools/list omitted the unchanged HIA catalog')
        client = ToolClient(checked_call, catalog_path=catalog_path,
                            journal=lambda event: helper.record(journal, event))
        session = Session(client, prefix='module-worker-mcp/' + args.expected_hepta_source[:12])
        require(session.manifest['installation'] == pins, 'actual discovery lost selected worker identities')
        report['discovery'] = session.discovery
        report['selected_profile'] = selected_profile(session, policy, args.expected_manifest_sha256)
        report['checks']['real_mcp_ssh_discovery_binds_development_module'] = True
        workload = {'schema': 'hepta.hia.agent.workload.v1', 'warmup_iterations': 0, 'repetitions': 1,
            'cases': [{'function': 'transform', 'arguments': [35],
                       'expected': {'status': 'returned', 'values': [37]}}]}
        session.freeze(workload)
        document = add_program(optimized=True, increment=2, typ='u32')
        document['schema'] = 'hepta.hia.program.v8'
        helper.write_json(inputs / 'program.json', document)
        candidate = session.import_program(document)
        admitted = session.verify(candidate)
        require(admitted['checks'][0]['status'] == 'proved', 'whole Core admission failed')
        keep_worker('core-admission', deepcopy(client.records[-1]))
        report['checks']['actual_worker_whole_core_admission'] = True
        arguments = session.arguments(candidate=candidate, backend_profile=session.backend,
            output_kind='object', codegen={'kind': 'canonical', 'lowering_profile': session.profiles['lowering']},
            verification_receipts=[admitted['verification_receipt']])
        response = client.call('hia_emit', arguments)
        original_call = deepcopy(client.records[-1])
        emitted = response['result']
        first_owner = keep_worker('emission-original', original_call)
        built = session.read_json(emitted['build_receipt'])
        object_bytes = session.read(emitted['native_artifact'])
        (output / 'candidate.o').write_bytes(object_bytes)
        producer = report['selected_profile']['producer']
        receipt = built['native_build']['producer_receipt']
        require(built['output_kind'] == 'object' and emitted['codegen_backend'] == 'hia-selfhost'
                and policy.same_json(receipt['module_installation'], producer['module_installation'])
                and receipt['capture']['execution'] == 'sealed-memfd-exec'
                and receipt['capture']['leader_reaped'] is True
                and type(receipt['capture']['returncode']) is int and receipt['capture']['returncode'] == 0
                and len(object_bytes) == 792
                and sha256(object_bytes).hexdigest() == emitted['native_artifact']['sha256']
                == '608809da31f62e29e4b501e2aedcfffee428603618e55b9d7b0b9aec795bfb7f',
                'actual emission lacks its exact source-bound sealed module compiler receipt')
        report.update(candidate=candidate, admission=admitted, build=emitted, build_receipt=built)
        report['checks']['actual_ssh_worker_uses_sealed_module_compiler'] = True
        encoded = session.encoding(candidate, emitted)
        keep_worker('encoding', deepcopy(client.records[-1]))
        require(len(encoded['checks']) == 1 and encoded['checks'][0]['status'] == 'proved',
                'complete encoding re-emission failed')
        evidence = session.read_json(encoded['checks'][0]['evidence_artifact'])
        require(evidence['method'] == 'complete_native_rederivation' and evidence['bytes_equal'] is True
                and evidence['object_identity_equal'] is True
                and policy.same_json(evidence['native_build']['producer_receipt']['module_installation'],
                                     producer['module_installation']),
                'encoding evidence does not bind the same module implementation')
        report['encoding'] = {'result': encoded, 'evidence': evidence}
        report['checks']['encoding_is_exact_same_implementation_reemission'] = True

        original_jobs = helper.job_ids(transport, journal)
        close_transport()
        open_transport(config, 'runtime-config-restart.json')
        require(client.call('hia_emit', arguments) == response
                and helper.job_ids(transport, journal) == original_jobs,
                'controller restart changed the original request or launched a replacement job')
        report['checks']['controller_restart_replays_original_owner'] = True
        close_transport()
        fresh = deepcopy(config)
        fresh['state_dir'] = str(private / 'fresh-controller-state')
        fresh['hosts']['loopback']['remote_state_dir'] = str(private / 'fresh-owner-state')
        require(fresh['hia_worker'] == config['hia_worker'], 'fresh worker changed selected authority')
        open_transport(fresh, 'runtime-config-fresh-worker.json')
        require(client.call('hia_emit', arguments) == response, 'fresh worker changed retained original receipt')
        replay = keep_worker('emission-fresh-worker', deepcopy(client.records[-1]))
        require(replay['owner']['id'] != first_owner['owner']['id']
                and replay['worker']['request_sha256'] == first_owner['worker']['request_sha256'],
                'fresh replay lacks a distinct actual SSH worker for the exact completed request')
        report['checks']['fresh_ssh_worker_consumes_exact_completed_request'] = True

        rejected = {}
        shared_args = deepcopy(arguments)
        shared_args.update(request_key=session.key('shared-refusal'), output_kind='shared')
        rejected['shared'] = client.call('hia_emit', shared_args, expected_status='rejected')
        require(rejected['shared']['error']['code'] == 'E_HIA_SELFHOST_PROFILE', 'shared refusal reason differs')
        keep_worker('shared-refusal', deepcopy(client.records[-1]))
        wrong = deepcopy(arguments)
        wrong['request_key'] = session.key('unissued-backend')
        wrong['backend_profile']['sha256'] = '0' * 64
        rejected['unissued_backend'] = client.call('hia_emit', wrong, expected_status='rejected')
        require(rejected['unissued_backend']['error']['code'] == 'E_HIA_PROFILE', 'unissued profile refusal differs')
        keep_worker('unissued-backend-refusal', deepcopy(client.records[-1]))
        evaluate = session.arguments(baseline_artifact=emitted['native_artifact'],
            candidate_artifact=emitted['native_artifact'], build_receipt=emitted['build_receipt'],
            verification_receipts=[admitted['verification_receipt'], encoded['verification_receipt']])
        rejected['object_execution'] = client.call('hia_evaluate', evaluate, expected_status='rejected')
        require(rejected['object_execution']['error']['code'] == 'E_HIA_EXECUTION_PROFILE',
                'object-only execution restriction failed for an unrelated reason')
        keep_worker('object-execution-refusal', deepcopy(client.records[-1]))
        report['rejections'] = rejected
        report['checks']['shared_unissued_profile_and_object_execution_refused'] = True

        injected = deepcopy(arguments)
        injected['request_key'] = session.key('public-admin-injection')
        injected['selfhost_module_profile'] = PROFILE
        before = helper.job_ids(transport, journal)
        check_sources()
        try:
            result = transport.rpc('tools/call', {'name': 'hia_emit', 'arguments': injected})
        except Exception as exc:
            records = transport.protocol_records
            require(records and records[-1]['request']['params'] == {'name': 'hia_emit', 'arguments': injected}
                    and type(records[-1]['response'].get('error')) is dict,
                    'admin injection ended without an explicit original MCP error response')
            report['admin_field_refusal'] = {'protocol': deepcopy(records[-1]), 'exception': str(exc)}
        else:
            require(result.get('isError') is True, 'public tool arguments selected administrator authority')
            report['admin_field_refusal'] = {'result': result}
        check_sources()
        require(helper.job_ids(transport, journal) == before, 'invalid public admin field launched an SSH job')
        report['checks']['public_tool_cannot_select_admin_profile_or_launch_worker'] = True
        selection.check()
        require(policy.same_json(selection.identity(), report['module_selection']), 'installation identity changed')
        report['sources_after'] = {'runtime': helper.source_identity(runtime_source, args.expected_runtime_source),
                                  'hepta': helper.source_identity(hepta, args.expected_hepta_source)}
        require(report['sources_after'] == report['sources'], 'product source identities changed')
        report['checks']['exact_sources_and_installation_unchanged'] = True
        report['status'] = 'PASS'
    except BaseException as exc:
        report['status'] = 'HOLD'
        report['error'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        if transport is not None:
            try:
                owned = helper.job_ids(transport, journal)
                report['final_owned_jobs'] = []
                for ident in owned:
                    status = helper.generic_call(transport, 'process_status', {'host': 'loopback', 'job_id': ident}, journal)
                    require(status.get('job_id') == ident, 'owned inventory returned a different job identity')
                    if status.get('terminal_publication_confirmed') is not True:
                        report['status'] = 'HOLD'
                        helper.generic_call(transport, 'process_cancel', {'host': 'loopback', 'job_id': ident}, journal)
                        status = helper.generic_call(transport, 'process_wait',
                            {'host': 'loopback', 'job_id': ident, 'timeout_seconds': 30}, journal)
                        require(status.get('job_id') == ident, 'owned wait returned a different job identity')
                    if status.get('terminal_publication_confirmed') is not True:
                        cleanup_errors.append('original owned job termination unconfirmed: ' + ident)
                    if report['status'] == 'PASS':
                        require(status.get('state') == 'succeeded' and type(status.get('exit_code')) is int
                                and status['exit_code'] == 0,
                                'completed tool inventory includes an unsuccessful original worker')
                    report['final_owned_jobs'].append(status)
                if report['status'] != 'PASS' and client is not None:
                    failed = {row['response']['operation']['job_id'] for row in client.records
                        if row.get('response', {}).get('status') in {'unknown', 'accepted'}
                        and isinstance(row['response'].get('operation'), dict)
                        and row['response']['operation'].get('host') == 'loopback'
                        and isinstance(row['response']['operation'].get('job_id'), str)}
                    report['failed_worker_outputs'] = []
                    for ident in sorted(failed):
                        require(ident in owned, 'failed response refers to a foreign controller job')
                        report['failed_worker_outputs'].append(helper.retain_failed_worker_output(
                            transport, ident, output, journal, directory_name='failed-worker-' + ident))
            except Exception as exc:
                cleanup_errors.append('owned job reconciliation: ' + str(exc))
        try:
            close_transport()
        except Exception as exc:
            cleanup_errors.append('MCP: ' + str(exc))
        if not cleanup_errors and state_root.exists():
            try:
                shutil.copytree(state_root, output / 'closed-worker-state')
            except Exception as exc:
                cleanup_errors.append('closed diagnostic state snapshot: ' + str(exc))
        if ssh is not None:
            try:
                cleanup_errors.extend(ssh.close())
            except Exception as exc:
                cleanup_errors.append('SSH: ' + str(exc))
        report['cleanup_errors'] = cleanup_errors
        if cleanup_errors:
            report['status'] = 'HOLD'
        save()
        journal.close()
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'output': str(output / 'report.json')}))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
