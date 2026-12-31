"""Compile a selected cold candidate and render its original runtime manifest with HIA."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess

from hepta.hia_program_selfhost import _sealed_executable
from tools.build_hia_cli_native import _native_selection, _recheck_native_selection
from tools.build_hia_json_preflight import CANDIDATES, CANDIDATE_ROLES, protocol_version
from tools.hia_release_native_pack import _images
from tools.hia_runtime_manifest import RuntimeManifest, verify
from tools.hia_source_build_bootstrap import LIMIT
from tools.hia_source_envelope import _verify
from tools.qualify_hia_selfhost_cli import inspect_executable

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = 'examples/hia_bootstrap/candidate_build.hepta'
COMMAND = '1a9ef5fafe2db91c6f1c3b0f59f9f8155b2641b763992f1ddf2937fa9b30c462'
# Pinned from actual builds with the reviewed executable compiler.
# Complete matching cold-source admission remains mandatory below.
IMAGES = {
    'agent-journal': '533835c516fe9f2ac4c3efd785cf16f50ac5f4672dbb2c3d5f4e937b7a820000',
    'agent-slice': 'a57d3f5de9138006e181352bd958720537e3f3a33e21171aa369e2c78676ff8f',
    'agent-snapshot': 'd7205e4605cdb747ebcdeb1ec036772b1ba273734cc699a7e9c6e43a0a533c7b',
    'agent-snapshot-json': '618515da56ca296f4eb1a64e5488b39391fa75c9885d3f4c3caca856f959691b',
    'arm64-encoding': 'e86a4caefdd31d342f9bad23454106faed815087417a86ef6ca310e6e59841e4',
    'arm64-object-container': 'cc24ee7f349f78eb41582c9ccabb6ee2e77bcf155d9d92be381522ef87979080',
    'arm64-scalar-lowering': 'c6f7831ae7b306e15630e30891d8ca3cad024c0328572691c46ddf027f476854',
    'arm64-scalar-packet': 'd0b6c87702da7cbaee53edae29916fb0f8918d9bf6adea024ab32482d61b4cae',
    'assembly-core': 'bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323',
    'assembly-renderer': 'dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90',
    'borrowed-cfg-module-frontend': '851a5d9569b4029d340fda8b4b441d5ca09f754761ff51ea008fa65a276de627',
    'borrowed-cfg-module-linker': '3bdc14fc42dba3e2ac19a6e4b55c76dc11673a4d790e00f894f660671a6ef51c',
    'borrowed-cfg-module-object': '7d5053791f6e1958d754923a82177f16569d35f5a8c3d6cf3657736c5110ec42',
    'borrowed-module-frontend': '9e2f907bce4cf4c805629fb19217462c55e1b532436739de9bb10c1cd7758200',
    'borrowed-module-linker': '58f322803c83c9563f57b4f6fbb4b8fd15cb09f52493f8f9238d7d6d9b4f85e0',
    'borrowed-module-object': '6e481eefd6e8e5929049b46bcbe740cc8517f5d0ad3b6793cb161b2bae699970',
    'borrowed-write-module-frontend': 'd15806001c38e133a1df83a4f30d7e929a1e5dfce2cc93c00f914e2cf90a988a',
    'borrowed-write-module-linker': 'ebfa82a759024214277ef9fe7b13f48b16c748f185d19457470b588f4fb0966d',
    'borrowed-write-module-object': '4a305e0625e504d657bc97aca53ff2c2ec1eb050ba46ce14a475be4e7ebb9c2a',
    'candidate-budget': '7638560433448e6221566c3c9b8eabc58242ea71cdfe2bddc5b320f09977112f',
    'canonical': '0a2c866118d04b41448ecc4558f1f8636c19c0557d9bc9449bc3ece9ef721a7e',
    'capability-renaming': '21b2f43bbe4880495e6ca92c9e4c4836e1b829e31e3a219d53340cea7158db45',
    'composite-constructor-owner': '6569fefd9095d69fc53bcdf67f39b19ac34ed95498febab61e659599737e7cb6',
    'composite-constructor-render': 'f5c1e60b28581cfd117094e7242c009472108a89d4ab32160686c68b07727ffa',
    'composite-function-admit': 'ccae26e46d2a39e623dd17fd8f1171f8ebc28b279e03bec42c27bc90008c5694',
    'composite-function-advanced': '533e67a0416c9d020e3e61fdde08f54211382fb413ab1ad49aceda434c7b560c',
    'composite-function-records': 'b03a34e271ccf0033e0b03c803626cc60077d72afa028c3ded59b42b44269860',
    'composite-function-render': 'b99084b434d181194a94f791a9a85005bdb92c5d5164579bd1f46e9de7315bf5',
    'composite-function-terms': 'f81b1ec3038578a0e14fa6db3e7acf8a1667546552bd4a09b221aa38785e2c48',
    'composite-outer-owner': 'c49502758cf5017263842dc373a64177a59afba6b338019bcc1af333e22c667f',
    'composite-outer-render': 'da0e47c305302f06bba0b1cafd3465e894d697055e96a817626fc8243b1819c3',
    'composite-types': 'bcae74eaf33346255d21bdd4173630a605e7be47c1fb05f24b2feee41f534ebb',
    'core-admission': '7e8072b4f414c518d22f4f4aec992f0fe91807e1d51e69da63b57b4af7828322',
    'core-frontend': 'd4aadf3c6639cdf9b1d77a314c70b15deb9073b9da3692b2d332157a769792ef',
    'core-module-graph': 'b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8',
    'core-workspace-facts': 'ffdf4ef8915fc1fd796550ce802626998ad62b3fae51a5064fbc632d965a96cf',
    'core-workspace-json': 'b1e1660c8ef9095d6e3797f43fffc8af14d19d354bb24bf8b7ffe1c4bd465dcc',
    'core-workspace-materialize': 'ec5067ade51ea17b10acae37b9a83afb87d65fb60df822cbd15da5e395df0152',
    'decode': '8f07d4efaf2c7a7d196916949a8c0a29fe03304dc25a2238fb2e259ec484388c',
    'decode-positions': '7285683404c900577f41640a1e98be9e76647c8fd1caefe1be6f23e9e140564c',
    'elf-linker': '86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca',
    'execution-budget': 'aed38392f7ace064342884dcd9b9c4fe21a5267ccaf8108d96e9296a9a949826',
    'function-shape': 'ebac18767e37c3672285637fc1fe8c91a4663fee2ca91fcd33ef4a7f220554aa',
    'instruction-policy': '1901fead85836e730ac074fd3350ca0772eb88807660f8870abc52569163e841',
    'machine-encoding': '3771c6f4674d24348bf135a631deadd49554cbca755d11d0a052f2585246ad20',
    'machine-plan': '2d5d01ef2a9c9229db2f6c49e605a2689988a3c862d088c3ff477bc9277543fe',
    'native-filter': '7339de36771677f5bfc30309a147ca95ca81590184a898938c4a17d3127c81f7',
    'preflight': '148d024050ab124f15917a4afbf8caeebd60f781011b91e44ef09f70aa40d23a',
    'program-shape': '8ee906c3a37dea37f569eb11ad0537c7bcae78161419997705a3327e931c3269',
    'retirement-state': '4f1bb39cbb9b63460b2a3b3d954297e7ad0938825b14727428b72a65c784bc94',
    'scalar-helper-module-frontend': '152f719b05caf6f5913d06d6773a3d96f92161816b7c7eb82bbc1fbe434aa4c7',
    'scalar-helper-module-object': '4894a120d1f87993a6ef515ca9534c8409d16bf61cc7c5185387fbafc5173af9',
    'scalar-module-object': '8a36bdeba428d6a42627ae0cc1d460203066183fbe9bf5e70ff5e731a8b41f2e',
    'task-helpers': 'f41d75f26c82bda3b71d8340339cf3f442a73759c24619f39d24cbf8ccfccd8f',
    'worker-request': 'c4f14ee85785990e52909a43e5426ccae9c048f1dc336a3e24d431ec255b5f2a',
}


def digest(raw):
    return sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2) + '\n').encode()


def member(raw, source, name, count):
    """Check the unique source row and the exact bounded image row before use."""
    label = (name + '.hepta').encode()
    pos = 48 + len(label) + len(source)
    if (type(raw) is not bytes or not 0 < len(source) <= LIMIT or not pos <= len(raw) <= 64 << 20
            or count not in (1, 2)
            or struct.unpack_from('<8s5Q', raw) != (b'HIAREL01', count, 0, len(label), 0o400, len(source))
            or not raw.startswith(label, 48) or not raw.startswith(source, 48 + len(label))):
        raise ValueError('candidate source package or echo differs')
    if count == 1:
        if len(raw) != pos:
            raise ValueError('trailing candidate source data')
        return
    label += b'.bin'
    size = len(raw) - pos - 24 - len(label)
    if (not 0 < size <= LIMIT or struct.unpack_from('<3Q', raw, pos) != (len(label), 0o400, size)
            or not raw.startswith(label, pos + 24)):
        raise ValueError('candidate image envelope differs')
    return raw[-size:]


class CandidateBuild:
    def __init__(self, candidate, manifest, pin, compiler, cold, sources):
        self.selection = _native_selection(manifest, pin, compiler, cold, sources)
        if 'runtime_manifest' not in self.selection or 'source_envelope' not in self.selection:
            raise ValueError('native candidate construction requires a v3 source builder')
        self.program = (ROOT / PROGRAM).read_bytes()
        if digest(self.program) != sources.get(PROGRAM) or candidate not in IMAGES:
            raise ValueError('candidate command outside current admission')
        self.candidate = candidate
        self.tag = bytes([CANDIDATE_ROLES[candidate]])
        self.commands = []
        self.receipt = {
            'schema': 'hepta.hia.candidate-native-build.v1', 'status': 'FAILED',
            'candidate': candidate, 'role': self.tag[0], 'commands': self.commands,
            'compiler_sha256': digest(compiler), 'source_builder_manifest_sha256': pin,
            'source_builder_image_sha256': digest(self.selection['image']),
            'command_sha256': COMMAND, 'command_source_sha256': digest(self.program),
            'python_compile_or_manifest_fallback': False, 'hosted_checks_and_publication': True,
        }

    def _run(self, label, command, data, *, build=False):
        _recheck_native_selection(self.selection)
        limit = 64 << 20 if build else LIMIT
        if type(data) is not bytes or not 0 < len(data) <= limit:
            raise ValueError('candidate command input outside transport bound')
        folder = self.directory / label
        folder.mkdir(mode=0o700)
        row = {'label': label, 'operation': 'build' if build else 'standalone',
               'executable_sha256': digest(command), 'wall_limit_seconds': 20}
        self.commands.append(row)
        stdout = stderr = b''
        fd, row['kernel_seals'] = _sealed_executable(command)
        try:
            argv = ['/proc/self/fd/' + str(fd)] + (['build'] if build else [])
            result = subprocess.run(argv, input=data, timeout=20, cwd=folder, capture_output=True,
                                    env={'PATH': ''}, pass_fds=(fd,))
            stdout, stderr = result.stdout, result.stderr
            row['returncode'] = result.returncode
            if (type(result.returncode) is not int or result.returncode or stderr
                    or type(stdout) is not bytes or not 0 < len(stdout) <= limit):
                raise ValueError('candidate command failed at ' + label)
        except subprocess.TimeoutExpired as error:
            row['timed_out'] = True
            stdout, stderr = error.stdout or b'', error.stderr or b''
            raise
        finally:
            os.close(fd)
            for name, raw in (('stdin', data), ('stdout', stdout), ('stderr', stderr)):
                row[name] = {'bytes': len(raw), 'sha256': digest(raw)}
                with (folder / (name + '.bin')).open('xb') as stream:
                    stream.write(raw)
        _recheck_native_selection(self.selection)
        return stdout

    def _command(self):
        helper = self.selection['source_envelope']
        row = self._run('length', helper, b'L' + self.program)
        if (len(row) != 8 + len(self.program) or int.from_bytes(row[:8], 'little') != len(self.program)
                or row[8:] != self.program):
            raise ValueError('candidate command source record differs')
        wire = self._run('envelope', helper, b'P' + row)
        inputs = {'cli': self.program}
        _verify(wire, 'P', inputs)
        raw = self._run('command', self.selection['image'], wire, build=True)
        command = _images(raw, inputs)['cli']
        if digest(command) != COMMAND:
            raise ValueError('unreviewed candidate build command')
        inspect_executable(command)
        return command

    def construct(self, output, compiler, source):
        self.directory = output / 'native-source-builder'
        self.directory.mkdir(mode=0o700)
        try:
            name, protocol = CANDIDATES[self.candidate]
            command = self._command()
            package = self._run('source', command, b'W' + self.tag + source)
            member(package, source, name, 1)
            result = self._run('candidate', self.selection['image'], package, build=True)
            image = member(result, source, name, 2)
            if digest(image) != IMAGES[self.candidate]:
                raise ValueError('native candidate differs from the reviewed compiler result')
            with RuntimeManifest(output, self.selection) as runtime:
                self.runtime = runtime
                request = (b'M' + self.tag + runtime.digest('compiler', compiler)
                           + runtime.digest('image', image) + runtime.digest('source', source))
                self.wire = self._run('manifest', command, request)
                expected = {'schema': 'hepta.hia.' + protocol + '-native.v' + protocol_version(self.candidate),
                            'image_path': protocol + '.image.bin', 'image_sha256': digest(image),
                            'source_sha256': digest(source), 'compiler_sha256': digest(compiler)}
                verify(self.wire, expected)
            self.receipt.update(status='VERIFIED_BEFORE_PUBLICATION', produced_sha256=digest(image),
                                produced_bytes=len(image), input_sha256=digest(source), input_bytes=len(source),
                                manifest_sha256=digest(self.wire), runtime_digest_receipt=runtime.receipt)
            return image
        except BaseException as error:
            self.receipt['error_type'] = type(error).__name__
            raise
        finally:
            self.captured = encode(self.receipt)
            with (self.directory / 'receipt.json').open('xb') as stream:
                stream.write(self.captured)

    def publish(self, output, image, report, recheck):
        from tools.build_hia_machine_encoding import _publish
        manifest = report['manifest']
        verify(self.wire, manifest)

        def check():
            _recheck_native_selection(self.selection)
            self.runtime.recheck()
            if ((ROOT / PROGRAM).read_bytes() != self.program
                    or (self.directory / 'receipt.json').read_bytes() != self.captured):
                raise ValueError('candidate command source or receipt changed')
            for row in self.commands:
                for name in ('stdin', 'stdout', 'stderr'):
                    raw = (self.directory / row['label'] / (name + '.bin')).read_bytes()
                    if row[name] != {'bytes': len(raw), 'sha256': digest(raw)}:
                        raise ValueError('candidate command evidence changed')
            recheck()

        files = {manifest['image_path']: image, 'build.json': encode(report), 'manifest.json': self.wire}
        _publish(output, files, check)
