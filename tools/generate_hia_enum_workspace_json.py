"""Native raw JSON capture for the separate record/enum workspace v7.

This is an authoring aid. Its emitted HIA owns the JSON grammar, complete
occurrence capture and both fact encodings. No Python resolver is part of the
runtime protocol. Existing typed and function policy images remain mandatory.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path

from tools.generate_hia_core_json_frontend import source_program as frontend_source, packed
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

NONE = (1 << 64) - 1
WIRE_LIMIT = 8 << 20
STATE_BYTES = 128 << 20
OUTPUT_BYTES = (16 << 20) + 4096
FRAME_MAGIC = int.from_bytes(b'HIAJTF01', 'little')
TYPE_MAGIC = int.from_bytes(b'HIATYP02', 'little')
NESTED_TYPE_MAGIC = int.from_bytes(b'HIATYP03', 'little')
ENUM_TYPE_MAGIC = int.from_bytes(b'HIATYP07', 'little')
GRAPH_MAGIC = int.from_bytes(b'HIAMOD01', 'little')
FRAMING_ERROR = 0xfffffe00
KEYS = ('schema','entry','modules','core','imports','exports','module',
        'functions','blocks','ops','op','attrs','function','name','alias','symbol',
        'types','type_imports','type_exports','params','kind','fields','type',
        'returns','out','variants')
# Arena header 0 points to a 512-byte private descriptor after the decoded
# JSON arena. Node records/decoded UTF-8 bytes keep their original positions.
# Frozen counts [nm,nt,ni,nx,nr,nf,ne,nd,nfield,ncall,type_names,graph_names].
# +96 mode; +104 type facts; +112 type bytes; +120 graph facts; +128 graph bytes.
# +136 ref-node table; +144 declaration-node table; +152 function table(4 words).
# +160 call-node table; +168 type names; +176 function names; +184 scalar names.
# +192 permutation scratch; +200 workspace version (this separate v7 owner requires 7).
# Counters for the two identical capture walks +256.

CAPTURE = r'''
def capture_json(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > 8388608 or length(o) < 16781312 or length(w) < 134217728:
        return 4294967294
    put(o, 48, 1048576)
    put(o, 56, 128)
    decoded = widen(decode_json(s, w, o))
    if decoded >= 4294967292:
        return decoded
    meta = (decoded + 7) & 18446744073709551608
    if meta + 512 >= 100663296:
        return 4294967294
    i = 0
    while i < 512:
        store(w, meta + i, 0)
        i = i + 1
    put(w, 0, meta)
    status = capture_walk(w)
    if status != 0:
        return status
    i = 0
    while i < 12:
        mput(w, i * 8, counter(w, i))
        cput(w, i, 0)
        i = i + 1
    if mget(w, 40) == 0:
        return FRAMING_ERROR
    status = fact_layout(w)
    if status != 0:
        return status
    mput(w, 96, 1)
    status = capture_walk(w)
    if status != 0:
        return status
    i = 0
    while i < 12:
        if counter(w, i) != mget(w, i * 8):
            return FRAMING_ERROR
        i = i + 1
    type_size = mget(w, 112)
    graph_size = mget(w, 128)
    total = 64 + type_size + graph_size
    if total > length(o):
        return 4294967294
    i = 0
    while i < 64:
        store(o, i, 0)
        i = i + 1
    put(o, 0, FRAME_MAGIC)
    put(o, 8, type_size)
    put(o, 16, graph_size)
    copy_region(o, 64, w, mget(w, 104), type_size)
    copy_region(o, 64 + type_size, w, mget(w, 120), graph_size)
    return total

def capture_walk(w:mutbuf) -> u64:
    if shape(w, 0, K_schema | K_entry | K_modules) == 0:
        return FRAMING_ERROR
    version = 0
    if is_enum_workspace(w, field(w, 0, K_schema)) != 0:
        version = 7
    if version == 0:
        return FRAMING_ERROR
    mput(w, 200, version)
    modules = field(w, 0, K_modules)
    if array(w, modules, 1024) == 0 or count(w, modules) == 0:
        return FRAMING_ERROR
    cput(w, 0, count(w, modules))
    if capture_name(w, 0, mget(w, 104) + 88, field(w, 0, K_entry)) == NONE:
        return FRAMING_ERROR
    if capture_name(w, 1, mget(w, 120) + 56, field(w, 0, K_entry)) == NONE:
        return FRAMING_ERROR
    mi = 0
    module = child(w, modules)
    while module != NONE:
        status = capture_declarations(w, module, mi)
        if status != 0:
            return status
        mi = mi + 1
        module = next_node(w, module)
    mi = 0
    module = child(w, modules)
    while module != NONE:
        status = capture_functions(w, module, mi)
        if status != 0:
            return status
        mi = mi + 1
        module = next_node(w, module)
    return 0

def capture_declarations(w:mutbuf, module:u64, mi:u64) -> u64:
    if shape(w, module, K_core | K_imports | K_exports | K_type_imports | K_type_exports) == 0:
        return FRAMING_ERROR
    core = field(w, module, K_core)
    if shape(w, core, K_schema | K_module | K_types | K_functions) == 0:
        return FRAMING_ERROR
    if is_composite(w, field(w, core, K_schema)) == 0:
        return FRAMING_ERROR
    if capture_name(w, 0, type_at(w, 0, mi), field(w, core, K_module)) == NONE:
        return FRAMING_ERROR
    types = field(w, core, K_types)
    functions = field(w, core, K_functions)
    if array(w, types, 128) == 0 or array(w, functions, 128) == 0:
        return FRAMING_ERROR
    item = child(w, types)
    while item != NONE:
        if counter(w, 1) >= 128:
            return FRAMING_ERROR
        ti = counter(w, 1)
        cput(w, 1, ti + 1)
        status = capture_type(w, item, mi, ti)
        if status != 0:
            return status
        item = next_node(w, item)
    items = field(w, module, K_type_imports)
    if array(w, items, 4096) == 0:
        return FRAMING_ERROR
    item = child(w, items)
    while item != NONE:
        if counter(w, 2) >= 4096 or shape(w, item, K_alias | K_module | K_symbol) == 0:
            return FRAMING_ERROR
        at = type_at(w, 2, counter(w, 2))
        cput(w, 2, counter(w, 2) + 1)
        fput(w, at, mi)
        if capture_name(w, 0, at + 8, field(w, item, K_alias)) == NONE:
            return FRAMING_ERROR
        if capture_name(w, 0, at + 24, field(w, item, K_module)) == NONE:
            return FRAMING_ERROR
        if capture_name(w, 0, at + 40, field(w, item, K_symbol)) == NONE:
            return FRAMING_ERROR
        item = next_node(w, item)
    items = field(w, module, K_type_exports)
    if array(w, items, 128) == 0:
        return FRAMING_ERROR
    item = child(w, items)
    while item != NONE:
        if counter(w, 3) >= 128:
            return FRAMING_ERROR
        at = type_at(w, 3, counter(w, 3))
        cput(w, 3, counter(w, 3) + 1)
        fput(w, at, mi)
        if capture_name(w, 0, at + 8, item) == NONE:
            return FRAMING_ERROR
        item = next_node(w, item)
    return 0

def capture_type(w:mutbuf, item:u64, mi:u64, ti:u64) -> u64:
    is_enum = is_enum_kind(w, field(w, item, K_kind))
    if is_enum != 0:
        if shape(w, item, K_name | K_params | K_kind | K_variants) == 0:
            return FRAMING_ERROR
    else:
        if is_record_kind(w, field(w, item, K_kind)) == 0:
            return FRAMING_ERROR
        if shape(w, item, K_name | K_params | K_kind | K_fields) == 0:
            return FRAMING_ERROR
    if array(w, field(w, item, K_params), 0) == 0:
        return FRAMING_ERROR
    at = type_at(w, 1, ti)
    fput(w, at, mi)
    if capture_name(w, 0, at + 8, field(w, item, K_name)) == NONE:
        return FRAMING_ERROR
    if capture_name(w, 0, at + 24, field(w, item, K_kind)) == NONE:
        return FRAMING_ERROR
    first_field = counter(w, 8)
    fput(w, at + 40, first_field)
    if mget(w, 96) != 0:
        put(w, mget(w, 144) + ti * 8, item)
    if is_enum != 0:
        variants = field(w, item, K_variants)
        if array(w, variants, 32) == 0 or count(w, variants) == 0:
            return FRAMING_ERROR
        variant = child(w, variants)
        while variant != NONE:
            if shape(w, variant, K_name | K_fields) == 0:
                return FRAMING_ERROR
            if kind(w, field(w, variant, K_name)) != 4:
                return FRAMING_ERROR
            status = capture_fields(w, field(w, variant, K_fields), mi, ti)
            if status != 0:
                return status
            if counter(w, 8) - first_field > 16:
                return FRAMING_ERROR
            variant = next_node(w, variant)
    else:
        status = capture_fields(w, field(w, item, K_fields), mi, ti)
        if status != 0:
            return status
    fput(w, at + 48, counter(w, 8) - first_field)
    return 0

def capture_fields(w:mutbuf, fields:u64, mi:u64, ti:u64) -> u64:
    if array(w, fields, 16) == 0:
        return FRAMING_ERROR
    member = child(w, fields)
    while member != NONE:
        if counter(w, 8) >= 2048 or shape(w, member, K_name | K_type) == 0:
            return FRAMING_ERROR
        at = type_at(w, 8, counter(w, 8))
        cput(w, 8, counter(w, 8) + 1)
        fput(w, at, ti)
        if capture_name(w, 0, at + 8, field(w, member, K_name)) == NONE:
            return FRAMING_ERROR
        ri = capture_reference(w, mi, field(w, member, K_type))
        if ri == NONE:
            return FRAMING_ERROR
        fput(w, at + 24, ri)
        member = next_node(w, member)
    return 0

def capture_functions(w:mutbuf, module:u64, mi:u64) -> u64:
    core = field(w, module, K_core)
    functions = field(w, core, K_functions)
    at = graph_at(w, 0, mi)
    if capture_name(w, 1, at, field(w, core, K_module)) == NONE:
        return FRAMING_ERROR
    fput(w, at + 16, counter(w, 5))
    fput(w, at + 24, count(w, functions))
    fn = child(w, functions)
    while fn != NONE:
        if counter(w, 5) >= 128 or kind(w, fn) != 6:
            return FRAMING_ERROR
        fi = counter(w, 5)
        cput(w, 5, fi + 1)
        status = capture_function(w, fn, mi, fi)
        if status != 0:
            return status
        fn = next_node(w, fn)
    items = field(w, module, K_imports)
    if array(w, items, 4096) == 0:
        return FRAMING_ERROR
    item = child(w, items)
    while item != NONE:
        if counter(w, 7) >= 4096 or shape(w, item, K_alias | K_module | K_symbol) == 0:
            return FRAMING_ERROR
        di = counter(w, 7)
        cput(w, 7, di + 1)
        at = graph_at(w, 2, di)
        fput(w, at, mi)
        if capture_name(w, 1, at + 8, field(w, item, K_alias)) == NONE:
            return FRAMING_ERROR
        if capture_name(w, 1, at + 24, field(w, item, K_module)) == NONE:
            return FRAMING_ERROR
        if capture_name(w, 1, at + 40, field(w, item, K_symbol)) == NONE:
            return FRAMING_ERROR
        at = type_at(w, 7, di)
        fput(w, at, mi)
        if capture_name(w, 0, at + 8, field(w, item, K_module)) == NONE:
            return FRAMING_ERROR
        item = next_node(w, item)
    items = field(w, module, K_exports)
    if array(w, items, 128) == 0:
        return FRAMING_ERROR
    item = child(w, items)
    while item != NONE:
        if counter(w, 6) >= 128:
            return FRAMING_ERROR
        ei = counter(w, 6)
        cput(w, 6, ei + 1)
        at = type_at(w, 6, ei)
        fput(w, at, mi)
        if capture_name(w, 0, at + 8, item) == NONE:
            return FRAMING_ERROR
        at = graph_at(w, 4, ei)
        fput(w, at, mi)
        if capture_name(w, 1, at + 8, item) == NONE:
            return FRAMING_ERROR
        item = next_node(w, item)
    return 0

def capture_function(w:mutbuf, fn:u64, mi:u64, fi:u64) -> u64:
    at = graph_at(w, 1, fi)
    fput(w, at, mi)
    if capture_name(w, 1, at + 8, field(w, fn, K_name)) == NONE:
        return FRAMING_ERROR
    fput(w, at + 24, 0)
    if mget(w, 96) != 0:
        put(w, mget(w, 152) + fi * 32, fn)
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    blocks = field(w, fn, K_blocks)
    if array(w, params, 16) == 0 or array(w, returns, 6) == 0 or array(w, blocks, 1536) == 0:
        return FRAMING_ERROR
    at = type_at(w, 5, fi)
    fput(w, at, mi)
    fput(w, at + 24, counter(w, 4))
    fput(w, at + 32, count(w, params))
    if capture_parameters(w, params, mi) == 0:
        return FRAMING_ERROR
    fput(w, at + 40, counter(w, 4))
    fput(w, at + 48, count(w, returns))
    item = child(w, returns)
    while item != NONE:
        if capture_reference(w, mi, item) == NONE:
            return FRAMING_ERROR
        item = next_node(w, item)
    # Preserve the original typed fact pool order: signature references precede
    # the function-name occurrence. Graph names have their separate pool.
    if capture_name(w, 0, at + 8, field(w, fn, K_name)) == NONE:
        return FRAMING_ERROR
    block = child(w, blocks)
    while block != NONE:
        if kind(w, block) != 6:
            return FRAMING_ERROR
        params = field(w, block, K_params)
        ops = field(w, block, K_ops)
        if array(w, params, 16) == 0 or array(w, ops, 8192) == 0:
            return FRAMING_ERROR
        if capture_parameters(w, params, mi) == 0:
            return FRAMING_ERROR
        op = child(w, ops)
        while op != NONE:
            if kind(w, op) != 6:
                return FRAMING_ERROR
            outputs = field(w, op, K_out)
            if array(w, outputs, 16) == 0 or capture_parameters(w, outputs, mi) == 0:
                return FRAMING_ERROR
            if is_call(w, field(w, op, K_op)) != 0:
                attrs = field(w, op, K_attrs)
                if kind(w, attrs) != 6 or counter(w, 9) >= 16384:
                    return FRAMING_ERROR
                ci = counter(w, 9)
                cput(w, 9, ci + 1)
                target = field(w, attrs, K_function)
                at = graph_at(w, 3, ci)
                fput(w, at, fi)
                if capture_name(w, 1, at + 8, target) == NONE:
                    return FRAMING_ERROR
                if mget(w, 96) != 0:
                    put(w, mget(w, 160) + ci * 8, target)
            op = next_node(w, op)
        block = next_node(w, block)
    return 0

def capture_parameters(w:mutbuf, params:u64, mi:u64) -> u64:
    item = child(w, params)
    while item != NONE:
        if shape(w, item, K_name | K_type) == 0:
            return 0
        if capture_reference(w, mi, field(w, item, K_type)) == NONE:
            return 0
        item = next_node(w, item)
    return 1

def capture_reference(w:mutbuf, mi:u64, node:u64) -> u64:
    index = counter(w, 4)
    if index >= 65536:
        return NONE
    cput(w, 4, index + 1)
    at = type_at(w, 4, index)
    fput(w, at, mi)
    if capture_name(w, 0, at + 8, node) == NONE:
        return NONE
    if mget(w, 96) != 0:
        put(w, mget(w, 136) + index * 8, node)
    return index

def capture_name(w:mutbuf, domain:u64, at:u64, node:u64) -> u64:
    if kind(w, node) != 4:
        return NONE
    size = count(w, node)
    cursor = counter(w, 10 + domain)
    if size > 8388608 - cursor:
        return NONE
    if mget(w, 96) != 0:
        base = type_at(w, 9, 0)
        if domain != 0:
            base = graph_at(w, 5, 0)
        start = get(w, 64 + node * 56 + 24)
        i = 0
        while i < size:
            store(w, base + cursor + i, byte(w, start + i))
            i = i + 1
        put(w, at, cursor)
        put(w, at + 8, size)
    cput(w, 10 + domain, cursor + size)
    return cursor

def fact_layout(w:mutbuf) -> u64:
    meta = get(w, 0)
    type_base = meta + 512
    mput(w, 104, type_base)
    type_size = type_at(w, 9, 0) - type_base + mget(w, 80)
    if type_size > 8388608:
        return FRAMING_ERROR
    mput(w, 112, type_size)
    graph_base = (type_base + type_size + 7) & 18446744073709551608
    mput(w, 120, graph_base)
    graph_size = graph_at(w, 5, 0) - graph_base + mget(w, 88)
    if graph_size > 8388608:
        return FRAMING_ERROR
    mput(w, 128, graph_size)
    base = (graph_base + graph_size + 7) & 18446744073709551608
    mput(w, 136, base)
    base = base + mget(w, 32) * 8
    mput(w, 144, base)
    base = base + mget(w, 8) * 8
    mput(w, 152, base)
    base = base + mget(w, 40) * 32
    mput(w, 160, base)
    base = base + mget(w, 72) * 8
    mput(w, 168, base)
    base = base + mget(w, 8) * 16
    mput(w, 176, base)
    base = base + mget(w, 40) * 16
    mput(w, 184, base)
    base = base + 128
    mput(w, 192, base)
    base = base + mget(w, 0) * 8
    if base > 100663296 or base > length(w):
        return 4294967294
    i = 0
    while i < 128:
        store(w, type_base + i, 0)
        i = i + 1
    put(w, type_base, TYPE_MAGIC)
    if mget(w, 200) == 2:
        put(w, type_base, NESTED_TYPE_MAGIC)
    if mget(w, 200) == 7:
        put(w, type_base, ENUM_TYPE_MAGIC)
    i = 0
    while i < 9:
        put(w, type_base + 8 + i * 8, mget(w, i * 8))
        i = i + 1
    put(w, type_base + 80, mget(w, 80))
    i = 0
    while i < 80:
        store(w, graph_base + i, 0)
        i = i + 1
    put(w, graph_base, GRAPH_MAGIC)
    put(w, graph_base + 8, mget(w, 0))
    put(w, graph_base + 16, mget(w, 40))
    put(w, graph_base + 24, mget(w, 56))
    put(w, graph_base + 32, mget(w, 72))
    put(w, graph_base + 40, mget(w, 48))
    put(w, graph_base + 48, mget(w, 88))
    return 0

def type_at(w:mutbuf, group:u64, index:u64) -> u64:
    base = mget(w, 104) + 128
    i = 0
    while i < group:
        base = base + mget(w, i * 8) * type_stride(i)
        i = i + 1
    return base + index * type_stride(group)

def type_stride(group:u64) -> u64:
    if group == 0:
        return 16
    if group == 1 or group == 2 or group == 5:
        return 56
    if group == 8:
        return 32
    return 24

def graph_at(w:mutbuf, group:u64, index:u64) -> u64:
    base = mget(w, 120) + 80
    if group > 0:
        base = base + mget(w, 0) * 32
    if group > 1:
        base = base + mget(w, 40) * 32
    if group > 2:
        base = base + mget(w, 56) * 56
    if group > 3:
        base = base + mget(w, 72) * 24
    if group > 4:
        base = base + mget(w, 48) * 24
    stride = 24
    if group < 2:
        stride = 32
    if group == 2:
        stride = 56
    return base + index * stride

def array(w:mutbuf, node:u64, maximum:u64) -> u64:
    return choose(kind(w, node) == 5 and count(w, node) <= maximum, 1, 0)

def mget(w:mutbuf, at:u64) -> u64:
    return get(w, get(w, 0) + at)

def mput(w:mutbuf, at:u64, value:u64) -> u64:
    return put(w, get(w, 0) + at, value)

def counter(w:mutbuf, index:u64) -> u64:
    return mget(w, 256 + index * 8)

def cput(w:mutbuf, index:u64, value:u64) -> u64:
    return mput(w, 256 + index * 8, value)

def fput(w:mutbuf, at:u64, value:u64) -> u64:
    if mget(w, 96) != 0:
        put(w, at, value)
    return 0

def copy_region(o:mutbuf, target:u64, w:mutbuf, start:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, target + i, byte(w, start + i))
        i = i + 1
    return 0
'''

def _literal_function(name, value):
    raw = value.encode()
    chunks = [value[i:i+24] for i in range(0,len(value),24)]
    lines = ['def '+name+'(w:mutbuf, node:u64) -> u64:',
             '    if kind(w, node) != 4 or count(w, node) != '+str(len(raw))+':',
             '        return 0', '    start = get(w, 64 + node * 56 + 24)']
    checks = ['same(w, start + '+str(i*24)+', '+str(len(chunk))+', '+
              ', '.join(map(str,packed(chunk)))+') != 0' for i,chunk in enumerate(chunks)]
    lines += ['    return choose('+' and '.join(checks)+', 1, 0)']
    return ast.parse('\n'.join(lines)).body[0]

def source_program():
    original = ast.parse(frontend_source()).body
    decoder_index = next(i for i,node in enumerate(original) if node.name=='decode_json')
    keep = {'kind','count','child','field','shape','same'}
    helpers = [node for node in original[:decoder_index] if node.name in keep] + original[decoder_index:]
    # The unchanged arena node links are sufficient for both traversals.
    helpers += ast.parse('def next_node(w:mutbuf, node:u64) -> u64:\n'
                         '    return get(w, 64 + node * 56 + 16)\n').body
    key = ['def key_id(w:mutbuf, node:u64) -> u64:',
           '    start = get(w, 64 + node * 56 + 40)', '    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):
        key += ['    if same(w, start, size, '+', '.join(map(str,packed(name)))+') != 0:',
                '        return '+str(1<<i)]
    key += ['    return 0']
    constants = {'NONE':NONE,'FRAMING_ERROR':FRAMING_ERROR,'FRAME_MAGIC':FRAME_MAGIC,
                 'TYPE_MAGIC':TYPE_MAGIC,'NESTED_TYPE_MAGIC':NESTED_TYPE_MAGIC,
                 'ENUM_TYPE_MAGIC':ENUM_TYPE_MAGIC,
                 'GRAPH_MAGIC':GRAPH_MAGIC}
    class Substitute(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id.startswith('K_') and node.id[2:] in KEYS:
                return ast.Constant(1<<KEYS.index(node.id[2:]))
            if node.id in constants:return ast.Constant(constants[node.id])
            return node
    body = Substitute().visit(ast.parse(CAPTURE)).body
    body += ast.parse('\n'.join(key)).body
    body += [_literal_function('is_workspace','hepta.hia.core-workspace.v2'),
             _literal_function('is_nested_workspace','hepta.hia.core-workspace.v3'),
             _literal_function('is_enum_workspace','hepta.hia.core-workspace.v7'),
             _literal_function('is_composite','hepta.hia.composite.v4'),_literal_function('is_call','call'),
             _literal_function('is_record_kind','record'),_literal_function('is_enum_kind','enum')]
    body += helpers
    assert len({node.name for node in body}) == len(body)
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])))

def document():
    nodes=ast.parse(source_program()).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([arg.annotation.id for arg in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total);builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(v) for v in builder.params],
                          'returns':[builder.returns],'effects':['read','write','trap'],
                          'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'enum_workspace_json_facts','functions':functions})

if __name__=='__main__':
    from hepta.hia_agent_assembly import render_assembly
    import json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    value=document()
    raw=render_assembly(value).encode()
    with args.output.open('xb') as stream:stream.write(raw)
    print(json.dumps({'output':str(args.output),'bytes':len(raw),'functions':len(value['functions']),
        'blocks':sum(len(fn['blocks']) for fn in value['functions']),
        'instructions':sum(len(block['ops']) for fn in value['functions'] for block in fn['blocks']),
        'max_function_blocks':max(len(fn['blocks']) for fn in value['functions'])},sort_keys=True))
