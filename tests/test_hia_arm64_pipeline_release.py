"""Complete source closure of the native ARM64 scalar-object release DAG."""
from pathlib import Path
import unittest

from tools import generate_hia_arm64_pipeline as pipeline
from tools import generate_hia_arm64_pipeline_release as release
from tools.hia_native_release_dependencies import read_recipe

ROOT = Path(__file__).resolve().parents[1]


class Arm64PipelineReleaseSourceTests(unittest.TestCase):
    def test_actual_recipe_closes_native_owners_before_single_publication(self):
        recipe = release.build_recipe(ROOT)
        raw = (ROOT / release.RECIPE).read_bytes()
        self.assertEqual(recipe.binary(), raw)
        parsed = read_recipe(raw)
        self.assertEqual(parsed['publications'], ['hia-arm64-scalar-object'])
        self.assertEqual(set(parsed['sources']), set(release.SOURCES))
        self.assertTrue(set((*pipeline.PART_SOURCES, pipeline.PACKER)) <= set(release.SOURCES))
        self.assertTrue(all(name.startswith('examples/hia_bootstrap/') and name.endswith('.hepta')
                            for name in release.SOURCES))
        self.assertEqual(recipe.nodes[-1][0], 7)
        self.assertEqual(sum(node[0] == 7 for node in recipe.nodes), 1)
        self.assertLessEqual(len(recipe.nodes), 8192)
        self.assertLessEqual(recipe.next_handle - 1, 2048)
        self.assertLessEqual(len(raw), 1048576)


if __name__ == '__main__':
    unittest.main()
