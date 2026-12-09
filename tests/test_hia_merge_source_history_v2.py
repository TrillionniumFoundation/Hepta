"""Current merged-source custody; retained controls never qualify the product."""
from copy import deepcopy
from pathlib import Path
import gc
import os
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_merge_source_history_v2 as merged

ROOT = Path(__file__).resolve().parents[1]


class MergeSourceHistoryV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, held = generation.prepare(ROOT)
        try:
            generation.verify_unchanged(held)
            cls.sources = dict(held._initial)
        finally:
            held.merge_history.directory.cleanup()

    def setUp(self):
        # The historical readers hold callback cycles containing full source
        # bytes.  Reclaim completed probes before allocating another fixture.
        gc.collect()
        self.addCleanup(gc.collect)
        owner = tempfile.TemporaryDirectory(prefix='hia-merged-source-control-')
        self.addCleanup(owner.cleanup)
        self.root = Path(owner.name).resolve(strict=True)
        for name, (raw, mode) in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)

    def prepare(self, supplied=None, **options):
        result, held = generation.prepare(self.root, supplied, **options)
        self.addCleanup(held.merge_history.directory.cleanup)
        return result, held

    def test_current_prepare_keeps_complete_physical_sources_and_separate_predecessors(self):
        physical = (self.root / generation.SERVICE).read_bytes()
        value, held = self.prepare({generation.SERVICE: physical})
        self.assertEqual(held.captures[generation.SERVICE], physical)
        self.assertEqual(generation.pin(physical), generation.MERGED_SERVICE_V2)
        self.assertEqual(generation.pin(value[generation.SERVICE]),
                         generation.PRIOR[generation.SERVICE])
        self.assertNotEqual(held.merge_history.stage, self.root)
        self.assertEqual(generation.pin((held.merge_history.stage /
                         generation.SERVICE).read_bytes()), generation.CURRENT[generation.SERVICE])
        review = held.review()
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertFalse(review['merged_source_history']['historical_methods_modified'])
        self.assertFalse(review['merged_source_history']['current_product_execution_qualified'])
        generation.verify_unchanged(held)

    def test_default_and_explicit_reader_projection_keep_the_original_distinction(self):
        _, ordinary = self.prepare()
        self.assertNotIn(generation.STORE_READER, ordinary.prior_sources)
        _, explicit = self.prepare(project_reader=True)
        self.assertEqual(generation.pin(explicit.prior_sources[generation.STORE_READER]),
                         generation.PRIOR[generation.STORE_READER])

    def test_new_matrix_executes_current_reader_and_its_old_identity_is_only_data(self):
        _, held = self.prepare()
        name = generation.BOOTSTRAP_MATRIX_READER
        raw = held.captures[name]
        row = merged.relation(held.captures[merged.FIXTURE])['entries'][name]
        self.assertEqual(generation.pin(merged.predecessor(raw, row)),
                         generation.BOOTSTRAP_MATRIX_READER_PIN)
        self.assertEqual((held.merge_history.stage / name).read_bytes(), raw)
        self.assertNotEqual(generation.pin(raw), generation.BOOTSTRAP_MATRIX_READER_PIN)

    def test_maybe_prepare_admits_actual_current_and_unknown_arguments_borrow_nothing(self):
        physical = (self.root / generation.SERVICE).read_bytes()
        value, held = generation.maybe_prepare(self.root, {generation.SERVICE: physical})
        self.addCleanup(held.merge_history.directory.cleanup)
        self.assertEqual(generation.pin(value[generation.SERVICE]),
                         generation.PRIOR[generation.SERVICE])
        def forbidden(path):
            self.fail('unknown service borrowed a current physical read: ' + str(path))
        value, absent = generation.maybe_prepare(self.root,
            {generation.SERVICE: b'unreviewed service'}, take=forbidden)
        self.assertIsNone(absent)
        self.assertEqual(value, {generation.SERVICE: b'unreviewed service'})

    def test_unreviewed_fixture_reader_and_physical_sources_are_rejected(self):
        for name in (merged.FIXTURE, merged.SELF, generation.SERVICE,
                     generation.BOOTSTRAP_MATRIX_READER, generation.BOOTSTRAP):
            with self.subTest(path=name):
                path = self.root / name
                raw = path.read_bytes()
                path.write_bytes(raw + b'\n')
                try:
                    with self.assertRaises(ValueError):
                        generation.prepare(self.root)
                finally:
                    path.write_bytes(raw)

    def test_prior_bytes_cannot_be_supplied_or_returned_as_current_capture(self):
        _, held = self.prepare()
        prior = held.prior_sources[generation.SERVICE]
        with self.assertRaises(ValueError):
            generation.prepare(self.root, {generation.SERVICE: prior})
        def forged(path):
            return prior if path == self.root / generation.SERVICE else path.read_bytes()
        with self.assertRaises(ValueError):
            generation.prepare(self.root, take=forged)

    def test_complete_relation_rejects_truncation_wrong_splice_and_wrong_whole_endpoint(self):
        document = merged.relation((self.root / merged.FIXTURE).read_bytes())
        raw = (self.root / generation.SERVICE).read_bytes()
        good = document['entries'][generation.SERVICE]
        for kind in ('current', 'prior', 'offset', 'trailing', 'truncated'):
            row = deepcopy(good)
            with self.subTest(change=kind):
                if kind in ('current', 'prior'):
                    row[kind]['sha256'] = '0' * 64
                elif kind == 'offset':
                    row['prefix_bytes'] += 1
                elif kind == 'trailing':
                    row['prior_middle']['zlib_base64'] += 'AAAA'
                else:
                    row['prior_middle']['zlib_base64'] = row['prior_middle']['zlib_base64'][:-4]
                with self.assertRaises((ValueError, __import__('zlib').error)):
                    merged.predecessor(raw, row)

    def test_terminal_physical_bytes_mode_and_equal_inode_replacement_are_rejected(self):
        name = generation.SERVICE
        path = self.root / name
        raw, mode = self.sources[name]
        for change in ('bytes', 'mode', 'inode'):
            _, held = self.prepare()
            with self.subTest(change=change):
                try:
                    if change == 'bytes':
                        path.write_bytes(raw + b'\n')
                    elif change == 'mode':
                        path.chmod(0o600)
                    else:
                        replacement = path.with_suffix('.replacement')
                        replacement.write_bytes(raw)
                        replacement.chmod(mode)
                        replacement.replace(path)
                    with self.assertRaises(ValueError):
                        generation.verify_unchanged(held)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_private_predecessor_bytes_and_report_cannot_be_relabelled(self):
        _, held = self.prepare()
        state = held.merge_history
        path = state.stage / generation.SERVICE
        raw = path.read_bytes()
        path.write_bytes(raw + b'\n')
        with self.assertRaises(ValueError):
            generation.verify_unchanged(held)
        path.write_bytes(raw)
        state.review['current_product_execution_qualified'] = True
        with self.assertRaises(ValueError):
            generation.verify_unchanged(held)

    def test_late_owner_saved_retained_and_directory_swaps_are_rejected(self):
        for member in ('owner', 'saved', 'retained', 'directory', 'root', 'captures'):
            holder, armed = {}, {'value': False, 'fired': False}
            def take(path):
                raw = path.read_bytes()
                if armed['value'] and not armed['fired']:
                    armed['fired'] = True
                    held, state = holder['held'], holder['state']
                    if member == 'owner':
                        held.merge_history = None
                    elif member == 'saved':
                        held.bootstrap_saved = object()
                    elif member == 'retained':
                        state.retained = object()
                    elif member == 'directory':
                        state.directory = object()
                    elif member == 'root':
                        state.root = state.stage
                    else:
                        held.captures = dict(held.captures)
                return raw
            _, held = self.prepare(take=take)
            holder.update(held=held, state=held.merge_history)
            armed['value'] = True
            with self.subTest(member=member):
                with self.assertRaises((ValueError, AttributeError, TypeError)):
                    merged.verify_unchanged(held)
                self.assertTrue(armed['fired'])

    def test_missing_current_owner_cannot_fall_back_to_the_retained_verifier(self):
        _, held = self.prepare()
        held.merge_history = None
        with self.assertRaises(ValueError):
            generation.verify_unchanged(held)

    def test_late_callback_cannot_rewrite_physical_bytes_and_their_visible_seals(self):
        holder, armed = {}, {'value': False, 'fired': False}
        target = generation.SERVICE
        def take(path):
            raw = path.read_bytes()
            if armed['value'] and not armed['fired']:
                armed['fired'] = True
                held, state = holder['held'], holder['held'].merge_history
                changed = held.captures[target] + b'\n'
                (self.root / target).write_bytes(changed)
                mode = held._initial[target][1]
                held.captures[target] = changed
                held._initial[target] = (changed, mode)
                state.capture_seal = tuple(sorted(held._initial.items()))
            return raw
        _, held = self.prepare(take=take)
        holder['held'] = held
        armed['value'] = True
        with self.assertRaises(ValueError):
            merged.verify_unchanged(held)
        self.assertTrue(armed['fired'])

    def test_symlink_hardlink_and_fifo_never_enter_current_physical_custody(self):
        path = self.root / generation.SERVICE
        raw, mode = self.sources[generation.SERVICE]
        for kind in ('symlink', 'hardlink', 'fifo'):
            with self.subTest(kind=kind):
                path.unlink()
                target = self.root / ('service-target-' + kind)
                if kind == 'fifo':
                    os.mkfifo(path)
                else:
                    target.write_bytes(raw)
                    if kind == 'symlink':
                        path.symlink_to(target)
                    else:
                        os.link(target, path)
                try:
                    with self.assertRaises((ValueError, OSError)):
                        generation.prepare(self.root)
                finally:
                    path.unlink()
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_data_scope_rejects_qualified_report_and_cleans_its_trusted_owner(self):
        stage = None
        with self.assertRaises(ValueError):
            with merged.retained_source_root(self.root) as (stage, review, held):
                self.assertEqual(held.root, self.root)
                self.assertEqual(generation.pin((stage / generation.SERVICE).read_bytes()),
                                 generation.CURRENT[generation.SERVICE])
                review['current_product_execution_qualified'] = True
        self.assertIsNotNone(stage)
        self.assertFalse(stage.exists())

    def test_data_scope_cleanup_uses_original_owner_even_after_a_binding_swap(self):
        class Substitute:
            called = False
            def cleanup(self):
                self.called = True
        substitute = Substitute()
        stage = None
        with self.assertRaises(ValueError):
            with merged.retained_source_root(self.root) as (stage, review, held):
                held.merge_history.directory = substitute
        self.assertFalse(substitute.called)
        self.assertFalse(stage.exists())

    def data_group(self):
        names = ('tools/qualify_hia_service_bootstrap_callers.py',
                 'tools/read_hia_service_bootstrap.py')
        document = merged.relation((self.root / merged.FIXTURE).read_bytes())
        supplied = {name: (self.root / name).read_bytes() for name in names}
        expected = {name: {key: document['entries'][name]['prior'][key]
                          for key in ('bytes', 'sha256')} for name in names}
        name = generation.BOOTSTRAP
        supplied[name] = (self.root / name).read_bytes()
        expected[name] = generation.pin(supplied[name])
        return supplied, expected

    def test_file_data_api_retains_the_complete_pair_and_unchanged_fixed_member(self):
        supplied, expected = self.data_group()
        projected, state = merged.source_predecessors(self.root, supplied, expected)
        self.assertEqual({name: generation.pin(raw) for name, raw in projected.items()}, expected)
        self.assertEqual({name: state.custody.captures[name] for name in supplied}, supplied)
        self.assertEqual(state.review['unchanged_caller_authority_members'], [generation.BOOTSTRAP])
        self.assertFalse(state.review['current_product_execution_qualified'])
        self.assertFalse(state.review['physical_capture_rewritten'])
        merged.verify_source_predecessors(state)

    def test_file_data_api_rejects_partial_group_wrong_authority_and_mutated_result(self):
        supplied, expected = self.data_group()
        short = dict(supplied)
        short.pop(generation.BOOTSTRAP)
        with self.assertRaises(ValueError):
            merged.source_predecessors(self.root, short, expected)
        wrong = deepcopy(expected)
        wrong[generation.BOOTSTRAP]['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            merged.source_predecessors(self.root, supplied, wrong)
        forged = dict(supplied)
        forged[generation.BOOTSTRAP] += b'\n'
        with self.assertRaises(ValueError):
            merged.source_predecessors(self.root, forged, expected)
        mutable = dict(supplied)
        mutable[generation.BOOTSTRAP] = bytearray(mutable[generation.BOOTSTRAP])
        with self.assertRaises(ValueError):
            merged.source_predecessors(self.root, mutable, expected)
        projected, state = merged.source_predecessors(self.root, supplied, expected)
        projected[generation.BOOTSTRAP] += b'\n'
        with self.assertRaises(ValueError):
            merged.verify_source_predecessors(state)

    def test_file_data_last_callback_cannot_rewrite_an_earlier_source_and_all_visible_seals(self):
        supplied, expected = self.data_group()
        holder, armed = {}, {'active': False, 'fired': False}
        target = 'tools/qualify_hia_service_bootstrap_callers.py'
        def take(path):
            raw = path.read_bytes()
            if (armed['active'] and not armed['fired']
                    and path == self.root / 'tools/read_hia_service_bootstrap.py'):
                armed['fired'] = True
                state = holder['state']
                changed = state.custody.captures[target] + b'\n'
                (self.root / target).write_bytes(changed)
                mode = state.custody._initial[target][1]
                state.custody.captures[target] = changed
                state.custody._initial[target] = (changed, mode)
                state.captures = tuple(sorted(state.custody._initial.items()))
            return raw
        _, state = merged.source_predecessors(self.root, supplied, expected, take=take)
        holder['state'] = state
        armed['active'] = True
        with self.assertRaises(ValueError):
            merged.verify_source_predecessors(state)
        self.assertTrue(armed['fired'])


    def qualifier_fixture(self):
        # These are private current-byte fixtures.  The public source admission
        # below must authenticate them before exposing any historical data.
        for name in generation.QUALIFIER_DOMAIN_INPUTS:
            path = self.root / name
            if not path.exists():
                source = ROOT / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())
                path.chmod(source.stat().st_mode & 0o777)

    def test_public_qualifier_projection_keeps_current_custody_and_complete_additive_group(self):
        import json
        from tools import hia_additive_caller_gate_history as additive
        self.qualifier_fixture()
        names = generation.QUALIFIER_DOMAIN_INPUTS
        actual = {name: (self.root / name).read_bytes()
                  for name in set(names) | set(additive.SOURCES)}
        authority = json.loads((self.root / generation.QUALIFIER_DOMAIN_FIXTURE).read_bytes())
        with generation.original_source_view(
                self.root, self.root / 'qualified-prior-data', names,
                project_qualifier_caller=True) as (view, review, held):
            self.assertEqual(held.root, self.root)
            self.assertIsNotNone(held.merge_history)
            self.assertEqual({path.relative_to(view).as_posix()
                              for path in view.rglob('*') if path.is_file()}, set(names))
            for name, raw in actual.items():
                self.assertEqual(held.captures[name], raw)
                self.assertEqual((self.root / name).read_bytes(), raw)
            for name in names:
                self.assertEqual(generation.pin((view / name).read_bytes()),
                                 authority['files'][name]['original'])
            self.assertIs(review['caller_qualifier_source_history'],
                          review['retained_source_preparation']['caller_qualifier_source_history'])
            self.assertFalse(review['physical_capture_rewritten'])
            self.assertFalse(review['current_product_execution_qualified'])
            self.assertFalse(review['whole_native_stack_qualified'])
        self.assertTrue(review['terminal_reread_identical'])

    def test_unselected_additive_member_stays_under_current_terminal_custody(self):
        self.qualifier_fixture()
        name = 'tools/qualify_hia_service_lease_callers.py'
        self.assertNotIn(name, generation.QUALIFIER_DOMAIN_INPUTS)
        path = self.root / name
        raw, mode = path.read_bytes(), path.stat().st_mode & 0o777
        for change in ('bytes', 'mode'):
            entered = False
            try:
                with self.subTest(change=change), self.assertRaises(ValueError):
                    with generation.original_source_view(
                            self.root, self.root / ('qualifier-late-' + change),
                            generation.QUALIFIER_DOMAIN_INPUTS,
                            project_qualifier_caller=True) as (_, _, held):
                        entered = True
                        self.assertEqual(held.captures[name], raw)
                        if change == 'bytes':
                            path.write_bytes(raw + b'\n')
                        else:
                            path.chmod(0o600)
                self.assertTrue(entered)
            finally:
                path.write_bytes(raw)
                path.chmod(mode)



    def test_requested_qualifier_domain_cannot_borrow_omitted_stage_dependencies(self):
        self.qualifier_fixture()
        for omitted in (
                generation.QUALIFIER_DOMAIN_INPUTS[0],
                'tools/qualify_hia_emission_callers.py',
                'tests/hia_caller_terminal_admission.py'):
            destination = self.root / ('partial-' + Path(omitted).stem)
            names = [name for name in generation.QUALIFIER_DOMAIN_INPUTS if name != omitted]
            with self.subTest(omitted=omitted):
                with self.assertRaisesRegex(ValueError, 'omitted a complete declared input'):
                    with generation.original_source_view(
                            self.root, destination, names, project_qualifier_caller=True):
                        self.fail('a dependency silently completed an explicit request')
                self.assertFalse(destination.exists())


    def test_current_minimal_store_request_does_not_select_unrequested_groups(self):
        from tests.test_hia_retained393_store_sources import NAMES, EXPECTED_PRIORS
        for name in NAMES:
            path = self.root / name
            if not path.exists():
                source = ROOT / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())
                path.chmod(source.stat().st_mode & 0o777)
        actual = {name: (self.root / name).read_bytes() for name in NAMES}
        for selected in (False, True):
            with generation.original_source_view(
                    self.root, self.root / ('store-minimal-' + str(selected)), NAMES,
                    project_store_sources=selected) as (view, review, held):
                self.assertEqual({path.relative_to(view).as_posix()
                                  for path in view.rglob('*') if path.is_file()}, set(NAMES))
                self.assertEqual(held.root, self.root)
                for name in NAMES:
                    self.assertEqual(held.captures[name], actual[name])
                    raw = (view / name).read_bytes()
                    if selected:
                        self.assertEqual(generation.pin(raw), EXPECTED_PRIORS[name])
                    else:
                        self.assertEqual(raw, actual[name])
                self.assertEqual(review['retained_store_source_history'] is None, not selected)
                self.assertFalse(review['current_product_execution_qualified'])
            self.assertTrue(review['terminal_reread_identical'])
        for index, names in enumerate((NAMES[:1], NAMES[1:])):
            destination = self.root / ('store-partial-' + str(index))
            with self.subTest(names=names), self.assertRaises(ValueError):
                with generation.original_source_view(
                        self.root, destination, names, project_store_sources=True):
                    self.fail('a dependency silently completed the requested Store group')
            self.assertFalse(destination.exists())



    def test_exclusive_source_domains_reject_bootstrap_matrix_before_capture(self):
        for flag in ('project_artifact_inventory', 'project_delivery_source9'):
            destination = self.root / ('mixed-' + flag)
            captured = []
            def forbidden(path):
                captured.append(str(path))
                self.fail('incompatible source domains reached capture')
            with self.subTest(flag=flag):
                with self.assertRaisesRegex(ValueError, 'Bootstrap matrix cannot mix'):
                    with generation.original_source_view(
                            self.root, destination, (generation.SERVICE,),
                            take=forbidden, project_bootstrap_matrix=True,
                            **{flag: True}):
                        self.fail('an explicit matrix request was silently ignored')
                self.assertEqual(captured, [])
                self.assertFalse(destination.exists())

    def full_caller_names(self):
        from tools import hia_additive_caller_gate_history as gates
        names = tuple(dict.fromkeys((*gates.SOURCES,
            *generation.QUALIFIER_DOMAIN_INPUTS, *generation.RETAINED_STORE_CURRENT,
            *generation.UNIFIED393_CURRENT, generation.COMPONENT_ENTRY,
            generation.SCOPED_READER, generation.STORE_TEST_ENTRY)))
        for name in names:
            path = self.root / name
            if not path.exists():
                source = ROOT / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())
                path.chmod(source.stat().st_mode & 0o777)
        return names

    def test_current_full_caller_materialization_keeps_both_fixed_authorities_and_actual_custody(self):
        from tools import hia_additive_caller_gate_history as gates
        import json
        names = self.full_caller_names()
        authority = json.loads((self.root / generation.QUALIFIER_DOMAIN_FIXTURE).read_bytes())['files']
        physical = {name: (self.root / name).read_bytes() for name in names}
        fixed = (generation.STDIO_SOURCE_FIXTURE, generation.STORE_TEST_ENTRY_READER_NDU_FIXTURE)
        with generation.original_source_view(
                self.root, self.root / 'full-caller-view', names,
                project_store_sources=True, project_qualifier_caller=True) as (view, review, held):
            self.assertEqual(held.root, self.root)
            for name, raw in physical.items():
                self.assertEqual(held.captures[name], raw)
                self.assertEqual((self.root / name).read_bytes(), raw)
            for name in gates.SOURCES:
                expected = (authority[name]['original'] if name in authority else
                            generation.SCOPED_SOURCE_PRIOR.get(name, generation.ADDITIVE_GATE_PRIOR[name]))
                self.assertEqual(generation.pin((view / name).read_bytes()), expected)
            for name in fixed:
                self.assertEqual(held.captures[name], (self.root / name).read_bytes())
                self.assertNotIn(name, names)
                self.assertFalse((view / name).exists())
            self.assertIsNotNone(review['retained_unified393_source_history']['current_stdio_source_relation'])
            self.assertIsNotNone(review['retained_store_test_entry_reader_source_history'][
                'current_ndu_reader_source_successor'])
            self.assertFalse(review['current_product_execution_qualified'])
            self.assertFalse(review['additive_caller_gate_source_history']['physical_capture_rewritten'])
        self.assertTrue(review['terminal_reread_identical'])

    def test_fixed_stdio_and_ndu_authorities_cannot_be_missing_changed_or_relabelled(self):
        names = self.full_caller_names()
        for name in (generation.STDIO_SOURCE_FIXTURE,
                     generation.STORE_TEST_ENTRY_READER_NDU_FIXTURE):
            path = self.root / name
            raw, mode = path.read_bytes(), path.stat().st_mode & 0o777
            for mutation in ('missing', 'bytes', 'late_mode'):
                destination = self.root / ('authority-' + Path(name).stem + '-' + mutation)
                reached = False
                with self.subTest(path=name, mutation=mutation):
                    try:
                        if mutation == 'missing':
                            path.unlink()
                        elif mutation == 'bytes':
                            path.write_bytes(raw + b'\n')
                        with self.assertRaises((ValueError, OSError)):
                            with generation.original_source_view(
                                    self.root, destination, names,
                                    project_store_sources=True, project_qualifier_caller=True):
                                reached = True
                                if mutation == 'late_mode':
                                    path.chmod(mode ^ 0o100)
                        self.assertEqual(reached, mutation == 'late_mode')
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)


    def test_v2_bound_keeps_all_old_entries_and_every_complete_D_endpoint(self):
        from tools import hia_merge_source_history as old
        actual = merged.relation((self.root / merged.FIXTURE).read_bytes())
        previous = old.relation((self.root / old.FIXTURE).read_bytes())
        self.assertEqual(old.MAXIMUM_ENTRIES, 96)
        self.assertEqual(merged.MAXIMUM_ENTRIES, 128)
        self.assertEqual(len(previous['entries']), 75)
        self.assertGreater(len(actual['entries']), old.MAXIMUM_ENTRIES)
        self.assertLessEqual(len(actual['entries']), merged.MAXIMUM_ENTRIES)
        self.assertLessEqual(set(previous['entries']), set(actual['entries']))
        self.assertEqual(actual['unchanged_readers'], previous['unchanged_readers'])
        self.assertEqual(len(actual['unchanged_readers']), 8)
        for name, row in actual['entries'].items():
            current = (self.root / name).read_bytes()
            prior = merged.predecessor(current, row)
            self.assertEqual(merged._identity(current), row['current'])
            self.assertEqual(merged._identity(prior), row['prior'])
            if name in previous['entries']:
                self.assertEqual(row['prior'], previous['entries'][name]['prior'])

    def test_v2_does_not_accept_the_old_relation_or_an_unreviewed_new_relation(self):
        from tools import hia_merge_source_history as old
        import json
        prior = (self.root / old.FIXTURE).read_bytes()
        actual = (self.root / merged.FIXTURE).read_bytes()
        with self.assertRaises(ValueError):
            merged.relation(prior)
        with self.assertRaises(ValueError):
            old.relation(actual)
        value = json.loads(actual)
        for kind in ('missing', 'extra', 'endpoint', 'reader'):
            changed = deepcopy(value)
            if kind == 'missing':
                changed['entries'].pop(next(iter(changed['entries'])))
            elif kind == 'extra':
                changed['entries']['tools/unreviewed.py'] = next(iter(changed['entries'].values()))
            elif kind == 'endpoint':
                changed['entries'][generation.SERVICE]['prior']['sha256'] = '0' * 64
            else:
                first = next(iter(changed['unchanged_readers']))
                changed['unchanged_readers'][first]['sha256'] = '0' * 64
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                merged.relation((json.dumps(changed, sort_keys=True) + '\n').encode())

    def test_v2_structural_bound_order_and_schema_reject_even_a_rebound_test_pin(self):
        import json
        from unittest.mock import patch
        value = merged.relation((self.root / merged.FIXTURE).read_bytes())
        for kind in ('overflow', 'order', 'schema'):
            changed = deepcopy(value)
            if kind == 'overflow':
                sample = next(iter(changed['entries'].values()))
                index = 0
                while len(changed['entries']) <= merged.MAXIMUM_ENTRIES:
                    changed['entries'][f'tools/bounded_control_{index:03d}.py'] = deepcopy(sample)
                    index += 1
                changed['entries'] = dict(sorted(changed['entries'].items()))
                self.assertEqual(len(changed['entries']), merged.MAXIMUM_ENTRIES + 1)
            elif kind == 'order':
                changed['entries'] = dict(reversed(tuple(changed['entries'].items())))
            else:
                changed['schema'] = 'hepta.hia.merged-source-predecessors.v1'
            raw = (json.dumps(changed) + '\n').encode()
            # Isolate the parser's structural rejection.  This temporary test
            # pin is never an authored relation or an execution qualification.
            with self.subTest(kind=kind), patch.object(merged, 'FIXTURE_PIN', merged.pin(raw)):
                with self.assertRaisesRegex(ValueError, 'relation scope differs'):
                    merged.relation(raw)

    def test_current_v2_selection_does_not_lend_the_old_discovery_scope(self):
        from tools import hia_bootstrap_discovery_source_history as discovery
        from tools import hia_merge_source_history as old
        self.assertIs(generation.merged_source_reader(self.root), merged)
        self.assertFalse(generation._merged_source(self.root))
        self.assertTrue(generation._merged_source_v2(self.root))
        self.assertNotEqual(generation.MERGED_SERVICE_V2, generation.MERGED_SERVICE)
        self.assertNotEqual(discovery.identity((self.root / generation.SERVICE).read_bytes()),
                            discovery.CURRENT_SERVICE)
        with self.assertRaises(ValueError):
            old.prepare(self.root)
        _, held = self.prepare()
        self.assertIsNone(held.bootstrap)
        self.assertIsNone(held.bootstrap_saved)
        record = held.merge_history.review['discovery_source_relation']
        self.assertEqual(record['scope'], 'CURRENT_V2_RELATION_TO_RETAINED_D_DATA')
        self.assertFalse(record['physical_current_discovery_accepted_by_old_reader'])
        self.assertTrue(record['old_discovery_reader_executed_only_on_retained_data'])
        self.assertFalse(record['current_product_execution_qualified'])
        generation.verify_unchanged(held)

    def compatibility_fixture(self):
        from tests import test_hia_merge_source_history_v1_compat as compat
        for name in compat._names():
            path = self.root / name
            if not path.exists():
                source = ROOT / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())
                path.chmod(source.stat().st_mode & 0o777)
        return compat

    def test_old25_compatibility_retains_original_text_and_separate_current_custody(self):
        compat = self.compatibility_fixture()
        from tools import hia_merge_source_history as old
        physical = (self.root / generation.SERVICE).read_bytes()
        with compat.compatibility_root(self.root) as (stage, review, held):
            self.assertEqual(held.root, self.root)
            self.assertNotEqual(stage, self.root)
            self.assertEqual(held.captures[generation.SERVICE], physical)
            self.assertEqual(generation.pin((stage / generation.SERVICE).read_bytes()),
                             generation.MERGED_SERVICE)
            self.assertEqual(generation.pin((stage / compat.ORIGINAL).read_bytes()),
                             compat.ORIGINAL_PIN)
            self.assertEqual((stage / old.FIXTURE).read_bytes(),
                             (self.root / old.FIXTURE).read_bytes())
            self.assertFalse(review['old_method_bodies_modified'])
            self.assertFalse(review['comparison_is_current_source'])
            self.assertFalse(review['current_product_execution_qualified'])
            self.assertFalse(review['whole_native_stack_qualified'])
        self.assertEqual((self.root / generation.SERVICE).read_bytes(), physical)
        self.assertFalse(stage.exists())

    def test_old25_compatibility_rejects_late_private_and_current_byte_changes(self):
        compat = self.compatibility_fixture()
        path = self.root / generation.SERVICE
        original = path.read_bytes()
        for kind in ('private', 'current'):
            reached = False
            try:
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    with compat.compatibility_root(self.root) as (stage, review, held):
                        reached = True
                        changed = stage / generation.SERVICE if kind == 'private' else path
                        changed.write_bytes(changed.read_bytes() + b'\n')
                self.assertTrue(reached)
                self.assertFalse(stage.exists())
            finally:
                path.write_bytes(original)

    def test_old25_compatibility_rejects_claim_relabelling_and_an_extra_fifo(self):
        compat = self.compatibility_fixture()
        for kind in ('claim', 'fifo'):
            reached = False
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with compat.compatibility_root(self.root) as (stage, review, held):
                    reached = True
                    if kind == 'claim':
                        review['current_product_execution_qualified'] = True
                    else:
                        os.mkfifo(stage / 'unexpected-fifo')
            self.assertTrue(reached)
            self.assertFalse(stage.exists())

    def test_new_discovery_domain_members_keep_complete_terminal_custody(self):
        names = ('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
                 'hepta/hia_agent_discovery_native.py',
                 'examples/hia_bootstrap/agent_describe_answer.hepta')
        for name in names:
            path = self.root / name
            raw, mode = self.sources[name]
            _, held = self.prepare()
            self.assertEqual(held.captures[name], raw)
            try:
                path.write_bytes(raw + b'\n')
                with self.subTest(name=name), self.assertRaises(ValueError):
                    generation.verify_unchanged(held)
            finally:
                path.write_bytes(raw)
                path.chmod(mode)


if __name__ == '__main__':
    unittest.main()
