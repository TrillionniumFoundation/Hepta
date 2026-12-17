"""Exercise the actual pinned module worker once per tool request.

This local owned-process observation is neither Rust MCP nor SSH. It reuses the
public tool-only client while each call execs the ordinary installed worker.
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
from hepta import hia_module_compiler_producer as policy
from tools.hia_agent_native_qualification import ToolClient, Session, add_program
from tools.hia_selfhost_process_owner import run_owned


def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def write_json(path, value):
    write(path, policy.canonical(value))


def worker_child(config_path, config_sha256, input_path, input_sha256):
    """Only connect a pinned input file to stdin, then exec the stock worker."""
    assert sys.flags.isolated and sys.dont_write_bytecode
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
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    source_pins = policy.source_pins()
    report = {'schema': 'hepta.audit.module-installed-worker-local-r5.v1',
        'status': 'PENDING', 'checks': {}, 'worker_calls': [], 'tool_calls': [],
        'manifest_sha256': pin, 'source_pins': source_pins,
        'harness_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope': {'actual_installed_worker': True, 'rust_mcp_exercised': False,
            'ssh_exercised': False, 'generated_object_invocations': 0,
            'full_cold_qualification_passed': False, 'default_selected': False,
            'object_only': True, 'copied_state_restores_physical_custody': False,
            'local_worker_owner_seconds': 45, 'native_compiler_seconds': 20,
            'cleanup_seconds': 3}}
    base_argv = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
        '--selfhost-module-profile', policy.WORKER_PROFILE,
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
        assert (type(owner.get('returncode')) is int and owner['returncode'] == 0
            and owner.get('timed_out') is False and owner.get('exit_observed_before_deadline') is True
            and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True
            and owner['cleanup']['leader_reaped'] is True
            and owner['cleanup']['remaining_direct_children'] == []
            and owner['cleanup']['errors'] == []), row
        return json.loads((directory/'stdout.raw').read_bytes())
    try:
        identities = invoke('installation-manifest', ['--installation-manifest'], b'')
        expected_catalog = sha256((ROOT/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()).hexdigest()
        require('new worker exposes current catalog', identities['catalog_sha256'] == expected_catalog)
        profile = {'schema':'hepta.audit.local-owned-module-worker-profile.v1',
            'installation': identities, 'module_manifest_sha256':pin,
            'state_root':str(output/'agent-state'), 'profile':policy.WORKER_PROFILE}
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
                assert reply[field] == request[field], field
            for field in ('worker_sha256','backend_sha256'):
                assert reply[field] == identities[field], field
            assert reply['schema']=='hia-agent-worker-report-v1' and reply['complete'] is True
            return reply['response']
        client=ToolClient(call, catalog_path=ROOT/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
        session=Session(client,prefix='module-installed-worker-r5')
        compiler=session.read_json(session.manifest['profile_manifests']['compiler'])
        backend=session.read_json(session.manifest['profile_manifests']['backend'])
        producer=compiler['producer']
        require('issued profiles bind new module installation', compiler['backend']=='hia-selfhost'
            and producer==backend['producer']
            and producer['module_installation']['profile']==policy.PROFILE
            and producer['module_installation']['manifest_sha256']==pin
            and producer['compiler_cold_report_sha256'] is None
            and producer['module_installation']['qualification']=='development'
            and backend['output_kinds']==['object'] and backend['core_schemas']==['hepta.hia.program.v8'])
        report['issued_profiles']={'compiler':compiler,'backend':backend,'manifest':session.manifest}
        document=add_program(optimized=True,increment=2,typ='u32')
        document['schema']='hepta.hia.program.v8'
        workload={'schema':'hepta.hia.agent.workload.v1','warmup_iterations':0,
            'repetitions':1,'cases':[{'function':'transform','arguments':[35],
                'expected':{'status':'returned','values':[37]}}]}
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
        injected['selfhost_module_profile']=policy.WORKER_PROFILE
        injected_response=call('hia_emit',injected)
        report['public_admin_field_refusal']=injected_response
        require('tool cannot select administrator profile', injected_response['status']=='rejected')
        changed=deepcopy(arguments)
        changed['request_key']=session.key('unissued-backend')
        changed['backend_profile']['sha256']='0'*64
        wrong=client.call('hia_emit',changed,expected_status='rejected')
        report['unissued_profile_refusal']=wrong
        require('unissued backend profile denied', wrong['status']=='rejected')
        require('all current source pins unchanged',policy.source_pins()==source_pins)
        report['tool_calls']=client.records
        report['status']='ACTUAL_INSTALLED_MODULE_WORKER_TOOL_PATH_PASS'
    except BaseException as exc:
        report.update(status='FAIL',error={'type':type(exc).__name__,'message':str(exc)})
        raise
    finally:
        write_json(output/'report.json',report)
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),
            'worker_processes':len(report['worker_calls']),'rust_mcp_exercised':False,
            'ssh_exercised':False,'generated_object_invocations':0}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker-child',type=Path)
    parser.add_argument('--config-sha256')
    parser.add_argument('--input',type=Path)
    parser.add_argument('--input-sha256')
    parser.add_argument('--manifest',type=Path)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--output',type=Path)
    a=parser.parse_args()
    if a.worker_child:
        worker_child(a.worker_child,a.config_sha256,a.input,a.input_sha256)
    else:
        run(a.manifest.resolve(),a.manifest_sha256,a.output.resolve())
