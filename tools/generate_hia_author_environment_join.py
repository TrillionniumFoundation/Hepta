"""Author the separate native bounded ordered two-edge join plan."""
import argparse,ast,json,sys
from hashlib import sha256
from pathlib import Path
MAGIC=int.from_bytes(b'HIA_JN01','little');OUT_MAGIC=int.from_bytes(b'HIA_JO01','little')
SOURCE=r'''
def plan(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 48 or length(s) > 1048576:
        return 4294967295
    if load_word(s, 0) != IN_MAGIC or load_word(s, 8) != 1:
        return 4294967295
    yl = load_word(s, 16)
    nl = load_word(s, 24)
    yn = load_word(s, 32)
    nn = load_word(s, 40)
    if yl > 1 or nl > 1 or yn > 256 or nn > 256:
        return 4294967295
    ns = 48 + yn * 8
    if length(s) != ns + nn * 8:
        return 4294967295
    if unique(s, 48, yn) == 0 or unique(s, ns, nn) == 0:
        return 4294967295
    a = yl + nl * 2
    count = 0
    if a == 1:
        count = yn
    if a == 2:
        count = nn
    if a == 3:
        count = common_count(s, yn, ns, nn)
    need = 32 + count * 8
    if length(o) < need or length(o) > 1048576 or length(w) > 1048576:
        return 4294967294
    store_word(o, 0, OUT_MAGIC)
    store_word(o, 8, 1)
    store_word(o, 16, a)
    store_word(o, 24, count)
    if a == 1:
        emit_single(s, o, 48, yn)
    if a == 2:
        emit_single(s, o, ns, nn)
    if a == 3:
        emit_common(s, o, yn, ns, nn)
    return need

def contains(s:readbuf, start:u64, count:u64, ident:u64) -> u64:
    i = 0
    while i < count:
        if load_word(s, start + i * 8) == ident:
            return 1
        i = i + 1
    return 0

def unique(s:readbuf, start:u64, count:u64) -> u64:
    i = 0
    while i < count:
        ident = load_word(s, start + i * 8)
        if contains(s, start, i, ident) == 1:
            return 0
        i = i + 1
    return 1

def common_count(s:readbuf, yn:u64, ns:u64, nn:u64) -> u64:
    i = 0
    count = 0
    while i < yn:
        if contains(s, ns, nn, load_word(s, 48 + i * 8)) == 1:
            count = count + 1
        i = i + 1
    return count

def emit_single(s:readbuf, o:mutbuf, start:u64, count:u64) -> u64:
    i = 0
    while i < count:
        store_word(o, 32 + i * 8, load_word(s, start + i * 8))
        i = i + 1
    return 0

def emit_common(s:readbuf, o:mutbuf, yn:u64, ns:u64, nn:u64) -> u64:
    i = 0
    j = 0
    while i < yn:
        ident = load_word(s, 48 + i * 8)
        if contains(s, ns, nn, ident) == 1:
            store_word(o, 32 + j * 8, ident)
            j = j + 1
        i = i + 1
    return 0
'''

def generate(root):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,fold_authoring_constants,total_scalar_functions,AUTHORING_SCHEMA
    nodes=ast.parse(SOURCE.replace('IN_MAGIC',str(MAGIC)).replace('OUT_MAGIC',str(OUT_MAGIC))).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
    for n in nodes:
        b=Builder(n,names,sigs,total);b.statements(n.body)
        functions.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],
            'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc=fold_authoring_constants(compact_authoring_cfg({'schema':AUTHORING_SCHEMA,'module':'author_environment_join','functions':functions}))
    raw=render_assembly(doc).encode();assemble_program(raw)
    arity=max(len(b['params']) for f in doc['functions'] for b in f['blocks'])
    assert arity<=16 and all(len(f['params'])<=16 for f in doc['functions'])
    return raw,{'source_sha256':sha256(raw).hexdigest(),'functions':names,'maximum_block_arity':arity,
        'blocks':sum(len(f['blocks']) for f in doc['functions']),'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
        'max_keys_per_edge':256,'native_authority':False,'default_changed':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw,meta=generate(a.root.resolve())
    if a.check:assert a.output.read_bytes()==raw
    else:a.output.write_bytes(raw)
    print(json.dumps(meta,sort_keys=True))
if __name__=='__main__':main()
