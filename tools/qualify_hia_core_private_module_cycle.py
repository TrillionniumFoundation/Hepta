"""Fixed private-toolchain cycle and native refusal controls after phase1.

The initial phase remains immutable. Every target is a retained native product
with a full independent image/relocation binding; each new call has a fresh
20+3-second instance of the unchanged Linux process owner. There are exactly
41 declared calls and no retry or timing fallback.
"""
from __future__ import annotations
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import signal
import struct
import sys
import time
import traceback
import types

CALLS = 41
BUDGET = 3221225728
STACK_DEPTH_ONE = (6291456 << 9) | 1
STACK_DEPTH_TWO = (6291456 << 9) | 2
INVALID = 0xffffffff
NO_SPACE = 0xfffffffe


def check(value, reason):
    if not value:
        raise ValueError(reason)


def negative(label, target, source, profile, *, result=None, trap=False, budget=BUDGET,
             prefix=b'', capacity=None, workspace=None, workspace_unchanged=False):
    check(len(base.CASES) < CALLS and ((result is not None) != trap), 'invalid fixed negative control')
    number = len(base.CASES) + 1
    directory = base.OUT / ('%02d-' % number + label)
    directory.mkdir(mode=0o700)
    target_raw = base.read(target)
    check(str(target) in base.PRIVATE_BINDINGS, 'negative call lacks the full actual native image binding')
    framed, retained_packets = base.PRIVATE_BINDINGS[str(target)]
    decoded = base.image_reader.decode_private_image(target_raw, framed, retained_packets,
        expected_sha256=sha256(target_raw).hexdigest(), expected_link_sha256=sha256(framed).hexdigest())
    base.json_write(directory / 'IMMEDIATE_PRIVATE_DATA_CHECK.json', asdict(decoded))
    linker = profile == 'private-module-linker'
    cap = (8 << 20 if linker else 1 << 20) if capacity is None else capacity
    work = (16 << 20 if linker else 1 << 20) if workspace is None else workspace
    source_path = base.write(directory / 'input.bin', source, readonly=True)
    request = {'profile': profile, 'image': str(target), 'image_sha256': sha256(target_raw).hexdigest(),
               'source': str(source_path), 'source_sha256': sha256(source).hexdigest(),
               'capacity': cap, 'workspace_bytes': work, 'budget': budget,
               'output_fill': 165, 'workspace_fill': 195}
    request_path = base.json_write(directory / 'request.json', request)
    request_raw = base.read(request_path)
    child = base.SOURCE_ROOT / 'tools/hia_core_private_module_child.py'
    child_raw = base.read(child)
    row = {'number': number, 'label': label, 'profile': profile, 'passed': False,
           'expected': 'real SIGILL' if trap else result, 'budget': budget}
    base.CASES.append(row)
    base.json_write(directory / 'STARTED.json', row)
    owner_report = base.owner.run_owned(
        [sys.executable, '-I', '-S', '-B', str(child), str(request_path), sha256(request_raw).hexdigest()],
        cwd=directory, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'},
        stdout_path=directory / 'stdout.log', stderr_path=directory / 'stderr.log',
        receipt_path=directory / 'owner.json', qualification_seconds=20, cleanup_seconds=3)
    row['owner'] = owner_report
    if trap:
        report = owner_report
        clean = report['cleanup']
        check(report['schema'] == 'hepta.hia.selfhost-process-owner.v1'
              and report['qualification_seconds'] == 20 and report['cleanup_seconds'] == 3
              and report['status'] == 'QUALIFICATION_FAILED'
              and report['returncode'] == -signal.SIGILL and report['supervisor_returncode'] == 1
              and report['qualification_started'] is True and report['subreaper_enabled'] is True
              and report['exit_observed_before_deadline'] is True and report['timed_out'] is False
              and report['event_overflow'] is False and report['interrupted_signals'] == [],
              'expected a real native SIGILL, not a Python refusal or timeout')
        check(clean['complete'] is True and clean['observed_echild'] is True
              and clean['leader_reaped'] is True and clean['deadline_exceeded'] is False
              and clean['remaining_direct_children'] == [] and clean['errors'] == []
              and 0 <= clean['elapsed_ns'] <= 3000000000
              and not any(e.get('kind') == 'owned_child_sigkill' for e in report['events']),
              'native trap owner did not establish terminal custody')
    else:
        base.custody(owner_report)
    stdout, stderr = base.read(directory / 'stdout.log'), base.read(directory / 'stderr.log')
    check(not stderr, 'negative native child has unexpected Python/system stderr')
    output_raw = base.read(directory / 'output.bin')
    workspace_raw = base.read(directory / 'workspace.bin')
    check(len(output_raw) == max(1, cap) and len(workspace_raw) == max(1, work),
          'negative shared-buffer allocated extent differs')
    check(len(prefix) <= cap and output_raw == prefix + bytes([165]) * (max(1, cap) - len(prefix)),
          'negative control changed a future output byte or zero-capacity sentinel')
    if workspace_unchanged or work == 0:
        check(workspace_raw == bytes([195]) * max(1, work),
              'pre-effect refusal changed workspace or its zero-capacity sentinel')
    if trap:
        check(stdout == b'', 'a trapping native call unexpectedly returned a Python report')
    else:
        observed = json.loads(stdout)
        check(observed['schema'] == 'hia.core-private-native-child.v1'
              and observed['status'] == 'returned' and observed['profile'] == profile
              and observed['result_u64'] == result
              and observed['image_sha256'] == sha256(target_raw).hexdigest()
              and observed['source_sha256'] == sha256(source).hexdigest()
              and observed['source_unchanged'] is True and observed['image_unchanged'] is True
              and observed['input_files_unchanged'] is True
              and observed['zero_length_sentinels_unchanged'] is True
              and observed['forbidden_project_modules_loaded'] == []
              and observed['budget'] == budget and observed['output_bytes'] == cap
              and observed['workspace_bytes'] == work
              and observed['output_sha256'] == sha256(output_raw[:cap]).hexdigest()
              and observed['workspace_sha256'] == sha256(workspace_raw[:work]).hexdigest(),
              'native refusal response differs from the exact request')
    check(base.read(target) == target_raw and base.read(source_path) == source
          and base.read(child) == child_raw, 'negative control input postflight differs')
    row.update(passed=True, retained_output_bytes=len(output_raw), retained_workspace_bytes=len(workspace_raw),
               output_sha256=sha256(output_raw).hexdigest(), workspace_sha256=sha256(workspace_raw).hexdigest())
    base.json_write(directory / 'RESULT.json', row)
    print(json.dumps({k: row[k] for k in ('number', 'label', 'passed', 'expected', 'budget')}), flush=True)


def frame(objects, entry_module, override_entry=None):
    admitted = base.packet.decode_packet(base.modules[entry_module])
    entry = next(fn for fn in admitted.functions if fn.name == 'f0').signature(entry_module).private_symbol().encode()
    if override_entry is not None:
        entry = override_entry
    raw = struct.pack('<8s3Q', b'HIACPL01', len(objects), len(entry), 1) + entry
    for _, body in objects:
        raw += struct.pack('<Q', len(body)) + body
    return raw


def obj(label, module):
    target = base.invoke(label, producer, base.modules[module], 'private-module-object')
    decoded = base.elf.decode_private_object(base.read(target), base.modules[module])
    base.json_write(base.OUT / (label + '.object-data.json'), asdict(decoded))
    return target


def link(label, inputs, entry_module):
    raw = frame(tuple((name, base.read(path)) for name, path in inputs), entry_module)
    target = base.invoke(label, linker, raw, 'private-module-linker')
    packets = tuple(base.modules[name] for name, _ in inputs)
    decoded = base.image_reader.decode_private_image(base.read(target), raw, packets)
    base.PRIVATE_BINDINGS[str(target)] = (raw, packets)
    base.json_write(base.OUT / (label + '.image-data.json'), asdict(decoded))
    return target


def same(left, right, label):
    check(base.read(left) == base.read(right), label + ' complete native bytes differ')


def add_fixture(module, raw, imports=(), exported='f0', *, expect_admission=True, artifact_name=None):
    functions = base.cut.inspect_source(raw, sha256(raw).hexdigest(), imports=imports)
    framed = base.cut.pack_module(module, functions, imports, (exported,))
    if expect_admission:
        base.packet.decode_packet(framed)
    base.modules[module] = framed
    base.write(base.OUT / ((artifact_name or module) + '.packet'), framed, readonly=True)
    return framed


def bad_bool_interface(raw):
    data = bytearray(raw)
    count = struct.unpack_from('<Q', data, 24)[0]
    pos = 64 + struct.unpack_from('<Q', data, 16)[0]
    changed = 0
    for _ in range(count):
        words = struct.unpack_from('<22Q', data, pos)
        alias = bytes(data[pos + 176:pos + 176 + words[0]])
        if alias == b'f110':
            check(words[3] == 3 and words[6:9] == (5, 7, 1), 'actual bool import interface changed')
            struct.pack_into('<Q', data, pos + 48, 1)
            changed += 1
        pos += 176 + sum(words[:3])
    check(changed == 1, 'exactly one real cross-module bool interface required')
    return bytes(data)


def main():
    global base, producer, linker
    check(len(sys.argv) == 3 and sys.argv[1] == '--plan', 'exact frozen cycle plan required')
    plan_path = Path(sys.argv[2]).absolute()
    plan_raw = plan_path.read_bytes()
    plan = json.loads(plan_raw)
    check(plan['schema'] == 'hia.current-core-private-native-phase2.v1'
          and plan['native_calls'] == CALLS and plan['native_execution_authorized'] is True,
          'exact reviewed phase2 plan required')
    source_root = Path(plan['source_root'])
    spec = importlib.util.spec_from_file_location('fixed_phase1_data_and_owner_helpers',
                                                source_root / 'tools/qualify_hia_core_private_modules.py')
    base = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = base
    spec.loader.exec_module(base)
    base.OUT = Path(plan['output'])
    base.SOURCE_ROOT = source_root
    base.MAX_NATIVE_CALLS = CALLS
    base.OUT.mkdir(mode=0o700)
    (base.OUT / 'artifacts').mkdir(mode=0o700)
    started = time.monotonic_ns()
    result = {'schema': 'hia.current-core-private-native-phase2-result.v1', 'passed': False,
              'plan_sha256': sha256(plan_raw).hexdigest(), 'cases': base.CASES,
              'full_toolchain_cycle_complete': False, 'negative_native_controls_complete': False,
              'whole_language_qualified': False, 'no_retries': True}
    try:
        base.read(plan_path)
        for entry in plan['inputs']:
            base.read(Path(entry['local']), entry)
        namespace = types.ModuleType('hepta')
        namespace.__path__ = [str(source_root / 'hepta')]
        sys.modules['hepta'] = namespace
        base.packet = base.load('hepta.hia_core_private_module_packet', source_root / 'hepta/hia_core_private_module_packet.py')
        base.elf = base.load('hepta.hia_core_private_elf', source_root / 'hepta/hia_core_private_elf.py')
        base.image_reader = base.load('hepta.hia_core_private_image', source_root / 'hepta/hia_core_private_image.py')
        base.cut = base.load('phase2_cut_source_only', source_root / 'tools/hia_selfhost_module_cut.py')
        base.owner = base.load('fixed_hia_process_owner', source_root / 'tools/hia_selfhost_process_owner.py')
        fixtures = base.load('phase2_exact_hia_fixtures', source_root / 'tools/hia_core_private_native_fixtures.py')
        previous = Path(plan['phase1_output'])
        old_result = json.loads(base.read(previous / 'RESULT.json'))
        check(old_result['passed'] is True and old_result['native_calls_passed'] == 12
              and old_result['all_complete_inputs_stable'] is True, 'exact successful phase1 required')
        baseline = {row['label']: Path(row['artifact']) for row in old_result['cases']}
        base.modules = {name: base.read(previous / (name + '.packet')) for name in
                        ('core_library', 'core_entry', 'core_module_object', 'core_module_linker')}
        bindings = (
            ('core-private-image', '08-core-private-image', ('core_library', 'core_entry')),
            ('producer-private-image', '09-producer-private-image', ('core_module_object',)),
            ('linker-private-image', '10-linker-private-image', ('core_module_linker',)),
            ('core-private-image-reversed', '11-core-private-image-reversed', ('core_entry', 'core_library')),
        )
        for label, case, module_names in bindings:
            target = baseline[label]
            raw = base.read(previous / case / 'input.bin')
            packets = tuple(base.modules[name] for name in module_names)
            base.image_reader.decode_private_image(base.read(target), raw, packets)
            base.PRIVATE_BINDINGS[str(target)] = (raw, packets)
        producer, linker, core = (baseline[name] for name in
                                  ('producer-private-image', 'linker-private-image', 'core-private-image'))
        original = base.read(Path(plan['core_source']))
        psource = base.read(source_root / 'examples/hia_bootstrap/core_private_module_object.hepta')
        lsource = base.read(source_root / 'examples/hia_bootstrap/core_private_module_linker.hepta')
        same(base.invoke('core-rebuilds-producer', core, psource, 'private-core'),
             baseline['bootstrap-module-object'], 'Core rebuild of producer')
        same(base.invoke('core-rebuilds-linker', core, lsource, 'private-core'),
             baseline['bootstrap-module-linker'], 'Core rebuild of linker')
        same(base.invoke('reversed-core-self-roundtrip', baseline['core-private-image-reversed'],
                         original, 'private-core'), baseline['baseline-full-core'], 'reversed Core self-roundtrip')
        rebuilt_objects = {}
        for name, old in (('core_library', 'core-library-object'), ('core_entry', 'core-entry-object'),
                          ('core_module_object', 'producer-own-object'), ('core_module_linker', 'linker-own-object')):
            rebuilt_objects[name] = obj('private-producer-' + name, name)
            same(rebuilt_objects[name], baseline[old], 'private producer exact rebuild of ' + name)
        for label, names, entry, old in (
            ('private-linker-core', ('core_library', 'core_entry'), 'core_entry', 'core-private-image'),
            ('private-linker-producer', ('core_module_object',), 'core_module_object', 'producer-private-image'),
            ('private-linker-linker', ('core_module_linker',), 'core_module_linker', 'linker-private-image'),
            ('private-linker-core-reversed', ('core_entry', 'core_library'), 'core_entry', 'core-private-image-reversed')):
            target = link(label, tuple((name, rebuilt_objects[name]) for name in names), entry)
            same(target, baseline[old], label)

        negative('reject-old-packet-magic', producer, b'HIABORC3' + base.modules['core_entry'][8:],
                 'private-module-object', result=INVALID)
        negative('reject-bool-u64-import-mismatch', producer, bad_bool_interface(base.modules['core_entry']),
                 'private-module-object', result=INVALID)
        borrow_import = base.cut.Interface('f1', 'borrow_library', 'f1', ('mutbuf', 'mutbuf'), 'u64')
        alias = add_fixture('borrow_entry', fixtures.BORROW_ALIAS, (borrow_import,), expect_admission=False,
                            artifact_name='borrow_entry-repeated-origin')
        negative('reject-repeated-mutable-origin', producer, alias, 'private-module-object', result=INVALID)
        add_fixture('borrow_entry', fixtures.BORROW_ENTRY, (borrow_import,))
        obj('accept-distinct-mutable-origins', 'borrow_entry')

        library_raw, entry_raw = (base.read(rebuilt_objects[name]) for name in ('core_library', 'core_entry'))
        standard = (('core_library', library_raw), ('core_entry', entry_raw))
        normal_frame = frame(standard, 'core_entry')
        name_len = struct.unpack_from('<Q', normal_frame, 16)[0]
        name = normal_frame[32:32 + name_len]
        check(name.endswith(b'r03e0e'), 'Core entry signature changed')
        negative('reject-typed-entry-result-mismatch', linker,
                 frame(standard, 'core_entry', name[:-6] + b'r01e0e'), 'private-module-linker', result=INVALID)
        wrong_rela = bytearray(entry_raw)
        sections = struct.unpack_from('<Q', wrong_rela, 40)[0]
        rela_at, rela_size = struct.unpack_from('<2Q', wrong_rela, sections + 6 * 64 + 24)
        check(rela_size >= 24 and struct.unpack_from('<q', wrong_rela, rela_at + 16)[0] == -4,
              'actual imported E8 RELA required')
        struct.pack_into('<q', wrong_rela, rela_at + 16, -8)
        negative('reject-relocation-addend-twice', linker,
                 frame((('core_library', library_raw), ('core_entry', bytes(wrong_rela))), 'core_entry'),
                 'private-module-linker', result=INVALID)
        negative('reject-unresolved-library', linker, frame((('core_entry', entry_raw),), 'core_entry'),
                 'private-module-linker', result=INVALID)
        old_flags = bytearray(library_raw)
        old_flags[48:52] = b'HBR1'
        negative('reject-old-object-profile', linker,
                 frame((('core_library', bytes(old_flags)), ('core_entry', entry_raw)), 'core_entry'),
                 'private-module-linker', result=INVALID)
        negative('entry-zero-budget-traps', core, original, 'private-core', trap=True, budget=0,
                 workspace_unchanged=True)
        negative('entry-zero-stack-budget-traps', core, original, 'private-core', trap=True, budget=1,
                 workspace_unchanged=True)

        tail_import = base.cut.Interface('f1', 'tail_library', 'f1', ('u64', 'u64'), 'u64')
        add_fixture('tail_library', fixtures.TAIL_LIBRARY, exported='f1')
        add_fixture('tail_entry', fixtures.TAIL_ENTRY, (tail_import,))
        tail_library = obj('tail-library-object', 'tail_library')
        tail_entry = obj('tail-entry-object', 'tail_entry')
        tail = link('tail-sibling-image', (('tail_library', tail_library), ('tail_entry', tail_entry)), 'tail_entry')
        # The phase2 child has two explicit complete stack/depth budget words.
        # The base successful helper's default initial value stays unchanged.
        tail_result = invoke_low_depth_tail(tail)
        check(base.read(tail_result) == bytes([(10000 + 3) & 255]), 'tail/sibling arithmetic differs')
        negative('tail-sibling-depth-one-traps-after-store', tail, b'', 'private-core', trap=True,
                 budget=STACK_DEPTH_ONE, prefix=b'\x55', workspace_unchanged=True)

        add_fixture('div_then_rem', fixtures.DIV_REM)
        add_fixture('rem_then_div', fixtures.REM_DIV)
        div_object, rem_object = obj('div-rem-object', 'div_then_rem'), obj('rem-div-object', 'rem_then_div')
        div_image = link('div-rem-image', (('div_then_rem', div_object),), 'div_then_rem')
        rem_image = link('rem-div-image', (('rem_then_div', rem_object),), 'rem_then_div')
        vectors = ((2**64-1, 1), (2**64-1, 2), (2**64-1, 3), (2**63+5, 3), (0, 1), (123, 127))
        for index, (a, b) in enumerate(vectors):
            actual = base.invoke('unsigned-div-rem-vector-' + str(index), div_image,
                                 struct.pack('<2Q', a, b), 'private-core')
            check(base.read(actual) == b'\x51' + b'\xa5' * 7 + struct.pack('<2Q', a // b, a % b),
                  'actual native unsigned division/remainder differs')
        a, b = 2**64 - 1, 3
        actual = base.invoke('unsigned-rem-div-high-vector', rem_image, struct.pack('<2Q', a, b), 'private-core')
        check(base.read(actual) == b'\x51' + b'\xa5' * 7 + struct.pack('<2Q', a % b, a // b),
              'actual native remainder-first high-word division differs')
        for label, target in (('division-zero', div_image), ('remainder-zero', rem_image)):
            negative(label + '-traps-after-earlier-store', target, struct.pack('<2Q', 2**64-1, 0),
                     'private-core', trap=True, prefix=b'\x51', workspace_unchanged=True)
        negative('zero-output-capacity-sentinel', producer, base.modules['core_library'],
                 'private-module-object', result=NO_SPACE, capacity=0)
        negative('zero-workspace-capacity-sentinel', producer, base.modules['core_library'],
                 'private-module-object', result=NO_SPACE, workspace=0, workspace_unchanged=True)
        check(len(base.CASES) == CALLS, 'the exact fixed native control inventory differs')
        result.update(passed=True, full_toolchain_cycle_complete=True, negative_native_controls_complete=True,
                      admitted_operation_count=28, original_core_functions=127,
                      source_and_final_isa_formal_refinement_proved=False,
                      absolute_safety_proved=False, universal_performance_superiority_proved=False)
    except BaseException:
        result['error'] = traceback.format_exc()
    finally:
        stable = True
        for name, expected in tuple(base.SEEN.items()):
            try:
                base.read(Path(name), expected)
            except BaseException:
                stable = False
        result.update(all_complete_inputs_stable=stable, native_calls_started=len(base.CASES),
                      native_calls_passed=sum(row['passed'] for row in base.CASES),
                      elapsed_ns=time.monotonic_ns()-started, complete_inputs=len(base.SEEN),
                      complete_input_bytes=sum(row['bytes'] for row in base.SEEN.values()))
        result['passed'] = result['passed'] and stable
        base.json_write(base.OUT / 'INPUTS.private.json', base.SEEN)
        base.json_write(base.OUT / 'RESULT.json', result)
    print(json.dumps({key: result[key] for key in ('passed', 'native_calls_started', 'native_calls_passed',
          'full_toolchain_cycle_complete', 'negative_native_controls_complete', 'all_complete_inputs_stable')}), flush=True)
    return 0 if result['passed'] else 1


def invoke_low_depth_tail(target):
    """Same positive transport, with the reviewed complete depth-two word."""
    # This wrapper selects the explicit budget parameter added to phase2's
    # helper, never patches a request or the child's input after it is bound.
    return base.invoke('tail-sibling-depth-two', target, b'', 'private-core',
                       budget=STACK_DEPTH_TWO)


if __name__ == '__main__':
    raise SystemExit(main())

