"""HIA single-image filter builds with the original role and cold-source gates."""
from dataclasses import dataclass
from pathlib import Path
import stat
import struct
import tempfile

from hepta.hia_program_selfhost import _decode
from tools.build_hia_cli_native import _native_selection
from tools.build_hia_json_preflight import CANDIDATES, build as build_candidate, current_sources, protocol_version
from tools.build_hia_machine_encoding import _publish
from tools.hia_candidate_native_build import IMAGES, encode
from tools.hia_release_native_pack import ReleasePack, _images, digest
from tools.hia_runtime_manifest import verify
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = ROOT / 'examples/hia_bootstrap'
PROGRAM = 'examples/hia_bootstrap/filter_build.hepta'
COMMAND = '50024c054c1ff46a0b95efa7fcf3bd8303b1a1df4946b094362bc29bafbece47'


@dataclass(frozen=True)
class Profile:
    tag: bytes
    packer: str
    magic: bytes
    name: str
    command: str
    executable: str
    image: str
    flat_path: str | None = None


# Independent historical compiler and packer outputs. Neither magic nor filename
# uniquely identifies a role (in particular for the two workspace JSON commands).
PROFILES = {
    'agent-slice': Profile(
        b'S', 'native_filter_packer', b'HIAFLT01', 'hia-agent-slice',
        '058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763',
        '5f9749da7473d0363d6209c31b6b51ca015e47d9f4d17d6455a7506632c05e81',
        '7339de36771677f5bfc30309a147ca95ca81590184a898938c4a17d3127c81f7'),
    'elf-linker': Profile(
        b'L', 'native_filter_packer', b'HIAFLT01', 'hia-elf-link',
        '058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763',
        '9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4',
        '7339de36771677f5bfc30309a147ca95ca81590184a898938c4a17d3127c81f7'),
    'agent-snapshot-json': Profile(
        b'J', 'agent_snapshot_json_packer', b'HIAJSN01', 'hia-snapshot-json',
        '3e46d3af871c9fb3c7e3e5a7c397d4ef8c9db47563c7f37bb10ecb8f46441346',
        '053293700ceebe81c2be1bc54c72f8c17f2a12ed40ae7acdcb4e74726415c5f0',
        'f671d428c17fd0ba8b33068f33d7a8a92f89748183555740e47b074fd1909f96',
        'snapshot-json-packer.image.bin'),
    'core-admission': Profile(
        b'A', 'core_admission_cli_packer', b'HIACV001', 'hia-verify-core',
        'c1433ca5f0a3407a5f204ec38aa504c5a8f20f779cb0209b8455d877d930da39',
        '1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b',
        '63444ce0d4c400ff35243718e44995c2fdeaacf814344dad78503e14d6dc7383',
        'core-admission-cli-packer.image.bin'),
    'core-workspace-facts': Profile(
        b'F', 'core_workspace_facts_packer', b'HIAWJS01', 'hia-workspace-json',
        '15a7c49c04cf2a385c63889186460cb3ab0f0c1ff98088ac3ba8fd72cb93511f',
        '3d615346cffc9af7c4995733f1f09560e4a3cbde91ab75480bba7a3dae12b838',
        '469c19cf31809b250aaad8590f7681d3dd497f8b671ca27845011e427e4cc645',
        'workspace-json-packer.image.bin'),
    'core-workspace-json': Profile(
        b'W', 'core_workspace_json_packer', b'HIAWJS01', 'hia-workspace-json',
        '70181a22eba140236158914d7cd77346b2692f2e62e4a430880b38e6bffdcbc6',
        'a8f20ead5ce3acf32498d33bd7d05db72257341bc53ed21ee3575bfc1e633774',
        'd33b991418f05347e0d9e3f03bb7049dec010a30faa24dfa21b0621b429cdccb',
        'workspace-json-packer.image.bin'),
}


def check_frame(raw, kernel, key):
    if (type(raw) is not bytes or len(raw) > 1 << 20 or len(raw) != 16 + len(kernel)
            or struct.unpack_from('<8sQ', raw) != (PROFILES[key].magic, len(kernel))
            or digest(kernel) != IMAGES[key] or raw[16:] != kernel):
        raise ValueError('native filter image or frame differs from selected role')


class ApplicationBuild(ReleasePack):
    """Shared candidate admission, isolated diagnostics and publication custody."""

    def __init__(self, key, manifest, pin, compiler, cold, sources):
        selection = _native_selection(manifest, pin, compiler, cold, sources)
        if 'source_envelope' not in selection or 'runtime_manifest' not in selection:
            raise ValueError('native filter construction requires a v3 source builder')
        super().__init__(key, selection, sources)
        self.options = {'source_builder_manifest': manifest, 'source_builder_manifest_sha256': pin}
        self.compiler, self.cold, self.sources = compiler, cold, sources
        self.phase = 'admission'
        self.files, self.manifests, self.evidence = {}, {}, {}

    def _run(self, output, label, binary, data, *, batch=False):
        self.phase = label
        with (self.directory / (label + '.stdin.bin')).open('xb') as stream:
            stream.write(data)
        return super()._run(output, label, binary, data, batch=batch)

    def _candidate(self, output, compiler, cold, pins, role, prefix):
        self.phase = role
        name, protocol = CANDIDATES[role]
        target = output / prefix
        if prefix:
            target.mkdir(mode=0o700)
        with tempfile.TemporaryDirectory(dir=output, prefix='.candidate-') as temporary:
            stage = Path(temporary) / 'application'
            try:
                if role == 'core-admission':
                    from tools.build_hia_core_admission import build as build_owner
                    manifest = build_owner(stage, compiler, cold, **self.options)
                else:
                    manifest = build_candidate(stage, compiler, cold, candidate=role, **self.options)
                raw = manifest.read_bytes()
                path = protocol + '.image.bin'
                image = (stage / path).read_bytes()
                expected = {'schema': 'hepta.hia.' + protocol + '-native.v' + protocol_version(role),
                            'image_path': path, 'image_sha256': IMAGES[role],
                            'compiler_sha256': digest(self.compiler),
                            'source_sha256': digest(pins[BOOTSTRAP / (name + '.hepta')])}
                verify(raw, expected)
                report = (stage / 'build.json').read_bytes()
                data = _decode(report)
                if (data['manifest'] != expected or digest(image) != expected['image_sha256']
                        or data['source_builder_manifest_sha256'] != self.options['source_builder_manifest_sha256']
                        or data['cold_report_sha256'] != digest(self.cold) or data['source_manifest'] != self.sources
                        or data['python_compile_or_manifest_fallback'] is not False
                        or data['native_compile_receipt'] != _decode((stage / 'native-source-builder/receipt.json').read_bytes())
                        or (stage / 'native-source-builder/manifest/stdout.bin').read_bytes() != raw):
                    raise ValueError('native filter candidate build differs')
            finally:
                # Preserve the raw diagnostic directories even if a later stage fails.
                for folder in ('native-source-builder', 'native-runtime-manifest'):
                    if (stage / folder).is_dir():
                        (stage / folder).rename(target / folder)
                        for item in (target / folder).rglob('*'):
                            if item.is_file():
                                self.evidence[item] = digest(item.read_bytes())
        self.manifests[role] = expected
        self.files.update({prefix + path: image, prefix + 'build.json': report, prefix + 'manifest.json': raw})
        return image

    def publish(self, output, path, pins, proof):
        def check():
            self.check()
            if (any(p.read_bytes() != v for p, v in pins.items()) or current_sources() != self.sources
                    or (self.directory / 'receipt.json').read_bytes() != encode(proof)
                    or any(digest(p.read_bytes()) != value for p, value in self.evidence.items())
                    or (path is not None and path.exists() and stat.S_IMODE(path.stat().st_mode) != 0o700)):
                raise ValueError('native filter build custody changed')
            for row in self.commands:
                name = row['label']
                if (digest((self.directory / (name + '.stdin.bin')).read_bytes()) != row['input_sha256']
                        or digest((self.directory / name / 'stdout.bin').read_bytes()) != row['output_sha256']
                        or (self.directory / name / 'stderr.bin').read_bytes()):
                    raise ValueError('native filter command evidence changed')

        _publish(output, self.files, check, executable=path.name if path is not None else None)


class FilterBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def __init__(self, key, manifest, pin, compiler, cold, sources):
        self.profile = p = PROFILES[key]
        self.packer_profiles = {key: (b'P' + p.tag, b'F' + p.tag, p.command, p.executable)}
        self.payload_counts = {key: 1}
        super().__init__(key, manifest, pin, compiler, cold, sources)

    def _run(self, output, label, binary, data, *, batch=False):
        result = super()._run(output, label, binary, data, batch=batch)
        if label == 'frame':
            check_frame(result, self.kernel, self.kind)
            self.frame = result
        return result

    def _applications(self, output, compiler, cold, pins, source):
        if self.profile.flat_path is None:
            agent = self.kind == 'agent-slice'
            self.kernel = self._candidate(output, compiler, cold, pins, self.kind, '' if agent else 'elf-linker/')
            flat = self._candidate(output, compiler, cold, pins, 'native-filter',
                                   'filter/' if agent else 'native-filter/')
        else:
            self.kernel = self._candidate(output, compiler, cold, pins, self.kind, 'kernel/')
            self.phase = 'packer-source'
            inputs = {'cli': source}
            wire, self.envelopes['packer'] = form(self.selection, output, 'P', inputs)
            raw = self._run(output, 'packer', self.selection['image'], wire, batch=True)
            flat = _images(raw, inputs)['cli']
            self.files[self.profile.flat_path] = flat
            self.compilation = {'schema': 'hepta.hia.filter-packer-native-source.v1',
                                'input_sha256': digest(source), 'produced_sha256': digest(flat),
                                'produced_bytes': len(flat), 'command': self.commands[0]}
        if digest(flat) != self.profile.image:
            raise ValueError('native flat filter packer differs')

    def build(self, output, compiler, cold, pins, record):
        source = pins[BOOTSTRAP / (self.profile.packer + '.hepta')]
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            self._applications(output, compiler, cold, pins, source)
            proof, executable = self.pack(output, source, (self.kernel,))
            inspection = inspect_executable(executable)
            if self.profile.flat_path is None:
                report = record(inspection, proof, self.manifests, self.frame)
            else:
                report = record(inspection, proof, executable, self.kernel, self.compilation)
            report.update(source_builder_manifest_sha256=self.options['source_builder_manifest_sha256'],
                          source_builder_image_sha256=digest(self.selection['image']),
                          python_compile_or_pack_fallback=False)
            self.files[self.profile.name] = executable
            path = output / self.profile.name
            agent = self.kind == 'agent-slice'
            self.files['filter-build.json' if agent else 'build.json'] = encode(report)
            if agent:
                # The historical API returns this manifest, so publish it last.
                self.files['manifest.json'] = self.files.pop('manifest.json')
            self.phase = 'publication'

            self.publish(output, path, pins, proof)
            return output / 'manifest.json' if agent else path
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'schema': 'hepta.hia.filter-native-failure.v1', 'status': 'FAILED',
                                     'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise


def build_filter(key, output, compiler, cold, pins, sources, manifest, pin, record):
    native = FilterBuild(key, manifest, pin, pins[compiler], pins[cold], sources)
    return native.build(output, compiler, cold, pins, record)
