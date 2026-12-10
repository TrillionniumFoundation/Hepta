"""Actual receipt custody, immutable readers and one-shot publication refusals."""
from copy import deepcopy
import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_background_bridge_source_derivation as selection
from tools import derive_hia_background_bridge_publication as publication

ROOT = Path(__file__).resolve().parents[1]


class BackgroundBridgePublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native = selection.preparation
        current = native.previous.current
        cls.record = {
            'schema': 'hepta.hia.current-native-source-preparation.v1', 'passed': True,
            'source_count': 1912, 'phase_count': 60, 'qualification_nodes': 479890,
            'plan_regeneration_twice_exact': True, 'target_or_successor_compiler_used': False,
            'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
            'source_authority': dict(zip(('bytes', 'sha256'), current.current.AUTHORITY_PIN)),
            'current_native_source_successor': current.capture_selection(ROOT),
            'borrowed_u64_successor': current.borrowed.capture_selection(ROOT),
            'generation_composite_successor': native.capture_retained_generation(ROOT),
            'background_bridge_successor': native.capture_selection(ROOT),
        }

    def test_actual_physical_selection_retains_original_and_bridge_readers(self):
        self.assertTrue(selection.validate_preparation_selection(self.record, ROOT))
        scope = selection.product_scope()
        self.assertIs(scope['_current_preparation_selection'], selection.validate_preparation_selection)
        self.assertEqual(scope['AUTHORITY_PIN'], self.record['source_authority'])

    def test_missing_bridge_record_is_not_an_admitted_current_preparation(self):
        changed = deepcopy(self.record)
        del changed['background_bridge_successor']
        with self.assertRaisesRegex(ValueError, 'bridge preparation selection receipt'):
            selection.validate_preparation_selection(changed, ROOT)

    def test_original_counts_and_false_qualification_claims_still_refuse(self):
        for key, value in (('source_count', 1911), ('phase_count', 59),
                           ('qualification_nodes', 479889), ('plan_regeneration_twice_exact', False),
                           ('target_or_successor_compiler_used', True), ('whole_cold_qualified', True),
                           ('whole_native_delivery_qualified', True)):
            with self.subTest(key=key):
                changed = deepcopy(self.record)
                changed[key] = value
                with self.assertRaises(ValueError):
                    selection.validate_preparation_selection(changed, ROOT)

    def test_generation_and_bridge_physical_record_drift_refuse(self):
        for name in ('generation_composite_successor', 'background_bridge_successor'):
            changed = deepcopy(self.record)
            rows = changed[name]['selection_sources']
            row = rows[next(iter(rows))]
            row['sha256'] = '00' * 32
            with self.subTest(record=name), self.assertRaises(ValueError):
                selection.validate_preparation_selection(changed, ROOT)

    def test_bridge_identity_and_native_claim_mutations_refuse(self):
        for field in ('native_execution_claimed', 'whole_cold_qualified', 'whole_native_delivery_qualified'):
            changed = deepcopy(self.record)
            changed['background_bridge_successor'][field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                selection.validate_preparation_selection(changed, ROOT)

    def test_historical_git_transport_cannot_substitute_another_object(self):
        with patch.object(publication, 'git', return_value=b'wrong immutable commit bytes'):
            with self.assertRaisesRegex(ValueError, 'complete historical Git object differs'):
                publication.git_object(ROOT, 'commit', publication.ROOT_CARRIER)
        with self.assertRaisesRegex(ValueError, 'exact Git object identity'):
            publication.git_object(ROOT, 'commit', 'main')

    def test_observation_write_failure_preserves_last_complete_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            observer = publication.Observation.__new__(publication.Observation)
            observer.output = Path(directory)
            observer.report = {'passed': False, 'status': 'source-input'}
            observer.save()
            before = (observer.output / 'observation.json').read_bytes()
            observer.report['status'] = 'preparation'
            with patch.object(publication.os, 'replace', side_effect=OSError(errno.ENOSPC, 'No space left on device')):
                with self.assertRaises(OSError):
                    observer.save()
            self.assertEqual((observer.output / 'observation.json').read_bytes(), before)
            self.assertFalse((observer.output / 'observation.pending.json').exists())

    def test_delivery_archive_checks_actual_all_thirteen_bytes_and_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            files = {}
            for index, name in enumerate(publication.portable.MEMBERS):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = (name + '\n' + str(index)).encode('ascii')
                path.write_bytes(raw)
                mode = 0o500 if '/bin/' in name else 0o400
                path.chmod(mode)
                files[name] = {**publication.pin(raw), 'mode': mode}
            publication.archive_members(root, files, root / 'valid.tar')
            selected = next(iter(files))
            changed = deepcopy(files)
            changed[selected]['sha256'] = '00' * 32
            with self.assertRaisesRegex(ValueError, 'archived product bytes differ'):
                publication.archive_members(root, changed, root / 'wrong-bytes.tar')
            changed = deepcopy(files)
            changed[selected]['mode'] ^= 0o100
            with self.assertRaisesRegex(ValueError, 'archived product kind/mode differs'):
                publication.archive_members(root, changed, root / 'wrong-mode.tar')
            changed.pop(selected)
            with self.assertRaisesRegex(ValueError, 'delivery archive domain differs'):
                publication.archive_members(root, changed, root / 'missing.tar')

    def test_terminal_portable_capture_rejects_same_byte_product_or_archive_replacement(self):
        for member in ('product', 'archive'):
            with self.subTest(member=member), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                delivery = root / 'delivery'
                files = {}
                for index, name in enumerate(publication.portable.MEMBERS):
                    path = delivery / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    raw = (name + '\n' + str(index)).encode('ascii')
                    path.write_bytes(raw)
                    mode = 0o500 if '/bin/' in name else 0o400
                    path.chmod(mode)
                    files[name] = {**publication.pin(raw), 'mode': mode,
                                   'git_mode': '100755' if '/bin/' in name else '100644',
                                   'git_blob': publication.object_hash('blob', raw)}
                capture = publication.original.Capture()
                result = publication.capture_portable_delivery(capture, root, {'files': files})
                self.assertEqual(len(capture.rows), 14)
                self.assertEqual(result['archive'], publication.pin((root / 'delivery.tar').read_bytes()))
                path = delivery / next(iter(files)) if member == 'product' else root / 'delivery.tar'
                replacement = path.with_name(path.name + '.replacement')
                replacement.write_bytes(path.read_bytes())
                replacement.chmod(path.stat().st_mode & 0o7777)
                os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    capture.verify()


if __name__ == '__main__':
    unittest.main()
