"""Explicit HIA-owned bounded author CFG parameter-liveness worklist."""
import argparse,ast,json,sys
from hashlib import sha256
from pathlib import Path
MAGIC=int.from_bytes(b'HIA_LIV1','little');OUT_MAGIC=int.from_bytes(b'HIA_LVO1','little')
MAX_SLOTS=4096;MAX_USES=32768;MAX_ARCS=32768
SOURCE=r'''
def plan(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 40 or length(s) > 1048576:
        return 4294967295
    if load_word(s, 0) != IN_MAGIC or load_word(s, 8) != 1:
        return 4294967295
    n = load_word(s, 16)
    u = load_word(s, 24)
    m = load_word(s, 32)
    if n > 4096 or u > 32768 or m > 32768:
        return 4294967295
    us = 40 + n * 16
    es = us + u * 16
    if length(s) != es + m * 16:
        return 4294967295
    if validate(s, n, u, m, us, es) == 0:
        return 4294967295
    if length(o) < 32 + n or length(o) > 1048576 or length(w) < (n * 2 + 1) * 8 or length(w) > 1048576:
        return 4294967294
    store_word(o, 0, OUT_MAGIC)
    store_word(o, 8, 1)
    store_word(o, 16, n)
    tail = seed(s, o, w, n, u, us)
    index_arcs(s, w, n, m, es)
    total = propagate(s, o, w, n, es, tail)
    store_word(o, 24, total)
    return 32 + n

def validate(s:readbuf, n:u64, u:u64, m:u64, us:u64, es:u64) -> u64:
    i = 0
    while i < n:
        t = load_word(s, 40 + i * 16)
        e = load_word(s, 48 + i * 16)
        if t == 0 or t > 16 or e > 1:
            return 0
        i = i + 1
    i = 0
    while i < u:
        p = load_word(s, us + i * 16)
        k = load_word(s, us + i * 16 + 8)
        if p >= n or k == 0 or k > 3:
            return 0
        i = i + 1
    i = 0
    prev = 0
    prev_dst = 0
    while i < m:
        a = load_word(s, es + i * 16)
        b = load_word(s, es + i * 16 + 8)
        if a >= n or b >= n:
            return 0
        if i != 0:
            if a < prev or (a == prev and b < prev_dst):
                return 0
        prev = a
        prev_dst = b
        i = i + 1
    return 1

def seed(s:readbuf, o:mutbuf, w:mutbuf, n:u64, u:u64, us:u64) -> u64:
    i = 0
    tail = 0
    while i < n:
        t = load_word(s, 40 + i * 16)
        e = load_word(s, 48 + i * 16)
        store(o, 32 + i, 0)
        if e == 1 or (t >= 6 and t <= 9):
            store(o, 32 + i, 1)
            store_word(w, tail * 8, i)
            tail = tail + 1
        i = i + 1
    i = 0
    while i < u:
        p = load_word(s, us + i * 16)
        if byte(o, 32 + p) == 0:
            store(o, 32 + p, 1)
            store_word(w, tail * 8, p)
            tail = tail + 1
        i = i + 1
    return tail

def index_arcs(s:readbuf, w:mutbuf, n:u64, m:u64, es:u64) -> u64:
    i = 0
    j = 0
    while i <= n:
        while j < m and load_word(s, es + j * 16) < i:
            j = j + 1
        store_word(w, (n + i) * 8, j)
        i = i + 1
    return 0

def propagate(s:readbuf, o:mutbuf, w:mutbuf, n:u64, es:u64, tail:u64) -> u64:
    head = 0
    while head < tail:
        a = load_word(w, head * 8)
        j = load_word(w, (n + a) * 8)
        end = load_word(w, (n + a + 1) * 8)
        while j < end:
            b = load_word(s, es + j * 16 + 8)
            if byte(o, 32 + b) == 0:
                store(o, 32 + b, 1)
                store_word(w, tail * 8, b)
                tail = tail + 1
            j = j + 1
        head = head + 1
    return tail
'''
def generate(root,output):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    code=SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT_MAGIC))
    nodes=ast.parse(code).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    fs=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body)
        fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_liveness_worklist','functions':fs}))
    raw=render_assembly(doc).encode();assemble_program(raw)
    arity=max(len(b['params']) for f in doc['functions'] for b in f['blocks'])
    assert arity<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    output.mkdir(mode=0o700)
    (output/'author_liveness_worklist.hepta').write_bytes(raw)
    (output/'generation.json').write_text(json.dumps({'source_sha256':sha256(raw).hexdigest(),'functions':names,'maximum_block_arity':arity,'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),'max_slots':MAX_SLOTS,'max_uses':MAX_USES,'max_arcs':MAX_ARCS,'authority':'DENY_ALL','default_changed':False},indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();generate(a.root.resolve(),a.output.resolve())
