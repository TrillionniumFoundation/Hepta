"""Author separately versioned v5 JSON framing and three-resource ELF linking."""
from __future__ import annotations

import ast
from hashlib import sha256
import json

from generate_compiler_module_v5 import HERE, MAGIC, ELF_FLAGS, PUBLIC_PREFIX, counts, prior
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_borrowed_cfg_module_frontend as old_frontend
from tools import generate_hia_borrowed_cfg_module_linker as old_linker
from tools import generate_hia_elf_linker as elf_linker
from tools.generate_hia_selfhost import Builder
from generate_compiler_module_v4_transport import authored_document

INPUT_SCHEMA = 'hepta.hia.comp-json.v5'
LINK_MAGIC = int.from_bytes(b'HIACML05', 'little')
ABI_MAGIC = int.from_bytes(b'HIACABI5', 'little')


def frontend_source_program():
    replace = old_frontend._replace_once
    source = replace(old_frontend.PACKET, ' or count(w, params) == 0', '')
    source = replace(source, '        param = child(w, params)\n'
                     '        index = 0\n'
                     '        while param != 18446744073709551615:\n'
                     '            code = mp_type(w, param)\n'
                     '            if (index == 0 and code != 7) or (index != 0 and code != 1):\n'
                     '                return 0\n'
                     '            index = index + 1\n'
                     '            param = next_node(w, param)\n',
                     '        if mp_signature(w, params) != 1:\n'
                     '            return 0\n')
    source = replace(source, 'if mp_type(w, child(w, returns)) != 1:',
                     'if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:')
    types = ['def mp_type(w:mutbuf, node:u64) -> u64:']
    for code, typ in enumerate(('u64', 'usize', 'u32', 'u8', 'bool', 'readbuf', 'mutbuf'), 1):
        types += ['    if text_is(w, node, L_' + typ + ') == 1:', '        return ' + str(code)]
    types += ['    return 0']
    source = prior._replace_definition(source, 'mp_type', '\n'.join(types))
    source = replace(source, '    put(o, 8, 3)', '    put(o, 8, 5)')
    source += r'''
def mp_signature(w:mutbuf, params:u64) -> u64:
    param = child(w, params)
    reads = 0
    muts = 0
    code = 0
    while param != 18446744073709551615:
        code = mp_type(w, param)
        if code == 6:
            reads = reads + 1
        else:
            if code == 7:
                muts = muts + 1
            else:
                if code < 1 or code > 5:
                    return 0
        param = next_node(w, param)
    if reads > 1 or muts > 2:
        return 0
    return 1
'''
    constants = {'K_' + name: 1 << i for i, name in enumerate(old_frontend.KEYS)}
    constants['MAGIC'] = MAGIC
    values = dict(old_frontend.LITERALS, input_schema=INPUT_SCHEMA, readbuf='readbuf')
    literals = {'L_' + name: old_frontend.frontend.packed(value) for name, value in values.items()}

    class Expand(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            args = []
            for arg in node.args:
                if isinstance(arg, ast.Name) and arg.id in literals:
                    args.extend(ast.Constant(value) for value in literals[arg.id])
                else:
                    args.append(arg)
            node.args = args
            return node

        def visit_Name(self, node):
            if node.id in constants:
                return ast.Constant(constants[node.id])
            return node

    own = Expand().visit(ast.parse(source))
    key = ['def key_id(w:mutbuf, node:u64) -> u64:',
           '    start = get(w, 64 + node * 56 + 40)',
           '    size = get(w, 64 + node * 56 + 48)']
    for i, name in enumerate(old_frontend.KEYS):
        args = ', '.join(map(str, old_frontend.frontend.packed(name)))
        key += ['    if same(w, start, size, ' + args + ') == 1:', '        return ' + str(1 << i)]
    key += ['    return 0']
    nodes = [*own.body, *old_frontend.legacy._renderer_nodes(), *ast.parse('\n'.join(key)).body]
    if nodes[0].name != 'pack_module' or len({node.name for node in nodes}) != len(nodes):
        raise ValueError('duplicate or incorrect native frontend entry')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))) + '\n'


def linker_source_program():
    source = elf_linker.SOURCE
    for before, after in old_linker.PATCHES:
        source = old_linker._replace_once(source, before, after)
    source += '\n' + old_linker.BORROWED_METADATA
    source = old_linker._replace_once(source, '    if argc == 0 or argc > 16:\n', '    if argc != 3:\n')
    size = len(PUBLIC_PREFIX)
    check = ['def borrowed_entry_name(s:readbuf, at:u64, n:u64, argc:u64) -> u64:',
             f'    if argc != 3 or n <= {size} + 3 or n > {size} + 67:', '        return 0']
    for at in range(0, size, 8):
        piece = PUBLIC_PREFIX[at:at + 8]
        check += [f'    if uint(s, at + {at}, {len(piece)}) != {int.from_bytes(piece, "little")}:', '        return 0']
    check += [f'    if byte(s, at + {size}) != 48 or byte(s, at + {size + 1}) != 51 or byte(s, at + {size + 2}) != 46:',
              '        return 0', f'    i = {size + 3}', '    while i < n:', '        c = byte(s, at + i)',
              '        valid = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95',
              f'        if i > {size + 3}:', '            valid = valid or (c >= 48 and c <= 57)',
              '        if valid == False:', '            return 0', '        i = i + 1', '    return 1']
    source = prior._replace_definition(source, 'borrowed_entry_name', '\n'.join(check))
    source = old_linker._replace_once(source, '    put(o, at + 8, 3)', '    put(o, at + 8, 5)')
    source = old_linker._replace_once(source, '    put(o, at + 80, 1)', '    put(o, at + 80, 3)')
    source = old_linker._replace_once(source, '        if i < get(w, 96):\n'
                                     '            code = 1\n'
                                     '            if i == 0:\n'
                                     '                code = 7',
                                     '        if i == 0:\n'
                                     '            code = 6\n'
                                     '        if i == 1 or i == 2:\n'
                                     '            code = 7')
    for name, value in (('ABI_MAGIC', ABI_MAGIC), ('ELF_FLAGS', ELF_FLAGS), ('MAGIC', LINK_MAGIC)):
        source = source.replace(name, str(value))
    return source


def main():
    reports = []
    for name, source, builder in (
            ('compiler_module_v5_frontend', frontend_source_program(), Builder),
            ('compiler_module_v5_linker', linker_source_program(), elf_linker.LinkerBuilder)):
        after, before, names = authored_document(source, name, builder)
        text = render_assembly(after).encode()
        (HERE / (name + '.hepta')).write_bytes(text)
        (HERE / (name + '.core.json')).write_text(json.dumps(after, indent=2) + '\n')
        (HERE / (name + '.authoring.py')).write_text(source)
        reports.append({'owner': name, 'before': counts(before), 'after': counts(after),
                        'source_bytes': len(text), 'source_sha256': sha256(text).hexdigest(), 'functions': names})
    (HERE / 'transport_source_report.json').write_text(json.dumps(reports, indent=2) + '\n')
    print(json.dumps([{k: v for k, v in row.items() if k != 'functions'} for row in reports], indent=2))


if __name__ == '__main__':
    main()
