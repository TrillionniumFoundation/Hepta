"""Native release construction of the separate complete workspace-v7 entry.

Reuse the complete current fixed six-call transport and its owned nominal
profile-4 child. The new enum HIA images own v7 identities and JSON. No v6
source, adapter or profile is rewritten or awarded qualification by this DAG.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools.generate_hia_typed_native_coordinator_release import TypedCoordinatorRecipe
from tools.generate_hia_typed_native_coordinator import ADAPTER, SOURCE as PACKER, author_adapter, elf_header
from hepta.hia_nominal_selection import SOURCE_FILES as NOMINAL_SOURCES

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_enum_workspace.hiastd'
OUTPUTS = ('hia-workspace-enum-link',)
ROLES = (
    ('facts', PROGRAMS + 'core_enum_workspace_json.hepta'),
    ('types', PROGRAMS + 'core_enum_workspace.hepta'),
    ('functions', PROGRAMS + 'core_module_graph.hepta'),
    ('materializer', PROGRAMS + 'core_enum_workspace_materializer.hepta'),
    ('exports', PROGRAMS + 'core_chain_workspace_projector.hepta'),
    ('primitive', PROGRAMS + 'core_admission.hepta'),
)
# HIATCP06 is the unchanged mechanical six-image/one-ELF container wire. It
# does not select a workspace language version; the three enum images do.
CONTAINER_MAGIC = b'HIATCP06'
COMPILED = tuple(sorted({*(path for _, path in ROLES), PACKER,
    PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER, PROGRAMS + 'selfhost.hepta'}))
SOURCES = tuple(sorted({*COMPILED, *NOMINAL_SOURCES, ADAPTER}))


class EnumWorkspaceRecipe(TypedCoordinatorRecipe):
    def build_enum(self, root, authoring_directory):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        if any(not value for value in captured.values()):
            raise ValueError('complete enum source is empty')
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        packer = self.native_filter(self.compiled[PACKER], wide=True)
        parts = tuple(self.compiled[path] for _, path in ROLES)
        nominal = self.import_product('hia-nominal-constructor')
        frame = self.concat(self.literal(struct.pack('<8s3Q', CONTAINER_MAGIC, 6, 7, 4)),
            *(self.length(part) for part in parts), self.length(nominal),
            self.literal(bytes(40)), *parts, nominal)
        actual = self.run(packer, frame, 0)
        adapter, holes, observations = author_adapter(authoring_directory, captured[ADAPTER])
        self.node(9, (self.source_views[ADAPTER],), sha256(captured[ADAPTER]).digest())
        expected = self.expected_coordinator(elf_header() + adapter, holes, parts, nominal)
        self.node(8, (actual, expected))
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('enum release input changed during authoring')
        self.publish(OUTPUTS[0], actual)
        if tuple(self.published) != OUTPUTS or len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('enum release topology exceeds original native bounds')
        self.authoring_observations = observations
        return self


def build_recipe(root=ROOT, *, authoring_directory):
    return EnumWorkspaceRecipe().build_enum(Path(root), Path(authoring_directory))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='hia-enum-release-author-') as temporary:
        recipe = build_recipe(ROOT, authoring_directory=Path(temporary) / 'adapter')
        raw = recipe.binary()
        if args.check:
            if (ROOT / RECIPE).read_bytes() != raw:
                raise SystemExit('complete enum release DAG differs')
        else:
            (ROOT / RECIPE).write_bytes(raw)
        print(json.dumps({'path': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
            'publications': recipe.published, 'whole_native_delivery_qualified': False}))
