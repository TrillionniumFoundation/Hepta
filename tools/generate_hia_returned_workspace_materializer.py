"""HIA typed-workspace materialization from exact native policy replies.

This private stage is not an admission authority. The public byte bridge must
run both source-bound native policies on the facts from the same immutable raw
JSON, then supply their complete replies. Nominal and primitive checks follow.
No name lookup or JSON value graph is supplied by Python.
"""
import ast
import argparse
from pathlib import Path
from tools.generate_hia_returned_workspace_json import source_program as capture_source, KEYS
from tools.generate_hia_core_json_frontend import source_program as frontend_source, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

NONE=(1<<64)-1
TYPE_BASE=126<<20
GRAPH_BASE=127<<20
STATE_BYTES=128<<20
MATERIAL_MAGIC=int.from_bytes(b'HIAJTM01','little')
EXPORT_MAGIC=int.from_bytes(b'HIAJXP01','little')
MATERIAL_ERROR=0xfffffd00

MATERIAL=r'''
def materialize_json(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    status = widen(capture_json(s, o, w))
    if status >= 4294960000:
        return status
    if validate_replies(w) == 0:
        return MATERIAL_ERROR
    replace_types(w)
    link_names(w)
    put(w, 48, 0)
    put(w, 56, 64)
    emit(o, w, L_functions)
    i = 0
    while i < mget(w, 40):
        if i != 0:
            append_byte(o, w, 44)
        render_fragment(s, o, w, get(w, mget(w, 152) + i * 32))
        i = i + 1
    emit(o, w, L_module_schema_types)
    i = 0
    while i < mget(w, 8):
        if i != 0:
            append_byte(o, w, 44)
        render_fragment(s, o, w, get(w, mget(w, 144) + i * 8))
        i = i + 1
    emit(o, w, L_close)
    if get(w, 48) != 0:
        return get(w, 48)
    extent = get(w, 56) - 64
    if extent > 8388608:
        return 4294967294
    selector = export_selector(o, w, extent + 64)
    if selector == NONE:
        return 4294967294
    i = 0
    while i < 64:
        store(o, i, 0)
        i = i + 1
    put(o, 0, MATERIAL_MAGIC)
    put(o, 8, extent)
    put(o, 16, selector)
    return 64 + extent + selector

def validate_replies(w:mutbuf) -> u64:
    nm = mget(w, 0)
    nt = mget(w, 8)
    ni = mget(w, 16)
    nr = mget(w, 32)
    nf = mget(w, 40)
    ne = mget(w, 48)
    nd = mget(w, 56)
    nc = mget(w, 72)
    if get(w, 134217712) != 80 + 8 * (nm + nt + ni + nr + ne):
        return 0
    if get(w, 134217720) != 64 + 8 * (nm + nd + nc + ne):
        return 0
    expected_type_result = TYPE_RESULT
    if mget(w, 200) == 2:
        expected_type_result = NESTED_TYPE_RESULT
    if mget(w, 200) == 4:
        expected_type_result = RETURNED_TYPE_RESULT
    if tr(w, 0) != expected_type_result or gr(w, 0) != GRAPH_RESULT:
        return 0
    i = 0
    while i < 7:
        if tr(w, 8 + i * 8) != mget(w, i * 8):
            return 0
        i = i + 1
    if tr(w, 72) != 0 or tr(w, 64) >= nm:
        return 0
    if gr(w, 8) != nm or gr(w, 16) != nf or gr(w, 24) != nd:
        return 0
    if gr(w, 32) != nc or gr(w, 40) != ne or gr(w, 56) != 0:
        return 0
    if gr(w, 48) != tr(w, 64):
        return 0
    if permutation(w, TYPE_BASE + 80, nm) == 0:
        return 0
    if permutation(w, GRAPH_BASE + 64, nm) == 0:
        return 0
    i = 0
    while i < nt:
        if tr(w, 80 + (nm + i) * 8) != 4096 + i:
            return 0
        i = i + 1
    i = 0
    while i < ni:
        identity = tr(w, 80 + (nm + nt + i) * 8)
        if identity < 4096 or identity >= 4096 + nt:
            return 0
        i = i + 1
    i = 0
    primitive_limit = 12
    if mget(w, 200) == 4:
        primitive_limit = 15
    while i < nr:
        identity = tr(w, 80 + (nm + nt + ni + i) * 8)
        if identity < 1 or (identity > primitive_limit and identity < 4096) or identity >= 4096 + nt:
            return 0
        i = i + 1
    i = 0
    while i < nd + nc:
        if gr(w, 64 + (nm + i) * 8) >= nf:
            return 0
        i = i + 1
    i = 0
    while i < nf:
        put(w, mget(w, 152) + i * 32 + 24, 0)
        i = i + 1
    i = 0
    while i < ne:
        target = tr(w, 80 + (nm + nt + ni + nr + i) * 8)
        if target != gr(w, 64 + (nm + nd + nc + i) * 8):
            return 0
        if target != NONE:
            if target >= nf:
                return 0
            put(w, mget(w, 152) + target * 32 + 24, 1)
        i = i + 1
    return 1

def permutation(w:mutbuf, start:u64, size:u64) -> u64:
    seen = mget(w, 192)
    i = 0
    while i < size:
        put(w, seen + i * 8, 0)
        i = i + 1
    i = 0
    while i < size:
        value = get(w, start + i * 8)
        if value >= size:
            return 0
        if get(w, seen + value * 8) != 0:
            return 0
        put(w, seen + value * 8, 1)
        i = i + 1
    return 1

def replace_types(w:mutbuf) -> u64:
    i = 0
    while i < mget(w, 8):
        start = mget(w, 168) + i * 16
        size = make_name(w, start, 116, i)
        node = field(w, get(w, mget(w, 144) + i * 8), K_name)
        rename(w, node, start, size)
        i = i + 1
    i = 0
    primitive_limit = 12
    if mget(w, 200) == 4:
        primitive_limit = 15
    while i < primitive_limit:
        scalar_name(w, i + 1)
        i = i + 1
    i = 0
    offset = 80 + 8 * (mget(w, 0) + mget(w, 8) + mget(w, 16))
    while i < mget(w, 32):
        identity = tr(w, offset + i * 8)
        node = get(w, mget(w, 136) + i * 8)
        if identity < 4096:
            size = scalar_name(w, identity)
            start = mget(w, 184) + (identity - 1) * 8
        else:
            start = mget(w, 168) + (identity - 4096) * 16
            size = make_name(w, start, 116, identity - 4096)
        rename(w, node, start, size)
        i = i + 1
    return 0

def link_names(w:mutbuf) -> u64:
    fi = 0
    table = mget(w, 152)
    while fi < mget(w, 40):
        node = field(w, get(w, table + fi * 32), K_name)
        start = get(w, 64 + node * 56 + 24)
        size = count(w, node)
        if get(w, table + fi * 32 + 24) == 0:
            start = mget(w, 176) + fi * 16
            suffix = fi
            size = make_name(w, start, 102, suffix)
            while name_used(w, start, size, fi) != 0:
                suffix = suffix + 1
                size = make_name(w, start, 102, suffix)
        put(w, table + fi * 32 + 8, start)
        put(w, table + fi * 32 + 16, size)
        fi = fi + 1
    fi = 0
    while fi < mget(w, 40):
        node = field(w, get(w, table + fi * 32), K_name)
        rename(w, node, get(w, table + fi * 32 + 8), get(w, table + fi * 32 + 16))
        fi = fi + 1
    i = 0
    while i < mget(w, 72):
        target = gr(w, 64 + 8 * (mget(w, 0) + mget(w, 56) + i))
        rename(w, get(w, mget(w, 160) + i * 8),
               get(w, table + target * 32 + 8), get(w, table + target * 32 + 16))
        i = i + 1
    return 0

def name_used(w:mutbuf, start:u64, size:u64, fi:u64) -> u64:
    table = mget(w, 152)
    j = 0
    while j < mget(w, 40):
        if get(w, table + j * 32 + 24) != 0:
            node = field(w, get(w, table + j * 32), K_name)
            if bytes_equal(w, start, size, get(w, 64 + node * 56 + 24), count(w, node)) != 0:
                return 1
        if j < fi:
            if bytes_equal(w, start, size, get(w, table + j * 32 + 8), get(w, table + j * 32 + 16)) != 0:
                return 1
        j = j + 1
    return 0

def bytes_equal(w:mutbuf, a:u64, na:u64, b:u64, nb:u64) -> u64:
    if na != nb:
        return 0
    i = 0
    while i < na:
        if byte(w, a + i) != byte(w, b + i):
            return 0
        i = i + 1
    return 1

def make_name(w:mutbuf, start:u64, prefix:u64, suffix:u64) -> u64:
    store(w, start, prefix)
    divisor = 1000
    size = 1
    while divisor != 0:
        digit = 0
        while suffix >= divisor:
            suffix = suffix - divisor
            digit = digit + 1
        if digit != 0 or size != 1 or divisor == 1:
            store(w, start + size, 48 + digit)
            size = size + 1
        if divisor == 1:
            divisor = 0
        elif divisor == 10:
            divisor = 1
        elif divisor == 100:
            divisor = 10
        else:
            divisor = 100
    return size

def rename(w:mutbuf, node:u64, start:u64, size:u64) -> u64:
    put(w, 64 + node * 56 + 24, start)
    put(w, 64 + node * 56 + 32, size)
    return 0

def export_selector(o:mutbuf, w:mutbuf, at:u64) -> u64:
    count = 0
    names = 0
    i = 0
    offset = 80 + 8 * (mget(w, 0) + mget(w, 8) + mget(w, 16) + mget(w, 32))
    while i < mget(w, 48):
        target = tr(w, offset + i * 8)
        if target != NONE:
            count = count + 1
            names = names + get(w, mget(w, 152) + target * 32 + 16)
        i = i + 1
    size = 32 + count * 16 + names
    if at > length(o) or size > length(o) - at:
        return NONE
    put(o, at, EXPORT_MAGIC)
    put(o, at + 8, count)
    put(o, at + 16, names)
    put(o, at + 24, 0)
    i = 0
    index = 0
    cursor = 0
    while i < mget(w, 48):
        target = tr(w, offset + i * 8)
        if target != NONE:
            source = get(w, mget(w, 152) + target * 32 + 8)
            extent = get(w, mget(w, 152) + target * 32 + 16)
            put(o, at + 32 + index * 16, cursor)
            put(o, at + 40 + index * 16, extent)
            copy_region(o, at + 32 + count * 16 + cursor, w, source, extent)
            index = index + 1
            cursor = cursor + extent
        i = i + 1
    return size

def tr(w:mutbuf, at:u64) -> u64:
    return get(w, TYPE_BASE + at)

def gr(w:mutbuf, at:u64) -> u64:
    return get(w, GRAPH_BASE + at)

def append_byte(o:mutbuf, w:mutbuf, value:u64) -> u64:
    at = get(w, 56)
    if at >= length(o):
        put(w, 48, 4294967294)
    else:
        store(o, at, value)
        put(w, 56, at + 1)
    return 0
'''

def source_program():
    original=ast.parse(frontend_source()).body
    helper_names={'emit','render_fragment','append_string','hex_digit','key_less','sort_object'}
    helpers=[node for node in original if node.name in helper_names]
    scalar=['def scalar_name(w:mutbuf, identity:u64) -> u64:',
            '    start = mget(w, 184) + (identity - 1) * 8']
    for i,name in enumerate(('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize','bool','unit',
                             'buffer','readbuf','mutbuf'),1):
        scalar += ['    if identity == '+str(i)+':',
                   '        put(w, start, '+str(int.from_bytes(name.encode(),'little'))+')',
                   '        return '+str(len(name))]
    scalar += ['    return 0']
    constants={'NONE':NONE,'TYPE_BASE':TYPE_BASE,'GRAPH_BASE':GRAPH_BASE,
               'TYPE_RESULT':int.from_bytes(b'HIATYR02','little'),
               'NESTED_TYPE_RESULT':int.from_bytes(b'HIATYR03','little'),
               'RETURNED_TYPE_RESULT':int.from_bytes(b'HIATYR05','little'),
               'GRAPH_RESULT':int.from_bytes(b'HIAMOR01','little'),
               'MATERIAL_MAGIC':MATERIAL_MAGIC,'EXPORT_MAGIC':EXPORT_MAGIC,
               'MATERIAL_ERROR':MATERIAL_ERROR}
    literals={'L_functions':'{"functions":[',
              'L_module_schema_types':'],"module":"typed_workspace","schema":"hepta.hia.composite.v4","types":[',
              'L_close':']}'}
    class Substitute(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id.startswith('K_') and node.id[2:] in KEYS:
                return ast.Constant(1<<KEYS.index(node.id[2:]))
            if node.id in constants:return ast.Constant(constants[node.id])
            return node
        def visit_Expr(self,node):
            if isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='emit':
                label=node.value.args[-1]
                if isinstance(label,ast.Name) and label.id in literals:
                    value=literals[label.id]
                    return [ast.Expr(ast.Call(ast.Name('emit',ast.Load()),
                        [ast.Name('o',ast.Load()),ast.Name('w',ast.Load()),
                         *[ast.Constant(x) for x in packed(value[i:i+24])]],[]))
                        for i in range(0,len(value),24)]
            return self.generic_visit(node)
    body=Substitute().visit(ast.parse(MATERIAL)).body
    body += ast.parse(capture_source()).body + helpers + ast.parse('\n'.join(scalar)).body
    assert len({node.name for node in body})==len(body)
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])))

def document():
    nodes=ast.parse(source_program()).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
            'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'returned_workspace_materializer','functions':functions})

if __name__=='__main__':
    from hepta.hia_agent_assembly import render_assembly
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();raw=render_assembly(document()).encode()
    with a.output.open('xb') as f:f.write(raw)
    print(a.output,len(raw))
