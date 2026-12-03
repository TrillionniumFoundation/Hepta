"""Actual native release-transition differential and buffer controls."""
from pathlib import Path
import argparse, ctypes, hashlib, json, struct, time, traceback
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_hia_selfhost import compile_stage

BAD = 0xffffffff
SHORT = 0xfffffffe
DIGEST = 0xfffffffd

def sha(body):
    return hashlib.sha256(body).hexdigest()

def package(entries, magic=None):
    tail = b''.join(struct.pack('<QQQ', len(name), mode, len(raw)) + name + raw for name, mode, raw in entries)
    if magic is None:
        magic = b'HIAREL02' if len(entries) > 256 or len(tail)+24 > 128 << 20 else b'HIAREL01'
    return struct.pack('<8sQQ', magic, len(entries), 0) + tail

def request(raw, old, new, operation=1):
    return struct.pack('<8sQQQ', b'HIANDP01', operation, len(raw), len(new)) + bytes.fromhex(sha(raw)+sha(old)+sha(new)) + raw + new

def elf(size, seed):
    assert size >= 176
    return b'\x7fELF\x02\x01\x01' + bytes((seed+i*13)%256 for i in range(size-7))

def qualify(root, compiler, compiler_sha, output):
    assert sha(compiler.read_bytes()) == compiler_sha
    source = root/'examples/hia_bootstrap/native_wheel_release.hepta'
    source_raw = source.read_bytes()
    output.mkdir(mode=0o700, exist_ok=False)
    image, compile_receipt = compile_stage(output, 'release', compiler, source_raw)
    image_raw = image.read_bytes()
    native = NativeHiaJsonImage(image_raw, sha(image_raw))
    cases = output/'cases'
    cases.mkdir()
    report = {'schema': 'hepta.native-wheel-release-qualification.v1', 'passed': False,
              'scope': 'HIAREL profile transition only; ELF prefix admission is not source qualification',
              'compiler_sha256': compiler_sha, 'source_sha256': sha(source_raw),
              'image_sha256': sha(image_raw), 'compile_receipt': compile_receipt,
              'buffer_precondition': 'source/output/work are disjoint', 'cases': []}

    def save():
        (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')

    def call(name, wire, expected, status=None, capacity=None, work_size=262144):
        ordinal = len(report['cases'])
        folder = cases/f'{ordinal:04d}'
        folder.mkdir()
        (folder/'input.bin').write_bytes(wire)
        if expected is not None:
            (folder/'expected.bin').write_bytes(expected)
        n = len(expected) if capacity is None and expected is not None else (1024 if capacity is None else capacity)
        source_buffer = ctypes.create_string_buffer(b'S'*16 + wire + b'S'*16, len(wire)+32)
        out_buffer = ctypes.create_string_buffer(b'O'*16 + b'\xa7'*n + b'O'*16, n+32)
        work_buffer = ctypes.create_string_buffer(b'W'*16 + bytes(work_size) + b'W'*16, work_size+32)
        started = time.monotonic_ns()
        result = native._entry(ctypes.addressof(source_buffer)+16, len(wire),
                               ctypes.addressof(out_buffer)+16, n,
                               ctypes.addressof(work_buffer)+16, work_size)
        elapsed = time.monotonic_ns()-started
        actual = out_buffer.raw[16:16+n]
        (folder/'actual.bin').write_bytes(actual)
        row = {'name': name, 'status': result, 'expected_status': len(expected) if status is None else status,
               'input_bytes': len(wire), 'input_sha256': sha(wire), 'output_bytes': n,
               'output_sha256': sha(actual), 'expected_sha256': None if expected is None else sha(expected),
               'work_bytes': work_size, 'wall_ns': elapsed, 'passed': False}
        report['cases'].append(row)
        assert source_buffer.raw == b'S'*16 + wire + b'S'*16, name
        assert out_buffer.raw[:16] == b'O'*16 and out_buffer.raw[-16:] == b'O'*16, name
        assert work_buffer.raw[:16] == b'W'*16 and work_buffer.raw[-16:] == b'W'*16, name
        assert result == row['expected_status'], row
        if expected is None:
            assert actual == b'\xa7'*n, (name, 'rejection partially wrote output')
        else:
            assert actual == expected+b'\xa7'*(n-len(expected)), name
        row.update(passed=True, input_unchanged=True, all_canaries_unchanged=True,
                   output_tail_unchanged=True)
        (folder/'receipt.json').write_text(json.dumps(row, indent=2, sort_keys=True)+'\n')
        save()

    old = elf(211, 7)
    base_entries = [(b'alpha',0o400,b''), (b'hia',0o500,old), (b'omega',0o400,b'one\x00two')]
    raw = package(base_entries)
    new = elf(313, 29)
    good = request(raw, old, new)
    save()
    try:
        for count in (1,2,3,255,256,257,383,384):
            entries = [(f'item-{i:03d}'.encode(), 0o400, bytes([i&255])*(i%5)) for i in range(count-1)] + [(b'hia',0o500,old)]
            for order, ordered in [('ascending',sorted(entries)), ('descending',list(reversed(sorted(entries))))]:
                original = package(ordered)
                for size, seed in ((176,3),(211,7),(211,11),(400,19)):
                    replacement = elf(size,seed)
                    transformed = package([(name, mode, replacement if name==b'hia' else body) for name,mode,body in ordered])
                    measurement = struct.pack('<8sQQQ', b'HIANDR01', len(transformed), count, len(old))
                    call(f'count-{count}-{order}-new-{size}-{seed}-measure', request(original,old,replacement,0),measurement,capacity=49)
                    call(f'count-{count}-{order}-new-{size}-{seed}-emit', request(original,old,replacement),transformed,capacity=len(transformed)+17)
        for at in (0,1,7,8,24,64,96,127,128,151,len(good)-1):
            call(f'truncated-{at}',good[:at],None,BAD)
        for at in (32,63,64,95,96,127):
            changed=bytearray(good);changed[at]^=1
            call(f'digest-{at}',bytes(changed),None,DIGEST)
        for at, value in ((0,0),(8,2),(16,0),(16,268435457),(24,0),(24,175),(24,4194305),
                          (128,0),(136,0),(136,385),(144,1),(152,0),(152,128),(160,0),(168,2**64-1)):
            changed=bytearray(good);struct.pack_into('<Q',changed,at,value)
            call(f'header-{at}-{value}',bytes(changed),None,BAD)
        for label, entries in (
                ('no-hia',[(b'other',0o500,old)]),
                ('duplicate-hia',[(b'hia',0o500,old),(b'hia',0o500,old)]),
                ('duplicate-data',base_entries+[(b'alpha',0o400,b'new')]),
                ('hia-data-mode',[(b'hia',0o400,old)]),
                ('hia-short',[(b'hia',0o500,old[:7])]),
                ('data-bad-mode',base_entries+[(b'data',0o600,b'')]),
                ('python-member',base_entries+[(b'old.py',0o400,b'')]),
                ('dot-path',base_entries+[(b'.',0o400,b'')]),
                ('slash-path',base_entries+[(b'a/b',0o400,b'')]),
                ('empty-executable',base_entries+[(b'extra',0o500,b'')]),
                ('non-elf-executable',base_entries+[(b'extra',0o500,b'#!/bin/sh\n')]),
                ('too-many',[(b'hia',0o500,old)]+[(f'n-{i}'.encode(),0o400,b'') for i in range(384)])):
            call(label,request(package(entries),old,new),None,BAD)
        wrong_version=package(base_entries,b'HIAREL02')
        call('wrong-package-version',request(wrong_version,old,new),None,BAD)
        trailing=raw+b'x'
        call('package-trailing-byte',request(trailing,old,new),None,BAD)
        for index in range(7):
            damaged=bytearray(new);damaged[index]^=1
            call(f'new-ELF-signature-{index}',request(raw,old,bytes(damaged)),None,BAD)
        for size in (0,1,31):
            call(f'measure-output-short-{size}',request(raw,old,new,0),None,SHORT,capacity=size)
        expected=package([(name,mode,new if name==b'hia' else body) for name,mode,body in base_entries])
        for size in (0,1,len(expected)-1):
            call(f'emit-output-short-{size}',good,None,SHORT,capacity=size)
        for size in (0,1,8192,262143):
            call(f'work-short-{size}',good,None,SHORT,work_size=size)
        assert source.read_bytes()==source_raw and sha(compiler.read_bytes())==compiler_sha
        report.update(passed=True, native_calls=len(report['cases']),
                      successful_cases=sum(row['expected_status'] < DIGEST for row in report['cases']),
                      rejected_cases=sum(row['expected_status'] >= DIGEST for row in report['cases']),
                      source_and_compiler_unchanged=True, full_expected_bytes_equal=True)
    except BaseException:
        report['error']=traceback.format_exc()
        raise
    finally:
        save()
    print(json.dumps({key:report[key] for key in ('passed','native_calls','successful_cases','rejected_cases','image_sha256')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--compiler-sha',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    qualify(args.root,args.compiler,args.compiler_sha,args.output)
