"""Current caller files and fixed historical assertion data have separate custody."""
import ast
from contextlib import contextmanager
from hashlib import sha256
import inspect
import os
from pathlib import Path
import stat
import tempfile
import unittest

from tests import hia_current_caller_input_profile as history
from tests import hia_retained_solver_contract_data as solver

ROOT = Path(__file__).resolve().parents[1]


def endpoints():
    return {key: {'bytes': row[0], 'sha256': row[1]} for key, row in (
        ('expected_prior', solver.PRIOR), ('expected_proof', solver.PROOF_PRIOR),
        ('expected_tools', solver.TOOLS_PRIOR))}


class CurrentCallerInputProfileTests(unittest.TestCase):
    def stage(self, *, store=True):
        directory = tempfile.TemporaryDirectory(prefix='hia-current-caller-data-control-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        for name in (*solver.INPUTS, *((solver.STORE_DELIVERY,) if store else ())):
            raw, mode = solver._physical(ROOT / name)
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        captured = {name: solver._physical(root / name) for name in (
            solver.CONTRACT, solver.PROOF, solver.TOOLS, *((solver.STORE_DELIVERY,) if store else ()))}
        return root, captured

    def test_current_contract_and_store_keep_physical_bytes_and_both_old_endpoints(self):
        root, captured = self.stage()
        original = dict(captured)
        with solver.prepare(root, captured, **endpoints()) as state:
            self.assertEqual(solver.pin(captured[solver.CONTRACT][0]), solver.AARCH64_CURRENT)
            self.assertEqual(solver.pin(state.sources[solver.CONTRACT][0]), solver.PRIOR)
            intermediate = solver.solver_source_predecessor(captured[solver.CONTRACT][0])
            self.assertEqual(solver.pin(intermediate), solver.CURRENT)
            self.assertEqual(intermediate.replace(solver.COMPILER_PRIOR, solver.COMPILER_CURRENT, 1),
                             captured[solver.CONTRACT][0])
            self.assertEqual(solver.pin(captured[solver.STORE_DELIVERY][0]), solver.STORE_DELIVERY_CURRENT)
            self.assertEqual(solver.pin(state.sources[solver.STORE_DELIVERY][0]), solver.STORE_DELIVERY_PRIOR)
            self.assertEqual(state.sources[solver.STORE_DELIVERY][1], captured[solver.STORE_DELIVERY][1])
            self.assertEqual(state.physical[solver.STORE_DELIVERY], captured[solver.STORE_DELIVERY])
            self.assertEqual(captured, original)
            self.assertTrue(state.report['solver_source_comparison']['aarch64_source_relation_verified'])
            self.assertFalse(state.report['store_delivery_source_data']['physical_capture_rewritten'])
            self.assertFalse(state.report['product_qualification_transferred'])
        self.assertEqual(captured, original)

    def test_unknown_contract_store_and_partial_source_edits_fail_before_yield(self):
        for name, transform in ((solver.CONTRACT, solver.solver_source_predecessor),
                                (solver.STORE_DELIVERY, solver.store_delivery_predecessor)):
            raw = (ROOT / name).read_bytes()
            for changed in (raw + b'\n', raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1])):
                with self.subTest(path=name, bytes=len(changed)), self.assertRaises(ValueError):
                    transform(changed)
        raw = (ROOT / solver.CONTRACT).read_bytes()
        with self.assertRaises(ValueError):
            solver.solver_source_predecessor(raw.replace(b'selfhost_aarch64.hepta', b'selfhost_aarch64.other', 1))

    def test_every_current_solver_input_and_store_refuse_late_bytes_modes_and_equal_inode_replacement(self):
        for name in (*solver.INPUTS, solver.STORE_DELIVERY):
            for change in ('bytes', 'mode', 'inode'):
                root, captured = self.stage()
                with self.subTest(path=name, change=change), self.assertRaises(ValueError):
                    with solver.prepare(root, captured, **endpoints()):
                        path = root / name
                        if change == 'bytes':
                            path.write_bytes(path.read_bytes() + b'\n')
                        elif change == 'mode':
                            path.chmod(stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR)
                        else:
                            replacement = root / 'replacement'
                            replacement.write_bytes(path.read_bytes())
                            replacement.chmod(stat.S_IMODE(path.stat().st_mode))
                            os.replace(replacement, path)

    def test_solver_and_store_capture_identity_and_report_cannot_be_relabelled(self):
        for field in ('identity-map', 'identity-value', 'report'):
            root, captured = self.stage()
            with self.subTest(field=field), self.assertRaises(ValueError):
                with solver.prepare(root, captured, **endpoints()) as state:
                    if field == 'identity-map':
                        state.physical_identities = dict(state.physical_identities)
                    elif field == 'identity-value':
                        state.physical_identities[solver.STORE_DELIVERY] = (0, 0)
                    else:
                        state._report['store_delivery_source_data']['physical_capture_rewritten'] = True

    def test_current_compiler_roles_and_complete_sdist_inventory_are_observed_directly(self):
        from hepta import hia_agent_contract as contract
        from tests import test_hia_agent_installed_resources as controls
        from tools.hia_selfhost_contract import SOURCE_FILES, CONTRACT_PATH
        from tools.hia_release import BOOTSTRAP_FILES
        capture = history.Capture(ROOT)
        value = history.profile(capture, current_package=True)
        raw = capture.read(history.CONTRACT)
        self.assertEqual(history.pin(raw), value['current_contract'])
        declarations = history.roles(raw)
        for name, expected in declarations.items():
            self.assertEqual(getattr(contract, name), expected)
            self.assertEqual(getattr(controls, name), expected)
        self.assertEqual(contract.COMPILER_BUILD_FILES, (
            'examples/hia_bootstrap/core_json_cli_packer.hepta',
            'examples/hia_bootstrap/selfhost_aarch64.hepta'))
        self.assertEqual(contract.SOURCE_BUILD_FILES, (
            'examples/hia_bootstrap/source_build_policy.hepta',
            'examples/hia_bootstrap/selfhost.hepta',
            'examples/hia_bootstrap/source_build_packer.hepta'))
        self.assertEqual(controls.RESOURCES, history.resources(declarations))
        self.assertEqual(len(controls.RESOURCES), len(set(controls.RESOURCES)))
        for paths in ((*SOURCE_FILES, CONTRACT_PATH), BOOTSTRAP_FILES):
            self.assertLessEqual(set(controls.RESOURCES), set(paths))
        self.assertEqual(controls.SDIST_SUPPORT_FILES,
                         tuple(value['original_sdist_support']) + tuple(value['additional_sdist_support']))
        manifest = capture.read('MANIFEST.in')
        self.assertEqual(history.pin(manifest), value['current_manifest'])
        names = [line.removeprefix('include ') for line in manifest.decode().splitlines()
                 if line.startswith('include ')]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), set(controls.RESOURCES) | set(controls.SDIST_SUPPORT_FILES))
        for name in names:
            capture.read(name)
        for name, expected in value['current_trace_sources'].items():
            self.assertEqual(history.pin(capture.rows[name][0]), expected)
        capture.verify()

    def test_all_original_resource_and_solver_method_bodies_remain_exact(self):
        value = history.profile()
        # Python 3.13+ omits empty AST fields by default. Keep the complete
        # representation used by the existing method hashes on every runtime.
        dump_options = {'include_attributes': False}
        if 'show_empty' in inspect.signature(ast.dump).parameters:
            dump_options['show_empty'] = True
        for name, expected in value['original_control_methods'].items():
            raw = (ROOT / name).read_bytes()
            if name == history.RESOURCE_CALLER:
                from tools import hia_borrowed_u64_ndu as package_successor
                capture = history.Capture(ROOT)
                raw, review = package_successor.consumer_predecessor(
                    name, capture.read(name), capture.read)
                self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
                capture.verify()
            methods = {group.name + '.' + node.name: sha256(ast.dump(
                node, **dump_options).encode()).hexdigest()
                for group in ast.parse(raw).body if isinstance(group, ast.ClassDef)
                for node in group.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
            self.assertEqual(methods, expected)

    def test_original_role_data_restores_on_success_and_error_without_changing_current_contract(self):
        from hepta import hia_agent_contract as contract
        from tests import test_hia_agent_installed_resources as controls
        for fail in (False, True):
            namespace = dict(vars(controls))
            before = {name: namespace[name] for name in ('COMPILER_BUILD_FILES', 'RESOURCES', 'ROOT')}
            with self.subTest(error=fail):
                try:
                    with history.original_resource_roles(namespace) as review:
                        self.assertEqual(namespace['COMPILER_BUILD_FILES'], (
                            'examples/hia_bootstrap/core_json_cli_packer.hepta',))
                        self.assertEqual(len(contract.COMPILER_BUILD_FILES), 2)
                        self.assertFalse(review['physical_capture_rewritten'])
                        self.assertFalse(review['current_product_execution_qualified'])
                        if fail:
                            raise RuntimeError('controlled original role error')
                except RuntimeError as error:
                    self.assertEqual(str(error), 'controlled original role error')
                self.assertEqual({name: namespace[name] for name in before}, before)

    def test_original_solver_data_restores_on_success_and_error_with_actual_capture_preserved(self):
        for fail in (False, True):
            namespace = {'ROOT': ROOT}
            with self.subTest(error=fail):
                try:
                    with history.original_solver_data(namespace) as review:
                        stage = namespace['ROOT']
                        self.assertNotEqual(stage, ROOT)
                        self.assertEqual(solver.pin((stage / solver.CONTRACT).read_bytes()), solver.CURRENT)
                        self.assertEqual(solver.pin((ROOT / solver.CONTRACT).read_bytes()), solver.AARCH64_CURRENT)
                        self.assertFalse(review['current_product_execution_qualified'])
                        if fail:
                            raise RuntimeError('controlled original solver error')
                except RuntimeError as error:
                    self.assertEqual(str(error), 'controlled original solver error')
                self.assertEqual(namespace['ROOT'], ROOT)
                self.assertFalse(stage.exists())

    def test_retained_data_and_review_mutation_refuse_after_restoring_current_bindings(self):
        from tests import test_hia_agent_installed_resources as controls
        for kind in ('solver-root', 'solver-review', 'role-data', 'role-review', 'gate-root', 'gate-review'):
            namespace = dict(vars(controls)) if kind.startswith('role') else {'ROOT': ROOT}
            original = dict(namespace)
            scope = (history.original_resource_roles if kind.startswith('role') else
                     history.original_gate_data if kind.startswith('gate') else history.original_solver_data)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with scope(namespace) as review:
                    if kind.endswith('review'):
                        review['current_product_execution_qualified'] = True
                    elif kind == 'role-data':
                        namespace['COMPILER_BUILD_FILES'] = ()
                    else:
                        namespace['ROOT'] = ROOT
            self.assertEqual(namespace, original)

    def test_all_new_profile_sources_have_exact_hosted_and_sdist_membership(self):
        from tests.test_hia_agent_installed_resources import SDIST_SUPPORT_FILES
        from tools.hia_selfhost_contract import SOURCE_FILES
        lines = (ROOT / 'MANIFEST.in').read_text().splitlines()
        for name in (history.SELF, history.PROFILE, __file__.removeprefix(str(ROOT) + '/'),
                     'tests/test_hia_current_caller_physical_inventory.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(SDIST_SUPPORT_FILES.count(name), 1)
            self.assertEqual(lines.count('include ' + name), 1)

    def test_current_gate_reader_composes_the_fixed_group_without_relabeling_physical_sources(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_additive_caller_gate_history as gates
        capture = generation.PhysicalHistory(ROOT, Path.read_bytes)
        prior, state = generation.additive_caller_gate_predecessors(capture, gates.SOURCES)
        self.assertEqual({name: generation.pin(raw) for name, raw in prior.items()},
                         generation.ADDITIVE_GATE_PRIOR)
        self.assertEqual(state['capture'].root, ROOT)
        for name in gates.SOURCES:
            self.assertEqual(capture.captures[name], (ROOT / name).read_bytes())
            self.assertEqual(state['review']['complete_physical_sources'][name],
                             history.pin((ROOT / name).read_bytes()))
        self.assertNotEqual(state['review']['complete_physical_sources'][history.CALLER_READER],
                            state['review']['complete_fixed_relation_current_sources'][history.CALLER_READER])
        self.assertTrue(state['review']['complete_current_to_fixed_inverse_and_forward_verified'])
        self.assertFalse(state['review']['current_product_execution_qualified'])
        generation.verify_additive_caller_gate_sources(capture, state)

    def test_current_gate_prefix_rejects_unreviewed_sources_and_missing_authorities(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_additive_caller_gate_history as gates
        for changed in (history.CALLER_READER, gates.SOURCES[0], history.PROFILE, history.SELF):
            for fault in ('bytes', 'missing'):
                with self.subTest(path=changed, fault=fault), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    for name in (gates.SELF, gates.FIXTURE, *gates.SOURCES, history.SELF, history.PROFILE):
                        path = root / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes((ROOT / name).read_bytes())
                    path = root / changed
                    if fault == 'bytes':
                        path.write_bytes(path.read_bytes() + b'\n')
                    else:
                        path.unlink()
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        generation.additive_caller_gate_predecessors(
                            generation.PhysicalHistory(root, Path.read_bytes), gates.SOURCES)

    def test_capture_rejects_relabelled_owner_rows_late_mode_and_equal_byte_inode(self):
        for fault in ('owner', 'rows', 'mode', 'inode'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                path = root / 'source'
                path.write_bytes(b'complete physical data\n')
                capture = history.Capture(root)
                capture.read('source')
                if fault == 'owner':
                    capture.rows = dict(capture.rows)
                elif fault == 'rows':
                    capture.rows.clear()
                elif fault == 'mode':
                    path.chmod(stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR)
                else:
                    replacement = root / 'replacement'
                    replacement.write_bytes(path.read_bytes())
                    os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    capture.verify()

    def test_final_callback_cannot_rewrite_an_earlier_current_physical_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ('first', 'last'):
                (root / name).write_bytes(b'current source\n')
            armed = False
            def take(path):
                raw = path.read_bytes()
                if armed and path.name == 'last':
                    (root / 'first').write_bytes(b'late changed source\n')
                return raw
            capture = history.Capture(root, take)
            capture.read('first')
            capture.read('last')
            armed = True
            with self.assertRaisesRegex(ValueError, 'terminal physical source differs'):
                capture.verify()

    def test_current_installed_proof_prefix_refuses_late_physical_and_owner_changes(self):
        from tools import hia_current_source_generation as generation
        from tools import hia_borrowed_u64_ndu as package_successor
        for fault in ('bytes', 'mode', 'inode', 'owner'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                for name in (generation.RESOURCE_CALLER, generation.INSTALLED_PROOF_SOURCE_FIXTURE,
                             generation.ENGINE, package_successor.SELF, package_successor.PROFILE,
                             'docs/HIA_NATIVE_BORROWED_U64_CONSTRUCTION_V1.json'):
                    path = root / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes((ROOT / name).read_bytes())
                def take(path):
                    raw = path.read_bytes()
                    if path == root / generation.ENGINE:
                        target = root / generation.RESOURCE_CALLER
                        if fault == 'bytes':
                            target.write_bytes(target.read_bytes() + b'\n')
                        elif fault == 'mode':
                            target.chmod(stat.S_IMODE(target.stat().st_mode) ^ stat.S_IXUSR)
                        elif fault == 'inode':
                            replacement = root / 'replacement'
                            replacement.write_bytes(target.read_bytes())
                            os.replace(replacement, target)
                        else:
                            capture.captures = dict(capture.captures)
                    return raw
                capture = generation.PhysicalHistory(root, take)
                with self.assertRaises(ValueError):
                    generation.retained_installed_proof_source_predecessor(
                        capture, (root / generation.RESOURCE_CALLER).read_bytes())


if __name__ == '__main__':
    unittest.main()
