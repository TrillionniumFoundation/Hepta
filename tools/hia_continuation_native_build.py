"""Selected source compilation, transport headers and manifests for native continuations."""
from pathlib import Path
import re
import stat
import struct
import tempfile

from hepta import artifact_publication
from hepta.hia_agent_contract import CONTINUATION_BUILD_FILES
from hepta.hia_program_selfhost import _decode
from hepta.hia_sha256_stream_native import NativeSha256Stream
from tools.build_hia_json_preflight import current_sources
from tools.build_hia_native_continuation import _pack, INPROCESS_SCHEMA, SCHEMA
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_machine_native_build import IMAGES, BACKEND_IMAGES
from tools.hia_release_native_pack import ROOT, _images, digest
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/continuation_build.hepta'
COMMAND = 'd5c1984b58516e32090b3a1694101e3a0385ec3016d4173c075804a70e93a311'
STREAM = 'examples/hia_bootstrap/sha256_stream.hepta'
STREAM_IMAGE = '8d5827ea98ef546f19df2cd4c2a24ebcdd9a106a41e4ff24d40aafcb1f685ad0'
KERNELS = {
    'continuation_policy': '049446a1a2ed9942fcec7722d5c8bed2d98123ce903c0028fab5daf58b590da8',
    'continuation_packer': '58cd6569c3e5176b7dda2d26f28a3996c5746d1cbcd3d7fa71923e2d935c9bae',
    'continuation_inprocess_packer': '50a21b032ae186dd70eb0e74c5fee04ca991b46052df8fb6f58ae96d5cadb6a9',
}
RUNTIME = ('hepta/hia_native_continuation.py', 'hepta/hia_native_continuation_selection.py',
           'hepta/hia_native_continuation_inprocess.py', 'hepta/hia_native_helpers.py',
           'hepta/hia_core_lowering_native.py')
# Original cold-admitted bundles and packed transport images, including both observation transports.
POLICIES = {
    'execution-observation': '40e488cc1c26fe206c1dd8ae9a3960fdfbd8e6e9397e4bf272983bc36db5a4ce',
    'core-lowering': '605733fdab98e21637781eecc13e88cbe610be41339d10ce14e02fe28a05b769',
    'core-emitter': 'e2b0a1a26fc82a6ab86b9be1688e11afe0559c5fc52a049518610a6243625e72',
    'byte-wrapper': '57e1adce6f7fc1e0d69c23d5eb38a3828ca4e6c8ec6a308736bdd00b98a81364',
    'machine-object': '5e67f35a0a8a9f9e2385f32993b23dcbda94e8e9f3b65e887eb915839ad02495',
}
PACKED = {
    ('execution-observation', 'inprocess'): 'ebaa254dab1784461436d8d617fdea8feb48b0736809ce9ab34c541a26d2b992',
    ('core-lowering', 'inprocess'): 'a9b12b8e4c2279121be735b50dadb28f434f1f6cbd0aff472f1f8ff0d3288f13',
    ('core-emitter', 'inprocess'): '30a48e48237733401b47e11e4234ca065bd3550a7b20e69a41a84d4eccaff298',
    ('byte-wrapper', 'inprocess'): '53207084cbf53b54db45c369a63ec6d65bcad200972e970bf2b0056a94bf4d53',
    ('machine-object', 'inprocess'): '2376520e2a01486768645a01b5b362c343a79246662f6599c341287ca9c33ff7',
    ('execution-observation', 'subprocess'): '1c819b4ff69400310b63c2807b698d5f3cbc1e615013940a38ec336d50641a48',
}
TAGS = {kind: i for i, kind in enumerate(POLICIES, 1)}


def verify_header(raw, images, abi):
    modes = sorted(abi['modes'].values(), key=lambda mode: mode['number'])
    policy, pool, *units = images
    count = len(units)
    if (type(raw) is not bytes or len(raw) != 72 + 8*count + 16*len(modes)
            or len(abi['units']) != count or raw[:8] != b'HIACTPK1'
            or struct.unpack_from('<8Q', raw, 8) != (len(policy), count, abi['workspace_bytes'],
                abi['output_bytes'], abi['pool_bytes'], abi['literal_count'], len(modes), len(pool))
            or struct.unpack_from('<' + 'Q'*count, raw, 72) != tuple(map(len, units))
            or any(not 0 < len(image) <= 1 << 20 for image in images)
            or list(struct.iter_unpack('<QQ', raw[72+8*count:])) != [(m['number'], m['arity']) for m in modes]):
        raise ValueError('HIA continuation header differs from the admitted ABI')


def verify_manifest(raw, expected):
    # Parse only the canonical two-level string-valued format, in original key order.
    if type(raw) is not bytes or not 0 < len(raw) <= 2048 or _decode(raw) != expected:
        raise ValueError('continuation manifest identity differs')
    lines = raw.split(b'\n')
    position = 0

    def check(pattern, key=None, ending=None):
        nonlocal position
        if position >= len(lines):
            raise ValueError('continuation manifest truncated')
        match = re.fullmatch(pattern, lines[position])
        if not match or (key is not None and match[1] != key.encode()) or (
                ending is not None and bool(match.groups()[-1]) != ending):
            raise ValueError('noncanonical continuation manifest')
        position += 1

    check(rb'\{')
    for i, key in enumerate(sorted(expected)):
        value = expected[key]
        more = i + 1 < len(expected)
        if type(value) is dict:
            check(rb'  "([a-z0-9_]+)": \{', key)
            for j, path in enumerate(sorted(value)):
                check(rb'    "([a-zA-Z0-9._/]+)": "[a-f0-9]{64}"(,?)', path, j + 1 < len(value))
            check(rb'  \}(,?)', ending=more)
        else:
            check(rb'  "([a-z0-9_]+)": "[a-z0-9._/-]+"(,?)', key, more)
    check(rb'\}')
    if lines[position:] != [b'']:
        raise ValueError('continuation manifest has trailing bytes')


class ContinuationBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def _flat(self, output, name, source, identity):
        self.phase = name + '-source'
        inputs = {'cli': source}
        wire, self.envelopes[name] = form(self.selection, output, 'P', inputs)
        raw = self._run(output, name, self.selection['image'], wire, batch=True)
        image = _images(raw, inputs)['cli']
        if digest(image) != identity:
            raise ValueError('unreviewed native continuation image: ' + name)
        return image

    def _hash(self, label, raw):
        self.phase = label + '-digest'
        result = self.stream.digest(raw)
        if type(result) is not bytes or result.hex() != digest(raw):
            raise ValueError('native continuation stream digest differs: ' + label)
        self.hashes[label] = {'bytes': len(raw), 'sha256': result.hex()}
        return result

    def _remember(self, path, raw=None):
        data = path.read_bytes()
        if raw is not None and raw != data:
            raise ValueError('continuation input changed before capture')
        self.evidence[path] = digest(data)
        return data

    def _policy(self, path, names):
        self.phase = 'policy-images'
        base = self._remember(path)
        if digest(base) != POLICIES[self.kind]:
            raise ValueError('continuation policy bundle differs')
        meta = _decode(base)
        images = []
        for name in names:
            leaf = path.parent / meta['unit_manifests'][name]
            row = _decode(self._remember(leaf))
            image = self._remember(leaf.parent / row['image_path'])
            if (row['image_path'] != name + '.image.bin' or row['image_sha256'] != digest(image)
                    or row['image_sha256'] != IMAGES.get(name, BACKEND_IMAGES.get(name))
                    or row['compiler_sha256'] != digest(self.compiler)
                    or row['source_sha256'] != self.sources['examples/hia_bootstrap/' + name + '.hepta']):
                raise ValueError('continuation policy unit changed')
            images.append(image)
        for item in path.parent.rglob('*'):
            if item.is_file() and item not in self.evidence:
                self._remember(item)
        return base, images

    def _publish(self, output, modes, proof):
        def check():
            self.check()
            if (current_sources() != self.sources
                    or any(digest(p.read_bytes()) != value for p, value in self.evidence.items())
                    or (self.directory / 'receipt.json').read_bytes() != encode(proof)):
                raise ValueError('native continuation publication inputs changed')
            for row in self.commands:
                name = row['label']
                if (digest((self.directory / (name + '.stdin.bin')).read_bytes()) != row['input_sha256']
                        or digest((self.directory / name / 'stdout.bin').read_bytes()) != row['output_sha256']
                        or (self.directory / name / 'stderr.bin').read_bytes()):
                    raise ValueError('native continuation command evidence changed')

        with tempfile.TemporaryDirectory(dir=output, prefix='.issue-') as tmp:
            pairs = []
            try:
                check()
                for name, raw in self.files.items():
                    stage, dest = Path(tmp) / name, output / name
                    stage.write_bytes(raw)
                    if name in modes:
                        stage.chmod(modes[name])
                    artifact_publication.publish_verified(stage, dest, raw)
                    pairs.append((stage, dest, raw))
                check()
                for stage, dest, raw in pairs:
                    artifact_publication.verify_published(stage, dest, raw)
                    if dest.name in modes and stat.S_IMODE(dest.stat().st_mode) != modes[dest.name]:
                        raise ValueError('native continuation transport mode changed')
            except BaseException:
                for stage, dest, _ in reversed(pairs):
                    artifact_publication.withdraw_own_link(stage, dest)
                raise

    def build(self, output, compiler, cold, in_process, build_policy, names, abi, inputs):
        stream_source = (ROOT / STREAM).read_bytes()
        if self.sources.get(STREAM) != digest(stream_source):
            raise ValueError('continuation digest source outside cold admission')
        self.evidence = {compiler: digest(self.compiler), cold: digest(self.cold), ROOT / STREAM: digest(stream_source)}
        self.evidence.update({ROOT / name: digest(value) for name, value in inputs.items()})
        self.hashes = {}
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            self.phase = 'policy'
            manifest = build_policy(output / 'policy', compiler, cold, **self.options)
            base, images = self._policy(manifest, names)
            command = self._compile(output, 'cli', {'cli': self.helpers['release']})['cli']
            if digest(command) != COMMAND:
                raise ValueError('continuation build command changed')
            inspect_executable(command)
            self.stream = NativeSha256Stream(self._flat(output, 'stream', stream_source, STREAM_IMAGE), STREAM_IMAGE)
            generated, receipts = {}, []
            for name, expected in KERNELS.items():
                source = inputs['examples/hia_bootstrap/' + name + '.hepta']
                image = self._flat(output, name, source, expected)
                directory = output / name
                directory.mkdir(mode=0o700)
                path = directory / (name + '.image.bin')
                with path.open('xb') as stream:
                    stream.write(image)
                generated[name] = path, self._remember(path, image)
                receipts.append({'schema': 'hepta.hia.continuation-native-compile.v1', 'produced_image': str(path),
                                 'produced_sha256': expected, 'produced_bytes': len(image),
                                 'input_sha256': digest(source), 'command': self.commands[-1]})

            tag = TAGS[self.kind]
            members = [generated['continuation_policy'][1], *images]
            request = bytes([tag]) + b''.join(len(image).to_bytes(8, 'little') for image in members)
            header = self._run(output, 'header', command, request)
            verify_header(header, members, abi)
            raw = header + b''.join(members)
            source = output / 'pack.input'
            with source.open('xb') as stream:
                stream.write(raw)
            self._remember(source, raw)
            compiler_key = self._hash('compiler', self.compiler)
            policy_key = self._hash('policy', base)
            keys = [self._hash(name, inputs[name]) for name in sorted(CONTINUATION_BUILD_FILES) + sorted(RUNTIME)]
            paths, modes, packs = {}, {}, []
            for transport, packer, target, schema in (
                    ('subprocess', 'continuation_packer', 'continuation.native', SCHEMA),
                    ('inprocess', 'continuation_inprocess_packer', 'continuation.image.bin', INPROCESS_SCHEMA)):
                process = transport == 'subprocess'
                if process and self.kind != 'execution-observation':
                    continue
                self.phase = 'pack-' + transport
                image, receipt = _pack(output, generated, source, raw, transport, packer)
                if digest(image) != PACKED[self.kind, transport]:
                    raise ValueError('continuation packer output identity differs')
                prefix = transport + '.pack.'
                self._remember(output / (prefix + 'request.json'))
                self._remember(output / (prefix + 'stderr.log'), b'')
                if (_decode(self._remember(output / (prefix + 'stdout.log'))) != receipt
                        or digest(self._remember(output / (prefix + 'output'))) != receipt['output_sha256']):
                    raise ValueError('continuation pack evidence changed')
                packs.append({'transport': transport, 'receipt': receipt})
                image_key = self._hash(transport, image)
                payload = bytes([11 if process else tag+5]) + compiler_key + image_key + policy_key + b''.join(keys)
                wire = self._run(output, 'manifest-' + transport, command, payload)
                verify_manifest(wire, {
                    'schema': schema, 'kind': self.kind, 'policy_bundle': 'policy/manifest.json',
                    'policy_bundle_sha256': digest(base), 'compiler_sha256': digest(self.compiler),
                    'image_path': target, 'image_sha256': digest(image),
                    'resource_sha256': {name: digest(inputs[name]) for name in CONTINUATION_BUILD_FILES},
                    'runtime_sha256': {name: digest(inputs[name]) for name in RUNTIME}})
                self.files[target] = image
                modes[target] = 0o500 if process else 0o400
                paths['manifest.json' if process else 'inprocess-manifest.json'] = wire
            proof = {'schema': 'hepta.hia.continuation-native-build.v1', 'kind': self.kind,
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'stream_digests': self.hashes, 'stream_image_sha256': STREAM_IMAGE,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'python_compiler_children_started': 0, 'hosted_manifest_fallback': False,
                     'hosted_pack_input_fallback': False, 'hosted_guard_children': len(packs),
                     'hosted_copy_verification_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            self.files['build.json'] = encode({
                'status': 'NATIVE_CONTINUATION_BUILT', 'source_manifest': self.sources,
                'cold_report_sha256': digest(self.cold), 'native_compile_receipts': receipts,
                'native_pack_receipts': packs, 'native_manifest_receipt': proof,
                'whole_native_delivery_qualified': False, 'production_activated': False})
            selected = 'inprocess-manifest.json' if in_process else 'manifest.json'
            wire = paths.pop(selected)
            self.files.update(paths)
            self.files[selected] = wire
            self.phase = 'publication'
            self._publish(output, modes, proof)
            return output / selected
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes,
                                     'stream_digests': self.hashes}))
            raise
