"""Author the six ordinary installed launcher products from current Core input.

The single HIASTD01 stage compiles each HIA source twice, compares every image,
checks the complete packed ELF, recaptures all source inputs and only then
publishes the six launchers. The author itself executes no native product.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_current_worker_launcher_layout as layout
from tools.hia_release_prelude_recipe import PreludeRecipe, decode_prelude
from tools.hia_release_source_plan import read_regular, write_author_output

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = 'tools/generate_hia_current_worker_launchers.py'
LAYOUT = 'tools/hia_current_worker_launcher_layout.py'
RECIPE = 'examples/hia_bootstrap/release_stage_current_worker_launchers.hiastd'
OUTPUTS = tuple('hia-agent-' + kind + '-launcher' for kind in layout.KINDS)
IMPORTS = ('selfhost.image.bin',)
COMPILED = tuple(sorted({
    *(name for name in layout.source_names() if name.endswith('.hepta')),
    layout.PROGRAMS + 'native_filter_packer.hepta',
    layout.PROGRAMS + 'source_build_packer.hepta', layout.PROGRAMS + 'selfhost.hepta',
}))
SOURCES = tuple(sorted({*COMPILED, *layout.source_names(), layout.MODEL,
                        layout.ROLE_SOURCE, AUTHOR, LAYOUT}))


class CurrentWorkerLauncherRecipe(PreludeRecipe):
    def build_launchers(self, root):
        root = Path(root)
        if not root.is_absolute() or root.resolve(strict=True) != root:
            raise ValueError('canonical explicit current Core root required')
        held = {name: read_regular(root / name, 64 << 20) for name in SOURCES}
        captured = {name: value[0] for name, value in held.items()}
        try:
            # Imported declarations and the selected fixture/source root must
            # denote the same complete module; source-view closes all Core input.
            if captured[layout.ROLE_SOURCE] != read_regular(Path(layout.roles.__file__), 64 << 20)[0]:
                raise ValueError('current role declaration source differs from the selected root')
            model = layout.admit_model(captured)
            templates = layout.templates(captured, model)
            for name in SOURCES:
                self.source(name)
                self.node(9, (self.source_views[name],), sha256(captured[name]).digest())
            self.compile_exact(COMPILED)
            packed = {}
            packers = {}
            for kind in layout.KINDS:
                spec = model['kinds'][kind]
                packer_path = spec['packer']
                if packer_path not in packers:
                    packers[packer_path] = self.native_filter(self.compiled[packer_path])
                authority = self.compiled[spec['authority']]
                prefix, holes = templates[kind]
                if spec['policy'] is None:
                    frame = self.concat(self.literal(model['read_platforms'][kind]['magic'].encode()), authority)
                    size = self.length(self.concat(self.literal(prefix), authority))
                    expected = self.concat(self.literal(prefix[:96]), size, size,
                                           self.literal(prefix[112:]), authority)
                else:
                    policy = self.compiled[spec['policy']]
                    frame = self.concat(self.q(layout.FLOW_MAGIC), self.length(policy),
                                        self.length(authority), policy, authority)
                    expected = self.expected_elf(prefix, holes, ('policy', 'authority'), (policy, authority))
                actual = self.run(packers[packer_path], frame, 0)
                self.node(8, (actual, expected))
                packed[spec['output']] = actual
            self.recapture_paths(SOURCES)
            for name in OUTPUTS:
                self.publish(name, packed[name])
            raw = self.binary();decoded = decode_prelude(raw)
            if (tuple(self.published) != OUTPUTS or decoded['outputs'] != OUTPUTS
                    or tuple(self.imports) != IMPORTS or decoded['imports'] != IMPORTS):
                raise ValueError('exact six launcher publication or seed domain differs')
            self.source_captures = {name: {'bytes': len(value), 'sha256': sha256(value).hexdigest()}
                                    for name, value in captured.items()}
            self.layouts = {kind: {'prefix_bytes': len(prefix), 'prefix_sha256': sha256(prefix).hexdigest(),
                                   'holes': holes, 'roles': model['kinds'][kind]['role_count']}
                            for kind, (prefix, holes) in templates.items()}
            return self
        finally:
            for name, original in held.items():
                if read_regular(root / name, 64 << 20) != original:
                    raise ValueError('launcher complete source or physical identity changed: ' + name)


def build_recipe(root=ROOT):
    return CurrentWorkerLauncherRecipe().build_launchers(root)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if (args.core_root != ROOT or not args.output.is_absolute()
            or args.output.parent.resolve(strict=True) != args.output.parent
            or args.output.name != Path(RECIPE).name
            or ROOT == args.output.parent or ROOT in args.output.parents):
        raise ValueError('exact Core and independent six-launcher output required')
    recipe = build_recipe(args.core_root);raw = recipe.binary()
    write_author_output(args.output, raw, exclusive=True)
    print(json.dumps({
        'schema': 'hepta.hia.current-worker-launchers-source.v1', 'recipe': RECIPE,
        'output': {'path': str(args.output), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()},
        'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
        'publications': recipe.published, 'imports': recipe.imports,
        'sources': recipe.source_captures, 'layouts': recipe.layouts,
        'native_product_calls': 0, 'release_qualified': False,
    }, sort_keys=True))


if __name__ == '__main__':
    main()
