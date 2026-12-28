"""Compare both formal invocations and independently capture every sealed HIA handoff."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import stat
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, FRAME, CANDIDATE, PROGRAMS)
from tools.hia_core_pair_native_build import (
    PROFILES, FRAMER, BRIDGE, TRANSPORT, FRAME_COMMAND, BRIDGE_COMMAND, FRAME_IMAGE, COMPILER, check_frame)
from tools.hia_filter_native_build import PROFILES as FILTERS

ORIGINAL = read(Path(__file__).with_name('original.json'))
BUILDERS = {k: import_module('tools.build_hia_core_' + k + '_cli') for k in PROFILES}


class Observe(Base):
    def block(self, stack, builder):
        super().block(stack, builder)
        stack.enter_context(patch.object(builder, 'NativeHiaJsonImage', side_effect=AssertionError('host packer')))
        stack.enter_context(patch.object(builder.ctypes, 'create_string_buffer', side_effect=AssertionError('host frame')))


def same_report(ordinary, selected):
    ignored = {'native_packer_compile_receipt', 'native_compile_receipts', 'native_build_receipt',
               'native_compile_receipt', 'trusted_in_process_build_packer'}
    for name, item in ordinary.items():
        if name not in ignored:
            need(selected[name] == item, 'changed historical field ' + name)
    if 'trusted_in_process_build_packer' in ordinary:
        need(ordinary['trusted_in_process_build_packer'] and selected['trusted_in_process_build_packer'] is False,
             'changed custody was not recorded')


def inspect(observer, kind, directory, compiler, options):
    profile = PROFILES[kind]
    proof = read(directory / 'build.json')
    packet = read(directory / 'native-pack/receipt.json')
    need(proof['native_build_receipt'] == packet and packet['kind'] == kind
         and packet['hosted_pack_or_manifest_fallback'] is False and not packet['python_compiler_children_started']
         and packet['bundle_limit'] == profile.limit and packet['executable_sha256'] == profile.product
         and packet['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
         and packet['source_builder_image_sha256'] == BUILDER, 'native receipt')
    calls = observer.runs
    records = []
    transport = FILTERS['agent-slice'].command
    expected = [(ENVELOPE, False)] * 3 + [(BUILDER, True), (BRIDGE_COMMAND, False)]
    compile_one = [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
    expected += compile_one * 3 + [(FRAME, False), (BRIDGE_COMMAND, False), (transport, False)] * 2
    sha = (PROGRAMS['digest'], False)
    if kind == 'workspace':
        candidate = read(directory / 'materializer/native-source-builder/receipt.json')
        need(candidate['candidate'] == 'core-workspace-materialize' and not candidate['python_compile_or_manifest_fallback']
             and calls[28][1] == (directory / 'materializer/manifest.json').read_bytes(), 'workspace candidate')
        expected += compile_one + [(CANDIDATE, False), (BUILDER, True)] + [sha]*3 + [(CANDIDATE, False)]
        parts = [(directory / 'materializer/core-workspace-materialize.image.bin').read_bytes(), compiler.read_bytes()]
        manifests = ['materializer/manifest.json']
    else:
        expected += [sha] + (compile_one + [sha, sha, (FRAME_COMMAND, False)]) * 2
        parts = [(directory / (profile.prefix + name + '.image.bin')).read_bytes() for name in ('patch', 'admission')]
        runtime = packet['runtime_digest_receipt']
        need(runtime == read(directory / 'native-runtime-manifest/receipt.json')
             and runtime['status'] == 'VERIFIED_BEFORE_PUBLICATION', 'manifest digests')
        tags = (b'p', b'a') if kind == 'patch' else (b'r', b'b')
        manifests = ['manifest.json', 'admission-manifest.json']
        for i, tag in enumerate(tags):
            pos = 26+6*i
            need(calls[pos][0] == tag + calls[20][1] + calls[pos-2][1] + calls[pos-1][1]
                 and calls[pos][1] == (directory / manifests[i]).read_bytes(), 'manifest handoff')
    expected += [(FRAME, False)] * 2 + [(FRAME_COMMAND, False), (profile.command, False)]
    need(observer.starts == expected and len(calls) == len(expected), 'command or invocation order')
    for row in packet['commands']:
        label = row['label']
        if kind == 'workspace' and label == 'record-0':
            records.extend(candidate['commands'][:-1] + candidate['runtime_digest_receipt']['commands']
                           + candidate['commands'][-1:])
        if kind != 'workspace':
            if label == 'patch':
                records.append(runtime['commands'][0])
            if label in ('patch-manifest', 'admission-manifest'):
                pos = 1 if label == 'patch-manifest' else 3
                records.extend(runtime['commands'][pos:pos+2])
        if row['operation'] == 'build':
            envelope = packet['source_envelopes'][label]
            need(envelope['profile'] == ('H' if label == 'helpers' else 'P')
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
    need(calls[4][0] == b'PF' + Path(TRANSPORT).read_bytes() and calls[5][0] == b'L' + calls[4][1],
         'transport profile')
    for i, tag, image, command in ((14, b'F', FRAME_IMAGE, FRAME_COMMAND), (17, profile.tag, profile.packer, profile.command)):
        raw = calls[i][0][1:]
        need(calls[i][0][:1] == b'L' and digest(raw) == image
             and calls[i+1][0] == b'F' + tag + calls[i][1]
             and calls[i+1][1] == calls[i+2][0] == b'HIAFLT01' + struct.pack('<Q', len(raw)) + raw
             and digest(calls[i+2][1]) == command, 'command handoff')
    frame = calls[-2][1]
    check_frame(kind, frame, *parts)
    need(all(calls[-4+i] == (b'L' + p, struct.pack('<Q', len(p)) + p) for i, p in enumerate(parts))
         and calls[-2][0] == profile.tag + calls[-4][1] + calls[-3][1]
         and frame == calls[-1][0] and digest(frame) == proof['frame_sha256']
         and calls[-1][1] == (directory / profile.name).read_bytes(), 'bundle handoff')
    return {'sealed_children': len(calls), 'product_sha256': profile.product, 'product_bytes': len(calls[-1][1]),
            'frame_bytes': len(frame), 'frame_sha256': digest(frame), 'receipt_sha256': pin(directory / 'build.json'),
            'runtime_manifests': {name: pin(directory / name) for name in manifests}}


def main(work):
    compiler, cold, options = inputs(work)
    need(pin(compiler) == COMPILER, 'wrong compiler')
    observer, result = Observe(), {}
    for kind, builder in BUILDERS.items():
        other, supplied = work / ('ordinary-' + kind), work / ('selected-' + kind)
        directory = work / ('api-' + kind)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            executable = builder.build(directory, compiler, cold, **options)
        need(executable == directory / PROFILES[kind].name and stat.S_IMODE(executable.stat().st_mode) == 0o700,
             'changed API or executable mode')
        for path, row in ORIGINAL[kind].items():
            raw = (directory / path).read_bytes()
            need(raw == (other / path).read_bytes() == (supplied / path).read_bytes()
                 and len(raw) == row['bytes'] and digest(raw) == row['sha256'], 'historical product ' + path)
        for report in (['build.json', 'materializer/build.json'] if kind == 'workspace' else ['build.json']):
            need((directory / report).read_bytes() == (supplied / report).read_bytes(), 'API discrepancy')
            same_report(read(other / report), read(directory / report))
        result[kind] = inspect(observer, kind, directory, compiler, options)
    print(json.dumps({'schema': 'hepta.hia.native-core-pair-audit.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compiler_sha256': pin(compiler), 'profiles': result, 'compile_or_pack_fallback': False,
                      'hosted_validation_and_publication': True, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
