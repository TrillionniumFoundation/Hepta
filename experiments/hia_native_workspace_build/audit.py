"""Independently audit the four-stage HIA builds and verify the original published artifacts."""
from contextlib import ExitStack
import json
from pathlib import Path
import stat
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe, inputs, compare, need, read, digest, pin, BUILDER, ENVELOPE, FRAME, CANDIDATE, PROGRAMS)
from tools import build_hia_core_workspace_pipeline as builder
from tools.hia_filter_native_build import PROFILES
from tools.hia_workspace_native_build import (
    BRIDGE_COMMAND, FRAME_COMMAND, PACK_COMMAND, PRODUCT, COMPILER, CANDIDATES, PACK_IMAGE, FRAME_IMAGE)
from tools.build_hia_json_preflight import CANDIDATES as NAMES

FILES = [label + '/' + name for label, role in CANDIDATES
         for name in (NAMES[role][1] + '.image.bin', 'build.json', 'manifest.json')]
FILES.extend(('pipeline-packer.image.bin', 'hia-workspace-compile', 'build.json'))


def block(observer, stack):
    observer.block(stack, builder)
    stack.enter_context(patch.object(builder, 'NativeHiaJsonImage', side_effect=AssertionError('ctypes packer')))
    stack.enter_context(patch.object(builder.ctypes, 'create_string_buffer', side_effect=AssertionError('ctypes frame')))


def main(work):
    compiler, cold, options = inputs(work)
    observed = work / 'observed'
    other, supplied = work / 'ordinary', work / 'selected'
    observer = Observe()
    with ExitStack() as stack:
        block(observer, stack)
        executable = builder.build(observed, compiler, cold, **options)
    for name in FILES:
        data = (observed / name).read_bytes()
        need(data == (supplied / name).read_bytes(), 'selected ' + name)
        if name.endswith('build.json'):
            compare(other / name, read(observed / name))
        else:
            need(data == (other / name).read_bytes(), 'historical build ' + name)
    proof = read(observed / 'build.json')
    packet = read(observed / 'native-pack/receipt.json')
    need(executable == observed / 'hia-workspace-compile' and pin(executable) == PRODUCT
         and pin(compiler) == COMPILER and stat.S_IMODE(executable.stat().st_mode) == 0o700
         and proof['native_pack_receipt'] == packet and packet['host_pack_child_retained'] is False
         and not packet['python_compiler_children_started'] and proof['mandatory_complete_primitive_Core_admission']
         and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
         and proof['source_builder_image_sha256'] == BUILDER and proof['python_compile_or_pack_fallback'] is False
         and proof['production_activated'] is False and not proof['whole_native_delivery_qualified'], 'identity')
    candidate = [(ENVELOPE, False)] * 2 + [(BUILDER, True), (CANDIDATE, False), (BUILDER, True)]
    candidate += [(PROGRAMS['digest'], False)] * 3 + [(CANDIDATE, False)]
    transport = PROFILES['agent-slice'].command
    expected = candidate * 3 + [(ENVELOPE, False)] * 3 + [(BUILDER, True), (BRIDGE_COMMAND, False)]
    expected += ([(ENVELOPE, False)] * 2 + [(BUILDER, True)]) * 3
    expected += [(FRAME, False), (BRIDGE_COMMAND, False), (transport, False)] * 2
    expected += [(FRAME, False)] * 4 + [(FRAME_COMMAND, False), (PACK_COMMAND, False)]
    calls = observer.runs
    need(observer.starts == expected and len(calls) == 53, 'unobserved command or invocation order')
    records, parts = [], []
    for i, (label, role) in enumerate(CANDIDATES):
        directory = observed / label
        rec = read(directory / 'native-source-builder/receipt.json')
        records.extend(rec['commands'][:-1] + rec['runtime_digest_receipt']['commands'] + rec['commands'][-1:])
        need(rec['candidate'] == role and rec['python_compile_or_manifest_fallback'] is False
             and calls[i*9+8][1] == (directory / 'manifest.json').read_bytes(), 'manifest')
        parts.append((directory / (NAMES[role][1] + '.image.bin')).read_bytes())
    parts.append(compiler.read_bytes())
    for row in packet['commands']:
        if row['operation'] == 'build':
            envelope = packet['source_envelopes'][row['label']]
            need(envelope['profile'] == ('H' if row['label'] == 'helpers' else 'P')
                 and envelope['wire_sha256'] == row['input_sha256']
                 and envelope['hosted_wire_fallback'] is False, 'source envelope')
            records.extend(envelope['commands'])
        records.append(row)
    for row, (stdin, stdout) in zip(records, calls, strict=True):
        need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
             and row['returncode'] == 0, 'unsealed or failed receipt')
        left = row['stdin']['sha256'] if 'stdin' in row else row['input_sha256']
        right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
        need(left == digest(stdin) and right == digest(stdout), 'command bytes')
    need(calls[31][0] == b'PM' + Path('examples/hia_bootstrap/native_filter_packer.hepta').read_bytes()
         and calls[32][0] == b'L' + calls[31][1], 'transport handoff')
    for i, tag, image, command in ((41, b'M', FRAME_IMAGE, FRAME_COMMAND), (44, b'B', PACK_IMAGE, PACK_COMMAND)):
        raw = calls[i][0][1:]
        need(calls[i][0][:1] == b'L' and digest(raw) == image
             and calls[i+1][0] == b'F' + tag + calls[i][1]
             and calls[i+1][1] == calls[i+2][0] == b'HIAFLT01' + struct.pack('<Q', len(raw)) + raw
             and digest(calls[i+2][1]) == command, 'transport materialization')
    frame = struct.pack('<6Q', builder.MAGIC, *map(len, parts), 1) + b''.join(parts)
    need(all(calls[47+i] == (b'L' + p, struct.pack('<Q', len(p)) + p) for i, p in enumerate(parts))
         and calls[51][0] == b''.join(c[1] for c in calls[47:51])
         and calls[51][1] == calls[52][0] == frame
         and calls[52][1] == executable.read_bytes() and digest(frame) == proof['frame_sha256']
         and digest(frame) == '0b56144e22e8e0a41ddcee9dcae2a262eb3f547f0e2156a4747c551ed742548a',
         'workspace bundle handoff')
    print(json.dumps({'schema': 'hepta.hia.native-workspace-audit.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'native_children': len(calls), 'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'selected_manifest_sha256': pin(observed / 'build.json'), 'compiler_sha256': pin(compiler),
                      'images': proof['image_sha256'], 'frame_sha256': digest(frame), 'frame_bytes': len(frame),
                      'product_sha256': pin(executable), 'executable_bytes': len(calls[52][1]),
                      'mandatory_complete_primitive_Core_admission': True, 'compile_or_pack_fallback': False,
                      'hosted_validation_and_publication': True, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
