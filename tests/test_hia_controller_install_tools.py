"""Native directory capabilities retain the current release protocol and limits."""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import tempfile
import unittest

from tests.test_hia_release_install import bundle, fields, observe, reference_unpack

ROOT = Path(__file__).resolve().parents[1]


class ControllerReleaseCapabilityPolicyTests(unittest.TestCase):
    def arguments(self, root, *, workspace=None, operation=b'install'):
        args = (operation, root, b'01' * 32)
        wire = struct.pack('<3Q', *map(len, args)) + b''.join(args)
        return observe(wire, fields() if workspace is None else workspace,
                       offsets=(0,), workspace_offsets=range(160, 176))

    def test_canonical_descriptor_bounds_are_decided_by_hia(self):
        for number in (3, 9, 10, 999, 2147483647):
            with self.subTest(number=number):
                code, result = self.arguments(f'fd:{number}'.encode())
                self.assertEqual((code, result[0]), (1, 0))
                self.assertEqual(struct.unpack('<2Q', result[1:]), (1, number))

    def test_descriptor_grammar_is_closed_before_any_syscall(self):
        for root in (b'fd:', b'fd:0', b'fd:1', b'fd:2', b'fd:03', b'fd:+3', b'fd:-3',
                     b'fd: 3', b'fd:3 ', b'fd:3/child', b'fd:3\0', b'fd:2147483648',
                     b'fd:99999999999', b'FD:3', b'fd:3x'):
            with self.subTest(root=root):
                self.assertEqual(self.arguments(root)[0], 16)

    def test_ordinary_paths_clear_borrowed_capability_state(self):
        code, result = self.arguments(b'/var/tmp/releases', workspace=fields(p160=1, p168=99))
        self.assertEqual((code, result), (1, bytes(17)))

    def test_unrelated_attestation_and_extended_format_remain_refused(self):
        for root in (b'/var/tmp/releases', b'fd:3'):
            self.assertEqual(self.arguments(root, operation=b'attest')[0], 16)
        wire = bytearray(bundle([('app', 0o500, b'native')]))
        wire[:8] = b'HIAREL02'
        self.assertEqual(observe(bytes(wire), fields(p0=2))[0], 16)


class ControllerInstallToolsKernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.build_hia_controller_install_tools import build
        from tools.generate_hia_release_selection import MAGIC
        from tools.qualify_hia_selfhost import compile_stage, invoke
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-controller-install-tools-')
        cls.folder = Path(cls.temporary.name)
        # A retained test destination still requires the original fresh build;
        # build() refuses an existing output instead of reusing prior products.
        build_output = Path(os.environ.get('HIA_TEST_CONTROLLER_INSTALL_TOOLS_OUTPUT', str(cls.folder / 'build')))
        cls.build = build(build_output)
        cls.app = Path(cls.build['products']['hia-release']['path'])
        cls.pack = Path(cls.build['products']['hia-directory-package-build']['path'])
        compiled = build_output / 'compiled'
        compiler = compiled / 'B2.image.bin'
        images = {}
        for name in ('release_selection_policy', 'release_selection_packer'):
            images[name], _ = compile_stage(compiled, name, compiler,
                (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes())
        payloads = [(compiled / (name + '.image.bin')).read_bytes() for name in
                    ('release_install_policy', 'sha256_stream', 'release_selection_policy')]
        frame = struct.pack('<4Q', MAGIC, *map(len, payloads)) + b''.join(payloads)
        receipt, raw = invoke(compiled, 'pack-selection', images['release_selection_packer'], frame)
        if receipt.get('status') != 'returned' or not 0 < receipt.get('core_u32', 0) <= len(raw):
            raise AssertionError(receipt)
        cls.selection = cls.folder / 'hia-select'
        cls.selection.write_bytes(raw[:receipt['core_u32']])
        cls.selection.chmod(0o500)

    @classmethod
    def tearDownClass(cls):
        # Only test-owned sealed directories are made traversable for teardown.
        for path, directories, _ in os.walk(cls.folder, topdown=True, followlinks=False):
            os.chmod(path, os.stat(path).st_mode | 0o700)
            for name in directories:
                child = Path(path) / name
                if not child.is_symlink():
                    child.chmod(child.stat().st_mode | 0o700)
        cls.temporary.cleanup()

    def setUp(self):
        self.case = Path(tempfile.mkdtemp(prefix='case-', dir=self.folder))
        self.wire = bundle([('app', 0o500, b'\x00native\xff\n' * 17), ('source.hepta', 0o400, b'')])
        self.digest = sha256(self.wire).hexdigest()

    def depot(self, name):
        path = self.case / name
        path.mkdir(mode=0o700)
        return path

    def run_release(self, operation, root, *, descriptors=(), code=0, wire=None):
        wire = self.wire if wire is None else wire
        result = subprocess.run([str(self.app), operation, str(root), sha256(wire).hexdigest()],
            input=wire, capture_output=True, pass_fds=descriptors, env={'PATH': ''}, timeout=30)
        self.assertEqual((result.returncode, result.stderr), (code, b''), (operation, root, result.stdout, result.stderr))
        if code:
            self.assertEqual(result.stdout, b'')
        return result.stdout

    def installed(self, depot):
        release = depot / self.digest
        self.assertEqual(sorted(p.name for p in depot.iterdir()), [self.digest])
        self.assertEqual(stat.S_IMODE(release.stat().st_mode), 0o500)
        return {p.name: (stat.S_IMODE(p.stat().st_mode), p.read_bytes()) for p in release.iterdir()}

    def test_install_verify_match_paths_and_preserve_borrowed_descriptors(self):
        absolute = self.depot('absolute')
        expected = {op: self.run_release(op, absolute) for op in ('install', 'verify')}
        reference = self.installed(absolute)
        for label, flags in (('readonly', os.O_RDONLY), ('path', os.O_PATH)):
            depot = self.depot(label)
            fd = os.open(depot, flags | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                before = os.fstat(fd)
                for op in ('install', 'verify'):
                    self.assertEqual(self.run_release(op, f'fd:{fd}', descriptors=(fd,)), expected[op])
                    after = os.fstat(fd)
                    self.assertEqual((before.st_dev, before.st_ino), (after.st_dev, after.st_ino))
                if label == 'readonly':
                    self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), 0)
                self.assertEqual(self.installed(depot), reference)
            finally:
                os.close(fd)

    def test_held_capability_survives_rename_without_following_replacement(self):
        original, replacement = self.depot('original'), self.depot('replacement')
        held = self.case / 'held'
        fd = os.open(original, os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            original.rename(held)
            original.symlink_to(replacement, target_is_directory=True)
            self.run_release('install', f'fd:{fd}', descriptors=(fd,))
            self.run_release('verify', f'fd:{fd}', descriptors=(fd,))
            self.assertTrue(self.installed(held))
            self.assertEqual(list(replacement.iterdir()), [])
            self.run_release('verify', original, code=10)
        finally:
            os.close(fd)

    def test_invalid_descriptor_kinds_and_grammar_publish_nothing(self):
        depot = self.depot('depot')
        fd = os.open(depot, os.O_RDONLY | os.O_DIRECTORY)
        try:
            for root in ('fd:', 'fd:0', 'fd:1', 'fd:2', f'fd:0{fd}', f'fd:+{fd}',
                         f'fd:-{fd}', f'fd:{fd}/child', 'fd:2147483648', 'fd:99999999999', 'FD:3'):
                self.run_release('install', root, descriptors=(fd,), code=16)
            self.assertEqual(list(depot.iterdir()), [])
        finally:
            os.close(fd)
        self.run_release('install', f'fd:{fd}', code=10)
        regular = self.case / 'regular'
        regular.write_bytes(b'unchanged')
        symlink = self.case / 'symlink'
        symlink.symlink_to(depot, target_is_directory=True)
        for path, flags in ((regular, os.O_RDONLY), (symlink, os.O_PATH | os.O_NOFOLLOW)):
            cap = os.open(path, flags | os.O_CLOEXEC)
            try:
                for op in ('install', 'verify'):
                    self.run_release(op, f'fd:{cap}', descriptors=(cap,), code=10)
                    os.fstat(cap)
            finally:
                os.close(cap)
        self.assertEqual(list(depot.iterdir()), [])
        self.assertEqual(regular.read_bytes(), b'unchanged')

    def test_permissions_and_content_checks_apply_to_capabilities(self):
        depot = self.depot('unsafe')
        fd = os.open(depot, os.O_RDONLY | os.O_DIRECTORY)
        try:
            depot.chmod(0o770)
            for root, caps in ((depot, ()), (f'fd:{fd}', (fd,))):
                self.run_release('install', root, descriptors=caps, code=10)
            self.assertEqual(list(depot.iterdir()), [])
            depot.chmod(0o700)
            self.run_release('install', f'fd:{fd}', descriptors=(fd,))
            member = depot / self.digest / 'app'
            member.chmod(0o700)
            member.write_bytes(bytes(len(member.read_bytes())))
            member.chmod(0o500)
            for root, caps in ((depot, ()), (f'fd:{fd}', (fd,))):
                self.run_release('verify', root, descriptors=caps, code=11)
                self.run_release('attest', root, descriptors=caps, code=16)
        finally:
            os.close(fd)

    def test_shared_selection_root_matches_path_and_descriptor(self):
        depot = self.depot('selection')
        fd = os.open(depot, os.O_RDONLY | os.O_DIRECTORY)
        try:
            results = [subprocess.run([str(self.selection), 'status', str(root)], capture_output=True,
                pass_fds=caps, env={'PATH': ''}, timeout=30) for root, caps in ((depot, ()), (f'fd:{fd}', (fd,)))]
            for result in results:
                self.assertEqual((result.returncode, result.stderr), (0, b''))
            self.assertEqual(results[0].stdout, results[1].stdout)
            self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), 0)
        finally:
            os.close(fd)

    def directory(self, root, *, descriptors=()):
        return subprocess.run([str(self.pack), str(root)], capture_output=True,
            pass_fds=descriptors, env={'PATH': ''}, timeout=30)

    def test_directory_path_and_capability_have_identical_packages_and_offsets(self):
        stage = self.depot('stage')
        expected = {'one.txt': (0o400, b'first native member\n'), 'two.bin': (0o500, bytes(range(256)) * 17)}
        for name, (mode, raw) in expected.items():
            p = stage / name
            p.write_bytes(raw)
            p.chmod(mode)
        normal = self.directory(stage)
        self.assertEqual(normal.returncode, 0, normal.stderr)
        self.assertEqual(reference_unpack(normal.stdout), {name.encode(): value for name, value in expected.items()})
        self.assertEqual(normal.stderr, sha256(normal.stdout).hexdigest().encode() + b'\n')
        fd = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            before = os.lseek(fd, 0, os.SEEK_CUR)
            for _ in range(2):
                actual = self.directory(f'fd:{fd}', descriptors=(fd,))
                self.assertEqual((actual.returncode, actual.stdout, actual.stderr), (0, normal.stdout, normal.stderr))
                self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), before)
            for root in ('fd:', 'fd:0', 'fd:2', f'fd:0{fd}', f'fd:+{fd}', f'fd:{fd}/x', 'fd:2147483648'):
                result = self.directory(root, descriptors=(fd,))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b'')
            for kind in ('symlink', 'hardlink'):
                alias = stage / 'alias'
                if kind == 'symlink':
                    alias.symlink_to(stage / 'one.txt')
                else:
                    os.link(stage / 'one.txt', alias)
                try:
                    result = self.directory(f'fd:{fd}', descriptors=(fd,))
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, b'')
                finally:
                    alias.unlink()
        finally:
            os.close(fd)

    def test_directory_current_member_and_wire_limits_remain_closed(self):
        stage = self.depot('members')
        for i in range(256):
            p = stage / ('item-' + str(i))
            p.write_bytes(b'')
            p.chmod(0o400)
        result = self.directory(stage)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(reference_unpack(result.stdout)), 256)
        extra = stage / 'extra'
        extra.write_bytes(b'')
        extra.chmod(0o400)
        refused = self.directory(stage)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(refused.stdout, b'')
        oversized = self.depot('wire') / 'large'
        with oversized.open('xb') as stream:
            stream.truncate(64 << 20)
        oversized.chmod(0o400)
        refused = self.directory(oversized.parent)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(refused.stdout, b'')
        self.assertEqual(oversized.stat().st_size, 64 << 20)


if __name__ == '__main__':
    unittest.main()
