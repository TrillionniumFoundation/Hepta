"""Author current HIA keyword-compiler construction in the native release DAG.

Every captured HIA owner is compiled twice. The HIA packer emits the executable;
native DAG operations compare every output byte with a separately interpreted
HIA prefix and the actual compiled component bodies before source recapture
and publication. This adds one stage without changing the shared release map.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_native_controller_release import FILTER_POLICY, WIDE_FILTER
from tools.generate_hia_release_collection_release import CollectionRecipe
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe
from tools.generate_hia_selfhost_keyword_modules import (
    SOURCE_PATHS, FRAME_MAGIC, FRAME_VERSION, current_adapter_template, document, packer_source,
)
from tools.hia_selfhost_keyword_delivery import executable_template

ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_keyword.hiastd'
OUTPUTS = ('hia-keyword-compile',)
PACKER = SOURCE_PATHS['packer']
PART_SOURCES = (SOURCE_PATHS['initializer'], SOURCE_PATHS['semantic'])
COMPILED = tuple(sorted({PROGRAMS + FILTER_POLICY, PROGRAMS + WIDE_FILTER,
                         PROGRAMS + 'selfhost.hepta', *SOURCE_PATHS.values()}))
SOURCES = COMPILED


def template(root=ROOT):
    """Interpret the complete current HIA writers; keep both image holes open."""
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    raw = (Path(root) / PACKER).read_bytes()
    if raw != render_assembly(document('packer')).encode():
        raise ValueError('physical keyword packer differs from its complete current HIA source')
    checked = assemble_program(raw)
    names = {node.name: 'f' + str(index) for index, node in enumerate(ast.parse(packer_source()).body)}
    functions = {function['name']: function for function in checked.as_dict()['functions']}
    adapter, calls = current_adapter_template()
    executable, entry = executable_template()
    size = len(executable) + len(adapter)
    if not 176 < size <= 4096 or set(entry) != {'bundle'} or set(calls) != {'initializer', 'semantic'}:
        raise ValueError('keyword executable has an unknown fixed prefix layout')
    machine = _Machine(checked, 5000000, 64 << 20, None, 256)
    owner = _Owner(-1, bytearray(4096))
    view = _View(owner, True)
    def invoke(name, *arguments):
        return machine.invoke(functions[names[name]], [view, *arguments])[0]
    if invoke('write_executable', 0) != 0 or invoke('write_adapter', len(executable)) != 0:
        raise ValueError('keyword HIA prefix writer returned an unexpected status')
    if bytes(owner.data[:size]) != executable + adapter:
        raise ValueError('independent HIA prefix observation differs from complete authored bytes')
    hole = entry['bundle']
    invoke('put_four', hole, len(executable) - hole - 4)
    prefix = bytes(owner.data[:size])
    holes = {role: len(executable) + offset for role, offset in calls.items()}
    if (prefix[96:112] != bytes(16) or len(set(holes.values())) != 2
            or any(prefix[offset - 1:offset + 4] != b'\xe8' + bytes(4) for offset in holes.values())):
        raise ValueError('keyword native component call holes differ')
    if (Path(root) / PACKER).read_bytes() != raw:
        raise ValueError('keyword HIA prefix source changed during independent interpretation')
    return prefix, holes


class KeywordRecipe(CollectionRecipe):
    def build_keyword(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.wide_builder = self.checked_kit(WIDE_FILTER)
        native_packer = self.native_filter(self.compiled[PACKER], wide=True)
        parts = tuple(self.compiled[name] for name in PART_SOURCES)
        wire = self.concat(self.q(FRAME_MAGIC), *(self.length(part) for part in parts),
                           self.q(FRAME_VERSION | (2 << 32)), *parts)
        actual = self.run(native_packer, wire, 0)
        prefix, holes = template(root)
        expected = self.expected_elf(prefix, holes, (('initializer', 0), ('semantic', 1)), parts)
        self.node(8, (actual, expected))
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('keyword release source changed during authoring')
        self.publish(OUTPUTS[0], actual)
        if tuple(self.published) != OUTPUTS:
            raise ValueError('keyword release publication order differs')
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('keyword release recipe exceeds the original DAG bounds')
        return self


def build_recipe(root=ROOT):
    return KeywordRecipe().build_keyword(Path(root))


if __name__ == '__main__':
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
            raise SystemExit('current keyword native release DAG differs')
    else:
        target.write_bytes(raw)
        target.chmod(0o644)
    print(json.dumps({'recipe': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'publications': recipe.published, 'sources': SOURCES,
                      'installed_product_qualified': False, 'whole_native_delivery_qualified': False}, sort_keys=True))
