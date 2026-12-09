"""Author a complete HIA capabilities/opcode-catalog JSON semantic component.

This file is authoring only. Runtime selection, version filtering, ordering,
JSON construction and SHA-256 are HIA. No final JSON or catalog digest is stored.
The existing CLI parser/formatter remain unchanged; JSON selection is explicit.
"""
from __future__ import annotations
import ast
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT
if __package__ in {None, ''}:
    sys.path.insert(0,str(ROOT))
TARGET=ROOT/'examples/hia_bootstrap/cli_discovery_json.hepta'
STANDALONE_CAPABILITIES = ROOT / 'examples/hia_bootstrap/core_cli/capabilities.hepta'
from hepta import cli
from hepta import hia_opcodes as original
from hepta.hia_schema import PRIMITIVE_PROFILES
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_sha256 import source_program as sha_source
# Exact R20 authoring helper is private to this component. The retained
# streaming-SHA owner and its generator keep their current baseline bytes.
STREAM_WORD_HELPERS = r'''
def get(w:mutbuf, index:u64) -> u64:
    value = byte(w, index)
    value = value | (byte(w, index + 1) << 8)
    value = value | (byte(w, index + 2) << 16)
    value = value | (byte(w, index + 3) << 24)
    value = value | (byte(w, index + 4) << 32)
    value = value | (byte(w, index + 5) << 40)
    value = value | (byte(w, index + 6) << 48)
    value = value | (byte(w, index + 7) << 56)
    return value

def put(w:mutbuf, index:u64, value:u64) -> u64:
    store(w, index, value & 255)
    store(w, index + 1, (value >> 8) & 255)
    store(w, index + 2, (value >> 16) & 255)
    store(w, index + 3, (value >> 24) & 255)
    store(w, index + 4, (value >> 32) & 255)
    store(w, index + 5, (value >> 40) & 255)
    store(w, index + 6, (value >> 48) & 255)
    store(w, index + 7, (value >> 56) & 255)
    return 0
'''

# Current discovery owns its complete fixed workspace before invoking these
# helpers. All eight-byte cells are in-bounds, including their high bytes.
DISCOVERY_WORD_HELPERS = r'''
def get(w:mutbuf, index:u64) -> u64:
    return word_load(w, index)

def put(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value)
    return 0

def sha_get32(w:mutbuf, index:u64) -> u64:
    return word_load(w, index) & 4294967295

def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value & 4294967295)
    return 0
'''

MAGIC=int.from_bytes(b'HCLJSON1','little')
WORK_BYTES=131072
TABLE_BASE=4096
STACK_BASE=32768
JSON_BASE=65536
JSON_BYTES=65536
COUNT_AT=2048
RAW_HASH=1152
HEX_HASH=1184
DEPENDENCIES=('hepta/cli.py','hepta/hia_opcodes.py','hepta/hia_schema.py',
              'tools/generate_hia_selfhost.py','tools/generate_hia_sha256.py',
              'hepta/hia_agent_assembly.py')

class Array:
    def __init__(self,items,sort=False):self.items=items;self.sort=sort
class Marker:
    def __init__(self,kind,items=()):self.kind=kind;self.items=items

class Table:
    def __init__(self):self.nodes=[];self.intern={}
    def add(self,kind,flags,data):
        signature=(kind,flags,data)
        if signature in self.intern:return self.intern[signature]
        index=len(self.nodes)+1
        self.nodes.append((kind,flags,data));self.intern[signature]=index
        return index
    def node(self,value):
        if value is None:return self.add(0,0,0)
        if type(value)is bool:return self.add(1,0,int(value))
        if type(value)is int:
            assert 0<=value<65536
            return self.add(2,0,value)
        if type(value)is str:
            raw=value.encode('ascii')
            return self.add(3,0,raw)
        if isinstance(value,Array):
            children=tuple((self.node(item),since) for item,since in value.items)
            return self.add(4,int(value.sort),children)
        if isinstance(value,Marker):
            return self.add(value.kind,0,tuple(self.node(x) for x in value.items))
        if type(value)in(list,tuple):
            return self.node(Array([(x,1) for x in value]))
        if type(value)is dict:
            return self.add(5,0,tuple((self.node(k),self.node(v)) for k,v in value.items()))
        raise TypeError(type(value))
    def encode(self):
        offset=TABLE_BASE+len(self.nodes)*8
        payload=bytearray();headers=[]
        for kind,flags,data in self.nodes:
            n=0;value=0;extra=0
            if kind in(0,1,2):value=data
            else:
                value=offset+len(payload)
                if kind==3:
                    n=len(data);payload.extend(data)
                elif kind==4:
                    n=len(data)
                    for child,since in data:payload.extend(struct.pack('<HBB',child,since,0))
                elif kind==5:
                    n=len(data)
                    for key,child in data:payload.extend(struct.pack('<HH',key,child))
                elif kind in(6,7,8):
                    n=len(data)
                    for child in data:payload.extend(struct.pack('<H',child))
                elif kind==9:
                    value=HEX_HASH;n=64
                else:raise ValueError(kind)
            headers.append(struct.pack('<BBHHH',kind,flags,value,n,extra))
        return b''.join(headers)+payload

def metadata_domain(schema_version=None):
    maximum=len(PRIMITIVE_PROFILES) if schema_version is None else schema_version
    if (type(maximum) is not int or maximum not in (8,9)
            or tuple(PRIMITIVE_PROFILES) != tuple('hepta.hia.program.v'+str(i)
                                                 for i in range(1,len(PRIMITIVE_PROFILES)+1))
            or maximum>len(PRIMITIVE_PROFILES)):
        raise ValueError('explicit reviewed eight/nine-schema metadata domain required')
    profiles={name:profile for i,(name,profile) in enumerate(PRIMITIVE_PROFILES.items(),1)
              if i<=maximum}
    opcodes=tuple(spec for spec in original.OPCODES.values() if spec.since<=maximum)
    return profiles,opcodes

def capabilities_from_source(source):
    # Preserve the literal mapping order: metadata node numbering and the
    # authored HIA bytes depend on it, even when public JSON values are equal.
    # This reads literal data and never executes the old Python policy.
    tree=ast.parse(source)
    action=next(n.value for n in tree.body if isinstance(n,ast.Assign) and
                any(isinstance(t,ast.Name) and t.id=='HIA_AGENT_ACTIONS' for t in n.targets))
    actions=ast.literal_eval(action)
    capfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='agent_capabilities')
    value=next(n.value for n in capfn.body if isinstance(n,ast.Return))
    class LiteralActions(ast.NodeTransformer):
        def visit_Call(self,node):
            assert isinstance(node.func,ast.Name) and node.func.id=='list'
            assert len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=='HIA_AGENT_ACTIONS'
            return ast.List(elts=[ast.Constant(x) for x in actions],ctx=ast.Load())
    return ast.literal_eval(LiteralActions().visit(value))


def structured_table(*, capabilities=None, schema_version=None):
    profiles,opcodes=metadata_domain(schema_version)
    if capabilities is None:
        capabilities=capabilities_from_source((BASE/'hepta/cli.py').read_text())
    # Exactly one metadata table; the selected profiles share instruction records.
    def visible(values):
        return Array([(x,7 if x=='chain' else 1) for x in reversed(sorted(values))],sort=True)
    catalog={
        'schema':'hepta.hia.opcode-catalog.v1',
        'core_schema':Marker(6,tuple(profiles)),
        'profile':Marker(7,tuple(profiles.values())),
        'word_bits':64,
        'types':visible(original.TYPES),
        'type_groups':{k:visible(v) for k,v in original._GROUPS.items()},
        'signature_rules':{
            '=N':'same type as zero-based operand N',
            'declared:T':'explicit result type in group T',
            'null':'arity/types/effects determined by verified callee interface'},
        'instructions':Array([(asdict(spec),spec.since) for spec in opcodes]),
        'terminators':[{'name':name,'fields':list(fields)} for name,fields in original.TERMINATORS.items()],
        'function_contract':{'return_loans':Marker(8,(
            'loan returns forbidden','explicit formal-name/null per return; parameter origin checked'))},
        'conditional_effects':{'int.cast':'checked mode requires trap','call':'all callee effects'},
        'resource_checks':'all guards, transitions, exact CFG joins and return cleanup remain mandatory',
        'backend_scope':'VM, direct LLVM and direct x86-64 machine backends have separate supported-target/entry-ABI checks; catalog inclusion grants no native entry ABI',
        'admission_authority':'hepta.hia_program.verify_program','safety_certificate':False,
        'generated_checker_scope':'opcode/version, operand/result signatures, attributes, effects, named resource guards',
        'not_generated_or_proved':['CFG ownership algorithm','interpreter','LLVM lowering','machine code'],
        'catalog_sha256':Marker(9),
    }
    original_fn=next(n for n in ast.parse((BASE/'hepta/hia_opcodes.py').read_text()).body
                     if isinstance(n,ast.FunctionDef) and n.name=='opcode_catalog')
    declaration=next(n.value for n in original_fn.body if isinstance(n,ast.Assign) and
                     any(isinstance(t,ast.Name) and t.id=='result' for t in n.targets))
    assert set(catalog)=={ast.literal_eval(x) for x in declaration.keys}|{'catalog_sha256'}
    t=Table();cap=t.node(capabilities);cat=t.node(catalog)
    return t,cap,cat

SEMANTICS=r'''
def discovery(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32:
        return 4294967295
    if read64(s, 0) != MAGIC:
        return 4294967295
    operation = read64(s, 8)
    mode = read64(s, 16)
    n = read64(s, 24)
    if n != length(s) - 32:
        return 4294967295
    if operation != 1 and operation != 2:
        return 4294967295
    if mode > 1 or (mode == 0 and n != 0):
        return 4294967295
    if operation == 1 and (mode != 0 or n != 0):
        return 4294967295
    version = SCHEMA_VERSION
    if operation == 2 and mode == 1:
        if n != 20:
            return 4294967293
        i = 0
        while i < 19:
            if byte(s, 32 + i) != schema_prefix(i):
                return 4294967293
            i = i + 1
        version = byte(s, 51) - 48
        if version < 1 or version > SCHEMA_VERSION:
            return 4294967293
    if length(w) < WORK_BYTES:
        return 4294967292
    initialize(w)
    sort_tables(w)
    root = CAP_ROOT
    if operation == 2:
        root = CAT_ROOT
        n = render(w, root, version, 0, 0)
        if n >= JSON_BYTES:
            return 4294967291
        hash_json(w, n)
        i = 0
        while i < 32:
            value = byte(w, RAW_HASH + i)
            store(w, HEX_HASH + i * 2, hex_digit(value >> 4))
            store(w, HEX_HASH + i * 2 + 1, hex_digit(value & 15))
            i = i + 1
    n = render(w, root, version, 1, 1)
    if n >= JSON_BYTES:
        return 4294967291
    emit(w, 10)
    n = get(w, COUNT_AT)
    if length(o) < n:
        return 4294967294
    i = 0
    while i < n:
        store(o, i, byte(w, JSON_BASE + i))
        i = i + 1
    return n

def schema_prefix(index:u64) -> u64:
    return 0

def record(node:u64) -> u64:
    return TABLE_BASE + (node - 1) * 8

def u16(w:mutbuf, at:u64) -> u64:
    return byte(w, at) | (byte(w, at + 1) << 8)

def u32(w:mutbuf, at:u64) -> u64:
    return u16(w, at) | (u16(w, at + 2) << 16)

def set32(w:mutbuf, at:u64, value:u64) -> u64:
    store(w, at, value & 255)
    store(w, at + 1, (value >> 8) & 255)
    store(w, at + 2, (value >> 16) & 255)
    store(w, at + 3, (value >> 24) & 255)
    return 0

def read64(s:readbuf, at:u64) -> u64:
    result = 0
    i = 0
    while i < 8:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def less_string(w:mutbuf, a:u64, b:u64) -> bool:
    pa = record(a)
    pb = record(b)
    la = u16(w, pa + 4)
    lb = u16(w, pb + 4)
    aa = u16(w, pa + 2)
    bb = u16(w, pb + 2)
    i = 0
    while i < la and i < lb:
        x = byte(w, aa + i)
        y = byte(w, bb + i)
        if x != y:
            return x < y
        i = i + 1
    return la < lb

def sort_tables(w:mutbuf) -> u64:
    node = 1
    while node <= NODE_COUNT:
        p = record(node)
        kind = byte(w, p)
        if kind == 5 or (kind == 4 and byte(w, p + 1) == 1):
            data = u16(w, p + 2)
            count = u16(w, p + 4)
            i = 1
            while i < count:
                value = u32(w, data + i * 4)
                j = i
                moving = 1
                while j > 0 and moving == 1:
                    previous = u32(w, data + (j - 1) * 4)
                    if less_string(w, value & 65535, previous & 65535):
                        set32(w, data + j * 4, previous)
                        j = j - 1
                    else:
                        moving = 0
                set32(w, data + j * 4, value)
                i = i + 1
        node = node + 1
    return 0

def resolve(w:mutbuf, node:u64, version:u64) -> u64:
    p = record(node)
    kind = byte(w, p)
    at = u16(w, p + 2)
    if kind == 6 or kind == 7:
        return u16(w, at + (version - 1) * 2)
    if kind == 8:
        if version >= 8:
            return u16(w, at + 2)
        return u16(w, at)
    return node

def allowed(w:mutbuf, entry:u64, kind:u64, version:u64, include_hash:u64) -> bool:
    if kind == 4:
        return byte(w, entry + 2) <= version
    child = u16(w, entry + 2)
    return include_hash == 1 or byte(w, record(child)) != 9

def emit(w:mutbuf, value:u64) -> u64:
    n = get(w, COUNT_AT)
    if n < JSON_BYTES:
        store(w, JSON_BASE + n, value)
    put(w, COUNT_AT, n + 1)
    return 0

def fixed(w:mutbuf, value:u64, size:u64) -> u64:
    cursor = get(w, COUNT_AT)
    i = 0
    while i < size:
        cursor = append(w, cursor, value & 255)
        value = value >> 8
        i = i + 1
    put(w, COUNT_AT, cursor)
    return 0

def append(w:mutbuf, cursor:u64, value:u64) -> u64:
    if cursor < JSON_BYTES:
        store(w, JSON_BASE + cursor, value)
    return cursor + 1

def hex_digit(value:u64) -> u64:
    if value < 10:
        return value + 48
    return value + 87

def quoted(w:mutbuf, at:u64, size:u64) -> u64:
    cursor = append(w, get(w, COUNT_AT), 34)
    i = 0
    while i < size:
        b = byte(w, at + i)
        if b == 34 or b == 92:
            cursor = append(w, cursor, 92)
            cursor = append(w, cursor, b)
        else:
            if b < 32:
                cursor = append(w, cursor, 92)
                if b == 8:
                    cursor = append(w, cursor, 98)
                else:
                    if b == 9:
                        cursor = append(w, cursor, 116)
                    else:
                        if b == 10:
                            cursor = append(w, cursor, 110)
                        else:
                            if b == 12:
                                cursor = append(w, cursor, 102)
                            else:
                                if b == 13:
                                    cursor = append(w, cursor, 114)
                                else:
                                    cursor = append(w, cursor, 117)
                                    cursor = append(w, cursor, 48)
                                    cursor = append(w, cursor, 48)
                                    cursor = append(w, cursor, hex_digit(b >> 4))
                                    cursor = append(w, cursor, hex_digit(b & 15))
            else:
                cursor = append(w, cursor, b)
        i = i + 1
    cursor = append(w, cursor, 34)
    put(w, COUNT_AT, cursor)
    return 0

def integer(w:mutbuf, value:u64) -> u64:
    if value == 0:
        emit(w, 48)
        return 0
    n = 0
    while value != 0:
        store(w, 2080 + n, 48 + value % 10)
        value = value // 10
        n = n + 1
    cursor = get(w, COUNT_AT)
    while n > 0:
        n = n - 1
        cursor = append(w, cursor, byte(w, 2080 + n))
    put(w, COUNT_AT, cursor)
    return 0

def indent(w:mutbuf, depth:u64, pretty:u64) -> u64:
    if pretty == 1:
        cursor = append(w, get(w, COUNT_AT), 10)
        i = 0
        while i < depth * 2:
            cursor = append(w, cursor, 32)
            i = i + 1
        put(w, COUNT_AT, cursor)
    return 0

def push(w:mutbuf, depth:u64, node:u64) -> u64:
    at = STACK_BASE + depth * 40
    put(w, at, node)
    put(w, at + 8, 0)
    put(w, at + 16, 0)
    put(w, at + 24, 0)
    put(w, at + 32, 0)
    return 0

def render(w:mutbuf, root:u64, version:u64, pretty:u64, include_hash:u64) -> u64:
    put(w, COUNT_AT, 0)
    push(w, 0, root)
    depth = 1
    while depth > 0:
        frame = STACK_BASE + (depth - 1) * 40
        node = resolve(w, get(w, frame), version)
        p = record(node)
        kind = byte(w, p)
        value = u16(w, p + 2)
        count = u16(w, p + 4)
        state = get(w, frame + 32)
        if kind == 0:
            fixed(w, 1819047278, 4)
            depth = depth - 1
        else:
            if kind == 1:
                if value == 0:
                    fixed(w, 435728179558, 5)
                else:
                    fixed(w, 1702195828, 4)
                depth = depth - 1
            else:
                if kind == 2:
                    integer(w, value)
                    depth = depth - 1
                else:
                    if kind == 3 or kind == 9:
                        quoted(w, value, count)
                        depth = depth - 1
                    else:
                        if kind != 4 and kind != 5:
                            return JSON_BYTES
                        if state == 0:
                            total = 0
                            i = 0
                            while i < count:
                                if allowed(w, value + i * 4, kind, version, include_hash):
                                    total = total + 1
                                i = i + 1
                            put(w, frame + 24, total)
                            if kind == 4:
                                emit(w, 91)
                            else:
                                emit(w, 123)
                            if total == 0:
                                if kind == 4:
                                    emit(w, 93)
                                else:
                                    emit(w, 125)
                                depth = depth - 1
                            else:
                                indent(w, depth, pretty)
                                put(w, frame + 32, 1)
                        else:
                            if state == 1:
                                index = get(w, frame + 8)
                                scanning = 1
                                while index < count and scanning == 1:
                                    if allowed(w, value + index * 4, kind, version, include_hash):
                                        scanning = 0
                                    else:
                                        index = index + 1
                                if index == count or depth == 32:
                                    return JSON_BYTES
                                entry = value + index * 4
                                child = u16(w, entry)
                                if kind == 5:
                                    key = record(child)
                                    quoted(w, u16(w, key + 2), u16(w, key + 4))
                                    emit(w, 58)
                                    if pretty == 1:
                                        emit(w, 32)
                                    child = u16(w, entry + 2)
                                put(w, frame + 8, index + 1)
                                put(w, frame + 16, get(w, frame + 16) + 1)
                                put(w, frame + 32, 2)
                                push(w, depth, child)
                                depth = depth + 1
                            else:
                                if get(w, frame + 16) < get(w, frame + 24):
                                    emit(w, 44)
                                    indent(w, depth, pretty)
                                    put(w, frame + 32, 1)
                                else:
                                    indent(w, depth - 1, pretty)
                                    if kind == 4:
                                        emit(w, 93)
                                    else:
                                        emit(w, 125)
                                    depth = depth - 1
    return get(w, COUNT_AT)
'''

def hash_functions(*, word_memory=False):
    # Select the existing checked-word SHA profile only for current discovery.
    # Explicit historical metadata keeps its byte-authoring profile unchanged.
    tree=ast.parse(sha_source(word_memory=word_memory, inline_helpers=word_memory))
    primary=tree.body[0]
    primary.name='hash_json'
    primary.args.args=[ast.arg(arg='w',annotation=ast.Name(id='mutbuf')),
                       ast.arg(arg='n',annotation=ast.Name(id='u64'))]
    primary.returns=ast.Name(id='u64')
    primary.body=primary.body[1:]  # replaced by the caller's fixed metadata bound
    class HashInput(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node)
            if isinstance(node.func,ast.Name):
                if node.func.id=='length' and len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=='s':
                    return ast.Name(id='n',ctx=ast.Load())
                if node.func.id=='padded_byte':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args.append(ast.Name(id='n',ctx=ast.Load()))
                if node.func.id=='store' and isinstance(node.args[0],ast.Name) and node.args[0].id=='o':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args[1]=ast.BinOp(left=ast.Constant(RAW_HASH),op=ast.Add(),right=node.args[1])
                if node.func.id=='byte' and isinstance(node.args[0],ast.Name) and node.args[0].id=='s':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args[1]=ast.BinOp(left=ast.Constant(JSON_BASE),op=ast.Add(),right=node.args[1])
            return node
    padded=tree.body[1]
    padded.args.args[0].arg='w'
    padded.args.args[0].annotation=ast.Name(id='mutbuf')
    padded.args.args.append(ast.arg(arg='n',annotation=ast.Name(id='u64')))
    tree=HashInput().visit(tree)
    # The SHA region is private to hash_json. Every write is either an original
    # 32-bit constant, four assembled input bytes, or a masked schedule/state
    # value. Keep its original 8-byte layout and zero high words, while reading
    # only the four significant bytes. JSON counters/stacks retain 64-bit get.
    class HashWords(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id in ('get', 'put'):
                node.func.id = {'get': 'sha_get32', 'put': 'sha_put32'}[node.func.id]
            return node
    tree.body[0] = HashWords().visit(tree.body[0])
    word_nodes = {node.name: node for node in ast.parse(STREAM_WORD_HELPERS).body}
    assert set(word_nodes) == {'get', 'put'}
    tree.body = [word_nodes.get(node.name, node) for node in tree.body]
    tree.body.extend(ast.parse('''
def sha_get32(w:mutbuf, index:u64) -> u64:
    return byte(w, index) | (byte(w, index + 1) << 8) | (byte(w, index + 2) << 16) | (byte(w, index + 3) << 24)

def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    store(w, index, value & 255)
    store(w, index + 1, (value >> 8) & 255)
    store(w, index + 2, (value >> 16) & 255)
    store(w, index + 3, (value >> 24) & 255)
    store(w, index + 4, 0)
    store(w, index + 5, 0)
    store(w, index + 6, 0)
    store(w, index + 7, 0)
    return 0
''').body)
    if word_memory:
        native_words = {node.name: node for node in ast.parse(DISCOVERY_WORD_HELPERS).body}
        tree.body = [native_words.get(node.name, node) for node in tree.body]
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)+'\n'

def source_program(*, capabilities=None, schema_version=None):
    profiles,opcodes=metadata_domain(schema_version)
    table,cap,cat=structured_table(capabilities=capabilities,schema_version=schema_version)
    raw=table.encode()
    assert TABLE_BASE+len(raw)<STACK_BASE
    source=SEMANTICS
    constants={'MAGIC':MAGIC,'WORK_BYTES':WORK_BYTES,'TABLE_BASE':TABLE_BASE,'STACK_BASE':STACK_BASE,
               'JSON_BASE':JSON_BASE,'JSON_BYTES':JSON_BYTES,'COUNT_AT':COUNT_AT,'RAW_HASH':RAW_HASH,
               'HEX_HASH':HEX_HASH,'NODE_COUNT':len(table.nodes),'CAP_ROOT':cap,'CAT_ROOT':cat,
               'SCHEMA_VERSION':len(profiles)}
    class Bind(ast.NodeTransformer):
        def visit_Name(self,n):
            if isinstance(n.ctx,ast.Load) and n.id in constants:return ast.copy_location(ast.Constant(constants[n.id]),n)
            return n
        def visit_Call(self, n):
            n = self.generic_visit(n)
            # Only SEMANTICS is visited here. Its word cells are the JSON
            # cursor or stack fields (node/index/emitted/total/state), all
            # initialized by HIA and bounded by 65536. Retain all eight bytes
            # on writes; do not narrow input read64 or metadata seed words.
            if isinstance(n.func, ast.Name) and n.func.id in ('get', 'put'):
                n.func.id = {'get': 'sha_get32', 'put': 'sha_put32'}[n.func.id]
            return n
    tree=Bind().visit(ast.parse(source));ast.fix_missing_locations(tree)
    prefix=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='schema_prefix')
    expected=b'hepta.hia.program.v'
    assert len(expected)==19
    prefix.body=[]
    for i,value in enumerate(expected):
        prefix.body.append(ast.If(test=ast.Compare(left=ast.Name(id='index',ctx=ast.Load()),ops=[ast.Eq()],comparators=[ast.Constant(i)]),
                                  body=[ast.Return(ast.Constant(value))],orelse=[]))
    prefix.body.append(ast.Return(ast.Constant(0)))
    ast.fix_missing_locations(tree)
    word_memory = capabilities is None and schema_version is None
    source=ast.unparse(tree)+'\n'+hash_functions(word_memory=word_memory)
    seed=bytearray(raw)
    seed.extend(bytes((-len(seed))%8))
    chunks=[]
    for at in range(0,len(seed),8):
        value=int.from_bytes(seed[at:at+8],'little')
        if value:chunks.append(f'    put(w, {TABLE_BASE+at}, {value})')
    pieces=[]
    for k in range(0,len(chunks),128):
        pieces.append(f'def seed_{k//128}(w:mutbuf) -> u64:\n'+'\n'.join(chunks[k:k+128])+'\n    return 0\n')
    source+='\ndef initialize(w:mutbuf) -> u64:\n'
    source+=f'    fill_range(w, {TABLE_BASE}, {len(seed)}, 0)\n'
    for k in range(len(pieces)):source+=f'    seed_{k}(w)\n'
    source+='    return 0\n'+'\n'.join(pieces)
    metadata={'nodes':len(table.nodes),'seed_bytes':len(raw),'seed_word_initializers':len(chunks),
              'capabilities_root':cap,'catalog_root':cat,'table_sha256':hashlib.sha256(raw).hexdigest(),
              'schema_count':len(profiles),'instruction_records':len(opcodes),
              'final_json_documents_stored':0,'catalog_digests_stored':0,
              'sorting':'HIA insertion sort over every object and the explicitly marked type arrays',
              'structured_nodes':[{'kind':k,'flags':f,'data':d.decode('ascii') if type(d)is bytes else d} for k,f,d in table.nodes]}
    return source,metadata


def current_linear_helpers(nodes):
    """Inline only these exact linear HIA bodies in the current word profile.

    Actual arguments are lowered once in their original left-to-right order.
    Each load/store and checked primitive stays in order; no memory width,
    bound, table, JSON value, SHA round, or historical author is changed.
    """
    expected = ast.parse("""
def record(node:u64) -> u64:
    return 4096 + (node - 1) * 8
def u16(w:mutbuf, at:u64) -> u64:
    return byte(w, at) | (byte(w, at + 1) << 8)
def u32(w:mutbuf, at:u64) -> u64:
    return u16(w, at) | (u16(w, at + 2) << 16)
def sha_get32(w:mutbuf, index:u64) -> u64:
    return word_load(w, index) & 4294967295
def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value & 4294967295)
    return 0
def put(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value)
    return 0
""").body
    actual = {node.name: node for node in nodes}
    selected = {}
    for node in expected:
        if (node.name not in actual
                or ast.dump(actual[node.name], include_attributes=False)
                != ast.dump(node, include_attributes=False)):
            raise ValueError('current discovery linear helper body changed: ' + node.name)
        selected[node.name] = actual[node.name]
    return selected


# Only the complete reviewed current HIA program selects these two lowerings.
# Generic document() probes and both explicit historical metadata profiles keep
# their original helpers, memory widths, traps, and full generated bytes.
CURRENT_BOUNDED_AST_SHA256 = 'fb882ab9abab50780fd72e6b93624ca76b6194375f2b8132eb7e8e6218689d6f'
CURRENT_TABLE_SHA256 = '3741f6f3a6cd0ff41d01d9417813bc86130c43af100b9d8361554d78ee1a02aa'
CURRENT_TABLE_CALLERS = frozenset(('less_string', 'sort_tables', 'resolve', 'allowed', 'render'))
CURRENT_TABLE_WORD_HELPERS = r'''
def u16(w:mutbuf, at:u64) -> u64:
    return word_load(w, at) & 65535
def u32(w:mutbuf, at:u64) -> u64:
    return word_load(w, at) & 4294967295
'''


def current_table_bounds(table, schema_count):
    """Prove all original table references stay within the owned workspace.

    initialize writes these exact records before any read. sort_tables only
    permutes complete four-byte entries. resolve selects reviewed child IDs
    with the original version check; render keeps its original depth/index
    guards. The entire corresponding HIA AST is fixed separately below.
    Reading eight owned bytes and masking the low two/four preserves the
    narrow little-endian value; neither adjacent bytes nor any output change.
    """
    def require(condition):
        if not condition:
            raise ValueError('current discovery complete table bounds differ')
    require(type(schema_count) is int and schema_count in (8, 9))
    require(type(table.nodes) is list and 0 < len(table.nodes) < 65536)
    count = len(table.nodes)
    def child(value, *, string=False):
        require(type(value) is int and 1 <= value <= count)
        if string:
            require(table.nodes[value - 1][0] == 3)
    for kind, flags, data in table.nodes:
        require(type(kind) is int and 0 <= kind <= 9 and type(flags) is int)
        require(flags in (0, 1) if kind == 4 else flags == 0)
        if kind in (0, 1, 2):
            require(type(data) is int and 0 <= data < 65536)
            require(data == 0 if kind == 0 else data in (0, 1) if kind == 1 else True)
        elif kind == 3:
            require(type(data) is bytes and len(data) < 65536)
        elif kind == 4:
            require(type(data) is tuple and len(data) < 65536)
            for item in data:
                require(type(item) is tuple and len(item) == 2)
                entry, since = item
                child(entry, string=bool(flags))
                require(type(since) is int and 1 <= since <= schema_count)
        elif kind == 5:
            require(type(data) is tuple and len(data) < 65536)
            for item in data:
                require(type(item) is tuple and len(item) == 2)
                key, entry = item
                child(key, string=True)
                child(entry)
        elif kind in (6, 7, 8):
            require(type(data) is tuple and len(data) == (2 if kind == 8 else schema_count))
            for entry in data:
                child(entry)
        else:
            require(data == ())
    raw = table.encode()
    require(TABLE_BASE + len(raw) < STACK_BASE and STACK_BASE + 8 < WORK_BYTES
            and HEX_HASH + 64 < TABLE_BASE)
    return {'table_sha256': hashlib.sha256(raw).hexdigest(),
            'nodes': count, 'table_first': TABLE_BASE,
            'table_end': TABLE_BASE + len(raw),
            'every_widened_load_end_below': STACK_BASE + 8,
            'entry_workspace_minimum': WORK_BYTES,
            'all_child_ids_valid': True, 'sort_only_permuted_complete_entries': True}


CURRENT_HASH_INPUT_AST_SHA256 = '79e17a504ad38e81511b213ad2435a2fd473863063f88e55201ef32d80e727c8'
CURRENT_HASH_INPUT_SELECTED_AST_SHA256 = '86066dc7e356c1984d2e8750ec78955085df62f488e7d8e2159ff0687e1d36f4'
CURRENT_HASH_LOWERING_INPUT_AST_SHA256 = '1010b7d5f77e57a8c2a046ee726958446b3b3c15e13edaffff00437669cf6620'
CURRENT_HASH_INPUT_OLD = r'''value = 0
j = 0
while j < 4:
    value = value << 8 | padded_byte(w, block + i * 4 + j, padded, n)
    j = j + 1
'''
CURRENT_HASH_INPUT_NEW = r'''if block + i * 4 + 4 <= n:
    value = word_load(w, 65536 + block + i * 4)
    value = (value & 16711935) << 8 | (value >> 8 & 16711935)
    value = (value & 65535) << 16 | value >> 16
    j = 4
else:
    value = 0
    j = 0
    while j < 4:
        value = value << 8 | padded_byte(w, block + i * 4 + j, padded, n)
        j = j + 1
'''


def current_hash_input_words(node, *, inverse=False):
    """Lower one exact hash body after the complete current entry is bound.

    The entry has already required the complete 131072-byte workspace and
    n < 65536. The original block/i loops make index = block + 4*i a
    nonnegative multiple of four. In the full-word arm index+4 <= n, hence
    index <= 65528 and 65536+index+8 <= 131072. The low four bytes have the
    original big-endian value. Both shuffle masks remove every high-word bit
    before the result can enter SHA; it cannot affect a branch or an error.
    The padding arm is the complete original loop, including its final j=4.

    The generic SHA author and explicit historical discovery profiles do not
    select this lowering. The exact whole function is reversed and replayed,
    including every operation outside the one selected statement sequence.
    """
    import copy
    if type(inverse) is not bool:
        raise ValueError('current discovery hash direction must be explicit')
    encode = lambda value: ast.dump(value, include_attributes=False)
    digest = lambda value: hashlib.sha256(encode(value).encode()).hexdigest()
    old = ast.parse(CURRENT_HASH_INPUT_OLD).body
    new = ast.parse(CURRENT_HASH_INPUT_NEW).body

    def replace(value, before, after):
        found = []
        for owner in ast.walk(value):
            for _field, values in ast.iter_fields(owner):
                if isinstance(values, list):
                    for at in range(len(values) - len(before) + 1):
                        part = values[at:at + len(before)]
                        if (all(isinstance(item, ast.AST) for item in part)
                                and [encode(item) for item in part]
                                == [encode(item) for item in before]):
                            found.append((values, at))
        if len(found) != 1:
            raise ValueError('current discovery complete hash input sequence changed')
        values, at = found[0]
        values[at:at + len(before)] = copy.deepcopy(after)

    if not isinstance(node, ast.FunctionDef) or node.name != 'hash_json':
        raise ValueError('current discovery hash input owner changed')
    result = copy.deepcopy(node)
    if inverse:
        if digest(node) != CURRENT_HASH_INPUT_SELECTED_AST_SHA256:
            raise ValueError('current discovery complete selected hash body changed')
        replace(result, new, old)
        if digest(result) != CURRENT_HASH_INPUT_AST_SHA256:
            raise ValueError('current discovery complete original hash body changed')
        replay = copy.deepcopy(result)
        replace(replay, old, new)
        if encode(replay) != encode(node):
            raise ValueError('current discovery complete hash forward replay changed')
        original, selected = result, node
    else:
        if digest(node) != CURRENT_HASH_INPUT_AST_SHA256:
            raise ValueError('current discovery complete original hash body changed')
        replace(result, old, new)
        if digest(result) != CURRENT_HASH_INPUT_SELECTED_AST_SHA256:
            raise ValueError('current discovery complete selected hash body changed')
        restored = copy.deepcopy(result)
        replace(restored, new, old)
        if encode(restored) != encode(node):
            raise ValueError('current discovery complete hash inverse changed')
        original, selected = node, result
    return ast.fix_missing_locations(result), {
        'original_hash_ast_sha256': digest(original),
        'selected_hash_ast_sha256': digest(selected),
        'complete_hash_ast_inverse_identical': True,
        'complete_hash_ast_forward_replay_identical': True,
        'maximum_message_bytes': 65535,
        'input_index_alignment': 4,
        'maximum_full_word_index': 65528,
        'full_word_load_end_at_most': 131072,
        'loaded_high_word_bits_ignored': True,
        'partial_word_padding_loop_unchanged': True,
        'whole_native_delivery_qualified': False,
    }


def current_hash_input_lowering(nodes):
    """Apply the separate hash relation after the unchanged bounded selector."""
    import copy
    original = ast.Module(body=copy.deepcopy(nodes), type_ignores=[])
    encode = lambda value: ast.dump(value, include_attributes=False)
    before = hashlib.sha256(encode(original).encode()).hexdigest()
    if before != CURRENT_HASH_LOWERING_INPUT_AST_SHA256:
        raise ValueError('current discovery complete pre-hash program changed')
    selected = copy.deepcopy(original)
    index, = [i for i, node in enumerate(selected.body) if node.name == 'hash_json']
    selected.body[index], proof = current_hash_input_words(selected.body[index])
    restored = copy.deepcopy(selected)
    restored.body[index], replay_proof = current_hash_input_words(
        restored.body[index], inverse=True)
    if replay_proof != proof or encode(restored) != encode(original):
        raise ValueError('current discovery whole-program hash inverse changed')
    return selected.body, {
        'input_ast_sha256': before,
        'selected_ast_sha256': hashlib.sha256(encode(selected).encode()).hexdigest(),
        'complete_program_inverse_identical': True,
        'hash_input_words': proof,
        'all_other_functions_unchanged': True,
        'whole_native_delivery_qualified': False,
    }


def current_bounded_lowering(source):
    """Select a whole-program relation, not a name-based helper rewrite."""
    import copy
    original = ast.parse(source)
    digest = hashlib.sha256(ast.dump(original, include_attributes=False).encode()).hexdigest()
    if digest != CURRENT_BOUNDED_AST_SHA256:
        return original.body, frozenset(), None
    regenerated, _ = source_program()
    if ast.dump(ast.parse(regenerated), include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('current discovery bounded lowering lacks its actual table source')
    table, _, _ = structured_table()
    bounds = current_table_bounds(table, len(metadata_domain()[0]))
    if bounds['table_sha256'] != CURRENT_TABLE_SHA256:
        raise ValueError('current discovery bounded lowering table identity changed')
    selected = copy.deepcopy(original)
    entry = selected.body[0]
    if (entry.name != 'discovery' or
            [(p.arg, p.annotation.id) for p in entry.args.args]
            != [('s', 'readbuf'), ('o', 'mutbuf'), ('w', 'mutbuf')]):
        raise ValueError('current discovery distinct formal owner contract changed')
    before = ast.parse('''i = 0
while i < n:
    store(o, i, byte(w, 65536 + i))
    i = i + 1
''').body
    if ([ast.dump(n, include_attributes=False) for n in entry.body[-3:-1]]
            != [ast.dump(n, include_attributes=False) for n in before]
            or ast.unparse(entry.body[-1]) != 'return n'):
        raise ValueError('current discovery complete output copy loop changed')
    entry.body[-3:-1] = ast.parse('copy_disjoint(o, w, n)').body
    selected = ast.fix_missing_locations(selected)
    restored = copy.deepcopy(selected)
    restored.body[0].body[-2:-1] = copy.deepcopy(before)
    if ast.dump(restored, include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('current discovery complete bounded lowering inverse changed')
    calls = []
    for node in original.body:
        for value in ast.walk(node):
            if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                    and value.func.id in ('u16', 'u32')
                    and node.name not in ('u16', 'u32')):
                if node.name not in CURRENT_TABLE_CALLERS:
                    raise ValueError('current discovery table access caller changed')
                calls.append((node.name, ast.dump(value, include_attributes=False)))
    if len(calls) != len(set(calls)):
        raise ValueError('current discovery table access selection is not unique')
    proof = {'original_ast_sha256': digest,
             'selected_ast_sha256': hashlib.sha256(ast.dump(selected, include_attributes=False).encode()).hexdigest(),
             'complete_ast_inverse_identical': True, 'table_bounds': bounds,
             'table_call_sites': len(calls),
             'output_formal_mutable_loans_are_distinct': True,
             'original_output_and_workspace_guards_retained': True,
             'whole_native_delivery_qualified': False}
    return selected.body, frozenset(calls), proof



CURRENT_TEXT_INPUT_AST_SHA256 = '0f42e8b9b275e951e85bf074a975e01f55119d0179f236cce483f2dc3d20cd5c'
CURRENT_TEXT_SELECTED_AST_SHA256 = 'c82be3720095f3c0f0f63c4db061b1149bb24eb22dfa0ce952edc71ab39265a4'
CURRENT_TEXT_HELPERS = r'''
def quoted(w:mutbuf, at:u64, size:u64) -> u64:
    cursor = append(w, sha_get32(w, 2048), 34)
    if cursor < 65536:
        copied = 65536 - cursor
        if copied > size:
            copied = size
        move_within(w, 65536 + cursor, at, copied)
    cursor = cursor + size
    cursor = append(w, cursor, 34)
    sha_put32(w, 2048, cursor)
    return 0

def indent(w:mutbuf, depth:u64, pretty:u64) -> u64:
    if pretty == 1:
        cursor = append(w, sha_get32(w, 2048), 10)
        size = depth * 2
        if cursor < 65536:
            filled = 65536 - cursor
            if filled > size:
                filled = size
            fill_range(w, 65536 + cursor, filled, 32)
        cursor = cursor + size
        sha_put32(w, 2048, cursor)
    return 0
'''


def current_text_table_domain(table):
    """Prove the complete private string/read/write domain of this table.

    No request bytes become string payload. The entry initializes this exact
    table; sorting only permutes separate four-byte child records. The other
    string is the 64 lowercase hex bytes produced by the unchanged SHA writer.
    The complete current AST is independently pinned by the selector below.
    """
    bounds = current_table_bounds(table, len(metadata_domain()[0]))
    raw = table.encode()
    if hashlib.sha256(raw).hexdigest() != CURRENT_TABLE_SHA256:
        raise ValueError('current discovery text table identity changed')
    payload = TABLE_BASE + len(table.nodes) * 8
    strings, writes, depths = [], [], {}
    for identifier, (kind, flags, data) in enumerate(table.nodes, 1):
        children = ()
        if kind == 3:
            if not all(32 <= byte < 128 and byte not in (34, 92) for byte in data):
                raise ValueError('current discovery string requires escaping')
            strings.append((identifier, payload, len(data)))
            payload += len(data)
        elif kind == 4:
            children = tuple(child for child, _since in data)
            if flags:
                writes.append((payload, payload + len(data) * 4))
            payload += len(data) * 4
        elif kind == 5:
            children = tuple(child for pair in data for child in pair)
            writes.append((payload, payload + len(data) * 4))
            payload += len(data) * 4
        elif kind in (6, 7, 8):
            children = data
            payload += len(data) * 2
        if any(not 1 <= child < identifier for child in children):
            raise ValueError('current discovery table is not the complete acyclic child domain')
        depths[identifier] = 1 + max((depths[child] for child in children), default=0)
    if payload != TABLE_BASE + len(raw) or len(strings) != 317:
        raise ValueError('current discovery complete string payload layout changed')
    for _identifier, start, size in strings:
        if not TABLE_BASE <= start <= start + size <= payload < STACK_BASE:
            raise ValueError('current discovery string extent is not in the initialized table')
        if any(start < end and first < start + size for first, end in writes):
            raise ValueError('current discovery sorting can change a string payload')
    maximum_depth = max(depths.values())
    if maximum_depth > 32 or STACK_BASE + 32 * 40 > JSON_BASE:
        raise ValueError('current discovery complete renderer depth domain changed')
    if not (0 <= RAW_HASH and RAW_HASH + 32 <= HEX_HASH
            and HEX_HASH + 64 < COUNT_AT and COUNT_AT + 8 < TABLE_BASE
            and JSON_BASE + JSON_BYTES == WORK_BYTES):
        raise ValueError('current discovery private text regions changed')
    return {
        'table_sha256': bounds['table_sha256'], 'string_count': len(strings),
        'string_ranges': [list(row) for row in strings],
        'maximum_string_bytes': max(size for _identifier, _start, size in strings),
        'sortable_write_ranges': [list(row) for row in writes],
        'all_table_string_bytes_require_no_json_escape': True,
        'all_string_payloads_disjoint_from_sort_writes': True,
        'table_end': payload, 'maximum_table_depth': maximum_depth,
        'original_renderer_depth_limit': 32, 'maximum_indent_bytes': 64,
        'hex_string_range': [HEX_HASH, HEX_HASH + 64],
        'hex_nibble_domain': [0, 15], 'hex_ascii_ranges': [[48, 57], [97, 102]],
        'json_range': [JSON_BASE, JSON_BASE + JSON_BYTES],
        'counter_input_bits': 32, 'maximum_text_increment': 146,
    }


def current_text_lowering(nodes, *, inverse=False):
    """Select two exact private functions and reverse the complete program.

    The primitive range guards remain real HIA guards. A copy/fill occurs only
    below the original 65536-byte JSON cursor limit, and min(size, remaining)
    preserves every clipped write. Cursor arithmetic is below 2**32 + 146.
    The table and fixed HEX input extents are valid even when no bytes fit;
    skipped reads therefore have no trap or externally visible effect.

    Generic author probes and every explicit historical profile retain the
    original quoted/indent functions, including all escaping and byte loops.
    """
    import copy
    if type(inverse) is not bool:
        raise ValueError('current discovery text direction must be explicit')
    encode = lambda value: ast.dump(value, include_attributes=False)
    digest = lambda value: hashlib.sha256(encode(value).encode()).hexdigest()
    supplied = ast.Module(body=copy.deepcopy(nodes), type_ignores=[])
    required = CURRENT_TEXT_SELECTED_AST_SHA256 if inverse else CURRENT_TEXT_INPUT_AST_SHA256
    if digest(supplied) != required:
        raise ValueError('current discovery complete text program changed')
    source, _metadata = source_program()
    original, _calls, bounded = current_bounded_lowering(source)
    if bounded is None:
        raise ValueError('current discovery text entry lacks its bounded source')
    original, _hash = current_hash_input_lowering(original)
    original = ast.Module(body=original, type_ignores=[])
    if digest(original) != CURRENT_TEXT_INPUT_AST_SHA256:
        raise ValueError('current discovery complete text predecessor changed')
    table, _capabilities, _catalog = structured_table()
    domain = current_text_table_domain(table)
    by_name = {node.name: node for node in original.body}
    expected_hex = ast.parse('''def hex_digit(value:u64) -> u64:
    if value < 10:
        return value + 48
    return value + 87
''').body[0]
    if encode(by_name['hex_digit']) != encode(expected_hex):
        raise ValueError('current discovery original hex encoding changed')
    callers = {name: [] for name in ('quoted', 'indent')}
    for function in original.body:
        for call in ast.walk(function):
            if (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                    and call.func.id in callers):
                if function.name != 'render':
                    raise ValueError('current discovery text has an unproved caller')
                callers[call.func.id].append(encode(call))
    if len(callers['quoted']) != 2 or len(callers['indent']) != 3:
        raise ValueError('current discovery complete text call inventory changed')
    replacements = {node.name: node for node in ast.parse(CURRENT_TEXT_HELPERS).body}
    if set(replacements) != {'quoted', 'indent'}:
        raise ValueError('current discovery text function inventory changed')
    selected = copy.deepcopy(original)
    for index, function in enumerate(selected.body):
        if function.name in replacements:
            selected.body[index] = copy.deepcopy(replacements[function.name])
    if digest(selected) != CURRENT_TEXT_SELECTED_AST_SHA256:
        raise ValueError('current discovery complete selected text program changed')
    restored = copy.deepcopy(selected)
    for index, function in enumerate(restored.body):
        if function.name in replacements:
            restored.body[index] = copy.deepcopy(by_name[function.name])
    if encode(restored) != encode(original):
        raise ValueError('current discovery complete text inverse changed')
    wanted = selected if inverse else original
    if encode(supplied) != encode(wanted):
        raise ValueError('current discovery complete text source differs')
    result = original if inverse else selected
    replay = copy.deepcopy(original)
    for index, function in enumerate(replay.body):
        if function.name in replacements:
            replay.body[index] = copy.deepcopy(replacements[function.name])
    if encode(replay) != encode(selected):
        raise ValueError('current discovery complete text forward replay changed')
    return copy.deepcopy(result.body), {
        'input_ast_sha256': digest(original), 'selected_ast_sha256': digest(selected),
        'complete_program_inverse_identical': True,
        'complete_program_forward_replay_identical': True,
        'changed_functions': ['quoted', 'indent'],
        'all_other_functions_unchanged': True, 'complete_text_callers': callers,
        'table_and_private_regions': domain,
        'original_partial_output_clipping_retained': True,
        'primitive_complete_range_guards_retained': True,
        'final_json_documents_stored': 0, 'catalog_digests_stored': 0,
        'whole_native_delivery_qualified': False,
    }


class DiscoveryBuilder(Builder):
    def __init__(self, node, names, signatures, total_calls=frozenset(), *, inline_functions=None,
                 table_calls=frozenset(), bounded_current=False):
        super().__init__(node, names, signatures, total_calls)
        self.inline_functions = {} if inline_functions is None else inline_functions
        self.table_calls, self.bounded_current = table_calls, bounded_current

    def expr(self, node):
        if (self.bounded_current and isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name) and node.func.id == 'move_within'):
            if self.node.name != 'quoted' or len(node.args) != 4 or node.keywords:
                raise ValueError('current discovery complete string copy selection changed')
            buffer, destination, source, size = [self.expr(value) for value in node.args]
            self.op('buffer.move_within', [buffer, self.cast(destination, 'usize'),
                                          self.cast(source, 'usize'), self.cast(size, 'usize')])
            return None
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and (self.node.name, ast.dump(node, include_attributes=False)) in self.table_calls):
            original = self.inline_functions
            selected = {value.name: value for value in ast.parse(CURRENT_TABLE_WORD_HELPERS).body}
            self.inline_functions = {**original, **selected}
            try:
                return self._linear_expr(node)
            finally:
                self.inline_functions = original
        if (self.bounded_current and isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name) and node.func.id == 'copy_disjoint'):
            if self.node.name != 'discovery' or len(node.args) != 3 or node.keywords:
                raise ValueError('current discovery complete output copy selection changed')
            output, work, size = [self.expr(argument) for argument in node.args]
            shared = self.op('borrow.read', [work], 'readbuf')
            self.op('buffer.copy_range', [output, shared, self.c(0, 'usize'),
                                         self.c(JSON_BASE, 'usize'), self.cast(size, 'usize')])
            self.op('loan.end', [shared])
            return None
        return self._linear_expr(node)

    def _linear_expr(self, node):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in self.inline_functions):
            helper = self.inline_functions[node.func.id]
            if node.keywords or len(node.args) != len(helper.args.args):
                raise ValueError('current discovery inline argument inventory differs')
            arguments = [self.expr(argument) for argument in node.args]
            converted = [self.cast(value, parameter.annotation.id)
                         for value, parameter in zip(arguments, helper.args.args)]
            previous, block = self.env, self.block
            self.env = {parameter.arg: value
                        for parameter, value in zip(helper.args.args, converted)}
            try:
                for statement in helper.body[:-1]:
                    if not isinstance(statement, ast.Expr):
                        raise ValueError('current discovery inline body is not linear')
                    self.expr(statement.value)
                result = self.cast(self.expr(helper.body[-1].value), helper.returns.id)
                if self.block is not block:
                    raise ValueError('current discovery inline expression changed control flow')
                return result
            finally:
                self.env = previous
        if isinstance(node, ast.Call) and node.func.id == 'word_store':
            buffer, index, value = (self.expr(argument) for argument in node.args)
            return self.op('buffer.store.u64.le', [buffer, self.cast(index, 'usize'), value])
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.Mod, ast.FloorDiv):
            assert isinstance(node.right, ast.Constant) and node.right.value == 10
            left = self.expr(node.left)
            assert left[1] == 'u64'
            right = self.expr(node.right)
            operation = 'int.rem.checked' if isinstance(node.op, ast.Mod) else 'int.div.checked'
            return self.op(operation, [left, right], 'u64')
        return super().expr(node)

def document(source, *, module='cli_discovery_json', word_memory=False):
    nodes, table_calls, bounded = current_bounded_lowering(source) if word_memory else (ast.parse(source).body, frozenset(), None)
    if bounded is not None:
        nodes, _hash_input_proof = current_hash_input_lowering(nodes)
        nodes, _text_proof = current_text_lowering(nodes)
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    inline = current_linear_helpers(nodes) if word_memory else {}
    for node in nodes:
        b=DiscoveryBuilder(node,names,signatures,total,inline_functions=inline,
                           table_calls=table_calls,bounded_current=bounded is not None);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(x) for x in b.params],
                          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    schema = 'hepta.hia.program.v9' if word_memory else 'hepta.hia.program.v8'
    return compact_authoring_cfg({'schema':schema,'module':module,'functions':functions})


def standalone_capabilities_source():
    from tools.generate_hia_agent_stdio import writes

    capabilities = capabilities_from_source((BASE / 'hepta/cli.py').read_text())
    capabilities['implementation'] = 'hia_native'
    build = capabilities['build']
    build['selfhost']['hosted_cli_and_publication'] = False
    shared = build['auto_shared']
    shared['selection'] = 'admitted scalar Core or a supported SIMD kernel'
    shared['simd_target_isas'] = ['sse2', 'avx2', 'avx512']
    shared['simd_native_selection'] = {
        'applies_to': ['implicit', 'native'],
        'preference': ['avx512', 'avx2', 'sse2'],
        'scope': 'features and OS vector state enabled on every CPU in the current affinity mask',
    }
    shared['simd_kernels'] = ['sum_u8', 'all_zero_u8', 'copy_u8']
    build['native_shared'] = 'ordinary linked native ABI; ABI inventory checked, no machine verification claim'
    wire = (json.dumps(capabilities, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()
    source = f'''def capabilities(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 0 or length(o) < {len(wire)} or length(w) < 128:
        return 4294967293
{writes(wire)}    return {len(wire)}

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    index = 0
    while index < 8:
        store(o, at + index, value >> (8 * index))
        index = index + 1
    return 0
'''
    return render_assembly(document(source, module='native_core_entry_capabilities')).encode()

def identities():
    rows=[]
    for name in DEPENDENCIES:
        data=(BASE/name).read_bytes()
        rows.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
                     'git_blob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()})
    return rows

def generation(*, capabilities=None, schema_version=None):
    before=identities()
    source,metadata=source_program(capabilities=capabilities,schema_version=schema_version)
    data=document(source, word_memory=capabilities is None and schema_version is None)
    raw=render_assembly(data).encode('utf-8')
    counts={'functions':len(data['functions']),'blocks':sum(len(f['blocks']) for f in data['functions']),
            'operations':sum(len(b['ops']) for f in data['functions'] for b in f['blocks']),
            'max_ssa':max(sum(len(p['out']) for b in f['blocks'] for p in b['ops'])+len(f['params'])+
                          sum(len(b['params']) for b in f['blocks']) for f in data['functions'])}
    if not (counts['functions']<=128 and counts['blocks']<=1536 and counts['operations']<=8192
            and counts['max_ssa']<=2047 and len(raw)<=1048576):
        raise ValueError('discovery JSON authoring exceeds the unchanged compiler profile')
    if identities()!=before:
        raise ValueError('discovery JSON authoring input changed')
    return raw, {'schema':'hepta.hia.cli-discovery-json-generation.v1',
                 'scope':'SOURCE_GENERATION_NOT_RUNTIME_OR_COLD_QUALIFICATION',
                 'metadata_domain':'current_cli' if capabilities is None and schema_version is None else 'explicit_regression_input',
                 'schema_count':metadata['schema_count'],'instruction_records':metadata['instruction_records'],
                 'sources':before,'counts':counts,'source_bytes':len(raw),
                 'source_sha256':hashlib.sha256(raw).hexdigest(),
                 'table_sha256':metadata['table_sha256'],
                 'final_json_documents_stored':metadata['final_json_documents_stored'],
                 'catalog_digests_stored':metadata['catalog_digests_stored']}

def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--output',type=Path,default=TARGET)
    parser.add_argument('--standalone-capabilities', action='store_true')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args(argv)
    if args.standalone_capabilities:
        target = STANDALONE_CAPABILITIES if args.output == TARGET else args.output
        raw = standalone_capabilities_source()
        if not args.check:
            target.write_bytes(raw)
        if target.read_bytes() != raw:
            raise ValueError('standalone capabilities HIA differs from its authoring inputs')
        return
    raw,report=generation()
    if args.check:
        if args.output.read_bytes()!=raw:
            raise ValueError('discovery JSON HIA differs from its complete authoring inputs')
    else:
        args.output.write_bytes(raw)
        if args.output.read_bytes()!=raw:
            raise ValueError('discovery JSON publication readback differs')
    if args.report is not None:
        args.report.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=='__main__':main()
