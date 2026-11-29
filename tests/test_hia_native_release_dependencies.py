"""Regression gates for registered native release source/publication closure."""
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools.hia_native_release_dependencies import (
    TABLE, check_authorities, read_source_table, release_dependencies,
)

ROOT = Path(__file__).resolve().parents[1]


class NativeReleaseDependencyTests(unittest.TestCase):
    def test_every_declared_output_and_captured_source_is_registered(self):
        dependency = release_dependencies(ROOT)
        self.assertIn('runtime', dependency['registered_dags'])
        self.assertIn('service_slot_lease', dependency['registered_dags'])
        self.assertIn('service_slot_lease_entry', dependency['registered_dags'])
        self.assertNotIn('future', dependency['registered_dags'])
        self.assertNotIn('generation_lease', dependency['registered_dags'])
        check_authorities(ROOT, dependency['required_sources'])

    def test_omitting_runtime_cannot_pass_a_complete_source_declaration(self):
        dependency = release_dependencies(ROOT)
        for omitted in ('runtime', 'value', 'service_slot_lease', 'service_slot_lease_entry', 'worker_compat'):
            names = [name for name in dependency['registered_dags'] if name != omitted]
            with self.subTest(omitted=omitted), self.assertRaisesRegex(
                    ValueError, 'publications differ from source table'):
                release_dependencies(ROOT, names=names)

    def test_stage14_registration_repairs_the_stale_header_and_preserves_other_stages(self):
        from tools.generate_hia_generation_lease_native_release import register_stage
        # This regression belongs to the immutable historical stage-14 domain.
        original = (ROOT / 'tests/fixtures/hia_release_stage_original_d1a62d1/'
                    'current_fourteen_stage_sources.tsv.txt').read_bytes()
        from hashlib import sha256
        self.assertEqual(sha256(original).hexdigest(),
                         'dc743c86cbcfb7a9b7953bfd9a8c44b79190b7295b6dfd5072f251526b6042f2')
        stage = [line.split('\t') for line in original.decode('ascii').splitlines()[1:]
                 if line.split('\t')[1] == '14']
        paths = ['examples/hia_bootstrap/' + row[4] for row in stage if row[0] == 'compile']
        resources = [row[2] for row in stage if row[0] == 'resource']
        published = [row[2] for row in stage if row[0] == 'output']
        records = original.decode('ascii').splitlines()[1:]
        retained = [line for line in records if int(line.split('\t')[1]) != 14]
        with tempfile.TemporaryDirectory(prefix='hia-release-registration-') as temporary:
            root = Path(temporary)
            table = root / TABLE
            table.parent.mkdir(parents=True)
            # This is the original broken aggregate: stage 14 rows with a stage 13 header.
            table.write_bytes(b'stage\t13\t81\n' + original.split(b'\n', 1)[1])
            with self.assertRaisesRegex(ValueError, 'stage out of range'):
                read_source_table(table.read_bytes())
            register_stage(paths, resources, published, root=root)
            first = table.read_bytes()
            actual = read_source_table(first)
            self.assertEqual(actual['stages'], 14)
            self.assertEqual(actual['publications'][-3:], published)
            self.assertEqual([line for line in first.decode('ascii').splitlines()[1:]
                              if int(line.split('\t')[1]) != 14], retained)
            register_stage(paths, resources, published, root=root)
            self.assertEqual(table.read_bytes(), first)



class NativeMemberCaptureDependencyTests(unittest.TestCase):
    def test_complete_compatibility_member_captures_have_exact_sources_and_products(self):
        from tools.hia_native_release_dependencies import read_recipe
        from tools.generate_hia_worker_compat_release import RECIPE, SOURCES, OUTPUTS
        record = read_recipe((ROOT / RECIPE).read_bytes())
        self.assertEqual(record['sources'], sorted(SOURCES))
        self.assertEqual(record['publications'], list(OUTPUTS))
        self.assertEqual(record['nodes'], 958)
        self.assertEqual(len(SOURCES), 57)
        for number in ('1', '2'):
            self.assertIn('examples/hia_bootstrap/worker_install_v' + number +
                          '_service_slot_lease.hiastd', record['sources'])

    def test_unknown_member_capture_tag_is_refused_at_each_complete_node(self):
        import struct
        from tools.hia_native_release_dependencies import read_recipe
        from tools.generate_hia_worker_compat_release import RECIPE
        original = (ROOT / RECIPE).read_bytes()
        nodes, = struct.unpack_from('<Q', original, 8)
        cursor, checked = 24, 0
        for index in range(nodes):
            op, identity, argc, size = struct.unpack_from('<4Q', original, cursor)
            cursor += 32
            if op == 1 and original[cursor:cursor + 8] == b'HIAMUL01':
                changed = bytearray(original)
                changed[cursor:cursor + 8] = b'HIAMUL02'
                with self.subTest(node=index), self.assertRaisesRegex(
                        ValueError, 'invalid native source capture operation'):
                    read_recipe(bytes(changed))
                checked += 1
            cursor += argc * 8 + size
        self.assertEqual(cursor, len(original))
        self.assertEqual(checked, 4)


class WorkerCompatibilityStageDomainTests(unittest.TestCase):
    EXPECTED = (
        'helpers', 'report', 'execution_observation', 'core_lowering', 'core_emitter',
        'byte_wrapper', 'machine_object', 'profile', 'identity', 'read', 'readonly',
        'native', 'evaluate_replay', 'evaluate_intake', 'evaluate_full', 'entry',
        'service_slot_lease',
    )

    def test_both_protocols_capture_all_seventeen_distinct_graph_paths(self):
        from tools.generate_hia_worker_compat_release import protocol_sources, SOURCES
        from tools.hia_worker_protocols import protocol, recipe_path
        captured = []
        for number in ('01', '02'):
            selected = protocol(number)
            graphs = tuple(recipe_path(number, kind) for kind in self.EXPECTED)
            expected = tuple('examples/hia_bootstrap/' + selected.install_stem + '_' + kind + '.hepta'
                             for kind in ('owner', 'dag', 'owner_packer', 'entry',
                                          'entry_packer', 'entry_bind'))
            expected += (selected.manifest_source, selected.manifest_table, *graphs)
            self.assertEqual(protocol_sources(number), expected)
            self.assertEqual(len(expected), 25)
            for name in graphs:
                self.assertIn(name, SOURCES)
                self.assertTrue((ROOT / name).is_file(), name)
            captured.extend(graphs)
        self.assertEqual(len(set(captured)), 34)
        for number in ('03', '00', None):
            with self.subTest(number=number), self.assertRaisesRegex(ValueError, 'source domain'):
                protocol_sources(number)

    def test_missing_reordered_replaced_or_additional_stage_is_refused(self):
        from tools import generate_hia_worker_compat_release as author
        self.assertEqual(author.STAGES, self.EXPECTED)
        changed = (
            self.EXPECTED[:-1],
            (*self.EXPECTED[:-1], 'foreign_stage'),
            (*self.EXPECTED, 'foreign_stage'),
            (self.EXPECTED[1], self.EXPECTED[0], *self.EXPECTED[2:]),
        )
        for stages in changed:
            with self.subTest(stages=stages), mock.patch.object(author, 'STAGES', stages):
                with self.assertRaisesRegex(ValueError, 'source domain'):
                    author.protocol_sources('01')

    def test_service_slot_lease_recipe_is_exact_for_each_protocol(self):
        from tools.generate_hia_worker_install_service_slot_lease import build_recipe, outputs
        from tools.hia_worker_protocols import recipe_path
        from tools.generate_hia_worker_install_recipes import WorkerRecipe
        from tools.generate_hia_worker_install_service_slot_lease import service_slot_lease
        for number in ('01', '02', '03'):
            with self.subTest(protocol=number):
                recipe = build_recipe(protocol=number)
                direct = WorkerRecipe(number)
                service_slot_lease(direct)
                direct.release_dead_views()
                raw = recipe.binary()
                self.assertEqual(raw, direct.binary())
                self.assertEqual(recipe.published,
                                 ['service-slot-lease-capsule.bin',
                                  'service-slot-lease.json', 'hia-service-slot-lease'])
                path = recipe_path(number, 'service_slot_lease')
                self.assertEqual(outputs(protocol=number), {path: raw})
                self.assertEqual((ROOT / path).read_bytes(), raw)
                self.assertEqual(len(recipe.nodes), 762)

if __name__ == '__main__':
    unittest.main()
