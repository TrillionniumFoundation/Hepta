"""Compose exact native rank owner + recursive receipt + SHA into explicit HIA stage."""
from pathlib import Path
import argparse,ast,copy,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
LITS=[b'{"fixed_point":"signed-Q32-nearest-ties-even","resource":"',b'nanoseconds',b'microseconds',b'bytes',b'modeled-work',b'","risk":"probability","utility":"',b'"}',b'hia.ndu.discounted-path.q32.v1']
def literal_author():
    lines=['def receipt_lit(o:mutbuf, at:u64, kind:u64) -> u64:']
    for i,raw in enumerate(LITS):
        lines.append(f'    if kind == {i}:')
        for p in range(0,len(raw),8):
            v=raw[p:p+8]
            if len(v)==8:lines.append(f'        store_word(o, at + {p}, {int.from_bytes(v,"little")})')
            else:
                for j,x in enumerate(v,p):lines.append(f'        store(o, at + {j}, {x})')
        lines.append(f'        return at + {len(raw)}')
    lines.append('    return at')
    return "\n".join(lines)
HELPERS=r'''
def receipt_material_size(t:readbuf, kind:u64, row:u64) -> u64:
    if kind == 0:
        n = load_word(t, 96)
        resource = load_word(t, 232)
        if n < 1 or n > 128 or resource > 3:
            return 0
        size = 11
        if resource == 1 or resource == 3:
            size = 12
        if resource == 2:
            size = 5
        return LEN_UNITS + size + n
    if kind == 1:
        return LEN_COEFF
    if kind == 2:
        n = load_word(t, row)
        if n < 1 or n > 128:
            return 0
        return 32 + n
    return 0

def receipt_material(t:readbuf, buf:mutbuf, kind:u64, row:u64) -> u64:
    if kind == 0:
        at = receipt_lit(buf, 0, 0)
        at = receipt_lit(buf, at, 1 + load_word(t, 232))
        at = receipt_lit(buf, at, 5)
        n = load_word(t, 96)
        i = 0
        while i < n:
            store(buf, at + i, byte(t, 104 + i))
            i = i + 1
        at = receipt_lit(buf, at + n, 6)
        return at
    if kind == 1:
        return receipt_lit(buf, 0, 7)
    if kind == 2:
        p = 0
        while p < 32:
            store_word(buf, p, load_word(t, 64 + p))
            p = p + 8
        n = load_word(t, row)
        i = 0
        while i < n:
            store(buf, 32 + i, byte(t, row + 8 + i))
            i = i + 1
        return 32 + n
    return 0

def receipt_candidate_ok(c:readbuf, t:readbuf, row:u64, extent:u64) -> u64:
    h = load_word(c, 240)
    if h < 1 or h > 512 or extent != 248 + 80*h:
        return 0
    p = 0
    while p < 248:
        if load_word(c, p) != load_word(t, row + p):
            return 0
        p = p + 8
    return 1

def receipt_build(c:readbuf,t:readbuf,common:readbuf,snapshot_id:readbuf,out:mutbuf,row:u64,h:u64) -> u64:
    # Context: objective, snapshot+stable ID hash, coefficient, units, support.
    p = 0
    while p < 32:
        store_word(out, p, load_word(t, 32 + p))
        store_word(out, 32 + p, load_word(snapshot_id, p))
        store_word(out, 64 + p, load_word(common, 64 + p))
        store_word(out, 96 + p, load_word(common, 32 + p))
        store_word(out, 128 + p, load_word(c, 176 + p))
        p = p + 8
    store_word(out, 160, load_word(c, 232))
    store_word(out, 168, 18442449106413551616)
    store_word(out, 176, 4294967296000000)
    store_word(out, 184, h)
    i = 0
    while i < h:
        e = 192 + 88*i
        store_word(out, e, i + 1)
        p = 0
        while p < 80:
            store_word(out, e + 8 + p, load_word(c, 248 + 80*i + p))
            p = p + 8
        i = i + 1
    n = load_word(t, 0)
    vi = load_word(t, row + 256)
    vbase = 248 + 272*n + 8*vi
    dbase = 192 + 88*h
    i = 0
    while i <= h:
        store_word(out, dbase + 8*i, load_word(t, vbase + 8*i))
        i = i + 1
    # 4-byte canonical projection_count field is zero in the newly allocated owner.
    return 204 + 96*h

def receipt_commit(t:readbuf,common:readbuf,digests:readbuf,out:mutbuf,used:u64,n:u64) -> u32:
    total = used + 96 + 32*n
    if n < 1 or n > 128 or used > 108856 or total > length(out):
        return 4294966933
    p = 0
    while p < used:
        store_word(out, p, load_word(t,p))
        p = p + 8
    p = 0
    while p < 96:
        store_word(out, used + p, load_word(common,p))
        p = p + 8
    p = 0
    while p < 32*n:
        store_word(out, used + 96 + p, load_word(digests,p))
        p = p + 8
    return total
'''
def renamed(functions,prefix,shared=()):
    mapping={f['name']:(f['name'] if f['name'] in shared else prefix+f['name']) for f in functions}
    out=[]
    for fn in copy.deepcopy(functions):
        if fn['name'] in shared:continue
        fn['name']=mapping[fn['name']]
        for b in fn['blocks']:
            for op in b['ops']:
                if op['op']=='call':op['attrs']['function']=mapping[op['attrs']['function']]
        out.append(fn)
    return out,mapping
def generate():
    previous=assemble_program((HERE.parent/'hia_ndu_q32_native_rank_owner_20261224/q32_rank_owner.hepta').read_bytes()).as_dict()['functions']
    r=assemble_program((HERE.parent/'hia_ndu_q32_receipt_20261224/q32_receipt_frame.hepta').read_bytes()).as_dict()['functions']
    sha=assemble_program((ROOT/'examples/hia_bootstrap/sha256.hepta').read_bytes()).as_dict()['functions']
    shared=('q32_step','in_bounds')
    assert all(next(f for f in previous if f['name']==name)==next(f for f in r if f['name']==name) for name in shared)
    rr,rm=renamed(r,'receipt_core_',shared);ss,sm=renamed(sha,'receipt_sha_')
    source=literal_author()+"\n"+HELPERS.replace('LEN_UNITS',str(sum(len(LITS[i]) for i in (0,5,6)))).replace('LEN_COEFF',str(len(LITS[7])))
    nodes=ast.parse(source).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);funcs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        funcs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    helper=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'ndu_q32_receipt_owner','functions':funcs})
    originals=previous+rr+ss
    body=render_assembly({'schema':'hepta.hia.program.v9','module':'ndu_q32_receipt_owner','functions':originals+helper['functions']})
    raw=(body.replace('hia-asm.v1 ','hia-asm.v2 ',1).rstrip()+"\n"+(HERE/'owner.hia.inc').read_text()).encode()
    complete=assemble_program(raw)
    assert complete.as_dict()['functions'][:len(originals)]==originals
    return raw,complete
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw,program=generate();f=HERE/'q32_receipt_owner.hepta'
    if a.check:
        if f.read_bytes()!=raw:raise SystemExit('author changed')
    else:f.write_bytes(raw)
    body=program.as_dict();print({'core':program.sha256,'source':hashlib.sha256(raw).hexdigest(),'functions':len(body['functions']),'blocks':sum(len(f['blocks']) for f in body['functions']),'ops':sum(len(b['ops']) for f in body['functions'] for b in f['blocks'])})
if __name__=='__main__':main()
