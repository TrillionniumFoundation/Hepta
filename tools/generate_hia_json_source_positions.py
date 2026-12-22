"""Add original-wire positions to the existing HIA JSON decoder.

The existing preflight, Unicode, duplicate-key and value-decoding algorithms
remain the authors of the result. Only the private record layout and recorded
source boundaries differ. The legacy decoder and its version-one ABI stay exact.
"""
from __future__ import annotations

import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_json_decode import source_program as decoder_source
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions


def source_program():
    source = decoder_source()

    def replace(old, new, count=1):
        nonlocal source
        if source.count(old) != count:
            raise ValueError('JSON decoder position export point changed: ' + old)
        source = source.replace(old, new)

    replace(' * 56', ' * 88', 4)
    replace(' * 48', ' * 64', 4)
    replace('''                if ch == 93 or ch == 125:
                    put(w, 96, get(w, 96) - 1)
                    put(w, 0, index + 1)''', '''                if ch == 93 or ch == 125:
                    depth = get(w, 96) - 1
                    node = get(w, 128 + depth * 64)
                    put(o, 64 + node * 88 + 64, index + 1)
                    put(w, 96, depth)
                    put(w, 0, index + 1)''')
    replace('new_node(o, w, kind, 18446744073709551615, 0)',
            'new_node(o, w, kind, 18446744073709551615, 0, index, index + 1)')
    replace('''                        put(w, frame + 40, 0)
                        put(w, 96, depth + 1)''', '''                        put(w, frame + 40, 0)
                        put(w, frame + 48, 0)
                        put(w, frame + 56, 0)
                        put(w, 96, depth + 1)''')
    replace('''                                put(w, frame + 32, get(w, 88))
                                put(w, frame + 40, 1)''', '''                                put(w, frame + 32, get(w, 88))
                                put(w, frame + 48, index)
                                put(w, frame + 56, get(w, 0))
                                put(w, frame + 40, 1)''')
    replace('new_node(o, w, 4, get(w, 80), get(w, 88))',
            'new_node(o, w, 4, get(w, 80), get(w, 88), index, get(w, 0))')
    replace('new_node(o, w, kind, index, end - index)',
            'new_node(o, w, kind, index, end - index, index, end)')
    replace('def new_node(o:mutbuf, w:mutbuf, kind:u64, start:u64, size:u64) -> u64:',
            'def new_node(o:mutbuf, w:mutbuf, kind:u64, start:u64, size:u64, source_start:u64, source_end:u64) -> u64:')
    replace('''    put(o, record + 48, 0)
    depth = get(w, 96)''', '''    put(o, record + 48, 0)
    put(o, record + 56, source_start)
    put(o, record + 64, source_end)
    put(o, record + 72, 0)
    put(o, record + 80, 0)
    depth = get(w, 96)''')
    replace('''            put(o, record + 48, get(w, frame + 32))
            put(w, frame + 40, 0)''', '''            put(o, record + 48, get(w, frame + 32))
            put(o, record + 72, get(w, frame + 48))
            put(o, record + 80, get(w, frame + 56))
            put(w, frame + 40, 0)''')
    replace('put(o, 48, 1)', 'put(o, 48, 2)')
    replace('put(o, 56, 0)', 'put(o, 56, 88)')
    return source


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
                          'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                  'module': 'json_source_positions', 'functions': functions})


def main():
    path = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/json_source_positions.hepta'
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == '__main__':
    main()
