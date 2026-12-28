"""Compare all original, selected CLI and selected API Core backend artifacts."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, PROGRAMS)
from tools.hia_machine_native_build import (
    BACKEND_OWNERS as OWNERS, BACKEND_COMMAND as COMMAND, BACKEND_TAGS as TAGS, BACKEND_PROGRAM as PROGRAM,
    verify_bundle)
from tools.hia_release_native_pack import _images

ORIGINAL = read(Path(__file__).with_name('original.json'))


class Observe(Base):
    def encode(self, value, *args, **kwargs):
        if type(value) is dict and 'unit_manifests' in value:
            raise AssertionError('host-rendered bundle manifest')
        return super().encode(value, *args, **kwargs)


def names(group):
    members = OWNERS[group]
    if len(members) == 1:
        return [group.replace('_', '-') + '.image.bin', 'build.json', 'manifest.json']
    return [name + '/' + suffix for name in members for suffix in (name + '.image.bin', 'manifest.json')] + [
        'build.json', 'manifest.json']


def compare(old, new):
    need(old.keys() <= new.keys(), 'lost original build fields')
    for k, v in old.items():
        if k == 'units':
            for x, y in zip(v, new[k], strict=True):
                compare(x, y)
        elif k != 'native_compile_receipt':
            need(v == new[k], 'changed build field ' + k)
        else:
            for field in ('input_sha256', 'produced_sha256', 'produced_bytes'):
                need(v[field] == new[k][field], 'changed compiler receipt ' + field)


def main(work):
    compiler, cold, options = inputs(work)
    observer = Observe()
    result = {}
    for group, members in OWNERS.items():
        builder = import_module('tools.build_hia_' + group)
        folder = work / ('observed-' + group)
        ordinary = work / ('ordinary-' + group)
        selected = work / ('selected-' + group)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            manifest = builder.build(folder, compiler, cold, **options)
        need(manifest == folder / 'manifest.json', 'unexpected product')
        for file in names(group):
            data = (folder / file).read_bytes()
            need(data == (selected / file).read_bytes(), 'API or CLI selection mismatch ' + file)
            if file == 'build.json':
                compare(read(ordinary / file), read(folder / file))
            else:
                need(data == (ordinary / file).read_bytes(), 'original output changed ' + file)
        for file, ref in ORIGINAL[group].items():
            leaf = folder / file
            need(ref['manifest_sha256'] == pin(leaf) and ref['manifest_bytes'] == leaf.stat().st_size
                 and read(leaf)['schema'] == ref['schema'], 'old tree manifest identity')
            if 'image_path' in ref:
                image = leaf.parent / ref['image_path']
                need(ref['image_sha256'] == pin(image) and ref['image_bytes'] == image.stat().st_size, 'old tree image')
        report = read(folder / 'build.json')
        proof = read(folder / 'native-pack/receipt.json')
        wire = manifest.read_bytes()
        need(report['native_manifest_receipt'] == proof and report['production_activated'] is False
             and report['python_compile_or_manifest_fallback'] is False
             and report['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
             and report['source_builder_image_sha256'] == BUILDER and proof['kind'] == group
             and proof['hosted_manifest_fallback'] is False and proof['python_compiler_children_started'] == 0
             and proof['manifest_sha256'] == digest(wire)
             and proof['runtime_digests'] == read(folder / 'native-runtime-manifest/receipt.json'), 'custody')
        bundle = len(members) > 1
        envelope_calls = [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
        digest_call = (PROGRAMS['digest'], False)
        expected = envelope_calls + [digest_call]
        expected += (envelope_calls + [digest_call] * 2 + [(COMMAND, False)]) * len(members)
        if bundle:
            expected += [digest_call, (COMMAND, False)]
        calls = observer.runs
        need(observer.starts == expected and len(calls) == len(expected), 'child identity or execution order')
        commands = proof['commands']
        digests = proof['runtime_digests']['commands']
        records = []

        def compiled(label, row, source, start):
            envelope = proof['source_envelopes'][label]
            need(envelope['profile'] == 'P' and envelope['wire_sha256'] == row['input_sha256']
                 and not envelope['hosted_wire_fallback'], 'compiler source envelope')
            records.extend(envelope['commands'] + [row])
            need(calls[start][0] == b'L' + source and calls[start+1][0] == b'P' + calls[start][1]
                 and calls[start+2][0] == calls[start+1][1], 'compiler input')
            return _images(calls[start+2][1], {'cli': source})['cli']

        need(digest(compiled('cli', commands[0], Path(PROGRAM).read_bytes(), 0)) == COMMAND, 'command image')
        compiler_key = bytes.fromhex(pin(compiler))
        records.append(digests[0])
        need(calls[3] == (compiler.read_bytes(), compiler_key), 'compiler digest')
        for i, name in enumerate(members):
            start = 4 + i * 6
            source = (Path('examples/hia_bootstrap') / (name + '.hepta')).read_bytes()
            image = compiled('compile-' + name, commands[2*i+1], source, start)
            unit = folder / name if bundle else folder
            leaf = unit / 'manifest.json'
            need(image == (unit / read(leaf)['image_path']).read_bytes(), 'unrelated machine image')
            a = bytes.fromhex(digest(image))
            b = bytes.fromhex(digest(source))
            need(calls[start+3:start+6] == [(image, a), (source, b),
                                            (TAGS[name] + compiler_key + a + b, leaf.read_bytes())], 'unit handoff')
            records.extend(digests[1+2*i:3+2*i] + [commands[2*i+2]])
        if bundle:
            verify_bundle(wire, report['bundle'])
            abi = Path(import_module('hepta.hia_' + group + '_selection').ABI_SOURCE).read_bytes()
            key = bytes.fromhex(digest(abi))
            need(calls[-2:] == [(abi, key), (TAGS[group] + key + compiler_key, wire)], 'bundle handoff')
            records.extend([digests[-1], commands[-1]])
        for row, (stdin, stdout) in zip(records, calls, strict=True):
            need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
                 and row['returncode'] == 0, 'incomplete command custody')
            right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
            need(row['input_sha256'] == digest(stdin) and right == digest(stdout), 'command bytes differ')
        result[group] = {'manifest_sha256': pin(manifest), 'native_children': len(calls),
                         'compiled_units': len(members), 'verified_manifests': len(ORIGINAL[group])}
    print(json.dumps({'schema': 'hepta.hia.native-backend-comparison.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compiler_sha256': pin(compiler), 'manifest_command_sha256': COMMAND, 'groups': result,
                      'compile_or_manifest_fallback': False, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
