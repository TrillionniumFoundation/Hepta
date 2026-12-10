"""Exercise actual HIA Core images through native value/effect frames.

This observer imports no Hepta runtime or Python object bridge. Fixed byte
fixtures supply limb windows and sequence acknowledgements; every comparison,
arithmetic operation, window request, iteration decision and cleanup order is
performed by the compiled HIA image. This is component evidence, not a cold or
installed release qualification.
"""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import mmap
import struct
import sys
import traceback

REFUSAL = 4294967293
MAX64 = 18446744073709551615
MAGICS = {name: int.from_bytes(raw, 'little') for name, raw in (
    ('compare', b'HIACMP01'), ('integer', b'HIAINT01'), ('unpack', b'HIAUNP02'))}
SIZES = {'compare': (256, 128, 512), 'integer': (256, 256, 640),
         'unpack': (128, 256, 256)}
ALL_SESSIONS = []


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def frame(words, size):
    raw = struct.pack('<' + 'Q' * len(words), *words)
    assert len(raw) <= size
    return raw + bytes(size - len(raw))


def words(raw):
    assert len(raw) % 8 == 0
    return struct.unpack('<' + 'Q' * (len(raw) // 8), raw)


def limb_words(values):
    return struct.pack('<' + 'I' * len(values), *values)


class Arena:
    def __init__(self, size, fill=0):
        self.size = size
        self.guard = bytes(range(64))
        self.raw = ctypes.create_string_buffer(64 + size + 64)
        self.address = ctypes.addressof(self.raw) + 64
        ctypes.memmove(self.address - 64, self.guard, 64)
        ctypes.memmove(self.address + size, self.guard, 64)
        ctypes.memset(self.address, fill, size)

    def read(self):
        return ctypes.string_at(self.address, self.size)

    def write(self, raw):
        assert len(raw) == self.size
        ctypes.memmove(self.address, raw, self.size)

    def check(self):
        assert ctypes.string_at(self.address - 64, 64) == self.guard
        assert ctypes.string_at(self.address + self.size, 64) == self.guard


class NativeImage:
    def __init__(self, raw):
        assert 0 < len(raw) <= 1048576 and not raw.startswith(b'\x7fELF')
        self.raw = raw
        self.memory = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.memory.write(raw)
        cell = ctypes.c_char.from_buffer(self.memory)
        address = ctypes.addressof(cell)
        del cell
        library = ctypes.CDLL(None, use_errno=True)
        protect = library.mprotect
        protect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
        protect.restype = ctypes.c_int
        assert protect(address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC) == 0
        self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64,
            *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)


class Session:
    def __init__(self, image, family):
        self.image, self.family = image, family
        self.insize, outsize, worksize = SIZES[family]
        self.output = Arena(outsize, 0xA5)
        self.workspace = Arena(worksize)
        self.calls = []
        ALL_SESSIONS.append(self)

    def call(self, raw, *, output_size=None, work_size=None):
        source = Arena(len(raw))
        source.write(raw)
        output_size = self.output.size if output_size is None else output_size
        work_size = self.workspace.size if work_size is None else work_size
        status = self.image.entry(source.address, len(raw), self.output.address,
                                  output_size, self.workspace.address, work_size)
        assert source.read() == raw
        source.check(); self.output.check(); self.workspace.check()
        output = self.output.read()
        self.calls.append({'input_hex': raw.hex(), 'status': status,
                           'output_hex': output.hex(),
                           'workspace_sha256': sha(self.workspace.read())})
        return status, output

    def refusal(self, raw, **sizes):
        before = self.output.read()
        status, output = self.call(raw, **sizes)
        assert status == REFUSAL and output == before, (status, output.hex())

    def one_use(self, initial):
        self.refusal(initial)
        assert words(self.workspace.read())[1] == 99


def numeric_initial(family, operation, left, right):
    return frame((MAGICS[family], 0, 0, operation, *left, *right), 256)


def compare_case(images, name, left, right, expected, left_bytes=b'', right_bytes=b'',
                 operation=3, expected_requests=None, virtual=None):
    session = Session(images['compare'], 'compare')
    initial = numeric_initial('compare', operation, left, right)
    packet = initial
    requests = []
    for _ in range(32):
        status, output = session.call(packet)
        row = words(output)
        if status == 0:
            assert row == (MAGICS['compare'], len(requests), *expected, *([0] * 12)), row
            if expected_requests is not None:
                assert requests == expected_requests, requests
            session.one_use(initial)
            return name, session
        assert status == 1
        magic, sequence, operation_kind, side, start, count = row[:6]
        assert (magic, sequence, operation_kind) == (MAGICS['compare'], len(requests) + 1, 1)
        assert side in (0, 1) and 1 <= count <= 32 and not any(row[6:])
        requests.append([side, start, count])
        if virtual is None:
            raw = (left_bytes, right_bytes)[side]
            assert start * 4 + count * 4 <= len(raw)
            window = raw[start * 4:(start + count) * 4]
        else:
            window = virtual[(side, start, count)]
        assert len(window) == count * 4
        packet = frame((magic, 1, sequence, side, start, count), 128) + window + bytes(128 - len(window))
    raise AssertionError('comparison did not finish in this finite fixture')


def integer_case(images, name, operation, left, right, left_bytes, right_bytes,
                 expected_emitted, expected_canonical, expected_negative):
    session = Session(images['integer'], 'integer')
    initial = numeric_initial('integer', operation, left, right)
    packet = initial
    emitted = bytearray()
    sequence = 0
    for _ in range(64):
        status, output = session.call(packet)
        row = words(output[:128])
        if status == 0:
            assert bytes(emitted) == expected_emitted
            assert row == (MAGICS['integer'], sequence, 0, operation,
                           len(expected_canonical), len(expected_emitted) // 4,
                           expected_negative, len(expected_emitted), *([0] * 8)), row
            assert bytes(emitted[:row[4]]) == expected_canonical and output[128:] == bytes(128)
            session.one_use(initial)
            return name, session
        sequence += 1
        assert row[:3] == (MAGICS['integer'], sequence, status)
        if status == 1:
            side, start, count = row[3:6]
            assert side in (0, 1) and 1 <= count <= 32 and not any(row[6:])
            raw = (left_bytes, right_bytes)[side]
            assert start * 4 + count * 4 <= len(raw)
            window = raw[start * 4:(start + count) * 4]
            packet = frame((row[0], 1, sequence, side, start, count), 128) + window + bytes(128 - len(window))
            assert output[128:] == bytes(128)
        else:
            assert status == 2
            start, count = row[3:5]
            assert start * 4 == len(emitted) and 1 <= count <= 32 and not any(row[5:])
            assert output[128 + count * 4:] == bytes(128 - count * 4)
            emitted.extend(output[128:128 + count * 4])
            packet = frame((row[0], 2, sequence, start, count), 256)
    raise AssertionError('integer operation did not finish in this finite fixture')


def sequence_initial(arity):
    return frame((MAGICS['unpack'], 0, 0, arity, 1, 1, 2, 3), 128)


def sequence_case(images, name, arity, steps, *, completion=0, abort_at=None):
    """Replay a fixed primitive transcript; never iterate a host value."""
    session = Session(images['unpack'], 'unpack')
    initial = sequence_initial(arity)
    packet = initial
    for index, step in enumerate(steps, 1):
        expected, result, error, template = step
        status, output = session.call(packet)
        row = words(output[:128])
        assert status == 1 and row[:7] == (MAGICS['unpack'], index, *expected), (index, status, row, expected)
        assert not any(row[7:])
        tail = output[128:]
        expected_tail = bytes(128) if template is None else template.encode() + bytes(128 - len(template))
        assert tail == expected_tail, (index, tail, expected_tail)
        if result is None:
            assert expected[0] == 14 and index == len(steps)
            session.one_use(initial)
            return name, session
        packet = frame((MAGICS['unpack'], 1, index, expected[0], result, error), 128)
        if abort_at is not None and index == abort_at[0]:
            packet = frame((MAGICS['unpack'], 2, index, abort_at[1], abort_at[2]), 128)
    status, output = session.call(packet)
    assert status == completion
    assert words(output) == (MAGICS['unpack'], len(steps), completion, *([0] * 29))
    session.one_use(initial)
    return name, session


def effect(op, dest=0, a=0, b=0, c=0, result=0, error=0, template=None):
    return ((op, dest, a, b, c), result, error, template)


def run(images):
    rows = []
    def record(result):
        name, session = result
        rows.append({'name': name, 'family': session.family, 'passed': True,
                     'native_calls': len(session.calls), 'calls': session.calls})

    zero = (2, 0, 0)
    scalar = [
        ('bool_false_equal_integer_zero', (1, 0, 0), zero, (1, 1), 1),
        ('negative_and_positive_zero_binary64', (3, 0, 0x8000000000000000), (3, 0, 0), (1, 1), 1),
        ('quiet_nan_is_unordered', (3, 0, 0x7ff8000000000001), (1, 0, 1), (3, 1), 2),
        ('positive_infinity_greater_than_integer', (3, 0, 0x7ff0000000000000), (2, 1, 32), (2, 1), 5),
        ('negative_infinity_less_than_integer', (3, 0, 0xfff0000000000000), zero, (0, 1), 3),
    ]
    for name, left, right, expected, op in scalar:
        record(compare_case(images, name, left, right, expected, operation=op, expected_requests=[]))
    for count in (31, 32, 33, 64, 65):
        raw = bytes((count - 1) * 4) + limb_words([1])
        request_order = []
        remaining = count
        while remaining:
            take = min(32, remaining); start = remaining - take
            request_order.extend(([0, start, take], [1, start, take])); remaining = start
        record(compare_case(images, 'equal_at_' + str(count) + '_limbs', (2, count, 1),
            (2, count, 1), (1, 1), raw, raw, operation=1, expected_requests=request_order))
    left = bytes(32 * 4) + limb_words([1])
    right = limb_words([1]) + bytes(31 * 4) + limb_words([1])
    record(compare_case(images, 'negative_sign_reverses_low_window_relation', (2, 33, 65),
        (2, 33, 65), (2, 1), left, right, operation=5,
        expected_requests=[[0, 1, 32], [1, 1, 32], [0, 0, 1], [1, 0, 1]]))
    # The native descriptor crosses 8 MiB; only requested windows are supplied.
    logical_count = 2097153
    virtual = {(0, logical_count - 32, 32): limb_words([2] + [0] * 30 + [1]),
               (1, logical_count - 32, 32): limb_words([1] + [0] * 30 + [1])}
    record(compare_case(images, 'descriptor_above_8MiB_has_no_value_gate', (2, logical_count, 1),
        (2, logical_count, 1), (2, 1), operation=5, virtual=virtual,
        expected_requests=[[0, logical_count - 32, 32], [1, logical_count - 32, 32]]))

    one = (2, 1, 1); negative_one = (2, 1, 65)
    record(integer_case(images, 'add_zero', 1, zero, zero, b'', b'', bytes(4), bytes(1), 0))
    record(integer_case(images, 'negate_one', 3, one, zero, limb_words([1]), b'', b'\xff' * 8, b'\xff', 1))
    record(integer_case(images, 'invert_zero', 4, zero, zero, b'', b'', b'\xff' * 4, b'\xff', 1))
    record(integer_case(images, 'negative_one_plus_one', 1, negative_one, one,
        limb_words([1]), limb_words([1]), bytes(8), bytes(1), 0))
    for count in (31, 32, 33, 64, 65):
        a = b'\xff' * (count * 4)
        emitted = bytes(count * 4) + limb_words([1])
        canonical = bytes(count * 4) + b'\x01'
        record(integer_case(images, 'carry_across_' + str(count) + '_limbs', 1,
            (2, count, 32), one, a, limb_words([1]), emitted, canonical, 0))
    record(integer_case(images, 'borrow_across_32_limb_boundary', 2, (2, 33, 1), one,
        bytes(128) + limb_words([1]), limb_words([1]), b'\xff' * 128 + bytes(8),
        b'\xff' * 128 + bytes(1), 0))
    magnitude = bytes(128) + limb_words([1])
    record(integer_case(images, 'complete_33_limb_cancellation', 1, (2, 33, 1), (2, 33, 65),
        magnitude, magnitude, bytes(136), bytes(1), 0))

    # All sequence primitive replies below are fixed constants. The HIA owner
    # must choose the exact effect, destination, ownership order and diagnostic.
    for arity in (1, 2, 3, 4):
        steps = [effect(1, 2, 1, result=22)]
        steps += [effect(2, 3 + index, 2, result=101 + index) for index in range(arity)]
        steps += [effect(2, 7, 2, result=0), effect(9, a=2), effect(11, 8, arity, result=88)]
        steps += [effect(12, a=8, b=index, c=3 + index) for index in range(arity)]
        steps += [effect(13, a=8), effect(9, a=8)]
        record(sequence_case(images, 'sequence_exact_arity_' + str(arity), arity, steps))
    shortage = 'not enough values to unpack (expected %d, got %d)'
    surplus = 'too many values to unpack (expected %d, got %zd)'
    noniterable = 'cannot unpack non-iterable %.200s object'
    record(sequence_case(images, 'sequence_shortage_cleans_before_error', 2, [
        effect(1, 2, 1, result=22), effect(2, 3, 2, result=101), effect(2, 4, 2),
        effect(8, a=2, b=2, c=1, error=1, template=shortage),
        effect(9, a=3, error=1), effect(9, a=2, error=1),
        effect(14, a=9, result=None)]))
    record(sequence_case(images, 'sequence_surplus_releases_probe_before_length', 2, [
        effect(1, 2, 1, result=22), effect(2, 3, 2, result=101),
        effect(2, 4, 2, result=102), effect(2, 7, 2, result=103),
        effect(9, a=7), effect(4, a=1, result=2), effect(10, a=1, b=2, result=3),
        effect(8, a=2, b=2, c=3, error=1, template=surplus),
        effect(9, a=4, error=1), effect(9, a=3, error=1), effect(9, a=2, error=1),
        effect(14, a=9, result=None)]))
    record(sequence_case(images, 'native_noniterable_diagnostic', 1, [
        effect(1, 2, 1, error=1), effect(3, a=9, result=1, error=1),
        effect(4, a=1, result=4, error=1), effect(5, a=4, error=1),
        effect(6, a=1, error=1), effect(7, a=4, result=17, error=1),
        effect(8, a=1, b=17, error=1, template=noniterable),
        effect(14, a=9, result=None)]))
    record(sequence_case(images, 'native_iterator_error_preserved', 2, [
        effect(1, 2, 1, result=22), effect(2, 3, 2, result=101), effect(2, 4, 2, error=1),
        effect(9, a=3, error=1), effect(9, a=2, error=1), effect(14, a=9, result=None)]))
    record(sequence_case(images, 'native_result_allocation_error_cleans_items', 2, [
        effect(1, 2, 1, result=22), effect(2, 3, 2, result=101),
        effect(2, 4, 2, result=102), effect(2, 7, 2), effect(9, a=2),
        effect(11, 8, 2, error=1), effect(9, a=4, error=1),
        effect(9, a=3, error=1), effect(14, a=9, result=None)]))
    record(sequence_case(images, 'native_abort_cleans_and_completes', 2, [
        effect(1, 2, 1, result=22), effect(2, 3, 2, result=101),
        effect(9, a=3), effect(9, a=2)], completion=2, abort_at=(2, 12, 0)))

    def rejected(family, name, packet, **sizes):
        session = Session(images[family], family)
        session.refusal(packet, **sizes)
        record((name, session))

    for family in ('compare', 'integer'):
        initial = numeric_initial(family, 1, one, one)
        for name, index, value in (
            ('invalid_operation', 3, 0), ('invalid_value_kind', 4, 4),
            ('noncanonical_top_width', 6, 0), ('nonzero_reserved', 15, 1)):
            bad = list(words(initial)); bad[index] = value
            rejected(family, family + '_' + name, frame(bad, 256))
        rejected(family, family + '_short_input', initial[:-1])
        rejected(family, family + '_short_output', initial, output_size=SIZES[family][1] - 1)
        rejected(family, family + '_short_workspace', initial, work_size=SIZES[family][2] - 1)
        session = Session(images[family], family)
        status, output = session.call(initial)
        assert status == 1
        row = words(output[:128])
        wrong = frame((MAGICS[family], 1, row[1] + 1, row[3], row[4], row[5]), 128) + limb_words([1]) + bytes(124)
        session.refusal(wrong); session.one_use(initial)
        record((family + '_wrong_sequence_seals_native_workspace', session))
        session = Session(images[family], family)
        status, output = session.call(initial); row = words(output[:128]); assert status == 1
        wrong = frame((MAGICS[family], 1, row[1], row[3], row[4], row[5]), 128) + limb_words([2]) + bytes(124)
        session.refusal(wrong); session.one_use(initial)
        record((family + '_top_limb_mismatch_seals_native_workspace', session))
    rejected('integer', 'integer_bool_kind_refused', numeric_initial('integer', 1, (1, 0, 1), zero))
    rejected('integer', 'integer_byte_address_overflow_refused',
             numeric_initial('integer', 1, (2, 4611686018427387903, 1), zero))
    session = Session(images['integer'], 'integer')
    maximum = numeric_initial('integer', 1, (2, 4611686018427387902, 1), zero)
    status, output = session.call(maximum)
    assert status == 1 and words(output)[:6] == (MAGICS['integer'], 1, 1, 0, 0, 32)
    session.refusal(frame((MAGICS['integer'], 1, 2, 0, 0, 32), 256))
    record(('integer_original_u64_representable_boundary_admitted', session))

    initial = sequence_initial(2)
    for name, index, value in (
        ('retired_wire', 0, int.from_bytes(b'HIAUNP01', 'little')),
        ('retired_cpython_profile', 4, 31404), ('arity_zero', 3, 0), ('arity_five', 3, 5),
        ('forged_kind_tag', 5, 99), ('reserved_nonzero', 15, 1)):
        packet = list(words(initial)); packet[index] = value
        session = Session(images['unpack'], 'unpack')
        session.refusal(frame(packet, 128)); session.one_use(initial)
        record(('unpack_' + name, session))
    rejected('unpack', 'unpack_short_input', initial[:-1])
    rejected('unpack', 'unpack_short_output', initial, output_size=255)
    rejected('unpack', 'unpack_short_workspace', initial, work_size=255)
    for name, packet in (
        ('wrong_sequence', frame((MAGICS['unpack'], 1, 2, 1, 22, 0), 128)),
        ('wrong_opcode', frame((MAGICS['unpack'], 1, 1, 2, 22, 0), 128)),
        ('nonboolean_error', frame((MAGICS['unpack'], 1, 1, 1, 22, 2), 128))):
        session = Session(images['unpack'], 'unpack')
        assert session.call(initial)[0] == 1
        session.refusal(packet); session.one_use(initial)
        record(('unpack_' + name + '_seals_in_HIA', session))
    assert not any(n == 'hepta' or n.startswith('hepta.') for n in sys.modules)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--image-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    captures = {}
    images = {}
    for family in SIZES:
        for path in (args.source / ('examples/hia_bootstrap/core_' + family + '.hepta'),
                     args.source / ('hepta/hia_core_' + family + '_abi.json'),
                     args.image_dir / ('core-' + family + '.image.bin')):
            captures[str(path)] = path.read_bytes()
        image_raw = captures[str(args.image_dir / ('core-' + family + '.image.bin'))]
        images[family] = NativeImage(image_raw)
    result = {'schema': 'hepta.hia.core-native-value-frame-campaign.v1',
        'scope': 'actual native components with literal limb and native sequence effect fixtures',
        'whole_cold_qualified': False, 'installed_qualified': False,
        'python_object_abi_called': False, 'host_arithmetic_or_iterator_oracle': False,
        'inputs': {p: {'bytes': len(raw), 'sha256': sha(raw)} for p, raw in captures.items()}}
    try:
        rows = run(images)
        result.update(passed=True, cases=rows, case_count=len(rows),
                      native_call_count=sum(r['native_calls'] for r in rows))
    except BaseException as exc:
        result.update(passed=False, error=str(exc), traceback=traceback.format_exc(),
            observed_sessions=[{'family': s.family, 'calls': s.calls} for s in ALL_SESSIONS],
            attempted_session_count=len(ALL_SESSIONS),
            native_call_count=sum(len(s.calls) for s in ALL_SESSIONS))
    result['inputs_unchanged'] = all(Path(p).read_bytes() == raw for p, raw in captures.items())
    result['passed'] = result['passed'] and result['inputs_unchanged']
    raw = (json.dumps(result, sort_keys=True, indent=2) + '\n').encode()
    (args.output / 'RESULT.json').write_bytes(raw)
    print(json.dumps({'passed': result['passed'], 'path': str(args.output / 'RESULT.json'),
                      'bytes': len(raw), 'sha256': sha(raw),
                      'case_count': result.get('case_count'),
                      'native_call_count': result.get('native_call_count'),
                      'error': result.get('error')}))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
