"""Exact retirement domains and actual descriptors; no cold qualification."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from tools import hia_native_retirement_source_profile as current

ROOT = Path(__file__).resolve().parents[1]
BASE = 'cc7edff0f9a79455a87b25fd57d2c0da7e65cc88'

class NativeRetirementSourceDomainTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def retained(self, name):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(ROOT),
                                        'show', BASE + ':' + name])

    def test_complete_authority_roundtrip_reaches_unchanged_1934_reader(self):
        raw = self.read(current.AUTHORITY)
        parent = current.inverse_authority(raw)
        self.assertEqual(parent, self.retained(current.AUTHORITY))
        self.assertEqual(current.pin(parent), current.previous.AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(parent), raw)
        self.assertEqual(current.compose_authority(raw), raw)
        self.assertEqual(len(json.loads(parent)['paths']), 1934)
        self.assertEqual(len(json.loads(raw)['paths']), 1876)
        current.previous.inverse_authority(parent)
        with self.assertRaises(ValueError):
            current.previous.inverse_authority(raw)

    def test_complete_cold_roundtrip_reaches_unchanged_1933_reader(self):
        raw = self.read(current.COLD_FILES)
        parent = current.inverse_cold(raw)
        self.assertEqual(parent, self.retained(current.COLD_FILES))
        self.assertEqual(current.compose_cold(parent), raw)
        self.assertEqual(current.compose_cold(raw), raw)
        self.assertEqual(len(json.loads(parent)['files']), 1933)
        self.assertEqual(len(json.loads(raw)['files']), 1875)
        current.previous.inverse_cold(parent)
        with self.assertRaises(ValueError):
            current.previous.inverse_cold(raw)

    def test_missing_readded_unknown_reordered_duplicate_and_noncanonical_domains_refuse(self):
        for path, key, inverse in ((current.AUTHORITY, 'paths', current.inverse_authority),
                                   (current.COLD_FILES, 'files', current.inverse_cold)):
            original = json.loads(self.read(path)); paths = original[key]
            variants = (paths[:-1], sorted([*paths, current.RETIRED[0]]),
                        sorted([*paths, 'examples/hia_bootstrap/unknown.hepta']),
                        list(reversed(paths)), [*paths, paths[-1]])
            for selected in variants:
                with self.subTest(path=path, count=len(selected)), self.assertRaises(ValueError):
                    inverse(current.encoded(dict(original, **{key: selected})))
            with self.assertRaises(ValueError):
                inverse(self.read(path) + b'\n')

    def test_whole_stage_preimage_and_forward_replay_reject_uncomposed_later_proof_row(self):
        raw = self.read(current.STAGE_TABLE); document = self.read(current.DOCUMENT)
        parent = current.inverse_stage_table(raw, document)
        self.assertEqual(parent, self.retained(current.STAGE_TABLE))
        self.assertEqual(len(parent), 127223)
        with self.assertRaises(ValueError):
            current.inverse_stage_table(raw + b'resource\t18\tdocs/HIA_PROOF_CONSTRUCTOR_SUCCESSOR.json\n', document)
        with self.assertRaises(ValueError):
            current.inverse_stage_table(raw, document + b'\n')

    def test_all_sources_are_actual_current_files_and_retired_sources_are_absent(self):
        selected = current.current_physical_sources(ROOT)
        self.assertEqual(set(selected), set(json.loads(self.read(current.AUTHORITY))['paths']))
        self.assertEqual(len(selected), 1876)
        self.assertFalse(set(selected).intersection(current.RETIRED))
        self.assertTrue(set(current.previous.ADDITIONS) <= set(selected))
        for name, row in selected.items():
            self.assertEqual(current.pin(self.read(name)), (row['bytes'], row['sha256']))
        for name in current.RETIRED:
            self.assertFalse((ROOT / name).exists())
            self.assertFalse((ROOT / name).is_symlink())

    def test_original_author_checks_and_seven_stage_import_bound_remain(self):
        current.checked_previous()
        with current.custody(ROOT) as rows:
            current._checked_authors(rows)
        graph = current.graph(ROOT)
        self.assertEqual(len(graph.stages), 7)
        self.assertLessEqual(max(len(stage.bindings) for stage in graph.stages), 64)

    def test_foreign_physical_tree_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                current.current_physical_sources(Path(directory))

if __name__ == '__main__':
    unittest.main()
