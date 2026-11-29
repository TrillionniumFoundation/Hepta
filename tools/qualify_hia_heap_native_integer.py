"""Actual native integer-wire comparisons for the private heap Value bridge."""
from pathlib import Path
from hashlib import sha256
import argparse, ast, json, random, struct, sys, time
from tools.qualify_hia_heap_native_index import Native

ORIGINAL = '6b838220703fdda0f9d5063f16416ee86518cc0be80ef9dd281fc3d9c04bef41'
INVALID, SMALL = 0xffffffff, 0xfffffffe
MAX = (1 << 64) - 1


def numbers():
    yield from (0, 1, -1, 10, -10)
    for bits in (7, 8, 9, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257,
                 511, 512, 1024, 4096, 8192, 16384):
        for delta in (-1, 0, 1):
            for sign in (-1, 1):
                yield sign * ((1 << bits) + delta)
    randomizer = random.Random(0x484941494e54)
    for _ in range(200):
        bits = randomizer.randrange(1, 4097)
        value = randomizer.getrandbits(bits)
        yield -value if randomizer.randrange(2) else value
    yield 1 << 100000
    yield -(1 << 100000)


def request(mode, raw):
    return b'HIAHIN01' + struct.pack('<3Q', mode, len(raw), 0) + raw


def check(native, original_binary):
    rows = []
    for index, value in enumerate(numbers()):
        original = original_binary(value)
        assert struct.unpack_from('<2Q', original) == (12, len(original)-16)
        binary = original[16:]
        decimal = str(value).encode('ascii')
        for mode, raw, expected in ((0, decimal, binary), (1, binary, decimal), (2, decimal, b'')):
            wire = request(mode, raw)
            code, output, _ = native.run(wire, 64, 64)
            assert code == 1 and output[:8] == b'HIAHIR01', (index, mode, code)
            needed = struct.unpack_from('<Q', output, 32)[0]
            assert needed > 64
            code, output, _ = native.run(wire, needed, max(64, 64+len(expected)))
            assert code == 0 and output[:8] == b'HIAHIR01', (index, mode, code, output[:64].hex())
            header = struct.unpack_from('<8Q', output)
            assert header[1:] == (0, len(expected), 64+len(expected), needed,
                                  int(value < 0), value.bit_length(), value & MAX), (index, mode, header)
            assert output[64:] == expected, (index, mode)
            if expected:
                code, short, _ = native.run(wire, needed, 63+len(expected))
                assert code == 2 and struct.unpack_from('<Q', short, 24)[0] == 64+len(expected)
            rows.append(dict(case='integer-'+str(index)+'-mode-'+str(mode), mode=mode,
                             input_bytes=len(raw), input_sha256=sha256(raw).hexdigest(),
                             output_bytes=len(expected), output_sha256=sha256(expected).hexdigest(),
                             sign=int(value < 0), bit_length=value.bit_length(), passed=True))
    malformed = [(mode, raw) for mode in (0, 2) for raw in
                 (b'', b'-', b'+1', b'00', b'-0', b'01', b'-01', b' 1', b'1\n', b'1.0', b'1e2', b'\xff', b'1\0')]
    malformed += [(1, raw) for raw in (b'', b'\1', b'\2', b'\0\0', b'\1\0', b'\0\1\0', b'\2\1')]
    for index, (mode, raw) in enumerate(malformed):
        code, out, _ = native.run(request(mode, raw), 16384, 4096)
        assert code == INVALID and out == b'\xa5'*4096, (index, mode, raw, code)
        rows.append(dict(case='noncanonical-'+str(index), passed=True))
    good = request(0, b'1')
    for index, wire in enumerate((good[:31], b'X'+good[1:], good[:8]+struct.pack('<Q', 3)+good[16:],
                                 good[:24]+struct.pack('<Q', 1)+good[32:],
                                 good[:16]+struct.pack('<Q', 2)+good[24:])):
        code, out, _ = native.run(wire, 16384, 4096)
        assert code == INVALID and out == b'\xa5'*4096, index
        rows.append(dict(case='frame-'+str(index), passed=True))
    for size in (0, 1, 7, 63):
        code, out, _ = native.run(good, 16384, size)
        assert code == SMALL and out == b'\xa5'*size
        rows.append(dict(case='short-header-'+str(size), passed=True))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.reference.read_bytes()
    assert sha256(source).hexdigest() == ORIGINAL
    tree = ast.parse(source)
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == '_binary_integer')
    scope = dict(struct=struct, rejected=lambda detail: (_ for _ in ()).throw(ValueError(detail)))
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(args.reference), 'exec'), scope)
    image = args.image.read_bytes()
    args.output.mkdir(mode=0o700)
    report = dict(schema='hia.heap-native-integer.representation.v1', passed=False,
                  scope='PRIVATE_EXACT_HELD_INTEGER_REPRESENTATION', public_heap_qualified=False,
                  image=dict(bytes=len(image), sha256=sha256(image).hexdigest()),
                  original_source=dict(bytes=len(source), sha256=ORIGINAL))
    previous = sys.get_int_max_str_digits()
    native = Native(image)
    start = time.monotonic()
    try:
        sys.set_int_max_str_digits(0)
        report['cases'] = check(native, scope['_binary_integer'])
        assert args.image.read_bytes() == image and args.reference.read_bytes() == source
        report.update(passed=True, elapsed_seconds=time.monotonic()-start, inputs_unchanged=True)
    finally:
        sys.set_int_max_str_digits(previous)
        native.close()
        (args.output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True, cases=len(report['cases']), result=str(args.output/'report.json'))), flush=True)


if __name__ == '__main__':
    main()
