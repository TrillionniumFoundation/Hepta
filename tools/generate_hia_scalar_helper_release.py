"""Native release DAG for the separate pure scalar-helper v2 workspace entry."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools import generate_hia_scalar_workspace_pipeline as carrier
from tools.generate_hia_scalar_helper_workspace import SOURCE as PROJECTOR

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_scalar_helper_workspace.hiastd'
OUTPUTS = ('hia-workspace-scalar-helper-link',)
PARTS = (PROGRAMS + 'borrowed_workspace_internal.hepta', PROGRAMS + 'core_admission.hepta',
         PROJECTOR, PROGRAMS + 'scalar_helper_module_object.hepta', PROGRAMS + 'elf_static_linker.hepta')
COMPILED = tuple(sorted({*PARTS, carrier.PACKER, PROGRAMS + FILTER_POLICY,
                        PROGRAMS + WIDE_FILTER, PROGRAMS + 'selfhost.hepta',
                        PROGRAMS + 'scalar_helper_module_frontend.hepta'}))
SOURCES = COMPILED


class ScalarHelperWorkspaceRecipe(CollectionRecipe):
    def build_helper(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        packer = self.native_filter(self.compiled[carrier.PACKER], wide=True)
        prefix, holes = carrier.template(root=root)
        parts = tuple(self.compiled[name] for name in PARTS)
        wire = self.concat(self.q(carrier.MAGIC, len(parts)), *(self.length(part) for part in parts), self.q(0), *parts)
        actual = self.run(packer, wire, 0)
        expected = self.expected_elf(prefix, holes, tuple((role, i) for i, role in enumerate(carrier.ROLES)), parts)
        self.node(8, (actual, expected))
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('helper release source changed during authoring')
        self.publish(OUTPUTS[0], actual)
        if tuple(self.published) != OUTPUTS or len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('helper release topology exceeds original bounds')
        return self


def build_recipe(root=ROOT):
    return ScalarHelperWorkspaceRecipe().build_helper(Path(root))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    recipe = build_recipe(ROOT)
    raw = recipe.binary()
    if args.check:
        if (ROOT / RECIPE).read_bytes() != raw:
            raise SystemExit('current scalar-helper release DAG differs')
    else:
        (ROOT / RECIPE).write_bytes(raw)
    print(json.dumps({'path': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'publications': recipe.published, 'whole_native_delivery_qualified': False}))
