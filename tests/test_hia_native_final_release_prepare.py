"""Complete proof-history selection, physical custody, and retained controls."""
from __future__ import annotations
import ast
from copy import deepcopy
import gzip
import json
from pathlib import Path
import unittest
import os
import tempfile
from contextlib import contextmanager
from unittest.mock import patch
from tools import hia_native_final_release_prepare as selected
from tools import hia_borrowed_u64_release_binding as release

ROOT = Path(__file__).resolve().parents[1]

class FinalReleasePreparationTests(unittest.TestCase):
    def setUp(self):
        self.namespaces = selected._namespace_snapshot()
        self.physical = selected.Capture(ROOT)
        self.current = self.physical.read(selected.PROOF.RECIPE)
        for name in selected.PROOF_SOURCES:
            self.physical.read(name)

    def tearDown(self):
        self.physical.verify()
        selected._verify_namespaces(self.namespaces)

    def test_complete_457_evidence_and_seven_builder_inputs_are_read(self):
        observed = selected.Capture(ROOT)
        raw = json.loads(gzip.decompress(observed.read(selected.BRIDGE.EVIDENCE)))
        builder = json.loads(observed.read(selected.BRIDGE.BUILDER_EVIDENCE))
        self.assertEqual(len(raw['source_inputs']), 457)
        self.assertEqual(len(builder['source_inputs']), 7)
        profile = selected.bridge_view().load_profile(ROOT, read=observed.read)
        self.assertIsInstance(profile, dict)
        self.assertTrue(set(raw['source_inputs']) <= set(observed.rows))
        self.assertTrue(set(builder['source_inputs']) <= set(observed.rows))
        self.assertEqual(observed.rows[selected.PROOF.RECIPE][0], self.current)
        observed.verify()
        with self.assertRaisesRegex(ValueError, 'release_stage_proof'):
            selected.BRIDGE.load_profile(ROOT)

    def test_current_proof_requires_its_complete_inverse_and_forward(self):
        owner = selected.ProofReader(ROOT)
        self.assertEqual(owner.current, self.current)
        self.assertEqual(selected.PROOF.pin(owner.previous), selected.PROOF.CONSTANTS['graph_before'])
        self.assertEqual(selected.PROOF.forward(owner.previous, owner.physical.read), self.current)
        self.assertEqual(owner.read(selected.PROOF.RECIPE), owner.previous)
        self.assertEqual(owner.physical.rows[selected.PROOF.RECIPE][0], self.current)
        record = selected.PROOF.metadata(owner.physical.read)[1]
        self.assertEqual(record['original_semantic_groups_status'], 'historical-not-transferred')
        self.assertIs(record['successor_semantics_qualified'], False)
        owner.verify()

    def test_old_truncated_extended_and_corrupt_current_callbacks_refuse(self):
        old = selected.PROOF.predecessor(self.current)
        alternatives = (old, self.current[:-1], self.current + b'\0',
                        bytes((self.current[0] ^ 1,)) + self.current[1:])
        for raw in alternatives:
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                selected.ProofReader(ROOT, lambda name:
                    raw if name == selected.PROOF.RECIPE else (ROOT / name).read_bytes())
        view = selected.bridge_view()
        profile = view.load_profile(ROOT)
        for raw in alternatives:
            with self.subTest(author_bytes=len(raw)), self.assertRaises(ValueError):
                view.retained_graph(raw, 'proof', profile=profile)

    def test_other_historical_evidence_and_builder_mutations_refuse(self):
        evidence = json.loads(gzip.decompress((ROOT / selected.BRIDGE.EVIDENCE).read_bytes()))
        builder = json.loads((ROOT / selected.BRIDGE.BUILDER_EVIDENCE).read_bytes())
        names = sorted(set(evidence['source_inputs']) - {selected.PROOF.RECIPE})
        candidates = (names[0], sorted(builder['source_inputs'])[0],
                      selected.BRIDGE.EVIDENCE, selected.BRIDGE.BUILDER_EVIDENCE)
        for name in candidates:
            before = (ROOT / name).read_bytes()
            for after in (before[:-1], before + b'\0', bytes((before[0] ^ 1,)) + before[1:]):
                with self.subTest(path=name, bytes=len(after)), self.assertRaises(ValueError):
                    selected.bridge_view().load_profile(ROOT, read=lambda item:
                        after if item == name else (ROOT / item).read_bytes())

    def test_original_fourteen_graphs_readonly_and_write_remain_physical_noops(self):
        graph_capture = selected.Capture(ROOT)
        for stage in release.STAGES:
            graph_capture.read((Path(release.BOOT) / ('release_stage_' + stage + '.hiastd')).as_posix())
        for write in (False, True):
            result = selected.prepare(ROOT, write=write)
            self.assertEqual(result['retained_preparation']['retained_graphs_replayed'], 14)
            self.assertIs(result['native_final_proof_selection']['historical_graph_written_to_current_source'], False)
            self.assertIs(result['native_final_proof_selection']['whole_native_delivery_qualified'], False)
            graph_capture.verify()
        self.assertEqual((ROOT / selected.PROOF.RECIPE).read_bytes(), self.current)

    def test_actual_native_records_preserve_all_nine_field_identities(self):
        view = selected.native_bridge_view()
        bridge = view.capture_selection(ROOT)
        generation = view.capture_retained_generation(ROOT)
        for record in (bridge, generation):
            for name, row in record['selection_sources'].items():
                self.assertEqual(row['sha256'], selected.sha256((ROOT / name).read_bytes()).hexdigest())
                self.assertEqual(row['bytes'], len((ROOT / name).read_bytes()))
                self.assertEqual(len(row['identity']), 9)
        view.unchanged(ROOT, bridge)
        view.unchanged_retained_generation(ROOT, generation)
        for checker, record in ((view.unchanged, bridge),
                                (view.unchanged_retained_generation, generation)):
            for field in ('sha256', 'identity'):
                broken = deepcopy(record)
                first = sorted(broken['selection_sources'])[0]
                if field == 'sha256':
                    broken['selection_sources'][first][field] = '0' * 64
                else:
                    broken['selection_sources'][first][field][1] += 1
                with self.subTest(field=field), self.assertRaises(ValueError):
                    checker(ROOT, broken)

    def test_complete_native_factory_and_exact_three_command_successor(self):
        common = selected.common_native_view()
        original_module = common.previous.previous.borrowed.retained
        tree = common.select_main(Path(original_module.__file__).read_bytes())
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'module'
                 and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant)
                 and node.args[1].value == selected.MODULE]
        self.assertEqual(sorted(node.args[0].value for node in calls),
                         ['u64-data-binding-controls', 'u64-release-bindings', 'u64-release-bindings-check'])
        restored = deepcopy(tree)
        for before, after in reversed(selected.command_edits()):
            selected.BINDING.previous.replace(restored, ast.parse(after).body, ast.parse(before).body)
        self.assertEqual(selected.BINDING.previous.dump(selected.command_successor(restored)),
                         selected.BINDING.previous.dump(tree))
        self.assertTrue(callable(common.preparation_function()))
        with self.assertRaises(ValueError):
            selected.command_successor(ast.Module(body=[], type_ignores=[]))

    def test_metadata_views_keep_whole_functions_and_private_callbacks(self):
        view = selected.bridge_derivation_view()
        self.assertEqual(Path(view.__file__), Path(selected.DERIVATION.__file__))
        self.assertIsNot(view, selected.DERIVATION)
        for name in ('validate_preparation_selection', 'product_scope', 'capture_products'):
            self.assertEqual(selected.LOADED._code_shape(getattr(view, name).__code__),
                             selected.LOADED._code_shape(getattr(selected.DERIVATION, name).__code__))
        self.assertIs(view.controls.generation, view.generation)
        self.assertIsNot(view.preparation, selected.NATIVE)
        self.assertIsNot(view.generation.preparation, selected.GENERATION_NATIVE)
        retained = view.controls.retained_function(view.generation,
            'validate_preparation_selection', lambda name: (ROOT / name).read_bytes())
        self.assertIs(retained.__globals__['preparation'], view.generation.preparation)
        self.assertIs(selected.GENERATION.preparation, selected.GENERATION_NATIVE)

    def test_changed_runtime_function_refuses_and_original_namespace_is_restored(self):
        with patch.object(selected.BRIDGE, 'pin', lambda raw: {}):
            with self.assertRaisesRegex(ValueError, 'retained release function'):
                selected.bridge_view()
        self.assertIsInstance(selected.bridge_view(), selected.SimpleNamespace)

    def test_complete_original_eight_borrowed_methods_execute_without_skips(self):
        result = selected.run_borrowed(ROOT)
        self.assertEqual(result['tests'], 8)
        self.assertEqual((result['failures'], result['errors'], result['skips']), (0, 0, 0))
        self.assertEqual(result['native_final_proof_fixture']['actual_current'],
                         selected.PROOF.CONSTANTS['graph_after'])
        self.assertEqual(result['native_final_proof_fixture']['historical_predecessor'],
                         selected.PROOF.CONSTANTS['graph_before'])
        self.assertIs(result['current_physical_capture_rewritten'], False)
        self.assertIs(result['whole_native_delivery_qualified'], False)
        custody = result['copied_fixture_custody']
        self.assertGreater(custody['files'], 9000)
        self.assertEqual(custody['changed_paths'], [selected.PROOF.RECIPE])
        self.assertIs(custody['all_source_and_fixture_descriptors_rechecked'], True)

    @contextmanager
    def small_copied_source(self):
        with tempfile.TemporaryDirectory(prefix='hia-final-copy-control-') as directory:
            source = Path(directory) / 'source'
            source.mkdir()
            proof = source / selected.PROOF.RECIPE
            proof.parent.mkdir(parents=True)
            proof.write_bytes(self.current)
            proof.chmod(0o644)
            companion = source / 'companion.bin'
            companion.write_bytes(b'complete companion bytes\0')
            companion.chmod(0o755)
            (source / 'empty').mkdir(mode=0o751)
            yield source, Path(directory) / 'fixture'

    def test_copied_fixture_complete_domain_and_only_proof_difference(self):
        previous = selected.PROOF.predecessor(self.current)
        with self.small_copied_source() as (source, fixture):
            with selected.CopiedFixture(source, fixture, self.current, previous) as owner:
                record = owner.record()
                self.assertEqual(record['files'], 2)
                self.assertEqual(record['changed_paths'], [selected.PROOF.RECIPE])
                self.assertIs(record['all_complete_bytes_and_modes_checked'], True)
                self.assertIs(record['all_source_and_fixture_descriptors_rechecked'], True)
                self.assertEqual((fixture / selected.PROOF.RECIPE).read_bytes(), previous)
                self.assertEqual((source / selected.PROOF.RECIPE).read_bytes(), self.current)
                self.assertEqual((fixture / 'companion.bin').stat().st_mode,
                                 (source / 'companion.bin').stat().st_mode)

    def test_copied_fixture_rejects_tampering_before_original_controls(self):
        previous = selected.PROOF.predecessor(self.current)
        original_copy = selected.shutil.copytree
        for change in ('bytes', 'mode', 'extra', 'directory'):
            with self.subTest(change=change), self.small_copied_source() as (source, fixture):
                def copy_with_change(*args, **kwargs):
                    result = original_copy(*args, **kwargs)
                    if Path(args[1]) != fixture:
                        return result
                    if change == 'bytes':
                        (fixture / 'companion.bin').write_bytes(b'changed')
                    elif change == 'mode':
                        (fixture / 'companion.bin').chmod(0o600)
                    elif change == 'extra':
                        (fixture / 'unexpected').write_bytes(b'new source')
                    else:
                        (fixture / 'unexpected-directory').mkdir()
                    return result
                with patch.object(selected.shutil, 'copytree', copy_with_change):
                    with self.assertRaises(ValueError):
                        with selected.CopiedFixture(source, fixture, self.current, previous):
                            self.fail('original controls must not run with an altered copy')

    def test_copied_fixture_rejects_terminal_bytes_modes_domains_and_aliases(self):
        previous = selected.PROOF.predecessor(self.current)
        for change in ('bytes', 'mode', 'extra', 'delete', 'symlink', 'hardlink', 'directory'):
            with self.subTest(change=change), self.small_copied_source() as (source, fixture):
                with self.assertRaises(ValueError):
                    with selected.CopiedFixture(source, fixture, self.current, previous):
                        target = fixture / 'companion.bin'
                        if change == 'bytes':
                            target.write_bytes(b'changed')
                        elif change == 'mode':
                            target.chmod(0o600)
                        elif change == 'extra':
                            (fixture / 'unexpected').write_bytes(b'new source')
                        elif change == 'directory':
                            (fixture / 'unexpected-directory').mkdir()
                        else:
                            target.unlink()
                            if change == 'symlink':
                                target.symlink_to(source / 'companion.bin')
                            elif change == 'hardlink':
                                os.link(source / 'companion.bin', target)

    def test_copied_fixture_rechecks_source_and_detects_same_bytes_rewrites(self):
        previous = selected.PROOF.predecessor(self.current)
        for where in ('source', 'fixture'):
            for change in ('bytes', 'same-bytes'):
                with self.subTest(where=where, change=change), self.small_copied_source() as (source, fixture):
                    with self.assertRaises(ValueError):
                        with selected.CopiedFixture(source, fixture, self.current, previous):
                            target = (source if where == 'source' else fixture) / 'companion.bin'
                            before = target.read_bytes()
                            target.write_bytes(b'changed')
                            if change == 'same-bytes':
                                target.write_bytes(before)

    def test_copied_fixture_refuses_unregistered_proof_buffers(self):
        previous = selected.PROOF.predecessor(self.current)
        with self.small_copied_source() as (source, fixture):
            for current, historical in ((previous, previous), (self.current[:-1], previous),
                                        (self.current, previous[:-1]), (self.current, self.current)):
                with self.subTest(current=len(current), historical=len(historical)), self.assertRaises(ValueError):
                    selected.CopiedFixture(source, fixture, current, historical)

    def test_failed_controls_still_check_complete_terminal_fixture(self):
        previous = selected.PROOF.predecessor(self.current)
        with self.small_copied_source() as (source, fixture):
            with self.assertRaisesRegex(RuntimeError, 'original control failed'):
                with selected.CopiedFixture(source, fixture, self.current, previous):
                    raise RuntimeError('original control failed')
        with self.small_copied_source() as (source, fixture):
            with self.assertRaises(ValueError):
                with selected.CopiedFixture(source, fixture, self.current, previous):
                    (fixture / 'companion.bin').write_bytes(b'changed')
                    raise RuntimeError('original control failed')

if __name__ == '__main__':
    unittest.main()
