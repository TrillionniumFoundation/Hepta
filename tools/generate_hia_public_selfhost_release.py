"""Author the native release member for the complete public selfhost container.

The existing two-window component packer remains unchanged.  This separate
release packer consumes the ordinary member builder's three compiled images
and emits exactly the same ELF.  Its image and compiler workspaces keep the
existing one-MiB bounds; only this already two-MiB container has that output
extent in the ordinary source builder's established transport.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_public_selfhost_cli as component
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE = 'examples/hia_bootstrap/core_public_release_packer.hepta'
MEMBER = 'examples/hia_bootstrap/source_filter_member.hepta'
RECIPE = 'examples/hia_bootstrap/release_member_sources.tsv'
MAGIC = int.from_bytes(b'HIAPDR01', 'little')
FRONTEND_ROLE = 35
COMPILER_ROLE = 22
RECIPE_ROW = ('hia-public-selfhost\tcore_public_release_packer.hepta'
    '\thia-public-selfhost.hepta=core_admission.hepta'
    '\tcore_public_json_frontend.hepta=core_public_json_frontend.hepta'
    '\tselfhost.hepta=selfhost.hepta\n')


def source_program():
    prefix, calls = component.template()
    text = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > {32 + 3 * component.CAPACITY}:
        return 4294967295
    if read_word(s, 0) != {MAGIC}:
        return 4294967295
    admission = read_word(s, 8)
    frontend = read_word(s, 16)
    compiler = read_word(s, 24)
    if admission == 0 or frontend == 0 or compiler == 0:
        return 4294967295
    if admission > {component.CAPACITY} or frontend > {component.CAPACITY} or compiler > {component.CAPACITY}:
        return 4294967295
    if length(s) != 32 + admission + frontend + compiler:
        return 4294967295
    size = {len(prefix)} + admission + frontend + compiler
    if size > {component.CONTAINER_CAPACITY} or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at + 8]
        if len(chunk) == 8:
            text += f'    put_word(o, {at}, {int.from_bytes(chunk, "little")})\n'
        else:
            for offset, value in enumerate(chunk):
                text += f'    store(o, {at + offset}, {value})\n'
    text += '    put_word(o, 96, size)\n    put_word(o, 104, size)\n'
    for row in calls:
        extra = {'admission': '', 'frontend': ' + admission',
                 'compiler': ' + admission + frontend'}[row['role']]
        text += f'    put_four(o, {row["offset"]}, {len(prefix) - row["offset"] - 4}{extra})\n'
    text += f'''    i = 32
    while i < length(s):
        store(o, {len(prefix)} + i - 32, byte(s, i))
        i = i + 1
    return size

def read_word(s:readbuf, at:u64) -> u64:
    result = 0
    i = 0
    while i < 8:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''
    return text


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args],
                  node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(v) for v in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'core_public_release_packer', 'functions': functions})


def _exact(raw, before, after):
    if raw.count(before) != 1 or after in raw:
        raise ValueError('public release member predecessor differs')
    return raw.replace(before, after)


def _literal_arguments(label, value):
    raw = value.encode('ascii')
    if len(raw) > 56:
        raise ValueError('member name exceeds the existing literal domain')
    words = [len(raw)] + [int.from_bytes(raw[i:i + 8], 'little')
                          for i in range(0, 56, 8)]
    lines = ''.join(f'  {label}_{i}:u64 = const() {{"value":{word}}}\n'
                    for i, word in enumerate(words))
    return lines, ','.join(f'{label}_{i}' for i in range(8))


def _public_roles():
    text = ('fn public_release_member_role(s0:readbuf,n0:u64,z0:u64,b0:u64,e0:u64)'
        ' -> (u64) effects(read,write,trap) entry(primary)\n')
    for index, (name, module, role) in enumerate((
        ('hia-public-selfhost.hepta', 'core_admission', MAGIC),
        ('core_public_json_frontend.hepta', 'core_public_json_frontend', FRONTEND_ROLE))):
        tag = 'primary' if index == 0 else 'frontend'
        next_tag = 'frontend' if index == 0 else 'unknown'
        text += f'block {tag}(s{index}:readbuf,n{index}:u64,z{index}:u64,b{index}:u64,e{index}:u64)\n'
        constants, arguments = _literal_arguments('name' + str(index), name)
        text += constants
        text += (f'  named{index}:bool = call(s{index},n{index},z{index},{arguments}) '
                 '{"function":"is_name"}\n')
        text += (f'  branch named{index} declared{index}(s{index},b{index},e{index}) '
            + (f'{next_tag}(s{index},n{index},z{index},b{index},e{index})\n'
               if index == 0 else 'unknown()\n'))
        text += f'block declared{index}(d{index}:readbuf,a{index}:u64,x{index}:u64)\n'
        constants, arguments = _literal_arguments('module' + str(index), module)
        text += constants
        text += (f'  module{index}:bool = call(d{index},a{index},x{index},{arguments}) '
                 '{"function":"is_module"}\n')
        text += (f'  accepted{index}:u64 = const() {{"value":{role}}}\n'
                 f'  absent{index}:u64 = const() {{"value":0}}\n'
                 f'  result{index}:u64 = select(module{index},accepted{index},absent{index})\n'
                 f'  ret(result{index})\n')
    return text + 'block unknown()\n  missing:u64 = const() {"value":0}\n  ret(missing)\nend\n'


def member_successor(raw):
    text = raw.decode('ascii')
    text = _exact(text, 'fn member_role(', 'fn retained_public_member_role(')
    before = '  v362:u64 = select(job_submit_selected,job_launch_ceiling,job_cancel_limit)\n'
    after = ('  public_retained_limit:u64 = select(job_submit_selected,job_launch_ceiling,job_cancel_limit)\n'
        f'  public_container_role:u64 = const() {{"value":{MAGIC}}}\n'
        '  public_container_selected:bool = compare.eq(v350,public_container_role)\n'
        f'  public_container_limit:u64 = const() {{"value":{component.CONTAINER_CAPACITY}}}\n'
        '  v362:u64 = select(public_container_selected,public_container_limit,public_retained_limit)\n')
    text = _exact(text, before, after)
    before = '  ret(with_job_submit)\n'
    after = (f'  public_role:u64 = const() {{"value":{MAGIC}}}\n'
        '  public_selected:bool = compare.eq(mode,public_role)\n'
        f'  public_companions:u64 = const() {{"value":{FRONTEND_ROLE | COMPILER_ROLE << 8}}}\n'
        '  all_companions:u64 = select(public_selected,public_companions,with_job_submit)\n'
        '  ret(all_companions)\n')
    text = _exact(text, before, after)
    wrapper = '''fn member_role(s:readbuf,n:u64,nz:u64,b:u64,bz:u64) -> (u64) effects(read,write,trap) entry(public)
block public(s:readbuf,n:u64,nz:u64,b:u64,bz:u64)
  selected:u64 = call(s,n,nz,b,bz) {"function":"public_release_member_role"}
  zero:u64 = const() {"value":0}
  found:bool = compare.ne(selected,zero)
  branch found known(selected) retained(s,n,nz,b,bz)
block known(value:u64)
  ret(value)
block retained(rs:readbuf,rn:u64,rnz:u64,rb:u64,rbz:u64)
  previous:u64 = call(rs,rn,rnz,rb,rbz) {"function":"retained_public_member_role"}
  ret(previous)
end
'''
    return (text + wrapper + _public_roles()).encode('ascii')


def recipe_successor(raw):
    text = raw.decode('ascii')
    lines = text.splitlines()
    if not text.endswith('\n') or not lines:
        raise ValueError('public release recipe predecessor differs')
    if lines[0] != f'members\t{len(lines) - 1}':
        raise ValueError('public release recipe count differs')
    names = [line.split('\t', 1)[0] for line in lines[1:]]
    if any(not name for name in names) or len(names) != len(set(names)):
        raise ValueError('public release recipe names differ')
    if 'hia-public-selfhost' in names:
        raise ValueError('public release recipe is already registered')
    return (f'members\t{len(lines)}\n' + '\n'.join(lines[1:]) + '\n'
            + RECIPE_ROW).encode('ascii')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--register-member', action='store_true')
    args = parser.parse_args()
    raw = render_assembly(document()).encode()
    (ROOT / SOURCE).write_bytes(raw)
    if args.register_member:
        member = ROOT / MEMBER
        member.write_bytes(member_successor(member.read_bytes()))
        recipe = ROOT / RECIPE
        recipe.write_bytes(recipe_successor(recipe.read_bytes()))
    print(SOURCE, len(raw))


if __name__ == '__main__':
    main()
