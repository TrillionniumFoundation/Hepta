"""Opt-in scalar leaf producer compilation, source delivery and manifests through sealed HIA."""
from contextlib import ExitStack
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import tempfile

from hepta import hia_scalar_leaf_native as first, hia_scalar_leaf_immediates_native as second
from hepta.hia_program_selfhost import _decode, _read
from tools.build_hia_json_preflight import current_sources
from tools.hia_candidate_native_build import encode
from tools.hia_filter_native_build import ApplicationBuild
from tools.hia_release_native_pack import ROOT, digest, _images
from tools.hia_runtime_manifest import RuntimeManifest
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

PROGRAM = 'examples/hia_bootstrap/leaf_build.hepta'
COMMAND = '7be826ee4fb328311ab9e67e3991d54c6f648e91a42698eac1ecae9a5b8f3bb5'
MANIFEST = 'producer-manifest.json'


@dataclass(frozen=True)
class Profile:
    owner: object
    module: str
    prefix: str
    image: str
    executable: str


# Independent outputs of both original builds with the qualified compiler.
PROFILES = {
    1: Profile(first, 'scalar_leaf_native', 'leaf-producer-',
               'f7b6a48d979648f0604a5e3f062ba37c315081ef89b5e943c28f15799f5c68b9',
               '991d430833b13b4eae4278d27f2d321ae2d08b4bb977deef8020fea9a9567e29'),
    2: Profile(second, 'scalar_leaf_immediates_native', 'leaf-v2-producer-',
               'a0648e766ff27aa3a329e55f66e7da45e58f2c6a285cd63015db1862601ac766',
               '221ad187ee244ff12d28c8738b5117f05cc24455e7f671de6f91c96b461f654f'),
}


def check_profile(source, standalone, module):
    before = b'v8 ' + module.encode() + b'\n'
    prefix = b'hia-asm.v1 hepta.hia.program.'
    if (type(source) is not bytes or source.count(before) != 1 or not source.startswith(prefix + before)
            or type(standalone) is not bytes or not standalone.startswith(prefix + b'v8 selfhost_exec\n')
            or standalone.split(b'\n', 1)[1] != source.split(b'\n', 1)[1]):
        raise ValueError('native leaf source delivery profile or body changed')


def verify_manifest(raw, expected):
    """Check the exact two-level ASCII protocol before accepting an operator pin."""
    if type(raw) is not bytes or not 0 < len(raw) <= first.MAX_MANIFEST_BYTES or _decode(raw) != expected:
        raise ValueError('HIA leaf manifest differs from the admitted producer')
    lines = iter(raw.split(b'\n'))

    def match(line):
        if next(lines, None) != line.encode('ascii'):
            raise ValueError('native leaf manifest serialization differs')

    def fields(values, indent):
        match(indent + '{')
        members = sorted(values)
        for i, key in enumerate(members):
            value = values[key]
            prefix = indent + '  "' + key + '": '
            suffix = ',' if i < len(members)-1 else ''
            if key == 'source_sha256':
                match(prefix + '{')
                names = sorted(value)
                for j, name in enumerate(names):
                    comma = ',' if j < len(names)-1 else ''
                    match('    "' + name + '": "' + value[name] + '"' + comma)
                match('  }' + suffix)
            else:
                scalar = str(value) if type(value) is int else '"' + value + '"'
                match(prefix + scalar + suffix)
        match(indent + '}')

    fields(expected, '')
    if list(lines) != [b'']:
        raise ValueError('trailing native leaf manifest bytes')


def publish(output, files, executable, owner, expected, recheck):
    """Verify both single-link selections, before staging links and after removing them."""
    from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link

    key = digest(files[MANIFEST])
    with tempfile.TemporaryDirectory(dir=output, prefix='.leaf-') as temp, ExitStack() as stack:
        folder = Path(temp)
        stages = []
        published = []
        for name, raw in files.items():
            stage = folder / name
            with stage.open('xb') as stream:
                stream.write(raw)
            if name == executable:
                stage.chmod(0o500)
            # Hold the inode across the single-link checks and any rollback.
            fd = stack.enter_context(stage.open('rb')).fileno()
            stages.append((stage, output / name, raw, fd))
        value = owner.producer_manifest_value(folder / executable, **expected)
        verify_manifest(files[MANIFEST], value)
        owner._Selection(folder / MANIFEST, key).check()
        recheck()
        try:
            for stage, dest, raw, fd in stages:
                publish_verified(stage, dest, raw)
                published.append((stage, dest, raw, fd))
            recheck()
            for stage, dest, raw, fd in published:
                verify_published(stage, dest, raw)
                if not os.path.samestat(stage.lstat(), os.fstat(fd)):
                    raise ValueError('native leaf staging inode changed')
                stage.unlink()
            owner._Selection(output / MANIFEST, key).check()
            recheck()
            for _, dest, raw, fd in published:
                if (_read(dest, len(raw)).raw != raw or not os.path.samestat(dest.lstat(), os.fstat(fd))
                        or dest.name == executable and stat.S_IMODE(dest.lstat().st_mode) != 0o500):
                    raise ValueError('published native leaf selection changed')
        except BaseException:
            for stage, dest, _, fd in reversed(published):
                try:
                    current = os.fstat(fd)
                    if not os.path.samestat(dest.lstat(), current):
                        continue
                    # Recreate only our private comparison link if it was removed for _Selection.
                    if not stage.exists():
                        os.link(dest, stage, follow_symlinks=False)
                    if os.path.samestat(stage.lstat(), current):
                        withdraw_own_link(stage, dest)
                except FileNotFoundError:
                    pass
            raise


class LeafBuild(ApplicationBuild):
    framing_source = PROGRAM
    framing_image = COMMAND

    def _member(self, output, label, raw, expected):
        self.phase = label + '-source'
        members = {'cli': raw}
        wire, self.envelopes[label] = form(self.selection, output, 'P', members)
        result = self._run(output, label, self.selection['image'], wire, batch=True)
        item = _images(result, members)['cli']
        if digest(item) != expected:
            raise ValueError('unexpected native scalar leaf command or image ' + label)
        return item

    def build(self, output, compiler, cold, source, record):
        profile = PROFILES[self.kind]
        version = bytes([self.kind])
        names = sorted(profile.owner.SOURCE_FILES)
        paths = {name: (ROOT / name).read_bytes() for name in names}
        bindings = {name: self.sources[name] for name in names}
        if (paths['examples/hia_bootstrap/' + profile.module + '.hepta'] != source
                or any(digest(paths[name]) != bindings[name] for name in names)):
            raise ValueError('native leaf profile differs from admitted cold inputs')
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            command = self._member(output, 'command', self.helpers['release'], COMMAND)
            inspect_executable(command)
            standalone = self._run(output, 'profile', command, b'P' + version + source)
            check_profile(source, standalone, profile.module)
            image = self._member(output, 'flat', source, profile.image)
            executable = self._member(output, 'executable', standalone, profile.executable)
            inspection = inspect_executable(executable)
            with RuntimeManifest(output, self.selection) as runtime:
                self.phase = 'digests'
                digests = [runtime.digest(label, raw) for label, raw in (
                    ('cold', self.cold), ('compiler', self.compiler), ('executable', executable), ('image', image))]
                digests.extend(runtime.digest('source-' + str(i), paths[name]) for i, name in enumerate(names))
                raw = self._run(output, 'manifest', command, b'M' + version + b''.join(digests))
                if len(raw) > first.MAX_MANIFEST_BYTES:
                    raise ValueError('native leaf manifest exceeds the original profile')
            expected = {'compiler_sha256': digest(self.compiler), 'cold_report_sha256': digest(self.cold),
                        'source_sha256': bindings, 'image_sha256': profile.image}
            proof = {'schema': 'hepta.hia.native-leaf-build.v1', 'version': self.kind,
                     'source_builder_manifest_sha256': digest(self.selection['manifest']),
                     'source_builder_image_sha256': digest(self.selection['image']),
                     'commands': self.commands, 'source_envelopes': self.envelopes,
                     'runtime_digest_receipt': runtime.receipt, 'python_compiler_children_started': 0,
                     'hosted_profile_or_manifest_fallback': False, 'hosted_verification_and_publication': True}
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(encode(proof))
            report = record(raw, standalone, image, inspection, self.commands[2], self.commands[3])
            report['native_build_receipt'] = proof
            filename = profile.prefix + 'exec.elf'
            files = {profile.prefix + 'flat.image.bin': image, filename: executable,
                     'build.json': encode(report), MANIFEST: raw}
            self.phase = 'publication'

            def recheck():
                self.check()
                runtime.recheck()
                if (current_sources() != self.sources or compiler.read_bytes() != self.compiler
                        or cold.read_bytes() != self.cold or any((ROOT / k).read_bytes() != v for k, v in paths.items())
                        or (self.directory / 'receipt.json').read_bytes() != encode(proof)):
                    raise ValueError('native leaf build input or receipt changed')
                for row in self.commands:
                    name = row['label']
                    if (digest((self.directory / (name + '.stdin.bin')).read_bytes()) != row['input_sha256']
                            or digest((self.directory / name / 'stdout.bin').read_bytes()) != row['output_sha256']
                            or (self.directory / name / 'stderr.bin').read_bytes()):
                        raise ValueError('native leaf command evidence changed')

            publish(output, files, filename, profile.owner, expected, recheck)
            return output / MANIFEST
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(encode({'status': 'FAILED', 'phase': self.phase, 'error_type': type(error).__name__,
                                     'commands': self.commands, 'envelopes': self.envelopes}))
            raise
