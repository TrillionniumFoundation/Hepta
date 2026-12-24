"""Compose exact original native evaluation frame source with the preceding receipt owner."""
from pathlib import Path
import argparse,ast,copy,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
AXIS=b"utility.net/risk.tail/resource.optimization.v1"
def axis_author():
    lines=["def eval_owner_axis(o:mutbuf) -> u64:"]
    for p in range(0,len(AXIS),8):
        chunk=AXIS[p:p+8]
        if len(chunk)==8:lines.append(f"    store_word(o, {p}, {int.from_bytes(chunk,'little')})")
        else:
            for j,x in enumerate(chunk,p):lines.append(f"    store(o, {j}, {x})")
    lines.append(f"    return {len(AXIS)}")
    return "\n".join(lines)
HELPERS=r'''
def eval_owner_rank_len(t:readbuf, n:u64) -> u64:
    return 248 + 272*n + 8*load_word(t, 240) + 32 + 40*n + 32 + 16*n

def eval_owner_candidate_row(i:u64) -> u64:
    return 248 + 272*i

def eval_owner_row(i:u64) -> u64:
    return 72 + 208*i

def eval_owner_profile_input(t:readbuf, axis:readbuf, out:mutbuf, ranklen:u64) -> u64:
    i = 0
    while i < 32:
        store_word(out, i, load_word(axis, i))
        store_word(out, 32 + i, load_word(t, ranklen + 32 + i))
        i = i + 8
    store_word(out, 64, load_word(t, 16))
    store_word(out, 72, load_word(t, 24))
    return 0

def eval_owner_bound_input(t:readbuf, out:mutbuf, row:u64, ranklen:u64, i:u64) -> u64:
    p = 0
    while p < 32:
        store_word(out, p, load_word(t, ranklen + p))
        store_word(out, 32 + p, load_word(t, 64 + p))
        store_word(out, 64 + p, load_word(t, row + 144 + p))
        store_word(out, 96 + p, load_word(t, row + 176 + p))
        store_word(out, 128 + p, load_word(t, ranklen + 96 + 32*i + p))
        p = p + 8
    return 0

def eval_owner_metadata(t:readbuf, dst:mutbuf, row:u64, pos:u64) -> u64:
    p = 0
    while p < 144:
        store_word(dst, pos + p, load_word(t, row + p))
        p = p + 8
    store_word(dst, pos + 144, load_word(t, row + 264))
    store_word(dst, pos + 152, load_word(t, row + 216))
    store_word(dst, pos + 160, load_word(t, row + 208))
    store_word(dst, pos + 168, load_word(t, row + 224))
    return 0

def eval_owner_contribution_input(t:readbuf,bound:readbuf,out:mutbuf,row:u64) -> u64:
    p = 0
    while p < 32:
        store_word(out, p, load_word(t, 32+p))
        store_word(out, 216+p, load_word(bound,p))
        p = p + 8
    store_word(out, 32, load_word(t, 8))
    unused = eval_owner_metadata(t,out,row,40)
    return 0

def eval_owner_rows_header(t:readbuf,common:readbuf,rows:mutbuf) -> u64:
    p = 0
    while p < 32:
        store_word(rows,p,load_word(t,32+p))
        store_word(rows,32+p,load_word(common,p))
        p = p + 8
    store_word(rows,64,load_word(t,8))
    return 0

def eval_owner_rank_input_pos(t:readbuf,n:u64) -> u64:
    return 248 + 272*n + 8*load_word(t,240)

def eval_owner_rank_output_pos(t:readbuf,n:u64) -> u64:
    return eval_owner_rank_input_pos(t,n)+32+40*n

def eval_owner_frame_len(t:readbuf,n:u64) -> u64:
    o = eval_owner_rank_output_pos(t,n)
    selected = load_word(t,o+8)
    length = 110
    i = 0
    while i < n:
        row = eval_owner_candidate_row(i)
        idlen = load_word(t,row)
        mask = load_word(t,o+32+16*i)
        frontier = load_word(t,o+40+16*i)
        if idlen < 1 or idlen > 128 or mask > 7 or frontier > 1:
            return 0
        if mask == 0:
            length = length + 153 + idlen
        else:
            reasons = (mask & 1) + ((mask >> 1) & 1) + ((mask >> 2) & 1)
            length = length + 8 + idlen + reasons
        if frontier == 1:
            length = length + 153 + idlen
        i = i + 1
    if selected != 18446744073709551615:
        if selected >= n:
            return 0
        length = length + 4 + load_word(t,eval_owner_candidate_row(selected))
    return length

def eval_owner_v2_input(common:readbuf, t:readbuf, out:mutbuf,n:u64) -> u64:
    p = 0
    while p < 32:
        store_word(out,p,load_word(common,64+p))
        store_word(out,32+p,load_word(common,32+p))
        p = p + 8
    store_word(out,64,load_word(t,eval_owner_rank_output_pos(t,n)))
    return 0

def eval_owner_commit(t:readbuf,common:readbuf,rows:readbuf,out:mutbuf,used:u64,n:u64) -> u32:
    total = used + 128 + 32*n
    if n < 1 or n > 128 or used > 113048 or total > length(out):
        return 4294966903
    p = 0
    while p < used:
        store_word(out,p,load_word(t,p))
        p = p + 8
    p = 0
    while p < 128:
        store_word(out,used+p,load_word(common,p))
        p = p + 8
    i = 0
    while i < n:
        p = 0
        while p < 32:
            store_word(out,used+128+32*i+p,load_word(rows,eval_owner_row(i)+176+p))
            p = p + 8
        i = i + 1
    return total
'''
def generate():
    previous=assemble_program((HERE.parent/'hia_ndu_q32_native_receipt_owner_20261224/q32_receipt_owner.hepta').read_bytes()).as_dict()['functions']
    ev=assemble_program((HERE.parent/'hia_ndu_q32_evaluation_digest_20261224/q32_evaluation_digest.hepta').read_bytes()).as_dict()['functions']
    shared=('in_bounds','rank_row')
    assert all(next(f for f in previous if f['name']==name)==next(f for f in ev if f['name']==name) for name in shared)
    mapping={f['name']:(f['name'] if f['name'] in shared else 'eval_core_'+f['name']) for f in ev}
    extra=[]
    for f in copy.deepcopy(ev):
        if f['name'] in shared:continue
        f['name']=mapping[f['name']]
        for b in f['blocks']:
            for op in b['ops']:
                if op['op']=='call':op['attrs']['function']=mapping[op['attrs']['function']]
        extra.append(f)
    nodes=ast.parse(axis_author()+"\n"+HELPERS).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);funcs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        funcs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    helper=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'ndu_q32_eval_owner','functions':funcs})
    originals=previous+extra
    body=render_assembly({'schema':'hepta.hia.program.v9','module':'ndu_q32_eval_owner','functions':originals+helper['functions']})
    raw=(body.replace('hia-asm.v1 ','hia-asm.v2 ',1).rstrip()+"\n"+(HERE/'owner.hia.inc').read_text()).encode()
    complete=assemble_program(raw)
    assert complete.as_dict()['functions'][:len(originals)]==originals
    return raw,complete
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw,program=generate();f=HERE/'q32_evaluation_owner.hepta'
    if a.check:
        if f.read_bytes()!=raw:raise SystemExit('author changed')
    else:f.write_bytes(raw)
    body=program.as_dict();print({'core':program.sha256,'source':hashlib.sha256(raw).hexdigest(),'functions':len(body['functions']),'blocks':sum(len(f['blocks']) for f in body['functions']),'ops':sum(len(b['ops']) for f in body['functions'] for b in f['blocks'])})
if __name__=='__main__':main()
