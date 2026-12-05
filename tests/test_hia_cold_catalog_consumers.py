"""Data-only catalog controls; synthetic reports grant no native qualification."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import textwrap
import unittest
from unittest.mock import patch

from tools import export_hia_native_cold_bootstrap as exporter
from tools import read_hia_exec_release as reader
from tools import hia_c2_source_history as history

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/hia_cold_catalog_consumers'
ORIGINALS = {
    'export_hia_native_cold_bootstrap': (37417, '39f02e62a30e7e7ece8eb08a1c70cb287ff8e6c9a999f5a6bef733ccb012c5c4'),
    'read_hia_exec_release': (64973, '13f1375f16b812e4981d03fcf10d593f09e6a0ff89be71b8e70a9bb1aa250dbb'),
}
CURRENT_PIN = (10674, '87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b')
PRIOR_PIN = (10674, '016f1642c7b46d513c125c688d0d1972c36a035e3e945d9672188c9e6f271963')


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode('utf-8')


def dump(node):
    return ast.dump(node, include_attributes=False)


def statement(source):
    return ast.parse(source).body[0]


def original(name):
    raw = (FIXTURES / (name + '_150231d.py.txt')).read_bytes()
    if (len(raw), sha256(raw).hexdigest()) != ORIGINALS[name]:
        raise ValueError('complete original consumer fixture changed before execution')
    namespace = {'__name__': 'frozen_catalog_consumer'}
    exec(compile(raw, name + '_150231d.py.txt', 'exec'), namespace)
    return raw, namespace


class ColdCatalogConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata_raw = (ROOT / history.METADATA).read_bytes()
        cls.metadata = json.loads(cls.metadata_raw)
        cls.prior = json.loads(history.metadata_predecessor(cls.metadata_raw))
        cls.entries = cls.metadata['native_cold_qualification']['phase_plan_catalog']
        cls.old_entries = cls.prior['native_cold_qualification']['phase_plan_catalog']

    def test_complete_reviewed_catalog_and_only_the_two_framing_changes(self):
        for entries, expected in ((self.entries, CURRENT_PIN), (self.old_entries, PRIOR_PIN)):
            raw = encoded(entries)
            self.assertEqual((len(raw), sha256(raw).hexdigest()), expected)
        self.assertEqual(sum(row['node_count'] for row in self.old_entries), 479882)
        self.assertEqual(sum(row['node_count'] for row in self.entries), 479890)
        changed = []
        for prior, current in zip(self.old_entries, self.entries):
            if prior != current:
                changed.append(current['id'])
                if current['id'] == 'reference-core':
                    self.assertEqual(current['node_count'], prior['node_count'])
                    self.assertEqual(current['node_count'], 504)
                    self.assertEqual(prior['plan_sha256'],
                                     '1234727c5f130d51412fa2eaa7bd83d83fbc004cd1e8f86cf802a0cfedacc115')
                    self.assertEqual(current['plan_sha256'],
                                     'c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125')
                else:
                    self.assertEqual(current['node_count'] - prior['node_count'], 4)
                self.assertEqual({k: v for k, v in prior.items() if k not in ('node_count', 'plan_sha256')},
                                 {k: v for k, v in current.items() if k not in ('node_count', 'plan_sha256')})
        self.assertEqual(changed, ['reference-names', 'reference-core', 'base'])
        for consumer in (exporter, reader):
            self.assertEqual(consumer.reviewed_phase_catalog(self.entries), 479890)
        self.assertEqual(history.reviewed_phase_catalog(self.entries, metadata=self.metadata_raw), 479890)
        self.assertEqual(exporter.reviewed_preparation_metadata(self.metadata_raw), 479890)

    def test_current_consumers_refuse_old_same_sum_foreign_type_and_order_variants(self):
        variants = [self.old_entries, tuple(self.entries), self.entries[:-1],
                    list(reversed(self.entries)), self.entries + [self.entries[0]]]
        redistributed = copy.deepcopy(self.entries)
        redistributed[0]['node_count'] += 1
        redistributed[1]['node_count'] -= 1
        self.assertEqual(sum(row['node_count'] for row in redistributed), 479890)
        variants.append(redistributed)
        for index in (0, 1, 59):
            for key, value in (('node_count', True), ('node_count', float(self.entries[index]['node_count'])),
                               ('node_count', 0), ('plan_sha256', '0' * 64), ('id', 'foreign'),
                               ('label', 'different'), ('family', 'foreign'), ('kind', 'qualification'),
                               ('extra', 'unreviewed')):
                changed = copy.deepcopy(self.entries)
                changed[index][key] = value
                if changed != self.entries or type(value) is float:
                    variants.append(changed)
        missing = copy.deepcopy(self.entries)
        del missing[0]['label']
        variants.append(missing)
        for consumer in (exporter, reader):
            for index, entries in enumerate(variants):
                with self.subTest(consumer=consumer.__name__, variant=index), self.assertRaises(ValueError):
                    consumer.reviewed_phase_catalog(entries)

    def test_exporter_binds_complete_actual_metadata_not_just_its_catalog(self):
        variants = [history.metadata_predecessor(self.metadata_raw), self.metadata_raw + b'\n',
                    self.metadata_raw[:-1], encoded(self.metadata)]
        changed = copy.deepcopy(self.metadata)
        changed['native_cold_qualification']['qualification_wall_limit_seconds'] = 181
        variants.append(encoded(changed))
        changed = copy.deepcopy(self.metadata)
        changed['profile'] = 'unreviewed'
        variants.append(encoded(changed))
        for raw in variants:
            self.assertNotEqual(raw, self.metadata_raw)
            with self.subTest(sha256=sha256(raw).hexdigest()), \
                    self.assertRaisesRegex(ValueError, 'complete reviewed native preparation metadata'):
                exporter.reviewed_preparation_metadata(raw)

    def test_full_original_consumers_and_every_unmodified_check_remain_recoverable(self):
        for name, consumer in (('export_hia_native_cold_bootstrap', exporter),
                               ('read_hia_exec_release', reader)):
            raw, _ = original(name)
            self.assertEqual((len(raw), sha256(raw).hexdigest()), ORIGINALS[name])
            prior = ast.parse(raw)
            current = ast.parse(Path(consumer.__file__).read_bytes())
            added_functions = {'reviewed_phase_catalog'}
            added_constants = {'CURRENT_PHASE_CATALOG_PIN', 'CURRENT_QUALIFICATION_NODES'}
            if consumer is exporter:
                added_functions.add('reviewed_preparation_metadata')
                added_constants.add('CURRENT_NATIVE_METADATA_PIN')
            removed_functions, removed_constants = set(), set()
            retained = []
            for node in current.body:
                if isinstance(node, ast.FunctionDef) and node.name in added_functions:
                    removed_functions.add(node.name)
                elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                        and isinstance(node.targets[0], ast.Name) and node.targets[0].id in added_constants:
                    removed_constants.add(node.targets[0].id)
                else:
                    retained.append(node)
            self.assertEqual(removed_functions, added_functions)
            self.assertEqual(removed_constants, added_constants)
            current.body = retained
            functions = {node.name: node for node in current.body if isinstance(node, ast.FunctionDef)}
            old_functions = {node.name: node for node in prior.body if isinstance(node, ast.FunctionDef)}
            if consumer is exporter:
                current_fn, old_fn = functions['check_preparation'], old_functions['check_preparation']
                expected_guard = copy.deepcopy(old_fn.body[0])
                expected_guard.value.args[0].values[-1:] = ast.parse(
                    "type(prep.get('qualification_nodes')) is int and "
                    "prep['qualification_nodes'] == CURRENT_QUALIFICATION_NODES", mode='eval').body.values
                self.assertEqual(dump(current_fn.body[0]), dump(expected_guard))
                current_fn.body[0] = copy.deepcopy(old_fn.body[0])
                capture = statement("metadata_raw = source.read('docs/HIA_NATIVE_SELFHOST_METADATA.json', prep['metadata'])")
                binding = statement("need(prep['qualification_nodes'] == reviewed_preparation_metadata(metadata_raw), "
                                    "'preparation node count differs from its complete reviewed catalog')")
                positions = [i for i, node in enumerate(current_fn.body) if dump(node) == dump(capture)]
                self.assertEqual(len(positions), 1)
                index = positions[0]
                self.assertEqual(dump(current_fn.body[index + 1]), dump(binding))
                current_fn.body[index:index + 2] = [
                    statement("source.read('docs/HIA_NATIVE_SELFHOST_METADATA.json', prep['metadata'])")]
            else:
                current_fn, old_fn = functions['native_report'], old_functions['native_report']
                replacement = statement('reviewed_phase_catalog(entries)')
                positions = [i for i, node in enumerate(current_fn.body) if dump(node) == dump(replacement)]
                self.assertEqual(len(positions), 1)
                old_checks = [node for node in old_fn.body if isinstance(node, ast.Expr)
                              and isinstance(node.value, ast.Call) and any(
                                  isinstance(arg, ast.Constant) and arg.value ==
                                  'unchanged native sixty-phase / 479882-node catalog required'
                                  for arg in node.value.args)]
                self.assertEqual(len(old_checks), 1)
                current_fn.body[positions[0]] = copy.deepcopy(old_checks[0])
            self.assertEqual(dump(current), dump(prior))
            # This complete AST comparison also retains every original import:
            # neither current reader acquires a runtime repository dependency.

    def synthetic_report(self, metadata):
        # Only parser boundary data, never persisted or passed to a build.
        from tools.generate_hia_native_observer import reference_image
        compiler = b'synthetic catalog parser control; no native product'
        sources = {'unit-control-only': 'a' * 64}
        report = {
            'schema': reader.NATIVE_COLD, 'status': 'NATIVE_COLD_SELFHOST_REPLAY_PASS',
            'returncode': 0, 'profile': metadata['profile'], 'source_manifest': sources,
            'checks': {name: True for name in metadata['native_cold_qualification']['checks']},
            'qualification_wall_limit_seconds': 180, 'cleanup_wall_limit_seconds': 3,
            'nested_wall_elapsed_ns': 1, 'cleanup_wall_elapsed_ns': 0,
            'generation_sha256': [sha256(compiler).hexdigest()] * 3,
            'modified_generation_sha256': ['b' * 64, 'c' * 64, 'c' * 64],
            'seed_sha256': 'd' * 64, 'native_flat_observer_hex': reference_image().hex(),
            'scheduler': {'phase_workers': 2, 'archive_workers': 1,
                'max_pending_archives': 2, 'max_unsealed_phases': 4, 'peak_phase_workers': 2,
                'peak_archive_workers': 1, 'peak_pending_archives': 2, 'peak_unsealed_phases': 4},
            'qualification_families': {name: {'original': True, 'modified': True}
                for name in ('capacity', 'cfg', 'elf', 'chain', 'owned', 'bulk', 'loan',
                    'resource', 'tail', 'select', 'effects', 'multi', 'keyword', 'signed',
                    'scalar-casts', 'explicit-traps', 'cli', 'names', 'exports')},
            'phases': [{**row, 'nodes_retained': row['node_count'], 'returncode': 0,
                'cleanup_complete': True, 'sealed': True, 'journal_sha256': 'e' * 64,
                'archive_sha256': 'f' * 64}
                for row in metadata['native_cold_qualification']['phase_plan_catalog']],
        }
        return report, compiler, sources

    def test_native_report_uses_current_catalog_and_preserves_original_reader_semantics(self):
        report, compiler, sources = self.synthetic_report(self.metadata)
        self.assertEqual(reader.native_report(encoded(report), compiler, self.metadata, sources), report)
        _, old_reader = original('read_hia_exec_release')
        old_report, old_compiler, old_sources = self.synthetic_report(self.prior)
        self.assertEqual(old_reader['native_report'](encoded(old_report), old_compiler, self.prior, old_sources),
                         old_report)
        with self.assertRaisesRegex(ValueError, '479882-node'):
            old_reader['native_report'](encoded(report), compiler, self.metadata, sources)
        with self.assertRaisesRegex(ValueError, 'complete reviewed native phase catalog'):
            reader.native_report(encoded(old_report), old_compiler, self.prior, old_sources)

    def test_native_report_retains_actual_receipt_budget_identity_phase_and_cleanup_refusals(self):
        report, compiler, sources = self.synthetic_report(self.metadata)
        changes = [
            lambda r: r.update(status='FAIL'),
            lambda r: r.update(returncode=124),
            lambda r: r['checks'].__setitem__(next(iter(r['checks'])), False),
            lambda r: r.update(qualification_wall_limit_seconds=181),
            lambda r: r.update(cleanup_wall_limit_seconds=4),
            lambda r: r.update(nested_wall_elapsed_ns=180000000001),
            lambda r: r.update(cleanup_wall_elapsed_ns=3000000001),
            lambda r: r['generation_sha256'].__setitem__(0, '0' * 64),
            lambda r: r['modified_generation_sha256'].__setitem__(2, 'b' * 64),
            lambda r: r.update(native_flat_observer_hex='00' * 1107),
            lambda r: r['scheduler'].update(max_pending_archives=3),
            lambda r: r['qualification_families']['capacity'].update(modified=False),
            lambda r: r['phases'].pop(),
            lambda r: r['phases'].__setitem__(1, copy.deepcopy(r['phases'][0])),
            lambda r: r['phases'][0].update(archive_sha256='0' * 64),
            lambda r: r['phases'][0].update(journal_sha256='0' * 64),
            lambda r: r['phases'][0].update(nodes_retained=0),
            lambda r: r['phases'][0].update(returncode=True),
            lambda r: r['phases'][0].update(cleanup_complete=False),
            lambda r: r['phases'][0].update(sealed=False),
            lambda r: r['phases'][0].update(plan_sha256='a' * 64),
            lambda r: r['phases'].reverse(),
            lambda r: r.update(source_manifest={}),
        ]
        for index, change in enumerate(changes):
            changed = copy.deepcopy(report)
            change(changed)
            with self.subTest(variant=index), self.assertRaises(ValueError):
                reader.native_report(encoded(changed), compiler, self.metadata, sources)
        with self.assertRaisesRegex(ValueError, 'duplicate JSON'):
            reader.native_report(b'{"schema":"foreign",' + encoded(report)[1:],
                                 compiler, self.metadata, sources)
        with self.assertRaises(ValueError):
            reader.native_report(encoded(report).replace(b'"cleanup_wall_elapsed_ns":0',
                                                        b'"cleanup_wall_elapsed_ns":-0'),
                                 compiler, self.metadata, sources)

    def test_new_regressions_and_complete_historical_fixtures_are_source_authority(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        paths = ['tests/test_hia_cold_catalog_consumers.py',
                 'tools/export_hia_native_cold_bootstrap.py',
                 'tools/read_hia_exec_release.py'] + [
            'tests/fixtures/hia_cold_catalog_consumers/' + name + '_150231d.py.txt'
            for name in ORIGINALS]
        for name in paths:
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file())


class CurrentCompilerReadbackTests(unittest.TestCase):
    """Actual source admission and synthetic checks of the unchanged image loop.

    The synthetic bytes exercise only each comparison in the original loop.
    They are never a compiler artifact or a cold qualification receipt.
    """

    @classmethod
    def setUpClass(cls):
        cls.workflow = (ROOT / history.COLD_WORKFLOW).read_bytes()
        cls.code = textwrap.dedent(cls.workflow.decode().split(
            "          python -I -B - <<'PY_READBACK'\n", 1)[1].split(
                '          PY_READBACK\n', 1)[0])
        body = ast.parse(cls.code).body
        budget = statement("assert cold['qualification_wall_limit_seconds'] == 180 "
                           "and cold['cleanup_wall_limit_seconds'] == 3")
        before, = (i for i, node in enumerate(body) if dump(node) == dump(budget))
        after, = (i for i, node in enumerate(body) if isinstance(node, ast.For))
        cls.identity_nodes = body[before + 1:after]
        cls.image_loop = body[after]
        cls.declaration = (ROOT / 'docs/HIA_NATIVE_NDU_RANK_BUILD.json').read_bytes()
        cls.source = (ROOT / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()

    def expectation(self, declaration=None, source=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'docs').mkdir()
            (root / 'examples/hia_bootstrap').mkdir(parents=True)
            (root / 'docs/HIA_NATIVE_NDU_RANK_BUILD.json').write_bytes(
                self.declaration if declaration is None else declaration)
            (root / 'examples/hia_bootstrap/selfhost.hepta').write_bytes(
                self.source if source is None else source)
            namespace = {'Path': Path, 'sha256': sha256, 'json': json, 'os': os}
            with patch.dict(os.environ, {'GITHUB_WORKSPACE': str(root)}):
                exec(compile(ast.Module(body=copy.deepcopy(self.identity_nodes), type_ignores=[]),
                             'actual-current-readback-source-admission', 'exec'), namespace)
            return namespace['expected']

    def test_actual_source_uses_the_preexisting_complete_compiler_declaration(self):
        self.assertEqual((len(self.declaration), sha256(self.declaration).hexdigest()),
                         (18096, 'd8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76'))
        self.assertEqual((len(self.source), sha256(self.source).hexdigest()),
                         (474309, '658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e'))
        expected = json.loads(self.declaration)['current_construction']['compiler']
        self.assertEqual(expected, {'bytes': 645560,
            'sha256': '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'})
        self.assertEqual(self.expectation(), expected)

    def test_unknown_truncated_extended_and_same_length_sources_are_refused(self):
        variants = (self.source[:-1], self.source + b'\n',
                    bytes([self.source[0] ^ 1]) + self.source[1:])
        for source in variants:
            with self.subTest(sha256=sha256(source).hexdigest()), self.assertRaises(AssertionError):
                self.expectation(source=source)

    def test_changed_or_resigned_declarations_cannot_supply_the_expected_image(self):
        changed_source = self.source + b'\n'
        resigned_source = json.loads(self.declaration)
        resigned_source['source_files']['examples/hia_bootstrap/selfhost.hepta'] = sha256(changed_source).hexdigest()
        changed_image = json.loads(self.declaration)
        changed_image['current_construction']['compiler'] = {'bytes': 1, 'sha256': '0' * 64}
        variants = ((self.declaration + b'\n', self.source),
                    (encoded(changed_image), self.source),
                    (encoded(resigned_source), changed_source))
        for declaration, source in variants:
            with self.subTest(sha256=sha256(declaration).hexdigest()), self.assertRaises(AssertionError):
                self.expectation(declaration=declaration, source=source)

    def test_every_other_original_workflow_byte_and_all_limits_are_unchanged(self):
        lines = self.code.splitlines(keepends=True)
        identity = ''.join(lines[self.identity_nodes[0].lineno - 1:self.identity_nodes[-1].end_lineno])
        physical = ''.join('          ' + line for line in identity.splitlines(keepends=True)).encode()
        prior = ("          expected = {'bytes': 641344, 'sha256': "
                 "'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}\n").encode()
        self.assertEqual(self.workflow.count(physical), 1)
        restored = self.workflow.replace(physical, prior, 1)
        self.assertEqual((len(restored), sha256(restored).hexdigest()),
                         (20913, 'c285dddf92d8db085f4bca5018c407b6a8ee98ea4a9ba3bc07827c8d5ebe2845'))

    def test_unchanged_generation_loop_checks_each_complete_image_and_chain_pin(self):
        compiler = b'synthetic image-loop data only; no native qualification\x00'
        expected = {'bytes': len(compiler), 'sha256': sha256(compiler).hexdigest()}
        program = compile(ast.Module(body=[copy.deepcopy(self.image_loop)], type_ignores=[]),
                          'unchanged-current-readback-image-loop', 'exec')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / 'cold-chain/cold/qualification/base'
            base.mkdir(parents=True)
            chain = {'generations': {name: dict(expected) for name in ('B1', 'B2', 'B3')}}
            namespace = {'root': root, 'expected': expected, 'chain': chain, 'sha256': sha256}
            for name in ('B1', 'B2', 'B3'):
                (base / (name + '.flat')).write_bytes(compiler)
            exec(program, namespace)
            for name in ('B1', 'B2', 'B3'):
                path = base / (name + '.flat')
                path.write_bytes(compiler[:-1] + b'!')
                with self.subTest(image=name), self.assertRaises(AssertionError):
                    exec(program, namespace)
                path.write_bytes(compiler)
                for key, value in (('bytes', len(compiler) + 1), ('sha256', '0' * 64)):
                    chain['generations'][name][key] = value
                    with self.subTest(chain=name, field=key), self.assertRaises(AssertionError):
                        exec(program, namespace)
                    chain['generations'][name] = dict(expected)


if __name__ == '__main__':
    unittest.main()
