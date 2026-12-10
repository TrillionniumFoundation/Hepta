"""Read actual published entries; source consistency is not cold qualification."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = Path('native/bootstrap/linux-x86_64')
FRONTEND = Path('native/frontend/linux-x86_64')
AUTHORITY = Path('examples/hia_bootstrap/cold_build_sources.hiadat')
RECIPE = Path('examples/hia_bootstrap/cold_build_recipe.hiadat')
ROOT_NAMES = ('hia-seed-assembly', 'hia-seed-projector', 'hia-seed-backend',
              'hia-seed-filter-pack', 'hia-cold-qualification-driver',
              'hia-independent-subprocess', 'hia-cold-process-owner')


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def content_pin(row):
    return {key: row[key] for key in ('bytes', 'sha256')}


class PublishedNativeSourceBindingTests(unittest.TestCase):
    def test_cold_entry_binds_current_metadata_and_seven_roots(self):
        raw = (ROOT / BOOTSTRAP / 'bin/hia-cold-build').read_bytes()
        self.assertEqual(raw[:7], b'\x7fELF\x02\x01\x01')
        self.assertEqual(raw[:4096].count(b'HIAENMT1'), 1)
        end = raw[:4096].index(b'HIAENMT1')
        self.assertGreaterEqual(end, 288)
        paths = (AUTHORITY, RECIPE, *(BOOTSTRAP / 'bin' / name for name in ROOT_NAMES))
        for index, path in enumerate(paths):
            with self.subTest(input=path.as_posix()):
                self.assertEqual(raw[end - 288 + index * 32:end - 256 + index * 32],
                                 sha256((ROOT / path).read_bytes()).digest())

    def test_bootstrap_binds_complete_current_source_manifest(self):
        raw = (ROOT / AUTHORITY).read_bytes()
        magic, version, count, reserved = struct.unpack_from('<8s3Q', raw)
        self.assertEqual((magic, version, reserved), (b'HIATBS01', 1, 0))
        self.assertTrue(1 <= count <= 4096)
        current = bytearray(struct.pack('<8s3Q', b'HIASXM01', count, 1, 0))
        cursor, previous = 32, b''
        for _ in range(count):
            size, = struct.unpack_from('<Q', raw, cursor)
            self.assertTrue(1 <= size <= 4095)
            end, after = cursor + 8 + size, cursor + 8 + ((size + 7) & ~7)
            self.assertLessEqual(after, len(raw))
            name = raw[cursor + 8:end]
            self.assertRegex(name, rb'\A[A-Za-z0-9_./-]+\Z')
            self.assertTrue(all(p not in (b'', b'.', b'..') for p in name.split(b'/')))
            self.assertGreater(name, previous)
            self.assertEqual(raw[end:after], bytes(after - end))
            source = (ROOT / name.decode('ascii')).read_bytes()
            current += struct.pack('<2Q', len(name), len(source)) + sha256(source).digest() + name
            previous, cursor = name, after
        self.assertEqual(cursor, len(raw))
        manifest = json.loads((ROOT / BOOTSTRAP / 'manifest.json').read_bytes())
        self.assertEqual(pin(current), content_pin(manifest['source_manifest']))
        self.assertEqual(set(manifest['executables']), {*ROOT_NAMES, 'hia-cold-build'})
        for name, declared in manifest['executables'].items():
            with self.subTest(executable=name):
                self.assertEqual(declared['path'], 'bin/' + name)
                self.assertEqual(pin((ROOT / BOOTSTRAP / declared['path']).read_bytes()), content_pin(declared))

    def test_frontend_binds_all_nine_runtime_inputs(self):
        manifest = json.loads((ROOT / FRONTEND / 'manifest.json').read_bytes())
        self.assertEqual(content_pin(manifest['bootstrap']['manifest']),
                         pin((ROOT / BOOTSTRAP / 'manifest.json').read_bytes()))
        order = [*ROOT_NAMES, 'hia-cold-build', 'hia-subprocess-wheel']
        self.assertEqual(manifest['entry_binding']['order'], order)
        pins = []
        for name in order:
            directory = FRONTEND if name == 'hia-subprocess-wheel' else BOOTSTRAP
            observed = pin((ROOT / directory / 'bin' / name).read_bytes())
            declared = (manifest['executables'][name] if directory == FRONTEND
                        else manifest['bootstrap']['executables'][name])
            self.assertEqual(observed, content_pin(declared))
            pins.append(observed['sha256'])
        self.assertEqual(manifest['entry_binding']['sha256'], pins)
        entry = (ROOT / FRONTEND / 'bin/hia-native-distribution').read_bytes()
        self.assertEqual(pin(entry), content_pin(manifest['executables']['hia-native-distribution']))
        offset = manifest['entry_binding']['table_offset']
        self.assertIs(type(offset), int)
        self.assertTrue(64 <= offset <= 4096 - 288)
        self.assertEqual(entry[offset:offset + 288], b''.join(bytes.fromhex(value) for value in pins))

    def test_frontend_source_manifest_matches_current_inputs(self):
        declared = json.loads((ROOT / FRONTEND / 'manifest.json').read_bytes())['source_manifest']
        self.assertEqual(declared['path'], 'sources.hiasxm')
        raw = (ROOT / FRONTEND / 'sources.hiasxm').read_bytes()
        self.assertEqual(pin(raw), content_pin(declared))
        magic, count, version, reserved = struct.unpack_from('<8s3Q', raw)
        self.assertEqual((magic, version, reserved), (b'HIASXM01', 1, 0))
        self.assertTrue(1 <= count <= 4096)
        cursor, previous = 32, b''
        for _ in range(count):
            size, extent = struct.unpack_from('<2Q', raw, cursor)
            digest = raw[cursor + 16:cursor + 48]
            self.assertTrue(1 <= size <= 4095)
            self.assertLessEqual(cursor + 48 + size, len(raw))
            name = raw[cursor + 48:cursor + 48 + size]
            self.assertRegex(name, rb'\A[A-Za-z0-9_./-]+\Z')
            self.assertTrue(all(p not in (b'', b'.', b'..') for p in name.split(b'/')))
            self.assertGreater(name, previous)
            current = (ROOT / name.decode('ascii')).read_bytes()
            with self.subTest(source=name.decode('ascii')):
                self.assertEqual((len(current), sha256(current).digest()), (extent, digest))
            previous, cursor = name, cursor + 48 + size
        self.assertEqual(cursor, len(raw))

    @unittest.skipUnless(sys.platform == 'linux' and os.uname().machine == 'x86_64'
                         and shutil.which('strace'), 'Linux x86-64 and strace required')
    def test_native_entry_refuses_changed_metadata_before_bootstrap(self):
        entry = ROOT / BOOTSTRAP / 'bin/hia-cold-build'
        before = pin(entry.read_bytes())
        for changed in (AUTHORITY, RECIPE):
            with self.subTest(metadata=changed.as_posix()), tempfile.TemporaryDirectory(
                    prefix='hia-published-metadata-', dir=ROOT.parent) as temporary:
                work = Path(temporary)
                source, trace, output = work / 'source', work / 'trace.log', work / 'output'
                for name in (AUTHORITY, RECIPE):
                    path = source / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes((ROOT / name).read_bytes() + (b'\n' if name == changed else b''))
                child = subprocess.run([shutil.which('strace'), '-f', '-qq', '-s', '2048', '-e',
                    'trace=%file,process', '-o', str(trace), str(entry), '--source', str(source),
                    '--bootstrap', str(ROOT / BOOTSTRAP / 'bin'), '--output', str(output)],
                    env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'},
                    capture_output=True, timeout=10)
                self.assertEqual((child.returncode, child.stdout, child.stderr), (65, b'', b''))
                observed = trace.read_text()
                self.assertIn('"cold_build_sources.hiadat"', observed)
                if changed == AUTHORITY:
                    self.assertNotIn('"cold_build_recipe.hiadat"', observed)
                else:
                    self.assertIn('"cold_build_recipe.hiadat"', observed)
                self.assertEqual(len(re.findall(r'\bexecve(?:at)?\(', observed)), 1)
                self.assertEqual(list(output.iterdir()), [])
        self.assertEqual(pin(entry.read_bytes()), before)


if __name__ == '__main__':
    unittest.main()
