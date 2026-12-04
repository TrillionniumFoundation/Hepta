"""Regression controls for the private nominal builder's public mode subset."""
import ast
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_core_inspect_json import document, source_program as public_source
from tools.generate_hia_nominal_build_hash import source_program as private_source


def shape(node):
    return ast.dump(node, include_attributes=False)


class NominalBuildPresentationSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public = {node.name: node for node in ast.parse(public_source(nominal=True)).body}
        cls.private_text = private_source()
        cls.private = {node.name: node for node in ast.parse(cls.private_text).body}

    def test_all_public_build_mode_branches_are_identical(self):
        original = self.public["inspect_core"]
        projected = self.private["present_nominal_build"]
        self.assertEqual(shape(projected.args), shape(original.args))
        self.assertEqual(shape(projected.returns), shape(original.returns))
        # These are the complete public guard, mode read, two driver modes,
        # edit syntax branch and canonical-input hash branch.
        self.assertEqual([shape(node) for node in projected.body[:5]],
                         [shape(node) for node in original.body[:5]])
        self.assertEqual(len(projected.body), 6)
        self.assertEqual(shape(projected.body[-1]),
                         shape(ast.Return(value=ast.Constant(value=4294967293))))

    def test_every_reachable_helper_preserves_the_full_public_body(self):
        helpers = set(self.private) - {"present_nominal_build"}
        self.assertTrue({"driver_report", "edit_query_syntax", "hash_canonical_input",
                         "preflight", "decoded"} <= helpers)
        for name in sorted(helpers):
            with self.subTest(helper=name):
                self.assertEqual(shape(self.private[name]), shape(self.public[name]))

    def test_checked_native_source_matches_the_complete_projection(self):
        root = Path(__file__).resolve().parents[1]
        expected = render_assembly(document(self.private_text, "core_nominal_report_json")).encode()
        self.assertEqual((root / "examples/hia_bootstrap/core_nominal_build_hash.hepta").read_bytes(),
                         expected)
        self.assertLessEqual(len(expected), 1 << 20)

    def test_all_nominal_roles_select_the_checked_presentation_source(self):
        from tools import build_hia_core_edit as core
        self.assertEqual(core.NOMINAL_BUILD_SOURCES["public-presentation"],
                         "examples/hia_bootstrap/core_nominal_build_hash.hepta")
        self.assertEqual(set(core.NOMINAL_CLI_IMAGES), {
            "build_object", "query", "publish_query", "patch_core_json", "publish_patch",
            "impact", "batch_query", "publish_batch_query", "apply", "publish_edit",
            "batch_apply", "publish_batch",
        })


if __name__ == "__main__":
    unittest.main()
