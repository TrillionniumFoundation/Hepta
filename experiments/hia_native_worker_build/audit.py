"""Compare both formal invocations and independently capture every sealed HIA handoff."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from experiments.hia_native_filters.audit import (
    Observe as Base, inputs, need, read, digest, pin, BUILDER, ENVELOPE, PROGRAMS)
from tools.hia_worker_native_build import COMMAND, IMAGES, PROGRAM, SOURCES, TAGS
from tools.hia_release_native_pack import _images

ORIGINAL = read(Path(__file__).with_name('original.json'))
LEASE = read(Path(__file__).with_name('owned_lease.json'))
need(set(LEASE) == {'owned_lease_transition'} and not (ORIGINAL.keys() & LEASE.keys())
     and set(ORIGINAL) | set(LEASE) == set(IMAGES), 'Worker inventory differs')
ORIGINAL.update(LEASE)
BUILDERS = {k: import_module('tools.build_hia_' + k) for k in IMAGES}


class Observe(Base):
    def encode(self, value, *args, **kwargs):
        if type(value) is dict and 'policy_manifest' in value:
            raise AssertionError('host bundle manifest')
        return super().encode(value, *args, **kwargs)

    def block(self, stack, builder):
        super().block(stack, builder)
        stack.enter_context(patch.object(json, 'dump', side_effect=AssertionError('host manifest stream')))


def same_report(ordinary, selected):
    def omit(value):
        if type(value) is dict:
            return {k: omit(v) for k, v in value.items() if k not in ('native_compile_receipt', 'native_build_receipt')}
        return value
    need(omit(ordinary) == omit(selected), 'changed historical record')


def inspect(observer, kind, directory, compiler, options):
    report = read(directory / 'build.json')
    proof = read(directory / 'native-pack/receipt.json')
    runtime = proof['runtime_digests']
    need(report['native_build_receipt'] == proof and proof['kind'] == kind
         and proof['hosted_manifest_fallback'] is False and proof['python_compiler_children_started'] == 0
         and proof['hosted_verification_and_publication'] is True
         and proof['manifest_sha256'] == pin(directory / 'manifest.json')
         and proof['source_builder_manifest_sha256'] == options['source_builder_manifest_sha256']
         and proof['source_builder_image_sha256'] == BUILDER and runtime['status'] == 'VERIFIED_BEFORE_PUBLICATION'
         and runtime == read(directory / 'native-runtime-manifest/receipt.json'), 'receipt')
    records, calls = [], observer.runs
    rows = {row['label']: row for row in proof['commands'] + runtime['commands']}
    compile_one = [(ENVELOPE, False)] * 2 + [(BUILDER, True)]
    sha, emit = (PROGRAMS['digest'], False), (COMMAND, False)
    expected = compile_one + [sha]
    roles = [('worker_report', 'policy/'), ('json_wire', 'wire/')] if kind == 'worker_report' else [(kind, '')]
    expected += (compile_one + [sha, sha, emit]) * len(roles)
    if kind == 'worker_report':
        expected += [sha, sha, emit]
    need(observer.starts == expected and len(calls) == len(expected), 'command order')

    def compiled(label, source, image):
        envelope, row = proof['source_envelopes'][label], rows[label]
        need(envelope['profile'] == 'P' and row['operation'] == 'build'
             and envelope['wire_sha256'] == row['input_sha256']
             and envelope['hosted_wire_fallback'] is False, 'source envelope')
        start = len(records)
        a, b, c = calls[start:start+3]
        need(a == (b'L'+source, struct.pack('<Q', len(source)) + source)
             and b[0] == b'P' + a[1] and c[0] == b[1]
             and digest(_images(c[1], {'cli': source})['cli']) == image, 'source command ' + label)
        records.extend(envelope['commands'] + [row])

    def hashed(label, source):
        raw, sha = calls[len(records)]
        need(source == raw and sha.hex() == digest(source), 'digest ' + label)
        records.append(rows[label])
        return sha

    def rendered(label, request, manifest):
        need(calls[len(records)] == (request, manifest.read_bytes()), 'manifest ' + label)
        records.append(rows[label])

    compiled('cli', Path(PROGRAM).read_bytes(), COMMAND)
    key = hashed('compiler', compiler.read_bytes())
    for name, prefix in roles:
        source = Path(SOURCES[name]).read_bytes()
        compiled('compile-' + name, source, IMAGES[name])
        manifest = directory / prefix / 'manifest.json'
        image = (manifest.parent / read(manifest)['image_path']).read_bytes()
        need(digest(image) == IMAGES[name], 'unexpected image')
        token = TAGS[name] + key + hashed(name + '-image', image) + hashed(name + '-source', source)
        rendered('manifest-' + name, token, manifest)
    if kind == 'worker_report':
        token = TAGS['bundle'] + hashed('policy-manifest', (directory / 'policy/manifest.json').read_bytes())
        token += hashed('wire-manifest', (directory / 'wire/manifest.json').read_bytes())
        rendered('bundle', token, directory / 'manifest.json')
    for row, (stdin, stdout) in zip(records, calls, strict=True):
        need(row['kernel_seals'] & 15 == 15 and row['wall_limit_seconds'] == 20
             and row['returncode'] == 0, 'unsealed or failed receipt')
        left = row['stdin']['sha256'] if 'stdin' in row else row['input_sha256']
        right = row['stdout']['sha256'] if 'stdout' in row else row['output_sha256']
        need(left == digest(stdin) and right == digest(stdout), 'command bytes')
    return {'sealed_children': len(calls), 'receipt_sha256': pin(directory / 'build.json'),
            'products': {k: pin(directory / k) for k in ORIGINAL[kind]}}


def main(work):
    compiler, cold, options = inputs(work)
    observer, result = Observe(), {}
    for kind, builder in BUILDERS.items():
        other, supplied = work / ('ordinary-' + kind), work / ('selected-' + kind)
        directory = work / ('api-' + kind)
        observer.runs.clear()
        observer.starts.clear()
        with ExitStack() as stack:
            observer.block(stack, builder)
            manifest = builder.build(directory, compiler, cold, **options)
        need(manifest == directory / 'manifest.json', 'changed API')
        for path, row in ORIGINAL[kind].items():
            raw = (directory / path).read_bytes()
            need(raw == (other / path).read_bytes() == (supplied / path).read_bytes()
                 and len(raw) == row['bytes'] and digest(raw) == row['sha256'], 'historical product ' + path)
        need((directory / 'build.json').read_bytes() == (supplied / 'build.json').read_bytes(), 'API discrepancy')
        same_report(read(other / 'build.json'), read(directory / 'build.json'))
        result[kind] = inspect(observer, kind, directory, compiler, options)
    print(json.dumps({'schema': 'hepta.hia.native-worker-build-audit.v1', 'status': 'PASS',
                      'cold_elapsed_ns': read(cold)['wall_elapsed_ns'], 'cold_report_sha256': pin(cold),
                      'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
                      'compiler_sha256': pin(compiler), 'profiles': result, 'compile_or_pack_fallback': False,
                      'hosted_validation_and_publication': True, 'production_activated': False}, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
