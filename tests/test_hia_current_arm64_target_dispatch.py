"""Explicit current counterpart to the complete retained main ARM source group.

Fourteen original test methods are inherited without changing their objects.
One versioned method requires the current native/AArch64 parser SystemExit;
its complete AST has an exact forward and inverse relation to the old method.
The unchanged original fifteen controls run separately in the complete dafd
physical tree. Neither group establishes native ARM execution or delivery.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
from types import CodeType
import unittest
from unittest.mock import patch

from tests import test_hia_arm64_scalar as original

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/test_hia_current_arm64_target_dispatch.py'
ORIGINAL = 'tests/test_hia_arm64_scalar.py'
ORIGINAL_PIN = {'bytes': 25012, 'sha256': '86092f3093a2e8ce93b46c17265833f523382a85b0d0859b01612b34cb689793'}
PROFILE = 'current-main-arm64-source15.v1'
CHANGED_CLASS = 'CoreObjectTargetDispatchSourceTests'
CHANGED_METHOD = 'test_help_distinguishes_backends_and_unknown_target_is_not_reinterpreted'
CLASS_NAMES = {
    'CoreObjectTargetDispatchSourceTests': 'CurrentCoreObjectTargetDispatchSourceTests',
    'MacOSArm64ScalarSourceTests': 'CurrentMacOSArm64ScalarSourceTests',
}
EXECUTED_SOURCE = Path(__file__).read_bytes()
OLD_STATEMENT = '''status = cli.hia_main(["build", "missing.json", "-o", str(destination),
                         "--backend", backend, "--target", mismatched])'''
CURRENT_STATEMENT = '''if backend == "native":
    native_out, native_err = io.StringIO(), io.StringIO()
    with redirect_stdout(native_out), redirect_stderr(native_err), self.assertRaises(SystemExit) as native_exit:
        cli.hia_main(["build", "missing.json", "-o", str(destination),
                      "--backend", backend, "--target", mismatched])
    self.assertEqual(native_exit.exception.code, 2)
    self.assertEqual(native_out.getvalue(), "")
    self.assertIn("requires --backend selfhost or aarch64-direct", native_err.getvalue())
    status = native_exit.exception.code
else:
    status = cli.hia_main(["build", "missing.json", "-o", str(destination),
                          "--backend", backend, "--target", mismatched])'''


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable ARM source bytes required')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _dump(node):
    return ast.dump(node, include_attributes=False)


def _method(raw, owner, name):
    classes = [node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name == owner]
    require(len(classes) == 1, 'one complete ARM control owner required')
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(methods) == 1, 'one complete ARM control method required')
    return methods[0]


def _replace(tree, before, after):
    old, new = ast.parse(before).body, ast.parse(after).body
    require(len(old) == len(new) == 1, 'one complete ARM statement relation required')
    matches = []
    for parent in ast.walk(tree):
        for _, body in ast.iter_fields(parent):
            if type(body) is list:
                for index, node in enumerate(body):
                    if isinstance(node, ast.stmt) and _dump(node) == _dump(old[0]):
                        matches.append((body, index))
    require(len(matches) == 1, 'one complete ARM target statement must match')
    body, index = matches[0]
    body[index] = deepcopy(new[0])


def checked_method_relation(original_raw, current_raw):
    require(pin(original_raw) == ORIGINAL_PIN, 'complete retained ARM controls changed')
    before = _method(original_raw, CHANGED_CLASS, CHANGED_METHOD)
    actual = _method(current_raw, CLASS_NAMES[CHANGED_CLASS], CHANGED_METHOD)
    selected = deepcopy(before)
    _replace(selected, OLD_STATEMENT, CURRENT_STATEMENT)
    require(_dump(selected) == _dump(actual),
            'current ARM method changed outside its explicit parser outcome relation')
    restored = deepcopy(actual)
    _replace(restored, CURRENT_STATEMENT, OLD_STATEMENT)
    require(_dump(restored) == _dump(before), 'complete retained ARM method inverse differs')
    return {'old_method': ORIGINAL[:-3].replace('/', '.') + '.' + CHANGED_CLASS + '.' + CHANGED_METHOD,
            'current_method': __name__ + '.' + CLASS_NAMES[CHANGED_CLASS] + '.' + CHANGED_METHOD,
            'complete_ast_forward_and_inverse_verified': True,
            'original_assertions_rewritten': False,
            'native_execution_qualified': False, 'whole_native_delivery_qualified': False}


def original_ids(raw):
    require(pin(raw) == ORIGINAL_PIN, 'complete original ARM inventory changed')
    result = []
    for node in sorted((node for node in ast.parse(raw).body
                        if isinstance(node, ast.ClassDef)), key=lambda node: node.name):
        require(node.name in CLASS_NAMES, 'undeclared original ARM control class')
        result.extend(ORIGINAL[:-3].replace('/', '.') + '.' + node.name + '.' + method
                      for method in sorted(item.name for item in node.body
                                           if isinstance(item, ast.FunctionDef)
                                           and item.name.startswith('test_')))
    require(len(result) == len(set(result)) == 15, 'complete original fifteen ARM controls required')
    return result


def _class_code(raw, filename, owner):
    module = compile(raw, filename, 'exec', dont_inherit=True)
    rows = [value for value in module.co_consts
            if isinstance(value, CodeType) and value.co_name == owner]
    require(len(rows) == 1, 'one complete loaded ARM class code required')
    return rows[0]


def verify_sources():
    old = (ROOT / ORIGINAL).read_bytes()
    actual = (ROOT / SELF).read_bytes()
    require(actual == EXECUTED_SOURCE and Path(original.__file__).resolve() == ROOT / ORIGINAL,
            'current ARM controls selected another physical source owner')
    proof = checked_method_relation(old, actual)
    identities = original_ids(old)
    inherited = []
    for owner, selected_name in CLASS_NAMES.items():
        original_class = getattr(original, owner)
        current_class = globals()[selected_name]
        code = _class_code(old, str(ROOT / ORIGINAL), owner)
        declared = {value.co_name: value for value in code.co_consts if isinstance(value, CodeType)}
        for name, member in vars(original_class).items():
            function = member.__func__ if isinstance(member, (staticmethod, classmethod)) else member
            if callable(function) and hasattr(function, '__code__'):
                require(name in declared and function.__code__ == declared[name],
                        'loaded original ARM method differs from its complete source')
        for identity in identities:
            module_name, class_name, method = identity.rsplit('.', 2)
            if class_name != owner:
                continue
            function = getattr(current_class, method)
            if (owner, method) == (CHANGED_CLASS, CHANGED_METHOD):
                current_code = _class_code(actual, str(ROOT / SELF), selected_name)
                selected = [value for value in current_code.co_consts
                            if isinstance(value, CodeType) and value.co_name == method]
                require(len(selected) == 1 and function.__code__ == selected[0],
                        'loaded current ARM parser control differs from its complete source')
            else:
                require(function is getattr(original_class, method),
                        'an unchanged ARM control method object was replaced')
                inherited.append(identity)
    require(len(inherited) == len(set(inherited)) == 14,
            'all fourteen unchanged original ARM method objects are required')
    return {**proof, 'unchanged_original_method_ids': inherited, 'profile': PROFILE}


class CurrentMacOSArm64ScalarSourceTests(original.MacOSArm64ScalarSourceTests):
    pass


class CurrentCoreObjectTargetDispatchSourceTests(original.CoreObjectTargetDispatchSourceTests):
    def test_help_distinguishes_backends_and_unknown_target_is_not_reinterpreted(self):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        from hepta import cli
        from hepta.hia_core_api import BUILD_TARGETS, BUILD_TARGET_HELP
        discovery = cli.agent_capabilities()['build']
        self.assertEqual(discovery['target_choices'], list(BUILD_TARGETS))
        self.assertEqual(discovery['native_cli_emission_targets'], ['x86_64-unknown-linux-gnu'])
        self.assertEqual(set(discovery['hosted_arm_object_targets']), {row[1] for row in self.routes()[1:]})
        self.assertTrue(discovery['arm_objects_require_no_native_helpers'])
        scalar_adapter = discovery['hosted_arm64_scalar']
        self.assertTrue(scalar_adapter['mcp_producer_available'])
        self.assertFalse(scalar_adapter['mcp_default_selected'])
        self.assertFalse(scalar_adapter['mcp_evaluate_adopt_supported'])
        out, err = (io.StringIO(), io.StringIO())
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as caught:
            cli.hia_main(['build', '--help'])
        self.assertEqual(caught.exception.code, 0)
        rendered = ' '.join(out.getvalue().split())
        self.assertIn(BUILD_TARGET_HELP, rendered)
        for target in BUILD_TARGETS:
            self.assertIn(target, out.getvalue())
        for backend, *_ in self.routes():
            self.assertIn(backend, out.getvalue())
        destination = self.root / 'unknown.o'
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('invalid target read input')), self.assertRaises(SystemExit) as caught:
            cli.hia_main(['build', 'missing.json', '-o', str(destination), '--target', 'arm64-apple-ios16'])
        self.assertEqual(caught.exception.code, 2)
        self.assertFalse(destination.exists())
        for backend, selected, *_ in self.routes():
            mismatched = 'aarch64-unknown-linux-gnu' if selected == 'x86_64-unknown-linux-gnu' else 'x86_64-unknown-linux-gnu'
            with self.subTest(backend=backend, target=mismatched), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('mismatched selection read input')):
                if backend == 'native':
                    native_out, native_err = (io.StringIO(), io.StringIO())
                    with redirect_stdout(native_out), redirect_stderr(native_err), self.assertRaises(SystemExit) as native_exit:
                        cli.hia_main(['build', 'missing.json', '-o', str(destination), '--backend', backend, '--target', mismatched])
                    self.assertEqual(native_exit.exception.code, 2)
                    self.assertEqual(native_out.getvalue(), '')
                    self.assertIn('requires --backend selfhost or aarch64-direct', native_err.getvalue())
                    status = native_exit.exception.code
                else:
                    status = cli.hia_main(['build', 'missing.json', '-o', str(destination), '--backend', backend, '--target', mismatched])
            self.assertEqual(status, 2)
            self.assertFalse(destination.exists())


def setUpModule():
    verify_sources()


def tearDownModule():
    verify_sources()


def load_tests(loader, tests, pattern):
    require(pattern is None, 'explicit complete ARM profile does not accept a pattern')
    verify_sources()
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(globals()[name])
                               for name in sorted(CLASS_NAMES.values()))
    require(suite.countTestCases() == 15, 'current ARM profile requires all fifteen controls')
    return suite


if __name__ == '__main__':
    unittest.main()
