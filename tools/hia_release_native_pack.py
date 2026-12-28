"""Sealed HIA source compilation, framing and packing for release tools."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_cli_native import _recheck_native_selection
from tools.hia_source_build_bootstrap import FRAME, HELPER
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
FRAMING = 'experiments/hia_agent_rebuild/release_rebuild.hepta'
RELEASE = 'bc237e64a45a34be8eb7e44443f23fd5ca53cadf037ed8cc8d16c3a28a9af00e'
PACKERS = {
    'install': (b'I', b'R', '81f0123dfbbdc994189919dc4227dea396e9877bbe88863b2ac53f6331e416ff',
                '7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9'),
    'selection': (b'S', b'T', 'aaa5683906184fc7756ecee7759718ccb6497677017dd8d75bec0e021a96ebc8',
                  '109cd418eec4b992e010af885e1d81cf99db29b0c22087ee2434cc2696a60556'),
}
ROLES = (('frame', 'release'), ('cli',), ('policy', 'sha256', 'selection', 'packer'))
LIMIT = 1 << 20


def digest(raw):
    return sha256(raw).hexdigest()


def _batch(inputs):
    if tuple(inputs) not in ROLES:
        raise ValueError('unexpected native release source roles')
    wire = bytearray(struct.pack('<8s2Q', b'HIAREL01', len(inputs), 0))
    for name, raw in inputs.items():
        if type(raw) is not bytes or not 0 < len(raw) <= LIMIT:
            raise ValueError('release assembly member exceeds compiler bound')
        label = (name + '.hepta').encode()
        wire += struct.pack('<3Q', len(label), 0o400, len(raw)) + label + raw
    return bytes(wire)


def _images(raw, inputs):
    if (tuple(inputs) not in ROLES or type(raw) is not bytes or len(raw) > 64 << 20
            or raw[:24] != struct.pack('<8s2Q', b'HIAREL01', 2 * len(inputs), 0)):
        raise ValueError('native release source batch envelope differs')
    at = 24
    images = {}
    for name, source in inputs.items():
        for suffix in ('.hepta', '.hepta.bin'):
            label = (name + suffix).encode()
            if len(raw) - at < 24:
                raise ValueError('truncated native release row')
            n, mode, size = struct.unpack_from('<3Q', raw, at)
            at += 24
            if (n != len(label) or mode != 0o400 or not 0 < size <= LIMIT
                    or size > len(raw) - at - n or raw[at:at+n] != label):
                raise ValueError('native release member differs')
            at += n
            value = raw[at:at+size]
            at += size
            if suffix == '.hepta':
                if source != value:
                    raise ValueError('native release assembly echo differs')
            else:
                images[name] = value
    if at != len(raw):
        raise ValueError('trailing native release members')
    return images


class ReleasePack:
    framing_source = FRAMING
    framing_image = RELEASE
    packer_profiles = PACKERS
    payload_counts = {'install': 2, 'selection': 3}

    def __init__(self, kind, selection, admitted):
        self.kind = kind
        self.selection = selection
        self.commands = []
        self.envelopes = {}
        self.helpers = {'frame': (ROOT / HELPER).read_bytes(), 'release': (ROOT / self.framing_source).read_bytes()}
        for key, name in (('frame', HELPER), ('release', self.framing_source)):
            if admitted.get(name) != digest(self.helpers[key]):
                raise ValueError('release helper missing from matching cold contract')
        self.check()

    def check(self):
        _recheck_native_selection(self.selection)
        if ((ROOT / HELPER).read_bytes() != self.helpers['frame']
                or (ROOT / self.framing_source).read_bytes() != self.helpers['release']):
            raise ValueError('release helper source changed')

    def _run(self, output, label, binary, data, *, batch=False):
        limit = 64 << 20 if batch else LIMIT
        if not 0 < len(data) <= limit:
            raise ValueError('native release command input extent differs')
        directory = output / 'native-pack' / label
        directory.mkdir(parents=True, mode=0o700)
        fd, seals = _sealed_executable(binary)
        try:
            argv = ['/proc/self/fd/' + str(fd)] + (['build'] if batch else [])
            p = subprocess.run(argv, input=data, cwd=directory, timeout=20,
                               capture_output=True, env={'PATH': ''}, pass_fds=(fd,))
        except subprocess.TimeoutExpired as error:
            (directory / 'stdout.bin').write_bytes(error.stdout or b'')
            (directory / 'stderr.bin').write_bytes(error.stderr or b'')
            raise
        finally:
            os.close(fd)
        (directory / 'stdout.bin').write_bytes(p.stdout)
        (directory / 'stderr.bin').write_bytes(p.stderr)
        if (type(p.returncode) is not int or p.returncode != 0 or p.stderr
                or type(p.stdout) is not bytes or not 0 < len(p.stdout) <= limit):
            raise ValueError('native release command failed at ' + label)
        self.commands.append({
            'label': label, 'operation': 'build' if batch else 'standalone',
            'kernel_seals': seals, 'wall_limit_seconds': 20, 'returncode': p.returncode,
            'executable_sha256': digest(binary), 'input_sha256': digest(data),
            'output_sha256': digest(p.stdout), 'output_bytes': len(p.stdout),
        })
        self.check()
        return p.stdout

    def _compile(self, output, label, inputs):
        if 'source_envelope' in self.selection:
            from tools.hia_source_envelope import form
            profile = {'selection': 'S', 'helpers': 'H', 'cli': 'P'}[label]
            wire, self.envelopes[label] = form(self.selection, output, profile, inputs)
        else:
            wire = _batch(inputs)
        raw = self._run(output, label, self.selection['image'], wire, batch=True)
        return _images(raw, inputs)

    def selection_images(self, output, sources):
        inputs = dict(zip(ROLES[2], sources, strict=True))
        images = self._compile(output, 'selection', inputs)
        receipts = {
            key: {'schema': 'hepta.hia.release-selection-native-source-member.v1',
                  'input_sha256': digest(inputs[key]), 'produced_sha256': digest(image),
                  'produced_bytes': len(image)}
            for key, image in images.items()}
        return images, receipts

    def pack(self, output, packer_source, payloads):
        profile, tag, expected_command, expected_elf = self.packer_profiles[self.kind]
        if len(payloads) != self.payload_counts[self.kind]:
            raise ValueError('release pack role count differs')
        helpers = self._compile(output, 'helpers', self.helpers)
        frame, release = helpers['frame'], helpers['release']
        if digest(frame) != FRAME or digest(release) != self.framing_image:
            raise ValueError('unreviewed HIA release helper executable')
        source = self._run(output, 'profile', release, profile + packer_source)
        if source != b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n' + packer_source.split(b'\n', 1)[1]:
            raise ValueError('unexpected release packer profile or body')
        cli = self._compile(output, 'cli', {'cli': source})['cli']
        if digest(cli) != expected_command:
            raise ValueError('unreviewed native release pack command')
        inspect_executable(cli)
        records = []
        for index, raw in enumerate(payloads):
            record = self._run(output, 'record-' + str(index), frame, b'L' + raw)
            if len(record) != len(raw) + 8 or int.from_bytes(record[:8], 'little') != len(raw) or record[8:] != raw:
                raise ValueError('native release length record differs')
            records.append(record)
        wire = self._run(output, 'frame', release, tag + b''.join(records))
        product = self._run(output, 'pack', cli, wire)
        if digest(product) != expected_elf:
            raise ValueError('unreviewed native release product')
        receipt = {
            'schema': 'hepta.hia.release-native-pack.v1', 'kind': self.kind,
            **({'source_envelopes': self.envelopes} if self.envelopes else {}),
            'commands': self.commands, 'source_builder_manifest_sha256': digest(self.selection['manifest']),
            'source_builder_image_sha256': digest(self.selection['image']),
            'original_packer_sha256': digest(packer_source), 'executable_sha256': digest(product),
            'python_compiler_children_started': 0, 'host_pack_child_retained': False,
            'hosted_custody_and_publication': True,
        }
        with (output / 'native-pack' / 'receipt.json').open('x') as stream:
            json.dump(receipt, stream, sort_keys=True, indent=2)
            stream.write('\n')
        return receipt, product
