"""Author the explicitly bounded wheel subprocess profile.

HIASUB01 and HIASUB02 remain separate protocols with their original domains.
The wheel profile retains the same streaming owner, FD checks, cleanup and
receipt; only its new magic and declared input/output capacities differ.
"""
from pathlib import Path
import argparse
import ast

from tools import generate_hia_subprocess as original

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = 'examples/hia_bootstrap/subprocess_wheel.hepta'
PACKER_PATH = 'examples/hia_bootstrap/subprocess_wheel_packer.hepta'
REQUEST_LIMIT = 1078067328
OUTPUT_LIMIT = 1079115776
MAGIC = int.from_bytes(b'HIASUB03', 'little')
PACKER_MAGIC = int.from_bytes(b'HIAWUPK1', 'little')


def policy_source():
    source = original.SOURCE
    replacements = {
        'uint(s, 0) != 3544405840977021256': f'uint(s, 0) != {MAGIC}',
        'uint(s, 88) > 536870912': f'uint(s, 88) > {OUTPUT_LIMIT}',
        'choose(index == 0, 67108864, 536870912)':
            f'choose(index == 0, 67108864, {REQUEST_LIMIT})',
    }
    for before, after in replacements.items():
        if source.count(before) != 1:
            raise ValueError('original subprocess profile changed: ' + before)
        source = source.replace(before, after)
    return source


def policy_document():
    nodes = ast.parse(policy_source()).body
    names = {node.name: f'f{index}' for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = original.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = original.LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(arg) for arg in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return original.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                           'module': 'subprocess_wheel', 'functions': functions})


def outputs():
    from tempfile import TemporaryDirectory
    source = (ROOT / original.ADAPTER_PATH).read_bytes()
    with TemporaryDirectory(prefix='hia-wheel-subprocess-author-') as directory:
        adapter, holes, _ = original.adapter_layout(
            Path(directory), original.ADAPTER_PATH, source,
            {'policy': 'subprocess_policy_call_hole'})
    header = original.elf_header()
    hole = holes['policy']
    packer = original.packer_document(
        magic=PACKER_MAGIC, module='subprocess_wheel_packer',
        image_template=(header + adapter, (len(header) + hole,)))
    return {
        SOURCE_PATH: original.render_assembly(policy_document()).encode(),
        PACKER_PATH: original.render_assembly(
            original.bind_adapter(packer, source, adapter, (hole,))).encode(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for name, raw in outputs().items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError('native wheel subprocess source is stale: ' + name)
        else:
            path.write_bytes(raw)
        print(name, len(raw))


if __name__ == '__main__':
    main()
