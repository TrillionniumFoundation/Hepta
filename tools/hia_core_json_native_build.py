"""Explicit HIA Core JSON CLI construction with the existing classic admission contract."""
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import struct
import tempfile

from hepta.hia_program_selfhost import SOURCE_FILES, _decode, manifest_value
from tools.build_hia_cli_native import _native_selection
from tools.build_hia_json_preflight import current_sources
from tools.build_hia_machine_encoding import _publish
from tools.hia_candidate_native_build import IMAGES
from tools.hia_release_native_pack import ReleasePack, _images
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.hia_source_envelope import form
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = 'examples/hia_bootstrap/core_json_build.hepta'
COMMAND = '637fe512121b8e5d2ce2d9c012dcf647f29693b157c81e126111cbd9e56059af'
PACK_COMMAND = '2ccf5b3e584a27fded581e61284cf9bc25cdfa65be0202eaed16568fee3945f3'
PACK_IMAGE = 'c54836ddf191e8fbcfafa546c308321b7b7db6aecd6219cdaaddbbd670752b47'
PROFILES = {
    'flat': (0, '67043bc1e8da9f67e42ac0ce869f49bcdaccef3e59c1342773b93c6c17cfc674'),
    'elf': (1, '66425974d6e689a5d47ea09760df03566120691117dc2e3f73b9c691bd352245'),
    'exec': (2, '27dc09dc8d3a1e4fe10141efc8dba1d7d52974647efcf967c3f832732dcdc8b3'),
}


def digest(raw):
    return sha256(raw).hexdigest()


def diagnostic(record):
    return (json.dumps(record, sort_keys=True, indent=2) + '\n').encode()


def check_frame(raw, frontend, compiler, profile):
    if (type(raw) is not bytes or not frontend or not compiler or len(raw) > 1 << 20
            or len(raw) != 32 + len(frontend) + len(compiler)
            or struct.unpack_from('<8s3Q', raw) != (b'HIAJCLI1', len(frontend), len(compiler), PROFILES[profile][0])
            or not raw.startswith(frontend, 32) or not raw.endswith(compiler)):
        raise ValueError('native Core JSON pack frame differs')


def verify_selection(raw, expected):
    """Use the runtime parser, then check exact field order, separators and spelling."""
    if type(raw) is not bytes or not 0 < len(raw) <= 16384 or _decode(raw) != expected:
        raise ValueError('native compiler selection differs')
    lines = raw.split(b'\n')
    if (len(lines) != len(expected) + len(SOURCE_FILES) + 4 or lines[0] != b'{'
            or lines[-2:] != [b'}', b'']):
        raise ValueError('native compiler selection framing differs')
    rows = iter(lines[1:-2])
    for index, key in enumerate(sorted(expected)):
        row = next(rows)
        if key == 'source_sha256':
            if row != b'  "source_sha256": {':
                raise ValueError('selection source object differs')
            for i, name in enumerate(sorted(SOURCE_FILES)):
                match = re.fullmatch(rb'    "([A-Za-z0-9._/]+)": "([0-9a-f]{64})"(,?)', next(rows))
                if (not match or match[1] != name.encode() or bool(match[3]) != (i + 1 < len(SOURCE_FILES))):
                    raise ValueError('selection source row differs')
            if next(rows) != b'  },':
                raise ValueError('selection source terminator differs')
        elif key == 'executable_bytes':
            if row != b'  "executable_bytes": ' + str(expected[key]).encode() + b',':
                raise ValueError('selection executable extent differs')
        else:
            match = re.fullmatch(rb'  "([a-z0-9_]+)": "([A-Za-z0-9._-]+)"(,?)', row)
            if not match or match[1] != key.encode() or bool(match[3]) != (index + 1 < len(expected)):
                raise ValueError('selection field differs')


class CoreJsonBuild(ReleasePack):
    framing_source = PROGRAM
    framing_image = COMMAND

    def __init__(self, profile, manifest, pin, compiler, cold, sources):
        self.profile = profile
        tag, product = PROFILES[profile]
        self.packer_profiles = {profile: (b'P', b'F' + bytes([tag]), PACK_COMMAND, product)}
        self.payload_counts = {profile: 2}
        selection = _native_selection(manifest, pin, compiler, cold, sources)
        if 'source_envelope' not in selection or 'runtime_manifest' not in selection:
            raise ValueError('native Core JSON CLI construction requires a v3 source builder')
        super().__init__(profile, selection, sources)
        self.options = {'source_builder_manifest': manifest, 'source_builder_manifest_sha256': pin}
        self.compiler, self.cold, self.sources = compiler, cold, sources
        self.phase = 'admission'

    def _run(self, output, label, binary, data, *, batch=False):
        self.phase = label
        with (self.directory / (label + '.stdin.bin')).open('xb') as stream:
            stream.write(data)
        result = super()._run(output, label, binary, data, batch=batch)
        if label == 'frame':
            check_frame(result, self.frontend, self.compiler, self.profile)
            self.frame = result
            self.command = binary
        return result

    def _frontend(self, output, compiler, cold, original, build_frontend):
        self.phase = 'frontend'
        target = output / 'frontend'
        target.mkdir(mode=0o700)
        # Retain diagnostic directories. Only the verified outer publication
        # may create the three consumable frontend paths.
        with tempfile.TemporaryDirectory(dir=output, prefix='.frontend-') as temporary:
            stage = Path(temporary) / 'frontend'
            try:
                manifest = build_frontend(stage, compiler, cold, candidate='core-frontend', **self.options)
                raw = manifest.read_bytes()
                name = 'core-json-frontend.image.bin'
                self.frontend = (stage / name).read_bytes()
                expected = {'schema': 'hepta.hia.core-json-frontend-native.v1', 'image_path': name,
                            'image_sha256': IMAGES['core-frontend'], 'compiler_sha256': digest(self.compiler),
                            'source_sha256': digest(original)}
                verify(raw, expected)
                report = (stage / 'build.json').read_bytes()
                data = _decode(report)
                if (data['manifest'] != expected or digest(self.frontend) != expected['image_sha256']
                        or data['source_builder_manifest_sha256'] != self.options['source_builder_manifest_sha256']
                        or data['cold_report_sha256'] != digest(self.cold) or data['source_manifest'] != self.sources
                        or data['python_compile_or_manifest_fallback'] is not False
                        or data['native_compile_receipt'] != _decode((stage / 'native-source-builder/receipt.json').read_bytes())
                        or (stage / 'native-source-builder/manifest/stdout.bin').read_bytes() != raw):
                    raise ValueError('native Core JSON frontend build differs')
            finally:
                for folder in ('native-source-builder', 'native-runtime-manifest'):
                    if (stage / folder).is_dir():
                        (stage / folder).rename(target / folder)
        self.frontend_evidence = {p: digest(p.read_bytes()) for p in target.rglob('*') if p.is_file()}
        return {'frontend/' + name: self.frontend, 'frontend/build.json': report, 'frontend/manifest.json': raw}

    def _selection(self, output, executable):
        self.phase = 'selection'
        sources = {}
        for name in sorted(SOURCE_FILES):
            data = (ROOT / name).read_bytes()
            if digest(data) != self.sources.get(name):
                raise ValueError('compiler selection source changed')
            sources[name] = data
        with RuntimeManifest(output, self.selection) as runtime:
            self.runtime = runtime
            records = [('cold', self.cold), ('compiler', self.compiler), ('executable', executable),
                       ('frontend', self.frontend), ('packer', self.packer)]
            records.extend(('source-' + str(i), data) for i, data in enumerate(sources.values()))
            hashes = b''.join(runtime.digest(name, raw) for name, raw in records)
            wire = self._run(output, 'selection', self.command, b'M' + hashes + executable)
            with tempfile.TemporaryDirectory(dir=output, prefix='.verify-') as directory:
                path = Path(directory) / 'hia-core-json'
                path.write_bytes(executable)
                value = manifest_value(path, compiler_sha256=digest(self.compiler),
                                       frontend_sha256=digest(self.frontend), packer_sha256=digest(self.packer),
                                       cold_report_sha256=digest(self.cold),
                                       source_sha256={name: self.sources[name] for name in SOURCE_FILES})
            verify_selection(wire, value)
        return wire

    def build(self, output, compiler, cold, packer_source, frontend_source, build_frontend, build_record):
        output.mkdir(mode=0o700)
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        try:
            files = self._frontend(output, compiler, cold, frontend_source, build_frontend)
            self.phase = 'packer-source'
            inputs = {'cli': packer_source}
            wire, self.envelopes['packer'] = form(self.selection, output, 'P', inputs)
            raw = self._run(output, 'packer', self.selection['image'], wire, batch=True)
            self.packer = _images(raw, inputs)['cli']
            if digest(self.packer) != PACK_IMAGE:
                raise ValueError('native Core JSON packer image differs')
            compilation = {'schema': 'hepta.hia.core-json-packer-native-source.v1',
                           'input_sha256': digest(packer_source), 'produced_sha256': PACK_IMAGE,
                           'produced_bytes': len(self.packer), 'command': self.commands[0]}
            proof, executable = self.pack(output, packer_source, (self.frontend, self.compiler))
            inspection = inspect_executable(executable)
            # Freeze the pack-command record before the optional selection operation.
            self.commands = list(self.commands)
            report = build_record(self.profile, inspection, self.compiler, self.frontend, frontend_source,
                                  packer_source, self.packer, self.cold, self.frame, compilation, proof)
            report.update(source_builder_manifest_sha256=self.options['source_builder_manifest_sha256'],
                          source_builder_image_sha256=digest(self.selection['image']),
                          python_compile_or_pack_fallback=False)
            files['native-packer.image.bin'] = self.packer
            files['hia-core-json'] = executable
            if self.profile == 'elf':
                selection = self._selection(output, executable)
                report.update(native_selection_command=self.commands[-1],
                              native_selection_digests=self.runtime.receipt, compiler_manifest_sha256=digest(selection))
            files['build.json'] = diagnostic(report)
            if self.profile == 'elf':
                files['compiler-manifest.json'] = selection
            self.phase = 'publication'
            path = output / 'hia-core-json'

            def check():
                self.check()
                if self.profile == 'elf':
                    self.runtime.recheck()
                if (compiler.read_bytes() != self.compiler or cold.read_bytes() != self.cold
                        or current_sources() != self.sources
                        or (self.directory / 'receipt.json').read_bytes() != diagnostic(proof)
                        or any(digest(p.read_bytes()) != value for p, value in self.frontend_evidence.items())
                        or (path.exists() and stat.S_IMODE(path.stat().st_mode) != 0o700)):
                    raise ValueError('native Core JSON CLI custody changed')
                for row in self.commands:
                    name = row['label']
                    if (digest((self.directory / (name + '.stdin.bin')).read_bytes()) != row['input_sha256']
                            or digest((self.directory / name / 'stdout.bin').read_bytes()) != row['output_sha256']
                            or (self.directory / name / 'stderr.bin').read_bytes()):
                        raise ValueError('native Core JSON CLI command evidence changed')

            _publish(output, files, check, executable=path.name)
            return path
        except BaseException as error:
            with (output / 'failure.json').open('xb') as stream:
                stream.write(diagnostic({'schema': 'hepta.hia.core-json-native-failure.v1', 'status': 'FAILED',
                                         'phase': self.phase, 'error_type': type(error).__name__,
                                         'commands': self.commands, 'envelopes': self.envelopes}))
            raise
