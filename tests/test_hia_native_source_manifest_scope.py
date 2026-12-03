"""Complete Git/descriptor capture for the explicit common authority.

The small file contents are independent custody fixtures, not HIA programs or
cold evidence. Every declared path is nevertheless a real committed file.
"""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from tools import capture_hia_native_source_manifest as capture

ROOT = Path(__file__).resolve().parents[1]
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
COMMON_RAW = (ROOT / AUTHORITY).read_bytes()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


class NativeSourceManifestScopeTests(unittest.TestCase):
    def git(self, source, *arguments):
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
                   GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
        return subprocess.check_output(
            ['/usr/bin/git', '-c', 'commit.gpgsign=false', '-C', str(source), *arguments],
            env=env, stderr=subprocess.PIPE, timeout=30)

    def commit(self, source):
        self.git(source, 'add', '--all')
        self.git(source, '-c', 'user.name=Custody Fixture',
                 '-c', 'user.email=custody@example.invalid', 'commit', '--quiet', '-m', 'fixture')
        return (self.git(source, 'rev-parse', 'HEAD').decode().strip(),
                self.git(source, 'rev-parse', 'HEAD^{tree}').decode().strip())

    def fixture(self, root, raw=COMMON_RAW):
        source = root / 'source'
        source.mkdir(mode=0o700)
        paths = json.loads(raw)['paths']
        for name in paths:
            path = source / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(('independent source custody fixture: ' + name + '\n').encode())
        (source / AUTHORITY).write_bytes(raw)
        self.git(source, 'init', '--quiet')
        return source, *self.commit(source)

    def actual_cli(self, source, head, tree, output, profile=None):
        command = [sys.executable, '-I', '-B', str(ROOT / 'tools/capture_hia_native_source_manifest.py'),
                   '--source', str(source), '--expected-head', head,
                   '--expected-tree', tree, '--output', str(output)]
        if profile is not None:
            command += ['--authority-profile', profile]
        return subprocess.run(command, capture_output=True, timeout=30)

    def check_complete_result(self, source, output, count):
        report = json.loads((output / 'report.json').read_bytes())
        raw = (output / 'source-manifest.hiasxm').read_bytes()
        self.assertEqual(struct.unpack_from('<8s3Q', raw), (b'HIASXM01', count, 1, 0))
        expected = json.loads((source / AUTHORITY).read_bytes())['paths']
        self.assertEqual([row['path'] for row in report['files']], expected)
        self.assertEqual(report['source_before'], report['source_after'])
        self.assertTrue(report['all_git_blob_and_descriptor_bytes_verified'])
        self.assertFalse(report['whole_cold_qualified'])
        self.assertFalse(report['production_authority_granted'])
        cursor = 32
        for row, name in zip(report['files'], expected):
            length, extent = struct.unpack_from('<2Q', raw, cursor)
            digest = raw[cursor + 16:cursor + 48]
            actual = (source / name).read_bytes()
            self.assertEqual(raw[cursor + 48:cursor + 48 + length], name.encode('ascii'))
            self.assertEqual(extent, len(actual))
            self.assertEqual(digest, sha256(actual).digest())
            self.assertEqual(row['sha256'], digest.hex())
            self.assertEqual(row['bytes'], extent)
            self.assertEqual(row['git_blob'], sha1(
                b'blob ' + str(len(actual)).encode() + b'\0' + actual).hexdigest())
            self.assertEqual(row['git_mode'], '100644')
            cursor += 48 + length
        self.assertEqual(cursor, len(raw))
        self.assertEqual(report['manifest'], {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})
        self.assertEqual({p.name for p in output.iterdir()}, {'report.json', 'source-manifest.hiasxm'})
        self.assertEqual((output / 'report.json').stat().st_mode & 0o777, 0o400)
        self.assertEqual((output / 'source-manifest.hiasxm').stat().st_mode & 0o777, 0o400)
        return report

    def test_explicit_current_cli_captures_every_committed_descriptor_and_manifest_byte(self):
        self.assertEqual(capture.pin(COMMON_RAW), {
            'bytes': 114089,
            'sha256': '5f55bc5620576b2fc89d0016d4de31d7e1715c0555145e571038e3e2c4031e51'})
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.fixture(root)
            output = root / 'captured'
            result = self.actual_cli(source, head, tree, output, 'common-1898')
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b'')
            self.assertEqual(json.loads(result.stdout)['source_count'], 1898)
            report = self.check_complete_result(source, output, 1898)
            self.assertEqual(report['authority_profile'], {
                'name': 'common-1898', 'paths': 1898,
                'complete_authority': capture.pin(COMMON_RAW)})

    def test_original_default_domain_and_report_shape_are_retained(self):
        authority = json.loads(COMMON_RAW)
        omitted = next(name for name in reversed(authority['paths']) if name != AUTHORITY)
        authority['paths'].remove(omitted)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.fixture(root, encoded(authority))
            output = root / 'retained'
            result = self.actual_cli(source, head, tree, output)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            report = self.check_complete_result(source, output, 1897)
            self.assertNotIn('authority_profile', report)
            current_output = root / 'wrong-current-domain'
            result = self.actual_cli(source, head, tree, current_output, 'common-1898')
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(current_output.exists())

    def test_current_authority_requires_explicit_cli_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.fixture(root)
            for profile in (None, 'retained-1897', 'unrestricted', 'common-1899'):
                with self.subTest(profile=profile):
                    output = root / ('refused-' + str(profile))
                    result = self.actual_cli(source, head, tree, output, profile)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(output.exists())

    def test_same_count_or_committed_relabeling_cannot_select_another_current_authority(self):
        original = json.loads(COMMON_RAW)
        different = json.loads(COMMON_RAW)
        different['paths'][-1] += '.substitute'
        reordered = json.loads(COMMON_RAW)
        reordered['paths'][0], reordered['paths'][1] = reordered['paths'][1], reordered['paths'][0]
        duplicated = json.loads(COMMON_RAW)
        duplicated['paths'][1] = duplicated['paths'][0]
        wrong_type = json.loads(COMMON_RAW)
        wrong_type['paths'][0] = 7
        extra_field = {**original, 'accept_any_current_source': True}
        mutants = [COMMON_RAW + b'\n', encoded(different), encoded(reordered),
                   encoded(duplicated), encoded(wrong_type), encoded(extra_field)]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, _, _ = self.fixture(root)
            for number, raw in enumerate(mutants):
                with self.subTest(mutant=number):
                    (source / AUTHORITY).write_bytes(raw)
                    head, tree = self.commit(source)
                    output = root / ('refused-' + str(number))
                    with redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                        capture.capture(source, head, tree, output, authority_profile='common-1898')
                    self.assertFalse(output.exists())

    def test_common_scope_retains_physical_git_blob_check_for_hidden_worktree_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source, head, tree = self.fixture(root)
            name = next(name for name in json.loads(COMMON_RAW)['paths'] if name != AUTHORITY)
            self.git(source, 'update-index', '--assume-unchanged', name)
            (source / name).write_bytes(b'changed after the selected commit\n')
            self.assertEqual(self.git(source, 'status', '--porcelain=v1', '--untracked-files=no'), b'')
            output = root / 'refused-hidden-change'
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(
                    ValueError, 'source file bytes differ from selected Git blob'):
                capture.capture(source, head, tree, output, authority_profile='common-1898')
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
