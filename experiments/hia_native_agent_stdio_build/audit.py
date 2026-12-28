"""Compare both formal invocations and independently capture every sealed HIA handoff."""
from contextlib import ExitStack
import json
from pathlib import Path
import stat
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, FRAME, CANDIDATE, PROGRAMS)
from tools import build_hia_agent_stdio as builder
from tools.hia_agent_stdio_native_build import COMMAND, PROFILES, PACK, PROFILE, PROGRAM, SOURCES, check_frame
from tools.hia_release_native_pack import _images

ORIGINAL = read(Path(__file__).with_name('original.json'))


class Observe(Base):
    def block(self, stack, owner):
        pack = struct.pack

        def checked(format_string, *args):
            if args and args[0] == owner.MAGIC:
                raise AssertionError('host Agent frame')
            return pack(format_string, *args)

        super().block(stack, owner)
        stack.enter_context(patch.object(owner, 'build_frontend', side_effect=AssertionError('ordinary frontend')))
        stack.enter_context(patch.object(struct, 'pack', side_effect=checked))


def inspect(observer, profile, directory, compiler, options):
    report = read(directory / 'build.json')
    proof = read(directory / 'native-pack/receipt.json')
    child = read(directory / 'frontend/native-source-builder/receipt.json')
    mode, executable = PROFILES[profile]
    need(report['native_build_receipt'] == proof and proof['output_profile'] == profile
         and proof['hosted_pack_or_manifest_fallback'] is False and not proof['python_compiler_children_started']
         and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
         and proof['source_builder_image_sha256'] == BUILDER and proof['executable_sha256'] == executable
         and proof['frontend_receipt_sha256'] == pin(directory / 'frontend/build.json')
         and not child['python_compile_or_manifest_fallback'] and child['candidate'] == 'core-frontend',
         'unexpected build receipt')
    calls, records = observer.runs, []
    compile_one = [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
    expected = [(ENVELOPE, False)] * 3 + [(BUILDER, True)]
    expected += compile_one + [(CANDIDATE, False), (BUILDER, True)] + [(PROGRAMS['digest'], False)]*3 + [(CANDIDATE, False)]
    expected += compile_one*3 + [(COMMAND, False)] + compile_one + [(FRAME, False)]*4 + [(COMMAND, False), (PACK, False)]
    need(observer.starts == expected and len(calls) == len(expected), 'command order')
    for row in proof['commands']:
        label = row['label']
        if label == 'agent-dispatch':
            records.extend(child['commands'][:-1] + child['runtime_digest_receipt']['commands'] + child['commands'][-1:])
        if row['operation'] == 'build':
            envelope = proof['source_envelopes'][label]
            need(envelope['profile'] == ('H' if label == 'helpers' else 'P')
                 and envelope['wire_sha256'] == row['input_sha256']
                 and not envelope['hosted_wire_fallback'], 'source envelope')
            records.extend(envelope['commands'])
        records.append(row)
    for row, (stdin, stdout) in zip(records, calls, strict=True):
        need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
             and row['returncode'] == 0, 'unsealed or failed receipt')
        left = row['stdin']['sha256'] if 'stdin' in row else row['input_sha256']
        right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
        need(left == digest(stdin) and right == digest(stdout), 'command bytes')
    need(calls[12][1] == (directory / 'frontend/manifest.json').read_bytes(), 'frontend handoff')
    profiled = calls[22][1]
    need(calls[22][0] == b'P' + builder.PACKER.read_bytes() and digest(profiled) == PROFILE, 'packer profile')
    units = [(13, builder.DISPATCH.read_bytes(), SOURCES['agent-dispatch'][1]),
             (16, builder.ASSEMBLY_FRONTEND.read_bytes(), SOURCES['assembly-v2-frontend'][1]),
             (19, builder.PACKER.read_bytes(), SOURCES['agent-packer'][1]), (23, profiled, PACK)]
    for i, source, identity in units:
        a, b, c = calls[i:i+3]
        need(a == (b'L'+source, struct.pack('<Q', len(source)) + source) and b[0] == b'P' + a[1]
             and c[0] == b[1] and digest(_images(c[1], {'cli': source})['cli']) == identity,
             'compiler handoff')
    parts = [(directory / name).read_bytes() for name in ('agent-dispatch.image.bin',
             'frontend/core-json-frontend.image.bin', 'assembly-v2-frontend.image.bin')] + [compiler.read_bytes()]
    for i, part in enumerate(parts):
        need(calls[26+i] == (b'L' + part, struct.pack('<Q', len(part)) + part), 'record order')
    frame = calls[30][1]
    check_frame(frame, profile, parts)
    need(calls[30][0] == b'F' + bytes([mode]) + b''.join(row[1] for row in calls[26:30])
         and frame == calls[31][0] and digest(frame) == report['frame_sha256'] == proof['frame_sha256']
         and calls[31][1] == (directory / 'hia-native').read_bytes(), 'Agent delivery')
    return {'sealed_children': len(calls), 'product_sha256': executable, 'frame_sha256': digest(frame),
            'frame_bytes': len(frame), 'product_bytes': len(calls[31][1]), 'receipt_sha256': pin(directory / 'build.json'),
            'products': {path: pin(directory / path) for path in ORIGINAL[profile]}}


def main(work):
    compiler, cold, options = inputs(work)
    observer, results = Observe(), {}
    for profile in PROFILES:
        other, selected = work / ('ordinary-' + profile), work / ('selected-' + profile)
        directory = work / ('api-' + profile)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            executable = builder.build(directory, compiler, cold, output_profile=profile, **options)
        need(executable == directory / 'hia-native' and stat.S_IMODE(executable.stat().st_mode) == 0o700, 'mode')
        for path, row in ORIGINAL[profile].items():
            raw = (directory / path).read_bytes()
            need(raw == (other / path).read_bytes() == (selected / path).read_bytes()
                 and len(raw) == row['bytes'] and digest(raw) == row['sha256'], 'historical ' + path)
        for path in ('build.json', 'frontend/build.json'):
            need((directory / path).read_bytes() == (selected / path).read_bytes(), 'CLI discrepancy')
            result = read(directory / path)
            for key, value in read(other / path).items():
                if key not in ('assembly_frontend_compile_receipt', 'dispatch_compile_receipt',
                               'packer_compile_receipt', 'pack_receipt', 'native_compile_receipt'):
                    need(result[key] == value, 'changed field ' + key)
        results[profile] = inspect(observer, profile, directory, compiler, options)
    print(json.dumps({'schema': 'hepta.hia.native-agent-stdio-audit.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compiler_sha256': pin(compiler), 'profiles': results, 'compile_or_pack_fallback': False,
                      'hosted_validation_and_publication': True, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
