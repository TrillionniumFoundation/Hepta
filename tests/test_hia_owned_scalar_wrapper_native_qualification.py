"""Source-only controls for the exact native qualification recipe.

These controls never load the wrapper image or execute any HIA/target object.
The complete native result still requires a clean exact commit and original
bounded owners; a source-only frozen plan is not an execution receipt.
"""
from __future__ import annotations
import copy
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_owned_scalar_wrapper_native_cases as cases
from tools import qualify_hia_owned_scalar_wrappers as qualifier
from tools import hia_owned_scalar_wrapper_native_child as child
ROOT = Path(__file__).resolve().parents[1]

class OwnedScalarWrapperNativeRecipeSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temporary.name)
        cls.base = cls.root / 'qualification'
        cls.base.mkdir()
        cls.context = {'base': cls.base, 'expected_commit': '0' * 40}
        from hepta import hia_owned_scalar_wrappers as owned
        with patch.object(owned, '_invoke_native_entry', side_effect=AssertionError('native forbidden')):
            cls.plan = cases.freeze(cls.context)
        qualifier._validate_plan(cls.context, cls.plan)
        cls.source_only_plan_observation = {
            'native_calls_started': 0,
            'scope': 'source recipe only; all-zero commit label is not a checkout identity',
            'plan_sha256': sha256((cls.base / 'plan.json').read_bytes()).hexdigest(),
            'groups': len(cls.plan['groups']),
            'native_entries_planned': cls.plan['total_native_entries'],
            'observations_planned': cls.plan['total_observations'],
            'large_native_labels': cls.plan['retained_large_native_cases'],
        }

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_original_catalog_whole_objects_and_no_authority_claim(self):
        self.assertEqual((len(self.plan['groups']), self.plan['raw_cases'],
                          self.plan['total_native_entries'], self.plan['total_observations']),
                         (10, 122, 287, 371))
        self.assertEqual(len(self.plan['retained_large_native_cases']), 13)
        self.assertEqual(self.plan['native_calls_started'], 0)
        self.assertEqual(self.plan['retired_generic_object_primitives'], 0)
        self.assertEqual(self.plan['retired_generic_adapters'], 0)
        self.assertFalse(self.plan['default_selection_changed'])
        self.assertFalse(self.plan['whole_core_selfhost_proved'])
        whole = json.loads((self.base / self.plan['groups'][-2]['path']).read_bytes())
        self.assertEqual(len(whole), 7)
        self.assertEqual(sum(row['native_entries'] for row in whole), 13)
        for row in whole:
            with self.subTest(caller=row['label']):
                self.assertTrue(row['original_wrapper_boundaries'])
                self.assertEqual(row['wrapper_base'], row['original_wrapper_boundaries'][0][1])
                if row['exception'] is None:
                    artifact = row['original_object']
                    raw = (self.base / artifact['path']).read_bytes()
                    self.assertEqual(len(raw), artifact['bytes'])
                    self.assertEqual(sha256(raw).hexdigest(), artifact['sha256'])
                    self.assertTrue(raw.startswith(b'\x7fELF'))
                else:
                    self.assertEqual(row['label'], 'too-many-entrypoints')
                    self.assertEqual(row['exception']['type'], 'hepta.hia_program_native.HIAProgramNativeRejected')
                    self.assertNotIn('original_object', row)

    def test_plan_refuses_reduced_cases_labels_or_relaxed_limits(self):
        mutations = (
            lambda value: value.update(base_commit='1' * 40),
            lambda value: value.update(raw_cases=121),
            lambda value: value.update(raw_modes=['direct']),
            lambda value: value.update(whole_callers=6),
            lambda value: value.update(total_native_entries=286),
            lambda value: value.update(total_observations=370),
            lambda value: value['retained_large_native_cases'].pop(),
            lambda value: value['groups'].pop(6),
            lambda value: value['groups'][0]['native_entry_labels'].pop(),
            lambda value: value['groups'][-2]['observation_labels'].pop(),
            lambda value: value['groups'][-1]['native_entry_labels'].pop(),
            lambda value: value['protocol']['observations'].pop(),
            lambda value: value['limits'].update(wall_seconds_per_group=21),
            lambda value: value['limits'].update(cleanup_seconds=4),
            lambda value: value['limits'].update(cpu_seconds=11),
            lambda value: value['original_ast'].update(_Emitter='0' * 64),
        )
        for index, mutate in enumerate(mutations):
            altered = copy.deepcopy(self.plan)
            mutate(altered)
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                qualifier._validate_plan(self.context, altered)

    def test_plan_refuses_modified_raw_fixture_even_with_updated_hash(self):
        group = self.plan['groups'][0]
        path = self.base / group['path']
        original = path.read_bytes()
        try:
            rows = json.loads(original)
            rows[0], rows[1] = rows[1], rows[0]
            changed = cases.wire(rows)
            path.write_bytes(changed)
            altered = copy.deepcopy(self.plan)
            altered['groups'][0].update(bytes=len(changed), sha256=sha256(changed).hexdigest())
            with self.assertRaises(ValueError):
                qualifier._validate_plan(self.context, altered)
        finally:
            path.write_bytes(original)
        qualifier._validate_plan(self.context, self.plan)

    def test_output_and_call_file_custody_boundaries(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            good = folder / 'capture.raw'
            raw = b'original capture'
            good.write_bytes(raw)
            item = {'path': good.name, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
            self.assertEqual(qualifier._check_file(folder, item), raw)
            for name in ('../capture.raw', str(good), './capture.raw'):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    qualifier._check_file(folder, {**item, 'path': name})
            linked = folder / 'alias.raw'
            linked.symlink_to(good)
            with self.assertRaises(ValueError):
                qualifier._check_file(folder, {**item, 'path': linked.name})
            good.write_bytes(raw + b'changed')
            with self.assertRaises(ValueError):
                qualifier._check_file(folder, item)
            linkdir = folder / 'alias'
            linkdir.symlink_to(folder, target_is_directory=True)
            for output, commit in (
                ('relative', '0' * 40), (ROOT / 'inside', '0' * 40),
                (linkdir / 'output', '0' * 40), (folder / 'output', 'abc'),
            ):
                with self.subTest(output=str(output)), self.assertRaises(ValueError):
                    qualifier._context(output, commit)

    def test_actual_vm_frame_projection_uses_full_original_tuple(self):
        import gzip
        from hepta import hia_owned_scalar_wrappers as owned
        path = ROOT / 'experiments/hia_owned_scalar_wrappers/source-vm-protocol-observation.v2.json.gz'
        raw = path.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), 'd1e9e57970cc5606c796b742a95375fda60889c27e19b2e58cf490c05d97586e')
        sample = json.loads(gzip.decompress(raw))
        state = bytes.fromhex(sample['state_hex'])
        source = (ROOT / 'examples/hia_bootstrap/owned_scalar_wrappers.hepta').read_bytes()
        data = bytes.fromhex(sample['input_hex'])
        binding = owned.Binding.create(data, source, state[-152:-136], base_offset=sample['base_offset'])
        result = owned.decode_batch(state, sample['returned'], binding)
        self.assertEqual(child.observables(result), sample['reference'])
        self.assertEqual(sample['origin']['source_vm_result_sha256'],
                         '9c1b7ab706ad6bfe00756a76e1689404a81b2f0b8651f4c6b73b4f4a1b211233')
        self.assertEqual(sample['base_offset'], 19)

    def test_unplanned_or_unbound_entry_refuses_before_pointer_reads(self):
        harness = object.__new__(child.Harness)
        harness.active = None
        harness.allowed = []
        with patch.object(ctypes, 'string_at', side_effect=AssertionError('pointer read forbidden')):
            with self.assertRaisesRegex(ValueError, 'unplanned'):
                harness.ffi(None, 0, 0, 0, 0, 0, 0)
            harness.active = {'label': 'source-only', 'raw': b'', 'base_offset': 0}
            with self.assertRaisesRegex(ValueError, 'not an admitted'):
                harness.ffi(None, 0, 0, 0, 0, 0, 0)

    def test_archive_preserves_link_text_without_following_it(self):
        import tarfile
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'source'
            output = root / 'output'
            base = output / 'qualification'
            artifacts = output / 'artifacts'
            for directory in (source, base, artifacts):
                directory.mkdir(parents=True)
            (source / 'source.py').write_bytes(b'# source-only archive control\n')
            (base / 'original.raw').write_bytes(b'original')
            (base / 'mutated-link').symlink_to('/missing-source-only-owned-link-target')
            context = {'base': base, 'artifacts': artifacts, 'output': output}
            with patch.object(qualifier, 'ROOT', source), patch.object(
                qualifier, 'QUALIFIED_SOURCE_FILES', ('source.py',)):
                receipt = qualifier._archive(context, {'status': 'SOURCE_ONLY_ARCHIVE_CONTROL'})
            self.assertEqual(receipt['status'], 'ARCHIVE_CONTENTS_VERIFIED')
            self.assertTrue(receipt['is_backup_not_original_physical_owner'])
            with tarfile.open(receipt['path'], 'r:gz') as archive:
                member = archive.getmember('qualification/mutated-link')
                self.assertTrue(member.issym())
                self.assertEqual(member.linkname, '/missing-source-only-owned-link-target')
                manifest = json.load(archive.extractfile('ARCHIVE_CONTENTS.json'))
                row = next(item for item in manifest['payloads'] if item['path'] == member.name)
                self.assertEqual(row['kind'], 'symlink')
                self.assertEqual(row['sha256'], sha256(member.linkname.encode()).hexdigest())
            self.assertFalse((output / 'completion.json').exists())
