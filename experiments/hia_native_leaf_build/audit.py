"""Independently inventory both native producers and every sealed command input and output."""
from contextlib import ExitStack
import json
from pathlib import Path
import stat
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, PROGRAMS)
from tools import build_hia_scalar_leaf_native as first, build_hia_scalar_leaf_immediates_native as second
from tools.hia_leaf_native_build import PROFILES, COMMAND, PROGRAM, MANIFEST, check_profile
from tools.hia_release_native_pack import _images

BUILDERS = {1: first, 2: second}
ORIGINAL = read(Path(__file__).with_name('original.json'))


class Observe(Base):
    def encode(self, value, *args, **kwargs):
        if type(value) is dict and 'executable_bytes' in value and 'cold_report_sha256' in value and 'output_profile' in value:
            raise AssertionError('host manifest fallback')
        return super().encode(value, *args, **kwargs)

    def block(self, stack, builder):
        super().block(stack, builder)
        stack.enter_context(patch.object(builder, 'executable_source', side_effect=AssertionError('host profile')))
        stack.enter_context(patch.object(json, 'dump', side_effect=AssertionError('host manifest stream')))


def main(work):
    compiler, cold, options = inputs(work)
    observer, results = Observe(), {}
    for version, builder in BUILDERS.items():
        profile = PROFILES[version]
        name = profile.module
        fixture = ORIGINAL[name]
        ordinary, selected = work / ('ordinary-' + name), work / ('selected-' + name)
        directory = work / ('api-' + name)
        observer.starts.clear()
        observer.runs.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            manifest = builder.build(directory, compiler, cold, **options)
        report = read(directory / 'build.json')
        proof = read(directory / 'native-pack/receipt.json')
        need(proof == report['native_build_receipt'] and proof['source_builder_image_sha256'] == BUILDER
             and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and proof['hosted_profile_or_manifest_fallback'] is False and not proof['python_compiler_children_started']
             and manifest == directory / MANIFEST and pin(manifest) == report['producer_manifest_sha256']
             and (selected / 'build.json').read_bytes() == (directory / 'build.json').read_bytes(), 'report')
        for key, val in read(ordinary / 'build.json').items():
            if key not in ('flat_compile_receipt', 'exec_compile_receipt'):
                need(report[key] == val, 'changed historical field ' + key)
        for file, expected in fixture['identities'].items():
            path = directory / file
            need(pin(path) == expected['sha256'] and path.stat().st_size == expected['bytes']
                 and path.read_bytes() == (ordinary / file).read_bytes() == (selected / file).read_bytes(),
                 'pre-change producer identity')
        expected = fixture['manifest']
        expected['cold_report_sha256'] = pin(cold)
        expected['source_sha256']['docs/HIA_SELFHOST_CORE_SUPPORT.json'] = pin(Path('docs/HIA_SELFHOST_CORE_SUPPORT.json'))
        value = read(manifest)
        need(value == expected and manifest.read_bytes() == (ordinary / MANIFEST).read_bytes()
             == (selected / MANIFEST).read_bytes(), 'producer selection')
        path = directory / expected['executable_path']
        need(stat.S_IMODE(path.stat().st_mode) == 0o500 and path.stat().st_nlink == manifest.stat().st_nlink == 1,
             'selection custody')
        profile.owner._Selection(manifest, pin(manifest)).check()
        calls = observer.runs
        source = builder.SOURCE.read_bytes()
        check_profile(source, calls[3][1], name)
        need(calls[3][0] == b'P' + bytes([version]) + source, 'profile input')
        stages = [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
        count = len(profile.owner.SOURCE_FILES) + 4
        expected = stages + [(COMMAND, False)] + stages*2 + [(PROGRAMS['digest'], False)]*count + [(COMMAND, False)]
        need(observer.starts == expected and len(calls) == len(expected), 'unexpected native handoff')
        for pos, data, expected in ((0, Path(PROGRAM).read_bytes(), COMMAND), (4, source, profile.image),
                                    (7, calls[3][1], profile.executable)):
            a, b, c = calls[pos:pos+3]
            need(a[0] == b'L' + data and b[0] == b'P' + a[1] and c[0] == b[1]
                 and digest(_images(c[1], {'cli': data})['cli']) == expected, 'source compilation')
        data = [cold.read_bytes(), compiler.read_bytes(), path.read_bytes(),
                (directory / (profile.prefix + 'flat.image.bin')).read_bytes()]
        data += [Path(key).read_bytes() for key in sorted(profile.owner.SOURCE_FILES)]
        for item, (raw, sha) in zip(data, calls[10:-1], strict=True):
            need(item == raw and sha.hex() == digest(raw), 'incorrect native digest')
        need(calls[-1] == (b'M' + bytes([version]) + b''.join(r[1] for r in calls[10:-1]), manifest.read_bytes()),
             'manifest handoff')
        records = []
        for row in proof['commands']:
            if row['operation'] == 'build':
                envelope = proof['source_envelopes'][row['label']]
                need(envelope['profile'] == 'P' and envelope['wire_sha256'] == row['input_sha256']
                     and not envelope['hosted_wire_fallback'], 'source envelope')
                records.extend(envelope['commands'])
            if row['label'] == 'manifest':
                runtime = proof['runtime_digest_receipt']
                need(runtime == read(directory / 'native-runtime-manifest/receipt.json')
                     and runtime['status'] == 'VERIFIED_BEFORE_PUBLICATION', 'digest receipt')
                records.extend(runtime['commands'])
            records.append(row)
        for row, (raw, stdout) in zip(records, calls, strict=True):
            key = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
            need(row['wall_limit_seconds'] == 20 and row['kernel_seals'] & 15 == 15 and row['returncode'] == 0
                 and row['input_sha256'] == digest(raw) and key == digest(stdout), 'command evidence')
        results[name] = {'sealed_children': len(calls), 'manifest_sha256': pin(manifest),
                         'source_count': len(profile.owner.SOURCE_FILES), 'native_digests': count,
                         'flat_sha256': profile.image, 'executable_sha256': profile.executable,
                         'published_receipt_sha256': pin(directory / 'build.json')}
    print(json.dumps({'schema': 'hepta.hia.native-leaf-audit.v1', 'status': 'PASS', 'profiles': results,
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compile_profile_or_manifest_fallback': False, 'production_activated': False},
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
