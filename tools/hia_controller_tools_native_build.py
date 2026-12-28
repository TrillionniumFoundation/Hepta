"""Explicit HIA-native fixed point and zero-workspace controller packers.

Use the existing cold compiler and v3 source builder, with one independently
checked HIA ELF observer per invocation. The host still supervises children,
verifies the original adapter placement and owns publication.
"""
from pathlib import Path
import os
import stat
import struct
import subprocess
import tempfile

from hepta.hia_program_selfhost import _sealed_executable
from tools import hia_selfhost_native_observer as observer
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_candidate_native_build import encode
from tools.hia_release_native_pack import LIMIT, ROOT, digest
from tools.hia_source_build_bootstrap import FRAME
from tools.hia_workspace_native_build import BoundedTransport, COMPILER

PROGRAM = 'examples/hia_bootstrap/controller_tools_build.hepta'
COMMAND = '4ae12e672e87ee3f55c98747ba813004f38058947cb2517acdc73356c78275ca'
EMITTER = '69dcdd646e8847fdfab6c573d5c8357c88f8b032cee42e9dba87c3d897fe6be5'
OBSERVER = '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
IMAGES = {
    'subprocess': 'b806c256b5c597b0e06da18190e2a107a95360c4a9f73a5e2327e383f260eff4',
    'subprocess_packer': 'f76ff680fc1b047b4253c09579270c738378d7191f70a5a3f1de1df81e97ac2e',
    'release_install_policy': '3d454ee7adde3eb377061479365d248b1c957ba84eb5c6bfc24c7bb6ca780acb',
    'release_install_packer': 'ce016e950efd883de1c7471f43d2bce8c65ee463e6f351d00050f689b37957c5',
    'release_directory_policy': '5bfc813c5052bf023b0f3d72e7b92fca4e9d7c771b22dd2076a50939e5f95fc0',
    'release_directory_packer': 'b79450f7ec96547c23aa27cf8bf665f2f8fc6a3fb3fb96afb0b775615b5e09f7',
    'sha256_stream': '8d5827ea98ef546f19df2cd4c2a24ebcdd9a106a41e4ff24d40aafcb1f685ad0',
}
PRODUCTS = {
    'hia-subprocess': (b'S', '4cc876a9e05c5fee4a2020cc52a7dab58e0b76ad2ef40aefc07230cb9e42fb3b'),
    'hia-release': (b'I', '7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9'),
    'hia-directory-package-build': (b'D', 'e642b416977d3fa1872fa2ba202a4b9bd6f790f236f64c38b24ef30df0e38aa9'),
}


def check_frame(wire, magic, payloads):
    header = 8 * (1 + len(payloads))
    if (type(wire) is not bytes or len(wire) != header + sum(map(len, payloads))
            or struct.unpack_from('<' + 'Q' * (1 + len(payloads)), wire) != (magic, *map(len, payloads))
            or wire[header:] != b''.join(payloads)):
        raise ValueError('controller install frame differs')


def validate(receipt, raw, source, image, work, expected):
    size = receipt.get('core_u32')
    if (type(raw) is not bytes or len(raw) != LIMIT or type(size) is not int or not 0 < size <= LIMIT
            or receipt.get('status') != 'returned' or type(receipt.get('abi_status')) is not int
            or receipt['abi_status'] != 0 or receipt.get('source_unchanged') is not True
            or type(receipt.get('forbidden_compiler_modules_loaded')) is not list
            or receipt['forbidden_compiler_modules_loaded'] != []
            or receipt.get('input_sha256') != digest(source)
            or type(receipt.get('input_bytes')) is not int or receipt['input_bytes'] != len(source)
            or receipt.get('artifact_sha256') != digest(image) or receipt.get('format') != 'flat-x86-64'
            or receipt.get('runner_sha256') != OBSERVER or receipt.get('fresh_native_exec') is not True
            or receipt.get('successor_process_reuse') is not False
            or receipt.get('limits') != {'cpu_seconds': 10, 'address_bytes': 256 << 20, 'core_dumpable': False,
                                         'stack_bytes': 8 << 20, 'output_capacity': LIMIT, 'workspace_bytes': work}
            or type(receipt['limits']['workspace_bytes']) is not int
            or receipt.get('output_sha256') != digest(raw) or digest(raw[:size]) != expected
            or raw[size:] != b'\xa5' * (LIMIT - size)):
        raise ValueError('controller tool byte ABI or produced bytes differ')


class ObservedBuild(BoundedTransport):
    """Shared cold compiler and sealed HIA observation, before role-specific publication."""
    framing_source = PROGRAM
    framing_image = COMMAND

    def __init__(self, compiler, cold_report, manifest, pin, capture):
        self.capture = capture
        self.inputs = {p: capture(p) for p in (Path(compiler), Path(cold_report), observer.PACKER)}
        image, cold = (self.inputs[Path(p)][0] for p in (compiler, cold_report))
        sources = admit_cold_build(image, cold)
        if digest(image) != COMPILER:
            raise ValueError('unreviewed cold seed')
        super().__init__(self.build_kind, manifest, pin, image, cold, sources)

    def _emit(self, emitter):
        # Only this exact command accepts empty input. Keep the generic builder
        # minimum input length and all compiler wire limits unchanged.
        self.phase = 'emit-observer'
        name = self.phase
        folder = self.directory / name
        folder.mkdir(mode=0o700)
        (self.directory / (name + '.stdin.bin')).write_bytes(b'')
        fd, seals = _sealed_executable(emitter)
        try:
            p = subprocess.run(['/proc/self/fd/' + str(fd)], input=b'', cwd=folder, timeout=20,
                               capture_output=True, env={'PATH': ''}, pass_fds=(fd,))
        except subprocess.TimeoutExpired as error:
            (folder / 'stdout.bin').write_bytes(error.stdout or b'')
            (folder / 'stderr.bin').write_bytes(error.stderr or b'')
            raise
        finally:
            os.close(fd)
        (folder / 'stdout.bin').write_bytes(p.stdout)
        (folder / 'stderr.bin').write_bytes(p.stderr)
        if (type(p.returncode) is not int or p.returncode != 0 or p.stderr or type(p.stdout) is not bytes
                or digest(p.stdout) != OBSERVER or p.stdout != self.reference):
            raise ValueError('native HIA observer emission differs from VM')
        self.commands.append({'label': name, 'operation': 'standalone', 'kernel_seals': seals,
                              'wall_limit_seconds': 20, 'returncode': p.returncode,
                              'executable_sha256': digest(emitter), 'input_sha256': digest(b''),
                              'output_sha256': OBSERVER, 'output_bytes': len(p.stdout)})
        self.check()
        return folder / 'stdout.bin'

    def start(self, output, sources):
        self.directory = output / 'native-pack'
        self.directory.mkdir(mode=0o700)
        self.stage = self.directory / 'stage'
        self.stage.mkdir(mode=0o700)
        self.calls = []
        for name, raw in sources.items():
            if self.sources.get('examples/hia_bootstrap/' + name + '.hepta') != digest(raw):
                raise ValueError('build source absent from cold report: ' + name)
        self.phase = 'independent-observer'
        vm = observer.independent_reference()
        # This build starts from a previously admitted compiler. Record only
        # the chronology local to this run, never a fresh cold B0 assertion.
        del vm['before_B0']
        vm[self.reference_stage] = True
        self.reference = bytes(v for window in vm['vm_windows'] for v in window['result']['values'][1:])
        original = self.inputs[observer.PACKER][0]
        if (digest(self.reference) != OBSERVER or vm['expected_image_sha256'] != OBSERVER
                or vm['packer_source_sha256'] != digest(original)
                or self.sources.get(str(observer.PACKER.relative_to(ROOT))) != digest(original)):
            raise ValueError('native observer reference or source differs')
        self._store('observer-reference.json', encode(vm))
        helpers = self._compile(output, 'helpers', self.helpers)
        self.length, self.command = helpers['frame'], helpers['release']
        if digest(self.length) != FRAME or digest(self.command) != COMMAND:
            raise ValueError('unreviewed controller helper')
        source = self._run(output, 'profile', self.command, b'P' + original)
        if source != b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n' + original.split(b'\n', 1)[1]:
            raise ValueError('observer profile or body differs')
        self.observer = self._emit(self._flat(output, 'emitter', source, EMITTER))
        self.seed = self._store('admitted-compiler.bin', self.compiler)
        return {'schema': self.seed_schema, 'compiler_sha256': COMPILER,
                'cold_report_sha256': digest(self.cold), 'fresh_host_seed_created': False}

    def _store(self, name, raw):
        path = self.stage / name
        with path.open('xb') as stream:
            stream.write(raw)
        self.evidence[path] = digest(raw)
        return path

    def _observe(self, name, image, source, workspace, expected):
        self.phase = name
        raw = image.read_bytes()
        if digest(raw) != self.evidence[image] or digest(self.observer.read_bytes()) != OBSERVER:
            raise ValueError('compiler image or observer changed')
        receipt, output = observer.invoke(self.stage, name, self.observer, image, source, capacity=LIMIT,
                                          workspace_size=workspace, workspace_fill=0)
        validate(receipt, output, source, raw, workspace, expected)
        if raw != image.read_bytes():
            raise ValueError('compiler image changed during execution')
        for suffix in ('.input.bin', '.output.bin', '.request.json', '.stdout.log', '.stderr.log', '.receipt.json'):
            path = self.stage / (name + suffix)
            self.evidence[path] = digest(path.read_bytes())
        self.calls.append(name)
        return receipt, output

    def _publish_observed(self, output, proof, captures, executables):
        from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link
        self.phase = 'publication'
        if not executables or not executables <= self.files.keys():
            raise ValueError('incomplete observed executable inventory')
        receipt = self.directory / 'receipt.json'
        with receipt.open('xb') as stream:
            stream.write(encode(proof))

        def check():
            self.check()
            if (any(self.capture(p) != value for p, value in {**captures, **self.inputs}.items())
                    or current_sources() != self.sources or receipt.read_bytes() != encode(proof)
                    or any(digest(p.read_bytes()) != value for p, value in self.evidence.items())):
                raise ValueError('observed build custody changed')
            for row in self.commands:
                name = row['label']
                if (digest((self.directory / (name + '.stdin.bin')).read_bytes()) != row['input_sha256']
                        or digest((self.directory / name / 'stdout.bin').read_bytes()) != row['output_sha256']
                        or (self.directory / name / 'stderr.bin').read_bytes()):
                    raise ValueError('observed command evidence changed')

        with tempfile.TemporaryDirectory(prefix='.observed-', dir=output) as temp:
            pairs = []
            try:
                check()
                for name, raw in self.files.items():
                    stage, dest = Path(temp) / name, output / name
                    stage.parent.mkdir(mode=0o700, exist_ok=True)
                    stage.write_bytes(raw)
                    if name in executables:
                        stage.chmod(0o500)
                    # A publication error can occur after its link became visible.
                    # Rollback always checks inode identity before withdrawing a link.
                    pairs.append((stage, dest, raw))
                    publish_verified(stage, dest, raw)
                check()
                for stage, path, raw in pairs:
                    verify_published(stage, path, raw)
                    if str(path.relative_to(output)) in executables and stat.S_IMODE(path.stat().st_mode) != 0o500:
                        raise ValueError('observed tool mode changed')
            except BaseException:
                for stage, dest, _ in reversed(pairs):
                    withdraw_own_link(stage, dest)
                raise


class ControllerBuild(ObservedBuild):
    build_kind = 'controller-install-tools'
    seed_schema = 'hepta.hia.controller-admitted-seed.v1'
    reference_stage = 'before_controller_compilation'

    def compile(self, name, compiler, source):
        expected = COMPILER if name in ('B1', 'B2') else IMAGES[name]
        receipt, raw = self._observe(name, compiler, source, LIMIT, expected)
        data = raw[:receipt['core_u32']]
        path = self._store(name + '.image.bin', data)
        key = 'compiled/' + path.name
        self.files[key] = data
        receipt.update(produced_image=str(self.directory.parent / key), produced_bytes=len(data),
                       produced_sha256=expected)
        return path, receipt

    def frame(self, output, role, magic, payloads):
        tag = PRODUCTS[role][0]
        records = [self._record(output, role + '-length-' + str(i), raw) for i, raw in enumerate(payloads)]
        wire = self._run(output, role + '-frame', self.command, b'F' + tag + b''.join(records))
        check_frame(wire, magic, payloads)
        return wire

    def pack_tool(self, role, packer, wire):
        receipt, raw = self._observe('pack-' + role, packer, wire, 0, PRODUCTS[role][1])
        self.files['packed/' + role] = raw[:receipt['core_u32']]
        return receipt, raw

    def publish_tools(self, output, result, captures):
        self.phase = 'publication'
        if self.calls != ['B1', 'B2', *IMAGES, *('pack-' + role for role in PRODUCTS)]:
            raise ValueError('incomplete controller observations')
        proof = {'schema': 'hepta.hia.controller-install-tools-native.v1', 'compiler_sha256': COMPILER,
                 'cold_report_sha256': digest(self.cold), 'source_envelopes': self.envelopes,
                 'source_builder_manifest_sha256': digest(self.selection['manifest']),
                 'source_builder_image_sha256': digest(self.selection['image']), 'commands': self.commands,
                 'observer_sha256': OBSERVER, 'fresh_controller_abi_calls': self.calls,
                 'python_compiler_children_started': 0, 'python_observer_children_started': 0,
                 'hosted_custody_and_publication': True, 'production_activated': False}
        result['native_build'] = proof
        self.files['REPORT.json'] = encode(result)
        self._publish_observed(output, proof, captures, {'packed/' + role for role in PRODUCTS})
