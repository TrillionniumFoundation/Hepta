"""Original-stage custody and current DAG catalog controls."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from tools.generate_hia_release_extension_catalog import (
    generated_table, BASE_GROUPS, HISTORICAL_BASE_GROUPS, EXTENSION_STAGES,
)
from tools.hia_native_release_dependencies import (
    TABLE, PROGRAMS, registered_dags, release_dependencies, read_source_table,
)
from tools.hia_release_stage_source_history import (
    original_stage_inputs, PRIOR_TAKE, FIXTURE_TABLE, TABLE_SHA,
)

ROOT = Path(__file__).resolve().parents[1]
BASELINE = 'tests/fixtures/hia_release_stage_original_d1a62d1/current_fourteen_stage_sources.tsv.txt'


CURRENT_BASELINE = 'tests/fixtures/hia_release_stage_current_9cd_sources.tsv.txt'
CURRENT_BASELINE_SHA = '2934e32002f481a5e1ba17da72d908695be36d28cc5ee0838a28e4dcc976f719'

# Exact pre-collection/wheel registration; this remains a separate test domain.
CURRENT_BASELINE_DAGS = (
    'safe',
    'constructor',
    'core',
    'additional',
    'helper_extensions',
    'agent_helpers',
    'core_companions',
    'controller',
    'runtime',
    'value',
    'value_extension',
    'llvm_engine',
    'llvm_budget',
    'llvm_public',
    'proof',
    'background_core',
    'background_rank',
    'generation_sidecar',
    'generation_frontend',
    'generation_prepare',
    'generation_root',
    'service_slot_lease',
    'service_slot_lease_entry',
    'ndu_evaluator',
    'carrier_policies',
    'worker_compat',
)


@contextmanager
def captured_catalog(names, raw):
    """Data-only view of one explicit registration domain, without imports."""
    with tempfile.TemporaryDirectory(prefix='hia-catalog-domain-') as directory:
        root = Path(directory)
        owner = root / 'tools/generate_hia_release_owner.py'
        owner.parent.mkdir(parents=True)
        owner.write_text('RELEASE_DAGS = ' + repr(tuple(names)) + '\n', encoding='ascii')
        paths = [PROGRAMS + 'release_stage_' + name + '.hiastd' for name in names]
        for name in paths:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        table = root / TABLE
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_bytes(raw)
        yield root


class CurrentReleaseCatalogControls(unittest.TestCase):
    def test_all_twenty_six_parent_groups_and_fixed_extensions_are_preserved(self):
        original = (ROOT / CURRENT_BASELINE).read_bytes()
        self.assertEqual(sha256(original).hexdigest(), CURRENT_BASELINE_SHA)
        tracked = (ROOT / TABLE).read_bytes()
        read_source_table(tracked)
        old_rows = original.decode('ascii').splitlines()
        previous_extensions = {
            'helper_extensions': 27, 'agent_helpers': 28, 'core_companions': 29,
            'ndu_evaluator': 30, 'carrier_policies': 31, 'worker_compat': 32,
        }
        names = registered_dags(ROOT)
        self.assertEqual(names, (*CURRENT_BASELINE_DAGS, 'collection', 'native_wheel'))
        legacy_rows = [row for row in tracked.decode('ascii').splitlines()[1:]
                       if int(row.split('\t')[1]) <= 32]
        legacy_count = sum(row.startswith('output\t') for row in legacy_rows)
        legacy_projection = (
            '\n'.join([f'stage\t32\t{legacy_count}', *legacy_rows]) + '\n'
        ).encode('ascii')
        domains = (
            (CURRENT_BASELINE_DAGS, 'current-twenty-six',
             previous_extensions, (32, 140), legacy_projection),
            (names, 'current-native-wheel-thirty-four',
             {**previous_extensions, 'collection': 33, 'native_wheel': 34},
             (34, 147), tracked),
        )
        for domain_names, profile, extensions, counts, expected_tracked in domains:
            with self.subTest(profile=profile), captured_catalog(domain_names, original) as root:
                current, report = generated_table(root)
                kept = [row for row in current.decode('ascii').splitlines()[1:]
                        if int(row.split('\t')[1]) <= 26]
                self.assertEqual(
                    ('\n'.join([old_rows[0], *kept]) + '\n').encode('ascii'), original)
                self.assertEqual(report['registered_dags'], list(domain_names))
                self.assertEqual(report['catalog_profile'], profile)
                self.assertEqual(report['preserved_stage_groups'], list(range(1, 27)))
                self.assertEqual(report['extension_stages'], extensions)
                self.assertEqual((report['stages'], report['publications']), counts)
                # Retain the earlier B7 transition from this frozen fixture.
                expected = current.decode('ascii').splitlines()
                for previous, added in (
                        ('mcp_request_audit_archive.hepta', 'mcp_request_audit_archive_query.hepta'),
                        ('mcp_request_audit_files.hepta', 'mcp_request_audit_history.hepta')):
                    row = 'compile\t11\tcontrollers\t' + previous + '\t' + previous
                    self.assertEqual(expected.count(row), 1)
                    expected.insert(expected.index(row) + 1,
                                    'compile\t11\tcontrollers\t' + added + '\t' + added)
                old_magic = 'framing\t11\t2\tHIARAU01\tindependent-prefix-and-all-source-images'
                self.assertEqual(expected.count(old_magic), 1)
                expected[expected.index(old_magic)] = old_magic.replace('HIARAU01', 'HIARAU03')
                # The current audit author adds batch/index/index_tree and uses
                # HIARAU05. Check each complete inserted row, without borrowing
                # the tracked table as the expected source-domain transition.
                for previous, added in (
                        ('mcp_request_audit_archive_query.hepta', 'mcp_request_audit_batch.hepta'),
                        ('mcp_request_audit_history.hepta', 'mcp_request_audit_index.hepta'),
                        ('mcp_request_audit_index.hepta', 'mcp_request_audit_index_tree.hepta')):
                    row = 'compile\t11\tcontrollers\t' + previous + '\t' + previous
                    added_row = 'compile\t11\tcontrollers\t' + added + '\t' + added
                    self.assertEqual(expected.count(row), 1)
                    self.assertNotIn(added_row, expected)
                    expected.insert(expected.index(row) + 1, added_row)
                audit_magic = old_magic.replace('HIARAU01', 'HIARAU03')
                self.assertEqual(expected.count(audit_magic), 1)
                expected[expected.index(audit_magic)] = audit_magic.replace('HIARAU03', 'HIARAU05')
                # The runtime author captures its three source-builder roles.
                runtime_anchor = ('compile\t12\truntime-0\tndu_evaluator_transport.hepta'
                                  '\tndu_evaluator_transport.hepta')
                self.assertEqual(expected.count(runtime_anchor), 1)
                runtime_rows = [
                    'compile\t12\truntime-0\t' + name + '\t' + name
                    for name in ('selfhost.hepta', 'source_build_packer.hepta',
                                 'source_build_policy.hepta')
                ]
                for row in runtime_rows:
                    self.assertNotIn(row, expected)
                offset = expected.index(runtime_anchor) + 1
                expected[offset:offset] = runtime_rows
                # The ordinary proof SHA source has its own domain name; the
                # cold bootstrap source and every other base row stay intact.
                proof_row = ('compile\t18\tproof-0\tcold_sha256_nonalias.hepta'
                             '\tcold_sha256_nonalias.hepta')
                self.assertEqual(expected.count(proof_row), 1)
                proof_current = proof_row.replace(
                    'cold_sha256_nonalias.hepta', 'proof_cold_sha256_nonalias.hepta')
                self.assertNotIn(proof_current, expected)
                expected[expected.index(proof_row)] = proof_current
                self.assertEqual(('\n'.join(expected) + '\n').encode('ascii'),
                                 expected_tracked)

    def test_retired_pinned_families_cannot_mix_into_current_registration(self):
        names = registered_dags(ROOT)
        self.assertNotIn('future', names)
        self.assertNotIn('generation_lease', names)
        for retired in ('future', 'generation_lease'):
            with self.subTest(retired=retired), captured_catalog(
                    (*names, retired), (ROOT / TABLE).read_bytes()) as root:
                with self.assertRaisesRegex(ValueError, 'retired release DAG'):
                    generated_table(root)

    def test_extension_identity_cannot_move_into_another_reserved_stage(self):
        raw = (ROOT / TABLE).read_bytes()
        swapped = raw.replace(
            b'stage\t27\tnative-release-dag-helper_extensions',
            b'stage\t27\tnative-release-dag-agent_helpers', 1)
        with self.assertRaisesRegex(ValueError, 'extension stage identity'):
            generated_table(ROOT, source_table=swapped)

    def test_current_unrecognized_stage_cannot_be_discarded(self):
        lines = (ROOT / TABLE).read_text('ascii').splitlines()
        _, stages, publications = lines[0].split('\t')
        unknown_stage = int(stages) + 1
        lines[0] = f'stage\t{unknown_stage}\t{publications}'
        malformed = (
            '\n'.join([*lines, f'stage\t{unknown_stage}\tuser-owned-stage']) + '\n'
        ).encode('ascii')
        with self.assertRaisesRegex(ValueError, 'unrecognized stage'):
            generated_table(ROOT, source_table=malformed)


class ReleaseExtensionCatalogControls(unittest.TestCase):
    def test_all_original_fourteen_group_rows_are_preserved_as_whole_input(self):
        original = (ROOT / BASELINE).read_bytes()
        self.assertEqual(sha256(original).hexdigest(),
                         'dc743c86cbcfb7a9b7953bfd9a8c44b79190b7295b6dfd5072f251526b6042f2')
        with captured_catalog(HISTORICAL_BASE_GROUPS, original) as root:
            current, report = generated_table(root)
        old = original.decode('ascii').splitlines()
        kept = [row for row in current.decode('ascii').splitlines()[1:]
                if int(row.split('\t')[1]) <= 14]
        self.assertEqual(('\n'.join([old[0], *kept]) + '\n').encode('ascii'), original)
        self.assertTrue(report['original_fourteen_groups_unchanged'])

    def test_current_catalog_matches_every_actual_registered_publication(self):
        current = (ROOT / TABLE).read_bytes()
        generated, report = generated_table(ROOT)
        self.assertEqual(current, generated)
        closure = release_dependencies(ROOT)
        self.assertEqual(read_source_table(current)['publications'], closure['publications'])
        self.assertEqual(report['publications'], closure['publication_count'])
        self.assertIn('helper_extensions', report['extension_stages'])
        required = set(closure['required_sources'])
        self.assertIn('examples/hia_bootstrap/source_helper_extension_stage.hepta', required)
        self.assertIn('examples/hia_bootstrap/source_helper_manifest.hepta', required)

    def test_current_catalog_regeneration_is_idempotent(self):
        first, _ = generated_table(ROOT)
        second, _ = generated_table(ROOT, source_table=first)
        self.assertEqual(first, second)

    def test_unrecognized_extra_stage_is_not_silently_discarded(self):
        raw = (ROOT / BASELINE).read_bytes()
        lines = raw.decode('ascii').splitlines()
        lines[0] = 'stage\t15\t84'
        malformed = ('\n'.join([*lines, 'stage\t15\tuser-owned-stage']) + '\n').encode('ascii')
        with captured_catalog(HISTORICAL_BASE_GROUPS, malformed) as root:
            with self.assertRaisesRegex(ValueError, 'unrecognized stage'):
                generated_table(root)

    def test_original_take_changes_only_the_explicit_input_binding(self):
        import tests.test_hia_release_stage_plan as original
        actual_path, actual_raw = original.TABLE, original.TABLE.read_bytes()
        with original_stage_inputs(ROOT, original, prior_take=PRIOR_TAKE) as record:
            self.assertEqual(original.TABLE, ROOT / FIXTURE_TABLE)
            self.assertEqual(sha256(original.TABLE.read_bytes()).hexdigest(), TABLE_SHA)
            self.assertEqual(actual_path.read_bytes(), actual_raw)
            self.assertNotEqual(record['physical_initial'][TABLE]['sha256'], TABLE_SHA)
        self.assertEqual(original.TABLE, actual_path)
        self.assertTrue(record['source_initial_terminal_identical'])
        self.assertEqual(record['status'], 'UNCHANGED_AND_RESTORED')
        with self.assertRaisesRegex(ValueError, 'prior_take'):
            with original_stage_inputs(ROOT, original, prior_take='current'):
                self.fail('wrong historical take accepted')



class InitialReleaseCapabilityControls(unittest.TestCase):
    def test_complete_worker_compat_uses_only_explicit_stage_zero_capabilities(self):
        from tools.generate_hia_release_extension_catalog import INITIAL_PRODUCTS, imports
        path = "examples/hia_bootstrap/release_stage_worker_compat.hiastd"
        self.assertEqual(imports((ROOT / path).read_bytes()),
                         ("selfhost.image.bin", "hia-source-build",
                          "hia-subprocess", "hia-source-capture"))
        self.assertEqual(INITIAL_PRODUCTS, frozenset((
            "hia-source-build", "hia-elf-link", "selfhost.image.bin",
            "hia-subprocess", "hia-source-capture")))
        current, report = generated_table(ROOT)
        number = report["extension_stages"]["worker_compat"]
        rows = [row.split("\t") for row in current.decode("ascii").splitlines()
                if row.startswith("need\t" + str(number) + "\t")]
        self.assertEqual(rows, [["need", str(number), "0", name]
                               for name in imports((ROOT / path).read_bytes())])
        self.assertEqual(current, (ROOT / TABLE).read_bytes())

    def test_similar_unknown_runner_and_capture_imports_are_rejected(self):
        import tempfile
        from tools.hia_native_release_dependencies import PROGRAMS, registered_dags
        path = PROGRAMS + "release_stage_worker_compat.hiastd"
        names = [TABLE, "tools/generate_hia_release_owner.py"]
        names += [PROGRAMS + "release_stage_" + name + ".hiastd"
                  for name in registered_dags(ROOT)]
        original = (ROOT / path).read_bytes()
        for product in (b"hia-subprocess", b"hia-source-capture"):
            with self.subTest(product=product), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for name in names:
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((ROOT / name).read_bytes())
                self.assertEqual(original.count(product), 1)
                (root / path).write_bytes(original.replace(product, product[:-1] + b"z", 1))
                with self.assertRaisesRegex(ValueError, "product not yet published"):
                    generated_table(root)
                self.assertEqual((root / TABLE).read_bytes(), (ROOT / TABLE).read_bytes())

if __name__ == '__main__':
    unittest.main()
