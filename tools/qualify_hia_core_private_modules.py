"""Twelve ordinary native calls for the frozen current-Core module candidate.

This development control preserves every request, owner receipt, complete
process stream, output and workspace. It never retries a failed case. Its only
target calls use the unchanged Linux process owner with 20+3 seconds and the
fixed stdlib child. Data readers do not grant arbitrary execution authority.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys
import time
import traceback
import types

MAX_NATIVE_CALLS = 12
SEEN = {}
CASES = []
PLAN = {}
OUT = None
SOURCE_ROOT = None
PRIVATE_BINDINGS = {}


def need(value, message):
    if not value:
        raise ValueError(message)


def physical(path):
    value = path.lstat()
    need(stat.S_ISREG(value.st_mode) and value.st_nlink == 1
         and not any(part.is_symlink() for part in (path, *path.parents)),
         'ordinary single-link bound source required')
    return tuple(getattr(value, field) for field in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def read(path, expected=None):
    path = Path(path).absolute()
    before = physical(path)
    raw = path.read_bytes()
    need(physical(path) == before and len(raw) == before[6], 'bound file changed during full read')
    digest = sha256(raw).hexdigest()
    row = {'bytes': len(raw), 'sha256': digest, 'physical': before}
    if expected is not None:
        need(len(raw) == expected['bytes'] and digest == expected['sha256'], 'full input content pin differs')
    need(str(path) not in SEEN or SEEN[str(path)] == row, 'bound file changed from first complete read')
    SEEN[str(path)] = row
    return raw


def write(path, raw, readonly=False):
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
    read(path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    read(path)
    return module


def custody(report):
    need(report['schema'] == 'hepta.hia.selfhost-process-owner.v1'
         and report['qualification_seconds'] == 20 and report['cleanup_seconds'] == 3
         and report['status'] == 'OWNED_PROCESS_COMPLETED'
         and report['returncode'] == 0 and report['supervisor_returncode'] == 0
         and report['qualification_started'] is True and report['subreaper_enabled'] is True
         and report['exit_observed_before_deadline'] is True and report['timed_out'] is False
         and report['event_overflow'] is False and report['interrupted_signals'] == [],
         'native owner did not complete the exact successful call')
    cleanup = report['cleanup']
    need(cleanup['complete'] is True and cleanup['observed_echild'] is True
         and cleanup['leader_reaped'] is True and cleanup['deadline_exceeded'] is False
         and cleanup['remaining_direct_children'] == [] and cleanup['errors'] == []
         and 0 <= cleanup['elapsed_ns'] <= 3000000000
         and not any(event.get('kind') == 'owned_child_sigkill' for event in report['events']),
         'native owner did not establish complete terminal custody')


def invoke(label, image, source, profile, *, budget=3221225728):
    need(len(CASES) < MAX_NATIVE_CALLS, 'fixed native call count exhausted')
    need(type(budget) is int and budget in (3221225728, (6291456 << 9) | 2)
         and (budget == 3221225728 or profile.startswith('private-')),
         'positive call budget must be the initial word or explicit private depth-two control')
    number = len(CASES) + 1
    case = OUT / ('%02d-' % number + label)
    case.mkdir(mode=0o700)
    image_raw = read(image)
    if profile.startswith('private-'):
        need(str(image) in PRIVATE_BINDINGS, 'private execution needs complete retained native link inputs')
        framed, retained_packets = PRIVATE_BINDINGS[str(image)]
        verified = image_reader.decode_private_image(image_raw, framed, retained_packets,
            expected_sha256=sha256(image_raw).hexdigest(), expected_link_sha256=sha256(framed).hexdigest())
        json_write(case / 'IMMEDIATE_PRIVATE_DATA_CHECK.json', asdict(verified))
    source_path = write(case / 'input.bin', source, readonly=True)
    source_raw = read(source_path)
    linker = profile in ('module-linker-flat', 'private-module-linker')
    capacity, workspace_size = ((8 << 20, 16 << 20) if linker else (1 << 20, 1 << 20))
    request = {'profile': profile, 'image': str(image), 'image_sha256': sha256(image_raw).hexdigest(),
               'source': str(source_path), 'source_sha256': sha256(source_raw).hexdigest(),
               'capacity': capacity, 'workspace_bytes': workspace_size, 'budget': budget,
               'output_fill': 165, 'workspace_fill': 0}
    request_path = json_write(case / 'request.json', request)
    request_raw = read(request_path)
    child = SOURCE_ROOT / 'tools/hia_core_private_module_child.py'
    before_child = read(child)
    row = {'number': number, 'label': label, 'profile': profile,
           'request_sha256': sha256(request_raw).hexdigest(), 'budget': budget, 'passed': False}
    CASES.append(row)
    json_write(case / 'STARTED.json', row)
    report = owner.run_owned(
        [sys.executable, '-I', '-S', '-B', str(child), str(request_path), sha256(request_raw).hexdigest()],
        cwd=case, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'},
        stdout_path=case / 'stdout.log', stderr_path=case / 'stderr.log',
        receipt_path=case / 'owner.json', qualification_seconds=20, cleanup_seconds=3)
    row['owner'] = report
    custody(report)
    stdout, stderr = read(case / 'stdout.log'), read(case / 'stderr.log')
    need(not stderr, 'native child wrote unexpected stderr')
    observed = json.loads(stdout)
    need(observed['schema'] == 'hia.core-private-native-child.v1'
         and observed['status'] == 'returned' and observed['profile'] == profile
         and observed['image_sha256'] == sha256(image_raw).hexdigest()
         and observed['source_sha256'] == sha256(source_raw).hexdigest()
         and observed['source_unchanged'] is True and observed['image_unchanged'] is True
         and observed['input_files_unchanged'] is True
         and observed['forbidden_project_modules_loaded'] == []
         and observed['budget'] == budget
         and observed['output_bytes'] == capacity and observed['workspace_bytes'] == workspace_size,
         'native response differs from exact request')
    output, workspace = read(case / 'output.bin'), read(case / 'workspace.bin')
    need(len(output) == capacity and len(workspace) == workspace_size
         and sha256(output).hexdigest() == observed['output_sha256']
         and sha256(workspace).hexdigest() == observed['workspace_sha256'],
         'retained output/workspace bytes differ from child')
    size = observed['result_u64']
    need(type(size) is int and 0 < size <= capacity, 'native compiler/linker refused or returned an invalid size')
    need(output[size:] == bytes([165]) * (capacity - size), 'native producer wrote beyond reported result')
    artifact = write(OUT / 'artifacts' / (label + '.bin'), output[:size], readonly=True)
    read(artifact)
    need(read(image) == image_raw and read(source_path) == source_raw
         and read(child) == before_child, 'native call input postflight differs')
    row.update(passed=True, result_bytes=size, result_sha256=sha256(output[:size]).hexdigest(),
               artifact=str(artifact), native_elapsed_ns=observed['native_elapsed_ns'],
               owner_complete=True)
    json_write(case / 'RESULT.json', row)
    print(json.dumps({key: row[key] for key in ('number', 'label', 'passed', 'result_bytes', 'result_sha256')}), flush=True)
    return artifact


def packet_for_source(raw, module):
    functions = cut.inspect_source(raw, sha256(raw).hexdigest())
    return cut.pack_module(module, functions, (), ('f0',))


def link_packet(objects, entry_module):
    admitted = packet.decode_packet(modules[entry_module])
    need(admitted.exports == ('f0',), 'fixed phase1 entry must export only original f0')
    signature = next(fn for fn in admitted.functions if fn.name == 'f0').signature(entry_module)
    entry = signature.private_symbol().encode()
    framed = struct.pack('<8s3Q', b'HIACPL01', len(objects), len(entry), 1) + entry
    for _, path in objects:
        raw = read(path)
        framed += struct.pack('<Q', len(raw)) + raw
    need(len(framed) <= 8 << 20, 'link frame exceeds unchanged bounded profile')
    return framed


def emit_object(label, producer, module):
    result = invoke(label, producer, modules[module], 'module-object-flat')
    decoded = elf.decode_private_object(read(result), modules[module])
    json_write(OUT / (label + '.object-data.json'), asdict(decoded))
    return result


def emit_link(label, linker, objects, entry_module):
    framed = link_packet(objects, entry_module)
    result = invoke(label, linker, framed, 'module-linker-flat')
    decoded = image_reader.decode_private_image(read(result), framed,
                                                tuple(modules[name] for name, _ in objects))
    PRIVATE_BINDINGS[str(result)] = (framed, tuple(modules[name] for name, _ in objects))
    json_write(OUT / (label + '.image-data.json'), asdict(decoded))
    return result


def main():
    global PLAN, OUT, SOURCE_ROOT, owner, cut, packet, elf, image_reader, modules
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    plan_raw = read(args.plan)
    PLAN = json.loads(plan_raw)
    need(PLAN['schema'] == 'hia.current-core-private-native-phase1.v1'
         and PLAN['native_calls'] == MAX_NATIVE_CALLS and PLAN['native_execution_authorized'] is True,
         'the exact reviewed phase1 plan is required')
    OUT, SOURCE_ROOT = Path(PLAN['output']), Path(PLAN['source_root'])
    OUT.mkdir(mode=0o700)
    (OUT / 'artifacts').mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hia.current-core-private-native-phase1-result.v1', 'passed': False,
              'plan_sha256': sha256(plan_raw).hexdigest(), 'cases': CASES,
              'no_retries': True, 'whole_language_qualified': False,
              'full_toolchain_cycle_complete': False, 'negative_native_controls_complete': False}
    try:
        for entry in PLAN['inputs']:
            read(Path(entry['local']), entry)
        namespace = types.ModuleType('hepta')
        namespace.__path__ = [str(SOURCE_ROOT / 'hepta')]
        sys.modules['hepta'] = namespace
        packet = load('hepta.hia_core_private_module_packet', SOURCE_ROOT / 'hepta/hia_core_private_module_packet.py')
        elf = load('hepta.hia_core_private_elf', SOURCE_ROOT / 'hepta/hia_core_private_elf.py')
        image_reader = load('hepta.hia_core_private_image', SOURCE_ROOT / 'hepta/hia_core_private_image.py')
        cut = load('core_cut_source_only', SOURCE_ROOT / 'tools/hia_selfhost_module_cut.py')
        owner = load('fixed_hia_process_owner', SOURCE_ROOT / 'tools/hia_selfhost_process_owner.py')
        seed, original = Path(PLAN['seed']), read(Path(PLAN['core_source']))
        object_source = read(SOURCE_ROOT / 'examples/hia_bootstrap/core_private_module_object.hepta')
        linker_source = read(SOURCE_ROOT / 'examples/hia_bootstrap/core_private_module_linker.hepta')
        modules = {name: read(Path(path)) for name, path in PLAN['core_packets'].items()}
        modules['core_module_object'] = packet_for_source(object_source, 'core_module_object')
        modules['core_module_linker'] = packet_for_source(linker_source, 'core_module_linker')
        for name, raw in modules.items():
            packet.decode_packet(raw)
            write(OUT / (name + '.packet'), raw, readonly=True)
        producer = invoke('bootstrap-module-object', seed, object_source, 'bootstrap-flat')
        linker = invoke('bootstrap-module-linker', seed, linker_source, 'bootstrap-flat')
        baseline = invoke('baseline-full-core', seed, original, 'bootstrap-flat')
        need(read(baseline) == read(seed), 'current full-Core seed self-roundtrip differs')
        library = emit_object('core-library-object', producer, 'core_library')
        entry = emit_object('core-entry-object', producer, 'core_entry')
        producer_object = emit_object('producer-own-object', producer, 'core_module_object')
        linker_object = emit_object('linker-own-object', producer, 'core_module_linker')
        linked_core = emit_link('core-private-image', linker,
                               (('core_library', library), ('core_entry', entry)), 'core_entry')
        linked_producer = emit_link('producer-private-image', linker,
                                   (('core_module_object', producer_object),), 'core_module_object')
        linked_linker = emit_link('linker-private-image', linker,
                                 (('core_module_linker', linker_object),), 'core_module_linker')
        reversed_core = emit_link('core-private-image-reversed', linker,
                                 (('core_entry', entry), ('core_library', library)), 'core_entry')
        rebuilt = invoke('private-core-self-roundtrip', linked_core, original, 'private-core')
        need(read(rebuilt) == read(baseline) and len(CASES) == MAX_NATIVE_CALLS,
             'split current Core did not reproduce the exact native baseline')
        result.update(passed=True, current_core_original_body_functions=127,
                      module_producer_and_linker_both_emitted_through_same_28_op_profile=True,
                      original_private_core_self_roundtrip_equal=True,
                      artifacts={'producer_flat': str(producer), 'linker_flat': str(linker),
                                 'baseline': str(baseline), 'core_image': str(linked_core),
                                 'producer_image': str(linked_producer), 'linker_image': str(linked_linker),
                                 'core_image_reversed': str(reversed_core)})
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        stable = True
        for path, expected in tuple(SEEN.items()):
            try:
                read(Path(path), expected)
            except BaseException:
                stable = False
        result.update(all_complete_inputs_stable=stable, native_calls_started=len(CASES),
                      native_calls_passed=sum(row['passed'] for row in CASES),
                      elapsed_ns=time.monotonic_ns() - started, complete_inputs=len(SEEN),
                      complete_input_bytes=sum(row['bytes'] for row in SEEN.values()))
        result['passed'] = result['passed'] and stable
        json_write(OUT / 'INPUTS.private.json', SEEN)
        json_write(OUT / 'RESULT.json', result)
    print(json.dumps({key: result[key] for key in (
        'passed', 'native_calls_started', 'native_calls_passed', 'all_complete_inputs_stable',
        'full_toolchain_cycle_complete', 'negative_native_controls_complete')}), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

