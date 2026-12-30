"""Trusted fixed corpus callers. Each pair executes in a fresh child process."""
from collections import Counter
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys

U = c.c_uint64
if not __debug__:
    raise RuntimeError("assertions required")


def check(root, key, left, right):
    a, b = c.CDLL(str(left)), c.CDLL(str(right))
    counts = Counter()
    outputs = sha256()
    exports = json.loads((Path(__file__).parent/'exports.json').read_text())[key]

    def call(name, *args, expected=None, result=None, span=None):
        assert name in exports['exports']
        def run(library):
            words, saved = [], []
            for value in args:
                if isinstance(value, int):
                    words.append(value)
                else:
                    data = bytes(value)
                    block = c.create_string_buffer(b'\xc5'*32 + data + b'\x3c'*32, 64 + len(data))
                    saved.append((block, value))
                    words.extend([c.addressof(block) + 32, len(data)])
            fn = getattr(library, name)
            fn.restype = U
            fn.argtypes = [U]*len(words)
            status = fn(*words)
            after = []
            for block, original in saved:
                assert block.raw[:32] == b'\xc5'*32 and block.raw[-32:] == b'\x3c'*32
                if isinstance(original, bytes):
                    assert block.raw[32:-32] == original
                else:
                    after.append(block.raw[32:-32])
            return status, after
        x, y = run(a), run(b)
        assert x == y, (key, name, x[0], y[0], counts[name])
        status, after = x
        if expected is not None:
            assert status == expected, (key, name, status, expected, counts[name])
        if result is not None:
            assert len(after) == 1 and after[0][:span] == result, (key, name, counts[name])
        for blob in [status.to_bytes(8,'little'), *after]:
            outputs.update(len(blob).to_bytes(8, 'little') + blob)
        counts[name] += 1
        return status

    stem = Path(key).stem
    d = root / 'examples'
    if stem.startswith('scan'):
        for size in (0,1,2,7,8,9,15,16,31,32,63,64,65,127,128,129,255,256,257,513,1024,4095,4096,4097,65536):
            source = (bytes(range(256))*(1+size//256))[:size]
            call('count_lf', source, expected=source.count(b'\n'))
            call('count_starts', source, expected=sum(v & 192 != 128 for v in source))
    elif stem == 'scalars':
        for n in (0,1,2**32-1,2**32,2**63,2**64-1):
            for m in (0,1,255,2**32-1,2**64-1):
                call('hia_region_fold', n,m,expected=(n+m)%(2**64))
                call('hia_region_byte', n,m,expected=(n+m)%256)
    elif stem == 'portable-v1':
        for n in range(256):
            call('hia_portable_u8_added', n,expected=(n-1)%256)
    elif stem == 'tasks':
        controls = runpy.run_path(str(root/'experiments/hia_state_workloads/cases.py'))
        for source in (b'[]', b'{}', b'{"key": "text", "k": 5}', b'["a\\\"abc","hi"]', b'[1,2,3]'*47):
            expected, states = controls['markers'](source, len(source))
            call('json_marks', source,bytearray(len(source)),0, expected=states[-1],result=expected)
            call('histogram', source,bytearray(2048),0,expected=0,
                 result=struct.pack('<256Q', *(source.count(i) for i in range(256))))
    elif stem == 'patch_f32':
        cases = json.loads((d/'hia_f32_patch/SYNTHETIC_FIXTURE.json').read_text())['cases']
        for row in cases:
            call('patch_f32',bytes.fromhex(row['patch_hex']),bytearray.fromhex(row['payload_hex']),
                 expected=row['status'], result=bytes.fromhex(row['expected_hex']))
    elif stem in {'maxmargin_q53','read_bias_q48','affine159'}:
        location = 'hia_read_bias_constructor' if stem == 'read_bias_q48' else 'hia_maxmargin_q53'
        fixture = json.loads((d/location/'FIXTURE.private.json').read_text())
        if stem == 'affine159':
            for r in fixture['rows']:
                call('affine159_q96',bytes.fromhex(r['input_hex']),bytearray([165]*232),expected=0,
                     result=bytes.fromhex(r['expected_hex']),span=200)
        else:
            fn = 'program_read_bias' if stem == 'read_bias_q48' else 'program_maxmargin'
            for r in fixture['cases']:
                call(fn,bytes.fromhex(r['input_hex']),bytearray([165]*r['output_length']),
                     expected=r['expected_status'], result=bytes.fromhex(r['expected_hex']))
            if stem == 'maxmargin_q53':
                call("envelope",1,2,3,4)
                call("clamp",1,2,3)
                call("encode_q48",0)
    elif stem == 'components':
        for fn in exports['exports']:
            if fn.startswith('ascii_'):
                for i in range(256):
                    call(fn, i)
        for source in (b'',b'\n\n',b'5',b'12345+',b'abc\r\n xyz\n',(root/'experiments/hia_portable_assembly/example.hepta').read_bytes()):
            call("count_tokens",source)
            call("gap_lines",source,0,len(source))
            call("lex_assembly",source,bytearray(4096))
            call("compile_constant",source,bytearray(4096))
    elif stem == 'hia_binary64_gemm2x128_reference':
        for n in (1,2,3,5,16):
            call('r17_gemm2x128', struct.pack('<d',2.0)*256, struct.pack('<d',0.5)*128*n,
                 bytearray(16*n), n, expected=0, result=struct.pack('<d',128.0)*2*n)
        for n in (0,513):
            call('r17_gemm2x128', b'',b'',bytearray(16),n,expected=1,result=bytes(16))
        for fn in ('add64','mul64','multiply_high','mish_log32_shrjam_r46_v1','shrjam'):
            call(fn,0,1)
        call('pack64',0,1023,2**55)
    else:
        raise ValueError(key)
    assert set(counts) == set(exports['exports']), key
    return dict(counts=counts, outcomes_sha256=outputs.hexdigest(), paired_cases=sum(counts.values()))


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])),sort_keys=True))
