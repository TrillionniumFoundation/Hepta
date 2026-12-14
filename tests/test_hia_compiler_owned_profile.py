"""Source-only policy controls; no target, image loader, native owner or HIA VM runs."""
from __future__ import annotations

import ast
import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'compiler_owned_policy_source_controls', ROOT / 'hepta/hia_compiler_owned_profile.py')
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


def arguments():
    return [
        {'role': role, 'type': typ, 'authority': authority,
         'input_name': 'owned-input-' + str(index) + '.bin',
         'input_sha256': 'a' * 64,
         'storage_name': 'owned-compiler-resource-' + str(index) + '.bin'}
        for index, (role, typ, authority) in enumerate(zip(
            policy.ROLES, policy.PARAMETERS, policy.REGION_AUTHORITIES, strict=True))
    ]


def synthetic_binding():
    # Synthetic records exercise the actual closed policy, never a native proof.
    provenance = {
        'schema': 'hepta.audit.real-compiler-full-resource.v2',
        'compiler_source_bytes': 466227,
        'compiler_source_sha256': policy.COMPILER_SOURCE_SHA256,
        'logical_entry_source_name': 'f0', 'entry_parameters': list(policy.PARAMETERS),
        'entry_returns': ['u32'], 'declared_effects_preserved': ['read', 'write', 'trap'],
        'functions': 125, 'blocks': 1470, 'operations': 8136,
        'function_source_order': ['f' + str(n) for n in range(125)],
        'original_bodies_and_declarations_preserved': True,
        'pointer_ownership_established': False, 'executed': False,
        'whole_f0_execution_or_bootstrap_qualified': False,
        'workspace_sha256': 'b' * 64,
    }
    abi = {
        'schema': 'hepta.hia.resource-slot-entry.v2', 'profile': policy.CODE_PROFILE,
        'parameters': list(policy.PARAMETERS), 'returns': ['u32'],
        'effects': ['read', 'write', 'trap'], 'logical_slot_bytes': 16,
        'descriptor_bytes': 256, 'pointer_ownership_established': False,
        'memory_authority_required': policy.CODE_AUTHORITY,
        'image_sha256': 'c' * 64, 'descriptor_sha256': 'd' * 64,
    }
    build = {
        'schema': 'hepta.hia.resource-module-build.v2', 'profile': policy.CODE_BUILD_PROFILE,
        'module_object_profile': policy.CODE_PROFILE, 'kernel_policy': policy.CODE_KERNEL_POLICY,
        'status': 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED',
        'logical_entry_source_name': 'f0', 'workspace_sha256': 'b' * 64,
        'core_sha256': 'e' * 64, 'executable_sha256': 'c' * 64,
        'memory_authority_requested': policy.CODE_AUTHORITY,
        'memory_authority_established_by_build': False,
        'resource_pointer_ownership_established': False, 'target_executed': False,
        'source_manifest': {name: 'f' * 64 for name in policy.SOURCE_PATHS},
        'entry_abi': abi,
    }
    return build, provenance


class CompilerOwnedProfileSourceTests(unittest.TestCase):
    def test_exact_full_input_and_independent_maximum_are_admitted(self):
        self.assertEqual(policy.validate_lengths((466227, 1 << 20, 1 << 20)), 2563379)
        self.assertEqual(policy.validate_lengths((1 << 20,) * 3), 3145728)
        self.assertEqual(policy.validate_lengths((1, 1 << 20, 1 << 20)), 2097153)
        self.assertEqual(policy.validate_lengths((0, 0, 0)), 0)
        p = policy.policy()
        self.assertEqual((p['per_region_limit_bytes'], p['aggregate_resource_limit_bytes']),
                         (1048576, 3145728))
        self.assertEqual(p['owned_target_seconds'], 2)
        self.assertFalse(p['old_v2_authority_grants_this_policy'])
        self.assertFalse(p['descriptor_establishes_ownership'])

    def test_per_region_aggregate_and_integer_boundaries_refuse(self):
        for lengths in (
                (1 << 20, 1 << 20, (1 << 20) + 1), ((1 << 20) + 1, 0, 0),
                (0, -1, 0), (0, True, 0), (0, 0, 1.0), (0, 0), [0, 0, 0]):
            with self.subTest(lengths=lengths), self.assertRaises(ValueError):
                policy.validate_lengths(lengths)
        # With three one-MiB regions, an isolated aggregate excess is impossible.

    def test_authority_signature_and_boolean_external_boundary(self):
        policy.require_authority(policy.MEMORY_AUTHORITY)
        policy.require_signature(('readbuf', 'mutbuf', 'mutbuf'), 'u32', 14)
        for authority in (policy.CODE_AUTHORITY, '', None, True, 'owned-readonly.v1'):
            with self.subTest(authority=authority), self.assertRaises(ValueError):
                policy.require_authority(authority)
        for params, result, effects in (
                (('mutbuf', 'readbuf', 'mutbuf'), 'u32', 14),
                (('readbuf', 'mutbuf'), 'u32', 14),
                (('readbuf', 'mutbuf', 'bool'), 'u32', 14),
                (policy.PARAMETERS, 'u64', 14),
                (policy.PARAMETERS, 'u32', 6),
                (list(policy.PARAMETERS), 'u32', 14)):
            with self.subTest(signature=(params, result, effects)), self.assertRaises(ValueError):
                policy.require_signature(params, result, effects)

    def test_arguments_bind_order_roles_exclusivity_and_no_raw_pointer(self):
        original = arguments()
        self.assertEqual(policy.validate_arguments(original),
                         tuple('owned-input-' + str(n) + '.bin' for n in range(3)))
        mutations = [
            (0, 'role', 'compiler_output'), (1, 'role', 'compiler_workspace'),
            (1, 'authority', 'owned-readonly.v1'), (0, 'authority', 'unknown'),
            (1, 'type', 'readbuf'), (2, 'storage_name', original[1]['storage_name']),
            (2, 'input_name', original[1]['input_name']),
            (0, 'input_name', '../secret'), (0, 'input_sha256', 'G' * 64),
            (0, 'address', 4096),
        ]
        for index, key, value in mutations:
            changed = copy.deepcopy(original)
            changed[index][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                policy.validate_arguments(changed)

    def test_policy_retains_v2_code_evidence_without_granting_ownership(self):
        build, provenance = synthetic_binding()
        before = copy.deepcopy(build)
        record = policy.make_policy_record(build, '1' * 64, provenance, '2' * 64)
        self.assertEqual(build, before)
        self.assertEqual(record['code_entry_abi'], build['entry_abi'])
        self.assertIsNot(record['code_entry_abi'], build['entry_abi'])
        self.assertEqual(record['code_entry_abi']['memory_authority_required'], policy.CODE_AUTHORITY)
        self.assertEqual(record['memory_authority_requested'], policy.MEMORY_AUTHORITY)
        self.assertFalse(record['memory_authority_established_by_build'])
        self.assertFalse(record['target_executed'])
        self.assertFalse(record['whole_compiler_or_bootstrap_qualified'])
        self.assertEqual(policy.require_policy_record(
            record, build, '1' * 64, provenance, '2' * 64), record)

    def test_noncompiler_or_relabelled_v2_build_is_refused(self):
        build, provenance = synthetic_binding()
        for key, value in (
                ('logical_entry_source_name', 'other'),
                ('target_executed', True),
                ('memory_authority_requested', policy.MEMORY_AUTHORITY),
                ('resource_pointer_ownership_established', True),
                ('workspace_sha256', '0' * 64),
                ('source_manifest', {})):
            changed = copy.deepcopy(build)
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                policy.make_policy_record(changed, '1' * 64, provenance, '2' * 64)
        for key, value in (('functions', 124), ('compiler_source_sha256', '0' * 64),
                           ('executed', True), ('entry_returns', ['u64'])):
            changed = copy.deepcopy(provenance)
            changed[key] = value
            with self.subTest(provenance=key), self.assertRaises(ValueError):
                policy.make_policy_record(build, '1' * 64, changed, '2' * 64)
        for key in ('compiler_source_bytes', 'functions', 'blocks', 'operations'):
            for value in (float(provenance[key]), True):
                changed = copy.deepcopy(provenance)
                changed[key] = value
                with self.subTest(provenance=key, value=value), self.assertRaises(ValueError):
                    policy.make_policy_record(build, '1' * 64, changed, '2' * 64)
        for key in ('logical_slot_bytes', 'descriptor_bytes'):
            for value in (float(build['entry_abi'][key]), True):
                changed = copy.deepcopy(build)
                changed['entry_abi'][key] = value
                with self.subTest(abi=key, value=value), self.assertRaises(ValueError):
                    policy.make_policy_record(changed, '1' * 64, provenance, '2' * 64)

    def test_closed_policy_cannot_be_expanded_or_rebound(self):
        build, provenance = synthetic_binding()
        original = policy.make_policy_record(build, '1' * 64, provenance, '2' * 64)
        for key, value in (
                ('code_build_sha256', '3' * 64), ('compiler_provenance_sha256', '3' * 64),
                ('memory_authority_established_by_build', True),
                ('target_executed', True), ('target_executed', 0),
                ('memory_authority_established_by_build', 0), ('unreviewed', True)):
            changed = copy.deepcopy(original)
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                policy.require_policy_record(changed, build, '1' * 64, provenance, '2' * 64)
        for key, value in (('aggregate_resource_limit_bytes', 4 << 20),
                           ('per_region_limit_bytes', 2 << 20), ('owned_target_seconds', 3),
                           ('owned_target_seconds', 2.0),
                           ('descriptor_establishes_ownership', 0)):
            changed = copy.deepcopy(original)
            changed['policy'][key] = value
            with self.subTest(policy=key), self.assertRaises(ValueError):
                policy.require_policy_record(changed, build, '1' * 64, provenance, '2' * 64)

    def test_old_v2_authority_and_aggregate_guard_remain_closed(self):
        native = ast.parse((ROOT / 'hepta/hia_resource_module_native_v2.py').read_text())
        token = next(ast.literal_eval(n.value) for n in native.body
                     if isinstance(n, ast.Assign)
                     and any(isinstance(t, ast.Name) and t.id == 'MEMORY_AUTHORITY' for t in n.targets))
        source = ast.parse((ROOT / 'hepta/hia_resource_modules_v2.py').read_text())
        guard = next(n for n in source.body if isinstance(n, ast.FunctionDef)
                     and n.name == '_require_resource_authority')
        namespace = {'MEMORY_AUTHORITY': token}
        exec(compile(ast.Module(body=[guard], type_ignores=[]), '<original-v2-authority>', 'exec'),
             namespace)
        namespace['_require_resource_authority'](policy.CODE_AUTHORITY)
        with self.assertRaises(ValueError):
            namespace['_require_resource_authority'](policy.MEMORY_AUTHORITY)
        adapter = ast.parse((ROOT / 'tests/hia_resource_owned_adapter_v2.py').read_text())
        main = next(n for n in adapter.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        matches = [n for n in main.body if isinstance(n, ast.If)
                   and ast.unparse(n.test) == 'sum((len(value) for value in inputs.values())) > 2 << 20']
        self.assertEqual(len(matches), 1)
        retained = ast.Module(body=copy.deepcopy(matches), type_ignores=[])
        exec(compile(retained, '<original-v2-aggregate>', 'exec'),
             {'inputs': {0: b'a' * (1 << 20), 1: b'b' * (1 << 20)}})
        with self.assertRaises(ValueError):
            exec(compile(retained, '<original-v2-aggregate>', 'exec'),
                 {'inputs': {0: b'a', 1: b'b' * (1 << 20), 2: b'c' * (1 << 20)}})

    def test_adapter_checks_policy_original_source_and_bounds_before_allocation(self):
        raw = (ROOT / 'tests/hia_compiler_owned_adapter.py').read_text()
        tree = ast.parse(raw)
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        calls = {}
        for node in ast.walk(main):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                calls.setdefault(node.func.id, []).append(node.lineno)
        before = max(calls['require_signature'] + calls['require_policy_record']
                     + calls['validate_arguments'] + calls['validate_lengths']
                     + calls['compiler_resource_workspace_wire'])
        self.assertLess(before, min(calls['OwnedMutableRegion'] + calls['NativeHiaJsonImage']))
        self.assertEqual(len(calls['compiler_resource_workspace_wire']), 1)
        # The independent observer must read the same fixed historical corpus.
        # An active compiler path is never an alias, even before the SHA check.
        assignments = [node for node in main.body if isinstance(node, ast.Assign)
                       and len(node.targets) == 1
                       and isinstance(node.targets[0], ast.Name)
                       and node.targets[0].id == 'compiler_path']
        source_guards = [node for node in main.body if isinstance(node, ast.If)
                         and ast.unparse(node.test) ==
                         'COMPILER_SOURCE.resolve() != compiler_path']
        self.assertEqual(len(assignments), 1)
        self.assertEqual(len(source_guards), 1)
        expected_path = ROOT / 'tests/fixtures/hia_selfhost_original_afe63724.hepta'
        stage = compile(ast.Module(
            body=copy.deepcopy([assignments[0], source_guards[0]]), type_ignores=[]),
            '<historical-compiler-source-custody>', 'exec')
        namespace = {'root': ROOT, 'COMPILER_SOURCE': expected_path}
        exec(stage, namespace)
        self.assertEqual(namespace['compiler_path'], expected_path)
        with self.assertRaisesRegex(ValueError, 'original compiler source resolved'):
            exec(stage, {'root': ROOT,
                         'COMPILER_SOURCE': ROOT / 'examples/hia_bootstrap/selfhost.hepta'})
        self.assertLess(source_guards[0].lineno, calls['compiler_resource_workspace_wire'][0])
        self.assertIn(
            'compiler_raw = _read(compiler_path, 1 << 20, COMPILER_SOURCE_SHA256, private=False)',
            raw)
        self.assertIn(
            'if _read(compiler_path, 1 << 20, COMPILER_SOURCE_SHA256, private=False) != compiler_raw:',
            raw)
        self.assertNotIn('build_compiler_workspace', calls)
        # The new entry returns this invocation's original complete encoding;
        # the adapter compares bytes directly and never accepts a mutable view.
        wire_guards = [node for node in main.body if isinstance(node, ast.If)
                       and ast.unparse(node.test) ==
                       'type(fixed_workspace_wire) is not bytes or workspace_raw != fixed_workspace_wire']
        self.assertEqual(len(wire_guards), 1)
        self.assertLess(calls['compiler_resource_workspace_wire'][0], wire_guards[0].lineno)
        self.assertLess(wire_guards[0].lineno, calls['require_policy_record'][0])
        wire_stage = compile(ast.Module(body=copy.deepcopy(wire_guards), type_ignores=[]),
                             '<complete-immutable-workspace-comparison>', 'exec')
        complete = b'{"complete":"workspace"}'
        exec(wire_stage, {'workspace_raw': complete, 'fixed_workspace_wire': complete})
        for changed in (complete[:-1], complete[:-1] + b'!', bytearray(complete),
                        memoryview(complete), complete.decode()):
            with self.subTest(wire_type=type(changed).__name__), self.assertRaisesRegex(
                    ValueError, 'complete original 125-function workspace'):
                exec(wire_stage, {'workspace_raw': complete, 'fixed_workspace_wire': changed})
        self.assertEqual(len(calls['bounded_json_wire']), 1)
        self.assertIn('provenance_raw != bounded_json_wire(provenance, 2 << 20)', raw)
        self.assertIn("request['policy_sha256']", raw)
        self.assertIn("'target_compilation_or_bootstrap_qualified': False", raw)
        # The target call remains guarded and none is performed by this test.
        self.assertEqual(len(calls['call']), 1)

        # Exercise the actual shared-file constructor, never the native entry.
        import errno
        import os
        import stat
        import tempfile
        from tests.hia_borrowed_cfg_owned_adapter import OwnedMutableRegion as CfgRegion

        adapter_spec = importlib.util.spec_from_file_location(
            'compiler_owned_adapter_namespace_control', ROOT / 'tests/hia_compiler_owned_adapter.py')
        adapter = importlib.util.module_from_spec(adapter_spec)
        adapter_spec.loader.exec_module(adapter)
        CompilerRegion = adapter._compiler_owned_region_class()
        self.assertEqual(CompilerRegion.__bases__, (CfgRegion,))
        for name in ('check', 'bytes', 'flush', 'close', '__enter__', '__exit__'):
            self.assertIs(getattr(CompilerRegion, name), getattr(CfgRegion, name))

        with tempfile.TemporaryDirectory(prefix='compiler-region-source-') as directory:
            folder = Path(directory).resolve()
            folder.chmod(0o700)
            initial = b'\x00\x01\x7f\x80\xff'
            changed = initial[::-1]
            for region_type, name in (
                    (CompilerRegion, 'owned-compiler-resource-control.bin'),
                    (CfgRegion, 'owned-cfg-control.bin')):
                with self.subTest(storage=name):
                    with region_type(folder, name, initial) as region:
                        self.assertEqual(region.bytes(), b'\xa7' * 16 + initial + b'\x7a' * 16)
                        self.assertEqual(region.identity['uid'], os.geteuid())
                        self.assertEqual(region.identity['nlink'], 1)
                        self.assertEqual(stat.S_IMODE(region.identity['mode']), 0o600)
                        descriptor = region.fd
                        region.mapping[16:16 + len(changed)] = changed
                        region.flush()
                        self.assertEqual(region.bytes(), b'\xa7' * 16 + changed + b'\x7a' * 16)
                    self.assertIsNone(region.mapping)
                    self.assertIsNone(region.fd)
                    with self.assertRaises(OSError) as closed:
                        os.fstat(descriptor)
                    self.assertEqual(closed.exception.errno, errno.EBADF)
                    retained = (folder / name).read_bytes()
                    self.assertEqual(retained, b'\xa7' * 16 + changed + b'\x7a' * 16)
                    with self.assertRaises(FileExistsError):
                        region_type(folder, name, initial)
                    self.assertEqual((folder / name).read_bytes(), retained)

            for region_type, name in (
                    (CfgRegion, 'owned-compiler-resource-rejected.bin'),
                    (CompilerRegion, 'owned-cfg-rejected.bin'),
                    (CompilerRegion, '../owned-compiler-resource-rejected.bin')):
                with self.subTest(rejected_storage=name):
                    with self.assertRaisesRegex(ValueError, 'storage name'):
                        region_type(folder, name, initial)
                    self.assertFalse((folder / name).exists())

            linked = folder / 'owned-compiler-resource-link.bin'
            linked.symlink_to(folder / 'owned-cfg-control.bin')
            with self.assertRaises(FileExistsError):
                CompilerRegion(folder, linked.name, initial)
            self.assertEqual((folder / 'owned-cfg-control.bin').read_bytes(),
                             b'\xa7' * 16 + changed + b'\x7a' * 16)
            with CompilerRegion(folder, 'owned-compiler-resource-multiple-links.bin', initial) as region:
                os.link(region.path, folder / 'duplicate-storage.bin')
                with self.assertRaisesRegex(ValueError, 'identity changed'):
                    region.check()
            folder.chmod(0o755)
            try:
                with self.assertRaisesRegex(ValueError, 'private owned build directory'):
                    CompilerRegion(folder, 'owned-compiler-resource-public-directory.bin', initial)
            finally:
                folder.chmod(0o700)


if __name__ == '__main__':
    unittest.main()
