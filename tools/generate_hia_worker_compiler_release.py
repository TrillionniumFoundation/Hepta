"""Author native selected-compiler capture/process products for the release.

The independent HIASTD01 recipe compiles every stage twice and compares the
complete packed ELF with its captured adapter and actual component bytes.
Publishing these private products does not activate installed Worker selection
or qualify shared delivery and evaluation.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools import generate_hia_worker_compiler_capture as capture
from tools import generate_hia_worker_compiler_product as product
from tools import generate_hia_worker_compiler_product_bind as admission
from tools import generate_hia_worker_compiler_selection as selection
from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe, template
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + "release_stage_worker_compiler.hiastd"
ADAPTER = "tools/hia_worker_config_bind_syscalls.S"
SHA = PROGRAMS + "sha256_stream.hepta"
CALLS = (("policy_hole", 0), ("stage_hole", 1), ("sha_hole", 2))
SPECS = (
    ("hia-worker-compiler-capture", capture.PACKER_SOURCE, capture.PACKER_MAGIC,
     (capture.SOURCE, selection.SOURCE, SHA)),
    ("hia-worker-compiler-product", product.PACKER_SOURCE, product.PACKER_MAGIC,
     (product.SOURCE, admission.SOURCE, SHA)),
)
OUTPUTS = tuple(item[0] for item in SPECS)
COMPILED = tuple(sorted({PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
                        PROGRAMS + "selfhost.hepta", *(item[1] for item in SPECS),
                        *(name for item in SPECS for name in item[3])}))
SOURCES = (*COMPILED, ADAPTER)


class WorkerCompilerRecipe(CollectionRecipe):
    def build_worker_compiler(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        prefix, holes, adapter_pin = template(root, ADAPTER, CALLS)
        self.node(9, (self.source_views[ADAPTER],), adapter_pin)
        products = {}
        for name, packer, magic, components in SPECS:
            native_packer = self.native_filter(self.compiled[packer], wide=True)
            parts = tuple(self.compiled[path] for path in components)
            frame = self.concat(self.literal(magic), *(self.length(part) for part in parts), *parts)
            actual = self.run(native_packer, frame, 0)
            expected = self.expected_elf(prefix, holes, CALLS, parts)
            self.node(8, (actual, expected))
            products[name] = actual
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError("selected Worker compiler source changed during authoring")
        for name in OUTPUTS:
            self.publish(name, products[name])
        if tuple(self.published) != OUTPUTS:
            raise ValueError("selected Worker compiler publication order differs")
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError("selected Worker compiler recipe exceeds original DAG bounds")
        return self


def build_recipe(root=ROOT):
    return WorkerCompilerRecipe().build_worker_compiler(Path(root))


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
            raise SystemExit("selected Worker compiler release DAG differs")
    else:
        target.write_bytes(raw); target.chmod(0o644)
    print(json.dumps({"recipe": RECIPE, "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
        "nodes": len(recipe.nodes), "handles": recipe.next_handle - 1,
        "publications": recipe.published, "sources": SOURCES,
        "installed_selection_binding_qualified": False, "whole_native_worker_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
