"""Original Python global-lookup observations at the native emitter boundary."""
import builtins
from types import SimpleNamespace
import unittest

from hepta.hia_core_emitter_native import NativeCoreEmitter


class CoreEmitterGlobalLookupTests(unittest.TestCase):
    def missing(self, namespace=None):
        name = '_hia_core_emitter_missing_global_control'
        self.assertNotIn(name, vars(builtins))
        owner = SimpleNamespace(namespace={} if namespace is None else namespace)
        try:
            NativeCoreEmitter.global_value(owner, name)
        except NameError as error:
            return name, error
        self.fail('an absent global did not raise NameError')

    def test_absent_global_keeps_the_original_name_and_exception_fields(self):
        name, error = self.missing()
        self.assertEqual(error.name, name)
        self.assertEqual(error.args, ("name '" + name + "' is not defined",))
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        self.assertIs(error.__suppress_context__, False)

    def test_outer_handled_exception_remains_the_actual_context(self):
        outer = ValueError('outer caller exception')
        try:
            raise outer
        except ValueError:
            name, error = self.missing()
        self.assertEqual(error.name, name)
        self.assertIs(error.__context__, outer)
        self.assertIsNone(error.__cause__)
        self.assertIs(error.__suppress_context__, False)

    def test_namespace_shadowing_and_builtin_identity_are_preserved(self):
        marker = object()
        self.assertIs(NativeCoreEmitter.global_value(SimpleNamespace(namespace={'len': marker}), 'len'), marker)
        self.assertIs(NativeCoreEmitter.global_value(SimpleNamespace(namespace={}), 'len'), builtins.len)
        self.assertIs(NativeCoreEmitter.global_value(SimpleNamespace(namespace={'_hia_owned': marker}), '_hia_owned'), marker)


if __name__ == '__main__':
    unittest.main()
