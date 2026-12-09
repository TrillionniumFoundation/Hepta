"""Author the native release construction of the finite workspace-v6 entry.

The retained HIASTD01 recipe captures the current sources, compiles every HIA
input twice through the current cold compiler, and imports the complete nominal
constructor from this same release invocation. A native HIA packer emits the
executable. Independent native DAG operations construct and compare every
expected ELF byte before publication. Python only authors this recipe.

This construction recipe does not activate a Worker, manufacture a cold receipt,
or change the existing single-image helper registry. Its complete production
capsule and installation route are separate, required integration work.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile

from hepta.hia_typed_native_coordinator import ADAPTER, PACKER, ROLE_SOURCES, ROLES
from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools.generate_hia_typed_native_coordinator import author_adapter, elf_header

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_typed_coordinator_v6.hiastd'
PRODUCT = 'hia-typed-workspace-v6'
MAGIC = b'HIATCP06'
COMPILED = tuple(sorted({
    *ROLE_SOURCES.values(), PACKER,
    PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
    PROGRAMS + 'selfhost.hepta',
}))
SOURCES = tuple(sorted({*COMPILED, ADAPTER}))


class TypedCoordinatorRecipe(CollectionRecipe):
    def expected_coordinator(self, prefix, holes, images, nominal):
        """Express complete ELF identity through existing native DAG operations.

        Six rel32 calls select the unchanged HIA owners. A seventh rel32 LEA
        locates the complete nominal ELF, and its original mov-edx immediate
        carries that ELF's length. No machine instruction or role is selected
        from user input.
        """
        if (type(prefix) is not bytes or prefix[:8] != b'\x7fELF\x02\x01\x01\0'
                or prefix[96:112] != bytes(16) or len(images) != 6
                or len(holes) != 8 or len(set(holes)) != 8):
            raise ValueError('typed coordinator prefix or complete role set changed')
        parts = (*images, nominal)
        extent = self.length(self.concat(self.literal(prefix), *parts))
        replacements = {96: (8, extent), 104: (8, extent)}
        signatures = (b'\xe8',) * 6 + (b'\x48\x8d\x35', b'\xba')
        for index, (hole, signature) in enumerate(zip(holes, signatures, strict=True)):
            at = 176 + hole
            if (type(hole) is not int or at < 176 + len(signature)
                    or at + 4 > len(prefix)
                    or prefix[at - len(signature):at + 4] != signature + bytes(4)):
                raise ValueError('typed coordinator patch site is not the declared instruction')
            if index < 7:
                preceding = images[:index] if index < 6 else images
                distance = self.length(self.concat(self.literal(prefix[at + 4:]), *preceding))
                value = self.node(15, (distance, 0, 4))
            else:
                value = self.node(15, (self.length(nominal), 0, 4))
            replacements[at] = (4, value)
        return self.concat(self.replaced_prefix(prefix, replacements), *parts)

    def build_typed(self, root, authoring_directory):
        root = Path(root).resolve(strict=True)
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        # Retain original compile bounds and compare both complete results.
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        packer = self.native_filter(self.compiled[PACKER], wide=True)
        images = tuple(self.compiled[ROLE_SOURCES[role]] for role, _, _ in ROLES)
        nominal = self.import_product('hia-nominal-constructor')
        wire = self.concat(
            self.literal(struct.pack('<8s3Q', MAGIC, 6, 7, 4)),
            *(self.length(image) for image in images), self.length(nominal),
            self.literal(bytes(40)), *images, nominal,
        )
        actual = self.run(packer, wire, 0)
        adapter, holes, observations = author_adapter(authoring_directory, captured[ADAPTER])
        self.node(9, (self.source_views[ADAPTER],), sha256(captured[ADAPTER]).digest())
        expected = self.expected_coordinator(elf_header() + adapter, holes, images, nominal)
        self.node(8, (actual, expected))
        # Every captured source is independently recaptured before publication.
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('typed coordinator release source changed during authoring')
        self.publish(PRODUCT, actual)
        if self.published != [PRODUCT]:
            raise ValueError('typed coordinator construction publication differs')
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('typed coordinator recipe exceeds original native DAG bounds')
        self.authoring_observations = observations
        return self


def build_recipe(root=ROOT, *, authoring_directory):
    return TypedCoordinatorRecipe().build_typed(Path(root), Path(authoring_directory))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='hia-typed-release-author-') as temporary:
        recipe = build_recipe(root, authoring_directory=Path(temporary) / 'adapter')
        raw = recipe.binary()
        if args.check:
            if (root / RECIPE).read_bytes() != raw:
                raise SystemExit('typed coordinator release recipe differs')
        else:
            with (root / RECIPE).open('xb') as stream:
                stream.write(raw)
        print(json.dumps({
            'schema': 'hepta.hia.typed-coordinator-release-authoring.v1',
            'recipe': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
            'publications': recipe.published, 'sources': SOURCES,
            'actual_native_construction_executed': False,
            'matching_source_cold_qualified': False, 'production_activated': False,
            'production_capsule_and_installation_still_required': True,
        }, sort_keys=True))


if __name__ == '__main__':
    main()
