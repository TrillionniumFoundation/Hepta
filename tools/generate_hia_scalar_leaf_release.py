"""Author actual HIA scalar-leaf construction for the native release.

This HIASTD01 declaration captures all input owners, compiles their complete
native images twice, checks both passes, and uses the HIA carrier packer to
publish the three-stage stdin/stdout product. Independent native DAG operations
check every product byte before publication. A successful build yields complete
subjects only; it grants no leaf proof or Agent lifecycle authority.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools.generate_hia_scalar_leaf_pipeline import (
    PACKER, MAGIC, ROLES, PART_SOURCES, template,
)

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + "release_stage_scalar_leaf.hiastd"
OUTPUTS = ("hia-scalar-leaf-build",)
COMPILED = tuple(sorted({PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
                         PROGRAMS + "selfhost.hepta", PACKER, *PART_SOURCES}))
SOURCES = COMPILED


class ScalarLeafRecipe(CollectionRecipe):
    def build_scalar_leaf(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        native_packer = self.native_filter(self.compiled[PACKER], wide=True)
        prefix, holes = template(root=root)
        parts = tuple(self.compiled[name] for name in PART_SOURCES)
        frame = self.concat(self.q(MAGIC, len(parts)),
                            *(self.length(part) for part in parts),
                            self.q(0, 0, 0), *parts)
        actual = self.run(native_packer, frame, 0)
        expected = self.expected_elf(
            prefix, holes, tuple((role, i) for i, role in enumerate(ROLES)), parts)
        self.node(8, (actual, expected))
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError("scalar leaf source changed during authoring")
        self.publish(OUTPUTS[0], actual)
        if tuple(self.published) != OUTPUTS:
            raise ValueError("scalar leaf publication order differs")
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError("scalar leaf recipe exceeds the original DAG bounds")
        return self


def build_recipe(root=ROOT):
    return ScalarLeafRecipe().build_scalar_leaf(Path(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    recipe = build_recipe(root)
    raw = recipe.binary()
    target = root / RECIPE
    if args.check:
        if target.read_bytes() != raw:
            raise SystemExit("scalar leaf release DAG differs")
    else:
        target.write_bytes(raw)
        target.chmod(0o644)
    print(json.dumps({"recipe": RECIPE, "bytes": len(raw),
        "sha256": sha256(raw).hexdigest(), "nodes": len(recipe.nodes),
        "handles": recipe.next_handle - 1, "publications": recipe.published,
        "sources": SOURCES, "native_execution_qualified": False,
        "native_leaf_byte_proof_qualified": False,
        "agent_leaf_lifecycle_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
