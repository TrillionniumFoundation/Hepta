"""Source-author controls; synthetic files are never native qualification."""
from copy import deepcopy
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tools import generate_hia_generation_identity_catalog as author
from tools import generate_hia_native_fixed_component_catalog as generic


class GenerationIdentityCatalogAuthorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, cls.retained = author.retained_inputs()
        cls.old_catalog = cls.retained[author.CATALOG_BEFORE][0]
        cls.old_source = cls.retained[author.SOURCE_BEFORE][0]

    def copy_root(self, folder):
        root = Path(folder)
        copies = {author.CATALOG: self.old_catalog, author.SOURCE: self.old_source}
        copies.update({name: raw for name, (raw, _) in self.retained.items()})
        for relative, raw in copies.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        return root

    def test_complete_original_catalog_and_source_are_reproduced(self):
        self.assertEqual(author.pin(self.old_catalog), author.CATALOG_PIN)
        self.assertEqual(author.pin(self.old_source), author.SOURCE_PIN)
        self.assertEqual(author.render(self.baseline, self.baseline), self.old_source)
        self.assertEqual(author.canonical(self.baseline), self.old_catalog)
        self.assertEqual([row['id'] for row in self.baseline['components']], list(range(1, 8)))

    def test_isolated_cli_checks_the_actual_current_catalog_source(self):
        run = subprocess.run([sys.executable, '-I', '-B', author.ROOT /
            'tools/generate_hia_generation_identity_catalog.py'], capture_output=True,
            check=True, timeout=10)
        self.assertEqual(run.stderr, b'')
        report = json.loads(run.stdout)
        self.assertEqual(report['catalog'], author.pin((author.ROOT/author.CATALOG).read_bytes()))
        self.assertEqual(report['source'], author.pin((author.ROOT/author.SOURCE).read_bytes()))
        self.assertIs(report['native_construction_performed'], False)
        self.assertIs(report['qualification_claimed'], False)

    def test_distinct_digest_changes_only_five_typed_identity_constants(self):
        fixed = {'bytes': self.baseline['components'][4]['bytes'] + 128,
                 'sha256': ('0011223344556677' '8899aabbccddeeff'
                            '1021324354657687' '98a9bacbdcedfe0f')}
        changed, raw, source = author.rebound(self.baseline, fixed)
        restored = deepcopy(changed)
        restored['components'][4] = deepcopy(self.baseline['components'][4])
        self.assertEqual(author.canonical(restored), self.old_catalog)
        self.assertEqual(author.parse(raw), changed)
        before, after = self.old_source.decode().splitlines(), source.decode().splitlines()
        self.assertEqual(len(before), len(after))
        differences = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
        self.assertEqual(len(differences), 5)
        self.assertEqual({re.match(r'  (v[0-9]+):u64 = const', a)[1] for a, b in differences},
                         {'v12', 'v28', 'v32', 'v36', 'v40'})
        for before_line, after_line in differences:
            self.assertEqual(before_line.split(' {')[0], after_line.split(' {')[0])
        self.assertEqual(self.old_catalog, author.canonical(self.baseline))

    def test_all_other_roles_fields_and_order_are_fixed(self):
        controls = []
        for index in range(7):
            for field in ('id', 'artifact', 'source_directory', 'exports'):
                value = deepcopy(self.baseline)
                value['components'][index][field] = {'id': True, 'artifact': 'different.so',
                    'source_directory': 'different', 'exports': ['different']}[field]
                controls.append(value)
            for field in ('extra',):
                value = deepcopy(self.baseline)
                value['components'][index][field] = 0
                controls.append(value)
            if index != 4:
                for field, data in (('bytes', 64), ('sha256', '01' * 32)):
                    value = deepcopy(self.baseline)
                    value['components'][index][field] = data
                    controls.append(value)
        value = deepcopy(self.baseline)
        value['components'].reverse()
        controls.append(value)
        value = deepcopy(self.baseline)
        value['schema'] += '.unknown'
        controls.append(value)
        for index, value in enumerate(controls):
            with self.subTest(control=index), self.assertRaises(ValueError):
                author.render(value, self.baseline)

    def test_sidecar_fields_reject_wrong_types_extents_and_digests(self):
        old = self.baseline['components'][4]
        controls = [{'bytes': x, 'sha256': old['sha256']} for x in (True, 64.0, 0, 63, 67108865, '64')]
        controls += [{'bytes': old['bytes'], 'sha256': x}
                     for x in (None, 5, 'a' * 63, 'G' * 64, 'A' * 64, '../' + 'a' * 61)]
        controls += [{'bytes': 64, 'sha256': '01' * 32, 'extra': 1}]
        for value in controls:
            with self.subTest(value=value), self.assertRaises(ValueError):
                author.rebound(self.baseline, value)

    def test_duplicate_or_nonfinite_json_is_refused(self):
        for raw in (b'{"schema":1,"schema":2}', b'{"value":NaN}', b'{"value":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                author.parse(raw)

    def test_retained_catalog_source_and_generic_author_are_independently_pinned(self):
        for relative in (author.CATALOG_BEFORE, author.SOURCE_BEFORE, author.GENERIC_PATH):
            with tempfile.TemporaryDirectory() as folder:
                root = self.copy_root(folder)
                path = root / relative
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    author.retained_inputs(root)

    def test_generic_empty_directory_refusal_is_not_modified(self):
        original = generic.record
        with self.assertRaises(AssertionError):
            generic.record(self.baseline['components'][4])
        author.render(self.baseline, self.baseline)
        self.assertIs(generic.record, original)
        with self.assertRaises(AssertionError):
            generic.record(self.baseline['components'][4])
        self.assertEqual(author.pin(Path(generic.__file__).read_bytes()), author.GENERIC_PIN)

    def test_actual_synthetic_file_rebind_and_check_remain_source_authoring_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            sidecar = root / 'synthetic-not-native-qualified.bin'
            sidecar.write_bytes(bytes(range(256)) * 4)
            digest = sha256(sidecar.read_bytes()).hexdigest()
            arguments = ['--root', str(root), '--sidecar', str(sidecar), '--sidecar-sha256', digest]
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(author.main(arguments + ['--write']), 0)
                self.assertEqual(author.main(arguments), 0)
            records = [json.loads(line) for line in output.getvalue().splitlines()]
            self.assertEqual(len(records), 2)
            for record in records:
                self.assertFalse(record['qualification_claimed'])
                self.assertFalse(record['whole_release_qualified'])
                self.assertFalse(record['native_construction_performed'])
                self.assertTrue(record['actual_sidecar_read'])
                self.assertEqual(record['sidecar'], author.pin(sidecar.read_bytes()))
            current = author.parse((root / author.CATALOG).read_bytes())
            self.assertEqual(current['components'][4]['bytes'], 1024)
            self.assertEqual(current['components'][4]['sha256'], digest)
            self.assertEqual((root / author.SOURCE).read_bytes(), author.render(current, self.baseline))

    def test_wrong_actual_digest_or_unpaired_write_does_not_modify_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            sidecar = root / 'synthetic.bin'
            sidecar.write_bytes(b'x' * 256)
            for arguments in (['--write'], ['--write', '--sidecar', str(sidecar)],
                ['--write', '--sidecar', str(sidecar), '--sidecar-sha256', '01' * 32]):
                with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                    author.main(['--root', str(root), *arguments])
            self.assertEqual((root / author.CATALOG).read_bytes(), self.old_catalog)
            self.assertEqual((root / author.SOURCE).read_bytes(), self.old_source)

    def test_actual_sidecar_change_before_publication_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.copy_root(folder)
            sidecar = root / 'synthetic.bin'
            sidecar.write_bytes(b'x' * 256)
            digest = sha256(sidecar.read_bytes()).hexdigest()
            original_capture = author.capture
            calls = 0
            def changed_capture(path, *args, **kwargs):
                nonlocal calls
                if Path(path) == sidecar:
                    calls += 1
                    if calls == 2:
                        sidecar.write_bytes(b'y' * 256)
                return original_capture(path, *args, **kwargs)
            with mock.patch.object(author, 'capture', changed_capture), self.assertRaises(ValueError):
                author.main(['--root', str(root), '--write', '--sidecar', str(sidecar),
                             '--sidecar-sha256', digest])
            self.assertEqual((root / author.CATALOG).read_bytes(), self.old_catalog)
            self.assertEqual((root / author.SOURCE).read_bytes(), self.old_source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
