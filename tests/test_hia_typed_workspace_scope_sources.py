"""Source controls for canonical producer state and the fixed graph class alias.

No native image is mapped and no graph, object, linker or generated ELF is run.
The existing producer scopes are exercised only with their original None path.
"""
from __future__ import annotations

from contextvars import Context
import unittest

from hepta import hia_compiler_producer as compiler
from hepta import hia_hosted_scalar_producer as hosted
from hepta import hia_producer_scope_state as state
from hepta import hia_core_module_graph_image as image
from hepta import hia_core_module_graph_native as graph
from hepta import hia_scalar_module_object_native as module_images


class TypedWorkspaceScopeSourceTests(unittest.TestCase):
    def test_original_producers_alias_the_canonical_contextvars(self):
        rows = (
            (compiler, state.COMPILER_PRODUCER, "hia_operator_compiler_producer",
             compiler.selected_compiler_producer),
            (hosted, state.HOSTED_SCALAR_PRODUCER,
             "hia_operator_hosted_scalar_object_producer",
             hosted.selected_hosted_scalar_producer),
        )
        self.assertIsNot(state.COMPILER_PRODUCER, state.HOSTED_SCALAR_PRODUCER)
        for producer, variable, name, selected in rows:
            with self.subTest(name=name):
                self.assertIs(producer._ACTIVE, variable)
                self.assertEqual(variable.name, name)
                self.assertIsNone(Context().run(variable.get))
                self.assertIsNone(Context().run(selected))
                marker = object()
                def observe():
                    token = variable.set(marker)
                    try:
                        self.assertIs(selected(), marker)
                        isolated = Context()
                        self.assertIsNone(isolated.run(selected))
                        self.assertIs(selected(), marker)
                    finally:
                        variable.reset(token)
                    self.assertIsNone(selected())
                Context().run(observe)

    def test_original_none_scopes_restore_nested_tokens_after_an_exception(self):
        rows = (
            (state.COMPILER_PRODUCER, compiler.compiler_producer_scope,
             compiler.selected_compiler_producer),
            (state.HOSTED_SCALAR_PRODUCER, hosted.hosted_scalar_producer_scope,
             hosted.selected_hosted_scalar_producer),
        )
        class DeliberateScopeExit(Exception):
            pass
        for variable, scope, selected in rows:
            with self.subTest(name=variable.name):
                def observe():
                    self.assertIsNone(selected())
                    with scope() as outer:
                        self.assertIsNone(outer)
                        with self.assertRaises(DeliberateScopeExit):
                            with scope() as inner:
                                self.assertIsNone(inner)
                                marker = object()
                                variable.set(marker)
                                self.assertIs(selected(), marker)
                                raise DeliberateScopeExit()
                        self.assertIsNone(selected())
                    self.assertIsNone(selected())
                    token = variable.set(object())
                    try:
                        with self.assertRaises(ValueError):
                            with scope():
                                self.fail("an already selected producer entered a nested scope")
                    finally:
                        variable.reset(token)
                    self.assertIsNone(selected())
                Context().run(observe)

    def test_public_graph_and_selection_use_the_same_fixed_image_class(self):
        self.assertIs(graph.NativeCoreModuleGraph, image.NativeCoreModuleGraph)
        self.assertIs(module_images.NativeCoreModuleGraph, image.NativeCoreModuleGraph)
        self.assertIs(graph.CoreModuleRejected, image.CoreModuleRejected)
        self.assertIs(graph.ERRORS, image.ERRORS)
        self.assertIs(graph.SOURCE, image.SOURCE)
        self.assertEqual(module_images.GRAPH_SOURCE, graph.SOURCE)
        self.assertEqual(module_images.GRAPH_SCHEMA, graph.SCHEMA)


if __name__ == "__main__":
    unittest.main()
