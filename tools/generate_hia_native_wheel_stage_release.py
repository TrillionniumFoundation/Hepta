"""Author the native release stage that constructs the wheel coordinator.

Only development authoring uses this Python module and GNU assembler. The
serialized HIASTD01 stage captures and recompiles its sources, constructs each
ELF through HIA, compares its complete expected bytes, binds all four entry
companions and publishes three new products. It never invokes the wheel entry
or consumes a wheel while constructing the ordinary release.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import tempfile

from tools.generate_hia_native_controller_release import FILTER_POLICY
from tools.generate_hia_release_collection_release import CollectionRecipe, template
from tools.generate_hia_release_stage_recipes import PROGRAMS, Recipe


ROOT = Path(__file__).resolve().parents[1]
RECIPE = PROGRAMS + 'release_stage_native_wheel.hiastd'
PRIVATE_RECIPE = PROGRAMS + 'native_wheel_build.hiastd'
ENTRY_ADAPTER = 'tools/hia_release_build_entry_syscalls.S'
ENTRY_CALLS = (('policy_hole', 0), ('sha_hole', 1))
ENTRY_PARTS = ('native_wheel_entry.hepta', 'sha256_stream.hepta')
COMPANIONS = ('hia-wheel-owner', 'hia-subprocess-wheel', 'hia-source-build', 'hia-source-capture')
OUTPUTS = ('hia-wheel-owner', 'hia-subprocess-wheel', 'hia-wheel-build')
SPECS = (
    ('hia-wheel-owner', 'native_wheel_owner_packer.hepta', b'HIAOWPK1',
     ('native_wheel_owner.hepta', 'native_wheel_dag.hepta', 'sha256_stream.hepta'),
     'tools/hia_release_owner_syscalls.S',
     (('policy_hole', 0), ('stage_hole', 1), ('sha_hole', 2))),
    ('hia-subprocess-wheel', 'subprocess_wheel_packer.hepta', b'HIAWUPK1',
     ('subprocess_wheel.hepta',), 'tools/hia_subprocess_syscalls.S',
     (('subprocess_policy_call_hole', 0),)),
)
COMPILED = tuple(sorted({
    PROGRAMS + FILTER_POLICY, PROGRAMS + 'native_filter_packer.hepta',
    PROGRAMS + 'source_build_packer.hepta', PROGRAMS + 'selfhost.hepta',
    PROGRAMS + 'native_wheel_entry_packer.hepta',
    PROGRAMS + 'native_wheel_entry_bind.hepta',
    *(PROGRAMS + path for path in ENTRY_PARTS),
    *(PROGRAMS + row[1] for row in SPECS),
    *(PROGRAMS + path for row in SPECS for path in row[3]),
}))
PRIVATE_INPUTS = (
    PRIVATE_RECIPE, PROGRAMS + 'native_wheel_frames.hepta',
    PROGRAMS + 'native_wheel_writer_driver.hepta',
    PROGRAMS + 'native_wheel_collection.hepta',
    PROGRAMS + 'native_wheel_collection_packer.hepta',
    'tools/hia_native_wheel_collection_syscalls.S',
)
SOURCES = tuple(sorted({*COMPILED, *PRIVATE_INPUTS, ENTRY_ADAPTER,
                        *(row[4] for row in SPECS)}))


def entry_symbols(root, expected_prefix):
    """Read actual symbol locations, with no guessed ELF metadata offsets."""
    path = root / ENTRY_ADAPTER
    before = path.read_bytes()
    with tempfile.TemporaryDirectory(prefix='hia-wheel-entry-layout-') as temporary:
        directory = Path(temporary)
        source, obj, raw = (directory / name for name in ('entry.S', 'entry.o', 'entry.bin'))
        source.write_bytes(before)
        subprocess.run(['as', '--64', str(source), '-o', str(obj)],
                       check=True, capture_output=True, timeout=30)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', str(obj), str(raw)],
                       check=True, capture_output=True, timeout=30)
        symbols = {name: int(address, 16) for address, _, name in
                   (line.split() for line in subprocess.check_output(
                       ['nm', '-n', str(obj)], text=True, timeout=30).splitlines())}
        if symbols.get('_start') != 0 or 'R_X86_64' in subprocess.check_output(
                ['objdump', '-r', str(obj)], text=True, timeout=30):
            raise ValueError('wheel entry adapter has unresolved relocations')
        if expected_prefix[176:] != raw.read_bytes():
            raise ValueError('wheel entry prefix differs between independent captures')
    if path.read_bytes() != before:
        raise ValueError('wheel entry adapter changed during authoring')
    result = {name: 176 + symbols[name] for name in ('entry_metadata', 'entry_pins')}
    for offset, size in ((result['entry_metadata'] + 8, 16), (result['entry_pins'], 128)):
        if offset < 176 or offset + size > len(expected_prefix) or expected_prefix[offset:offset + size] != bytes(size):
            raise ValueError('wheel entry metadata or companion pin placeholders changed')
    return result


class WheelReleaseRecipe(CollectionRecipe):
    def checked_policy(self, policy, application):
        executable, sources, images = self.kit(policy, application)
        for alias, path in (('source_build_policy.hepta', PROGRAMS + policy),
                            ('source_build_packer.hepta', PROGRAMS + application)):
            self.node(8, (sources[alias], self.source_views[path]))
            self.node(8, (images[alias], self.compiled[path]))
        return executable

    def expected_entry(self, prefix, offsets, symbols, parts, pins=None):
        extent = self.length(self.concat(self.literal(prefix), *parts))
        metadata = symbols['entry_metadata']
        replacements = {96: (8, extent), 104: (8, extent),
                        metadata + 8: (8, self.length(parts[0])),
                        metadata + 16: (8, self.length(parts[1]))}
        for name, target in ENTRY_CALLS:
            at = offsets[name]
            if not 176 < at < len(prefix) - 4 or prefix[at - 1] != 0xe8:
                raise ValueError('wheel entry call placeholder changed')
            distance = self.length(self.concat(self.literal(prefix[at + 4:]), *parts[:target]))
            replacements[at] = (4, self.node(15, (distance, 0, 4)))
        if pins is not None:
            replacements[symbols['entry_pins']] = (128, pins)
        return self.concat(self.replaced_prefix(prefix, replacements), *parts)

    def build_wheel_release(self, root):
        captured = {name: (root / name).read_bytes() for name in SOURCES}
        for name in SOURCES:
            self.source(name)
        self.compile_exact(COMPILED)
        self.small_builder = self.checked_kit('native_filter_packer.hepta')
        products = {}
        for name, packer, magic, sources, adapter, calls in SPECS:
            prefix, offsets, adapter_pin = template(root, adapter, calls)
            self.node(9, (self.source_views[adapter],), adapter_pin)
            packer_elf = self.native_filter(self.compiled[PROGRAMS + packer], wide=False)
            parts = tuple(self.compiled[PROGRAMS + path] for path in sources)
            wire = self.concat(self.literal(magic), *(self.length(part) for part in parts), *parts)
            actual = self.run(packer_elf, wire, 0)
            self.node(8, (actual, self.expected_elf(prefix, offsets, calls, parts)))
            products[name] = actual

        prefix, offsets, adapter_pin = template(root, ENTRY_ADAPTER, ENTRY_CALLS)
        symbols = entry_symbols(root, prefix)
        self.node(9, (self.source_views[ENTRY_ADAPTER],), adapter_pin)
        parts = tuple(self.compiled[PROGRAMS + path] for path in ENTRY_PARTS)
        entry_packer = self.native_filter(self.compiled[PROGRAMS + 'native_wheel_entry_packer.hepta'], wide=False)
        wire = self.concat(self.literal(b'HIAENPK1'), *(self.length(part) for part in parts), *parts)
        entry = self.run(entry_packer, wire, 0)
        self.node(8, (entry, self.expected_entry(prefix, offsets, symbols, parts)))
        values = [products[name] if name in products else self.import_product(name) for name in COMPANIONS]
        pins = self.concat(*(self.digest(value) for value in values))
        binder = self.checked_policy('native_wheel_entry_bind.hepta', 'source_build_packer.hepta')
        bound = self.run(binder, self.concat(self.literal(b'HIAENBD1'), pins, entry))
        self.node(8, (bound, self.expected_entry(prefix, offsets, symbols, parts, pins)))
        products['hia-wheel-build'] = bound

        # Source recapture is executed by the product DAG, as in the existing
        # collection stage. Authoring's own capture is checked separately.
        for name in SOURCES:
            self.node(8, (self.source_views[name], Recipe.source(self, name)))
        if any((root / name).read_bytes() != raw for name, raw in captured.items()):
            raise ValueError('native wheel release source changed during authoring')
        for name in OUTPUTS:
            self.publish(name, products[name])
        if tuple(self.published) != OUTPUTS:
            raise ValueError('native wheel release publication order differs')
        if len(self.nodes) > 8192 or self.next_handle > 2049 or len(self.binary()) > 1048576:
            raise ValueError('native wheel release exceeds the existing DAG bounds')
        return self


def catalog_rows(stage):
    rows = [f'stage\t{stage}\tnative-release-dag-native-wheel',
            f'need\t{stage}\t0\tselfhost.image.bin',
            f'need\t{stage}\t0\thia-source-build',
            f'need\t{stage}\t0\thia-source-capture']
    rows += [f'resource\t{stage}\t{name}' for name in sorted({*SOURCES, RECIPE})]
    rows += [f'output\t{stage}\t{name}' for name in OUTPUTS]
    rows += [f'framing\t{stage}\t0\tHIASTD01\tsource-bound-native-release-dag']
    return rows


def extend_catalog(raw):
    """Append exactly one stage, preserving every preceding source row."""
    lines = raw.decode('ascii').splitlines()
    if not lines or not raw.endswith(b'\n'):
        raise ValueError('native release source catalog is not a terminated table')
    head = lines[0].split('\t')
    if len(head) != 3 or head[0] != 'stage':
        raise ValueError('native release source catalog header differs')
    stages, publications = map(int, head[1:])
    body = lines[1:]
    # The retained catalog has an implicit stage 1. Later stages are grouped
    # by their original authoring families, not by numerical stage order.
    # Validate the complete ID domain without changing any preceding row.
    stage_rows = [line.split('\t') for line in body if line.startswith('stage\t')]
    if (stages < 1 or publications < 1 or any(len(row) != 3 for row in stage_rows)
            or len(stage_rows) != stages - 1
            or {row[1] for row in stage_rows} != {str(i) for i in range(2, stages + 1)}
            or 'need\t1\t0\thia-source-build' not in body):
        raise ValueError('release source stage domain differs')
    own = [index for index, line in enumerate(body) if line.endswith('\tnative-release-dag-native-wheel')]
    if own:
        if len(own) != 1 or body[own[0]:] != catalog_rows(stages):
            raise ValueError('existing wheel source stage differs or is not final')
        if len([line for line in body if line.startswith('output\t')]) != publications:
            raise ValueError('release source publication count differs')
        return raw
    if len([line for line in body if line.startswith('output\t')]) != publications:
        raise ValueError('release source publication count differs')
    if any(line.rsplit('\t', 1)[-1] in OUTPUTS for line in body if line.startswith('output\t')):
        raise ValueError('new wheel products already exist in another release stage')
    header = f'stage\t{stages + 1}\t{publications + len(OUTPUTS)}\n'.encode('ascii')
    return (header + raw.partition(b'\n')[2]
            + ('\n'.join(catalog_rows(stages + 1)) + '\n').encode('ascii'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    catalog = root / PROGRAMS / 'release_stage_sources.tsv'
    before = catalog.read_bytes()
    recipe = WheelReleaseRecipe().build_wheel_release(root)
    raw, table = recipe.binary(), extend_catalog(before)
    if catalog.read_bytes() != before:
        raise ValueError('release source catalog changed during wheel authoring')
    products = ((root / RECIPE, raw), (catalog, table))
    for target, expected in products:
        if args.check:
            if target.read_bytes() != expected:
                raise ValueError('native wheel release output is stale: ' + str(target))
        else:
            target.write_bytes(expected)
    print(json.dumps({'recipe': RECIPE, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                      'nodes': len(recipe.nodes), 'handles': recipe.next_handle - 1,
                      'publications': recipe.published, 'sources': SOURCES}, sort_keys=True))


if __name__ == '__main__':
    main()
