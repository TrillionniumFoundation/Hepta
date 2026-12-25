"""Structural selected residual scope, not actual native qualification."""
import unittest
from hepta.hia_author_residual_expression_native import make_residual_expression_author_builder
from hepta.hia_original_author_ast_relay import materialize
class ResidualExpressionTests(unittest.TestCase):
    def test_subclass_only_expression(self):
        class Base:
            def unrelated(self):return 'unchanged'
        selected=make_residual_expression_author_builder(Base,object())
        self.assertEqual(set(selected.__dict__)-{'__module__','__doc__','__dict__','__weakref__'},{'expr'})
        self.assertEqual(selected().unrelated(),'unchanged')
    def test_original_receiver_optional(self):
        import inspect
        self.assertIsNone(inspect.signature(materialize).parameters['bindings'].default)
