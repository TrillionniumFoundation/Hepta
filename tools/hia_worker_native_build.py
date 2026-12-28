"""Build matching-source Worker and Agent images with the sealed HIA source builder."""
from pathlib import Path

from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_release_native_pack import ROOT, digest
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/worker_build.hepta'
COMMAND = 'dc52a42c8df486d038fad11fdc04d601ba132ab91affb336ab77d56513966ce8'
# Original matching-source outputs, independently measured before selecting HIA.
IMAGES = {
    'worker_report': '5bb1aec5392376873df962ce1dcbfa68108e6a530392e04cef7935e787b59143',
    'json_wire': '5398e4650793378075bc0eb2297669fa606a6f886e5c604fe71810abc11d5bab',
    'execution_budget': 'aed38392f7ace064342884dcd9b9c4fe21a5267ccaf8108d96e9296a9a949826',
    'slot_ledger': 'c91d34c14ee556599cc777d66bd15f1b70e0279fc36e32ab0e9ad13bd5938b98',
    'slot_result': 'ee22d73ea35a7d116f1999e00b294e799a8d4b5675f679b50b1b086391abc380',
    'retirement_state': '4f1bb39cbb9b63460b2a3b3d954297e7ad0938825b14727428b72a65c784bc94',
    'agent_data_json': '3da1f9607215ea958e6214c1129c31d6e46bd67d6f2e38c9add27bf98b833d1b',
    'agent_identity': '1bd36398eb798e05a10e5314750959cfcc7391bc8229b6fe8137b10db6d27860',
    'agent_binary64': '6b0c8dfa8818c8abc709580144c343cf8cb89cdf364c1167d04b9c9650390651',
    'agent_binary64_format': '3525b9b66f060e59b8758a6b8584ff76ed72d64a8ecf6402a8218bae0873b36c',
    'owned_lease_transition': 'c12688ad8f2401640d91d9847b4478722cf7db60e4be77e2e600379c50778671',
}
# Preserve the original ten role tags and report-bundle tag when adding owners.
TAGS = {
    'worker_report': b'\x81', 'json_wire': b'\x82', 'execution_budget': b'\x83',
    'slot_ledger': b'\x84', 'slot_result': b'\x85', 'retirement_state': b'\x86',
    'agent_data_json': b'\x87', 'agent_identity': b'\x88', 'agent_binary64': b'\x89',
    'agent_binary64_format': b'\x8a', 'bundle': b'\x8b', 'owned_lease_transition': b'\x8c',
}
SOURCES = {name: 'examples/hia_bootstrap/' + name + '.hepta' for name in IMAGES}
SOURCES['slot_result'] = 'examples/hia_bootstrap/slot_status_result.hepta'


class WorkerBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def check(self):
        super().check()
        if hasattr(self, 'runtime'):
            self.runtime.recheck()

    def _unit(self, output, name, prefix, command, source, key, runtime):
        from tools.hia_source_envelope import form
        from tools.hia_release_native_pack import _images
        label = 'compile-' + name
        self.phase = label + '-source'
        inputs = {'cli': source}
        package, self.envelopes[label] = form(self.selection, output, 'P', inputs)
        result = self._run(output, label, self.selection['image'], package, batch=True)
        image = _images(result, inputs)['cli']
        if digest(image) != IMAGES[name]:
            raise ValueError('unexpected native Worker image ' + name)
        receipt = {'schema': 'hepta.hia.worker-source.v1', 'input_sha256': digest(source),
                   'produced_sha256': digest(image), 'produced_bytes': len(image), 'command': self.commands[-1]}
        self.phase = name + '-digests'
        data = TAGS[name] + key + runtime.digest(name + '-image', image) + runtime.digest(name + '-source', source)
        wire = self._run(output, 'manifest-' + name, command, data)
        protocol = name.replace('_', '-')
        expected = {'schema': 'hepta.hia.' + protocol + '-native.v1', 'image_path': protocol + '.image.bin',
                    'image_sha256': IMAGES[name], 'source_sha256': digest(source), 'compiler_sha256': digest(self.compiler)}
        verify(wire, expected)
        if prefix:
            (output / prefix).mkdir(mode=0o700)
        self.files[prefix + expected['image_path']] = image
        self.files[prefix + 'manifest.json'] = wire
        return expected, receipt

    def _report(self, output, inputs, command, key, runtime, record):
        bundle = {'schema': 'hepta.hia.worker-report-bundle.v1'}
        children = {}
        for label, name in (('policy', 'worker_report'), ('wire', 'json_wire')):
            manifest, receipt = self._unit(output, name, label + '/', command, inputs[SOURCES[name]], key, runtime)
            children[label] = {'manifest': manifest, 'native_compile_receipt': receipt}
            path = label + '/manifest.json'
            bundle[label + '_manifest'] = path
            bundle[label + '_manifest_sha256'] = digest(self.files[path])
        self.phase = 'bundle-digests'
        request = TAGS['bundle'] + runtime.digest('policy-manifest', self.files['policy/manifest.json'])
        request += runtime.digest('wire-manifest', self.files['wire/manifest.json'])
        wire = self._run(output, 'bundle', command, request)
        verify(wire, bundle)
        return wire, record(bundle, children)

    def build(self, output, pins, inputs, record):
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            self.phase = 'manifest-command'
            command = self._compile(output, 'cli', {'cli': self.helpers['release']})['cli']
            if digest(command) != COMMAND:
                raise ValueError('unexpected native Worker manifest command')
            inspect_executable(command)
            self.phase = 'compiler-digest'
            with RuntimeManifest(output, self.selection) as runtime:
                key = runtime.digest('compiler', self.compiler)
                if self.kind == 'worker_report':
                    wire, report = self._report(output, inputs, command, key, runtime, record)
                else:
                    source = inputs[SOURCES[self.kind]]
                    expected, receipt = self._unit(output, self.kind, '', command, source, key, runtime)
                    wire = self.files.pop('manifest.json')
                    report = record(expected, receipt)
            self.runtime = runtime
            proof = {'schema': 'hepta.hia.worker-native-build.v1', 'kind': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'manifest_sha256': digest(wire), 'runtime_digests': runtime.receipt,
                     'python_compiler_children_started': 0, 'hosted_manifest_fallback': False,
                     'hosted_verification_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report['native_build_receipt'] = proof
            self.files['build.json'] = encode(report)
            self.files['manifest.json'] = wire
            self.phase = 'publication'
            self.publish(output, None, pins, proof)
            return output / 'manifest.json'
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_worker(kind, output, compiler, cold, compiler_raw, cold_raw, sources, inputs, record, manifest, pin):
    roles = ('worker_report', 'json_wire') if kind == 'worker_report' else (kind,)
    if (kind not in IMAGES or set(inputs) != {SOURCES[name] for name in roles}
            or any(digest(raw) != sources.get(path) for path, raw in inputs.items())):
        raise ValueError('unexpected Worker source inventory')
    pins = {compiler: compiler_raw, cold: cold_raw, **{ROOT / name: raw for name, raw in inputs.items()}}
    return WorkerBuild(kind, manifest, pin, compiler_raw, cold_raw, sources).build(Path(output), pins, inputs, record)
