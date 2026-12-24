"""Compose exact prior HIA Core stages with an explicit new owned orchestrator."""
from pathlib import Path
import argparse,ast,sys,hashlib
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
STAGES=("hia_ndu_q32_owned_wire_20261224/q32_owned_wire.hepta","hia_ndu_q32_numeric_path_20261224/q32_path.hepta","hia_ndu_q32_rank_20261224/q32_rank.hepta")
HELPERS=r'''
def stage_row(i:u64) -> u64:
    return 248 + i * 272

def stage_id_less(t:readbuf, i:u64, j:u64) -> u64:
    a = stage_row(i) + 8
    b = stage_row(j) + 8
    k = 0
    while k < 128:
        ca = byte(t, a + k)
        cb = byte(t, b + k)
        if ca < cb:
            return 1
        if ca > cb:
            return 0
        k = k + 1
    return 0

def stage_sort(t:readbuf, o:mutbuf, n:u64) -> u64:
    i = 0
    while i < n:
        store_word(o, i * 8, i)
        i = i + 1
    i = 1
    while i < n:
        j = i
        active = 1
        while j > 0 and active == 1:
            right = load_word(o, j * 8)
            left = load_word(o, (j - 1) * 8)
            if stage_id_less(t, right, left) == 0:
                active = 0
            else:
                store_word(o, j * 8, left)
                store_word(o, (j - 1) * 8, right)
                j = j - 1
        i = i + 1
    return 0

def stage_pack_path(c:readbuf, p:mutbuf, h:u64) -> u64:
    store_word(p, 0, h)
    store_word(p, 8, load_word(c, 232))
    i = 0
    while i < h:
        store_word(p, 16 + 16 * i, load_word(c, 312 + 80 * i))
        store_word(p, 24 + 16 * i, load_word(c, 320 + 80 * i))
        i = i + 1
    return 0

def stage_record(c:readbuf, v:readbuf, t:mutbuf, ordinal:u64, h:u64, used:u64) -> u64:
    row = stage_row(ordinal)
    p = 0
    while p < 248:
        store_word(t, row + p, load_word(c, p))
        p = p + 8
    store_word(t, row + 248, ordinal)
    store_word(t, row + 256, used)
    store_word(t, row + 264, load_word(v, 0))
    i = 0
    while i <= h:
        store_word(t, 35064 + 8 * (used + i), load_word(v, 8 * i))
        i = i + 1
    store_word(t, 240, used + h + 1)
    return 0

def stage_rank_input(t:readbuf, order:readbuf, r:mutbuf, n:u64) -> u64:
    store_word(r, 0, n)
    store_word(r, 16, load_word(t, 16))
    store_word(r, 24, load_word(t, 24))
    abstain = n
    i = 0
    while i < n:
        row = stage_row(load_word(order, i * 8))
        pos = 32 + 40 * i
        store_word(r, pos, load_word(t, row + 264))
        store_word(r, pos + 8, load_word(t, row + 136))
        store_word(r, pos + 16, load_word(t, row + 216))
        store_word(r, pos + 24, load_word(t, row + 208))
        store_word(r, pos + 32, load_word(t, row + 224))
        if load_word(t, row) == 7 and load_word(t, row + 8) == 31078114724635233:
            abstain = i
        i = i + 1
    store_word(r, 8, abstain)
    return abstain

def stage_commit(t:readbuf, order:readbuf, rin:readbuf, rout:readbuf, out:mutbuf, n:u64) -> u32:
    used = load_word(t, 240)
    rows_end = 248 + 272 * n
    values_end = rows_end + 8 * used
    in_end = values_end + 32 + 40 * n
    end = in_end + 32 + 16 * n
    if n < 1 or n > 128 or used > 8320 or end > length(out):
        return 4294966963
    p = 0
    while p < 248:
        store_word(out, p, load_word(t, p))
        p = p + 8
    i = 0
    while i < n:
        row = stage_row(load_word(order, i * 8))
        j = 0
        while j < 272:
            store_word(out, stage_row(i) + j, load_word(t, row + j))
            j = j + 8
        i = i + 1
    p = 0
    while p < used * 8:
        store_word(out, rows_end + p, load_word(t, 35064 + p))
        p = p + 8
    p = 0
    while p < 32 + 40 * n:
        store_word(out, values_end + p, load_word(rin, p))
        p = p + 8
    p = 0
    while p < 32 + 16 * n:
        store_word(out, in_end + p, load_word(rout, p))
        p = p + 8
    return end
'''
def generate():
    originals=[]
    for rel in STAGES:
        source=(HERE.parent/rel).read_bytes()
        originals.extend(assemble_program(source).as_dict()['functions'])
    nodes=ast.parse(HELPERS).body
    names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    funcs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        funcs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    # Verify helper CFG separately then combine exact complete old bodies and new manual ownership functions.
    helper=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'ndu_q32_rank_owner','functions':funcs})
    body=render_assembly({'schema':'hepta.hia.program.v9','module':'ndu_q32_rank_owner','functions':originals+helper['functions']})
    raw=(body.replace("hia-asm.v1 ","hia-asm.v2 ",1).rstrip()+"\n"+(HERE/'owner.hia.inc').read_text()).encode()
    complete=assemble_program(raw)
    assert complete.as_dict()['functions'][:len(originals)]==originals,"old Core body changed"
    return raw,complete
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw,program=generate();f=HERE/'q32_rank_owner.hepta'
    if a.check:
        if f.read_bytes()!=raw:raise SystemExit('author changed')
    else:f.write_bytes(raw)
    body=program.as_dict();print({'core':program.sha256,'source':hashlib.sha256(raw).hexdigest(),'functions':len(body['functions']),'blocks':sum(len(f['blocks']) for f in body['functions']),'ops':sum(len(b['ops']) for f in body['functions'] for b in f['blocks'])})
if __name__=='__main__':main()
