"""Final native response owner from exact actual HIA evaluation prefix."""
from pathlib import Path
import argparse,ast,copy,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
def literal_author():
    lines=["def final_owner_provider_material(binding:readbuf,out:mutbuf) -> u64:"]
    for p in range(0,len(DOMAIN),8):
        v=DOMAIN[p:p+8]
        if len(v)==8:lines.append(f"    store_word(out, {p}, {int.from_bytes(v,'little')})")
        else:
            for j,x in enumerate(v,p):lines.append(f"    store(out, {j}, {x})")
    lines+=["    p = 0","    while p < 96:",f"        store_word(out, {len(DOMAIN)} + p, load_word(binding,p))","        p = p + 8",f"    return {len(DOMAIN)+96}"]
    return "\n".join(lines)
HELPERS=r'''
def final_owner_binding_ok(b:readbuf) -> u64:
    if length(b) != 96:
        return 0
    p = 0
    while p < 96:
        bits = load_word(b,p) | load_word(b,p+8) | load_word(b,p+16) | load_word(b,p+24)
        if bits == 0:
            return 0
        p = p+32
    return 1

def final_owner_snapshot_ok(t:readbuf, n:u64, vals:u64, used:u64) -> u64:
    if n < 1 or n > 128 or vals > 8320:
        return 0
    ranklen = 248+272*n+8*vals+32+40*n+32+16*n
    receiptlen = ranklen+96+32*n
    if used != receiptlen+128+32*n:
        return 0
    i = 0
    sum = 0
    while i < n:
        row = 248+272*i
        h = load_word(t,row+240)
        vi = load_word(t,row+256)
        ordinal=load_word(t,row+248)
        if h < 1 or h > 512 or vi > vals or vi+h+1 > vals or ordinal >= n:
            return 0
        sum = sum+h+1
        i = i+1
    if sum != vals:
        return 0
    return 1

def final_owner_snapshot(t:readbuf,s:mutbuf,n:u64,vals:u64) -> u64:
    ranklen = 248+272*n+8*vals+32+40*n+32+16*n
    receiptlen = ranklen+96+32*n
    p=0
    while p<32:
        store_word(s,p,load_word(t,ranklen+p))
        store_word(s,32+p,load_word(t,32+p))
        store_word(s,64+p,load_word(t,64+p))
        store_word(s,96+p,load_word(t,receiptlen+32+p))
        store_word(s,128+p,load_word(t,receiptlen+p))
        store_word(s,160+p,load_word(t,receiptlen+96+p))
        p=p+8
    # provider digest at 192 is written by the independently selected native SHA owner.
    store_word(s,224,load_word(t,8))
    store_word(s,232,n)
    store_word(s,240,vals)
    vbase = 248+272*n
    target = 248+296*n
    i=0
    used=0
    while i<n:
        row=248+272*i
        dst=248+296*i
        p=0
        while p<136:
            store_word(s,dst+p,load_word(t,row+p))
            p=p+8
        store_word(s,dst+136,load_word(t,row+248))
        store_word(s,dst+144,load_word(t,row+136))
        p=0
        while p<32:
            store_word(s,dst+152+p,load_word(t,row+144+p))
            store_word(s,dst+184+p,load_word(t,row+176+p))
            store_word(s,dst+216+p,load_word(t,ranklen+96+32*i+p))
            p=p+8
        store_word(s,dst+248,load_word(t,row+216))
        store_word(s,dst+256,load_word(t,row+208))
        store_word(s,dst+264,load_word(t,row+224))
        h=load_word(t,row+240)
        vi=load_word(t,row+256)
        store_word(s,dst+272,h)
        store_word(s,dst+280,used)
        store_word(s,dst+288,0)
        j=0
        while j<=h:
            store_word(s,target+8*(used+j),load_word(t,vbase+8*(vi+j)))
            j=j+1
        used=used+h+1
        i=i+1
    return used

def final_owner_rank_input_pos(t:readbuf,n:u64) -> u64:
    return 248+272*n+8*load_word(t,240)

def final_owner_rank_output_pos(t:readbuf,n:u64) -> u64:
    return final_owner_rank_input_pos(t,n)+32+40*n
'''
def generate():
    previous=assemble_program((HERE.parent/'hia_ndu_q32_native_evaluation_owner_20261224/q32_evaluation_owner.hepta').read_bytes()).as_dict()['functions']
    response=assemble_program((HERE.parent/'hia_ndu_q32_native_response_20261224/q32_native_response.hepta').read_bytes()).as_dict()['functions']
    mapping={f['name']:'final_response_core_'+f['name'] for f in response};extra=[]
    for f in copy.deepcopy(response):
        f['name']=mapping[f['name']]
        for b in f['blocks']:
            for op in b['ops']:
                if op['op']=='call':op['attrs']['function']=mapping[op['attrs']['function']]
        extra.append(f)
    nodes=ast.parse(literal_author()+"\n"+HELPERS).body;names={n.name:n.name for n in nodes};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);funcs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body)
        funcs.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    helper=compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'ndu_q32_final_response_owner','functions':funcs})
    originals=previous+extra
    body=render_assembly({'schema':'hepta.hia.program.v9','module':'ndu_q32_final_response_owner','functions':originals+helper['functions']})
    code=(HERE/'owner.hia.inc').read_text().replace('PROVIDER_BYTES',str(len(DOMAIN)+96))
    raw=(body.replace('hia-asm.v1 ','hia-asm.v2 ',1).rstrip()+"\n"+code).encode()
    complete=assemble_program(raw)
    assert complete.as_dict()['functions'][:len(originals)]==originals
    return raw,complete
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    raw,program=generate();f=HERE/'q32_final_response_owner.hepta'
    if a.check:
        if f.read_bytes()!=raw:raise SystemExit('author changed')
    else:f.write_bytes(raw)
    body=program.as_dict();print({'core':program.sha256,'source':hashlib.sha256(raw).hexdigest(),'functions':len(body['functions']),'blocks':sum(len(f['blocks']) for f in body['functions']),'ops':sum(len(b['ops']) for f in body['functions'] for b in f['blocks'])})
if __name__=='__main__':main()
