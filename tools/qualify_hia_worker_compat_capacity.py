"""Reproduce the compatibility DAG capacity failure and check its exact repair.

This component gate runs the supplied pinned native source builder at its
unchanged limits. It retains the two real 1539-block rejection witnesses,
compiles both repaired complete DAGs, and compares the original and repaired
read-only artifact guards against an independent layout specification.
It grants no cold, installation, request, or whole-delivery qualification.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def qualify(source_builder: Path, expected_sha256: str, output: Path):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tests.hia_worker_release_alias_controls import function_source
    from tools.generate_hia_artifact_publication import document
    from tools.generate_hia_worker_install_owner import policy_source
    from tools.hia_worker_protocols import canonical_module, protocol

    source_builder = source_builder.resolve(strict=True)
    builder_bytes = source_builder.read_bytes()
    if sha256(builder_bytes).hexdigest() != expected_sha256:
        raise ValueError('native source builder differs from the supplied pin')
    output = output.resolve()
    output.mkdir(mode=0o700)
    report = {'schema': 'hepta.hia.worker-compat-capacity-component.v1',
              'passed': False, 'native_source_builder': str(source_builder),
              'native_source_builder_sha256': expected_sha256,
              'limits': {'functions': 128, 'blocks': 1536, 'instructions': 8192,
                         'source_bytes': 1048576, 'image_bytes': 1048576,
                         'compile_seconds': 20},
              'whole_cold_qualified': False, 'installed_request_executed': False,
              'whole_native_delivery_qualified': False, 'compiles': []}

    def compile_source(label, raw, expected):
        (output / (label + '.hepta')).write_bytes(raw)
        started = time.monotonic_ns()
        child = subprocess.run([str(source_builder), 'compile'], input=raw,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env={'PATH': ''}, timeout=20)
        (output / (label + '.stdout')).write_bytes(child.stdout)
        (output / (label + '.stderr')).write_bytes(child.stderr)
        row = {'label': label, 'input_bytes': len(raw),
               'input_sha256': sha256(raw).hexdigest(),
               'returncode': child.returncode, 'elapsed_ns': time.monotonic_ns() - started,
               'output_bytes': len(child.stdout), 'output_sha256': sha256(child.stdout).hexdigest(),
               'stderr_bytes': len(child.stderr)}
        report['compiles'].append(row)
        if child.returncode != expected or child.stderr:
            raise ValueError('unexpected native compilation result: ' + label)
        if (expected == 0 and not 0 < len(child.stdout) <= 1048576
                or expected != 0 and child.stdout):
            raise ValueError('unexpected native compilation output: ' + label)
        return child.stdout

    images = []
    try:
        for number in ('01', '02'):
            name = protocol(number).install_stem + '_dag'
            module = canonical_module(number, name)
            original = policy_source(stage=True, protocol=number, compact_header=False)
            fixed = policy_source(stage=True, protocol=number)
            for label, source, status, blocks in (
                    ('original', original, 18, 1539), ('repaired', fixed, 0, 1503)):
                doc = document(source, module)
                if sum(len(f['blocks']) for f in doc['functions']) != blocks:
                    raise ValueError('complete compatibility DAG capacity witness changed')
                raw = render_assembly(doc).encode()
                if label == 'repaired' and raw != (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes():
                    raise ValueError('checked-in compatibility DAG differs from its complete author')
                compile_source(number + '-' + label, raw, status)

        for label, number, compact in (('original', '02', False),
                                       ('repaired-01', '01', True),
                                       ('repaired-02', '02', True)):
            prefix = ('def probe(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n'
                      '    return artifact_header(w,get(w,16))\n\n')
            source = prefix + function_source('artifact_header', number, compact_header=compact)
            raw = render_assembly(document(source, 'worker_header_' + label.replace('-', '_'))).encode()
            image = compile_source('header-' + label, raw, 0)
            images.append(NativeHiaJsonImage(image, sha256(image).hexdigest()))

        fields = ((49176,8,4194656),(49328,8,17179869188),(49336,8,232),
            (49344,8,4194536),(49352,8,4194536),(49360,8,120),(49368,8,120),
            (49376,8,4),(49384,8,412316860425),(49392,4,1),
            (49396,8,6217584620943264072),(49404,4,0),
            (49408,8,3552306853973150024),(49416,8,1),(49424,8,4194656),
            (49432,8,4194672),(49440,8,16),(49448,8,128),(49456,8,96),
            (49464,8,24),(49472,8,0),(49480,8,0),(49488,8,63),(49496,8,0))
        baseline = bytearray(65536)
        struct.pack_into('<Q', baseline, 16, 512)
        addresses = []
        for at, width, value in fields:
            baseline[at:at + width] = value.to_bytes(width, 'little')
            addresses.extend(range(at, at + width))
        if len(addresses) != len(set(addresses)):
            raise ValueError('independent artifact fields overlap')

        def variants():
            yield 'valid', bytes(baseline)
            for at in addresses:
                for bit in range(8):
                    changed = bytearray(baseline)
                    changed[at] ^= 1 << bit
                    yield str(at) + ':' + str(bit), bytes(changed)
            for size in (0,351,352,353,367,368,369,511,512,(1 << 64) - 1):
                changed = bytearray(baseline)
                struct.pack_into('<Q', changed, 16, size)
                yield 'size:' + str(size), bytes(changed)

        stream = sha256()
        count = 0
        for label, state in variants():
            size, = struct.unpack_from('<Q', state, 16)
            entry, = struct.unpack_from('<Q', state, 49432)
            expected = int(size >= 352 and 4194656 < entry < ((4194304 + size) & ((1 << 64) - 1))
                and all(at == 49432 or int.from_bytes(state[at:at + width], 'little') == value
                        for at, width, value in fields))
            results = []
            for executable in images:
                request = ctypes.create_string_buffer(bytes([0xA5]) * 128, 128)
                answer = ctypes.create_string_buffer(bytes([0xA5]) * 128, 128)
                scratch = ctypes.create_string_buffer(state, len(state))
                actual = executable._entry(request, 128, answer, 128, scratch, len(state))
                if (actual != expected or request.raw != bytes([0xA5]) * 128
                        or answer.raw != bytes([0xA5]) * 128 or scratch.raw != state):
                    raise ValueError('native artifact guard differs from independent case: ' + label)
                results.append(actual)
            stream.update(label.encode() + b'\0' + state + bytes(results))
            count += 1
        report['header_controls'] = {'count': count, 'native_calls': count * len(images),
            'observed_field_bytes': len(addresses), 'case_stream_sha256': stream.hexdigest(),
            'independent_layout_equal': True, 'complete_readonly_buffers_equal': True}
        if source_builder.read_bytes() != builder_bytes:
            raise ValueError('native source builder changed during qualification')
        report['passed'] = True
    finally:
        for executable in images:
            del executable._entry
            executable._mapping.close()
        (output / 'qualification.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-builder', type=Path, required=True)
    parser.add_argument('--expected-source-builder-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    print(json.dumps(qualify(args.source_builder, args.expected_source_builder_sha256, args.output),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
