"""Build closed composite kernel groups and their original runtime manifests with HIA."""
import re

from hepta.hia_program_selfhost import _decode
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_release_native_pack import ROOT, digest
from tools.hia_runtime_manifest import RuntimeManifest
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/composite_build.hepta'
COMMAND = 'c1ff3f14767e84fd7ee6e1f6580765d21aefd504cb1cd8824ab3bf99ff2bb89b'
FUNCTIONS = ('admit', 'advanced', 'records', 'render', 'terms')
GROUPS = {
    'functions': (b'F', 'composite-function-', FUNCTIONS, ('helpers', 'types')),
    'constructor': (b'C', 'composite-constructor-', ('owner', 'render'), ('types',)),
    'outer': (b'O', 'composite-outer-', ('owner', 'render'),
              tuple('function_' + name for name in FUNCTIONS) + ('helpers', 'types')),
}


def verify(raw, expected):
    """Check the exact nested manifest grammar without a second renderer."""
    if type(raw) is not bytes or not 0 < len(raw) <= 1024 or _decode(raw) != expected:
        raise ValueError('composite runtime manifest identity differs')
    lines = iter(raw.split(b'\n'))

    def scalar(line, name, comma, spaces):
        match = re.fullmatch(rb'( +)"([a-z0-9_]+)": "([A-Za-z0-9._/-]+)"(,?)', line)
        if not match or len(match[1]) != spaces or match[2] != name.encode() or bool(match[4]) != comma:
            raise ValueError('composite manifest field order or format differs')

    if next(lines, None) != b'{':
        raise ValueError('composite manifest start differs')
    for index, name in enumerate(sorted(expected), 1):
        value = expected[name]
        line = next(lines, b'')
        if type(value) is dict:
            if line != b'  "' + name.encode() + b'": {':
                raise ValueError('composite manifest section differs')
            for i, child in enumerate(sorted(value), 1):
                scalar(next(lines, b''), child, i < len(value), 4)
            if next(lines, None) != b'  },':
                raise ValueError('composite manifest section end differs')
        else:
            scalar(line, name, index < len(expected), 2)
    if list(lines) != [b'}', b'']:
        raise ValueError('composite runtime manifest end differs')


class CompositeBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def check(self):
        super().check()
        if hasattr(self, 'runtime'):
            self.runtime.recheck()

    def _render(self, output, bound, expected):
        self.phase = 'manifest-command'
        command = self._compile(output, 'cli', {'cli': self.helpers['release']})['cli']
        if digest(command) != self.framing_image:
            raise ValueError('unreviewed composite manifest command')
        inspect_executable(command)
        tag, _, _, dependencies = GROUPS[self.kind]
        self.phase = 'dependencies'
        with RuntimeManifest(output, self.selection) as runtime:
            request = tag + b''.join(runtime.digest(name, bound[name]) for name in dependencies)
            wire = self._run(output, 'manifest', command, request)
            verify(wire, expected)
        self.runtime = runtime
        return wire

    def build(self, output, compiler, cold, pins, bound, kernels, record):
        _, prefix, names, dependencies = GROUPS[self.kind]
        if tuple(sorted(kernels)) != names or set(bound) != set(names + dependencies):
            raise ValueError('composite kernel or dependency set differs')
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            components = {}
            for name in kernels:
                role = prefix + name
                self._candidate(output, compiler, cold, pins, role, name + '/')
                manifest = self.manifests[role]
                if (manifest['schema'] != 'hepta.hia.' + role + '-native.v1'
                        or manifest['source_sha256'] != digest(bound[name])
                        or manifest['compiler_sha256'] != digest(self.compiler)
                        or manifest['image_path'] != role + '.image.bin'):
                    raise ValueError('composite component build identity differs')
                components[name] = name + '/manifest.json'
            report = record(components)
            wire = self._render(output, bound, report['manifest'])
            proof = {'schema': 'hepta.hia.composite-native-build.v1', 'kind': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'manifest_sha256': digest(wire), 'dependency_digests': self.runtime.receipt,
                     'python_compiler_children_started': 0, 'hosted_manifest_fallback': False,
                     'hosted_custody_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report.update(source_builder_manifest_sha256=self.options['source_builder_manifest_sha256'],
                          source_builder_image_sha256=digest(self.selection['image']),
                          native_manifest_receipt=proof, python_compile_or_manifest_fallback=False)
            self.files['build.json'] = encode(report)
            self.files['manifest.json'] = wire
            self.phase = 'publication'
            self.publish(output, None, pins, proof)
            return output / 'manifest.json'
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'schema': 'hepta.hia.composite-native-failure.v1', 'status': 'FAILED',
                                     'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_group(key, output, compiler, cold, compiler_bytes, cold_bytes, sources,
                paths, bound, kernels, manifest, pin, record):
    pins = {compiler: compiler_bytes, cold: cold_bytes}
    pins.update({ROOT / path: bound[name] for name, path in paths.items()})
    native = CompositeBuild(key, manifest, pin, compiler_bytes, cold_bytes, sources)
    return native.build(output, compiler, cold, pins, bound, kernels, record)
