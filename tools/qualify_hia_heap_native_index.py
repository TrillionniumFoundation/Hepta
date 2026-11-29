"""Compare the native heap graph index with the unchanged retained wire reader.

This is a private representation component gate, not public heap qualification.
The HIA image is actually executed; Python supplies fixed original observations.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ctypes as C, json, mmap, random, struct, time, types

ORIGINAL_SHA = '03145d98634cf06a00c2fcf53925580201e7b96dabca1eba32057f3d24285d29'
MAGIC = b'HIAHGX01'
REPLY = b'HIAHGXR1'
INVALID, SMALL = 0xffffffff, 0xfffffffe

def node(kind, data=b''):
    return struct.pack('<2Q', kind, len(data)) + data

def sequence(children, mapping=False):
    assert not mapping or len(children) % 2 == 0
    return node(6 if mapping else 5, struct.pack('<Q', len(children) // (2 if mapping else 1)) + b''.join(children))

def cases():
    values = [node(0), node(7), node(1, b'\0'), node(1, b'\1'), node(2, b'0'),
        node(2, b'-123456789'), node(3, b'1.25'), node(4, 'x中文'.encode()), node(12, b'\0'),
        node(12, b'\1\x80'), node(8, struct.pack('<Q', 0)), node(10, struct.pack('<Q', 12)),
        node(13, struct.pack('<Q', 2)), node(9, struct.pack('<3Q', 2, 0, 16)),
        node(11, struct.pack('<Q', 0)), sequence([]), sequence([], True),
        sequence([node(4, b'a'), node(12, b'\0\xff')], True)]
    for index, value in enumerate(values):
        for mode in (0, 1):
            yield 'scalar-' + str(index) + '-mode-' + str(mode), value, mode
    nesting = node(0)
    for depth in range(130):
        if depth in (0, 1, 63, 64, 127, 128, 129):
            for mode in (0, 1):
                yield 'depth-' + str(depth) + '-mode-' + str(mode), nesting, mode
        nesting = sequence([nesting])
    malformed = [b'', b'\0', bytes(15), node(0, b'\0'), node(7, b'\0'), node(1),
        node(1, b'\2'), node(1, b'\0\0'), node(8), node(10, bytes(7)), node(13, bytes(9)),
        node(9), node(9, struct.pack('<Q', 1)), node(11, struct.pack('<2Q', 0, 0)),
        node(12), node(12, b'\1'), node(12, b'\2\1'), node(12, b'\0\0'),
        node(12, b'\0\1\0'), node(14), node((1 << 64) - 1),
        node(5, struct.pack('<Q', (1 << 64) - 1)), node(6, struct.pack('<Q', 1 << 63)),
        node(6, struct.pack('<Q', 1) + node(0)), sequence([node(0)]) + b'\0']
    for index, value in enumerate(malformed):
        for mode in (0, 1):
            yield 'malformed-' + str(index) + '-mode-' + str(mode), value, mode
    randomizer = random.Random(0x484941484750)
    for index in range(1500):
        value = randomizer.choice(values)
        for _ in range(randomizer.randrange(5)):
            if randomizer.randrange(2):
                value = sequence([value, randomizer.choice(values)])
            else:
                value = sequence([node(4, b'key'), value], True)
        action = randomizer.randrange(5)
        if action == 0:
            value = value[:randomizer.randrange(len(value) + 1)]
        elif action == 1:
            at = randomizer.randrange(len(value))
            value = value[:at] + bytes((randomizer.randrange(256),)) + value[at + 1:]
        elif action == 2:
            value += randomizer.randbytes(randomizer.randrange(1, 9))
        elif action == 3:
            value = struct.pack('<Q', randomizer.randrange(16)) + value[8:]
        yield 'fixed-mutation-' + str(index), value, randomizer.randrange(2)

class Native:
    def __init__(self, raw):
        self.image = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
        self.image.write(raw)
        self.entry = C.CFUNCTYPE(C.c_uint32, C.c_void_p, C.c_size_t, C.c_void_p, C.c_size_t,
                               C.c_void_p, C.c_size_t)(C.addressof(C.c_char.from_buffer(self.image)))
    def run(self, wire, workspace, output_size=32):
        source = C.create_string_buffer(wire)
        output = C.create_string_buffer(max(output_size, 1))
        work = C.create_string_buffer(max(workspace, 1))
        C.memset(output, 0xa5, len(output))
        code = int(self.entry(source, len(wire), output, output_size, work, workspace))
        assert source.raw[:len(wire)] == wire
        return code, output.raw[:output_size], work.raw[:workspace]
    def close(self):
        self.entry = None
        self.image.close()

def compare(run, reader, *, record=None):
    rows = []
    for name, raw, mode in cases():
        expected = None
        try:
            expected = reader._index(raw, references=mode == 1, binary_integers=True,
                                     opaque_objects=mode == 1, extent_bounds=True)
        except ValueError:
            pass
        wire = MAGIC + struct.pack('<3Q', mode, len(raw), 0) + raw
        required = 3136 + len(raw) // 16 * 32
        code, output, work = run(wire, required)
        if expected is None:
            assert code == INVALID, (name, code, 'original rejected')
        else:
            assert code == 0 and output[:8] == REPLY, (name, code, output.hex())
            count, need, status = struct.unpack_from('<3Q', output, 8)
            assert count == len(expected) and need == required and status == 0, name
            actual = {struct.unpack_from('<Q', work, 3136 + index * 32)[0]:
                struct.unpack_from('<3Q', work, 3144 + index * 32) for index in range(count)}
            assert actual == expected, (name, actual, expected)
        rows.append({'case': name, 'mode': mode, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                     'original_accepts': expected is not None, 'native_returncode': code, 'passed': True})
        if record is not None:
            record(rows)
    wire = MAGIC + struct.pack('<3Q', 0, 16, 0) + node(0)
    for outsize in (0, 1, 7, 31):
        code, out, _ = run(wire, 3168, outsize)
        assert code == SMALL and out == bytes((0xa5,)) * outsize
        rows.append({'case': 'short-output-' + str(outsize), 'native_returncode': code, 'passed': True})
    for worksize in (0, 1, 31):
        code, out, _ = run(wire, worksize)
        assert code == SMALL and out == bytes((0xa5,)) * 32
        rows.append({'case': 'short-workspace-' + str(worksize), 'native_returncode': code, 'passed': True})
    code, out, _ = run(wire, 3167)
    assert code == 1 and out[:8] == REPLY and struct.unpack_from('<3Q', out, 8) == (0, 3168, 1)
    rows.append({'case': 'exact-growth-requirement', 'native_returncode': code, 'passed': True})
    for label, bad in (('wrong-magic', b'X' + wire[1:]), ('wrong-mode', wire[:8] + struct.pack('<Q', 2) + wire[16:]),
                       ('reserved', wire[:24] + struct.pack('<Q', 1) + wire[32:]), ('truncated-header', wire[:31]),
                       ('false-length', wire[:16] + struct.pack('<Q', 17) + wire[24:])):
        code, out, _ = run(bad, 3168)
        assert code == INVALID and out == bytes((0xa5,)) * 32, label
        rows.append({'case': label, 'native_returncode': code, 'passed': True})
    return rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    reference = args.reference.read_bytes()
    assert sha256(reference).hexdigest() == ORIGINAL_SHA
    original = types.ModuleType('fixed_heap_wire_original')
    original.__file__ = str(args.reference)
    exec(compile(reference, str(args.reference), 'exec'), original.__dict__)
    image = args.image.read_bytes()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {'schema': 'hia.heap-native-wire-index.qualification.v1', 'passed': False,
        'image': {'bytes': len(image), 'sha256': sha256(image).hexdigest()},
        'original_reader': {'bytes': len(reference), 'sha256': ORIGINAL_SHA},
        'scope': 'PRIVATE_HEAP_BINARY_REFERENCE_GRAPH_REPRESENTATION_ONLY',
        'public_heap_qualified': False, 'current_native_release_qualified': False}
    def save():
        (args.output / 'report.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    save()
    native = Native(image)
    started = time.monotonic()
    try:
        report['cases'] = compare(native.run, original)
        assert args.image.read_bytes() == image and args.reference.read_bytes() == reference
        report.update(passed=True, elapsed_seconds=time.monotonic() - started, inputs_unchanged=True)
    finally:
        native.close()
        save()
    print(json.dumps({'passed': True, 'cases': len(report['cases']), 'result': str(args.output / 'report.json')}), flush=True)

if __name__ == '__main__':
    main()
