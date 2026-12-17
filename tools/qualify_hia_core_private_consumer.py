"""Four finite native controls for the explicit file-based private consumer.

One pinned flat compiler produces a reference for a new small HIA program.
Three ordinary CLI invocations use the portable Core/producer/linker entries.
New program outputs are retained and checked as data, never executed.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import time
import traceback


SEEN = {}


def need(value, message):
    if not value:
        raise ValueError(message)


def physical(path):
    value = path.lstat()
    need(stat.S_ISREG(value.st_mode) and value.st_nlink == 1
         and not any(item.is_symlink() for item in (path, *path.parents)), 'ordinary bound input required')
    return tuple(getattr(value, field) for field in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def read(path, expected=None):
    path = Path(path).absolute()
    before = physical(path)
    raw = path.read_bytes()
    need(physical(path) == before and len(raw) == before[6], 'full input changed during read')
    row = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'physical': before}
    need(expected is None or all(row[key] == expected[key] for key in ('bytes', 'sha256')), 'complete input pin differs')
    need(str(path) not in SEEN or SEEN[str(path)] == row, 'input changed since its first full read')
    SEEN[str(path)] = row
    return raw


def write(path, raw, *, readonly=False):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if readonly:
        path.chmod(0o400)
    return path


def json_write(path, value):
    return write(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def load(name, path):
    raw = read(path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    need(read(path) == raw, 'source module changed while loading')
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    plan_raw = read(args.plan)
    plan = json.loads(plan_raw)
    need(plan['schema'] == 'hia.current-core-private-consumer-smoke.v1'
         and plan['native_execution_authorized'] is True and plan['native_calls'] == 4,
         'the reviewed four-call consumer plan is required')
    root, bundle, out = (Path(plan[key]) for key in ('source_root', 'bundle', 'output'))
    need(root == Path(__file__).absolute().parents[1] and not out.exists()
         and shutil.disk_usage(out.parent).free >= 192 << 20, 'source root, new output, or retention capacity differs')
    for row in plan['inputs']:
        read(Path(row['local']), row)
    out.mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hia.current-core-private-consumer-smoke-result.v1', 'passed': False,
        'plan_sha256': sha256(plan_raw).hexdigest(), 'no_retries': True,
        'new_program_artifacts_executed': False, 'source_body_to_ISA_refinement_proved': False,
        'whole_tree_release_qualified': False, 'cli_invocations': []}
    try:
        emitter = load('fixed_private_consumer_smoke', root / 'tools/emit_hia_core_private_backend.py')
        with emitter.checked_consumer(root) as consumer:
            checked = consumer.check_bundle(root, bundle)
            json_write(out / 'BUNDLE_DATA_CHECK.json', checked)
            with consumer.checked_builder(root) as builder:
                profile = json.loads(read(root / builder.PROFILE_PATH))
                inputs = {row['path']: builder.bind(root / row['path'],
                          {key: row[key] for key in ('bytes', 'sha256')}) for row in profile['inputs']}
                source, module_packet = read(Path(plan['fixture_source'])), read(Path(plan['fixture_packet']))
                with builder.dependencies(inputs, native=True) as deps:
                    calls = deps.calls
                    calls.MAX_NATIVE_CALLS = 1
                    calls.OUT, calls.SOURCE_ROOT = out / 'reference', root
                    calls.OUT.mkdir(mode=0o700)
                    (calls.OUT / 'artifacts').mkdir(mode=0o700)
                    calls.owner, calls.cut, calls.packet = deps.owner, deps.cut, deps.packet
                    calls.elf, calls.image_reader = deps.elf, deps.image
                    seed = bundle / 'bootstrap/selfhost.flat'
                    read(seed, profile['seed'])
                    reference = calls.invoke('new-program-flat-reference', seed, source, 'bootstrap-flat')
                    reference_raw = read(reference)
                    for path, expected in tuple(calls.SEEN.items()):
                        calls.read(Path(path), expected)
                    calls.json_write(calls.OUT / 'INPUTS.private.json', calls.SEEN)
                    calls.json_write(calls.OUT / 'RESULT.json', {'passed': True, 'cases': calls.CASES,
                        'native_calls_started': 1, 'native_calls_passed': 1, 'all_complete_inputs_stable': True})
                    result['reference'] = {'bytes': len(reference_raw), 'sha256': sha256(reference_raw).hexdigest()}

                    def invoke_cli(operation, source_path, packets=()):
                        for name, expected in tuple(SEEN.items()):
                            read(Path(name), expected)
                        target = out / ('consumer-' + operation)
                        command = [sys.executable, '-I', '-S', '-B',
                            str(root / 'tools/emit_hia_core_private_backend.py'), '--bundle', str(bundle),
                            '--operation', operation, '--input', str(source_path), '--output', str(target)]
                        for path in packets:
                            command.extend(('--module-packet', str(path)))
                        json_write(out / (operation + '.command.json'), {'command': command})
                        stdout, stderr = out / (operation + '.stdout.log'), out / (operation + '.stderr.log')
                        with stdout.open('xb') as out_stream, stderr.open('xb') as err_stream:
                            process = subprocess.Popen(command, cwd=root,
                                env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'}, stdin=subprocess.DEVNULL,
                                stdout=out_stream, stderr=err_stream)
                            code = process.wait()
                        row = {'operation': operation, 'returncode': code,
                            'stdout_sha256': sha256(read(stdout)).hexdigest(),
                            'stderr_sha256': sha256(read(stderr)).hexdigest(), 'passed': False}
                        result['cli_invocations'].append(row)
                        need(code == 0 and read(stderr) == b'', 'ordinary consumer CLI failed')
                        report = json.loads(read(target / 'EMIT_RESULT.json'))
                        need(report['passed'] is True and report['operation'] == operation
                             and report['native_calls_started'] == report['native_calls_passed'] == 1
                             and report['all_complete_inputs_stable'] is True
                             and report['new_artifact_executed'] is False
                             and report['new_artifact_execution_authorized'] is False,
                             'ordinary consumer did not establish its exact one-call result')
                        artifact = target / 'artifact.bin'
                        raw = read(artifact, report['artifact_identity'])
                        row.update(passed=True, artifact_identity=report['artifact_identity'])
                        print(json.dumps({'operation': operation, 'passed': True, **report['artifact_identity']}), flush=True)
                        return artifact, raw

                    assembled_path, assembled = invoke_cli('assemble', Path(plan['fixture_source']))
                    need(assembled == reference_raw, 'loaded private Core differs from complete flat reference')
                    need(read(out / 'consumer-assemble/records/01-emit-assemble/output.bin')
                         == read(out / 'reference/01-new-program-flat-reference/output.bin'),
                         'complete one MiB output buffers differ')
                    object_path, obj = invoke_cli('object', Path(plan['fixture_packet']))
                    decoded_object = deps.elf.decode_private_object(obj, module_packet)
                    packet = deps.packet.decode_packet(module_packet)
                    signature = next(fn for fn in packet.functions if fn.name == 'f0').signature(packet.module)
                    symbol = signature.private_symbol().encode()
                    framed = struct.pack('<8s3Q', b'HIACPL01', 1, len(symbol), 1) + symbol + struct.pack('<Q', len(obj)) + obj
                    link_path = write(out / 'agent_math.link-packet', framed, readonly=True)
                    read(link_path)
                    linked_path, linked = invoke_cli('link', link_path, (Path(plan['fixture_packet']),))
                    decoded_image = deps.image.decode_private_image(linked, framed, (module_packet,))
                    result.update(passed=True, complete_core_reference_equal=True,
                        complete_core_output_buffer_equal=True, actual_object_module=decoded_object.module,
                        actual_private_entry_symbol=decoded_image.entry_signature.private_symbol(),
                        artifacts={'assembled': str(assembled_path), 'object': str(object_path), 'linked': str(linked_path)})
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        stable = True
        for path, expected in tuple(SEEN.items()):
            try:
                read(Path(path), expected)
            except BaseException:
                stable = False
        calls_started = len(tuple(out.rglob('STARTED.json')))
        result.update(all_complete_inputs_stable=stable, native_calls_started=calls_started,
                      elapsed_ns=time.monotonic_ns() - started)
        result['passed'] = result['passed'] and stable and calls_started == 4
        json_write(out / 'INPUTS.private.json', SEEN)
        json_write(out / 'RESULT.json', result)
    print(json.dumps({key: result[key] for key in ('passed', 'native_calls_started',
        'all_complete_inputs_stable', 'new_program_artifacts_executed')}), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
