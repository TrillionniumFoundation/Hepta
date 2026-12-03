"""Independent package/VM controls and real native installation/recovery effects."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_release_install import BUNDLE_MAGIC, EXTENDED_BUNDLE_MAGIC, MAGIC, MAX_RELEASE_MEMBERS, V1_WIRE_LIMIT, WIRE_LIMIT, policy_source, packer_source, template
from tools.hia_selfhost_bulk import Body

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT/'examples/hia_bootstrap/release_install_policy.hepta'
PACKER = ROOT/'examples/hia_bootstrap/release_install_packer.hepta'
DIRECTORY_PACKER = ROOT/'examples/hia_bootstrap/release_directory_packer.hepta'
DIRECTORY_POLICY = ROOT/'examples/hia_bootstrap/release_directory_policy.hepta'
DIRECTORY_ADAPTER = 'hia_release_directory_syscalls.S'


def bundle(files):
    raw = bytearray(struct.pack('<3Q', BUNDLE_MAGIC, len(files), 0))
    for name, mode, content in files:
        name = name.encode('ascii') if isinstance(name, str) else name
        raw += struct.pack('<3Q', len(name), mode, len(content)) + name + content
    return bytes(raw)


def reference_unpack(raw):
    """Independent bounded reader: ordinary strings and exact stream exhaustion."""
    import io
    stream = io.BytesIO(raw)
    header = stream.read(24)
    if len(raw) > WIRE_LIMIT or len(header) != 24:
        raise ValueError('size')
    magic, count, reserved = struct.unpack('<3Q', header)
    expected = EXTENDED_BUNDLE_MAGIC if count > 256 or len(raw) > V1_WIRE_LIMIT else BUNDLE_MAGIC
    if magic != expected or reserved or not 1 <= count <= MAX_RELEASE_MEMBERS:
        raise ValueError('header')
    files = {}
    for _ in range(count):
        fields = stream.read(24)
        if len(fields) != 24:
            raise ValueError('entry header')
        size, mode, extent = struct.unpack('<3Q', fields)
        if not 1 <= size <= 127 or mode not in (0o400, 0o500) or extent > len(raw):
            raise ValueError('entry limits')
        name = stream.read(size)
        if len(name) != size or re.fullmatch(rb'[A-Za-z0-9][A-Za-z0-9._-]*', name) is None or name in files:
            raise ValueError('entry name')
        payload = stream.read(extent)
        if len(payload) != extent:
            raise ValueError('entry bytes')
        files[name] = (mode, payload)
    if stream.read():
        raise ValueError('trailing')
    return files


def fields(**values):
    raw = bytearray(65536)
    for key, value in values.items():
        struct.pack_into('<Q', raw, int(key[1:]), value)
    return raw


def observe(wire, workspace, *, output_bytes=b'', output_size=8192, offsets=(),
            workspace_offsets=(), policy=None):
    if policy is None:
        policy = POLICY
    b = Body(0)
    owners, views = [], []
    for data, size in ((wire, max(1, len(wire))), (output_bytes, output_size), (workspace, 65536)):
        owner = b.value('buffer', 'buffer.new', [b.const('usize', size)])
        owners.append(owner)
        view = b.value('mutbuf', 'borrow.mut', [owner])
        for at, value in enumerate(data):
            if value:
                b.effect('buffer.store', [view, b.const('usize', at), b.const('u8', value)])
        if not views:
            b.effect('loan.end', [view])
            view = b.value('readbuf', 'borrow.read', [owner])
        views.append(view)
    result = b.value('u32', 'call', views, {'function': 'f0'})
    values = [b.value('u8', 'buffer.load', [views[1], b.const('usize', at)]) for at in offsets]
    values += [b.value('u8', 'buffer.load', [views[2], b.const('usize', at)]) for at in workspace_offsets]
    for view in views:
        b.effect('loan.end', [view])
    for owner in owners:
        b.effect('owner.drop', [owner])
    source = ('hia-asm.v1 hepta.hia.program.v8 release_reference\nfn observe() -> ('+
              ','.join(['u32']+['u8']*len(values))+') effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'+
              b.text()+'  ret('+','.join([result, *values])+')\nend\n'+policy.read_text().split('\n', 1)[1])
    result = execute_program(assemble_program(source), 'observe', [], max_steps=4000000)
    assert result['status'] == 'returned', result
    return result['values'][0], bytes(result['values'][1:])


def vm_pack(packer=PACKER, adapter='hia_release_install_syscalls.S'):
    policy, sha = b'\xc3', b'\x90\xc3'
    frame = struct.pack('<3Q', MAGIC, len(policy), len(sha))+policy+sha
    prefix, holes = template(adapter)
    expected = bytearray(prefix+policy+sha)
    struct.pack_into('<Q', expected, 96, len(expected))
    struct.pack_into('<Q', expected, 104, len(expected))
    for name, at in holes.items():
        struct.pack_into('<I', expected, at, len(prefix)+(len(policy) if name == 'sha_hole' else 0)-at-4)
    b = Body(0)
    owners, views = [], []
    for data, size in ((frame, len(frame)), (b'', len(expected)), (b'', 1), (expected, len(expected))):
        owner = b.value('buffer', 'buffer.new', [b.const('usize', size)])
        owners.append(owner)
        view = b.value('mutbuf', 'borrow.mut', [owner])
        for at, value in enumerate(data):
            if value:
                b.effect('buffer.store', [view, b.const('usize', at), b.const('u8', value)])
        if len(views) in (0, 3):
            b.effect('loan.end', [view])
            view = b.value('readbuf', 'borrow.read', [owner])
        views.append(view)
    size = b.value('u32', 'call', views[:3], {'function': 'f0'})
    mismatch = b.value('u8', 'call', [views[1], views[3]], {'function': 'compare_all'})
    for view in views:
        b.effect('loan.end', [view])
    for owner in owners:
        b.effect('owner.drop', [owner])
    reference = '''def compare(o:mutbuf, s:readbuf) -> u8:
    i = 0
    difference = 0
    while i < length(s):
        difference = difference | (byte(o, i) ^ byte(s, i))
        i = i + 1
    return difference
'''
    reference = render_assembly(document(reference, 'comparison')).split('\n', 1)[1].replace('fn f0(', 'fn compare_all(')
    source = ('hia-asm.v1 hepta.hia.program.v8 packer_reference\n'
              'fn observe() -> (u32,u8) effects(alloc,read,write,trap) entry(b0)\nblock b0()\n'+
              b.text()+'  ret('+size+','+mismatch+')\nend\n'+reference+packer.read_text().split('\n', 1)[1])
    actual = execute_program(assemble_program(source), 'observe', [], max_steps=4000000)
    assert actual['status'] == 'returned' and actual['values'] == [len(expected), 0], actual


class ReleaseInstallerSourceTests(unittest.TestCase):
    def test_policy_and_packer_sources_are_exact(self):
        from tools.generate_hia_release_deflate import render as render_deflate

        self.assertEqual(POLICY.read_text(), render_assembly(document(policy_source(), 'release_install_policy')))
        self.assertEqual(PACKER.read_text(), render_assembly(document(packer_source(), 'release_install_packer')))
        self.assertEqual(DIRECTORY_PACKER.read_text(),
                         render_assembly(document(packer_source(DIRECTORY_ADAPTER), 'release_directory_packer')))
        deflate = ROOT / 'examples/hia_bootstrap/core_cli/release_deflate.hepta'
        self.assertEqual(deflate.read_text(), render_deflate())

    def test_independent_vm_package_and_rejection(self):
        raw = bundle([('hia-native', 0o500, b'\x7fELF\x00'), ('source.hepta', 0o400, b'' )])
        self.assertEqual(len(reference_unpack(raw)), 2)
        result, observed = observe(raw, fields(p0=2), workspace_offsets=range(24, 32))
        self.assertEqual((result, struct.unpack('<Q', observed)[0]), (0, 2))
        for changed in (raw+b'x', raw[:-1], bundle([('../escape', 0o400, b'x')]),
                        bundle([('a', 0o400, b''), ('a', 0o500, b'x')])):
            with self.assertRaises(ValueError):
                reference_unpack(changed)
            self.assertEqual(observe(changed, fields(p0=2))[0], 16)

    def test_independent_vm_arguments_hash_stage_and_receipt(self):
        args = [b'install', b'/var/tmp/releases', b'01'*32]
        wire = struct.pack('<3Q', *map(len, args))+b''.join(args)
        expected = b'\0var\0tmp\0releases\0'
        code, raw = observe(wire, fields(p0=0), offsets=range(len(expected)))
        self.assertEqual((code, raw), (1, expected))
        w = fields(p0=1)
        w[768:832] = b'01'*32
        self.assertEqual(observe(b'\x01'*32, w)[0], 0)
        self.assertEqual(observe(b'\x02'*32, w)[0], 11)
        w = fields(p0=13)
        w[912:928] = bytes(range(16))
        expected = b'.hia-stage-'+bytes(range(16)).hex().encode()+b'\0'
        self.assertEqual(observe(b'x', w, workspace_offsets=range(848, 848+len(expected)))[1], expected)
        for op in (1, 2):
            w = fields(p0=14, p8=op, p16=(1<<64)-1, p24=256)
            w[768:832] = b'01'*32
            expected = (json.dumps({'schema':'hepta.hia.release-install.v1', 'sha256':'01'*32,
                                   'files':256, 'bytes':(1<<64)-1, 'published':op == 1}, separators=(',', ':'))+'\n').encode()
            count, actual = observe(b'x', w, offsets=range(len(expected)))
            self.assertEqual((count, actual), (len(expected), expected))

    def test_independent_vm_packer_bytes_and_elf_shape(self):
        vm_pack()
        vm_pack(DIRECTORY_PACKER, DIRECTORY_ADAPTER)

    def test_directory_builder_admits_private_staging_and_sealed_releases(self):
        for mode, uid, expected in [(0o40700, 1000, 0), (0o40500, 1000, 0),
                                    (0o40500, 1001, 10), (0o40755, 1000, 10),
                                    (0o42500, 1000, 10), (0o100500, 1000, 10)]:
            w = fields(p0=1, p64=1000, p440=mode)
            struct.pack_into('<I', w, 444, uid)
            self.assertEqual(observe(b'x', w, policy=DIRECTORY_POLICY)[0], expected)

    def test_independent_vm_only_private_owned_stage_accepts_inherited_sgid(self):
        for mode, uid, expected in [(0o40700,1000,0),(0o42700,1000,0),
                                    (0o40755,1000,10),(0o40700,1001,10),(0o47700,1000,10)]:
            w = fields(p0=6,p8=1,p64=1000,p416=7,p424=9,p440=mode,p444=uid)
            self.assertEqual(observe(b'x',w)[0],expected)

    def test_builder_refuses_incomplete_cold_before_output(self):
        from tools.build_hia_release_install import build
        with tempfile.TemporaryDirectory(prefix='hia-release-refusal-') as folder:
            base = Path(folder)
            compiler, cold = base/'compiler', base/'cold'
            compiler.write_bytes(b'not executed')
            cold.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'cold qualification'):
                build(base/'must-stay-absent', compiler, cold)
            self.assertFalse((base/'must-stay-absent').exists())


def packer_admission_witness(abi_status, suffix=b''):
    """Literal native control, not a HIA compiler or cold-build witness.

    The entry copies a canonical exit(0) ELF to the byte-ABI output
    and returns that exact length with the requested high-u32 ABI status.
    No assembler or generated HIA packer participates in this counterexample.
    """
    code = bytes.fromhex('b8 3c 00 00 00 31 ff 0f 05')
    size = 176 + len(code) + len(suffix)
    payload = (b'\x7fELF\x02\x01\x01' + bytes(9)
               + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
               + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
               + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16) + code + suffix)
    entry = (bytes.fromhex('48 89 d7 48 8d 35') + struct.pack('<i', 18)
             + bytes.fromhex('b9') + struct.pack('<I', size)
             + bytes.fromhex('f3 a4 48 b8')
             + struct.pack('<Q', (abi_status << 32) | size) + bytes.fromhex('c3'))
    return entry + payload, payload


class NativePackerAdmissionRegressionTests(unittest.TestCase):
    def test_actual_failed_return_refuses_publication_and_zero_status_control_publishes(self):
        """Real invoke/ELF inspection; only compiler/cold setup is a fixture."""
        from contextlib import ExitStack
        import importlib
        from unittest.mock import patch
        from tools.qualify_hia_selfhost_cli import inspect_executable

        for status in (1, 0):
            for name, target, label in (
                    ('release_install', 'hia-release', 'release-pack'),
                    ('release_selection', 'hia-select', 'selection-pack'),
                    ('agent_stdio', 'hia-native', 'agent-pack')):
                with self.subTest(builder=name, abi_status=status), tempfile.TemporaryDirectory(
                        prefix='hia-native-pack-admission-') as folder:
                    base = Path(folder)
                    compiler, cold, output = base / 'compiler.fixture', base / 'cold.fixture', base / 'build'
                    compiler.write_bytes(b'not executed: isolated setup fixture')
                    module = importlib.import_module('tools.build_hia_' + name)
                    suffix = module.catalog_table() if name == 'agent_stdio' else b''
                    witness, payload = packer_admission_witness(status, suffix)
                    inspect_executable(payload)
                    names = getattr(module, 'SOURCES', None)
                    if names is None:
                        names = [p.relative_to(module.ROOT).as_posix() for p in (
                            module.DISPATCH, module.PACKER,
                            module.ROOT / 'examples/hia_bootstrap/core_json_frontend.hepta')]
                    sources = {n: sha256((module.ROOT / n).read_bytes()).hexdigest() for n in names}
                    cold.write_text(json.dumps({
                        'schema': 'hepta.test.nonqualifying-cold-custody-fixture.v1',
                        'source_manifest': sources,
                        'scope': 'NONEXECUTING_BUILD_SETUP_FIXTURE',
                    }) + '\n')

                    def compile_setup(directory, stage, unused_image, unused_source):
                        image = directory / (stage + '.isolated.bin')
                        image.write_bytes(witness if stage in ('packer', 'agent-packer')
                                          else b'not executed: isolated image fixture')
                        return image, {'scope': 'NONEXECUTING_BUILD_SETUP_FIXTURE'}

                    def frontend_setup(directory, *args, **kwargs):
                        directory.mkdir()
                        image = directory / 'image.fixture'
                        image.write_bytes(b'not executed: isolated frontend fixture')
                        manifest = directory / 'manifest.json'
                        manifest.write_text(json.dumps(dict(
                            image_path=image.name, image_sha256=sha256(image.read_bytes()).hexdigest())))
                        return manifest

                    with ExitStack() as context:
                        context.enter_context(patch.object(module, 'admit_cold_build', return_value=sources))
                        context.enter_context(patch.object(module, 'current_sources', return_value=sources))
                        context.enter_context(patch.object(module, 'compile_stage', side_effect=compile_setup))
                        if hasattr(module, 'build_frontend'):
                            context.enter_context(patch.object(module, 'build_frontend', side_effect=frontend_setup))
                        if status:
                            with self.assertRaises(ValueError):
                                module.build(output, compiler, cold)
                            self.assertFalse((output / target).exists())
                            self.assertFalse((output / 'build.json').exists())
                        else:
                            executable = module.build(output, compiler, cold)
                            self.assertEqual(executable.read_bytes(), payload)
                    receipt = json.loads((output / (label + '.receipt.json')).read_bytes())
                    self.assertEqual(receipt['status'], 'returned')
                    self.assertEqual(receipt['abi_status'], status)
                    self.assertEqual(receipt['core_u32'], len(payload))
                    self.assertEqual(receipt['result_u64'], (status << 32) | len(payload))
                    self.assertEqual(receipt['artifact_sha256'], sha256(witness).hexdigest())
                    captured = (output / (label + '.output.bin')).read_bytes()
                    self.assertEqual(captured[:len(payload)], payload)
                    self.assertEqual(receipt['output_sha256'], sha256(captured).hexdigest())


class ReleaseInstallerKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke
        cls.temporary = None
        observations = os.environ.get('HEPTA_HIA_RELEASE_INSTALL_OBSERVATIONS')
        if observations:
            cls.folder = Path(observations)
            cls.folder.mkdir(mode=0o700)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix='hia-release-kernel-')
            cls.folder = Path(cls.temporary.name)
        cold_path = os.environ.get('HEPTA_HIA_RELEASE_INSTALL_COLD_REPORT')
        if cold_path:
            from tools.build_hia_release_install import build
            from tools.hia_cold_compiler import compiler_from_cold_report
            cls.app = build(cls.folder/'build', compiler_from_cold_report(Path(cold_path)), Path(cold_path))
        else:
            # Real independent VM execution precedes B0. This is development
            # evidence, never a replacement for a completed matching cold run.
            assert observe(bundle([('x', 0o400, b'a')]), fields(p0=2))[0] == 0
            vm_pack()
            seed, _ = build_seed(cls.folder)
            first, _ = compile_stage(cls.folder, 'B1', seed,
                                     (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes(), image_format='seed-shared')
            second, _ = compile_stage(cls.folder, 'B2', first,
                                      (ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes())
            assert first.read_bytes() == second.read_bytes()
            images = {}
            for name in ('release_install_policy', 'release_install_packer', 'sha256_stream'):
                images[name], _ = compile_stage(cls.folder, name, second,
                                                (ROOT/'examples/hia_bootstrap'/f'{name}.hepta').read_bytes())
            policy, sha = images['release_install_policy'].read_bytes(), images['sha256_stream'].read_bytes()
            result, raw = invoke(cls.folder, 'pack', images['release_install_packer'],
                                 struct.pack('<3Q', MAGIC, len(policy), len(sha))+policy+sha)
            assert result['status'] == 'returned' and 0 < result['core_u32'] <= len(raw), result
            cls.app = cls.folder/'hia-release'
            cls.app.write_bytes(raw[:result['core_u32']])
            cls.app.chmod(0o700)
        cls.serial = 0
        cls.observations = []

    @classmethod
    def tearDownClass(cls):
        (cls.folder/'observations.json').write_text(json.dumps({
            'schema':'hepta.hia.release-install-observations.v1',
            'executable_sha256':sha256(cls.app.read_bytes()).hexdigest(),
            'matching_cold_report':os.environ.get('HEPTA_HIA_RELEASE_INSTALL_COLD_REPORT'),
            'observations':cls.observations, 'whole_native_delivery_qualified':False,
        }, indent=2, sort_keys=True)+'\n')
        if cls.temporary is not None:
            # Test-owned sealed directories need search/write restored for the
            # harness teardown. The product never performs this recursive edit.
            for path, directories, _ in os.walk(cls.folder, topdown=True, followlinks=False):
                os.chmod(path, os.stat(path).st_mode | 0o700)
                for name in directories:
                    child = Path(path)/name
                    if not child.is_symlink():
                        child.chmod(child.stat().st_mode | 0o700)
            cls.temporary.cleanup()

    def setUp(self):
        type(self).serial += 1
        self.case = self.folder/f'case-{self.serial}'
        self.case.mkdir(mode=0o700)
        self.root = self.case/'releases'
        self.root.mkdir(mode=0o700)
        self.wire = bundle([('app', 0o500, b'\x00native\xff\n'*211), ('source.hepta', 0o400, b'')])

    def run_app(self, operation='install', *, wire=None, code=0, root=None, digest=None, prefix=(), executable=None, umask=-1):
        wire = self.wire if wire is None else wire
        digest = sha256(wire).hexdigest() if digest is None else digest
        result = subprocess.run([*prefix, str(executable or self.app), operation, str(root or self.root), digest],
                                input=wire, capture_output=True, env={'PATH':''}, timeout=120, umask=umask)
        self.observations.append({'case':self.id(), 'operation':operation, 'bundle_sha256':sha256(wire).hexdigest(),
                                  'expected_sha256':digest, 'returncode':result.returncode,
                                  'stdout':result.stdout.decode('ascii', errors='backslashreplace'),
                                  'stderr_sha256':sha256(result.stderr).hexdigest()})
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        if code:
            self.assertEqual(result.stdout, b'')
        return result

    def test_real_install_readback_no_replace_and_independent_new_version(self):
        result = self.run_app()
        receipt = json.loads(result.stdout)
        digest = sha256(self.wire).hexdigest()
        self.assertEqual(receipt, {'schema':'hepta.hia.release-install.v1', 'sha256':digest,
                                  'files':2, 'bytes':len(self.wire), 'published':True})
        release = self.root/digest
        before = release.stat()
        self.assertEqual(before.st_mode & 0o7777, 0o500)
        for name, (mode, payload) in reference_unpack(self.wire).items():
            path = release/os.fsdecode(name)
            self.assertEqual(path.read_bytes(), payload)
            self.assertEqual(path.stat().st_mode & 0o7777, mode)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), [digest])
        self.run_app(code=14)
        self.assertEqual(release.stat().st_ino, before.st_ino)
        self.assertFalse(json.loads(self.run_app('verify').stdout)['published'])
        other = bundle([('app', 0o500, b'next'), ('source.hepta', 0o400, b'new')])
        self.run_app(wire=other)
        self.assertEqual((release/'app').read_bytes(), reference_unpack(self.wire)[b'app'][1])

    def test_installed_copy_operates_under_empty_path_with_no_host_stack(self):
        wire = bundle([('hia-release', 0o500, self.app.read_bytes()),
                       ('release-policy.hepta', 0o400, POLICY.read_bytes())])
        self.run_app(wire=wire)
        installed = self.root/sha256(wire).hexdigest()/'hia-release'
        self.run_app('verify', wire=wire, executable=installed)
        target = self.case/'another-root'
        target.mkdir(mode=0o700)
        self.run_app(root=target, executable=installed)
        self.assertTrue((target/sha256(self.wire).hexdigest()/'app').exists())

    def test_package_and_argument_refusals_have_zero_filesystem_effects(self):
        invalid = [b'', self.wire[:-1], self.wire+b'x', bundle([]),
                   bundle([('x',0o777,b'x')]), bundle([('x',0o644,b'x')]),
                   bundle([('x',0o400,b'a'),('x',0o400,b'b')])]
        for name in (b'../escape',b'a/b',b'.',b'..',b'.hidden',b'a\x00b',b'\xff',b'x'*128):
            invalid.append(bundle([(name,0o400,b'x')]))
        for raw in invalid:
            self.run_app(wire=raw,code=16)
            self.assertEqual(list(self.root.iterdir()), [])
        self.run_app(digest='0'*64,code=11)
        self.run_app(digest='AB'*32,code=16)
        self.run_app('unknown',code=16)
        self.run_app(root=str(self.root)+'/../releases',code=16)
        self.run_app(root=str(self.root)+'/',code=16)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_all_symlink_components_and_unsafe_root_are_refused(self):
        leaf = self.case/'alias'
        leaf.symlink_to(self.root, target_is_directory=True)
        self.run_app(root=leaf,code=10)
        parent = self.case/'parent-alias'
        parent.symlink_to(self.case, target_is_directory=True)
        self.run_app(root=parent/'releases',code=10)
        self.root.chmod(0o777)
        self.run_app(code=10)
        self.root.chmod(0o700)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_ancestor_traversal_needs_search_not_directory_read_authority(self):
        parent = self.case/'search-only-parent'
        parent.mkdir(mode=0o700)
        root = parent/'private-release-root'
        root.mkdir(mode=0o700)
        parent.chmod(0o111)
        try:
            self.run_app(root=root)
            self.run_app('verify',root=root)
        finally:
            parent.chmod(0o700)

    def test_sgid_root_and_restrictive_caller_umask_preserve_exact_release_modes(self):
        self.root.chmod(0o2700)
        root_before = self.root.stat()
        self.run_app(umask=0o777)
        self.run_app('verify',umask=0o777)
        root_after = self.root.stat()
        self.assertEqual((root_after.st_ino,root_after.st_mode,root_after.st_uid,root_after.st_gid),
                         (root_before.st_ino,root_before.st_mode,root_before.st_uid,root_before.st_gid))
        release = self.root/sha256(self.wire).hexdigest()
        self.assertEqual(release.stat().st_mode & 0o7777,0o500)
        self.assertEqual((release/'app').stat().st_mode & 0o7777,0o500)
        self.assertEqual((release/'source.hepta').stat().st_mode & 0o7777,0o400)

    def test_inventory_modes_symlinks_hardlinks_and_content_corruption(self):
        self.run_app()
        release = self.root/sha256(self.wire).hexdigest()
        release.chmod(0o700)
        extra = release/'extra'
        extra.write_bytes(b'not authorized')
        release.chmod(0o500)
        self.run_app('verify',code=11)
        release.chmod(0o700)
        extra.unlink()
        app = release/'app'
        app.chmod(0o700)
        release.chmod(0o500)
        self.run_app('verify',code=10)
        app.chmod(0o500)
        peer = self.case/'hardlink'
        os.link(app,peer)
        self.run_app('verify',code=10)
        peer.unlink()
        app.chmod(0o700)
        raw = app.read_bytes()
        app.write_bytes(b'x'+raw[1:])
        app.chmod(0o500)
        self.run_app('verify',code=11)
        release.chmod(0o700)
        app.unlink()
        app.symlink_to(self.app)
        release.chmod(0o500)
        self.run_app('verify',code=10)

    def test_source_attestation_reads_native_files_and_rejects_invalid_inventories(self):
        from tools.build_hia_native_store_release import _source_inventory_packet

        self.run_app()
        digest = sha256(self.wire).hexdigest()
        files = reference_unpack(self.wire)
        members = {name.decode(): sha256(data).hexdigest() for name, (_, data) in files.items()}
        frame = _source_inventory_packet(self.wire, members)
        result = self.run_app('attest', wire=frame, digest=digest)
        self.assertTrue(json.loads(result.stdout)['source_attested'])
        for name in members:
            changed = dict(members, **{name: '0' * 64})
            self.run_app('attest', wire=_source_inventory_packet(self.wire, changed), digest=digest, code=11)
        for invalid in (frame[:-1], frame[:-16] + b'x' + frame[-16:],
                        frame[:-16] + struct.pack('<Q8s', len(frame) + 1, b'HIAATT01'),
                        _source_inventory_packet(self.wire, {'app': members['app']}),
                        _source_inventory_packet(self.wire, dict(members, z='0' * 64))):
            self.run_app('attest', wire=invalid, digest=digest, code=16)
        swapped = frame[:len(self.wire)] + frame[len(self.wire):].replace(b'app', b'alt', 1)
        self.run_app('attest', wire=swapped, digest=digest, code=11)
        self.run_app('attest', wire=frame, digest='0' * 64, code=11)
        installed = self.root / digest
        peer = self.case / 'extra-hard-link'
        os.link(installed / 'app', peer)
        self.run_app('attest', wire=frame, digest=digest, code=10)
        peer.unlink()
        app = installed / 'app'
        app.chmod(0o400)
        self.run_app('attest', wire=frame, digest=digest, code=10)
        app.chmod(0o500)
        installed.chmod(0o700)
        app.unlink()
        app.symlink_to(self.app)
        installed.chmod(0o500)
        self.run_app('attest', wire=frame, digest=digest, code=10)

    def test_source_attestation_refuses_a_replaced_depot_after_open(self):
        import time
        from tools.build_hia_native_store_release import _source_inventory_packet

        self.run_app()
        digest = sha256(self.wire).hexdigest()
        members = {name.decode(): sha256(data).hexdigest()
                   for name, (_, data) in reference_unpack(self.wire).items()}
        prefix, trace = self.trace('pread64:delay_enter=1s:when=1')
        with tempfile.TemporaryFile() as packet:
            packet.write(_source_inventory_packet(self.wire, members))
            packet.seek(0)
            with subprocess.Popen([*prefix, str(self.app), 'attest', str(self.root), digest],
                                  stdin=packet, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env={'PATH': ''}) as process:
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and process.poll() is None:
                    if trace.exists() and re.search(r'openat\(\d+, "app",', trace.read_text()):
                        break
                    time.sleep(.01)
                else:
                    self.fail('attester did not open the original member')
                self.root.rename(self.case / 'original-depot')
                self.root.mkdir(mode=0o700)
                stdout, stderr = process.communicate(timeout=10)
        self.assertEqual((process.returncode, stdout, stderr), (12, b'', b''))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_count_name_and_transport_limits(self):
        self.run_app(wire=bundle([(f'file-{i}',0o400,b'') for i in range(256)]))
        self.run_app(wire=bundle([(f'file-{i}',0o400,b'') for i in range(257)]),code=16)
        data = bundle([(f'file-{i}',0o400,b'') for i in range(MAX_RELEASE_MEMBERS)])
        self.run_app(wire=b'HIAREL02'+data[8:])
        excessive = bundle([(f'file-{i}',0o400,b'') for i in range(MAX_RELEASE_MEMBERS+1)])
        self.run_app(wire=b'HIAREL02'+excessive[8:],code=16)
        self.run_app(wire=b'HIAREL02'+self.wire[8:],code=16)
        self.run_app(wire=bundle([('x'*127,0o400,b'')]))
        self.run_app(wire=bundle([('native-bundle', 0o400, b'\x01' * (64 << 20))]))
        self.run_app(wire=b'\x00'*(WIRE_LIMIT+1),code=17)

    def test_existing_destination_and_dangling_symlink_remain_unchanged(self):
        digest = sha256(self.wire).hexdigest()
        dest = self.root/digest
        dest.mkdir()
        marker = dest/'owner'
        marker.write_bytes(b'previous release')
        inode = dest.stat().st_ino
        self.run_app(code=14)
        self.assertEqual((dest.stat().st_ino, marker.read_bytes()), (inode,b'previous release'))
        marker.unlink()
        dest.rmdir()
        dest.symlink_to(self.case/'absent',target_is_directory=True)
        self.run_app(code=14)
        self.assertTrue(dest.is_symlink())

    def trace(self, injection=None):
        executable = shutil.which('strace')
        self.assertIsNotNone(executable, 'real syscall fault controls require strace')
        trace = self.case/f'trace-{len(self.observations)}.log'
        prefix = [executable,'-qq','-o',str(trace),'-e','trace=all']
        if injection:
            prefix += ['-e','inject='+injection]
        return prefix, trace

    def test_real_fsync_failures_and_read_only_recovery_after_publication(self):
        wire = bundle([('app',0o500,b'actual file')])
        for when in (1,2,3):
            root = self.case/f'fsync-{when}'
            root.mkdir(mode=0o700)
            prefix, trace = self.trace(f'fsync:error=EIO:when={when}')
            self.run_app(wire=wire,root=root,prefix=prefix,code=15)
            self.assertIn('INJECTED',trace.read_text())
            release = root/sha256(wire).hexdigest()
            self.assertEqual(release.exists(),when == 3)
            if when == 3:
                self.run_app('verify',wire=wire,root=root)
            else:
                stages = list(root.glob('.hia-stage-*'))
                self.assertEqual(len(stages),1)

    def test_actual_receipt_loss_retains_verified_release_without_replay(self):
        wire = bundle([('app',0o500,b'actual file')])
        prefix, trace = self.trace('write:error=EIO:when=2')
        self.run_app(wire=wire,prefix=prefix,code=15)
        self.assertIn('INJECTED',trace.read_text())
        release = self.root/sha256(wire).hexdigest()
        before = release.stat().st_ino
        self.run_app('verify',wire=wire)
        self.assertEqual(release.stat().st_ino,before)

    def test_real_interrupted_syscalls_and_no_foreign_child(self):
        prefix, trace = self.trace('read:error=EINTR:when=1')
        self.run_app(prefix=prefix)
        raw = trace.read_text()
        self.assertIn('INJECTED',raw)
        self.assertEqual(len(re.findall(r'^execve\(',raw,re.M)),1)
        self.assertNotRegex(raw,r'\b(?:fork|vfork|clone|clone3)\(')
        self.assertNotIn('ld.so',raw)
        self.assertLess(raw.index('fsync('),raw.index('renameat2('))
        self.assertIn('RENAME_NOREPLACE',raw)

    def test_actual_sigkill_before_and_after_publication_has_read_only_resolution(self):
        wire = bundle([('app',0o500,b'actual file')])
        for syscall, when, published in [('renameat2',1,False),('write',2,True)]:
            root = self.case/f'kill-{syscall}'
            root.mkdir(mode=0o700)
            prefix, trace = self.trace(f'{syscall}:signal=SIGKILL:when={when}')
            result = subprocess.run([*prefix,str(self.app),'install',str(root),sha256(wire).hexdigest()],
                                    input=wire,capture_output=True,env={'PATH':''},timeout=30)
            self.observations.append({'case':self.id(),'cut':f'{syscall}:{when}',
                                      'returncode':result.returncode,'stdout_hex':result.stdout.hex(),
                                      'trace_sha256':sha256(trace.read_bytes()).hexdigest()})
            self.assertIn(result.returncode,(-9,137),result.stderr)
            self.assertEqual(result.stdout,b'')
            self.assertIn('SIGKILL',trace.read_text())
            release = root/sha256(wire).hexdigest()
            self.assertEqual(release.exists(),published)
            if published:
                self.run_app('verify',wire=wire,root=root)
            else:
                self.assertEqual(len(list(root.glob('.hia-stage-*'))),1)
                self.run_app('verify',wire=wire,root=root,code=10)


if __name__ == '__main__':
    unittest.main()
