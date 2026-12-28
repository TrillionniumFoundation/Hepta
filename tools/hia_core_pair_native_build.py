"""Build the original checked Core patch and workspace products through HIA commands."""
from dataclasses import dataclass
import struct

from tools.build_hia_json_preflight import admit_cold_build
from tools.generate_hia_core_patch_cli import BUNDLE_LIMIT as PATCH_LIMIT, MAGIC as PATCH_MAGIC
from tools.generate_hia_core_patch_result_cli import BUNDLE_LIMIT as RESULT_LIMIT, MAGIC as RESULT_MAGIC
from tools.generate_hia_core_workspace_cli import BUNDLE_LIMIT as WORKSPACE_LIMIT, MAGIC as WORKSPACE_MAGIC
from tools.hia_candidate_native_build import IMAGES, encode
from tools.hia_release_native_pack import ROOT, digest
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.hia_workspace_native_build import BoundedTransport, COMPILER, TRANSPORT
from tools.qualify_hia_selfhost_cli import inspect_executable

FRAMER = 'examples/hia_bootstrap/core_pair_build.hepta'
BRIDGE = 'examples/hia_bootstrap/core_pair_bridge.hepta'
BRIDGE_COMMAND = '5e41128ace27e027fdc139ba383ec94d5441da4b1da65cc6241b8a44ce768c61'
FRAME_IMAGE = '48253aa58d8d8adfbb27eca98228b2cebe77a13f8c58e02f17cad2c9b9c725d1'
FRAME_COMMAND = 'a5d3963bf6ccd26cf5a5dc79a3c281d572cc6668a2e153ca8e33e69fa00e1747'
PATCH = '096067a8419e6a908819bd03921394f45bfce25b3ddbe0feb7dfb4fac5ef56d5'


@dataclass(frozen=True)
class Profile:
    tag: bytes
    prefix: str
    name: str
    magic: int
    limit: int
    packer: str
    command: str
    product: str


# Reference identities from the original three matching-cold builds.
PROFILES = {
    'patch': Profile(b'P', 'core-patch-', 'hia-patch-core', PATCH_MAGIC, PATCH_LIMIT,
                     '0ea8fc93ca35ebe2511635bfd9c46d4ef1a782af01e90d2ef1b1ab96c794d0d9',
                     '2b711108df0d557a5124688e0643633e2079b951603be5f79d15ebcb6a70e124',
                     '69d9f0bd0d24446066ec481a37158a5df421d392889e16b30136b034b22a6cbc'),
    'patch_result': Profile(b'R', 'core-patch-result-', 'hia-patch-result', RESULT_MAGIC, RESULT_LIMIT,
                            '477f8c07b218f3c0ff54e2ac21a8bae1ab8ef00e96af608baf0fea87a2240fab',
                            '657648b778292e0fbe1c9b041b51ed62e08d353e79aacc5f58967b697d4669c9',
                            'e8be6b3f7e543f4241e5cf275c244688ace28a0fa7fb6a556ffe6525a0710f82'),
    'workspace': Profile(b'W', 'workspace-CLI-', 'hia-workspace-elf', WORKSPACE_MAGIC, WORKSPACE_LIMIT,
                         '7947feb453116f57f81ad342deeec2ca87d1bc60e9fb6aab62404c5bbeb7f5e6',
                         'de8d0cd5305b02f8425be1fdb7ef6f71ca2675afc47277c172232a493646b3d4',
                         '9ff72bbf2e4156aec77a803e5d2f2c177c776a4140554a9a8db97dd4369059b0'),
}


def check_frame(kind, raw, left, right):
    profile = PROFILES[kind]
    header = (profile.magic, len(left), len(right)) + ((1,) if kind == 'workspace' else ())
    n = len(header)
    if (type(raw) is not bytes or len(raw) > profile.limit
            or any(type(v) is not bytes or not 0 < len(v) <= 1 << 20 for v in (left, right))
            or len(raw) != n*8 + len(left) + len(right)
            or struct.unpack_from(f'<{n}Q', raw) != header
            or not raw.startswith(left, n*8) or not raw.endswith(right)):
        raise ValueError('native Core bundle frame differs from the two selected images')


class CorePair(BoundedTransport):
    framing_source = BRIDGE
    framing_image = BRIDGE_COMMAND

    def _image(self, output, label, source, expected):
        image = self._flat(output, label, source, expected)
        path = self.profile.prefix + label + '.image.bin'
        self.files[path] = image
        self.images[label] = (output / path, image)
        self.receipts[label] = {
            'schema': 'hepta.hia.core-pair-source.v1', 'input_sha256': digest(source),
            'produced_sha256': digest(image), 'produced_bytes': len(image), 'command': self.commands[-1],
            'transport': 'sealed-standalone-hia', 'forbidden_compiler_modules_loaded': []}
        return image

    def _patch(self, output, pins):
        original = ROOT / 'examples/hia_bootstrap'
        specs = (('patch', original / 'core_patch.hepta', PATCH, 'manifest.json'),
                 ('admission', original / 'core_admission.hepta', IMAGES['core-admission'], 'admission-manifest.json'))
        tags = (b'p', b'a') if self.kind == 'patch' else (b'r', b'b')
        with RuntimeManifest(output, self.selection) as runtime:
            self.runtime = runtime
            self.phase = 'compiler-digest'
            compiler = runtime.digest('compiler', self.compiler)
            for tag, (name, path, key, filename) in zip(tags, specs, strict=True):
                image = self._image(output, name, pins[path], key)
                expected = {'schema': 'hepta.hia.core-' + name + '-native.v1', 'compiler_sha256': COMPILER,
                            'image_path': self.images[name][0].name, 'image_sha256': key,
                            'source_sha256': digest(pins[path])}
                self.phase = name + '-digest'
                request = tag + compiler + runtime.digest(name + '-image', image)
                request += runtime.digest(name + '-source', pins[path])
                raw = self._run(output, name + '-manifest', self.frame_command, request)
                verify(raw, expected)
                self.files[filename] = raw
                self.manifests[filename] = expected
        return self.images['patch'][1], self.images['admission'][1]

    def check(self):
        super().check()
        if hasattr(getattr(self, 'runtime', None), 'capture'):
            self.runtime.recheck()

    def build(self, output, compiler, cold, pins, record):
        p = self.profile = PROFILES[self.kind]
        self.bundle_commands = {'bundle-frame': FRAME_COMMAND, 'bundle-pack': p.command}
        self.bundle_limit = p.limit
        self.images, self.receipts = {}, {}
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            self._transport(output, pins, b'PF')
            framer = self._flat(output, 'framer', pins[ROOT / FRAMER], FRAME_IMAGE)
            packer_source = ROOT / ('examples/hia_bootstrap/core_' + self.kind + '_cli_packer.hepta')
            packer = self._image(output, 'packer', pins[packer_source], p.packer)
            self.frame_command = self._filter(output, 'framer', b'F', framer, FRAME_COMMAND)
            command = self._filter(output, 'packer', p.tag, packer, p.command)
            if self.kind == 'workspace':
                left = self._candidate(output, compiler, cold, pins, 'core-workspace-materialize', 'materializer/')
                right = self.compiler
            else:
                left, right = self._patch(output, pins)
            first = self._record(output, 'record-0', left)
            second = self._record(output, 'record-1', right)
            frame = self._bundle('bundle-frame', self.frame_command, p.tag + first + second)
            check_frame(self.kind, frame, left, right)
            raw = self._bundle('bundle-pack', command, frame)
            if digest(raw) != p.product:
                raise ValueError('unreviewed native Core delivery')
            inspected = inspect_executable(raw)
            target = output / p.name
            if self.kind == 'workspace':
                report = record(raw, inspected, left, packer, self.receipts['packer'], frame, False)
            else:
                report = record(target, raw, inspected, self.images, self.receipts, frame, self.manifests)
            proof = {'schema': 'hepta.hia.core-pair-build.v1', 'kind': self.kind,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'bundle_limit': p.limit, 'executable_sha256': p.product,
                     'python_compiler_children_started': 0, 'hosted_verification_and_publication': True,
                     'hosted_pack_or_manifest_fallback': False}
            if self.kind != 'workspace':
                proof['runtime_digest_receipt'] = self.runtime.receipt
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report['native_build_receipt'] = proof
            self.files[p.name] = raw
            self.files['build.json'] = encode(report)
            self.phase = 'publication'
            self.publish(output, target, pins, proof)
            return target
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_pair(kind, output, compiler, cold, pins, sources, manifest, pin, record):
    if kind not in PROFILES or digest(pins[compiler]) != COMPILER or admit_cold_build(pins[compiler], pins[cold]) != sources:
        raise ValueError('native Core pair requires the matching cold compiler')
    pins = dict(pins)
    for name in (FRAMER, TRANSPORT):
        raw = (ROOT / name).read_bytes()
        if digest(raw) != sources.get(name):
            raise ValueError('native Core pair helper outside cold admission')
        pins[ROOT / name] = raw
    return CorePair(kind, manifest, pin, pins[compiler], pins[cold], sources).build(output, compiler, cold, pins, record)
