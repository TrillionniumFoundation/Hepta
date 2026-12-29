"""Author the retained five-role workspace using the current release prelude.

The output is HIASTD01 data. Actual compilation, image comparison, packing,
source recapture and publication remain native owner operations in the DAG.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_native_filter as filter_author
from tools.hia_release_prelude_recipe import PreludeRecipe, decode_prelude
from tools.hia_release_source_plan import read_regular, write_author_output
from tools.generate_hia_scalar_workspace_pipeline import (
    ADAPTER, PACKER, MAGIC, ROLES, SOURCES as PART_SOURCES, template,
)

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = 'examples/hia_bootstrap/'
RECIPE = PROGRAMS + 'release_stage_current_scalar_workspace.hiastd'
OUTPUTS = ('hia-workspace-scalar-link',)
IMPORTS = ('selfhost.image.bin',)
WIDE_FILTER_SOURCE = PROGRAMS + 'native_filter_wide_packer.hepta'
COMPILED = tuple(sorted({
    PROGRAMS + 'native_filter_wide_packer.hepta',
    PROGRAMS + 'source_build_packer.hepta', PROGRAMS + 'selfhost.hepta', PACKER,
    *(PROGRAMS + name for name in PART_SOURCES),
}))
SOURCES = tuple(sorted({*COMPILED, ADAPTER}))


def current_wide_filter_source():
    return render_assembly(filter_author.document(
        wire_bytes=64 << 20, module='native_filter_wide_packer')).encode()


class ScalarWorkspaceRecipe(PreludeRecipe):
    def build_scalar_workspace(self, root):
        root = Path(root)
        if not root.is_absolute() or root.resolve(strict=True) != root:
            raise ValueError('canonical explicit current Core source root required')
        captured = {name: read_regular(root / name, 64 << 20) for name in SOURCES}
        try:
            if captured[WIDE_FILTER_SOURCE][0] != current_wide_filter_source():
                raise ValueError('wide native filter source differs from the complete current author')
            for name in SOURCES:
                self.source(name)
            self.compile_exact(COMPILED)
            native_packer = self.native_filter(self.compiled[PACKER], wide=True)
            prefix, holes = template(root=root)
            self.node(9, (self.source_views[ADAPTER],), sha256(captured[ADAPTER][0]).digest())
            parts = tuple(self.compiled[PROGRAMS + name] for name in PART_SOURCES)
            frame = self.concat(self.q(MAGIC, len(parts)), *(self.length(part) for part in parts),
                                self.q(0), *parts)
            actual = self.run(native_packer, frame, 0)
            expected = self.expected_elf(prefix, holes, ROLES, parts)
            self.node(8, (actual, expected))
            self.recapture_paths(SOURCES)
            self.publish(OUTPUTS[0], actual)
            raw = self.binary()
            decoded = decode_prelude(raw)
            if (tuple(self.published) != OUTPUTS or tuple(decoded['outputs']) != OUTPUTS
                    or tuple(self.imports) != IMPORTS or tuple(decoded['imports']) != IMPORTS
                    or len(self.nodes) > 8192 or self.next_handle > 2049 or len(raw) > 1048576):
                raise ValueError('current scalar workspace output domain or original DAG bounds differ')
            self.source_captures = {
                name: {'bytes': len(value[0]), 'sha256': sha256(value[0]).hexdigest()}
                for name, value in captured.items()
            }
            return self
        finally:
            for name, original in captured.items():
                if read_regular(root / name, 64 << 20) != original:
                    raise ValueError('complete scalar workspace source or identity changed: ' + name)


def build_recipe(root=ROOT):
    return ScalarWorkspaceRecipe().build_scalar_workspace(root)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.core_root != ROOT or not args.output.is_absolute()
            or args.output.parent.resolve(strict=True) != args.output.parent
            or args.output.name != Path(RECIPE).name
            or ROOT == args.output.parent or ROOT in args.output.parents):
        raise ValueError('exact Core and independent current scalar workspace output required')
    recipe = build_recipe(args.core_root)
    raw = recipe.binary()
    write_author_output(args.output, raw, exclusive=True)
    print(json.dumps({
        'schema': 'hepta.hia.current-scalar-workspace-source.v1', 'recipe': RECIPE,
        'output': {'path': str(args.output), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
        'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
        'publications': recipe.published, 'sources': recipe.source_captures,
        'native_product_calls': 0, 'release_qualified': False,
    }, sort_keys=True))


if __name__ == '__main__':
    main()
