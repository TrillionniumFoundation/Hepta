"""Generate the v1 continuation frontend from the selected current Core.

The native frontend keeps its original input extent and SHA256 validation.
Only the selected current packer source is accepted; no v2 interface is assumed.
"""
from __future__ import annotations

import ast
import copy
from hashlib import sha256
from pathlib import Path

from tools.generate_hia_continuation import packer_source
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_direct_load_plan import LinkerBuilder
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools.generate_hia_sha256_stream import source_program
from tools.generate_hia_sha256 import INITIAL, ROUND
from hepta.hia_agent_assembly import render_assembly

PACKER = "examples/hia_bootstrap/continuation_inprocess_packer.hepta"
INPROCESS_ADAPTER = "tools/hia_continuation_inprocess.S"
SOURCE_PATH = "examples/hia_bootstrap/source_worker_continuation_pack.hepta"
WORD_LOAD_SOURCE = "\ndef word_load(w:mutbuf, at:u64) -> u64:\n    value = 0\n    i = 0\n    while i < 8:\n        value = value | (byte(w, at + i) << (i * 8))\n        i = i + 1\n    return value\n"

ENTRY=r'''def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 33554432 or length(w) < 2097152:
        return 17
    phase = word_load(w, 0)
    mode = word_load(w, 16)
    if phase == 0 and mode == 0:
        if length(s) != 21 or header(s, 0) != 1 or header(s, 8) != 5:
            return 16
        if byte(s, 16) != 98 or byte(s, 17) != 117 or byte(s, 18) != 105 or byte(s, 19) != 108 or byte(s, 20) != 100:
            return 16
        put(w, 16, 1)
        return 0
    if phase == 2 and mode == 3:
        return 3
    if phase != 1 or mode != 1 or length(s) < 96 or length(s) > 67108864 or header(s, 0) != MAGIC:
        return 16
    source_size = header(s, 8)
    if source_size != SOURCE_BYTES or source_size > length(s) - 88:
        return 16
    constants(w)
    digest(s, o, w, 16, source_size, 16777216)
    i = 0
    while i < 32:
        if byte(o, 16777216 + i) != byte(w, 16384 + i):
            return 16
        i = i + 1
    result = widen(original_pack(s, o, w))
    if result == 0 or result > 33554432:
        return 16
    put(w, 0, 1)
    put(w, 16, 3)
    put(w, 88, result)
    return 0

def widen(v:u32) -> u64:
    return v

def header(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put(w:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(w, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0
'''


def sha_functions():
    nodes = [n for n in ast.parse(source_program()).body if n.name != 'stream']
    names = {n.name: 'sha_' + n.name for n in nodes}
    class Rename(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            node = copy.deepcopy(node)
            node.name = names[node.name]
            return self.generic_visit(node)
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                name = node.func.id
                if name in ('byte', 'store', 'word_load') and isinstance(node.args[0], ast.Name) and node.args[0].id == 'w':
                    node.args[1] = ast.BinOp(left=ast.Constant(value=4096), op=ast.Add(), right=node.args[1])
                if name in names:
                    node.func.id = names[name]
            return node
    text = '\n' + '\n\n'.join(ast.unparse(ast.fix_missing_locations(Rename().visit(n))) for n in nodes) + '\n'
    text += '\ndef digest(s:readbuf, o:mutbuf, w:mutbuf, start:u64, count:u64, out:u64) -> u64:\n'
    for i, value in enumerate(ROUND):
        text += f'    sha_put(w, {i * 8}, {value})\n'
    for i, value in enumerate(INITIAL):
        text += f'    sha_put(w, {1024 + i * 8}, {value})\n'
    text += '''    used = 0
    i = 0
    while i < count:
        store(w, 5208 + used, byte(s, start + i))
        used = used + 1
        if used == 64:
            sha_compress(w)
            used = 0
        i = i + 1
    store(w, 5208 + used, 128)
    used = used + 1
    while used != 56:
        if used == 64:
            sha_compress(w)
            used = 0
        else:
            store(w, 5208 + used, 0)
            used = used + 1
    bits = count << 3
    i = 0
    while i < 8:
        store(w, 5264 + i, (bits >> ((7 - i) * 8)) & 255)
        i = i + 1
    sha_compress(w)
    i = 0
    while i < 8:
        value = sha_get(w, 1024 + i * 8)
        j = 0
        while j < 4:
            store(o, out + i * 4 + j, (value >> ((3 - j) * 8)) & 255)
            j = j + 1
        i = i + 1
    return 0
'''
    mutable = text[text.index('\ndef digest('):].replace('digest(s:readbuf, o:mutbuf', 'digest_mut(o:mutbuf', 1).replace('byte(s, start + i)', 'byte(o, start + i)')
    return text + mutable


def policy_source(raw):
    if type(raw) is not bytes or not raw:
        raise ValueError('captured current inprocess packer bytes required')
    original_source=packer_source(in_process=True)
    expected = render_assembly(document(original_source, 'continuation_inprocess_packer')).encode()
    if raw != expected:
        raise ValueError('captured packer differs from the selected current author')
    magic=b'HIAWCP01'
    pin=sha256(raw).digest()
    original=ast.parse(original_source).body
    names={n.name:'original_'+n.name for n in original}
    assert original[0].name=='pack'
    class Offset(ast.NodeTransformer):
        def visit_FunctionDef(self,n):
            n=copy.deepcopy(n);self.types={p.arg:p.annotation.id for p in n.args.args};n.name=names[n.name];return self.generic_visit(n)
        def offset(self,arg):
            return ast.BinOp(left=ast.Constant(value=16),op=ast.Add(),right=ast.Call(func=ast.Name(id='header',ctx=ast.Load()),args=[copy.deepcopy(arg),ast.Constant(value=8)],keywords=[]))
        def visit_Call(self,n):
            n=self.generic_visit(n)
            if isinstance(n.func,ast.Name):
                name=n.func.id
                if name=='length' and isinstance(n.args[0],ast.Name) and self.types.get(n.args[0].id)=='readbuf':
                    return ast.BinOp(left=n,op=ast.Sub(),right=self.offset(n.args[0]))
                if name in ('byte','word_load') and isinstance(n.args[0],ast.Name) and self.types.get(n.args[0].id)=='readbuf':
                    n.args[1]=ast.BinOp(left=self.offset(n.args[0]),op=ast.Add(),right=n.args[1])
                if name in names:n.func.id=names[name]
            return n
    source=ENTRY.replace('MAGIC',str(int.from_bytes(magic,'little'))).replace('SOURCE_BYTES',str(len(raw)))
    source+='\n'+'\n\n'.join(ast.unparse(ast.fix_missing_locations(Offset().visit(n))) for n in original)+'\n'
    source+='\ndef constants(w:mutbuf) -> u64:\n'
    for i in range(0,32,8):source+=f'    put(w, {16384+i}, {int.from_bytes(pin[i:i+8],"little")})\n'
    source+='    return 0\n'+sha_functions()
    return source


def render(capture, root, rows):
    # Resolve all current authoring dependencies through the same closed reader.
    from tools.hia_current_worker_manifest import _current, _current_import
    pins = {}
    for name in ("tools.generate_hia_continuation", "tools.generate_hia_artifact_publication",
                 "tools.generate_hia_direct_load_plan",
                 "tools.generate_hia_selfhost", "tools.generate_hia_sha256_stream",
                 "tools.generate_hia_sha256", "hepta.hia_agent_assembly"):
        _current_import(capture, root, rows, name, pins)
    _current(capture, root, rows, INPROCESS_ADAPTER, pins)
    raw = _current(capture, root, rows, PACKER, pins)
    nodes = ast.parse(policy_source(raw) + WORD_LOAD_SOURCE).body
    names = {n.name: "f" + str(i) for i, n in enumerate(nodes)}
    if len(names) != len(nodes):
        raise ValueError("continuation frontend function names collide")
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append(dict(name=names[node.name], params=[builder.param(a) for a in builder.params],
            returns=[builder.returns], effects=["read", "write", "trap"], entry="b0", blocks=builder.blocks))
    document = compact_authoring_cfg(dict(schema="hepta.hia.program.v9",
        module="source_worker_continuation_pack", functions=functions))
    text = render_assembly(document)
    return text.encode(), dict(schema="hepta.hia.current-worker-continuation-frontend.v1",
        source_path=SOURCE_PATH, source_bytes=len(text.encode()),
        source_sha256=sha256(text.encode()).hexdigest(), packer_source=PACKER,
        packer_sha256=sha256(raw).hexdigest(), input_magic="HIAWCP01",
        current_authoring_source_pins=pins, current_packer_reconstructed=True,
        inprocess_adapter=INPROCESS_ADAPTER, native_execution=False,
        complete_worker_qualified=False)
