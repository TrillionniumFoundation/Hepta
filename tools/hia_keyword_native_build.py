"""Explicit HIA source-builder delivery of the keyword compiler bundle."""
import struct

from tools.build_hia_selfhost_keyword_bundle import (
    FRAME_MAGIC, LAYOUT_VERSION, LIMIT, SOURCE_PATHS, adapter_template, inspect_bundle, inspect_delivery)
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_release_native_pack import ROOT, _images, digest
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/keyword_frame.hepta'
PACKER = 'examples/hia_bootstrap/keyword_packer_cli.hepta'
COMMAND = 'd0e7562e3a020de381f111460a600119fa9073efd9db479ff36197d70bab33bd'
PACK_COMMAND = 'cdcb59a751794d829efaee4ebf054719dae1af0cc31fc605da28c0c006fb4570'
# Original matching-source compiler and HIA packer outputs before selecting this path.
COMPONENTS = {
    'initializer': 'd8429f3de899b75772d6749dc2455171e99ceb7e14210546a42d6b34bc4827c0',
    'semantic': 'f2ee688a8d7685ee00df15247775ab6db265e18530a98e234a6bc114f80e3003',
    'packer': '2531ea490b0ff30cdf09089daa740bcc595df6bae17b4d8c609b6ff12f514b19',
}
OUTPUTS = {
    'flat': (0, 'B1-bundle.image.bin', 'a834f44da472b4c5d27d3ee733395f7254350b7030a94c19def916b250716d2d'),
    'elf-object': (1, 'hia-keyword-compile.o', '444fc365243d28fc43751288c66579de380088d45cf231a15344215a388fdeff'),
    'elf-executable': (2, 'hia-keyword-compile.elf', '5be2ba046505da2768a4d127be0ee089b965324ea4ed4674bb92ac1380215950'),
}


def verify_frame(wire, profile, initializer, semantic):
    prefix, _ = adapter_template()
    if (profile not in OUTPUTS or type(wire) is not bytes or not 32 < len(wire) <= LIMIT
            or any(type(raw) is not bytes or not 0 < len(raw) <= LIMIT for raw in (initializer, semantic))
            or len(prefix) + len(initializer) + len(semantic) > LIMIT
            or struct.unpack_from('<4Q', wire) != (FRAME_MAGIC, len(initializer), len(semantic),
                                                   LAYOUT_VERSION + (OUTPUTS[profile][0] << 32))
            or wire[32:32+len(initializer)] != initializer or wire[32+len(initializer):] != semantic):
        raise ValueError('HIA keyword frame differs from the component inventory')


def verify_standalone(raw, source):
    head = b'hia-asm.v1 hepta.hia.program.v9 '
    if (type(source) is not bytes or not source.startswith(head + b'selfhost_keyword_bundle_packer\n')
            or raw != head + b'selfhost_exec\n' + source.split(b'\n', 1)[1]):
        raise ValueError('keyword packer body or standalone module header differs')


class KeywordBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def _member(self, output, label, source, expected):
        self.phase = label + '-source'
        members = {'cli': source}
        wire, self.envelopes[label] = form(self.selection, output, 'P', members)
        result = self._run(output, label, self.selection['image'], wire, batch=True)
        image = _images(result, members)['cli']
        if digest(image) != expected:
            raise ValueError('unreviewed keyword compiler image: ' + label)
        return image

    def _pack(self, output, profile, framer, packer, images):
        tag, path, identity = OUTPUTS[profile]
        initializer, semantic = images['initializer'][1], images['semantic'][1]
        request = bytes([tag]) + len(initializer).to_bytes(8, 'little') + initializer + semantic
        wire = self._run(output, 'frame-' + profile, framer, request)
        verify_frame(wire, profile, initializer, semantic)
        raw = self._run(output, 'pack-' + profile, packer, wire)
        if digest(raw) != identity:
            raise ValueError('keyword delivery image differs: ' + profile)
        receipt = {'schema': 'hepta.hia.keyword-pack-command.v1', 'input_sha256': digest(wire),
                   'produced_bytes': len(raw), 'produced_sha256': identity, 'command': self.commands[-1]}
        self.files[path] = raw
        return (path, raw), receipt, digest(wire)

    def build(self, output, compiler, cold, sources, record):
        if type(self.kind) is not str or self.kind not in OUTPUTS:
            raise ValueError('unknown explicit keyword delivery profile')
        standalone = (ROOT / PACKER).read_bytes()
        verify_standalone(standalone, sources['packer'])
        checked = {SOURCE_PATHS[k]: raw for k, raw in sources.items()}
        checked[PACKER] = standalone
        if any(self.sources.get(path) != digest(raw) for path, raw in checked.items()):
            raise ValueError('keyword component missing from the selected cold build')
        pins = {compiler: self.compiler, cold: self.cold}
        pins.update({ROOT / path: raw for path, raw in checked.items()})
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            framer = self._member(output, 'framer', self.helpers['release'], COMMAND)
            packer = self._member(output, 'standalone', standalone, PACK_COMMAND)
            inspect_executable(framer)
            inspect_executable(packer)
            images, receipts = {}, {}
            for name, identity in COMPONENTS.items():
                image = self._member(output, name, sources[name], identity)
                path = 'B1-' + name + '.image.bin'
                self.files[path] = image
                images[name] = path, image
                receipts[name] = {'schema': 'hepta.hia.keyword-native-compile.v1',
                                  'input_sha256': digest(sources[name]), 'produced_sha256': identity,
                                  'produced_bytes': len(image), 'command': self.commands[-1]}
            flat, packing, frame_key = self._pack(output, 'flat', framer, packer, images)
            inspection = inspect_bundle(flat[1], images['initializer'][1], images['semantic'][1])
            delivery = executable = None
            if self.kind != 'flat':
                (path, raw), receipt, wire_key = self._pack(output, self.kind, framer, packer, images)
                info = inspect_delivery(self.kind, raw, flat[1])
                delivery = {'output_format': self.kind, 'path': path, 'sha256': digest(raw),
                            'inspection': info, 'native_packing_receipt': receipt, 'frame_sha256': wire_key}
                if self.kind == 'elf-executable':
                    executable = output / path
            proof = {'schema': 'hepta.hia.keyword-native-build.v1', 'output_format': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'standalone_packer_source_sha256': digest(standalone),
                     'packer_body_sha256': digest(standalone.split(b'\n', 1)[1]),
                     'python_compiler_children_started': 0, 'hosted_frame_or_pack_fallback': False,
                     'hosted_verification_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report = record(images, receipts, flat, packing, inspection, frame_key, delivery)
            report['native_build_receipt'] = proof
            self.files['build.json'] = encode(report)
            self.phase = 'publication'
            self.publish(output, executable, pins, proof)
            return output / 'build.json'
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise
