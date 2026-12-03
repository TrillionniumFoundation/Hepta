"""Execute both exact helper bodies on the complete fixed byte/bounds matrix.

Every actual observer request, stdout, stderr, shared output and successful
workspace is retained. A native trap has no returned workspace; this qualifier
does not claim to have observed one. This is an additional bounded component
control, not a change to the whole-cold budget or source inventory.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import hia_selfhost_line_scan as retained
from tools import hia_selfhost_state_reads as candidate
from tools import hia_selfhost_native_observer as observer
from tools import qualify_hia_selfhost as qualification

COMPILER_SHA256 = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
OBSERVER_SHA256 = '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
ENTRY = '''def compile(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    at = word_load(s, 0)
    i = 0
    while i < length(w):
        store(w, i, byte(s, 8 + i))
        i = i + 1
    return state_get32(w, at)
'''


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def cases():
    rows = []
    for background in (0, 255):
        for value in range(256):
            for position in range(8):
                data = bytearray([background] * 19)
                data[3 + position] = value
                rows.append(('byte-lane', bytes(data), 3))
    for length in range(25):
        data = bytes((i * 73 + 165) & 255 for i in range(length))
        for at in list(range(length + 3)) + [(1 << 64) - d for d in range(1, 9)]:
            rows.append(('short-tail-and-overflow', data, at))
    data = bytes(range(256)) * 4
    for at in (0, 8, 24, 40, 56, 80, 88, 96, 104, 112, 120, 136, 224, 240, 248,
               249, 255, 256, 1016, 1017, 1020, 1021, 1024, 1025):
        rows.append(('private-headers-and-large-tail', data, at))
    if len(rows) != 4695:
        raise ValueError('complete fixed native byte/bounds case matrix differs')
    return rows


def helper(body):
    source = ENTRY + '\ndef state_get32(w:mutbuf, at:u64) -> u64:\n' + ''.join(
        '    ' + line + '\n' for line in body.splitlines())
    return render_assembly(retained.lower(source)[0]).encode()


def invoke(directory, executable, image, data, at):
    source = struct.pack('<Q', at) + data
    initial = b'\xa5' * 64
    with observer.shared_output(initial, True) as fd:
        request = observer.frame(image, source, len(initial), len(data), 0x5a, fd)
        started = time.monotonic_ns()
        process = observer.execute(executable, request, cwd=directory, timeout=20, output_fd=fd)
        elapsed = time.monotonic_ns() - started
        shared = observer.read_capture(fd, len(initial))
    row = {'request': pin(request), 'returncode': process.returncode,
           'wall_elapsed_ns': elapsed, 'stdout_hex': process.stdout.hex(),
           'stderr_hex': process.stderr.hex(), 'shared_output_hex': shared.hex()}
    if process.stderr or shared != initial:
        raise AssertionError({'unexpected_native_side_effect': row})
    valid = at <= len(data) and len(data) - at >= 4
    if not valid:
        if process.returncode != -4 or process.stdout:
            raise AssertionError({'original_bounds_trap_not_observed': row, 'at': at, 'length': len(data)})
        return row, (-4, shared)
    raw = process.stdout
    if (process.returncode != 0 or len(raw) != 24 + len(source) + len(initial) + len(data)
            or raw[:8] != b'HIAOBR02'):
        raise AssertionError({'original_success_frame_not_observed': row})
    value, native_clock = struct.unpack_from('<2Q', raw, 8)
    expected = int.from_bytes(data[at:at + 4], 'little')
    if (value != expected or raw[24:24 + len(source)] != source
            or raw[24 + len(source):24 + len(source) + 64] != initial
            or raw[24 + len(source) + 64:] != data):
        raise AssertionError({'complete_native_helper_result_differs': row, 'expected': expected})
    row.update(value_u64=value, native_elapsed_ns=native_clock,
               complete_returned_workspace_equal=True)
    return row, (0, raw[:16], raw[24:], shared)


def qualify(compiler, observer_path, output):
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    compiler, observer_path = Path(compiler).resolve(), Path(observer_path).resolve()
    compiler_raw, executable = compiler.read_bytes(), observer_path.read_bytes()
    if (len(compiler_raw) != 641344 or sha256(compiler_raw).hexdigest() != COMPILER_SHA256
            or len(executable) != 1107 or sha256(executable).hexdigest() != OBSERVER_SHA256):
        raise ValueError('complete original native input differs')
    candidate.document()
    inputs = cases()
    source_paths = ('tools/hia_selfhost_state_reads.py', 'tools/hia_selfhost_line_scan.py',
                    'tools/qualify_hia_selfhost_state_read_boundaries.py',
                    'tools/hia_selfhost_native_observer.py', 'tools/qualify_hia_selfhost.py')
    captured = {path: (ROOT / path).read_bytes() for path in source_paths}
    registration = {'schema': 'hepta.hia.selfhost-state-read-native-boundaries.v1',
        'case_count': 4695, 'native_calls': 9390, 'construction_calls': 2,
        'qualification_seconds': 120, 'cleanup_seconds': 3,
        'per_call': {'wall_seconds': 20, 'cpu_seconds': 10, 'address_bytes': 256 << 20,
                     'stack_bytes': 8 << 20, 'shared_output_bytes': 64},
        'compiler': pin(compiler_raw), 'observer': pin(executable),
        'source_pins': {path: pin(raw) for path, raw in captured.items()},
        'cases': [{'family': family, 'bytes_hex': data.hex(), 'at': at}
                  for family, data, at in inputs],
        'whole_cold_qualified': False, 'trapped_workspace_observed': False}
    (output / 'REGISTRATION.json').write_text(json.dumps(registration, indent=2, sort_keys=True) + '\n')
    qualification.NATIVE_OBSERVER = observer_path
    images, construction = [], []
    for name, body in (('original', candidate.ORIGINAL_BODY), ('candidate', candidate.STATE_READ_BODY)):
        source = helper(body)
        path, receipt = qualification.compile_stage(output, name + '-helper', compiler, source)
        images.append(path.read_bytes())
        construction.append(receipt)
    count, success, traps = 0, 0, 0
    with (output / 'OBSERVATIONS.jsonl').open('x', buffering=1) as journal:
        for index, (family, data, at) in enumerate(inputs):
            left, expected = invoke(output, executable, images[0], data, at)
            right, actual = invoke(output, executable, images[1], data, at)
            row = {'index': index, 'family': family, 'data_hex': data.hex(), 'at': at,
                   'original': left, 'candidate': right, 'complete_observed_semantics_equal': actual == expected}
            journal.write(json.dumps(row, sort_keys=True) + '\n')
            if actual != expected:
                raise AssertionError('actual native helper differential failed at ' + str(index))
            count += 2
            if left['returncode'] == 0:
                success += 1
            else:
                traps += 1
    if (count != 9390 or compiler.read_bytes() != compiler_raw or observer_path.read_bytes() != executable
            or any((ROOT / path).read_bytes() != raw for path, raw in captured.items())):
        raise AssertionError('complete native case inventory or immutable inputs changed')
    result = {'schema': registration['schema'], 'passed': True, 'native_calls': count,
              'case_count': 4695, 'returned_pairs': success, 'bounds_trap_pairs': traps,
              'original_helper': pin(images[0]), 'candidate_helper': pin(images[1]),
              'construction': construction, 'whole_cold_qualified': False,
              'trapped_workspace_observed': False, 'performance_qualified': False}
    (output / 'RESULT.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--observer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    if args.worker:
        result = qualify(args.compiler, args.observer, args.output)
        print(json.dumps({k: v for k, v in result.items() if k != 'construction'}, sort_keys=True))
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    result = run_owned([sys.executable, str(Path(__file__).resolve()), '--worker',
        '--compiler', str(args.compiler.resolve()), '--observer', str(args.observer.resolve()),
        '--output', str(out / 'native')], cwd=ROOT,
        env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONPATH': str(ROOT),
             'PYTHONDONTWRITEBYTECODE': '1', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TMPDIR': str(out)},
        stdout_path=out / 'stdout.log', stderr_path=out / 'stderr.log', receipt_path=out / 'owner.json',
        qualification_seconds=120, cleanup_seconds=3)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
