"""The original eight normalization controls with real native presentation.

The main-branch tests retain their original assertions. This selected-path
variant compiles the current HIA parser/renderer and forbids both host syntax
implementations for every actual normalization call.
"""
from contextlib import ExitStack
from unittest.mock import patch

from hepta import hia_agent_assembly as assembly
from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
from hepta.hia_assembly_renderer_native import NativeAssemblyRenderer
from tests import test_hia_assembly_renderer_native as renderer_tests
from tests import test_hia_source_map as source_map_tests


class NativeNormalizationProvenanceTests(source_map_tests.NormalizationProvenanceTests):
    @classmethod
    def setUpClass(cls):
        renderer_tests.AssemblyRendererNativeTests.setUpClass.__func__(cls)

    selected = renderer_tests.AssemblyRendererNativeTests.selected

    def setUp(self):
        super().setUp()
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(self.selected())
        self.host_parser = stack.enter_context(patch.object(assembly, '_parse_assembly_document',
            side_effect=AssertionError('host parser entered native normalization')))
        self.host_renderer = stack.enter_context(patch.object(assembly, '_render_assembly_document',
            side_effect=AssertionError('host renderer entered native normalization')))
        self.native_calls = {'positions': 0, 'renderer': 0}
        original_positions = NativeAssemblyCoreFrontend.render_with_positions
        original_renderer = NativeAssemblyRenderer.render

        def positions(owner, source):
            self.native_calls['positions'] += 1
            return original_positions(owner, source)

        def render(owner, core):
            self.native_calls['renderer'] += 1
            return original_renderer(owner, core)

        stack.enter_context(patch.object(NativeAssemblyCoreFrontend, 'render_with_positions', positions))
        stack.enter_context(patch.object(NativeAssemblyRenderer, 'render', render))

    def tearDown(self):
        self.assertEqual(self.host_parser.call_count, 0)
        self.assertEqual(self.host_renderer.call_count, 0)
        self.assertGreater(self.native_calls['positions'], 0)
        self.assertGreater(self.native_calls['renderer'], 0)
        super().tearDown()
