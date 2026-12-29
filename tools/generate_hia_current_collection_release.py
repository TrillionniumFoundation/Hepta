"""Author the four current release-collection products as an explicit HIA DAG.

The DAG captures each source, compiles every HIA input twice, assembles each
complete executable through HIA packers, compares its complete expected ELF,
and recaptures all inputs before publishing. Authoring does not run the DAG.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools.hia_release_prelude_recipe import PreludeRecipe, decode_prelude, template
from tools.hia_release_source_plan import read_regular, write_author_output

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = 'examples/hia_bootstrap/'
RECIPE = PROGRAMS + 'release_stage_current_collection.hiastd'
SPECS = (
    ('hia-release-set', 'release_collection_install_packer.hepta', b'HIAINS01',
     ('release_collection_install_policy.hepta', 'cold_sha256_stream.hepta'),
     'tools/hia_release_collection_install_syscalls.S',
     (('policy_initial_hole', 0), ('policy_hole', 0), ('sha_hole', 1))),
    ('hia-directory-release-set', 'release_collection_directory_packer.hepta', b'HIAINS01',
     ('release_collection_directory_policy.hepta', 'cold_sha256_stream.hepta'),
     'tools/hia_release_collection_directory_syscalls.S',
     (('policy_initial_hole', 0), ('policy_hole', 0), ('sha_hole', 1))),
    ('hia-release-set-finalize', 'release_finalize_packer.hepta', b'HIAFINK1',
     ('release_collection_finalize.hepta', 'cold_sha256_stream.hepta'),
     'tools/hia_release_finalize_syscalls.S', (('policy_hole', 0), ('sha_hole', 1))),
    ('hia-subprocess-set', 'subprocess_packer.hepta', b'HIASUPK1',
     ('subprocess_collection.hepta',), 'tools/hia_subprocess_syscalls.S',
     (('subprocess_policy_call_hole', 0),)),
)
OUTPUTS = tuple(row[0] for row in SPECS)
IMPORTS = ('selfhost.image.bin',)
COMPILED = tuple(sorted({
    PROGRAMS + 'source_build_packer.hepta', PROGRAMS + 'native_filter_packer.hepta',
    PROGRAMS + 'selfhost.hepta', *(PROGRAMS + row[1] for row in SPECS),
    *(PROGRAMS + source for row in SPECS for source in row[3]),
}))
SOURCES = tuple(sorted(set(COMPILED) | {row[4] for row in SPECS}))


class CollectionRecipe(PreludeRecipe):
    def expected_collection_elf(self, prefix, offsets, calls, parts):
        """Retain explicit call-to-image indexes, including repeated targets."""
        if (type(prefix) is not bytes or len(prefix) < 176
                or prefix[:7] != b'\x7fELF\x02\x01\x01'
                or prefix[96:112] != bytes(16)):
            raise ValueError('complete collection ELF header or extents differ')
        names = tuple(name for name, _ in calls)
        if len(names) != len(set(names)) or set(names) != set(offsets):
            raise ValueError('complete collection call-hole domain differs')
        extent = self.length(self.concat(self.literal(prefix), *parts))
        replacements = {96: (8, extent), 104: (8, extent)}
        for name, target in calls:
            at = offsets[name]
            if (type(at) is not int or not 176 < at <= len(prefix) - 4
                    or prefix[at - 1] != 0xe8 or type(target) is not int
                    or not 0 <= target < len(parts) or at in replacements):
                raise ValueError('exact collection call-to-image relation required')
            distance = self.length(self.concat(self.literal(prefix[at + 4:]), *parts[:target]))
            replacements[at] = (4, self.slice(distance, 0, 4))
        cursor, pieces = 0, []
        for at, (size, value) in sorted(replacements.items()):
            if at < cursor or size <= 0 or at + size > len(prefix):
                raise ValueError('collection ELF replacement overlaps or escapes its prefix')
            if at > cursor:
                pieces.append(self.literal(prefix[cursor:at]))
            self.node(8, (self.length(value), self.q(size)))
            pieces.append(value)
            cursor = at + size
        pieces.append(self.literal(prefix[cursor:]))
        return self.concat(self.concat(*pieces), *parts)


def build_recipe(root=ROOT):
    root = Path(root)
    if not root.is_absolute() or root.resolve(strict=True) != root:
        raise ValueError('canonical explicit source Core required')
    captured = {name: read_regular(root / name, 64 << 20) for name in SOURCES}
    recipe = CollectionRecipe()
    try:
        for name in SOURCES:
            recipe.source(name)
        recipe.compile_exact(COMPILED)
        products = {}
        for name, packer, magic, sources, adapter, calls in SPECS:
            prefix, offsets, adapter_sha = template(root, adapter, (name for name, _ in calls))
            if sha256(captured[adapter][0]).hexdigest() != adapter_sha:
                raise ValueError('complete captured collection adapter differs')
            recipe.node(9, (recipe.source_views[adapter],), bytes.fromhex(adapter_sha))
            native_packer = recipe.native_filter(recipe.compiled[PROGRAMS + packer], wide=False)
            parts = tuple(recipe.compiled[PROGRAMS + path] for path in sources)
            wire = recipe.concat(recipe.literal(magic), *(recipe.length(part) for part in parts), *parts)
            actual = recipe.run(native_packer, wire, 0)
            expected = recipe.expected_collection_elf(prefix, offsets, calls, parts)
            recipe.node(8, (actual, expected))
            products[name] = actual
        recipe.recapture_paths(SOURCES)
        for name in OUTPUTS:
            recipe.publish(name, products[name])
        raw = recipe.binary()
        decoded = decode_prelude(raw)
        if (tuple(recipe.published) != OUTPUTS or tuple(decoded['outputs']) != OUTPUTS
                or tuple(recipe.imports) != IMPORTS or tuple(decoded['imports']) != IMPORTS
                or len(recipe.nodes) > 8192 or recipe.next_handle > 2049
                or len(raw) > 1048576):
            raise ValueError('collection output domain or original stage bounds differ')
        recipe.source_captures = {name: {'bytes': len(value[0]), 'sha256': sha256(value[0]).hexdigest()}
                                  for name, value in captured.items()}
        return recipe
    finally:
        for name, original in captured.items():
            if read_regular(root / name, 64 << 20) != original:
                raise ValueError('complete collection source or identity changed: ' + name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.core_root != ROOT or not args.output.is_absolute()
            or args.output.parent.resolve(strict=True) != args.output.parent
            or args.output.name != Path(RECIPE).name
            or ROOT == args.output.parent or ROOT in args.output.parents):
        raise ValueError('exact source Core and independent current collection output required')
    recipe = build_recipe(args.core_root)
    raw = recipe.binary()
    write_author_output(args.output, raw, exclusive=True)
    print(json.dumps({'schema': 'hepta.hia.current-collection-source.v1', 'recipe': RECIPE,
                      'output': {'path': str(args.output), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'publications': recipe.published, 'sources': recipe.source_captures,
                      'native_product_calls': 0, 'release_qualified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
