"""Author an explicit HIA whole-v9-Core to budgeted module-request projector.

HIA owns JSON decoding, the complete partition, name/call/module relations,
capacity checks and lossless request serialization. Existing whole-Core and
budgeted body/resource admission remains required independently; this image
is not a replacement semantic verifier or a cold/self-hosting qualification.
The old scalar workspace, compiler limits and normal profiles are unchanged.
"""
from __future__ import annotations
import argparse
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_core_json_frontend as frontend
from tools import hia_native_budgeted_module_json as serializer
# Exact retained workspace allocation; importing the CLI packer is unnecessary.
WORKSPACE_BYTES = (64 + (1 << 20) * 56 + (8 << 20) + (8 << 20) + 64
    + 8 * (1024 + 4096 + 16384 + 1024 + 1024 + 1024) + 48 * 1024 + 8 * 16384 + 8)
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE_PATH = 'examples/hia_bootstrap/native_budgeted_core_projector.hepta'
PROFILE = 'hepta.hia.native-budgeted-core-projection.v1'
PARTITION_SCHEMA = 'hepta.hia.core-module-partition.v1'
MAGIC = int.from_bytes(b'HIANBP01', 'little')
NONE = (1 << 64) - 1
KEYS = tuple(dict.fromkeys((*frontend.KEYS, 'core', 'partition', 'public_entry',
                           'scope', 'root', 'modules', 'function')))
NB_FUNCTIONS = 128
NB_MODULES = NB_FUNCTIONS + 1024 * 40
NB_DEFINITIONS = NB_MODULES + 64 * 64
NB_IMPORTS = NB_DEFINITIONS + 64 * 128 * 8
NB_EXPORTS = NB_IMPORTS + 64 * 128 * 8
NB_CALLS = NB_EXPORTS + 64 * 128 * 8
NB_FLAGS = NB_CALLS + 16384 * 16
NB_MODULE_EDGES = NB_FLAGS + 64 * 1024
PRIVATE_BYTES = NB_MODULE_EDGES + 64 * 8
OUTPUT_BYTES = 16 << 20
WIRE_LIMIT = 8 << 20
OPERATIONS = (
    'const', 'call', 'int.cast', 'buffer.load', 'buffer.load.u64.le',
    'buffer.store', 'buffer.store.u64.le', 'buffer.fill_range', 'buffer.len',
    'int.shl.checked', 'int.shr.checked', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
    'bit.and', 'bit.or', 'bit.xor', 'compare.eq', 'compare.gt', 'compare.ne', 'compare.lt',
    'compare.le', 'compare.ge', 'bool.and', 'bool.or', 'select',
)

POLICY = r'''
def nb_project(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0 or length(s) > 8388608 or length(o) < 8192 or length(w) < WORKSPACE_BYTES:
        return 4294967294
    put(o, 48, 1048576)
    put(o, 56, 128)
    decoded = widen(decode_json(s, w, o))
    if decoded >= 4294967292:
        return decoded
    put(w, 48, 0)
    put(w, 56, 0)
    if nb_admit(w, decoded) == 0:
        return 4294967291
    if nb_relations(w) == 0 or nb_function_order(w) == 0 or nb_module_order(w) == 0:
        return 4294967291
    if nb_interfaces(w) == 0:
        return 4294967291
    nb_append_word(o, w, MAGIC)
    nb_append_word(o, w, 1)
    nb_append_word(o, w, nb_get(w, 0))
    nb_append_word(o, w, nb_get(w, 32))
    mi = 0
    while mi < nb_get(w, 0):
        size_at = get(w, 56)
        if size_at > 8388600 or size_at + 8 > length(o):
            return 4294967294
        nb_append_word(o, w, 0)
        begin = get(w, 56)
        if nb_emit_request(s, o, w, mi) == 0:
            return 4294967291
        size = get(w, 56) - begin
        if size == 0 or size > 8388608 or get(w, 48) != 0:
            return 4294967294
        put(o, size_at, size)
        mi = mi + 1
    if get(w, 48) != 0:
        return get(w, 48)
    return get(w, 56)

def nb_get(w:mutbuf, offset:u64) -> u64:
    return get(w, get(w, 0) + offset)

def nb_put(w:mutbuf, offset:u64, value:u64) -> u64:
    return put(w, get(w, 0) + offset, value)

def nb_admit(w:mutbuf, decoded:u64) -> u64:
    if shape(w, 0, K_schema | K_core | K_partition | K_public_entry) == 0:
        return 0
    if nb_input_schema(w, field(w, 0, K_schema)) == 0:
        return 0
    core = field(w, 0, K_core)
    partition = field(w, 0, K_partition)
    entry = field(w, 0, K_public_entry)
    core_shape = K_schema | K_module | K_functions
    public = field(w, core, K_exports)
    if public != NONE:
        if kind(w, public) != 5 or count(w, public) != 0:
            return 0
        core_shape = core_shape | K_exports
    if shape(w, core, core_shape) == 0 or text_is(w, field(w, core, K_schema), L_v9) == 0:
        return 0
    if nb_identifier(w, field(w, core, K_module)) == 0 or nb_identifier(w, entry) == 0 or count(w, entry) > 63:
        return 0
    if shape(w, partition, K_schema | K_scope | K_root | K_modules) == 0:
        return 0
    if nb_partition_schema(w, field(w, partition, K_schema)) == 0 or text_is(w, field(w, partition, K_scope), L_whole) == 0 or kind(w, field(w, partition, K_root)) != 0:
        return 0
    functions = field(w, core, K_functions)
    modules = field(w, partition, K_modules)
    if kind(w, functions) != 5 or count(w, functions) == 0 or count(w, functions) > 1024:
        return 0
    if kind(w, modules) != 5 or count(w, modules) == 0 or count(w, modules) > 64:
        return 0
    base = (decoded + 7) & 18446744073709551608
    if base > length(w) or PRIVATE_BYTES > length(w) - base:
        return 0
    put(w, 0, base)
    i = 0
    while i < PRIVATE_BYTES:
        put(w, base + i, 0)
        i = i + 8
    nb_put(w, 0, count(w, modules))
    nb_put(w, 8, count(w, functions))
    nb_put(w, 24, NONE)
    nb_put(w, 32, NONE)
    nb_put(w, 40, core)
    nb_put(w, 48, partition)
    nb_put(w, 56, modules)
    fi = 0
    fn = child(w, functions)
    while fn != NONE:
        if nb_signature(w, fn) == 0:
            return 0
        name = field(w, fn, K_name)
        if nb_identifier(w, name) == 0:
            return 0
        j = 0
        while j < fi:
            previous = nb_get(w, NB_FUNCTIONS + j * 40)
            if nb_text_equal(w, name, field(w, previous, K_name)) != 0:
                return 0
            j = j + 1
        row = NB_FUNCTIONS + fi * 40
        nb_put(w, row, fn)
        nb_put(w, row + 8, NONE)
        if nb_text_equal(w, name, entry) != 0:
            if nb_root_signature(w, fn) == 0:
                return 0
            nb_put(w, 24, fi)
        fi = fi + 1
        fn = next_node(w, fn)
    if fi != nb_get(w, 8) or nb_get(w, 24) == NONE:
        return 0
    mi = 0
    module = child(w, modules)
    assigned = 0
    while module != NONE:
        if shape(w, module, K_name | K_functions) == 0:
            return 0
        name = field(w, module, K_name)
        definitions = field(w, module, K_functions)
        if nb_identifier(w, name) == 0 or kind(w, definitions) != 5 or count(w, definitions) == 0 or count(w, definitions) > 128:
            return 0
        j = 0
        while j < mi:
            if nb_text_equal(w, name, nb_module_name(w, j)) != 0:
                return 0
            j = j + 1
        nb_put(w, NB_MODULES + mi * 64, name)
        nb_put(w, NB_MODULES + mi * 64 + 8, count(w, definitions))
        item = child(w, definitions)
        di = 0
        while item != NONE:
            fi = nb_lookup(w, item)
            if fi == NONE or nb_get(w, NB_FUNCTIONS + fi * 40 + 8) != NONE:
                return 0
            nb_put(w, NB_FUNCTIONS + fi * 40 + 8, mi)
            nb_put(w, NB_DEFINITIONS + (mi * 128 + di) * 8, fi)
            if fi == nb_get(w, 24):
                nb_put(w, 32, mi)
            assigned = assigned + 1
            di = di + 1
            item = next_node(w, item)
        if di != count(w, definitions):
            return 0
        mi = mi + 1
        module = next_node(w, module)
    if mi != nb_get(w, 0) or assigned != nb_get(w, 8) or nb_get(w, 32) == NONE:
        return 0
    fi = 0
    while fi < nb_get(w, 8):
        if nb_get(w, NB_FUNCTIONS + fi * 40 + 8) == NONE:
            return 0
        fi = fi + 1
    return 1

def nb_signature(w:mutbuf, fn:u64) -> u64:
    if shape(w, fn, K_name | K_params | K_returns | K_effects | K_entry | K_blocks) == 0:
        return 0
    params = field(w, fn, K_params)
    returns = field(w, fn, K_returns)
    effects = field(w, fn, K_effects)
    blocks = field(w, fn, K_blocks)
    if kind(w, params) != 5 or count(w, params) == 0 or count(w, params) > 16 or kind(w, returns) != 5 or count(w, returns) != 1:
        return 0
    result = nb_type(w, child(w, returns))
    if result != 1 and result != 3:
        return 0
    if kind(w, effects) != 5 or count(w, effects) != 3 or kind(w, blocks) != 5 or count(w, blocks) == 0 or count(w, blocks) > 256:
        return 0
    mask = 0
    item = child(w, effects)
    while item != NONE:
        if text_is(w, item, L_read) != 0:
            mask = mask | 2
        elif text_is(w, item, L_write) != 0:
            mask = mask | 4
        elif text_is(w, item, L_trap) != 0:
            mask = mask | 8
        else:
            return 0
        item = next_node(w, item)
    if mask != 14:
        return 0
    resources = 0
    item = child(w, params)
    while item != NONE:
        if shape(w, item, K_name | K_type) == 0 or nb_identifier(w, field(w, item, K_name)) == 0:
            return 0
        code = nb_type(w, field(w, item, K_type))
        if code == 0:
            return 0
        if code == 6 or code == 7:
            resources = resources + 1
        item = next_node(w, item)
    if resources > 3:
        return 0
    return 1

def nb_root_signature(w:mutbuf, fn:u64) -> u64:
    params = field(w, fn, K_params)
    if count(w, params) != 3 or nb_type(w, child(w, field(w, fn, K_returns))) != 3:
        return 0
    item = child(w, params)
    if nb_type(w, field(w, item, K_type)) != 6:
        return 0
    item = next_node(w, item)
    if nb_type(w, field(w, item, K_type)) != 7:
        return 0
    item = next_node(w, item)
    return choose(nb_type(w, field(w, item, K_type)) == 7, 1, 0)

def nb_relations(w:mutbuf) -> u64:
    fi = 0
    while fi < nb_get(w, 8):
        fn = nb_get(w, NB_FUNCTIONS + fi * 40)
        mi = nb_get(w, NB_FUNCTIONS + fi * 40 + 8)
        module_row = NB_MODULES + mi * 64
        blocks = field(w, fn, K_blocks)
        nb_put(w, module_row + 32, nb_get(w, module_row + 32) + count(w, blocks))
        if nb_get(w, module_row + 32) > 1536:
            return 0
        block = child(w, blocks)
        while block != NONE:
            if shape(w, block, K_id | K_params | K_ops | K_term) == 0:
                return 0
            params = field(w, block, K_params)
            operations = field(w, block, K_ops)
            if kind(w, params) != 5 or count(w, params) > 16 or kind(w, operations) != 5:
                return 0
            nb_put(w, module_row + 40, nb_get(w, module_row + 40) + count(w, operations))
            if nb_get(w, module_row + 40) > 8192:
                return 0
            oi = 0
            op = child(w, operations)
            while op != NONE:
                if shape(w, op, K_op | K_args | K_out | K_attrs) == 0 or nb_operation(w, field(w, op, K_op)) == 0:
                    return 0
                if text_is(w, field(w, op, K_op), L_call) != 0:
                    attrs = field(w, op, K_attrs)
                    if shape(w, attrs, K_function) == 0:
                        return 0
                    target = nb_lookup(w, field(w, attrs, K_function))
                    if target == NONE or nb_get(w, 16) == 16384:
                        return 0
                    callee = nb_get(w, NB_FUNCTIONS + target * 40)
                    args = field(w, op, K_args)
                    outs = field(w, op, K_out)
                    if kind(w, args) != 5 or count(w, args) != count(w, field(w, callee, K_params)) or kind(w, outs) != 5 or count(w, outs) != 1:
                        return 0
                    if nb_text_equal(w, field(w, child(w, outs), K_type), child(w, field(w, callee, K_returns))) == 0:
                        return 0
                    ci = nb_get(w, 16)
                    nb_put(w, NB_CALLS + ci * 16, fi)
                    nb_put(w, NB_CALLS + ci * 16 + 8, target)
                    nb_put(w, 16, ci + 1)
                    if target == fi:
                        if nb_self_allowed(w, fn, block, oi, op) == 0:
                            return 0
                    else:
                        nb_put(w, NB_FUNCTIONS + fi * 40 + 24, nb_get(w, NB_FUNCTIONS + fi * 40 + 24) + 1)
                    target_module = nb_get(w, NB_FUNCTIONS + target * 40 + 8)
                    if target_module != mi:
                        store(w, get(w, 0) + NB_FLAGS + mi * 1024 + target, 1)
                        nb_put(w, NB_FUNCTIONS + target * 40 + 16, 1)
                        mask = nb_get(w, NB_MODULE_EDGES + mi * 8)
                        bit = 1 << target_module
                        if (mask & bit) == 0:
                            nb_put(w, NB_MODULE_EDGES + mi * 8, mask | bit)
                            nb_put(w, module_row + 48, nb_get(w, module_row + 48) + 1)
                oi = oi + 1
                op = next_node(w, op)
            block = next_node(w, block)
        fi = fi + 1
    return 1

def nb_self_allowed(w:mutbuf, fn:u64, block:u64, oi:u64, op:u64) -> u64:
    if text_is(w, field(w, fn, K_name), L_f45) == 0 or text_is(w, field(w, block, K_id), L_b10) == 0 or oi != 5 or count(w, field(w, block, K_ops)) != 6:
        return 0
    params = field(w, fn, K_params)
    if count(w, params) != 4 or nb_type(w, child(w, field(w, fn, K_returns))) != 1:
        return 0
    item = child(w, params)
    i = 0
    while i < 4:
        expected = choose(i < 2, 7, 1)
        if nb_type(w, field(w, item, K_type)) != expected:
            return 0
        item = next_node(w, item)
        i = i + 1
    term = field(w, block, K_term)
    if shape(w, term, K_op | K_values) == 0 or text_is(w, field(w, term, K_op), L_ret) == 0:
        return 0
    values = field(w, term, K_values)
    if kind(w, values) != 5 or count(w, values) != 1:
        return 0
    return nb_text_equal(w, child(w, values), field(w, child(w, field(w, op, K_out)), K_name))

def nb_function_order(w:mutbuf) -> u64:
    done = 0
    while done < nb_get(w, 8):
        chosen = NONE
        fi = 0
        while fi < nb_get(w, 8) and chosen == NONE:
            row = NB_FUNCTIONS + fi * 40
            if nb_get(w, row + 32) == 0 and nb_get(w, row + 24) == 0:
                chosen = fi
            fi = fi + 1
        if chosen == NONE:
            return 0
        nb_put(w, NB_FUNCTIONS + chosen * 40 + 32, 1)
        ci = 0
        while ci < nb_get(w, 16):
            origin = nb_get(w, NB_CALLS + ci * 16)
            target = nb_get(w, NB_CALLS + ci * 16 + 8)
            if target == chosen and origin != target:
                row = NB_FUNCTIONS + origin * 40
                degree = nb_get(w, row + 24)
                if degree == 0 or nb_get(w, row + 32) != 0:
                    return 0
                nb_put(w, row + 24, degree - 1)
            ci = ci + 1
        done = done + 1
    return 1

def nb_module_order(w:mutbuf) -> u64:
    done = 0
    while done < nb_get(w, 0):
        chosen = NONE
        mi = 0
        while mi < nb_get(w, 0) and chosen == NONE:
            row = NB_MODULES + mi * 64
            if nb_get(w, row + 56) == 0 and nb_get(w, row + 48) == 0:
                chosen = mi
            mi = mi + 1
        if chosen == NONE:
            return 0
        nb_put(w, NB_MODULES + chosen * 64 + 56, 1)
        bit = 1 << chosen
        mi = 0
        while mi < nb_get(w, 0):
            if (nb_get(w, NB_MODULE_EDGES + mi * 8) & bit) != 0:
                row = NB_MODULES + mi * 64
                degree = nb_get(w, row + 48)
                if degree == 0 or nb_get(w, row + 56) != 0:
                    return 0
                nb_put(w, row + 48, degree - 1)
            mi = mi + 1
        done = done + 1
    return 1

def nb_interfaces(w:mutbuf) -> u64:
    mi = 0
    while mi < nb_get(w, 0):
        definitions = nb_definition_count(w, mi)
        imports = 0
        fi = 0
        while fi < nb_get(w, 8):
            if byte(w, get(w, 0) + NB_FLAGS + mi * 1024 + fi) != 0:
                if definitions + imports == 128:
                    return 0
                nb_put(w, NB_IMPORTS + (mi * 128 + imports) * 8, fi)
                imports = imports + 1
            fi = fi + 1
        nb_put(w, NB_MODULES + mi * 64 + 16, imports)
        exports = 0
        public_written = 0
        di = 0
        while di < definitions:
            fi = nb_get(w, NB_DEFINITIONS + (mi * 128 + di) * 8)
            if nb_get(w, NB_FUNCTIONS + fi * 40 + 16) != 0:
                nb_put(w, NB_EXPORTS + (mi * 128 + exports) * 8, fi)
                exports = exports + 1
                if fi == nb_get(w, 24):
                    public_written = 1
            di = di + 1
        if mi == nb_get(w, 32) and public_written == 0:
            if exports == 128:
                return 0
            nb_put(w, NB_EXPORTS + (mi * 128 + exports) * 8, nb_get(w, 24))
            exports = exports + 1
        nb_put(w, NB_MODULES + mi * 64 + 24, exports)
        mi = mi + 1
    return 1

def nb_module_name(w:mutbuf, mi:u64) -> u64:
    return nb_get(w, NB_MODULES + mi * 64)

def nb_definition_count(w:mutbuf, mi:u64) -> u64:
    return nb_get(w, NB_MODULES + mi * 64 + 8)

def nb_definition_node(w:mutbuf, mi:u64, di:u64) -> u64:
    fi = nb_get(w, NB_DEFINITIONS + (mi * 128 + di) * 8)
    return nb_get(w, NB_FUNCTIONS + fi * 40)

def nb_import_count(w:mutbuf, mi:u64) -> u64:
    return nb_get(w, NB_MODULES + mi * 64 + 16)

def nb_import_node(w:mutbuf, mi:u64, ii:u64) -> u64:
    fi = nb_get(w, NB_IMPORTS + (mi * 128 + ii) * 8)
    return nb_get(w, NB_FUNCTIONS + fi * 40)

def nb_import_module_name(w:mutbuf, mi:u64, ii:u64) -> u64:
    fi = nb_get(w, NB_IMPORTS + (mi * 128 + ii) * 8)
    return nb_module_name(w, nb_get(w, NB_FUNCTIONS + fi * 40 + 8))

def nb_export_count(w:mutbuf, mi:u64) -> u64:
    return nb_get(w, NB_MODULES + mi * 64 + 24)

def nb_export_node(w:mutbuf, mi:u64, ei:u64) -> u64:
    fi = nb_get(w, NB_EXPORTS + (mi * 128 + ei) * 8)
    return field(w, nb_get(w, NB_FUNCTIONS + fi * 40), K_name)

def nb_public_in_module(w:mutbuf, mi:u64) -> u64:
    return choose(mi == nb_get(w, 32), 1, 0)

def nb_public_name(w:mutbuf) -> u64:
    return field(w, nb_get(w, NB_FUNCTIONS + nb_get(w, 24) * 40), K_name)

def nb_lookup(w:mutbuf, name:u64) -> u64:
    if nb_identifier(w, name) == 0:
        return NONE
    fi = 0
    while fi < nb_get(w, 8):
        fn = nb_get(w, NB_FUNCTIONS + fi * 40)
        if nb_text_equal(w, name, field(w, fn, K_name)) != 0:
            return fi
        fi = fi + 1
    return NONE

def nb_identifier(w:mutbuf, node:u64) -> u64:
    if kind(w, node) != 4 or count(w, node) == 0 or count(w, node) > 128:
        return 0
    start = get(w, 64 + node * 56 + 24)
    size = count(w, node)
    if size >= 6 and same(w, start, 6, L_reserved) != 0:
        return 0
    i = 0
    while i < size:
        ch = byte(w, start + i)
        valid = ch == 95 or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122)
        if i != 0 and ch >= 48 and ch <= 57:
            valid = True
        if valid == False:
            return 0
        i = i + 1
    return 1

def nb_text_equal(w:mutbuf, a:u64, b:u64) -> u64:
    if kind(w, a) != 4 or kind(w, b) != 4 or count(w, a) != count(w, b):
        return 0
    aa = get(w, 64 + a * 56 + 24)
    bb = get(w, 64 + b * 56 + 24)
    i = 0
    while i < count(w, a):
        if byte(w, aa + i) != byte(w, bb + i):
            return 0
        i = i + 1
    return 1

def nb_append_word(o:mutbuf, w:mutbuf, value:u64) -> u64:
    i = 0
    while i < 8:
        append_byte(o, w, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''


def _literal_test(name, value):
    raw=value.encode()
    lines=[f'def {name}(w:mutbuf, node:u64) -> u64:',
           f'    if kind(w, node) != 4 or count(w, node) != {len(raw)}:',
           '        return 0', '    start = get(w, 64 + node * 56 + 24)']
    checks=[]
    for i in range(0,len(raw),24):
        values=', '.join(map(str,frontend.packed(value[i:i+24])))
        checks.append(f'same(w, start + {i}, {len(raw[i:i+24])}, {values}) != 0')
    lines+=['    return choose('+' and '.join(checks)+', 1, 0)']
    return ast.parse('\n'.join(lines)).body[0]


def source_program():
    original=ast.parse(frontend.source_program()).body
    start=next(i for i,n in enumerate(original) if n.name=='decode_json')
    keep={'kind','count','child','field','shape','same','text_is','emit',
          'render_fragment','append_byte','append_string','hex_digit','next_node','key_less','sort_object'}
    helpers=[n for n in original[:start] if n.name in keep]+original[start:]
    append=next(n for n in helpers if n.name=='append_byte')
    append.body=ast.parse('''
index = get(w, 56)
if index >= 8388608 or index >= length(o):
    put(w, 48, 4294967278)
else:
    store(o, index, value)
    put(w, 56, index + 1)
return 0
''').body
    constants={k:globals()[k] for k in ('MAGIC','NONE','WORKSPACE_BYTES','NB_FUNCTIONS','NB_MODULES',
        'NB_DEFINITIONS','NB_IMPORTS','NB_EXPORTS','NB_CALLS','NB_FLAGS','NB_MODULE_EDGES','PRIVATE_BYTES')}
    constants.update({'K_'+name:1<<i for i,name in enumerate(KEYS)})
    values=dict(serializer.LITERALS,v9='hepta.hia.program.v9',whole='whole-program',
                read='read',write='write',trap='trap',call='call',ret='ret',f45='f45',b10='b10',reserved='__hia_')
    values.update({'type'+str(i):t for i,t in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf'),1)})
    values.update({'op'+str(i):v for i,v in enumerate(OPERATIONS)})
    literals={'L_'+name:frontend.packed(value) for name,value in values.items()}
    class Expand(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node);args=[]
            for arg in node.args:
                if isinstance(arg,ast.Name) and arg.id in literals:args.extend(ast.Constant(v) for v in literals[arg.id])
                else:args.append(arg)
            node.args=args;return node
        def visit_Name(self,node):
            return ast.Constant(constants[node.id]) if node.id in constants else node
    type_lines=['def nb_type(w:mutbuf, node:u64) -> u64:']
    for i in range(1,8):type_lines += [f'    if text_is(w, node, L_type{i}) != 0:',f'        return {i}']
    type_lines += ['    return 0']
    op_lines=['def nb_operation(w:mutbuf, node:u64) -> u64:']
    for i in range(len(OPERATIONS)):op_lines += [f'    if text_is(w, node, L_op{i}) != 0:','        return 1']
    op_lines += ['    return 0']
    key=['def key_id(w:mutbuf, node:u64) -> u64:',
         '    start = get(w, 64 + node * 56 + 40)','    size = get(w, 64 + node * 56 + 48)']
    for i,name in enumerate(KEYS):key += ['    if same(w, start, size, '+', '.join(map(str,frontend.packed(name)))+') != 0:',f'        return {1<<i}']
    key += ['    return 0']
    primary=Expand().visit(ast.parse(POLICY+'\n'+serializer.SOURCE+'\n'+'\n'.join(type_lines+op_lines))).body
    body=[*primary,_literal_test('nb_input_schema',PROFILE),_literal_test('nb_partition_schema',PARTITION_SCHEMA),
          *ast.parse('\n'.join(key)).body,*helpers]
    if len(body)>128 or len({n.name for n in body})!=len(body):raise ValueError('unchanged function capacity or identity exceeded')
    return ast.unparse(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])))+'\n'


def document():
    nodes=ast.parse(source_program()).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
                          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_budgeted_core_projector','functions':functions})


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    path=Path(__file__).resolve().parents[1]/SOURCE_PATH;raw=render_assembly(document()).encode()
    if args.check:
        if path.read_bytes()!=raw:raise SystemExit('native budgeted Core projector source differs')
    else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    print(SOURCE_PATH,len(raw))


if __name__=='__main__':main()
