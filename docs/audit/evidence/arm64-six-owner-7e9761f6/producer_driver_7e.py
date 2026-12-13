#!/usr/bin/env python3
"""New 7e9761 common-source six-owner object production; never execute an ARM target image.

This independent audit driver is outside the frozen source checkout.  It uses
the six original builders and actual one-request worker argv, Session and
ToolClient.  No fixture subclass, synthetic success, fallback emitter, replay
of an old production attempt or relaxation of any owner budget is used.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback

SOURCE = Path('/home/qq/hia-audit-38b4-20261213/common-7e9761-root-38b4/Hepta')
AUDIT = Path('/home/qq/hia-audit-38b4-20261213/common-7e9761-root-38b4/production-v1')
COLD = Path('/home/qq/hia-audit-38b4-20261213/common-7e9761-root-38b4/cold-v1/cold.json')
HEAD = '7e9761f656f1ebb271f60927faa6514afbc70fcd'
TREE = '79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca'
COLD_SHA = '07bda1299c171e479d5a48590ad1bb0459f8529a3e5e16e4dd4241226af01773'
COMPILER_SHA = '9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e'
TARGETS = ('arm64-apple-macos13', 'aarch64-linux-android')
PROFILE = 'hepta.hia.program.arm64-scalar-hia-lowering-object.v3'
sys.path.insert(0, str(SOURCE))


def require(condition, message):
    if not condition:
        raise ValueError('AUDIT_7E9761_PRODUCTION: ' + message)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode()


def read_json(path):
    return json.loads(Path(path).read_bytes())


def save(path, raw):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)
    return path


def record(path, value):
    return save(path, wire(value))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=SOURCE,
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1'})


def source_map():
    require(git('rev-parse', 'HEAD').decode().strip() == HEAD, 'source HEAD differs')
    require(git('rev-parse', 'HEAD^{tree}').decode().strip() == TREE, 'source tree differs')
    require(git('status', '--porcelain=v1', '--untracked-files=all') == b'', 'source is not clean')
    rows = {}
    for entry in git('ls-files', '-s', '-z').split(b'\0'):
        if not entry:
            continue
        metadata, encoded = entry.split(b'\t', 1)
        mode, expected_blob, stage = metadata.decode().split()
        name = encoded.decode('utf-8')
        path = SOURCE / name
        require(stage == '0' and mode in ('100644', '100755') and not path.is_symlink(),
                'ordinary tracked source required')
        raw = path.read_bytes()
        blob = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        require(blob == expected_blob, 'tracked source blob changed: ' + name)
        rows[name] = {'mode': mode, 'size': len(raw), 'sha256': sha256(raw).hexdigest(), 'git_blob': blob}
    require(len(rows) == 3250, 'exact frozen tracked denominator differs')
    from tools.hia_arm64_scalar_subjects import _tree
    require(_tree(rows) == TREE, 'complete source map tree differs')
    return rows


def ref(path):
    path = Path(path)
    raw = path.read_bytes()
    return {'path': path.relative_to(AUDIT / 'bundle').as_posix(),
            'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def put(name, raw):
    return ref(save(AUDIT / 'bundle' / name, raw))


def selection_inputs(plan):
    return {str(Path(row['manifest'])): row['manifest_sha256'] for row in plan['components'].values()} | {
        str(Path(row['image'])): row['image_sha256'] for row in plan['components'].values()}


def check_inputs(plan):
    require(sha256(Path(__file__).read_bytes()).hexdigest() == plan['driver_sha256'],
            'audit driver changed after preparation')
    require(sha256(COLD.read_bytes()).hexdigest() == COLD_SHA, 'original cold report changed')
    require(sha256(Path(plan['compiler']).read_bytes()).hexdigest() == COMPILER_SHA,
            'matching cold B3 changed')
    for path, pin in selection_inputs(plan).items():
        require(sha256(Path(path).read_bytes()).hexdigest() == pin, 'selected owner input changed')
    require(source_map() == read_json(AUDIT / 'source-before.json'), 'source bytes changed')


def prepare():
    require(os.geteuid() != 0 and platform.system() == 'Linux' and platform.machine() == 'x86_64',
            'expected nonroot Linux x86_64 production host')
    started = time.monotonic_ns()
    before = source_map()
    record(AUDIT / 'source-before.json', before)
    require(sha256(COLD.read_bytes()).hexdigest() == COLD_SHA, 'wrong original cold report')
    # Use the independently completed AI395 cold and its pinned B3 bytes.
    compiler = Path('/home/qq/hia-audit-38b4-20261213/common-7e9761-root-38b4/cold-v1/cold.cold/qualification.evidence/B3.image.bin').resolve(strict=True)
    require(sha256(compiler.read_bytes()).hexdigest() == COMPILER_SHA, 'wrong matching B3 image')
    from tools.build_hia_json_preflight import admit_cold_build
    admitted_sources = admit_cold_build(compiler.read_bytes(), COLD.read_bytes())
    from tools.build_hia_core_admission import build as build_core
    from tools.build_hia_arm64_scalar_lowering import build as build_lowering
    from tools.build_hia_arm64_object_container import build as build_container
    from tools.build_hia_json_decode import build as build_decode
    from tools.build_hia_json_canonical import build as build_canonical
    from tools.build_hia_arm64_scalar_packet import build as build_packet
    from hepta import hia_native_helpers as helpers
    builders = (('core', build_core), ('lowering', build_lowering), ('container', build_container),
                ('decode', build_decode), ('canonical', build_canonical), ('packet', build_packet))
    components = {}
    for name, builder in builders:
        begin = time.monotonic_ns()
        manifest = builder(AUDIT / ('qualified-' + name), compiler, COLD)
        data = read_json(manifest)
        image = (manifest.parent / data['image_path']).resolve(strict=True)
        components[name] = {'manifest': str(manifest),
            'manifest_sha256': sha256(manifest.read_bytes()).hexdigest(),
            'image': str(image), 'image_sha256': sha256(image.read_bytes()).hexdigest(),
            'elapsed_ns': time.monotonic_ns() - begin}
        print(json.dumps({'stage': 'component_built', 'role': name, **components[name]}), flush=True)
    fields = (PROFILE, *[value for name in ('lowering', 'container', 'core', 'decode', 'canonical', 'packet')
                        for value in (components[name]['manifest'], components[name]['manifest_sha256'])])
    with helpers.native_helpers_scope(core_arm64_object_owner=fields):
        owners = helpers.require_core_arm64_composition(fields)
    require(owners['compiler_sha256'] == COMPILER_SHA, 'six owners have wrong predecessor')
    from tools.hia_arm64_scalar_subjects import _source_pins, OWNER_SOURCES
    pins = _source_pins(before)
    source_ref = put('source-map.json', wire(before))
    owner_manifests = {}
    for role in OWNER_SOURCES:
        owner_manifests[role] = put('owners/' + role + '.manifest.json',
                                   Path(owners[role]['manifest_path']).read_bytes())
    from tools.qualify_hia_macos_arm64_scalar import fixture_files, fixtures
    fixture_refs = {name: put('fixtures/' + name, raw) for name, raw in fixture_files().items()}
    require(len(fixtures()) == 11 and sum(len(row['cases']) for row in fixtures()) == 868,
            'frozen workload inventory differs')
    plan = {'schema': 'hepta.audit.six-owner-production-plan.v1', 'source_commit': HEAD,
        'source_tree': TREE, 'source_manifest': source_ref, 'source_snapshot_sha256': pins['source_snapshot_sha256'],
        'source_files': len(before), 'source_bytes': sum(row['size'] for row in before.values()),
        'compiler': str(compiler), 'compiler_sha256': COMPILER_SHA, 'cold_report': str(COLD),
        'cold_report_sha256': COLD_SHA, 'components': components, 'owner_fields': list(fields),
        'cold_origin_host': 'ai395', 'production_host': 'ai395', 'new_cold_executed_here': True,
        'cold_invoked_by_producer_driver': False,
        'admitted_cold_source_files': len(admitted_sources),
        'owner_binding': owners, 'owner_manifests': owner_manifests, 'fixture_refs': fixture_refs,
        'targets': list(TARGETS), 'qualification_seconds_per_target': 180, 'cleanup_seconds': 3,
        'worker_seconds': 20, 'context_max_total_wall_ms': 60000, 'target_native_calls': 0,
        'driver_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'preparation_elapsed_ns': time.monotonic_ns() - started}
    check_inputs(plan)
    record(AUDIT / 'prepare-source-after.json', source_map())
    record(AUDIT / 'plan.json', plan)
    print(json.dumps({'status': 'PREPARED', 'plan_sha256': sha256(wire(plan)).hexdigest(),
                      'owner_count': 6, 'target_native_calls': 0}), flush=True)


def flags_for(plan, target):
    from hepta.hia_hosted_scalar_producer import MACOS_PROFILE, ANDROID_PROFILE
    flags = ['--hosted-scalar-object-profile', MACOS_PROFILE if target == TARGETS[0] else ANDROID_PROFILE,
             '--hosted-scalar-object-owner-profile', PROFILE]
    for name, flag in (('lowering', 'lowering'), ('container', 'container'), ('core', 'core-admission'),
                       ('decode', 'json-decode'), ('canonical', 'json-canonical'), ('packet', 'packet')):
        row = plan['components'][name]
        flags += ['--hosted-scalar-object-' + flag + '-manifest', row['manifest'],
                  '--hosted-scalar-object-' + flag + '-manifest-sha256', row['manifest_sha256']]
    return flags


def produce(target):
    from hepta.hia_agent_store import wire as request_wire
    from tools.hia_agent_native_qualification import Session, ToolClient
    from tools.qualify_hia_macos_arm64_scalar import fixture_files, fixtures
    plan = read_json(AUDIT / 'plan.json')
    check_inputs(plan)
    label = str(TARGETS.index(target))
    folder = AUDIT / ('target-' + label)
    state = folder / 'worker-state'
    commands = folder / 'commands'
    commands.mkdir(mode=0o700)
    flags = flags_for(plan, target)
    records, requests = [], {}
    identities = None
    profile_sha = None
    started = time.monotonic_ns()

    def worker(request=None):
        arguments = ['--installation-manifest'] if request is None else [
            '--state-root', str(state), '--request-json-stdin',
            '--expected-worker-sha256', identities['worker_sha256'],
            '--expected-backend-sha256', identities['backend_sha256'],
            '--expected-catalog-sha256', identities['catalog_sha256']]
        argv = [sys.executable, '-B', '-m', 'hepta.hia_agent_worker', *arguments, *flags]
        sequence = len(records)
        base = commands / ('%04d' % sequence)
        intent = {'argv': argv, 'cwd': str(SOURCE), 'timeout_seconds': 20,
                  'request_sha256': None if request is None else request['request_sha256']}
        record(str(base) + '.intent.json', intent)
        raw_request = b'' if request is None else request_wire(request)
        if request is not None:
            save(str(base) + '.request.json', raw_request)
        begin = time.monotonic_ns()
        try:
            done = subprocess.run(argv, input=raw_request, cwd=SOURCE, capture_output=True,
                                  timeout=20, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        except subprocess.TimeoutExpired as exc:
            out, err = exc.stdout or b'', exc.stderr or b''
            save(str(base) + '.stdout', out)
            save(str(base) + '.stderr', err)
            record(str(base) + '.terminal.json', {**intent, 'status': 'TIMEOUT',
                'elapsed_ns': time.monotonic_ns() - begin,
                'stdout_sha256': sha256(out).hexdigest(), 'stderr_sha256': sha256(err).hexdigest()})
            raise
        save(str(base) + '.stdout', done.stdout)
        save(str(base) + '.stderr', done.stderr)
        terminal = {**intent, 'returncode': done.returncode, 'elapsed_ns': time.monotonic_ns() - begin,
            'stdout_sha256': sha256(done.stdout).hexdigest(), 'stderr_sha256': sha256(done.stderr).hexdigest()}
        record(str(base) + '.terminal.json', terminal)
        records.append(terminal)
        require(done.returncode == 0, 'actual worker nonzero: ' + done.stderr.decode(errors='replace'))
        response = json.loads(done.stdout)
        if request is not None:
            requests[request['request_sha256']] = {'request': raw_request, 'report': done.stdout}
        return response

    identities = worker()
    require(set(identities) == {'worker_sha256', 'backend_sha256', 'catalog_sha256'}, 'installation keys differ')
    profile = {'schema': 'hepta.audit.native-arm64-worker-profile.v1', 'target': target,
               'operator_flags': flags, 'installation': identities}
    profile_sha = sha256(request_wire(profile)).hexdigest()
    record(folder / 'operator-profile.json', profile)
    record(folder / 'installation.json', identities)
    last_request = {}

    def call(tool, arguments):
        request = {'schema': 'hia-agent-worker-request-v1', 'tool': tool, 'arguments': arguments,
                   'profile_sha256': profile_sha, 'catalog_sha256': identities['catalog_sha256']}
        request['request_sha256'] = sha256(request_wire(request)).hexdigest()
        report = worker(request)
        require(report.get('schema') == 'hia-agent-worker-report-v1' and report.get('complete') is True,
                'actual worker report incomplete')
        require(all(report.get(key) == request[key] for key in
                    ('tool', 'request_sha256', 'profile_sha256', 'catalog_sha256')), 'report/request mismatch')
        require(all(report.get(key) == value for key, value in identities.items()), 'installation changed')
        require('native_helpers_sha256' not in report, 'unrelated helpers selected')
        last_request[tool] = request['request_sha256']
        return report['response']

    journal_path = folder / 'tool-journal.jsonl'
    journal = journal_path.open('xb', buffering=0)

    def log(value):
        journal.write(wire(value))
        os.fsync(journal.fileno())

    client = ToolClient(call, journal=log)
    rows = []
    try:
        session = Session(client, prefix='audit-7e9761-target-' + label)
        inputs = fixture_files()
        for item in fixtures():
            begin = time.monotonic_ns()
            name = item['name']
            raw = inputs[name + '.core.json']
            # Input publication precedes the next context's 60-second clock.
            raw_ref = session.artifact(raw.decode('utf-8'))
            require(raw_ref['sha256'] == sha256(raw).hexdigest(), 'raw fixture publication changed bytes')
            workload = {'schema': 'hepta.hia.agent.workload.v1', 'cases': [
                {'function': name, 'arguments': row['arguments'],
                 'expected': {'status': 'returned', 'values': [row['expected']]}} for row in item['cases']],
                'warmup_iterations': 0, 'repetitions': 1}
            objective = {'schema': 'hepta.hia.agent.objective.v1', 'metric': 'artifact_bytes',
                'required_claims': ['core_admission'], 'allow_unchanged': True, 'min_improvement_ratio': 0.0}
            session.freeze(workload, objective=objective, budget={'max_total_wall_ms': 60000})
            imported = client.result('hia_candidate', session.arguments(change={
                'kind': 'import', 'format': 'core-json', 'source': raw_ref}))
            import_wire = requests[last_request['hia_candidate']]
            program = imported['candidate']
            admitted = session.verify(program)
            require([row['claim'] for row in admitted['checks']] == ['core_admission'] and
                    [row['status'] for row in admitted['checks']] == ['proved'], 'Core admission not proved')
            arguments = session.arguments(candidate=program, backend_profile=session.backend,
                output_kind='object', codegen={'kind': 'canonical', 'lowering_profile': session.profiles['lowering']},
                verification_receipts=[admitted['verification_receipt']])
            emitted = client.result('hia_emit', arguments)
            emit_wire = requests[last_request['hia_emit']]
            # Export this completed context before creating any subsequent one.
            canonical = session.read(program)
            diagnostic = session.read(imported['diagnostics'])
            build = session.read(emitted['build_receipt'])
            obj = session.read(emitted['native_artifact'])
            prefix = 'subjects/' + label + '-' + name + '/'
            row = {'name': name, 'target': target,
                'raw_core': plan['fixture_refs'][name + '.core.json'],
                'cases': plan['fixture_refs'][name + '.cases.json'],
                'canonical_core': put(prefix + 'canonical-core.json', canonical),
                'object': put(prefix + 'object.o', obj),
                'import_diagnostics': put(prefix + 'import-diagnostics.json', diagnostic),
                'import_request': put(prefix + 'import-request.json', import_wire['request']),
                'import_report': put(prefix + 'import-report.json', import_wire['report']),
                'build_receipt': put(prefix + 'build-receipt.json', build),
                'worker_request': put(prefix + 'emit-request.json', emit_wire['request']),
                'worker_report': put(prefix + 'emit-report.json', emit_wire['report'])}
            rows.append(row)
            record(folder / ('subject-' + str(len(rows)) + '.json'), row)
            print(json.dumps({'stage': 'object_retained', 'target': target, 'name': name,
                'object_bytes': len(obj), 'object_sha256': sha256(obj).hexdigest(),
                'elapsed_ns': time.monotonic_ns() - begin, 'objects_completed': len(rows),
                'target_native_calls': 0}), flush=True)
        check_inputs(plan)
        record(folder / 'source-after.json', source_map())
        record(folder / 'subjects.json', rows)
        record(folder / 'production-result.json', {'status': 'OBJECT_PRODUCTION_COMPLETED',
            'objects': len(rows), 'target': target, 'installation': identities, 'profile_sha256': profile_sha,
            'source_tree': TREE, 'worker_processes': len(records), 'elapsed_ns': time.monotonic_ns() - started,
            'target_native_calls': 0, 'no_synthetic_subjects': True})
    finally:
        journal.close()
        record(folder / 'tool-calls.json', client.records)
        record(folder / 'commands.json', records)


def owned(target):
    from tools.hia_selfhost_process_owner import run_owned
    plan = read_json(AUDIT / 'plan.json')
    check_inputs(plan)
    folder = AUDIT / ('target-' + str(TARGETS.index(target)))
    folder.mkdir(mode=0o700)
    command = [sys.executable, '-B', str(Path(__file__).resolve()), 'produce', '--target', target]
    result = run_owned(command, cwd=SOURCE, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        stdout_path=folder / 'producer.stdout', stderr_path=folder / 'producer.stderr',
        receipt_path=folder / 'process-owner.original.json', qualification_seconds=180, cleanup_seconds=3)
    # The owner-created original receipt is never rewritten with enriched fields.
    record(folder / 'process-owner.returned.json', result)
    accepted = (result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0
        and result.get('supervisor_returncode') == 0 and result.get('timed_out') is False
        and result.get('exit_observed_before_deadline') is True
        and result.get('qualification_seconds') == 180 and result.get('cleanup_seconds') == 3
        and all(result.get('cleanup', {}).get(key) is True
                for key in ('complete', 'leader_reaped', 'observed_echild')))
    print(json.dumps({'target': target, 'accepted': accepted, 'owner': result}), flush=True)
    require(accepted, 'original target owner did not complete all work within 180+3')
    check_inputs(plan)


def finalize():
    from tools.hia_arm64_scalar_subjects import RetainedScalarSubjects, SCHEMA
    from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
    plan = read_json(AUDIT / 'plan.json')
    check_inputs(plan)
    rows, anchors = [], []
    for index, target in enumerate(TARGETS):
        folder = AUDIT / ('target-' + str(index))
        outcome = read_json(folder / 'production-result.json')
        require(outcome['status'] == 'OBJECT_PRODUCTION_COMPLETED' and outcome['objects'] == 11,
                'incomplete actual production')
        current = read_json(folder / 'subjects.json')
        require([(row['name'], row['target']) for row in current] == [(row['name'], target) for row in fixtures()],
                'target subject inventory differs')
        original_raw = (folder / 'process-owner.original.json').read_bytes()
        result_raw = (folder / 'process-owner.returned.json').read_bytes()
        result = json.loads(result_raw)
        require(result['receipt_sha256'] == sha256(original_raw).hexdigest(), 'original owner receipt hash differs')
        for key, value in json.loads(original_raw).items():
            require(result[key] == value, 'returned enriched result changed an original owner field')
        require(result['status'] == 'OWNED_PROCESS_COMPLETED' and result['returncode'] == 0
                and result['supervisor_returncode'] == 0, 'failed original owner')
        owner_ref = put('anchors/' + str(index) + '-owner-returned.json', result_raw)
        summary = {'schema': 'hepta.audit.six-owner-platform-producer.v1', 'status': 'PASS',
            'source_commit': HEAD, 'source_tree': TREE, 'target': target,
            'source_manifest_sha256': plan['source_manifest']['sha256'],
            'subject_records_sha256': sha256(wire(current)).hexdigest(),
            'owned_result_sha256': sha256(result_raw).hexdigest(),
            'original_owner_receipt_sha256': sha256(original_raw).hexdigest(),
            'objects': 11, 'target_native_calls': 0, 'installation': outcome['installation'],
            'profile_sha256': outcome['profile_sha256'], 'worker_processes': outcome['worker_processes'],
            'driver_sha256': plan['driver_sha256'], 'original_budget_seconds': 180, 'cleanup_seconds': 3}
        summary_ref = put('anchors/' + str(index) + '-summary.json', wire(summary))
        rows.extend(current)
        anchors.append({'target': target, 'summary': summary_ref, 'owner': owner_ref,
            'installation': outcome['installation'], 'profile_sha256': outcome['profile_sha256']})
    manifest = {'schema': SCHEMA, 'owner_profile': PROFILE,
        'producer_source': {'commit': HEAD, 'tree': TREE, 'files': plan['source_files'],
            'bytes': plan['source_bytes'], 'manifest': plan['source_manifest'],
            'source_snapshot_sha256': plan['source_snapshot_sha256']},
        'owner_binding': plan['owner_binding'], 'owner_manifests': plan['owner_manifests'],
        'producer_anchors': anchors, 'subjects': rows}
    path = save(AUDIT / 'bundle' / 'subjects-manifest.json', wire(manifest))
    pin = sha256(path.read_bytes()).hexdigest()
    actual = source_map()
    consumer = {name: row['sha256'] for name, row in actual.items()}
    observations = []
    for target in TARGETS:
        selected = RetainedScalarSubjects(path, pin, target=target, consumer_source=consumer,
                                           workload=fixtures(), fixtures=fixture_files())
        observations.append(selected.check())
    check_inputs(plan)
    record(AUDIT / 'source-after.json', actual)
    record(AUDIT / 'strict-reader.json', observations)
    result = {'schema': 'hepta.audit.six-owner-platform-production-complete.v1', 'status': 'PASS',
        'source_commit': HEAD, 'source_tree': TREE, 'source_files': len(actual),
        'manifest': str(path), 'manifest_sha256': pin, 'objects': len(rows),
        'targets': list(TARGETS), 'fixture_cases_per_target': 868, 'strict_reader_targets': 2,
        'target_native_calls': 0, 'target_execution_qualified': False,
        'original_e857_artifact_recovered': False, 'matching_source_cold_sha256': COLD_SHA,
        'cold_origin_host': 'ai395', 'production_host': 'ai395', 'new_cold_executed_here': True,
        'cold_invoked_by_producer_driver': False,
        'compiler_sha256': COMPILER_SHA, 'driver_sha256': plan['driver_sha256'],
        'source_before_after_identical': True}
    record(AUDIT / 'RESULT.json', result)
    print(json.dumps(result, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('prepare', 'owned', 'produce', 'finalize'))
    parser.add_argument('--target', choices=TARGETS)
    args = parser.parse_args()
    os.umask(0o077)
    if args.phase == 'prepare':
        prepare()
    elif args.phase in ('owned', 'produce'):
        require(args.target is not None, 'target selection required')
        (owned if args.phase == 'owned' else produce)(args.target)
    else:
        finalize()


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        traceback.print_exc()
        raise
