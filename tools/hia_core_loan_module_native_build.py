"""Explicit matching-cold HCL1 producers with an observed compiler and HIA JSON."""
import json

from tools.build_hia_controller_install_tools import capture
from tools.hia_candidate_native_build import encode
from tools.hia_controller_tools_native_build import COMPILER, OBSERVER, ObservedBuild
from tools.hia_release_native_pack import LIMIT, ROOT, digest
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/core_loan_module_build.hepta'
COMMAND = 'e2d863b59fe2062ea90924bc957cf6b7f4f0532df932796330d659b89c84e27f'
# Independent object and linker builds from the original post-cold route.
ROLES = {
    'core-loan-module-object': (b'\x91', '99c9d191794ffdccfd1ab07906bc3c7eebdae3df0eff54dd770c6100ae985d38'),
    'core-loan-module-linker': (b'\x92', 'b01a29d5bedcf30bf6fce004c61dd55dfd46c53171b645d7a088ef3c4f8eb895'),
}


class LoanBuild(ObservedBuild):
    build_kind = 'core-loan-module'
    reference_stage = 'before_core_loan_module_compilation'
    seed_schema = 'hepta.hia.core-loan-module-admitted-seed.v1'

    def __init__(self, compiler, cold_report, manifest, pin):
        super().__init__(compiler, cold_report, manifest, pin, capture)
        self.inputs[ROOT / PROGRAM] = capture(ROOT / PROGRAM)
        if digest(self.inputs[ROOT / PROGRAM][0]) != self.sources.get(PROGRAM):
            raise ValueError('Core loan manifest program differs from cold admission')

    def check(self):
        super().check()
        if hasattr(self, 'runtime'):
            self.runtime.recheck()
        if any(capture(p) != value for p, value in self.inputs.items()):
            raise ValueError('Core loan module input changed')

    def build(self, output, name, source_relative, schema, profile):
        if (name not in ROLES or schema != 'hepta.hia.' + name + '-native.v1'
                or source_relative != 'examples/hia_bootstrap/' + name.replace('-', '_') + '.hepta'):
            raise ValueError('unknown Core loan module or manifest')
        tag, expected = ROLES[name]
        path = ROOT / source_relative
        self.inputs[path] = capture(path)
        source = self.inputs[path][0]
        if self.sources.get(source_relative) != digest(source):
            raise ValueError('Core loan module source differs from cold admission')
        self.check()
        output.mkdir(mode=0o700)
        try:
            seed = self.start(output, {path.stem: source})
            receipt, raw = self._observe(name, self.seed, source, LIMIT, expected)
            image = raw[:receipt['core_u32']]
            filename = name + '.image.bin'
            receipt.update(produced_image=str(output / filename), produced_bytes=len(image), produced_sha256=expected)
            command = self._flat(output, 'manifest-command', self.inputs[ROOT / PROGRAM][0], COMMAND)
            inspect_executable(command)
            self.phase = 'runtime-digests'
            with RuntimeManifest(output, self.selection) as runtime:
                request = (tag + runtime.digest('compiler', self.compiler) + runtime.digest('image', image)
                           + runtime.digest('source', source))
            self.runtime = runtime
            wire = self._run(output, 'manifest', command, request)
            manifest = {'schema': schema, 'source_sha256': digest(source), 'image_path': filename,
                        'image_sha256': expected, 'compiler_sha256': COMPILER}
            verify(wire, manifest)
            proof = {'schema': 'hepta.hia.core-loan-module-native-build.v1', 'kind': name,
                     'admitted_seed': seed, 'observer_sha256': OBSERVER, 'commands': self.commands,
                     'source_envelopes': self.envelopes, 'runtime_digests': runtime.receipt,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'manifest_sha256': digest(wire), 'python_compiler_children_started': 0,
                     'hosted_manifest_fallback': False, 'hosted_verification_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report = {'schema': 'hepta.hia.' + name + '-build.v1', 'status': 'NATIVE_CANDIDATE_BUILT',
                      'profile': profile, 'source_manifest': self.sources, 'manifest': manifest,
                      'cold_report_sha256': digest(self.cold), 'native_compile_receipt': receipt,
                      'production_activated': False, 'all_input_equivalence_proved': False,
                      'compiler_limits_changed': False, 'host_codegen_used': False, 'native_build_receipt': proof}
            self.files = {filename: image, 'build.json': encode(report), 'manifest.json': wire}
            self.phase = 'publication'
            self.publish(output, None, {p: value[0] for p, value in self.inputs.items()}, proof)
            return output / 'manifest.json'
        except BaseException as exc:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(exc).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def verify_fixture(folder, role, pin, cold, sources):
    """Require the actual post-cold test fixture to select the approved native route."""
    name = 'core-loan-module-' + role
    receipt = (folder / 'native-pack/receipt.json').read_bytes()
    manifest = (folder / 'manifest.json').read_bytes()
    build = json.loads((folder / 'build.json').read_bytes())
    proof, compilation = build['native_build_receipt'], build['native_compile_receipt']
    expected = ROLES[name][1]
    image = (folder / (name + '.image.bin')).read_bytes()
    source = 'examples/hia_bootstrap/' + name.replace('-', '_') + '.hepta'
    values = {'schema': 'hepta.hia.' + name + '-native.v1', 'source_sha256': sources[source],
              'image_path': name + '.image.bin', 'image_sha256': expected, 'compiler_sha256': COMPILER}
    verify(manifest, values)
    if (encode(proof) != receipt or proof['source_builder_manifest_sha256'] != pin
            or proof['kind'] != name or proof['manifest_sha256'] != digest(manifest)
            or proof['hosted_manifest_fallback'] is not False or proof['python_compiler_children_started'] != 0
            or (folder / 'native-pack/manifest/stdout.bin').read_bytes() != manifest
            or compilation['runner_sha256'] != OBSERVER or compilation['artifact_sha256'] != COMPILER
            or compilation['produced_sha256'] != expected or digest(image) != expected
            or build['source_manifest'] != sources or build['cold_report_sha256'] != digest(cold)
            or build['manifest'] != values or build['production_activated'] is not False):
        raise ValueError('Core loan fixture did not preserve its native build identity')
    return digest(manifest)
