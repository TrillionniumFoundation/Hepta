"""Author the complete, checked native generation-root release graph.

This development author emits HIASTD01 data. The HIA release owner captures and
double-compiles every listed module, verifies each imported product and source,
and invokes native HIA packers for every graph node. No captured executable is
accepted as a substitute for a graph input or a native construction.
"""
from pathlib import Path
import hashlib
import json

from tools.generate_hia_native_controller_release import (
    BOOT, FILTER_POLICY, WIDE_FILTER, ControllerRecipe,
)
from tools.hia_current_compiler_binding import bind_author

ROOT = Path(__file__).resolve().parents[1]
RECIPE = BOOT + 'release_stage_generation_root.hiastd'
RECEIPT = 'docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json'
PUBLISHED = ('hia-generation-component-root.so',)


def pin(recipe, value, record):
    assert isinstance(record['bytes'], int) and record['bytes'] > 0
    digest = bytes.fromhex(record['sha256'])
    assert len(digest) == 32
    recipe.node(8, (recipe.digest(value), recipe.literal(digest)))
    recipe.node(8, (recipe.length(value), recipe.q(record['bytes'])))


def pin_kit(recipe, value, record):
    # Preserve the native kit object's complete extent and pinned ELF prefix.
    recipe.node(8, (recipe.length(value), recipe.q(record['bytes'] + 64)))
    executable = recipe.node(15, (value, 0, record['bytes']))
    pin(recipe, executable, record)


def build_recipe():
    raw = (ROOT / RECEIPT).read_bytes()
    receipt = json.loads(raw)
    assert receipt['schema'] == 'hia.generation.root.native-release-build.v1'
    assert receipt['status'] == 'PASS' and receipt['native_construction_passed']
    assert receipt['source_only_production'] and receipt['empty_PATH_native_construction']
    assert receipt['all_original_limits_unchanged']
    assert not receipt['whole_release_passed'] and not receipt['production_activated']
    paths = sorted(row['path'] for row in receipt['modules'])
    assert len(paths) == len(set(paths)) and all(path.endswith('.hepta') for path in paths)
    assert {BOOT + FILTER_POLICY, BOOT + WIDE_FILTER, BOOT + 'native_filter_packer.hepta',
            BOOT + 'selfhost.hepta'} <= set(paths)
    graph = receipt['native_construction_graph']
    assert len(graph) == 16 and len(receipt['physical_input_roles']) == 43
    assert receipt['value_import']['actual_algorithm_bodies'] == 15
    assert len(receipt['value_import']['algorithm_leaf_sources']) == 15
    assert receipt['value_import']['embedded_occurrences'] == 1
    assert set(receipt['products']) == set(PUBLISHED)
    recipe = ControllerRecipe()
    recipe.compile_exact(paths)
    products = {}
    for name, record in sorted(receipt['imports'].items()):
        products[name] = recipe.import_product(name)
        pin(recipe, products[name], record)
    assert {'hia-source-build', 'selfhost.image.bin', 'hia-result-value.core.bin'} <= products.keys()
    for row in receipt['modules']:
        assert row['two_builds_identical']
        pin(recipe, recipe.source_views[row['path']], row['source'])
        pin(recipe, recipe.compiled[row['path']], row['flat'])
    for path, record in sorted(receipt['source_files'].items()):
        assert Path(path).suffix in ('.hepta', '.S', '.json')
        if path not in recipe.compiled:
            pin(recipe, recipe.source(path), record)
        else:
            assert record == next(row['source'] for row in receipt['modules'] if row['path'] == path)
    recipe.small_builder = recipe.checked_kit('native_filter_packer.hepta')
    recipe.wide_builder = recipe.checked_kit(WIDE_FILTER)
    pin_kit(recipe, recipe.small_builder, receipt['kits']['small'])
    pin_kit(recipe, recipe.wide_builder, receipt['kits']['wide'])
    wrappers, results = {}, {}
    for node in graph:
        identity = node['id']
        assert identity not in results
        wrapper_name = node['wrapper']
        wrapper_spec = (node['packer'], node['wide'])
        assert isinstance(node['wide'], bool) and node['packer'] in recipe.compiled
        if wrapper_name not in wrappers:
            wrapper = recipe.native_filter(recipe.compiled[node['packer']], wide=node['wide'])
            pin(recipe, wrapper, receipt['native_wrappers'][wrapper_name])
            wrappers[wrapper_name] = (wrapper, wrapper_spec)
        wrapper, previous_spec = wrappers[wrapper_name]
        assert previous_spec == wrapper_spec
        pieces = []
        for item in node['inputs']:
            assert len(item) == 1
            if 'source' in item:
                pieces.append(recipe.compiled[item['source']])
            elif 'node' in item:
                pieces.append(results[item['node']])
            else:
                assert 'product' in item
                pieces.append(products[item['product']])
        frame = node['framing']
        assert isinstance(frame['length_words'], bool)
        prefix, suffix = bytes.fromhex(frame['prefix_hex']), bytes.fromhex(frame['suffix_hex'])
        wire_parts = [recipe.literal(prefix)] if prefix else []
        if frame['length_words']:
            wire_parts.extend(recipe.length(piece) for piece in pieces)
        if suffix:
            wire_parts.append(recipe.literal(suffix))
        wire_parts.extend(pieces)
        wire = recipe.concat(*wire_parts)
        pin(recipe, wire, node['packet'])
        result = recipe.run(wrapper, wire, 0)
        pin(recipe, result, node['output'])
        results[identity] = result
    assert set(wrappers) == set(receipt['native_wrappers'])
    final = results[receipt['final_node']]
    assert receipt['final_node'] == graph[-1]['id'] == 'root_image'
    assert graph[-1]['output'] == receipt['products'][PUBLISHED[0]]
    pin(recipe, final, receipt['products'][PUBLISHED[0]])
    recipe.publish(PUBLISHED[0], final, receipt['products'][PUBLISHED[0]]['sha256'])
    pin(recipe, recipe.source(RECEIPT), {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
    resources = sorted((set(receipt['source_files']) - set(paths)) | {RECEIPT})
    assert tuple(recipe.published) == PUBLISHED
    assert len(recipe.nodes) <= 8192 and recipe.next_handle <= 2049 and len(recipe.binary()) <= 1048576
    resources = bind_author(recipe, 'generation_root', ROOT, resources)
    return recipe, paths, resources


def registration(stage, paths, resources, published):
    """Return the one stage's declarations; callers preserve every other stage."""
    assert isinstance(stage, int) and 1 <= stage <= 512
    receipt = json.loads((ROOT / RECEIPT).read_bytes())
    s = str(stage)
    rows = ['stage\t' + s + '\tnative-generation-root']
    rows += ['need\t' + s + '\t0\t' + name for name in sorted(receipt['imports'])]
    rows += ['compile\t' + s + '\tgeneration-root\t' + Path(path).name + '\t' + path.removeprefix(BOOT)
             for path in paths]
    rows += ['kit\t' + s + '\t' + FILTER_POLICY + '\t' + name
             for name in ('native_filter_packer.hepta', WIDE_FILTER)]
    rows += ['resource\t' + s + '\t' + path for path in resources]
    rows += ['output\t' + s + '\t' + name for name in published]
    rows += ['framing\t' + s + '\t1\tHIARTCP3\tforty-three-physical-inputs-one-native-generation-root']
    return rows


def main():
    recipe, paths, resources = build_recipe()
    raw = recipe.binary()
    (ROOT / RECIPE).write_bytes(raw)
    print(json.dumps({'recipe': RECIPE, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'paths': paths, 'resources': resources, 'products': recipe.published}, indent=2))


if __name__ == '__main__':
    main()
