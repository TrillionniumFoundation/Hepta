"""Compare all original, selected CLI and selected API composite artifacts."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, compare, need, read, digest, pin, BUILDER, ENVELOPE, CANDIDATE, PROGRAMS)
from tools.hia_composite_native_build import GROUPS, COMMAND, verify

OWNERS = {
    'functions': '0f16455a1d437bfae2dcbfec08489cb6df00c2c50f4b2be52f6197cf30242c73',
    'constructor': '079237cc7da593243be0c8132bdafedf9306cdc3e991cd8dcc43c10b93c75045',
    'outer': 'cf73506d80a38fa60fd79678d852b50e3b08a460c5c6b69b918e426cf5811905',
}


class Observe(Base):
    def encode(self, value, *args, **kwargs):
        if type(value) is dict and 'kernels' in value and 'types_source_sha256' in value:
            raise AssertionError('host-rendered composite manifest')
        return super().encode(value, *args, **kwargs)


def layout(group):
    module = import_module('hepta.hia_composite_' + group + '_native')
    prefix = GROUPS[group][1]
    return [(name, prefix + name) for name in module.KERNELS]


def names(group):
    files = [name + '/' + path for name, role in layout(group)
             for path in (role + '.image.bin', 'build.json', 'manifest.json')]
    return files + ['build.json', 'manifest.json']


def main(work):
    compiler, cold, options = inputs(work)
    observer = Observe()
    result = {}
    for group, expected_pin in OWNERS.items():
        builder = import_module('tools.build_hia_composite_' + group)
        folder = work / ('observed-' + group)
        ordinary = work / ('ordinary-' + group)
        selected = work / ('selected-' + group)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            manifest = builder.build(folder, compiler, cold, **options)
        need(manifest == folder / 'manifest.json' and pin(manifest) == expected_pin, 'unexpected group identity')
        for file in names(group):
            data = (folder / file).read_bytes()
            need(data == (selected / file).read_bytes(), 'API or CLI selection mismatch ' + file)
            if file.endswith('build.json'):
                compare(ordinary / file, read(folder / file))
            else:
                need(data == (ordinary / file).read_bytes(), 'original output changed ' + file)
        report = read(folder / 'build.json')
        proof = read(folder / 'native-pack/receipt.json')
        wire = manifest.read_bytes()
        verify(wire, report['manifest'])
        need(report['native_manifest_receipt'] == proof and report['production_activated'] is False
             and report['python_compile_or_manifest_fallback'] is False
             and report['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and report['source_builder_image_sha256'] == BUILDER and proof['kind'] == group
             and proof['hosted_manifest_fallback'] is False and proof['python_compiler_children_started'] == 0,
             'outer custody')
        tag, _, _, deps = GROUPS[group]
        candidate = [(ENVELOPE, False)] * 2 + [(BUILDER, True), (CANDIDATE, False), (BUILDER, True)]
        digest_call = (PROGRAMS['digest'], False)
        candidate += [digest_call] * 3 + [(CANDIDATE, False)]
        expected = candidate * len(layout(group)) + [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
        expected += [digest_call] * len(deps) + [(COMMAND, False)]
        calls = observer.runs
        need(observer.starts == expected and len(calls) == len(expected), 'unobserved process or execution order')
        records, kernels = [], {}
        for i, (name, role) in enumerate(layout(group)):
            directory = folder / name
            receipt = read(directory / 'native-source-builder/receipt.json')
            records.extend(receipt['commands'][:-1] + receipt['runtime_digest_receipt']['commands'] + receipt['commands'][-1:])
            member = directory / 'manifest.json'
            need(receipt['candidate'] == role and calls[9*i+8][1] == member.read_bytes()
                 and not receipt['python_compile_or_manifest_fallback'], 'kernel handoff')
            kernels[role] = {'image_sha256': pin(directory / (role + '.image.bin')), 'manifest_sha256': pin(member)}
        envelope = proof['source_envelopes']['cli']
        need(envelope['profile'] == 'P' and envelope['wire_sha256'] == proof['commands'][0]['input_sha256']
             and not envelope['hosted_wire_fallback'], 'manifest command source')
        records.extend(envelope['commands'] + proof['commands'][:1])
        records.extend(proof['dependency_digests']['commands'] + proof['commands'][-1:])
        for row, (stdin, stdout) in zip(records, calls, strict=True):
            need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
                 and row['returncode'] == 0, 'incomplete command custody')
            left = row['stdin']['sha256'] if 'stdin' in row else row['input_sha256']
            right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
            need(left == digest(stdin) and right == digest(stdout), 'command input or output differs')
        sources = []
        for key in deps:
            file = {'helpers': 'task_helpers', 'types': 'composite_types'}.get(key, 'composite_' + key)
            sources.append((Path('examples/hia_bootstrap') / (file + '.hepta')).read_bytes())
        hashes = [bytes.fromhex(digest(data)) for data in sources]
        need(calls[-len(deps)-1:-1] == list(zip(sources, hashes, strict=True))
             and calls[-1] == (tag + b''.join(hashes), wire), 'dependency handoff')
        result[group] = {'manifest_sha256': pin(manifest), 'native_children': len(calls),
                         'dependencies': list(deps), 'kernels': kernels}
    print(json.dumps({'schema': 'hepta.hia.native-composite-comparison.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compiler_sha256': pin(compiler), 'manifest_command_sha256': COMMAND, 'groups': result,
                      'compile_or_manifest_fallback': False, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
