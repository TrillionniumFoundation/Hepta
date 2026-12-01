"""Author source-bound public runtime publication DAGs.

Only checked-in HIA and HIASTD01 data execute in production. This development
author records the native construction, source custody and publication checks.
"""
from pathlib import Path
import json

from tools.generate_hia_native_controller_release import ControllerRecipe, BOOT, FILTER_POLICY, _admit_controller_catalog

ROOT = Path(__file__).resolve().parents[1]
RECIPE_PATH = BOOT + 'release_stage_runtime.hiastd'
NDU_RECIPE = 'docs/HIA_NATIVE_NDU_EVALUATOR_RECIPE.json'
NDU_RECEIPT = 'docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json'


def equal_digest(r, value, expected):
    r.node(8, (r.digest(value), r.literal(bytes.fromhex(expected))))


def build_recipe():
    description = json.loads((ROOT / NDU_RECIPE).read_text())
    receipt_bytes = (ROOT / NDU_RECEIPT).read_bytes()
    receipt = json.loads(receipt_bytes)
    assert description['schema'] == 'hepta.hia.ndu-native-recipe.v1'
    assert receipt['schema'] == 'hepta.hia.ndu-native-build.v1'
    assert description['publish']['require_exact_output_sha256'] == receipt['binary_sha256']
    assert description['pack']['magic'] == 'HIANDP01'
    assert description['pack']['reserved_zero_at'] == 40
    assert description['pack']['tail_roles'] == ['transport', 'evaluator', 'number', 'debug']
    r = ControllerRecipe()
    modules = description['compile']['roles']
    paths = sorted({BOOT + FILTER_POLICY, BOOT + 'native_filter_packer.hepta',
                    BOOT + 'source_build_policy.hepta', BOOT + 'selfhost.hepta',
                    BOOT + 'source_build_packer.hepta',
                    *(row['source_path'] for row in modules)})
    r.compile_exact(paths)
    # Reconstruct the executing compiler from this invocation's captured sources.
    # The NDU receipt below retains the compiler identity of its original build.
    compiler = r.import_product('hia-source-build')
    compiler_aliases = ('source_build_policy.hepta', 'selfhost.hepta',
                        'source_build_packer.hepta')
    compiler_capture = r.capture({alias: BOOT + alias for alias in compiler_aliases})
    compiler_bundle = r.node(2, (compiler_capture,))
    compiler_images = {}
    for ordinal, alias in enumerate(compiler_aliases):
        source = r.pick(compiler_capture, ordinal)
        flat = r.pick(compiler_bundle, ordinal, True)
        r.node(8, (source, r.source_views[BOOT + alias]))
        r.node(8, (flat, r.compiled[BOOT + alias]))
        compiler_images[alias] = flat
    r.node(8, (compiler_images['selfhost.hepta'], r.import_product('selfhost.image.bin')))
    # The original sources -> pack protocol yields an ELF without the kit footer.
    rebuilt_compiler = r.run(compiler, compiler_bundle, operation=2)
    r.node(8, (r.digest(compiler), r.digest(rebuilt_compiler)))
    r.node(8, (r.length(compiler), r.length(rebuilt_compiler)))
    r.node(8, (compiler, rebuilt_compiler))
    for path, digest in sorted(receipt['source_files'].items()):
        equal_digest(r, r.source(path), digest)
    for row in modules:
        source, flat = r.source_views[row['source_path']], r.compiled[row['source_path']]
        equal_digest(r, source, row['source_sha256'])
        equal_digest(r, flat, row['flat_sha256'])
        r.node(8, (r.length(source), r.q(row['source_bytes'])))
        r.node(8, (r.length(flat), r.q(row['flat_bytes'])))
    r.small_builder = r.checked_kit('native_filter_packer.hepta')
    packer_row = next(row for row in modules if row['role'] == 'packer')
    packer = r.native_filter(r.compiled[packer_row['source_path']], wide=False)
    equal_digest(r, packer, receipt['build_inputs']['packer_wrapper_sha256'])
    by_role = {row['role']: r.compiled[row['source_path']] for row in modules}
    parts = [by_role[name] for name in description['pack']['tail_roles']]
    packet = r.concat(r.literal(b'HIANDP01'), *(r.length(p) for p in parts), r.q(0), *parts)
    image = r.run(packer, packet, 0)
    equal_digest(r, image, receipt['binary_sha256'])
    r.node(8, (r.length(image), r.q(receipt['binary_bytes'])))
    r.publish('hia-ndu-evaluator', image, receipt['binary_sha256'])
    # This is the frozen source/output qualification binding. Its original
    # filter-root provenance is not relabelled as this DAG's executing tool.
    # Its own recipe explicitly authorizes publication after the checks above.
    from hashlib import sha256
    frozen_receipt = r.source(NDU_RECEIPT)
    receipt_pin = sha256(receipt_bytes).hexdigest()
    equal_digest(r, frozen_receipt, receipt_pin)
    r.publish('hia-ndu-evaluator-build.json', frozen_receipt, receipt_pin)
    assert len(r.nodes) <= 8192 and r.next_handle <= 2049
    assert len(r.binary()) <= 1048576
    resources = sorted(set(receipt['source_files']) - set(paths) | {NDU_RECEIPT})
    return r, paths, resources


def register_stage(paths, resources, published, source_table):
    """Prepare only stage 12 at its original position; do not write either file."""
    from tools.hia_native_release_dependencies import read_source_table
    checked = read_source_table(source_table)
    lines = source_table.decode('ascii').splitlines()
    rows = ['stage\t12\tnative-public-runtime',
            'need\t12\t0\thia-source-build',
            'need\t12\t0\tselfhost.image.bin']
    for index, path in enumerate(paths):
        rows.append('compile\t12\truntime-' + str(index // 96) + '\t'
                    + Path(path).name + '\t' + path.removeprefix(BOOT))
    rows.append('kit\t12\t' + FILTER_POLICY + '\tnative_filter_packer.hepta')
    rows.extend('resource\t12\t' + path for path in resources)
    rows.extend('output\t12\t' + name for name in published)
    rows.append('framing\t12\t0\tHIANDP01\tqualified-source-module-wrapper-output-binding')
    positions = [i for i, row in enumerate(lines[1:], 1) if row.split('\t')[1] == '12']
    if positions:
        if positions != list(range(positions[0], positions[-1] + 1)):
            raise ValueError('runtime stage is not one complete contiguous group')
        records = lines[1:positions[0]] + rows + lines[positions[-1] + 1:]
    elif checked['stages'] == 11:
        records = lines[1:] + rows
    else:
        raise ValueError('native runtime catalog is missing stage 12')
    prior_other = [row for row in lines[1:] if row.split('\t')[1] != '12']
    actual_other = [row for row in records if row.split('\t')[1] != '12']
    if actual_other != prior_other:
        raise ValueError('a non-runtime catalog group changed')
    output_count = sum(row.startswith('output\t') for row in records)
    encoded = ('\n'.join(
        [f"stage\t{max(12, checked['stages'])}\t{output_count}", *records]
    ) + '\n').encode('ascii')
    read_source_table(encoded)
    assert len(encoded) <= 262144
    assert sum(row.startswith('compile\t') for row in records) <= 1024
    return encoded


def main():
    table = ROOT / BOOT / 'release_stage_sources.tsv'
    before_table = table.read_bytes()
    admitted_catalog = _admit_controller_catalog(before_table, ROOT)
    r, paths, resources = build_recipe()
    recipe_bytes = r.binary()
    after_table = register_stage(paths, resources, r.published, before_table)
    if table.read_bytes() != before_table:
        raise ValueError('native runtime catalog changed during authoring')
    if any((ROOT / name).read_bytes() != raw
           for name, raw in admitted_catalog['captured_inputs'].items()):
        raise ValueError('native runtime catalog inputs changed during authoring')
    (ROOT / RECIPE_PATH).write_bytes(recipe_bytes)
    table.write_bytes(after_table)
    print(json.dumps({'recipe': RECIPE_PATH, 'nodes': len(r.nodes),
                      'handles': r.next_handle - 1, 'bytes': len(recipe_bytes),
                      'compile_sources': paths, 'resources': resources,
                      'published': r.published}, indent=2))


if __name__ == '__main__':
    main()
