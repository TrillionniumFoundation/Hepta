"""Direct controls for explicit actual caller inventory and source ownership."""
from copy import deepcopy
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_encoder_caller_v3 as current
from tools import hia_native_final_component_package as package
from tests import hia_current_caller_input_profile as caller

ROOT = Path(__file__).resolve().parents[1]


class CurrentCallerV3DeclarationTests(unittest.TestCase):
    def test_complete_actual_setup_inventory_includes_both_new_roles(self):
        roles = current.resource_roles((ROOT / current.caller.CONTRACT).read_bytes())
        resources = current.resource_paths(roles)
        tree = ast.parse((ROOT / 'setup.py').read_bytes())
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     and node.name == 'agent_resources']
        self.assertEqual(len(functions), 1)
        namespace = {'ast': ast, 'Path': Path, 'ROOT': ROOT}
        exec(compile(ast.Module(body=functions, type_ignores=[]), 'setup.py', 'exec'), namespace)
        self.assertEqual(namespace['agent_resources'](), resources)
        self.assertEqual(len(resources), 338)
        self.assertEqual(len(resources), len(set(resources)))
        manifest = package.manifest_names((ROOT / package.MANIFEST).read_bytes())
        inventory = package.lineage.literal_inventory(
            (ROOT / package.INVENTORY).read_bytes(), 'SOURCE_FILES')
        for name in resources:
            with self.subTest(resource=name):
                self.assertEqual(manifest.count(name), 1)
                self.assertEqual(inventory.count(name), 0 if name == current.encoder.CONTRACT else 1)
        current.check_resource_registration(resources, manifest, inventory)
        authority = json.loads((ROOT / current.encoder.AUTHORITY).read_bytes())['paths']
        self.assertLessEqual(set(roles['NATIVE_SOURCE_FILES']), set(authority))
        self.assertEqual(roles['SCALAR_LEAF_BUILD_FILES'],
                         ('examples/hia_bootstrap/scalar_leaf_native.hepta',))
        self.assertEqual(roles['OBJECT_VALIDATION_FILES'],
                         ('tools/check_hia_arm64_scalar_object.py',))

    def test_resource_registration_refuses_self_hash_and_missing_or_duplicate_inputs(self):
        resources = current.resource_paths(current.resource_roles((ROOT / current.caller.CONTRACT).read_bytes()))
        manifest = package.manifest_names((ROOT / package.MANIFEST).read_bytes())
        inventory = package.lineage.literal_inventory((ROOT / package.INVENTORY).read_bytes(), 'SOURCE_FILES')
        current.check_resource_registration(resources, manifest, inventory)
        required = next(name for name in resources if name != current.encoder.CONTRACT)
        for wrong in ((*inventory, current.encoder.CONTRACT), (*inventory, required),
                      tuple(name for name in inventory if name != required)):
            with self.assertRaises(ValueError):
                current.check_resource_registration(resources, manifest, wrong)
        with self.assertRaises(ValueError):
            current.check_resource_registration(resources, [*manifest, current.encoder.CONTRACT], inventory)

    def test_all_new_support_paths_have_one_manifest_and_source_declaration(self):
        from tools import hia_current_caller_source_gate_v2 as gate
        from tools.hia_native_final_consumer_successor import literal_inventory
        manifest = package.manifest_names((ROOT / package.MANIFEST).read_bytes())
        inventory = literal_inventory((ROOT / package.INVENTORY).read_bytes(), 'SOURCE_FILES')
        support = (*current.SUPPORT, gate.SELF, gate.PROFILE, gate.HISTORY, *gate.SUPPORT)
        self.assertEqual(len(support), len(set(support)))
        for name in support:
            with self.subTest(path=name):
                self.assertEqual(manifest.count(name), 1)
                self.assertEqual(inventory.count(name), 1)
                self.assertTrue((ROOT / name).is_file())

    def test_both_complete_old_profiles_and_all_original_plans_are_unchanged(self):
        values = []
        for name, expected in current.RETAINED_PROFILES.items():
            raw = (ROOT / name).read_bytes()
            self.assertEqual(current.pin(raw), expected)
            values.append(json.loads(raw))
        for field in current.PLAN_FIELDS:
            self.assertEqual(values[0][field], values[1][field])
        self.assertEqual(len(values[0]['selectors']), 19)
        self.assertEqual(len(values[0]['test_ids']), 183)
        self.assertEqual(len(values[0]['ordinary_ids']), 132)
        self.assertEqual(len(values[0]['ordinary_additions']), 20)

    def test_all_117_retained_methods_match_the_original_complete_pinned_plan(self):
        from tools import hia_current_caller_source_gate as original
        from tools import hia_current_caller_source_gate_v2 as successor
        raw = (ROOT / original.PROFILE).read_bytes()
        self.assertEqual(original.pin(raw), original.PROFILE_PIN)
        value = json.loads(raw)
        self.assertEqual(len(value['unchanged_methods']), 117)
        self.assertEqual(value['partitions'],
                         successor.partition(json.loads((ROOT / original.ORIGINAL_PLAN).read_bytes())['test_ids']))
        for identity, expected in value['unchanged_methods'].items():
            name = identity.rsplit('.', 2)[0].replace('.', '/') + '.py'
            actual = successor.method_source((ROOT / name).read_bytes(), identity)
            with self.subTest(method=identity):
                self.assertEqual(successor.pin(actual), expected)

    def test_original_observer_has_a_complete_inverse_and_all_new_runtime_owners(self):
        from importlib import import_module
        from tests import hia_current_resource_binding_scope_v3 as bindings
        raw = (ROOT / bindings.OBSERVER).read_bytes()
        self.assertEqual(bindings.pin(raw), bindings.ORIGINAL_PIN)
        selected = bindings.program(raw)
        self.assertEqual(len(selected.body), 1)
        self.assertEqual(selected.body[0].name, 'observe_native_source_bindings')
        self.assertEqual(len(bindings.MERGED_RUNTIME_BINDINGS), 17)
        roles = current.resource_roles((ROOT / current.caller.CONTRACT).read_bytes())
        for name, module_name, key in bindings.MERGED_RUNTIME_BINDINGS:
            module = import_module(module_name)
            source = module.SOURCE if key is None else module.SOURCES[key]
            with self.subTest(path=name):
                self.assertIn(name, roles['NATIVE_SOURCE_FILES'])
                self.assertEqual(source, ROOT / name)
                self.assertTrue(source.is_file())

    def test_merged_resource_role_parser_rejects_missing_and_executable_declarations(self):
        raw = (ROOT / current.caller.CONTRACT).read_bytes()
        for before, after in (
            (b"SCALAR_LEAF_BUILD_FILES = ", b"OTHER_SCALAR_LEAF_BUILD_FILES = "),
            (b"OBJECT_VALIDATION_FILES = ('tools/check_hia_arm64_scalar_object.py',)",
             b"OBJECT_VALIDATION_FILES = tuple(['tools/check_hia_arm64_scalar_object.py'])"),
        ):
            self.assertEqual(raw.count(before), 1)
            with self.assertRaises((ValueError, SyntaxError)):
                current.resource_roles(raw.replace(before, after, 1))

    def test_registration_rejects_partial_duplicate_and_unknown_paths(self):
        for name in current.encoder.REGISTRATIONS:
            base = b'# v3 registration control\n'
            lines = [(('include ' + value + '\n') if name == 'MANIFEST.in'
                      else ("    '" + value + "',\n")).encode() for value in current.SUPPORT]
            self.assertEqual(current.registration_predecessor(name, base), base)
            self.assertEqual(current.registration_predecessor(name, base + b''.join(lines)), base)
            for raw in (base + lines[0], base + b''.join(lines) + lines[0]):
                with self.assertRaises(ValueError):
                    current.registration_predecessor(name, raw)
        with self.assertRaises(ValueError):
            current.registration_predecessor('../unreviewed', b'')


class CurrentEncoderCallerV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.domain = current.CurrentDomain()

    @classmethod
    def tearDownClass(cls):
        cls.domain.close()

    def scope(self):
        return current.current_scope(domain=self.domain)

    def test_actual_manifest_resources_and_complete_native_domain(self):
        domain = self.domain
        self.assertEqual(len(domain.native), current.SOURCE_PROFILES[domain.source_profile][0])
        self.assertEqual(len(domain.cold), current.SOURCE_PROFILES[domain.source_profile][1])
        self.assertEqual(len(domain.resources), 338)
        self.assertEqual(set(domain.resources) - set(domain.inventory), {current.encoder.CONTRACT})
        self.assertLessEqual(set(domain.roles['NATIVE_SOURCE_FILES']), set(domain.native))
        self.assertEqual(set(domain.manifest),
                         set(domain.resources) | set(domain.original_support) | set(domain.additional_support))
        self.assertTrue(domain.registered)
        self.assertFalse(set(current.SUPPORT).intersection(domain.native))
        self.assertFalse(any(current.QUALIFICATION.values()))
        domain.verify()

    def test_promoted_linker_is_one_current_resource_and_never_support(self):
        domain = self.domain
        name = 'examples/hia_bootstrap/elf_static_linker.hepta'
        self.assertIn(name, package._caller_initial_support(domain))
        self.assertEqual(domain.resources.count(name), 1)
        self.assertEqual(domain.manifest.count(name), 1)
        self.assertEqual(domain.inventory.count(name), 1)
        self.assertNotIn(name, domain.original_support)
        self.assertNotIn(name, domain.additional_support)
        support = domain.original_support + domain.additional_support
        self.assertEqual(len(support), len(set(support)))
        self.assertFalse(set(support).intersection(domain.resources))
        self.assertEqual(len(support) + len(domain.resources), len(domain.manifest))
        self.assertEqual(set(support) | set(domain.resources), set(domain.manifest))
        domain.verify()

    def test_complete_original_plan_and_actual_unfiltered_current_inventory(self):
        with self.scope() as domain:
            suite, ids = current.load_original_suite(domain)
            self.assertEqual(suite.countTestCases(), 183)
            self.assertEqual(list(ids), domain.profile['test_ids'])
            report = current.current_caller_admission(domain)
            self.assertEqual(report['actual_current_methods'], 132)
            self.assertEqual(report['actual_unfiltered_ids'], domain.profile['ordinary_ids'])
            self.assertEqual(report['additional_current_ids'], domain.profile['ordinary_additions'])
            self.assertEqual(len(report['rejected_mutations']), 7)
            self.assertTrue(report['actual_source_admit_and_finish_completed'])
            self.assertFalse(report['runtime_methods_executed'])
            self.assertFalse(any(report['qualification'].values()))
            helper_review = report['current_helper_caller_source_admission']
            self.assertEqual(helper_review['physical_current'],
                             report['complete_physical_sources'][current.CurrentHelperCallerSource.PATH])
            self.assertEqual(helper_review['additional_current_method_ids'],
                             [current.CurrentHelperCallerSource.ID])
            self.assertIn(current.CurrentHelperCallerSource.ID,
                          report['actual_unfiltered_helper_caller_ids'])
            self.assertFalse(helper_review['production_helper_source_projected'])
            self.assertEqual(set(report['current_resource_caller_source_admission']),
                             set(current.CurrentCallerResourceSource.RULES))
            for name, row in report['current_resource_caller_source_admission'].items():
                self.assertEqual(row['physical_current'], report['complete_physical_sources'][name])
                self.assertFalse(row['current_installed_behavior_qualified'])
                self.assertFalse(row['historical_domain_expanded'])
            self.assertTrue(report['current_store_service_source_admission'])
            for row in report['current_store_service_source_admission']:
                self.assertEqual(row['actual_current_helper'], report['complete_physical_sources'][
                    'hepta/hia_native_helpers.py'])
                self.assertEqual(row['actual_current_service'], report['complete_physical_sources'][
                    'hepta/hia_agent_service.py'])
                self.assertFalse(row['helper_reconstructed_as_historical_source'])
                self.assertFalse(row['current_helper_compatibility_qualified'])

    def test_current_resource_callers_use_existing_relations_and_keep_actual_bytes(self):
        domain = self.domain
        for name, rule in current.CurrentCallerResourceSource.RULES.items():
            with self.subTest(path=name):
                actual = domain.take(name)
                state = current.CurrentCallerResourceSource(domain, name, actual)
                self.assertEqual(current.pin(actual), rule['current'])
                self.assertEqual(current.pin(state.prior), rule['retained'])
                self.assertEqual(state.captures[name], actual)
                self.assertEqual(state.prior_take(ROOT / name), state.prior)
                self.assertEqual(state.captures[name], actual)
                review = state.review()
                self.assertFalse(review['historical_domain_expanded'])
                self.assertFalse(review['current_installed_behavior_qualified'])
                self.assertTrue(review['current_installed_behavior_still_required'])
                state.verify()
        domain.verify()

    def test_current_resource_caller_cannot_replace_physical_bytes_or_change_scope(self):
        domain = self.domain
        name = next(iter(current.CurrentCallerResourceSource.RULES))
        actual = domain.take(name)
        state = current.CurrentCallerResourceSource(domain, name, actual)
        with self.assertRaises(ValueError):
            current.CurrentCallerResourceSource(domain, name, state.prior)
        with self.assertRaises(ValueError):
            current.CurrentCallerResourceSource(domain, name, actual + b'\\n')
        with self.assertRaises(ValueError):
            current.CurrentCallerResourceSource(domain, 'tests/unreviewed.py', actual)
        def substituted(path):
            return state.prior if path == ROOT / name else path.read_bytes()
        with self.assertRaises(ValueError):
            current.CurrentCallerResourceSource(domain, name, actual, take=substituted)
        state.verify()
        domain.verify()

    def test_current_store_binding_is_scoped_and_restored_on_success_and_error(self):
        from tests import hia_store_source_history as store_history
        original = store_history.restore_evaluation_test
        for fail in (False, True):
            try:
                with self.scope():
                    self.assertIs(store_history.restore_evaluation_test,
                                  current.current_store_evaluation_test)
                    self.assertEqual(current._STORE_SOURCES.get(), [])
                    if fail:
                        raise RuntimeError('controlled Store source scope error')
            except RuntimeError as error:
                self.assertEqual(str(error), 'controlled Store source scope error')
            self.assertIs(store_history.restore_evaluation_test, original)
            self.assertIsNone(current._STORE_SOURCES.get())
        with self.assertRaises(ValueError):
            current.current_store_evaluation_test(b'unbound source')

    def test_unknown_relation_and_mixed_complete_agent_endpoints_fail(self):
        domain = self.domain
        original = domain.profile['agent_relation']
        for fault in ('bytes', 'path', 'missing-edit'):
            altered = deepcopy(original)
            if fault == 'bytes':
                altered['after']['sha256'] = '0' * 64
            elif fault == 'path':
                altered['path'] = 'tests/unreviewed.py'
            else:
                altered['edits'] = altered['edits'][1:]
            domain.profile['agent_relation'] = altered
            try:
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    domain.agent_previous()
            finally:
                domain.profile['agent_relation'] = original
        domain.verify()

    def test_registration_rejects_partial_and_duplicate_additions(self):
        for name in current.encoder.REGISTRATIONS:
            base = b'# explicit independent registration control\n'
            lines = [(('include ' + value + '\n') if name == 'MANIFEST.in'
                     else ("    '" + value + "',\n")).encode() for value in current.SUPPORT]
            self.assertEqual(current.registration_predecessor(name, base), base)
            self.assertEqual(current.registration_predecessor(name, base + b''.join(lines)), base)
            for raw in (base + lines[0], base + b''.join(lines) + lines[0]):
                with self.subTest(path=name), self.assertRaises(ValueError):
                    current.registration_predecessor(name, raw)
        with self.assertRaises(ValueError):
            current.registration_predecessor('../unreviewed', b'')

    def test_callbacks_cannot_substitute_historical_bytes_or_other_roots(self):
        with self.scope():
            selected = current.CurrentSelection(ROOT, read=lambda name: b'forged old source')
            with self.assertRaises(ValueError):
                selected.take(caller.CONTRACT)
            selected = current.CurrentSelection(ROOT)
            with self.assertRaises(ValueError):
                selected.retained_read('public', 'MANIFEST.in')
            with self.assertRaises(ValueError):
                current.CurrentSelection(ROOT / 'tests')
        with self.assertRaises(ValueError):
            current.CurrentSelection(ROOT)

    def test_scope_restores_source_bindings_on_success_and_body_error(self):
        before = (package.Selection, package.extend_caller_profile,
                  package.current_sdist_support, caller.original_resource_roles)
        for fail in (False, True):
            try:
                with self.scope() as domain:
                    self.assertIs(package.Selection, current.CurrentSelection)
                    self.assertEqual(caller.profile(current_package=True)['current_contract'],
                                     current.pin(domain.take(caller.CONTRACT)))
                    if fail:
                        raise RuntimeError('controlled current scope error')
            except RuntimeError as error:
                self.assertEqual(str(error), 'controlled current scope error')
            self.assertEqual((package.Selection, package.extend_caller_profile,
                              package.current_sdist_support, caller.original_resource_roles), before)

    def test_active_native_package_scope_refuses_in_memory_profile_injection(self):
        with self.scope() as domain:
            source = domain.continuation
            raw = domain.take('tools/hia_native_final_component_package.py')
            source.verify_package_reader(raw)
            qualification = domain.profile['qualification']
            previous = qualification['native_execution_qualified']
            self.assertFalse(previous)
            qualification['native_execution_qualified'] = True
            try:
                with self.assertRaises(ValueError):
                    source.verify_package_reader(raw)
            finally:
                qualification['native_execution_qualified'] = previous
            source.verify_package_reader(raw)
            domain.verify()

    def test_active_native_package_scope_refuses_changed_committed_reader_mode(self):
        with self.scope() as domain:
            source = domain.continuation
            raw = domain.take('tools/hia_native_final_component_package.py')
            source.verify_package_reader(raw)
            entry = source.base[current.SELF]
            previous = entry['mode']
            entry['mode'] = format(int(previous, 8) ^ 0o111, '06o')
            try:
                with self.assertRaises(ValueError):
                    source.verify_package_reader(raw)
            finally:
                entry['mode'] = previous
            source.verify_package_reader(raw)
            domain.verify()

    def test_live_inventory_mutation_and_truncated_plan_are_rejected(self):
        domain = self.domain
        old = domain.native
        domain.native = old[:-1]
        try:
            with self.assertRaises(ValueError):
                domain.verify()
        finally:
            domain.native = old
        with self.scope():
            with self.assertRaises(ValueError):
                current.load_original_suite(domain, domain.profile['selectors'][:-1])
        domain.verify()

    def test_loaded_contract_function_cannot_substitute_unreviewed_result(self):
        from tools import build_hia_json_preflight as preflight
        with patch.object(preflight, 'current_sources', return_value={}):
            with self.assertRaises(ValueError):
                self.domain.current_contract()
        self.domain.verify()

    def test_actual_resource_bridge_and_role_comparison_restore(self):
        from tests import hia_native_final_resource_binding_scope as bindings
        from tests import hia_native_resource_bindings as original
        from hepta import hia_agent_contract as contract
        with self.scope():
            from tests import test_hia_agent_installed_resources as controls
            observer = bindings.CurrentResourceObserver(ROOT)
            observed = observer.observe(ROOT, original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
            self.assertEqual(len(observed), 216)
            self.assertEqual(observer.report()['physical_resource_lookups'], 232)
            namespace = dict(vars(controls))
            saved = {name: namespace[name] for name in ('COMPILER_BUILD_FILES', 'RESOURCES', 'ROOT')}
            with current.current_resource_roles(namespace) as review:
                self.assertEqual(len(namespace['COMPILER_BUILD_FILES']), 1)
                self.assertEqual(len(contract.COMPILER_BUILD_FILES), 2)
                self.assertFalse(review['physical_capture_rewritten'])
            self.assertEqual({name: namespace[name] for name in saved}, saved)
            with self.assertRaises(ValueError):
                with current.current_resource_roles(namespace) as review:
                    review['current_product_execution_qualified'] = True
            self.assertEqual({name: namespace[name] for name in saved}, saved)


class CurrentHelperCallerSourceTests(unittest.TestCase):
    def test_full_current_test_source_preserves_every_original_method(self):
        source = current.CurrentHelperCallerSource
        actual = (ROOT / source.PATH).read_bytes()
        state = source(ROOT, actual)
        self.assertEqual(current.pin(state.prior), source.PRIOR)
        self.assertEqual(state.prior[:state.offset] + state.added + state.prior[state.offset:], actual)
        old = current.current_deadline.methods(state.prior)
        now = current.current_deadline.methods(actual)
        self.assertEqual(set(now) - set(old), {'WorkerHelperSourceTests.' + source.METHOD})
        self.assertTrue(all(now[name] == body for name, body in old.items()))
        self.assertEqual(state.review()['additional_current_method_ids'], [source.ID])
        self.assertFalse(state.review()['current_method_excluded_from_inventory'])
        self.assertFalse(state.review()['production_helper_source_projected'])
        state.verify()

    def test_changed_old_or_added_test_source_cannot_enter_current_relation(self):
        source = current.CurrentHelperCallerSource
        actual = (ROOT / source.PATH).read_bytes()
        for raw in (actual + b'\n', actual.replace(b'unknown-owner', b'changed-owner', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                source(ROOT, raw)

    def test_physical_capture_cannot_be_replaced_by_test_predecessor(self):
        source = current.CurrentHelperCallerSource
        state = source(ROOT, (ROOT / source.PATH).read_bytes())
        with self.assertRaises(ValueError):
            source(ROOT, state.prior)
        def false_take(path):
            return state.prior if path == ROOT / source.PATH else path.read_bytes()
        with self.assertRaises(ValueError):
            source(ROOT, state.actual, take=false_take)

    def test_test_relation_cannot_mutate_the_named_predecessor_or_helper_path(self):
        source = current.CurrentHelperCallerSource
        state = source(ROOT, (ROOT / source.PATH).read_bytes())
        state.prior += b'\n'
        with self.assertRaises(ValueError):
            state.verify()


class CurrentStoreServiceSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_frozen_component_sources as frozen
        cls.actual = {name: (ROOT / name).read_bytes() for name in frozen.CURRENT}
        cls.state = current.CurrentStoreServiceSource(ROOT, cls.actual)
        cls.restored = cls.state.restore()

    def copy_root(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-store-service-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name, raw in self.state.captures.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        return root

    def state_at(self, root):
        return current.CurrentStoreServiceSource(
            root, {name: (root / name).read_bytes() for name in self.actual})

    def test_actual_service_and_helper_remain_separate_from_old_comparison(self):
        from tools import hia_frozen_component_sources as frozen
        state = self.state
        self.assertEqual({name: current.pin(raw) for name, raw in self.restored.items()},
                         frozen.PREDECESSORS)
        self.assertEqual(state.captures[state.store.SERVICE], self.actual[state.store.SERVICE])
        self.assertEqual(state.prior_take(ROOT / state.helper_path),
                         (ROOT / state.helper_path).read_bytes())
        self.assertNotIn(state.helper_path, state.prior)
        review = state.review()
        self.assertEqual(len(review['unchanged_evaluation_definitions']), 5)
        self.assertNotEqual(review['actual_current_helper'], review['original_helper_context'])
        self.assertEqual(review['actual_current_helper']['bytes'], 72071)
        self.assertEqual(review['original_helper_context']['bytes'], 38924)
        for name in current.QUALIFICATION:
            self.assertFalse(review[name])
        self.assertFalse(review['helper_reconstructed_as_historical_source'])
        self.assertFalse(review['current_helper_compatibility_qualified'])
        self.assertFalse(review['original_complete_context_qualification_transferred'])
        self.assertEqual(len(review['current_validation_still_required']), 2)

    def test_old_fixture_readers_and_five_evaluation_definitions_stay_exact(self):
        state = self.state
        self.assertEqual(current.pin((ROOT / state.store.SELF).read_bytes()),
                         {'bytes': 12935, 'sha256':
                          'b669aabc8d868323564a173aff20fb6279fd95d7759a5e436cae016c62d7ac32'})
        self.assertEqual(sha256((ROOT / state.store.FIXTURE).read_bytes()).hexdigest(),
                         state.store.FIXTURE_SHA256)
        for name, expected in state.spec['unchanged_definitions'].items():
            with self.subTest(definition=name):
                body = state.store.definition(state.actual_service, name)
                self.assertEqual(current.pin(body), expected)
                self.assertEqual(body, state.store.definition(state.comparison_service, name))
                self.assertEqual(body, state.store.definition(state.prior[state.store.SERVICE], name))

    def test_old_complete_store_and_cold_domains_still_refuse_actual_current(self):
        from tools import hia_evaluation_cold_source_history as cold
        with self.assertRaises(ValueError):
            self.state.store.StoreControlDomain(ROOT, self.actual)
        with self.assertRaises(ValueError):
            cold.prepare(ROOT, {name: self.actual[name] for name in cold.CURRENT})

    def test_changed_actual_inputs_or_existing_authorities_are_rejected(self):
        state = self.state
        for name in (state.store.SERVICE, state.helper_path, state.helper_authority,
                     state.behavior.PROFILE, state.store.FIXTURE,
                     'hepta/hia_evaluation_native.py'):
            with self.subTest(path=name):
                root = self.copy_root()
                target = root / name
                target.write_bytes(target.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    self.state_at(root)

    def test_callback_or_supplied_input_cannot_replace_actual_source(self):
        root = self.copy_root()
        service = self.state.store.SERVICE
        def substituted(path):
            return self.state.comparison_service if path == root / service else path.read_bytes()
        with self.assertRaises(ValueError):
            current.CurrentStoreServiceSource(root, {service: (root / service).read_bytes()},
                                              take=substituted)
        with self.assertRaises(ValueError):
            current.CurrentStoreServiceSource(root, {service: self.state.comparison_service})

    def test_terminal_current_helper_content_inode_and_mode_are_owned(self):
        for mutation in ('content', 'inode', 'mode'):
            with self.subTest(mutation=mutation):
                root = self.copy_root()
                state = self.state_at(root)
                path = root / state.helper_path
                if mutation == 'content':
                    path.write_bytes(path.read_bytes() + b'\n')
                elif mutation == 'inode':
                    replacement = path.with_suffix('.replacement')
                    replacement.write_bytes(path.read_bytes())
                    replacement.replace(path)
                else:
                    path.chmod(path.stat().st_mode ^ 0o100)
                with self.assertRaises(ValueError):
                    state.verify()

    def test_named_relation_and_loaded_projector_cannot_change_after_admission(self):
        root = self.copy_root()
        state = self.state_at(root)
        with patch.object(state.behavior, 'project_service', return_value=state.comparison_service):
            with self.assertRaises(ValueError):
                state.verify()
        state.verify()
        state.prior[state.helper_path] = b'pretended historical helper'
        with self.assertRaises(ValueError):
            state.verify()


if __name__ == '__main__':
    unittest.main()
