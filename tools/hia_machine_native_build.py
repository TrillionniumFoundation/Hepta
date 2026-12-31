"""Compile and issue the machine control and Core backend images with the selected HIA v3 builder."""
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


BACKEND_PROGRAM = 'examples/hia_bootstrap/backend_build.hepta'
BACKEND_COMMAND = 'aeacd9ae9a34b3ce8a5d151ae7b2d4e0f721459ee5cf014d5b784c18c2af421d'
BACKEND_IMAGES = {
    'core_lowering_pool': 'cf4468192e62e8899ef2343e7a51c3b48d77c0092bbe485ed0244f200dbad4fe',
    'core_lowering_000': 'be53fb9fe510106bda5b827fe760c5a8e29debbeb6ceb84b76f2d5e0432b9d10',
    'core_lowering_001': 'bfe61eb2c13eaf4de4e0c5ea6aa605008c3203e3f7c650e59297147ec390a962',
    'core_lowering_002': 'b9f2f0f13bfa2ec801b57b6a357c6f471f987d8fc31ec5740d2690072fa4b0f2',
    'core_lowering_003': 'e9c27ac617e82d81760d89cf61ea386ea5b1eb6ea4c7b9108d85b5025bac2f87',
    'core_lowering_004': '52f9cbb9542d01359446e4723bf4ce975ed9d5321ead448a5dd3fdf0d1fab65d',
    'core_lowering_005': 'e6758c97fd533b4bef046777db4b8882a20583f6ded05bd74527c89b5a32f585',
    'core_lowering_006': '640889d90127b2267955a1f4dd11b2f5325b536baffeec0e272eb7cb6c28c877',
    'core_lowering_007': '96d9212e30825b2ba258245c5a3fb1ec67a75d4c209f91ea273e7ba7eb788dba',
    'core_lowering_008': '9a0f8aebfcca8881e58b309ef3539beb448c9dc07461a8d4e6186fba710a6144',
    'core_lowering_009': '69e43125693a33724f5c6813bcb9a21327feb979baaafdd0b5dd51b1afac975e',
    'core_lowering_010': '6a7e6cb6f579095e23d944be660b8789b8bbb6269e72f30ab31c4ed6e608564e',
    'core_lowering_011': '6615c03c5275a4efd52d251ef5e7fc62666a0ec9229e3ece1edbea60e8c86d46',
    'core_lowering_012': '11463802b0c9f15380ec291d3d10ae8c71b0ac31914f27825a3409d22227a6f0',
    'core_lowering_013': 'f9ebd914c78db891d544d235423c7182b33488defbf2c760c6b312860a910dc0',
    'core_lowering_014': '1b2bffd02655beb2402ab39b4b2be52aeb6ecfd2687892fb1541cce4d320b3d4',
    'core_lowering_015': 'e5be2ab8bfbf49fb01a876204e0d0c5467a69514c7b1e6408d0bf6dbc66c2ed7',
    'core_lowering_016': '86042d34cbe4dcbba1638f80941504936eaa3ca2a77c287a002581cc22eccc06',
    'core_lowering_017': '7b0576d2ff4143cd87cbe6068117701521b0a6958b592852b27a1be92a053382',
    'core_lowering_018': 'd4cfacf2252bba6164127b68a7d96d5cf7d70d6bc5491649004be87fc11652f9',
    'core_lowering_019': '2682834a122f7ea4b6f24eb2c2cb550d5137bc9759d208e8771bf9eba2e0cff7',
    'core_lowering_020': '1a59c90432f64090827cad3164b1726b89cc3acafef0076ff6441b64f07e1159',
    'core_lowering_021': '10350ba06f6fdcbbd2b319822b5d2649b2af8e975cc838f98ad6cc84b66fdf5e',
    'core_lowering_022': 'fd5586e84ef3a29f660390e2f5ae425a7c143429719117607376dcbfdf91a655',
    'core_lowering_023': 'bc3d98829a168d2c02cc9565d0b47e9a38fb469b0880c6a4d639aa01aac3c8aa',
    'core_lowering_024': '1e8088605add93a2a91dd3162a338f86e23cf0edadfa0119cff06eab098e9d7e',
    'core_lowering_025': '773d698847bb25e8561f2e42a21e109852b1f53ecc4f14e6f5b87304f646fc61',
    'core_lowering_026': '3cc36d23e26d4f757e3b283d558b62baf1f409c9003418b7f7b88d24e7191a1d',
    'core_lowering_027': 'f3cf869ba1deda3a41f52c5f6de7b298562732c34fa5fa159675ad91fcaf7fbb',
    'core_lowering_028': '81ef2c62a90b918f6fdc7d2cba5aa01aecab9eac157c440daf36e33d84fc84ad',
    'core_lowering_029': '1510664fcd563a0fb36ecc91de49f50806d38f6cdddba2414a0e0ec9e7feba0a',
    'core_lowering_030': 'de3ffbed92f4b56a514c89443523991cf9984bb007b30d3bcf9dabab9d8f7248',
    'core_lowering_031': '913ff00707dff825fb1de51ea2225bf6b7969cf036f710a4d91676f9921c09ce',
    'core_emitter_pool': '083b05d52d6b9cd956e0b669605e8f8de183ec368057a4d8332405b4a305fb46',
    'core_emitter_000': '2a79f61c265d093e9ec4b4200de963d645dab7f6077c9f444fa89c7461fe8793',
    'core_emitter_001': '61a785f937d45f3949a5a7a5d7fd6a4979dd65a29425b979545c1dfeb9ebfadf',
    'core_emitter_002': 'd543bd9f1b5b26819be96aacc627c15fce02a99ecca8bc496176bfef4b21442c',
    'core_emitter_003': '6806e04d8959b9499784611a8d494d40ead882b6d589b6e54904375f699dfd6a',
    'core_emitter_004': 'bf0c4eed680c446227fcf89c0818ec16656c3cc7eb86f9225f33dce4d4f01f9e',
    'core_emitter_005': 'aa95adcdb0c0a6c052e906df6e67b67dee4253c0f98b1f4b685cfccd13eca3bf',
    'core_emitter_006': 'be82822198a2f7ac4570abfb2bc7a55943083ee3b40b5b7dfe4717674ceb551c',
    'core_emitter_007': '97427e5a54b24839903f7af84fb63f2fd9be8d52c7949ee6bdef5381219f8801',
    'core_emitter_008': 'f4cf802fb0dd4e280920750b4f88c4e3172ab0761879c27242cfefc2e149f1bb',
    'byte_wrapper_pool': 'aa843e0ef32e9ff6d59ad573912264a5828b91119c16154051eb99b14c75a1a7',
    'byte_wrapper_000': 'ce26175ed004098a49b39be6196523889042904b8ba6c7aff163e942f181f691',
    'byte_wrapper_001': '1e762f9eff30c28bb9f36dbcef813bd67de18322fd46a87e06ad048ea3337bad',
    'byte_wrapper_002': '4c2aa5491b88b64412439ca62db5dba70c3b120c73f511e65dffa10eed4cc576',
    'byte_wrapper_003': '038aa4dad048af8fbf3633643dec395853e80a17434b54946cab320e786e1399',
    'byte_wrapper_004': '180476869a7ef998ebd199c82d715b6c9d523c1d09fd23b4d9c00ab806a02563',
    'byte_wrapper_005': 'a9292341c09c0319f03b9dd0eb92dde00496e54f2641e367a8ee6d08c1884051',
    'byte_wrapper_006': '120b3503f4f46e8902c51ea66846758418c99ef296db4d0c540d7b88aa9e519e',
    'byte_wrapper_007': '5753f3f281f9e16158493fe9885ceaa9430cad872ae2b129a018fb3f8e5053d7',
}
BACKEND_OWNERS = {
    'core_lowering': ('core_lowering_pool', *(f'core_lowering_{n:03d}' for n in range(32))),
    'core_emitter': ('core_emitter_pool', *(f'core_emitter_{n:03d}' for n in range(9))),
    'byte_wrapper': ('byte_wrapper_pool', *(f'byte_wrapper_{n:03d}' for n in range(8))),
}
BACKEND_TAGS = {}
for owner, members in BACKEND_OWNERS.items():
    for name in (*members, owner):
        BACKEND_TAGS[name] = bytes([len(BACKEND_TAGS) + 65])


def verify_bundle(raw, expected):
    # The 33-member lowering table has its own length cap. All original caps remain unchanged.
    limit = 3072 if expected.get('schema') == 'hepta.hia.core-lowering-native.v1' else 2048
    if type(raw) is not bytes or not 0 < len(raw) <= limit or _decode(raw) != expected:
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
    images, owners, tags = IMAGES, OWNERS, TAGS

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
        if digest(image) != self.images[name]:
            raise ValueError('unreviewed machine unit image: ' + name)
        receipt = {'schema': 'hepta.hia.machine-native-compile.v1', 'input_sha256': digest(source),
                   'produced_sha256': digest(image), 'produced_bytes': len(image), 'command': self.commands[-1]}
        self.phase = name + '-digests'
        image_hash = runtime.digest(name + '-image', image)
        source_hash = runtime.digest(name + '-source', source)
        wire = self._run(output, 'manifest-' + name, command, self.tags[name] + compiler_hash + image_hash + source_hash)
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
        if tuple(names) != self.owners[self.kind] or bundle != (len(names) > 1):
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
                    wire = self._run(output, 'bundle', command, self.tags[self.kind] + abi_hash + compiler_hash)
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


class BackendBuild(MachineBuild):
    framing_source = BACKEND_PROGRAM
    framing_image = BACKEND_COMMAND
    images, owners, tags = BACKEND_IMAGES, BACKEND_OWNERS, BACKEND_TAGS


def build_machine(kind, output, compiler, cold, compiler_raw, cold_raw, sources, inputs, names, abi,
                  record, manifest, pin):
    pins = {compiler: compiler_raw, cold: cold_raw}
    pins.update({ROOT / path: raw for path, raw in inputs.items()})
    builder = BackendBuild if kind in BACKEND_OWNERS else MachineBuild
    native = builder(kind, manifest, pin, compiler_raw, cold_raw, sources)
    return native.build(output, pins, inputs, names, abi, record)
