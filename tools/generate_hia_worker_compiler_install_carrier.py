"""Build the exact-buffer native carrier for selected configuration.

The original bind remains a one-shot HIA application. A source-builder kit
expects a stateful policy; this helper uses its existing filter policy and a
HIA packer, preserving the original application bounds. No route is enabled.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_native_filter as filters
from tools import generate_hia_worker_compiler_install_config as configuration
from tools.generate_hia_native_controller_release import FILTER_POLICY, FILTER_WIRE
ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'examples/hia_bootstrap/worker_compiler_install_carrier_packer.hepta'
MAGIC = b'HIAWCIP1'
WIRE_BYTES = configuration.OUTPUT_BYTES + 32
OUTPUT_BYTES = configuration.OUTPUT_BYTES
WORKSPACE_BYTES = configuration.WORKSPACE_BYTES

def application_template():
    return filters.template(wire_bytes=WIRE_BYTES, output_bytes=OUTPUT_BYTES,
                            workspace_bytes=WORKSPACE_BYTES)

def render():
    return render_assembly(filters.document(wire_bytes=WIRE_BYTES,
        output_bytes=OUTPUT_BYTES, workspace_bytes=WORKSPACE_BYTES,
        magic=int.from_bytes(MAGIC, 'little'),
        module='worker_compiler_install_carrier_packer'))

def expected_filter_elf(recipe, prefix, calls, image):
    """Compare all bytes independently of the executed HIA packer."""
    if prefix[96:112] != bytes(16) or len(calls) != 1:
        raise ValueError('configuration carrier ELF template differs')
    at, = calls
    if not 176 < at < len(prefix) - 4 or prefix[at - 1] != 0xe8:
        raise ValueError('configuration carrier call site differs')
    extent = recipe.length(recipe.concat(recipe.literal(prefix), image))
    distance = recipe.length(recipe.literal(prefix[at + 4:]))
    patches = {96: (8, extent), 104: (8, extent),
               at: (4, recipe.node(15, (distance, 0, 4)))}
    cursor, parts = 0, []
    for start, (size, value) in sorted(patches.items()):
        if start < cursor or start + size > len(prefix):
            raise ValueError('configuration carrier patches overlap')
        if start > cursor:
            parts.append(recipe.literal(prefix[cursor:start]))
        recipe.node(8, (recipe.length(value), recipe.q(size)))
        parts.append(value)
        cursor = start + size
    parts.extend((recipe.literal(prefix[cursor:]), image))
    return recipe.concat(*parts)

def build_carrier(recipe):
    if recipe.protocol.number != '03':
        raise ValueError('selected configuration carrier requires native Worker protocol 03')
    recipe.compile_paths((configuration.SOURCE, SOURCE))
    builder = recipe.policy(FILTER_POLICY, 'native_filter_packer.hepta')
    packer_image = recipe.compiled[SOURCE]
    wire = recipe.concat(recipe.literal(FILTER_WIRE), recipe.q(1),
                         recipe.length(packer_image), packer_image)
    packer = recipe.run(builder, wire)
    prefix, calls = filters.template()
    recipe.node(8, (packer, expected_filter_elf(recipe, prefix, calls, packer_image)))
    image = recipe.compiled[configuration.SOURCE]
    request = recipe.concat(recipe.literal(MAGIC), recipe.length(image), image)
    executable = recipe.run(packer, request, 0)
    prefix, calls = application_template()
    recipe.node(8, (executable, expected_filter_elf(recipe, prefix, calls, image)))
    return executable

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    expected = render().encode()
    path = args.root / SOURCE
    if args.check:
        if path.read_bytes() != expected:
            raise SystemExit('selected configuration carrier source differs')
    else:
        path.write_bytes(expected)
