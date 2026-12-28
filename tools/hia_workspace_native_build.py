"""Opt-in HIA construction of the complete, source-bound workspace transport."""
import os
import struct
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_core_workspace_pipeline import BUNDLE_LIMIT, MAGIC, SOURCES
from tools.build_hia_json_preflight import admit_cold_build
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild, PROFILES
from tools.hia_release_native_pack import ROOT, _images, digest
from tools.hia_source_build_bootstrap import FRAME
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

BRIDGE = 'examples/hia_bootstrap/workspace_bridge.hepta'
FRAMER = 'examples/hia_bootstrap/workspace_build.hepta'
TRANSPORT = 'examples/hia_bootstrap/native_filter_packer.hepta'
# Independent controls from the cold compiler, its historical four-image
# workspace packer, and standalone HIA materialization of the command pair.
COMPILER = 'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
BRIDGE_COMMAND = '0ccc9940193db3ff8f2d6ba62cf00202fc0b059f40e065dad31803ec64bc2728'
FRAME_IMAGE = '3e13fcbf4db607d808138f785e92a413299f5950b2900cec12970f7d898897ed'
PACK_IMAGE = 'e8e39dc211425182a13dd82ee27055721ae1fb518c79ca1a70de386de8eb7899'
FRAME_COMMAND = '36e16cf8b5a8242eb0a294c15e0c534b9e8fb5fbd01dffe0749f3ea6ec603770'
PACK_COMMAND = '5a8759f5894ed381b2bd1a68890f31f91b8aff2625c42fb095136726ea3d8501'
PRODUCT = 'fdfcbd238cb05abef48ae7c0caf184c27c15ce1b0af230fe2d71cacf327d7046'
CANDIDATES = (('workspace', 'core-workspace-json'), ('admission', 'core-admission'),
              ('frontend', 'core-frontend'))


def check_frame(raw, parts):
    if (type(raw) is not bytes or len(parts) != 4 or len(raw) > BUNDLE_LIMIT
            or any(type(v) is not bytes or not 0 < len(v) <= 1 << 20 for v in parts)
            or len(raw) != 48 + sum(map(len, parts))
            or struct.unpack_from('<6Q', raw) != (MAGIC, *map(len, parts), 1)):
        raise ValueError('workspace pipeline frame extent or profile differs')
    offset = 48
    for part in parts:
        if not raw.startswith(part, offset):
            raise ValueError('workspace pipeline frame component differs')
        offset += len(part)


class BoundedTransport(ApplicationBuild):
    """Seal the selected flat programs as standalones with a per-product bundle cap."""

    def _bundle(self, label, binary, data):
        # Only these two reviewed application commands use the original
        # pipeline bundle bound. All compiler and qualification limits stay put.
        self.phase = label
        if (digest(binary) != self.bundle_commands[label]
                or type(data) is not bytes or not 0 < len(data) <= self.bundle_limit):
            raise ValueError('unexpected workspace bundle command or input')
        self.check()
        directory = self.directory / label
        directory.mkdir(mode=0o700)
        with (self.directory / (label + '.stdin.bin')).open('xb') as stream:
            stream.write(data)
        fd, seals = _sealed_executable(binary)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], input=data, cwd=directory, timeout=20,
                               capture_output=True, env={'PATH': ''}, pass_fds=(fd,))
        except subprocess.TimeoutExpired as error:
            (directory / 'stdout.bin').write_bytes(error.stdout or b'')
            (directory / 'stderr.bin').write_bytes(error.stderr or b'')
            raise
        finally:
            os.close(fd)
        (directory / 'stdout.bin').write_bytes(p.stdout)
        (directory / 'stderr.bin').write_bytes(p.stderr)
        if (type(p.returncode) is not int or p.returncode or p.stderr
                or type(p.stdout) is not bytes or not 0 < len(p.stdout) <= self.bundle_limit):
            raise ValueError('workspace bundle command failed at ' + label)
        self.commands.append({'label': label, 'operation': 'standalone', 'kernel_seals': seals,
                              'wall_limit_seconds': 20, 'returncode': 0, 'executable_sha256': digest(binary),
                              'input_sha256': digest(data), 'output_sha256': digest(p.stdout),
                              'output_bytes': len(p.stdout)})
        self.check()
        return p.stdout

    def _flat(self, output, name, source, expected):
        self.phase = name + '-source'
        inputs = {'cli': source}
        wire, self.envelopes[name] = form(self.selection, output, 'P', inputs)
        raw = self._run(output, name, self.selection['image'], wire, batch=True)
        flat = _images(raw, inputs)['cli']
        if digest(flat) != expected:
            raise ValueError('unreviewed workspace image for ' + name)
        return flat

    def _record(self, output, label, raw):
        record = self._run(output, label, self.length, b'L' + raw)
        if len(record) != len(raw) + 8 or int.from_bytes(record[:8], 'little') != len(raw) or record[8:] != raw:
            raise ValueError('workspace pipeline length record differs')
        return record

    def _filter(self, output, name, tag, flat, expected):
        record = self._record(output, name + '-length', flat)
        frame = self._run(output, name + '-frame', self.bridge, b'F' + tag + record)
        if frame != b'HIAFLT01' + record:
            raise ValueError('workspace command frame differs')
        cli = self._run(output, name + '-command', self.transport, frame)
        if digest(cli) != expected:
            raise ValueError('workspace filter command differs')
        inspect_executable(cli)
        return cli

    def _transport(self, output, pins, profile):
        helpers = self._compile(output, 'helpers', self.helpers)
        self.length, self.bridge = helpers['frame'], helpers['release']
        if digest(self.length) != FRAME or digest(self.bridge) != self.framing_image:
            raise ValueError('unreviewed workspace helper')
        original = pins[ROOT / TRANSPORT]
        source = self._run(output, 'profile', self.bridge, profile + original)
        if source != b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n' + original.split(b'\n', 1)[1]:
            raise ValueError('workspace transport profile differs')
        self.transport = self._flat(output, 'transport', source, PROFILES['agent-slice'].command)
        inspect_executable(self.transport)


class Pipeline(BoundedTransport):
    framing_source = BRIDGE
    framing_image = BRIDGE_COMMAND
    bundle_commands = {'bundle-frame': FRAME_COMMAND, 'bundle-pack': PACK_COMMAND}
    bundle_limit = BUNDLE_LIMIT

    def _tools(self, output, pins):
        self._transport(output, pins, b'PM')
        framer = self._flat(output, 'framer', pins[ROOT / FRAMER], FRAME_IMAGE)
        packer_source = pins[ROOT / SOURCES[3]]
        packer = self._flat(output, 'packer', packer_source, PACK_IMAGE)
        self.compilation = {'schema': 'hepta.hia.workspace-packer-native-source.v1',
                            'input_sha256': digest(packer_source), 'produced_sha256': digest(packer),
                            'produced_bytes': len(packer), 'command': self.commands[-1]}
        self.files['pipeline-packer.image.bin'] = packer
        self.frame_command = self._filter(output, 'framer', b'M', framer, FRAME_COMMAND)
        self.pack_command = self._filter(output, 'packer', b'B', packer, PACK_COMMAND)
        return packer

    def build(self, output, compiler, cold, pins, build_record):
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            images = {}
            parts = []
            for label, role in CANDIDATES:
                raw = self._candidate(output, compiler, cold, pins, role, label + '/')
                parts.append(raw)
                images[label] = (output / label / self.manifests[role]['image_path'], raw)
            packer = self._tools(output, pins)
            images['packer'] = (output / 'pipeline-packer.image.bin', packer)
            images['compiler'] = (compiler, self.compiler)
            parts.append(self.compiler)
            records = [self._record(output, 'record-' + str(i), part) for i, part in enumerate(parts)]
            frame = self._bundle('bundle-frame', self.frame_command, b''.join(records))
            check_frame(frame, parts)
            executable = self._bundle('bundle-pack', self.pack_command, frame)
            if digest(executable) != PRODUCT:
                raise ValueError('unreviewed native workspace product')
            path = output / 'hia-workspace-compile'
            inspection = inspect_executable(executable)
            proof = {'schema': 'hepta.hia.workspace-native-pack.v1', 'commands': self.commands,
                     'source_envelopes': self.envelopes, 'executable_sha256': digest(executable),
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'python_compiler_children_started': 0, 'host_pack_child_retained': False,
                     'hosted_custody_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report = build_record(path, executable, inspection, images, self.compilation, frame)
            report.update(source_builder_manifest_sha256=self.options['source_builder_manifest_sha256'],
                          source_builder_image_sha256=digest(self.selection['image']),
                          native_pack_receipt=proof, python_compile_or_pack_fallback=False)
            self.files[path.name] = executable
            self.files['build.json'] = encode(report)
            self.phase = 'publication'
            self.publish(output, path, pins, proof)
            return path
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'schema': 'hepta.hia.workspace-native-failure.v1', 'status': 'FAILED',
                                     'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_pipeline(output, compiler, cold, pins, sources, manifest, pin, build_record):
    if digest(pins[compiler]) != COMPILER or admit_cold_build(pins[compiler], pins[cold]) != sources:
        raise ValueError('native workspace build requires the qualified flat compiler image')
    pins = dict(pins)
    for name in (FRAMER, TRANSPORT):
        data = (ROOT / name).read_bytes()
        if digest(data) != sources.get(name):
            raise ValueError('workspace helper differs from admitted cold sources')
        pins[ROOT / name] = data
    native = Pipeline('workspace', manifest, pin, pins[compiler], pins[cold], sources)
    return native.build(output, compiler, cold, pins, build_record)
