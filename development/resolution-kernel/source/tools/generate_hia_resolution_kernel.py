"""Author an isolated, search-free HIA resolution certificate kernel.

The input is one immutable HIARKQ01 packet: three little-endian u64 fields
give the complete HIAF3201 byte count, HIARSL01 byte count and literal-visit
budget. The two complete objects follow the 32-byte header. The reply is
HIARKR01 with status 0 (invalid), 1 (accepted) or 2 (budget exhausted).
No existing solver, admission route or qualification inventory uses this new
development role yet. Native lowering and correspondence remain obligations.
"""
from __future__ import annotations

import ast
from tools.hia_general_cnf_sha_sources import sha_source


CONSTANTS = {
    'REQUEST': int.from_bytes(b'HIARKQ01', 'little'),
    'REPLY': int.from_bytes(b'HIARKR01', 'little'),
    'FORMULA': int.from_bytes(b'HIAF3201', 'little'),
    'PROOF': int.from_bytes(b'HIARSL01', 'little'),
    'MAX_VARIABLES': (1 << 21) - 1,
    'MAX_CLAUSES': 1 << 20,
    'MAX_TOKENS': 1 << 24,
    'MAX_PROOF_BYTES': 128 << 20,
    'MAX_VISITS': 100_000_000,
    'CLAUSE_BASE': 4096,
    'MARK_BASE': 4096 + (16 << 20),
    'WORKSPACE': 4096 + (20 << 20),
    'SHA_BASE': 0,
}


BODY = r'''def resolution_kernel(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) < 128:
        return 4294967295
    at=0
    while at < 128:
        word_store(o,at,0)
        at=at+8
    word_store(o,0,REPLY)
    if length(s) < 32 or length(w) < WORKSPACE:
        return invalid(o,1)
    if word_load(s,0) != REQUEST:
        return invalid(o,2)
    formula_bytes=word_load(s,8)
    proof_bytes=word_load(s,16)
    budget=word_load(s,24)
    if formula_bytes < 32 or formula_bytes > 32+4*MAX_TOKENS:
        return invalid(o,3)
    if proof_bytes < 64 or proof_bytes > MAX_PROOF_BYTES:
        return invalid(o,3)
    if budget == 0 or budget > MAX_VISITS:
        return invalid(o,4)
    if length(s) != 32+formula_bytes+proof_bytes:
        return invalid(o,3)
    if word_load(s,32) != FORMULA:
        return invalid(o,5)
    variables=word_load(s,40)
    initial=word_load(s,48)
    tokens=word_load(s,56)
    if variables > MAX_VARIABLES or initial > MAX_CLAUSES or tokens > MAX_TOKENS:
        return invalid(o,6)
    if formula_bytes != 32+4*tokens:
        return invalid(o,6)
    proof=32+formula_bytes
    if word_load(s,proof) != PROOF:
        return invalid(o,7)
    steps=word_load(s,proof+40)
    final=word_load(s,proof+48)
    if word_load(s,proof+56) != 0 or steps > MAX_CLAUSES-initial:
        return invalid(o,8)
    if 32*steps > proof_bytes-64:
        return invalid(o,8)
    marks=2*variables+2
    used=tokens+marks
    if used > budget:
        return exhausted(o,0)
    word_store(o,24,initial)
    word_store(o,32,steps)
    word_store(o,40,final)
    word_store(o,48,variables)
    word_store(o,56,used)
    cursor=64
    start=64
    count=0
    clause=0
    while cursor < proof:
        literal=read32(s,cursor)
        if literal == 0:
            if clause >= initial:
                return invalid(o,9)
            word_store(w,CLAUSE_BASE+16*clause,start)
            word_store(w,CLAUSE_BASE+16*clause+8,count)
            clause=clause+1
            count=0
            start=cursor+4
        else:
            if literal < 2 or literal > 2*variables+1:
                return invalid(o,10)
            count=count+1
        cursor=cursor+4
    if count != 0 or clause != initial:
        return invalid(o,9)
    hash_range(s,w,32,formula_bytes)
    at=0
    while at < 32:
        value=byte(w,1536+at)
        if value != byte(s,proof+8+at):
            return invalid(o,11)
        store(o,64+at,value)
        at=at+1
    fill_range(w,MARK_BASE,marks,0)
    cursor=proof+64
    step=0
    while step < steps:
        if length(s)-cursor < 32:
            return invalid(o,12)
        left=word_load(s,cursor)
        right=word_load(s,cursor+8)
        pivot=word_load(s,cursor+16)
        amount=word_load(s,cursor+24)
        cursor=cursor+32
        if left >= initial+step or right >= initial+step:
            return invalid(o,13)
        if pivot == 0 or pivot > variables:
            return invalid(o,14)
        if amount > MAX_TOKENS or 4*amount > length(s)-cursor:
            return invalid(o,12)
        left_start=word_load(w,CLAUSE_BASE+16*left)
        left_count=word_load(w,CLAUSE_BASE+16*left+8)
        right_start=word_load(w,CLAUSE_BASE+16*right)
        right_count=word_load(w,CLAUSE_BASE+16*right+8)
        needed=3*(left_count+right_count)+2*amount
        if needed > budget-used:
            return exhausted(o,used)
        used=used+needed
        word_store(o,56,used)
        positive=2*pivot
        negative=positive+1
        left_pivot=mark_parent(s,w,left_start,left_count,positive)
        right_pivot=mark_parent(s,w,right_start,right_count,negative)
        if left_pivot == 0 or right_pivot == 0:
            return invalid(o,15)
        index=0
        while index < amount:
            literal=read32(s,cursor+4*index)
            if literal < 2 or literal > 2*variables+1:
                return invalid(o,10)
            marker=byte(w,MARK_BASE+literal)
            if (marker&1) == 0:
                return invalid(o,16)
            store(w,MARK_BASE+literal,marker|2)
            index=index+1
        if complete_parent(s,w,left_start,left_count,positive) == 0:
            return invalid(o,16)
        if complete_parent(s,w,right_start,right_count,negative) == 0:
            return invalid(o,16)
        clear_parent(s,w,left_start,left_count)
        clear_parent(s,w,right_start,right_count)
        clear_parent(s,w,cursor,amount)
        word_store(w,CLAUSE_BASE+16*(initial+step),cursor)
        word_store(w,CLAUSE_BASE+16*(initial+step)+8,amount)
        cursor=cursor+4*amount
        step=step+1
    if cursor != length(s):
        return invalid(o,17)
    if final >= initial+steps:
        return invalid(o,18)
    if word_load(w,CLAUSE_BASE+16*final+8) != 0:
        return invalid(o,18)
    hash_range(s,w,proof,proof_bytes)
    at=0
    while at < 32:
        store(o,96+at,byte(w,1536+at))
        at=at+1
    word_store(o,8,1)
    return 128

def invalid(o:mutbuf,reason:u64) -> u32:
    word_store(o,8,0)
    word_store(o,16,reason)
    return 128

def exhausted(o:mutbuf,used:u64) -> u32:
    word_store(o,8,2)
    word_store(o,16,19)
    word_store(o,56,used)
    return 128

def read32(s:readbuf,at:u64) -> u64:
    return byte(s,at)|(byte(s,at+1)<<8)|(byte(s,at+2)<<16)|(byte(s,at+3)<<24)

def mark_parent(s:readbuf,w:mutbuf,start:u64,count:u64,drop:u64) -> u64:
    index=0
    found=0
    while index < count:
        literal=read32(s,start+4*index)
        if literal == drop:
            found=1
        else:
            store(w,MARK_BASE+literal,byte(w,MARK_BASE+literal)|1)
        index=index+1
    return found

def complete_parent(s:readbuf,w:mutbuf,start:u64,count:u64,drop:u64) -> u64:
    index=0
    while index < count:
        literal=read32(s,start+4*index)
        if literal != drop:
            if (byte(w,MARK_BASE+literal)&2) == 0:
                return 0
        index=index+1
    return 1

def clear_parent(s:readbuf,w:mutbuf,start:u64,count:u64) -> u64:
    index=0
    while index < count:
        literal=read32(s,start+4*index)
        store(w,MARK_BASE+literal,0)
        index=index+1
    return 0

def hash_range(s:readbuf,w:mutbuf,start:u64,size:u64) -> u64:
    sha_initialize(w)
    cursor=0
    while size-cursor >= 64:
        index=0
        while index < 64:
            word_store(w,1112+index,word_load(s,start+cursor+index))
            index=index+8
        sha_compress(w)
        cursor=cursor+64
    used=size-cursor
    index=0
    while index < 64:
        store(w,1112+index,0)
        index=index+1
    index=0
    while index < used:
        store(w,1112+index,byte(s,start+cursor+index))
        index=index+1
    store(w,1112+used,128)
    if used >= 56:
        sha_compress(w)
        index=0
        while index < 64:
            store(w,1112+index,0)
            index=index+1
    bits=size*8
    index=0
    while index < 8:
        store(w,1175-index,(bits>>(8*index))&255)
        index=index+1
    sha_compress(w)
    index=0
    while index < 8:
        value=word_load(w,1024+8*index)
        store(w,1536+4*index,(value>>24)&255)
        store(w,1537+4*index,(value>>16)&255)
        store(w,1538+4*index,(value>>8)&255)
        store(w,1539+4*index,value&255)
        index=index+1
    return 0
'''


def policy_source():
    class Bind(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in CONSTANTS:
                return ast.copy_location(ast.Constant(CONSTANTS[node.id]), node)
            return node
    module = ast.fix_missing_locations(Bind().visit(ast.parse(BODY + '\n' + sha_source())))
    names = [node.name for node in module.body]
    assert len(names) == len(set(names))
    return ast.unparse(module) + '\n'


def source_document():
    from tools.generate_hia_cold_document import document, BulkWordBuilder

    class ResolutionBuilder(BulkWordBuilder):
        """Expose the existing Core big-endian load used by the retained SHA role."""
        def expr(self, node):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == 'word_load_be'):
                args = [self.expr(value) for value in node.args]
                assert len(args) == 2
                return self.op('buffer.load.u64.be',
                               [args[0], self.cast(args[1], 'usize')], 'u64')
            return super().expr(node)

    return document(policy_source(), 'resolution_kernel', builder_type=ResolutionBuilder)
