"""Register actual native typed-module workspace construction in the release.

The retained HIASTD01 DAG captures every source, compiles each HIA role twice,
compares complete images, packs the native product through HIA, independently
checks every ELF byte and recaptures inputs before publication. Python authors
the immutable development declaration; the ordinary release executes only HIA.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools.generate_hia_scalar_workspace_pipeline import (
    ADAPTER, PACKER, MAGIC, ROLES, SOURCES as PART_SOURCES, template,
)

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_scalar_workspace.hiastd'
OUTPUTS = ('hia-workspace-scalar-link',)
COMPILED = tuple(sorted({PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
                         PROGRAMS + 'selfhost.hepta', PACKER,
                         *(PROGRAMS + name for name in PART_SOURCES)}))
SOURCES = tuple(sorted({*COMPILED, ADAPTER}))


class ScalarWorkspaceRecipe(CollectionRecipe):
    def build_scalar_workspace(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        native_packer = self.native_filter(self.compiled[PACKER], wide=True)
        prefix, holes = template(root=root)
        self.node(9, (self.source_views[ADAPTER],), sha256(captured[ADAPTER]).digest())
        parts = tuple(self.compiled[PROGRAMS + name] for name in PART_SOURCES)
        frame = self.concat(self.q(MAGIC, len(parts)), *(self.length(part) for part in parts),
                            self.q(0), *parts)
        actual = self.run(native_packer, frame, 0)
        expected = self.expected_elf(prefix, holes,
                                     tuple((role, index) for index, role in enumerate(ROLES)), parts)
        self.node(8, (actual, expected))
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('scalar workspace source changed during authoring')
        self.publish(OUTPUTS[0], actual)
        if tuple(self.published) != OUTPUTS:
            raise ValueError('scalar workspace publication order differs')
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('scalar workspace recipe exceeds the original DAG bounds')
        return self


def build_recipe(root=ROOT):
    return ScalarWorkspaceRecipe().build_scalar_workspace(Path(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    recipe = build_recipe(root)
    raw = recipe.binary()
    target = root / RECIPE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit('scalar workspace release DAG differs')
    else:
        target.write_bytes(raw)
    print(json.dumps({'recipe': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'publications': recipe.published, 'sources': SOURCES,
                      'native_execution_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
