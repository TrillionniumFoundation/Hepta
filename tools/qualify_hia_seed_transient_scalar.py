"""Independent native controls for the explicit transient-scalar seed profile.

Both emitters are built by the original four native roots. Admitted numeric
wires exercise single-use temporaries, two uses, noncommutative right operands,
constant shifts, control entries, implicit values across short edge lists,
loops, calls, resource effects and traps. Complete shared allocations are
compared with independent arithmetic/memory results. Invalid wires must retain
the original complete process result. This is component qualification only.
"""
from pathlib import Path
import argparse
import ctypes
from hashlib import sha256
import json
import os
import random
import signal
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools.hia_seed_constant_access_controls import Wire, cases
from tools.qualify_hia_seed_constant_access import memory_call

MASK = (1 << 64) - 1
C = 0x2545F4914F6CDD1D


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class Program(Wire):
    def image(self):
        raw = bytearray(super().image())
        struct.pack_into('<2Q', raw, 8, getattr(self, 'registers', 64), 64)
        return bytes(raw)

    def scalar(self, opcode, target, left, right=0, third=0, width=64):
        return self.add('plain', opcode, target, left, right, third,
                        width, 0, 9 if width == 64 else 8)

    def output(self, slot):
        self.const(63, 0)
        self.add('store', 1, 63, slot)
        self.ret(63)


def base():
    p = Program()
    p.const(3, 0)
    p.load(24, 3, 4)
    p.const(6, 11)
    p.const(7, C)
    return p


def programs():
    rows = []

    def add(name, p, model, *, trap=False, resource=False, partial=False):
        rows.append({'name': name, 'wire': p.image(), 'model': model,
                     'trap': trap, 'resource': resource, 'partial': partial})

    p = base(); p.scalar(1, 30, 4, 6); p.scalar(14, 31, 30, 7); p.output(31)
    add('left-adjacent-use', p, lambda x: ((x + 11) & MASK) ^ C)
    p = base(); p.scalar(1, 30, 4, 6); p.scalar(14, 31, 7, 30); p.output(31)
    add('commutative-right-adjacent-use', p, lambda x: ((x + 11) & MASK) ^ C)
    p = base(); p.scalar(1, 30, 4, 6); p.scalar(2, 31, 7, 30); p.output(31)
    add('noncommutative-right-retained', p, lambda x: (C - x - 11) & MASK)
    p = base(); p.scalar(1, 30, 4, 6); p.const(32, 7)
    p.scalar(10, 31, 30, 32); p.output(31)
    add('through-one-constant', p, lambda x: ((x + 11) & MASK) >> 7)
    p = base(); p.scalar(1, 30, 4, 6); p.scalar(1, 31, 30, 6)
    p.scalar(14, 32, 31, 30); p.output(32)
    add('two-distinct-uses-retained', p, lambda x: ((x + 22) & MASK) ^ ((x + 11) & MASK))
    p = base(); p.scalar(1, 30, 4, 6); p.scalar(14, 31, 30, 30); p.output(31)
    add('same-slot-twice-retained', p, lambda x: 0)
    p = base(); p.const(32, 7); p.scalar(10, 31, 4, 32)
    p.scalar(1, 33, 31, 32); p.output(33)
    add('shift-literal-used-twice-retained', p, lambda x: ((x >> 7) + 7) & MASK)
    p = base(); p.scalar(1, 30, 4, 6); p.scalar(27, 31, 6, 7, 30); p.output(31)
    add('third-select-argument-retained', p, lambda x: C)

    for width in (32, 64):
        for shift in dict.fromkeys((0, 1, width-1, width, 64, MASK)):
            p = base(); p.const(32, shift); p.scalar(10, 31, 4, 32, width=width); p.output(31)
            add('shift-%d-%d' % (width, shift), p,
                lambda x, k=shift, n=width: (x >> k) & ((1 << n)-1),
                trap=shift >= width)

    p = base(); p.scalar(1, 30, 4, 6); p.const(7, 13)
    p.scalar(14, 31, 30, 7); p.output(31)
    add('through-retained-constant', p, lambda x: ((x + 11) & MASK) ^ 13)
    for register_count, temporary in ((1024, 1023), (2048, 2047)):
        p = base(); p.registers = register_count
        p.scalar(1, temporary, 4, 6); p.scalar(14, 31, temporary, 7); p.output(31)
        add('register-boundary-%d' % register_count, p, lambda x: ((x + 11) & MASK) ^ C)

    p = base(); p.const(30, 9); jump = p.jump(0, (0, 1, 2))
    p.scalar(1, 30, 4, 6); target = len(p.commands); p.scalar(1, 31, 30, 6)
    p.commands[jump] = ('jump', (target, (0, 1, 2))); p.output(31)
    add('forward-entry-implicit-slot-retained', p, lambda x: 20)

    p = base(); p.const(9, 1); p.scalar(12, 8, 4, 9); p.const(30, 9)
    branch = p.branch(8, 0, 0, (0, 1, 2))
    producer = len(p.commands); p.scalar(1, 30, 4, 6)
    consumer = len(p.commands); p.scalar(1, 31, 30, 6)
    p.commands[branch] = ('branch', (8, consumer, producer, (0, 1, 2)))
    p.output(31)
    add('conditional-entry-implicit-slot-retained', p,
        lambda x: 20 if x & 1 else (x + 22) & MASK)

    p = base(); p.const(8, 2); p.const(9, 1); p.const(20, 0)
    p.scalar(1, 30, 4, 6)
    loop = len(p.commands); p.scalar(1, 31, 30, 6)
    p.scalar(2, 8, 8, 9); p.scalar(17, 10, 8, 20)
    branch = p.branch(10, loop, 0, (0, 1, 2))
    end = len(p.commands); p.output(31)
    p.commands[branch] = ('branch', (10, loop, end, (0, 1, 2)))
    add('backward-entry-implicit-slot-retained', p, lambda x: (x + 22) & MASK)

    p = base(); p.scalar(1, 30, 4, 6); p.call(1, (0, 1, 2, 30), 31); p.output(31)
    p.functions.append(len(p.commands)); p.const(4, 3); p.scalar(1, 5, 3, 4); p.ret(5)
    add('callee-argument-retained', p, lambda x: (x + 14) & MASK)

    p = base(); p.const(6, 2); p.call(1, (0, 1, 2, 6, 4), 31); p.output(31)
    p.const(3, 7)
    p.functions.append(len(p.commands)); p.scalar(10, 5, 4, 3); p.ret(5)
    add('function-shift-entry-bypasses-literal', p, lambda x: x >> 2)

    p = base(); p.const(6, 7); p.scalar(12, 30, 4, 6); p.load(24, 30, 31); p.output(31)
    add('resource-consumer-retained', p, lambda x: x & 7, resource=True)

    p = base(); p.output(4)
    # Replace the return with a bad read after the actual first output store.
    p.commands.pop(); p.const(30, MASK); p.load(24, 30, 31); p.ret(63)
    add('partial-write-before-resource-trap', p, lambda x: x, partial=True, trap=True)
    assert len({row['name'] for row in rows}) == len(rows)
    return rows


def malformed_wires(program_rows):
    """Rejected before the transient analyzer can index any register table."""
    by_name = {row['name']: row['wire'] for row in program_rows}
    wire = by_name['left-adjacent-use']
    rows = [('cut-'+str(cut), wire[:cut])
            for cut in (0, 1, 8, 16, 63, 64, 72, 79, len(wire)-1)]

    def mutate(name, source, *changes):
        raw = bytearray(source)
        for offset, value in changes:
            struct.pack_into('<Q', raw, offset, value)
        rows.append((name, bytes(raw)))

    def read(source, offset):
        return struct.unpack_from('<Q', source, offset)[0]

    def command(source, opcode):
        first = read(source, 64)
        return next(at for at in range(first, len(source)-63, 64)
                    if read(source, at) == opcode)

    for offset, values in ((0, (0,)), (8, (0, 2, 2049)), (16, (0, 65)),
                           (24, (len(wire),)), (64, (0, read(wire, 64)+1))):
        for value in values:
            mutate('header-%d-%d' % (offset, value), wire, (offset, value))
    first = read(wire, 64)
    for value in (0, 4, 28, 39, MASK):
        mutate('opcode-'+str(value), wire, (first, value))
    mutate('slot-outside-registers', wire, (first+8, 64))
    scalar = command(wire, 1)
    for delta, value in ((16, 64), (24, 64), (32, 64), (40, 3), (48, 1), (56, 0)):
        mutate('scalar-field-%d' % delta, wire, (scalar+delta, value))

    at = command(wire, 38)
    for delta, value in ((8, first), (16, len(wire)), (24, 65),
                         (32, read(wire, at+32)+1), (40, 2), (48, 1)):
        mutate('resource-field-%d' % delta, wire, (at+delta, value))
    site, inputs, outputs = (read(wire, at+d) for d in (8, 16, 32))
    for delta, value in ((0, 0), (8, 5), (16, 65), (24, 2)):
        mutate('resource-site-%d' % delta, wire, (site+delta, value))
    mutate('resource-input-register', wire, (inputs, 64))
    mutate('resource-output-register', wire, (outputs, 64))

    source = by_name['callee-argument-retained']; at = command(source, 33)
    for delta, value in ((8, 2), (16, read(source, at+16)+1), (24, 65),
                         (32, len(source)), (40, 2), (48, 1)):
        mutate('call-field-%d' % delta, source, (at+delta, value))
    for delta in (16, 32):
        mutate('call-register-%d' % delta, source, (read(source, at+delta), 64))
    mutate('function-entry-misaligned', source, (72, read(source, 72)+1))
    mutate('function-entry-duplicate', source, (72, read(source, 64)))

    source = by_name['forward-entry-implicit-slot-retained']; at = command(source, 36)
    edge = read(source, at+8)
    for delta, value in ((0, read(source, edge)+1), (8, read(source, edge+8)+1), (16, 65)):
        mutate('edge-field-%d' % delta, source, (edge+delta, value))
    mutate('edge-register-outside', source, (read(source, edge+8), 64))
    mutate('edge-record-outside', source, (at+8, len(source)))
    source = by_name['conditional-entry-implicit-slot-retained']; at = command(source, 37)
    mutate('branch-condition-outside', source, (at+8, 64))
    mutate('branch-record-misaligned', source, (at+16, read(source, at+16)+1))

    at = command(wire, 34)
    for delta, value in ((8, read(wire, at+8)+1), (16, 0), (24, 1)):
        mutate('return-field-%d' % delta, wire, (at+delta, value))
    mutate('return-register-outside', wire, (read(wire, at+8), 64))
    assert len({name for name, _ in rows}) == len(rows)
    return rows


def qualify(bootstrap, output, expected_current_backend=None):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    seeds = NativeSeeds(ROOT, bootstrap, output/'native-seeds')
    report = {'schema': 'hepta.hia.transient-scalar-native-qualification.v1',
              'passed': False, 'whole_cold_qualified': False,
              'qualification_budgets_changed': False, 'original_four_roots': PINS,
              'programs': [], 'invalid_wires': []}
    started = time.monotonic_ns()
    rows_out = (output/'observations.jsonl').open('x', buffering=1)
    observed_bytes = (output/'full-allocations.bin').open('xb')
    captured = {}
    for relative in (
            'tools/hia_seed_transient_scalar.py',
            'tools/generate_hia_seed_cold_endian_transient_backend.py',
            'examples/hia_bootstrap/seed_cold_endian_transient_backend.hepta',
            'tools/generate_hia_seed_cold_endian_shift_backend.py',
            'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta',
            'tools/hia_seed_constant_access_controls.py',
            'tools/qualify_hia_seed_transient_scalar.py'):
        captured[relative] = (ROOT/relative).read_bytes()
    report['source_pins'] = {k: pin(v) for k, v in captured.items()}
    program_rows = programs()
    invalid_rows = malformed_wires(program_rows)
    registration = {'schema': 'hepta.hia.transient-scalar-native-registration.v1',
                    'source_pins': report['source_pins'],
                    'programs': [{'name': row['name'], 'wire': pin(row['wire'])}
                                 for row in program_rows],
                    'invalid_wires': [{'name': name, 'wire': pin(raw)}
                                      for name, raw in invalid_rows],
                    'native_subprocess_timeout_seconds': 30,
                    'loaded_child_alarm_seconds': 3,
                    'whole_cold_qualified': False}
    (output/'REGISTRATION.json').write_text(json.dumps(registration, indent=2, sort_keys=True)+'\n')

    def save():
        seeds.save()
        (output/'qualification.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')

    def record(name, views, before, expected, trap, images):
        outcomes = [memory_call(images[tag], before, views) for tag in ('old', 'new')]
        assert outcomes[0] == outcomes[1], (name, 'complete native outcome differs', views)
        status, after = outcomes[0]
        if trap:
            assert os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGILL, (name, status)
        else:
            assert status == 0, (name, status)
        assert after == expected, (name, views, 'independent complete allocation differs')
        at = observed_bytes.tell()
        observed_bytes.write(struct.pack('<8Q', *views, status, len(before))+before+after)
        rows_out.write(json.dumps({'case': name, 'views': views, 'trap': trap,
                                  'status': status, 'before': pin(before), 'after': pin(after),
                                  'full_allocation_equal': True, 'independent_expected_equal': True,
                                  'raw_offset': at, 'raw_bytes': 64+len(before)+len(after)},
                                 separators=(',', ':'))+'\n')
        return status

    try:
        tools = {'old': seeds.backend('cold-endian-shift'),
                 'new': seeds.backend('cold-endian-transient')}
        report['backends'] = {tag: {'path': str(path), **pin(path.read_bytes())}
                              for tag, path in tools.items()}
        if expected_current_backend is not None:
            assert tools['new'].read_bytes() == Path(expected_current_backend).read_bytes()
            report['independent_profile_matches_measured_prototype_bytes'] = True

        def compile_pair(name, wire):
            with (output/(name+'.wire')).open('xb') as stream:
                stream.write(wire)
            values = {}
            for tag, tool in tools.items():
                raw = seeds.invoke(tool, wire)
                with (output/(name+'-'+tag+'.flat')).open('xb') as stream:
                    stream.write(raw)
                values[tag] = raw
            images = {tag: NativeHiaJsonImage(raw, sha256(raw).hexdigest())
                      for tag, raw in values.items()}
            return values, images

        rng = random.Random(0x5452414E5349454E)
        inherited_count = 0
        for row in cases('endian-shift'):
            values, images = compile_pair('inherited-'+row['name'], row['wire'])
            assert values['old'] == values['new'], ('original entry byte identity', row['name'])
            for extent in (0, 1, 7, 8, 14, 15, 24):
                before = rng.randbytes(504)+bytes(8)
                views = (64, 192, 320, extent, 24, 24)
                size = 1 if row['code'] == 4 else 8
                trap = row['index'] > extent or size > extent-row['index']
                expected = bytearray(before)
                if not trap:
                    value = int.from_bytes(before[64+row['index']:64+row['index']+size],
                                           'big' if row['code'] == 25 else 'little') & 0xffffffff
                    struct.pack_into('<Q', expected, 504, value)
                record('inherited-'+row['name']+'-'+str(extent), views,
                       before, bytes(expected), trap, images)
                inherited_count += 1
        report['inherited_original_entry_controls'] = inherited_count
        print('INHERITED_ENTRY_PASS', inherited_count, flush=True)
        save()

        values_to_test = [0, 1, 2, 7, 0xffffffff, 1 << 32, 1 << 63, MASK]
        values_to_test += [rng.getrandbits(64) for _ in range(16)]
        native_controls = 0
        changed_programs = 0
        for number, row in enumerate(program_rows):
            values, images = compile_pair('probe-'+row['name'], row['wire'])
            changed_programs += values['old'] != values['new']
            layouts = [(64, 192, 320, 24, 24, 24),
                       (64, 64, 64, 24, 24, 24),
                       (64, 68, 67, 24, 24, 24)]
            layouts += [(64, 192, 320, n, 24, 24) for n in (0, 1, 7, 8, 14, 15)]
            layouts += [(64, 192, 320, 24, n, 24) for n in (0, 1, 7, 8)]
            for sample in values_to_test:
                for views in layouts:
                    before = bytearray(rng.randbytes(504)+bytes(8))
                    sa, oa, wa, sl, ol, wl = views
                    struct.pack_into('<Q', before, sa, sample)
                    expected = bytearray(before)
                    trap = sl < 8
                    if not trap and row['resource']:
                        index = row['model'](sample)
                        trap = index > sl or 8 > sl-index
                        value = int.from_bytes(before[sa+index:sa+index+8], 'little') if not trap else 0
                    elif not trap:
                        value = row['model'](sample) if not row['trap'] or row['partial'] else 0
                    if not trap and row['trap'] and not row['partial']:
                        trap = True
                    if not trap:
                        trap = ol < 8
                        if not trap:
                            struct.pack_into('<Q', expected, oa, value & MASK)
                            if row['partial']:
                                trap = True
                            else:
                                struct.pack_into('<Q', expected, 504, 0)
                    record(row['name']+'-'+str(sample), views, bytes(before), bytes(expected), trap, images)
                    native_controls += 1
            report['programs'].append({'name': row['name'], 'wire': pin(row['wire']),
                                       'old': pin(values['old']), 'new': pin(values['new']),
                                       'native_complete_controls': len(values_to_test)*len(layouts)})
            print('TRANSIENT_PROGRAM_PASS', number, row['name'], len(values['old']), len(values['new']), flush=True)
            save()
        report['native_semantic_controls'] = native_controls
        report['changed_programs_executed'] = changed_programs
        assert changed_programs >= 5

        for name, raw in invalid_rows:
            results = []
            for tag, tool in tools.items():
                result = subprocess.run([str(tool)], input=raw, capture_output=True, timeout=30,
                                        env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'})
                results.append((result.returncode, result.stdout, result.stderr))
                (output/('invalid-'+name+'-'+tag+'.stdout')).write_bytes(result.stdout)
                (output/('invalid-'+name+'-'+tag+'.stderr')).write_bytes(result.stderr)
            assert results[0] == results[1] and results[0][0] != 0, (name, results)
            (output/('invalid-'+name+'.wire')).write_bytes(raw)
            report['invalid_wires'].append({'name': name, 'wire': pin(raw),
                                            'returncode': results[0][0],
                                            'stdout': pin(results[0][1]), 'stderr': pin(results[0][2]),
                                            'complete_original_refusal_equal': True})
        report['complete_original_refusals'] = len(report['invalid_wires'])
        assert all((ROOT/name).read_bytes() == raw for name, raw in captured.items())
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        rows_out.close()
        observed_bytes.close()
        report['elapsed_ns'] = time.monotonic_ns()-started
        report['observations'] = pin((output/'observations.jsonl').read_bytes())
        report['full_allocations'] = pin((output/'full-allocations.bin').read_bytes())
        save()
    print('TRANSIENT_NATIVE_PASS', json.dumps({k: v for k, v in report.items()
          if k not in ('controls', 'programs', 'source_pins', 'invalid_wires')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--expected-current-backend', type=Path)
    args = parser.parse_args()
    qualify(args.bootstrap, args.output, args.expected_current_backend)

