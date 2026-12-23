"""Exercise the actual private object-regenerated compiler through ordinary Workers.

The original word and full 126-function subjects, replay and refusal controls
are retained. Each request execs the stock worker under its original 45-second
owner; this local observation does not claim Rust MCP or target-object execution.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_store import wire
from hepta import hia_module_compiler_v9_producer as policy
from tools.hia_agent_native_qualification import ToolClient, Session
from tools.hia_word_memory_cases import owned_program, expected
from tools.hia_selfhost_process_owner import run_owned
from experiments.hia_compiler_modules_v9_worker import run_worker_qualification as original
from experiments.hia_compiler_modules_v9_worker.run_worker_qualification import (
    complete_compiler_case,)

def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path, value):
    write(path, policy.canonical(value))


def worker_child(config_path, config_sha256, input_path, input_sha256):
    """Only connect a pinned input file to stdin, then exec the stock worker."""
    policy.require(sys.flags.isolated and sys.dont_write_bytecode, 'native installation invariant failed: sys.flags.isolated and sys.dont_write_bytecode')
    raw = config_path.read_bytes()
    if len(raw) > 65536 or sha256(raw).hexdigest() != config_sha256:
        raise ValueError('child configuration changed')
    config = json.loads(raw)
    if (sha256(Path(__file__).read_bytes()).hexdigest() != config['harness_sha256']
            or config['working_directory'] != str(ROOT)
            or config['argv'][:5] != [sys.executable, '-B', '-E', '-s', '-m']
            or config['argv'][5] != 'hepta.hia_agent_worker'):
        raise ValueError('child must exec the original installed worker entry')
    data = input_path.read_bytes()
    if len(data) > 8 * 1024 * 1024 or sha256(data).hexdigest() != input_sha256:
        raise ValueError('worker input changed')
    with input_path.open('rb') as stream:
        if stream.read() != data:
            raise ValueError('worker input changed before exec')
        stream.seek(0)
        os.dup2(stream.fileno(), 0)
        os.chdir(ROOT)
        os.execve(sys.executable, config['argv'], {'PATH': os.defpath})


def run(manifest, pin, output):
    from hepta import hia_object_compiler_producer as selected_policy
    from experiments.hia_compiler_modules_v9_generations.run import validate_external_paths, validate_owner
    from experiments.hia_compiler_object_closure.run import WORKER_HARNESS_SHA
    # Retain both complete original subjects and refusal cases; expose one selector.
    _root, output = validate_external_paths(ROOT, output)
    policy.require(sha256(Path(original.__file__).read_bytes()).hexdigest() == WORKER_HARNESS_SHA,
                   'the unchanged original complete-subject observer is required')
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    inputs = output / 'inputs'
    inputs.mkdir(mode=0o700)
    selection = selected_policy.CompleteObjectSelection(manifest, pin)
    module_pin = pin
    source_map_sha = policy.digest(selected_policy.capture_sources()[0])
    report = {'schema': 'hepta.audit.complete-object-compiler-installed-worker-local.v1',
        'status': 'PENDING', 'checks': {}, 'worker_calls': [], 'tool_calls': [],
        'manifest_sha256': pin, 'source_map_sha256': source_map_sha,
        'harness_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope': {'actual_installed_worker': True, 'rust_mcp_exercised': False,
            'ssh_exercised': False, 'generated_object_invocations': 0,
            'full_cold_qualification_passed': False, 'default_selected': False,
            'object_only': True, 'copied_state_restores_physical_custody': False,
            'local_worker_owner_seconds': 45, 'frozen_context_total_wall_ms': 600000,
            'frozen_context_native_wall_ms': 10000,
            'native_compiler_uses_remaining_context_deadline': True,
            'cleanup_seconds': 3}}
    base_argv = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
        '--artifact-root', str(inputs),
        '--selfhost-module-profile', selected_policy.WORKER_PROFILE,
        '--selfhost-compiler-manifest', str(manifest),
        '--selfhost-compiler-sha256', pin]
    def require(name, value):
        report['checks'][name] = bool(value)
        if not value:
            raise AssertionError(name)
    def invoke(name, extra_argv, data):
        index = len(report['worker_calls'])
        directory = output / ('worker-%03d' % index)
        directory.mkdir(mode=0o700)
        argv = base_argv + extra_argv
        config = {'harness_sha256': report['harness_sha256'],
            'working_directory': str(ROOT), 'argv': argv}
        config_path, input_path = directory/'config.json', directory/'stdin.bin'
        write_json(config_path, config)
        write(input_path, data)
        owner = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
            '--worker-child', str(config_path), '--config-sha256', sha256(config_path.read_bytes()).hexdigest(),
            '--input', str(input_path), '--input-sha256', sha256(data).hexdigest()],
            cwd=ROOT, env={'PATH': os.defpath}, stdout_path=directory/'stdout.raw',
            stderr_path=directory/'stderr.raw', receipt_path=directory/'owner.json',
            qualification_seconds=45)
        row = {'name': name, 'directory': directory.name, 'argv': argv,
            'stdin_sha256': sha256(data).hexdigest(), 'owner': owner,
            'stdout_sha256': sha256((directory/'stdout.raw').read_bytes()).hexdigest(),
            'stderr_sha256': sha256((directory/'stderr.raw').read_bytes()).hexdigest()}
        report['worker_calls'].append(row)
        validate_owner(owner, seconds=45)
        return json.loads((directory/'stdout.raw').read_bytes())
    try:
        identities = invoke('installation-manifest', ['--installation-manifest'], b'')
        expected_catalog = sha256((ROOT/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()).hexdigest()
        require('new worker exposes current catalog', identities['catalog_sha256'] == expected_catalog)
        profile = {'schema':'hepta.audit.local-owned-module-worker-profile.v1',
            'installation': identities, 'module_manifest_sha256':pin,
            'state_root':str(output/'agent-state'), 'profile':selected_policy.WORKER_PROFILE}
        profile_sha = sha256(wire(profile)).hexdigest()
        report['installation'], report['local_observer_profile'] = identities, profile
        def call(tool, arguments):
            body = {'schema':'hia-agent-worker-request-v1', 'tool':tool,
                'arguments':deepcopy(arguments), 'profile_sha256':profile_sha,
                'catalog_sha256':identities['catalog_sha256']}
            request = {**body, 'request_sha256':sha256(wire(body)).hexdigest()}
            flags = ['--state-root',str(output/'agent-state'),'--request-json-stdin']
            for field in ('worker','backend','catalog'):
                flags.extend(['--expected-'+field+'-sha256',identities[field+'_sha256']])
            reply = invoke(tool, flags, wire(request))
            for field in ('tool','request_sha256','profile_sha256','catalog_sha256'):
                policy.require(reply[field] == request[field], 'native installation invariant failed: reply[field] == request[field]')
            for field in ('worker_sha256','backend_sha256'):
                policy.require(reply[field] == identities[field], 'native installation invariant failed: reply[field] == identities[field]')
            policy.require(reply['schema'] == 'hia-agent-worker-report-v1' and reply['complete'] is True, "native installation invariant failed: reply['schema'] == 'hia-agent-worker-report-v1' and reply['complete'] is True")
            return reply['response']
        client=ToolClient(call, catalog_path=ROOT/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
        session=Session(client,prefix='current-v9-module-installed-worker')
        compiler=session.read_json(session.manifest['profile_manifests']['compiler'])
        backend=session.read_json(session.manifest['profile_manifests']['backend'])
        producer=compiler['producer']
        require('issued profiles bind new module installation', compiler['backend']=='hia-selfhost'
            and producer==backend['producer']
            and producer['module_installation']['profile']==selected_policy.PROFILE
            and producer['module_installation']['manifest_sha256']==module_pin
            and producer['compiler_cold_report_sha256'] is None
            and producer['module_installation']['qualification']=='development'
            and backend['output_kinds']==['object'] and backend['core_schemas']==['hepta.hia.program.v8', 'hepta.hia.program.v9'])
        report['issued_profiles']={'compiler':compiler,'backend':backend,'manifest':session.manifest}
        document=owned_program()
        workload={'schema':'hepta.hia.agent.workload.v1','warmup_iterations':0,
            'repetitions':1,'cases':[{'function':mode+'_'+order, 'arguments':[17,1,0x12345678,8],
                'expected':{'status':'returned','values':[expected(mode,order,17,1,0x12345678,8)]}}
                for mode in ('load','store') for order in ('le','be')]}
        session.freeze(workload)
        candidate=session.import_program(document)
        admitted=session.verify(candidate)
        require('actual worker admits whole Core', admitted['checks'][0]['status']=='proved')
        arguments=session.arguments(candidate=candidate,backend_profile=session.backend,
            output_kind='object',codegen={'kind':'canonical','lowering_profile':session.profiles['lowering']},
            verification_receipts=[admitted['verification_receipt']])
        emitted_response=client.call('hia_emit',arguments)
        emitted=emitted_response['result']
        encoded=session.encoding(candidate,emitted)
        require('actual worker encoding re-emission is proved', encoded['checks'][0]['status']=='proved')
        fresh_response=client.call('hia_emit',arguments)
        require('fresh worker returns original request receipt', fresh_response==emitted_response)
        built=session.read_json(emitted['build_receipt'])
        object_bytes=session.read(emitted['native_artifact'])
        write(output/'candidate.o',object_bytes)
        write_json(output/'build-receipt.json',built)
        write_json(output/'encoding-result.json',encoded)
        raw=built['native_build']['producer_receipt']
        require('native compiler receipt binds sealed module executable',
            raw['module_installation']==producer['module_installation']
            and raw['capture']['execution']=='sealed-memfd-exec'
            and raw['capture']['leader_reaped'] is True
            and sha256(object_bytes).hexdigest()==emitted['native_artifact']['sha256'])
        denied=dict(session.arguments(candidate=candidate,backend_profile=session.backend,
            output_kind='shared',codegen={'kind':'canonical','lowering_profile':session.profiles['lowering']},
            verification_receipts=[admitted['verification_receipt']]))
        shared=client.call('hia_emit',denied,expected_status='rejected')
        report['shared_refusal']=shared
        require('shared output still denied', shared['status']=='rejected')
        injected=deepcopy(arguments)
        injected['request_key']=session.key('injected-admin-profile')
        injected['selfhost_module_profile']=selected_policy.WORKER_PROFILE
        injected_response=call('hia_emit',injected)
        report['public_admin_field_refusal']=injected_response
        require('tool cannot select administrator profile', injected_response['status']=='rejected')
        changed=deepcopy(arguments)
        changed['request_key']=session.key('unissued-backend')
        changed['backend_profile']['sha256']='0'*64
        wrong=client.call('hia_emit',changed,expected_status='rejected')
        report['unissued_profile_refusal']=wrong
        require('unissued backend profile denied', wrong['status']=='rejected')
        refusals = {
            'hia_slot_status': session.arguments(context=False, target_slot='v9-object-only'),
            'hia_rollback': session.arguments(target_slot='v9-object-only',
                expected_current={'generation':'0','epoch':'0'}, retained_generation='0', reason='object-only control'),
            'hia_evaluate': session.arguments(baseline_artifact=emitted['native_artifact'],
                candidate_artifact=emitted['native_artifact'], build_receipt=emitted['build_receipt'],
                verification_receipts=[admitted['verification_receipt']]),
            'hia_adopt': session.arguments(target_slot='v9-object-only', expected_current={'generation':'0','epoch':'0'},
                candidate_artifact=emitted['native_artifact'], evaluation_receipt=admitted['verification_receipt'],
                verification_receipts=[admitted['verification_receipt']]),
        }
        report['execution_refusals'] = {}
        for tool, refused_arguments in refusals.items():
            response = client.call(tool, refused_arguments, expected_status='rejected')
            report['execution_refusals'][tool] = response
            require(tool + ' remains unavailable to object-only module profile',
                    response['error']['code'] == 'E_HIA_MODULE_V9_PROFILE')
        report['complete_compiler'] = complete_compiler_case(client, inputs, output, producer)
        require('complete original compiler passes ordinary object import and native re-emission',
                report['complete_compiler']['complete_compiler_object_emitted']
                and report['complete_compiler']['fresh_worker_request_replay_equal'])
        require('selected complete object compiler actually executes both ordinary subjects',
                producer['module_installation']['complete_object_lineage'] == selection.lineage
                and producer['compiler_executable_sha256'] == selection.base.value['executable_sha256']
                and raw['compiler_provenance']['compiler_sha256'] == selected_policy.OBJECT_IMAGE_SHA
                and raw['capture']['returncode'] == 0)
        report['selected_compiler_execution'] = {
            'origin': 'ordinary-worker-complete-object',
            'selected_compiler_image_sha256': selected_policy.OBJECT_IMAGE_SHA,
            'selected_compiler_executable_sha256': producer['compiler_executable_sha256'],
            'word_and_complete_subjects_emitted_by_selected_compiler': True,
            'newly_emitted_target_object_executed': False,
            'lineage': selection.lineage}
        selection.check()
        require('all current source pins unchanged', policy.digest(selected_policy.capture_sources()[0])==source_map_sha)
        report['tool_calls']=client.records
        report['status']='ACTUAL_COMPLETE_OBJECT_COMPILER_WORKER_TOOL_PATH_PASS'
    except BaseException as exc:
        report.update(status='FAIL',error={'type':type(exc).__name__,'message':str(exc)})
        raise
    finally:
        write_json(output/'report.json',report)
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),
            'worker_processes':len(report['worker_calls']),'rust_mcp_exercised':False,
            'ssh_exercised':False,'generated_object_invocations':0}),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-child', type=Path)
    parser.add_argument('--config-sha256')
    parser.add_argument('--input', type=Path)
    parser.add_argument('--input-sha256')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.worker_child:
        worker_child(args.worker_child, args.config_sha256, args.input, args.input_sha256)
    else:
        policy.require(args.manifest is not None and args.output is not None
            and args.manifest.is_absolute() and args.output.is_absolute()
            and policy._digest(args.manifest_sha256), 'explicit administrator manifest and external output required')
        run(args.manifest, args.manifest_sha256, args.output)
