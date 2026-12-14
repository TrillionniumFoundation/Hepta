"""Author an explicit native installation DAG for selected compiler material.

This opt-in piece consumes two already-captured operator inputs. It is not
called by the default installer: the owner must first bind those inputs to
its sealed configuration and admit the selected runtime/Emit continuation.
No caller-supplied image or Worker identity can replace a retained product.
"""
from __future__ import annotations

from pathlib import Path

from tools import generate_hia_worker_compiler_bound as bound
from tools.generate_hia_release_collection_release import template

ROOT = Path(__file__).resolve().parents[1]
CONFIG_SOURCE = 'examples/hia_bootstrap/worker_compiler_install_config.hepta'
RECIPE = 'examples/hia_bootstrap/worker_install_selected_compiler.hiastd'
INPUTS = ('worker-selected-compiler-source-root.bin',
          'worker-selected-compiler-selection.json')
IMAGES = ('hia-worker-selected-compiler-policy.bin',
          'hia-worker-selected-compiler-binding.bin',
          'hia-worker-selected-compiler-sha256.bin')
OUTPUTS = ('compiler/worker-selected-compiler.bin',
           'compiler/hia-worker-selected-compiler')


def expected_bound_elf(recipe, images, configuration, prefix, holes):
    """Bind all real image/configuration bytes, not just a compiler digest."""
    if len(images) != 3 or prefix[96:112] != bytes(16):
        raise ValueError('selected compiler ELF template differs')
    tail = (*images, recipe.length(configuration), configuration)
    extent = recipe.length(recipe.concat(recipe.literal(prefix), *tail))
    replacements = {96: (8, extent), 104: (8, extent)}
    for name, index in bound.CALLS:
        at = holes[name]
        opcode = b'\x48\x8d\x35' if name == 'config_hole' else b'\xe8'
        if not 176 + len(opcode) <= at < len(prefix) - 4 or prefix[at - len(opcode):at] != opcode:
            raise ValueError('selected compiler relocation site differs')
        distance = recipe.length(recipe.concat(recipe.literal(prefix[at + 4:]), *images[:index]))
        replacements[at] = (4, recipe.node(15, (distance, 0, 4)))
    cursor, pieces = 0, []
    for at, (size, value) in sorted(replacements.items()):
        if at < cursor or at + size > len(prefix):
            raise ValueError('selected compiler template patches overlap')
        if at > cursor:
            pieces.append(recipe.literal(prefix[cursor:at]))
        recipe.node(8, (recipe.length(value), recipe.q(size)))
        pieces.append(value)
        cursor = at + size
    pieces.append(recipe.literal(prefix[cursor:]))
    return recipe.concat(*pieces, *tail)


def publish_selected_compiler(recipe, *, root=ROOT):
    if recipe.protocol.number != '03':
        raise ValueError('selected compiler installation requires native Worker protocol 03')
    source_root, selection = (recipe.import_product(name) for name in INPUTS)
    pins = recipe.import_product('worker-identity-pins.bin')
    supervisor = recipe.import_product('hia-subprocess')
    recipe.node(8, (recipe.length(pins), recipe.q(128)))
    request = recipe.concat(recipe.literal(b'HIAWCIF1'), recipe.length(source_root),
        recipe.length(selection), recipe.length(supervisor), pins,
        source_root, selection, supervisor)
    from tools.generate_hia_worker_compiler_install_carrier import build_carrier
    builder = build_carrier(recipe)
    configuration = recipe.run(builder, request, 0)
    images = tuple(recipe.import_product(name) for name in IMAGES)
    frame = recipe.concat(recipe.literal(bound.PACKER_MAGIC),
        *(recipe.length(value) for value in (*images, configuration)), *images, configuration)
    packed = recipe.run(recipe.import_product('hia-worker-selected-compiler-pack'), frame, 0)
    prefix, holes, adapter_pin = template(Path(root), bound.ADAPTER, bound.CALLS)
    adapter = recipe.source(bound.ADAPTER)
    recipe.node(9, (adapter,), adapter_pin)
    expected = expected_bound_elf(recipe, images, configuration, prefix, holes)
    recipe.node(8, (packed, expected))
    recipe.publish(OUTPUTS[0], configuration, 0o400, recipe.digest(configuration))
    recipe.publish(OUTPUTS[1], packed, 0o500, recipe.digest(packed))


def build_recipe(*, root=ROOT):
    from tools.generate_hia_worker_install_recipes import WorkerRecipe
    recipe = WorkerRecipe('03')
    publish_selected_compiler(recipe, root=root)
    recipe.release_dead_views()
    if len(recipe.nodes) > 8192 or recipe.next_handle > 2049 or len(recipe.binary()) > 1048576:
        raise ValueError('selected compiler installation exceeds the original Worker DAG bounds')
    if tuple(recipe.published) != OUTPUTS:
        raise ValueError('selected compiler installation publication order differs')
    return recipe
