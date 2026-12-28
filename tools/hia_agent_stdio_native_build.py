"""Opt-in sealed source compilation, framing and ELF packing for the Agent stdio CLI."""
import struct

from tools.generate_hia_agent_stdio import LIMIT, MAGIC
from tools.hia_candidate_native_build import encode
from tools.hia_release_native_pack import ROOT, digest
from tools.hia_source_build_bootstrap import FRAME
from tools.hia_workspace_native_build import BoundedTransport
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/agent_stdio_build.hepta'
COMMAND = 'dd418aab360b88614d29c01817dc23c70dcbff467bf1816882800d05f940a671'
PACK = '7c5d38d0292a5d0cd40e00512b7043379a5f6f756d257f9c2a8e261aa9a99288'
PROFILE = '85205f8516ce31882fe54831f2d44ec55fea6aec8ea9d2eb7af3de2a0f83b147'
PROFILES = {
    'flat': (0, 'c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0'),
    'elf': (1, '856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec'),
    'exec': (2, '66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2'),
}
SOURCES = {
    'agent-dispatch': ('agent_stdio_dispatch', 'b23400c247f65dac1b29251dae4c929ae8268f9f039dec4fcbd917b24e8fef7e'),
    'assembly-v2-frontend': ('assembly_v2_frontend', '0c6b3d173378745a9f568e69a4020f76e048b5e7c0efeea30fec32eadaaf1ffe'),
    'agent-packer': ('agent_stdio_packer', 'e8fc18e465c37bfdca04b333983baa903ec7202f4cd4e5e8516db509fd64cde4'),
}


def check_frame(raw, profile, parts):
    sizes = tuple(map(len, parts))
    if (type(raw) is not bytes or len(sizes) != 4 or min(sizes) == 0
            or len(raw) > LIMIT or len(raw) != 48 + sum(sizes)
            or struct.unpack_from('<6Q', raw) != (MAGIC, *sizes, PROFILES[profile][0])):
        raise ValueError('unexpected Agent pack frame')
    at = 48
    for image in parts:
        if not raw.startswith(image, at):
            raise ValueError('changed Agent pack input')
        at += len(image)


class AgentStdioBuild(BoundedTransport):
    framing_source = PROGRAM
    framing_image = COMMAND

    def build(self, output, compiler, cold, pins, record):
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            mode, expected = PROFILES[self.kind]
            self.phase = 'helpers-source'
            helpers = self._compile(output, 'helpers', self.helpers)
            self.length, command = helpers['frame'], helpers['release']
            if digest(self.length) != FRAME or digest(command) != COMMAND:
                raise ValueError('unreviewed Agent framing command')
            frontend = self._candidate(output, compiler, cold, pins, 'core-frontend', 'frontend/')
            images, receipts = [], []
            for label, (name, identity) in SOURCES.items():
                source = pins[ROOT / 'examples/hia_bootstrap' / (name + '.hepta')]
                image = self._flat(output, label, source, identity)
                self.files[label + '.image.bin'] = image
                images.append(image)
                receipts.append({'schema': 'hepta.hia.agent-stdio-source.v1', 'input_sha256': digest(source),
                                 'produced_sha256': identity, 'produced_bytes': len(image),
                                 'command': self.commands[-1]})
            packer_source = pins[ROOT / 'examples/hia_bootstrap/agent_stdio_packer.hepta']
            cli = self._run(output, 'profile', command, b'P' + packer_source)
            if (digest(cli) != PROFILE or cli != b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
                    + packer_source.split(b'\n', 1)[1]):
                raise ValueError('changed Agent packer profile')
            packer = self._flat(output, 'pack-command', cli, PACK)
            inspect_executable(packer)
            dispatch, assembly, flat = images
            parts = (dispatch, frontend, assembly, self.compiler)
            records = [self._record(output, 'record-' + str(i), image) for i, image in enumerate(parts)]
            frame = self._run(output, 'frame', command, b'F' + bytes([mode]) + b''.join(records))
            check_frame(frame, self.kind, parts)
            raw = self._run(output, 'pack', packer, frame)
            if len(raw) > LIMIT or digest(raw) != expected:
                raise ValueError('changed Agent executable')
            inspection = inspect_executable(raw)
            result = {'schema': 'hepta.hia.agent-stdio-pack.v1', 'command': self.commands[-1],
                      'input_sha256': digest(frame), 'produced_sha256': expected, 'produced_bytes': len(raw)}
            report = record(inspection, dispatch, frontend, assembly, flat, frame, *receipts, result)
            proof = {'schema': 'hepta.hia.agent-stdio-native-build.v1', 'output_profile': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'frontend_receipt_sha256': digest(self.files['frontend/build.json']),
                     'frame_sha256': digest(frame), 'executable_sha256': expected,
                     'python_compiler_children_started': 0, 'hosted_verification_and_publication': True,
                     'hosted_pack_or_manifest_fallback': False}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report['native_build_receipt'] = proof
            self.files['build.json'] = encode(report)
            self.files['hia-native'] = raw
            self.phase = 'publication'
            target = output / 'hia-native'
            self.publish(output, target, pins, proof)
            return target
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_agent(kind, output, compiler, cold, pins, sources, manifest, pin, record):
    if (kind not in PROFILES or any(sources.get(str(path.relative_to(ROOT))) != digest(value)
                                    for path, value in pins.items() if path != compiler and path != cold)):
        raise ValueError('unexpected native Agent selection')
    return AgentStdioBuild(kind, manifest, pin, pins[compiler], pins[cold], sources).build(
        output, compiler, cold, pins, record)
