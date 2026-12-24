"""Explicit HIA author of a bounded pure terminal merge materializer."""
import argparse,ast,json,sys
from hashlib import sha256
from pathlib import Path
# Explicit finite frame layout; all numeric fields little-endian u64.
MAGIC=int.from_bytes(b"HIA_TMI2","little")
OUT_MAGIC=int.from_bytes(b"HIA_TMM2","little")
MAX_BLOCKS=64;MAX_EDGES=128;BLOCK=320;EDGE=176
# Native op ordinal is exact sorted current Core opcode catalog, not host
# classification of terminal candidates. Input effect bits are independently
# framed from verified Core and only const or no-op can qualify.
SOURCE=r'''
def plan(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > 1048576:
        return 4294967295
    if load_word(s, 0) != IN_MAGIC or load_word(s, 8) != 1:
        return 4294967295
    n = load_word(s, 16)
    e = load_word(s, 24)
    if n == 0 or n > 64 or e > 128:
        return 4294967295
    estart = 32 + n * 320
    lens = estart + e * 176
    bodies = lens + n * 8
    if length(s) < bodies:
        return 4294967295
    if validate_graph(s, n, e, estart) == 0:
        return 4294967295
    if validate_bodies(s, n, lens, bodies) == 0:
        return 4294967295
    # Precompute exact compacted length WITHOUT touching mutable roots.
    kept = 0
    payload = 0
    i = 0
    while i < n:
        if representative(s, i) == i:
            kept = kept + 1
            payload = payload + load_word(s, lens + i * 8)
        i = i + 1
    output_size = 32 + kept * 328 + e * 176 + payload
    if length(w) < 512 or length(o) < output_size or length(o) > 1048576:
        return 4294967294
    materialize(s, o, w, n, e, kept)
    return output_size

def validate_bodies(s:readbuf, n:u64, lens:u64, bodies:u64) -> u64:
    left = length(s) - bodies
    i = 0
    while i < n:
        size = load_word(s, lens + i * 8)
        if size == 0 or size > left:
            return 0
        left = left - size
        i = i + 1
    if left != 0:
        return 0
    return 1

def representative(s:readbuf, i:u64) -> u64:
    a = 32 + i * 320
    kind = terminal_kind(s, a)
    if kind == 0:
        return i
    j = 0
    while j < i:
        if terminal_equal(s, a, 32 + j * 320, kind) == 1:
            return j
        j = j + 1
    return i

def copy_span(s:readbuf, o:mutbuf, src:u64, dst:u64, size:u64) -> u64:
    i = 0
    while i + 8 <= size:
        store_word(o, dst + i, load_word(s, src + i))
        i = i + 8
    while i < size:
        store(o, dst + i, byte(s, src + i))
        i = i + 1
    return 0

def materialize(s:readbuf, o:mutbuf, w:mutbuf, n:u64, e:u64, kept:u64) -> u64:
    store_word(o, 0, OUT_MAGIC)
    store_word(o, 8, 1)
    store_word(o, 16, kept)
    store_word(o, 24, e)
    materialize_blocks(s, o, w, n, e, kept)
    i = 0
    while i < e:
        at = 32 + n * 320 + i * 176
        dst = 32 + kept * 320 + i * 176
        store_word(o, dst, load_word(w, load_word(s, at) * 8))
        store_word(o, dst + 8, load_word(w, load_word(s, at + 8) * 8))
        copy_span(s, o, at + 16, dst + 16, 160)
        i = i + 1
    return 0

def materialize_blocks(s:readbuf, o:mutbuf, w:mutbuf, n:u64, e:u64, kept:u64) -> u64:
    lens = 32 + n * 320 + e * 176
    outlens = 32 + kept * 320 + e * 176
    cursor = lens + n * 8
    outcursor = outlens + kept * 8
    dense = 0
    i = 0
    while i < n:
        rep = representative(s, i)
        size = load_word(s, lens + i * 8)
        if rep == i:
            store_word(w, i * 8, dense)
            copy_span(s, o, 32 + i * 320, 32 + dense * 320, 320)
            store_word(o, outlens + dense * 8, size)
            copy_span(s, o, cursor, outcursor, size)
            outcursor = outcursor + size
            dense = dense + 1
        else:
            store_word(w, i * 8, load_word(w, rep * 8))
        cursor = cursor + size
        i = i + 1
    return 0

def validate_graph(s:readbuf, n:u64, e:u64, estart:u64) -> u64:
    i = 0
    while i < n:
        b = 32 + i * 320
        if validate_block(s, b) == 0:
            return 0
        f = load_word(s, b)
        label = load_word(s, b + 8)
        entry_count = 0
        j = 0
        while j < n:
            other = 32 + j * 320
            if load_word(s, other) == f:
                if j != i and load_word(s, other + 8) == label:
                    return 0
                entry_count = entry_count + load_word(s, other + 16)
            j = j + 1
        if entry_count != 1:
            return 0
        i = i + 1
    i = 0
    while i < e:
        a = estart + i * 176
        src = load_word(s, a)
        dst = load_word(s, a + 8)
        arm = load_word(s, a + 16)
        argc = load_word(s, a + 24)
        if src >= n or dst >= n or argc > 16 or arm == 0 or arm > 3:
            return 0
        sb = 32 + src * 320
        db = 32 + dst * 320
        if load_word(s, sb) != load_word(s, db) or argc != load_word(s, db + 24):
            return 0
        # Entry blocks and cross-function edges are not valid destinations.
        if load_word(s, db + 16) != 0:
            return 0
        term = load_word(s, sb + 232)
        if (term == 2 and arm != 1) or (term == 3 and arm == 1) or (term != 2 and term != 3):
            return 0
        j = 0
        while j < 16:
            t = byte(s, a + 32 + j)
            v = load_word(s, a + 48 + j * 8)
            if j < argc:
                if t != byte(s, db + 32 + j):
                    return 0
            else:
                if t != 0 or v != 0:
                    return 0
            j = j + 1
        i = i + 1
    # Every block's exact terminator/arm inventory; no omitted/duplicate edge.
    i = 0
    while i < n:
        term = load_word(s, 32 + i * 320 + 232)
        jumps = 0
        yes = 0
        no = 0
        j = 0
        while j < e:
            a = estart + j * 176
            if load_word(s, a) == i:
                arm = load_word(s, a + 16)
                if arm == 1:
                    jumps = jumps + 1
                if arm == 2:
                    yes = yes + 1
                if arm == 3:
                    no = no + 1
            j = j + 1
        if term == 2:
            if jumps != 1 or yes != 0 or no != 0:
                return 0
        else:
            if term == 3:
                if jumps != 0 or yes != 1 or no != 1:
                    return 0
            else:
                if jumps != 0 or yes != 0 or no != 0:
                    return 0
        i = i + 1
    return 1

def validate_block(s:readbuf, b:u64) -> u64:
    f = load_word(s, b)
    label = load_word(s, b + 8)
    entry = load_word(s, b + 16)
    n = load_word(s, b + 24)
    if f >= 128 or label >= 256 or entry > 1 or n > 16:
        return 0
    i = 0
    while i < 16:
        t = byte(s, b + 32 + i)
        v = load_word(s, b + 48 + i * 8)
        if i < n:
            if t == 0 or t > 16:
                return 0
            j = 0
            while j < i:
                if load_word(s, b + 48 + j * 8) == v:
                    return 0
                j = j + 1
        else:
            if t != 0 or v != 0:
                return 0
        i = i + 1
    if validate_op(s, b) == 0:
        return 0
    if validate_term(s, b) == 0:
        return 0
    return 1

def validate_op(s:readbuf, b:u64) -> u64:
    n = load_word(s, b + 24)
    ops = load_word(s, b + 176)
    op = load_word(s, b + 184)
    args = load_word(s, b + 192)
    outs = load_word(s, b + 200)
    out_id = load_word(s, b + 208)
    out_type = load_word(s, b + 216)
    literal = load_word(s, b + 224)
    attr_count = load_word(s, b + 256)
    effect_mask = load_word(s, b + 264)
    if ops > 8192 or effect_mask > 15:
        return 0
    if ops == 0:
        if op != 0 or args != 0 or outs != 0 or out_id != 0 or out_type != 0 or literal != 0 or attr_count != 0 or effect_mask != 0:
            return 0
    else:
        if op == 0 or op > OPCODE_COUNT or args > 16 or outs > 16 or attr_count > 16:
            return 0
        if outs != 1:
            if out_id != 0 or out_type != 0:
                return 0
        else:
            if out_type == 0 or out_type > 16:
                return 0
            k = 0
            while k < n:
                if load_word(s, b + 48 + k * 8) == out_id:
                    return 0
                k = k + 1
        if op != CONST_OPCODE and literal != 0:
            return 0
    return 1

def validate_term(s:readbuf, b:u64) -> u64:
    term = load_word(s, b + 232)
    ret_count = load_word(s, b + 240)
    ret_id = load_word(s, b + 248)
    cond_id = load_word(s, b + 304)
    ret_type = load_word(s, b + 312)
    if term == 0 or term > 4 or ret_count > 1:
        return 0
    if term == 1:
        if ret_count == 0:
            if ret_id != 0 or ret_type != 0:
                return 0
        else:
            if ret_type == 0 or ret_type > 16:
                return 0
    else:
        if ret_count != 0 or ret_id != 0 or ret_type != 0:
            return 0
    if term != 3 and cond_id != 0:
        return 0
    return 1

def return_slot(s:readbuf, b:u64) -> u64:
    n = load_word(s, b + 24)
    wanted = load_word(s, b + 248)
    i = 0
    while i < n:
        if load_word(s, b + 48 + i * 8) == wanted:
            if byte(s, b + 32 + i) == 1:
                return i
        i = i + 1
    return 16

def terminal_kind(s:readbuf, b:u64) -> u64:
    if load_word(s, b + 16) != 0 or load_word(s, b + 232) != 1 or load_word(s, b + 240) != 1 or load_word(s, b + 312) != 1 or load_word(s, b + 264) != 0:
        return 0
    ops = load_word(s, b + 176)
    if ops == 0:
        if return_slot(s, b) < 16:
            return 2
        return 0
    if ops == 1 and load_word(s, b + 184) == CONST_OPCODE and load_word(s, b + 192) == 0 and load_word(s, b + 200) == 1 and load_word(s, b + 216) == 1 and load_word(s, b + 256) == 1:
        if load_word(s, b + 208) == load_word(s, b + 248):
            return 1
    return 0

def terminal_equal(s:readbuf, a:u64, b:u64, kind:u64) -> u64:
    if load_word(s, a) != load_word(s, b) or terminal_kind(s, b) != kind:
        return 0
    n = load_word(s, a + 24)
    if n != load_word(s, b + 24):
        return 0
    i = 0
    while i < n:
        if byte(s, a + 32 + i) != byte(s, b + 32 + i):
            return 0
        i = i + 1
    if kind == 1:
        if load_word(s, a + 224) == load_word(s, b + 224):
            return 1
    if kind == 2:
        if return_slot(s, a) == return_slot(s, b):
            return 1
    return 0
'''
def generate(root,output):
    sys.path.insert(0,str(root))
    from hepta.hia_opcodes import OPCODES
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    opcode_ids={k:i+1 for i,k in enumerate(sorted(OPCODES))}
    source=SOURCE.replace("IN_MAGIC",str(MAGIC)).replace("OUT_MAGIC",str(OUT_MAGIC)).replace("CONST_OPCODE",str(opcode_ids["const"])).replace("OPCODE_COUNT",str(len(opcode_ids)))
    nodes=ast.parse(source).body;names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
    sigs={n.name:([x.annotation.id for x in n.args.args],n.returns.id) for n in nodes}
    f=[]
    for n in nodes:
        b=Builder(n,names,sigs,total_scalar_functions(nodes));b.statements(n.body)
        f.append({"name":names[n.name],"params":[b.param(x) for x in b.params],"returns":[b.returns],"effects":["read","write","trap"],"entry":"b0","blocks":b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({"schema":AUTHORING_SCHEMA,"module":"terminal_merge_materializer","functions":f}))
    result=render_assembly(doc).encode();assemble_program(result)
    max_arity=max(len(b["params"]) for f in doc["functions"] for b in f["blocks"])
    assert max_arity<=16, "original native per-block argument cap"
    assert all(len(f["params"])<=16 for f in doc["functions"]), "original native function argument cap"
    output.mkdir(mode=0o700)
    (output/"terminal_merge_materializer.hepta").write_bytes(result)
    report={"source_sha256":sha256(result).hexdigest(),"opcode_ids":opcode_ids,"function_names":names,
        "source_functions":len(f),"maximum_block_arity":max_arity,"blocks":sum(len(x["blocks"]) for x in doc["functions"]),"operations":sum(len(b["ops"]) for x in doc["functions"] for b in x["blocks"]),
        "frame":{"header_bytes":32,"block_bytes":BLOCK,"edge_bytes":EDGE,"max_blocks":MAX_BLOCKS,"max_edges":MAX_EDGES,"workspace_bytes":512},
        "authority":"DENY_ALL","default_changed":False}
    (output/"generation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();generate(a.root.resolve(),a.output.resolve())
