"""Compile and issue the machine control images with the selected HIA v3 builder."""
import re

from hepta.hia_program_selfhost import _decode
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_release_native_pack import ROOT, _images, digest
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/machine_build.hepta'
COMMAND = '76a440eda13e583ff782cb309fee64a43d1cd080c5a41a78830d2d6bbf3afbf8'
# Checked independently from the original flat compiler before selecting HIA.
IMAGES = {
    'machine_state': 'e0b2327285333f805962daa210c638d046664118053cdb99af61a887f84236a3',
    'machine_instructions': '24cfb790387a7fb18cc7136749b3ec03588f5d2199561aa10f04a1f8b05d5e6f',
    'machine_object_pool': '7c1bd90f6a19b0a9f3538c7f0ca737cf4d374d31f8f54fe8c22974912ce998d9',
    'machine_object_000': '165f619235930dc9eb7a9fa4476bdacd50d32901fa077a4c8e093e6fe9f2e79d',
    'machine_object_001': '357fb03a862bba592dee143bd40bc1b766eab72db8ba25bb9ad21379dfc57085',
    'machine_object_002': '5d9610386f689be075518bfe9adea84f185bc5d0a02ab532c7daba01de256bb6',
    'machine_object_003': 'e20b84d9ee2969f7594df9b041a88d2b43bc317df96d899699e8d6a55278537e',
    'machine_object_004': 'f80e7078af095344c0c22dd94fba3c2cf3e47066b7baf435fbc99d09633fc9f8',
    'machine_object_005': 'ecae1c612c5ae18c84c09058bcbddcab02f4ec4050f5ab6ab18b7b88858f7ae3',
    'machine_object_006': '70f3c99fcbde8c391e4c95a5aa4dc2aeec6942f1a256d8db394f3925dc05ad92',
    'machine_object_007': '279d6e48001ca2cb05268f4bea1d5aa40675272ae54ce5850ff2cf239a4b69c9',
    'machine_object_008': '3d66b522feaf316ed960dcbe5fbed4712a8759246ffa9dc25b89d17616b9fde4',
    'machine_object_009': '7d20bb2b484f6195d9f4c36b6301fac6c3d466fdf3df04844aa96827774485a7',
    'machine_object_010': 'a540995a89847d48985dfe20a64c173519a7c4d7ed16e9b45076827ad134ab30',
    'machine_object_011': '1f0efc677c4e471788b26582325234571c4daccd8b38217c5635467b36b57be3',
    'execution_observation_pool': '0fa90180fe730ba645d87c98e593bea3db96c36dbf0d2bf59395c56365022518',
    'execution_observation_000': 'cb85379a8102a8c819ec3581872cbc1741a9201b5698dfd4b61748923654f190',
    'execution_observation_001': '6a1b68245d82fb1440cc5d2bfcc362f072b344f46316f7860aa4826a7bfedb1c',
    'execution_observation_002': '5d9596f1a0a25bfd90412f4d40359dc70c8bf77d8ed4d8678c7ea7f73bbb5c80',
    'execution_observation_003': '94292fa4518b5bf34752bdf14e37cee9111f1996822c5deef80f4b5fdd9483b6',
    'execution_observation_004': '99f7bafa4fee90fbe45d4af4dd392e8ecfedba2174aa95509e27b7f7b944d16e',
    'execution_observation_005': '6a0c633c52a5ce5ae28c0d2ad270bcec273092330c5f5cefddada980acd9aeba',
    'execution_observation_006': '014a1bacfa19f9e98bcd4005a81a3da24db0db4a9cae1263893383b49669f426',
}
OWNERS = {
    'machine_state': ('machine_state',),
    'machine_instructions': ('machine_instructions',),
    'machine_object': ('machine_object_pool', *(f'machine_object_{n:03d}' for n in range(12))),
    'execution_observation': ('execution_observation_pool', *(f'execution_observation_{n:03d}' for n in range(7))),
}
TAGS = {}
for owner, members in OWNERS.items():
    for name in members:
        TAGS[name] = bytes([len(TAGS) + 1])
    if len(members) > 1:
        TAGS[owner] = bytes([len(TAGS) + 1])


def verify_bundle(raw, expected):
    # These two bundles have longer nested tables than the leaf manifest grammar.
    if type(raw) is not bytes or not 0 < len(raw) <= 2048 or _decode(raw) != expected:
        raise ValueError('machine bundle manifest identity differs')
    lines = raw.split(b'\n')
    names = sorted(expected['unit_manifests'])
    if (len(lines) != len(names) + 8 or lines[0] != b'{' or lines[4] != b'  "unit_manifests": {'
            or lines[-3:] != [b'  }', b'}', b'']):
        raise ValueError('machine bundle framing differs')
    for line, key in zip(lines[1:4], ('abi_sha256', 'compiler_sha256', 'schema'), strict=True):
        match = re.fullmatch(rb'  "([a-z0-9_]+)": "([a-z0-9.-]+)",', line)
        if not match or match[1] != key.encode('ascii'):
            raise ValueError('machine bundle field differs')
    for i, name in enumerate(names):
        match = re.fullmatch(rb'    "([a-z0-9_]+)": "([a-z0-9_]+/manifest\.json)"(,?)', lines[5+i])
        if not match or match[1] != name.encode() or bool(match[3]) != (i + 1 < len(names)):
            raise ValueError('machine unit row differs')


class MachineBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def check(self):
        super().check()
        if hasattr(self, 'runtime'):
            self.runtime.recheck()

    def _unit(self, output, name, command, source, compiler_hash, runtime, bundle):
        label = 'compile-' + name
        self.phase = label + '-source'
        inputs = {'cli': source}
        package, self.envelopes[label] = form(self.selection, output, 'P', inputs)
        result = self._run(output, label, self.selection['image'], package, batch=True)
        image = _images(result, inputs)['cli']
        if digest(image) != IMAGES[name]:
            raise ValueError('unreviewed machine unit image: ' + name)
        receipt = {'schema': 'hepta.hia.machine-native-compile.v1', 'input_sha256': digest(source),
                   'produced_sha256': digest(image), 'produced_bytes': len(image), 'command': self.commands[-1]}
        self.phase = name + '-digests'
        image_hash = runtime.digest(name + '-image', image)
        source_hash = runtime.digest(name + '-source', source)
        wire = self._run(output, 'manifest-' + name, command, TAGS[name] + compiler_hash + image_hash + source_hash)
        protocol = self.kind.replace('_', '-')
        schema = protocol + ('-unit' if bundle else '')
        filename = (name if bundle else protocol) + '.image.bin'
        expected = {'schema': 'hepta.hia.' + schema + '-native.v1', 'image_path': filename,
                    'image_sha256': digest(image), 'source_sha256': digest(source),
                    'compiler_sha256': digest(self.compiler)}
        verify(wire, expected)
        prefix = name + '/' if bundle else ''
        if bundle:
            (output / name).mkdir(mode=0o700)
        self.files[prefix + filename] = image
        self.files[prefix + 'manifest.json'] = wire
        return expected, receipt

    def build(self, output, pins, inputs, names, abi, record):
        bundle = abi is not None
        if tuple(names) != OWNERS[self.kind] or bundle != (len(names) > 1):
            raise ValueError('unreviewed machine owner inventory')
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            self.phase = 'manifest-command'
            command = self._compile(output, 'cli', {'cli': self.helpers['release']})['cli']
            if digest(command) != self.framing_image:
                raise ValueError('unreviewed machine manifest command')
            inspect_executable(command)
            self.phase = 'compiler-digest'
            receipts = []
            with RuntimeManifest(output, self.selection) as runtime:
                compiler_hash = runtime.digest('compiler', self.compiler)
                for name in names:
                    relative = 'examples/hia_bootstrap/' + name + '.hepta'
                    expected, receipt = self._unit(output, name, command, inputs[relative], compiler_hash, runtime, bundle)
                    receipts.append({'name': name, 'source': relative, 'manifest': expected,
                                     'native_compile_receipt': receipt})
                if bundle:
                    self.phase = 'abi-digest'
                    abi_hash = runtime.digest('abi', inputs[abi])
                    wire = self._run(output, 'bundle', command, TAGS[self.kind] + abi_hash + compiler_hash)
                    expected = {'schema': 'hepta.hia.' + self.kind.replace('_', '-') + '-native.v1',
                                'abi_sha256': digest(inputs[abi]), 'compiler_sha256': digest(self.compiler),
                                'unit_manifests': {name: name + '/manifest.json' for name in names}}
                    verify_bundle(wire, expected)
                    report = record(expected, receipts)
                else:
                    wire = self.files.pop('manifest.json')
                    report = record(expected, receipt)
            self.runtime = runtime
            proof = {'schema': 'hepta.hia.machine-native-build.v1', 'kind': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'manifest_sha256': digest(wire), 'runtime_digests': runtime.receipt,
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
                stream.write(encode({'schema': 'hepta.hia.machine-native-failure.v1', 'status': 'FAILED',
                                     'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_machine(kind, output, compiler, cold, compiler_raw, cold_raw, sources, inputs, names, abi,
                  record, manifest, pin):
    pins = {compiler: compiler_raw, cold: cold_raw}
    pins.update({ROOT / path: raw for path, raw in inputs.items()})
    native = MachineBuild(kind, manifest, pin, compiler_raw, cold_raw, sources)
    return native.build(output, pins, inputs, names, abi, record)
