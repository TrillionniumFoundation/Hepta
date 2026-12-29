"""Symbolically check the added Core branches under an exact token and workspace interface."""
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0,str(SHARED))
from prove import evaluate, word
from regress import asm, need, digest
from tools.generate_hia_selfhost import W
from hepta.hia_opcodes import OPCODES


def verify(build):
    old = (build/'exports.hepta').read_bytes()
    new = (build/'legacy.hepta').read_bytes()
    need(digest(old)=='e39535ae99bdf46edefcd4aeeab52fbb560f08bed6599ffe0fad6a3380681c02'
         and digest(new)=='4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986','compiler sources')
    anchors = [('f0','v246:u64 = const','v250:u64 = call'), ('f6','v28:u64 = call','v28:u64 = call'),
               ('f10','v4:u64 = call','v4:u64 = call'), ('f103','v17:bool = compare.eq','v17:bool = compare.eq'),
               ('expand2','v207:bool = compare.eq','v207:bool = compare.eq')]
    expected = old
    for (fn,first,last),piece in zip(anchors,sorted(HERE.glob('0*.hia.inc')),strict=True):
        begin = expected.index(('\nfn '+fn+'(').encode())
        end = expected.index(b'\nend\n',begin)
        left = expected.index(('  '+first).encode(),begin,end)
        right = expected.index(b'\n',expected.index(('  '+last).encode(),left,end))+1
        expected = expected[:left]+piece.read_bytes()+expected[right:]
    need(expected+(HERE/'schema.hia.inc').read_bytes()==new,'unplanned edits')
    before = asm.assemble_program(old).as_dict()['functions']
    core = asm.assemble_program(new)
    after = core.as_dict()['functions']
    changed = [a['name'] for a,b in zip(before,after[:-3],strict=True) if a!=b]
    need(changed==[a[0] for a in anchors] and [f['name'] for f in after[-3:]]==
         ['older_schema','read_schema','check_version'],'unplanned function change')
    need(digest((SHARED/'prove.py').read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c',
         'symbolic operator definitions')
    blocks = {(f['name'],b['id']):b for f in after for b in f['blocks']}
    schema,tag,kind,start,stop,quote,token = z.BitVecs('schema tag kind start stop quote token',64)
    spelling = z.BitVec('first_twenty_bytes',160)
    work,source = object(),object()
    queries = []

    def solve(label,query,status=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(query)
        result = solver.check()
        need(result==status,'failed '+label+' '+str(result))
        queries.append(dict(label=label,status=str(result)))

    # For the two effectful helpers, observe a rejection as 1 and a schema write as
    # its value. Neither observation stands for the ignored numerical return of f35/f27.
    def run(fn,args,block='start',depth=0):
        need(depth<6,'unexpected path length')
        code = blocks[fn,block]
        env = {p['name']:a for p,a in zip(code['params'],args,strict=True)}
        writes = []

        def call(key,values):
            if key=='expand16':
                data,i,j,length,*parts = values
                need(data is source and i.eq(start) and j.eq(stop) and length.eq(word(20)),'schema bounds')
                encoded = b''.join(x.as_long().to_bytes(8,'little') for x in parts)[:20]
                matches = z.And(z.UGE(j,i),z.UGE(j-i,length),spelling==int.from_bytes(encoded,'little'))
                return z.If(matches,word(1),word(0))
            if key=='older_schema':
                return run(key,values,'begin')
            if key in ('f37','f39'):
                mem,offset = values
                need(mem is work,'workspace')
                return {('f39',8):kind,('f39',24):start,('f39',0):stop,('f37',1032):tag,
                        ('f39',32):quote,('f37',1048568):schema}[key,offset.as_long()]
            if key=='f36':
                mem,offset,value = values
                need(mem is work and offset.eq(word(1048568)) and not writes,'schema write')
                writes.append(value)
                return word(0)
            if key=='f27':
                data,mem,expected = values
                need(mem is work and data is source and len(writes)==1,'schema consumption')
                return z.If(expected==kind,writes[0],word(1))
            need(key=='f35' and values[0] is work and values[1].as_long() in (45,68),'error marker')
            return word(1)

        for op in code['ops']:
            if op['op']=='int.sub.wrap':
                a,b = op['args']
                env[op['out'][0]['name']] = env[a]-env[b]
            else:
                evaluate(op,env,call)
        term = code['term']
        if term['op']=='ret':
            return env[term['values'][0]]
        need(term['op']=='branch' and not writes,'unexpected control flow')

        def follow(edge):
            return run(fn,[env[k] for k in edge['args']],edge['target'],depth+1)
        return z.If(env[term['cond']],follow(term['then']),follow(term['else']))

    six,seven = [int.from_bytes(('hepta.hia.program.v'+str(i)).encode(),'little') for i in (6,7)]
    version = z.If(spelling==six,word(6),z.If(spelling==seven,word(7),word(0)))
    present = z.And(z.UGE(stop,start),z.UGE(stop-start,20))
    read = run('older_schema',[source,start,stop],'begin')
    solve('full 20 byte spelling',read!=z.If(present,version,word(0)))
    valid = z.And(kind==261,tag==0,quote==0,stop-start==20,present,version!=0)
    expected = z.If(kind==W['hepta.hia.program.v8'],word(8),z.If(valid,version,word(1)))
    actual = run('read_schema',[source,work])
    solve('legacy header and v8 fallback',actual!=expected)
    solve('v6 reachable',z.And(actual==6,start==11),z.sat)
    solve('v7 reachable',z.And(actual==7,start==11),z.sat)

    def gate(fn,block,initial,names):
        env = initial.copy()

        def apply(key,values):
            need(key=='check_version' and values[0] is work,'guard binding')
            return run(key,values)

        for op in blocks[fn,block]['ops']:
            if op['out'] and op['out'][0]['name'] in names:
                evaluate(op,env,apply)
        return env['admission']!=0

    opcode = gate('f6','b2',{'v12':work,'v28':token},
                  {'first_chain','last_chain','required','lower','upper','chain_op','admission'})
    chain = z.Or(*[token==W[k] for k,v in OPCODES.items() if v.since==7])
    solve('recursive opcodes',opcode!=z.And(chain,z.ULT(schema,7)))
    resource = gate('f10','b0',{'v1':work,'v3':token},{'chain_token','required','recursive','admission'})
    solve('chain type',resource!=z.And(token==W['chain'],z.ULT(schema,7)))
    metadata = gate('f103','b0',{'v1':work,'v15':token},{'v16','v17','required','admission'})
    solve('return loan metadata',metadata!=z.And(token==W['return_loans'],z.ULT(schema,8)))
    return dict(schema='hepta.hia.selfhost-capacity.legacy-checks.v1',functions=len(after),changed=changed,
                blocks=sum(len(f['blocks']) for f in after),operations=sum(len(b['ops']) for b in blocks.values()),
                core=core.sha256,source=digest(new),queries=queries,z3=z.get_version_string(),
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
