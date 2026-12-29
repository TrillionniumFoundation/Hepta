"""Check the seven source anchors and local block-address and limit equations."""
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0,str(SHARED))
from prove import evaluate, word
from regress import asm, digest, need

ANCHORS = [
    (2,'v64:u64 = const','v65:bool = compare.ge'),
    (2,'v180:u64 = const','v191:u64 = int.add.wrap'),
    (3,'v246:u64 = call','v246:u64 = call'),
    (4,'v54:u64 = const','v55:bool = compare.ge'),
    (5,'v82:u64 = call','v82:u64 = call'),
    (5,'v214:u64 = const','v218:u64 = int.add.wrap'),
    (5,'v264:u64 = const','v272:u64 = int.add.wrap'),
]


def verify(build):
    base = (build/'shared.hepta').read_bytes()
    text = (build/'blocks.hepta').read_bytes()
    need(digest(base)=='69235bf309cffbf8e4ca186132e5952c150ae3401ad226de4732d87904faa4ac'
         and digest(text)=='299719ff3642fa3ecc0f403458dfaf190a533ef878fe29cc525ebc7fcc0d54ec','source pins')
    # Reconstruct from functions and SSA names, independently of the HIA author's byte positions.
    expected = base
    for (fn,first,last),path in zip(ANCHORS,sorted(HERE.glob('0*.hia.inc')),strict=True):
        start = expected.index(('\nfn f%d('%fn).encode())
        end = expected.index(('\nfn f%d('%(fn+1)).encode())
        left = expected.index(('  '+first).encode(),start,end)
        right = expected.index(b'\n',expected.index(('  '+last).encode(),left,end))+1
        expected = expected[:left] + path.read_bytes() + expected[right:]
    need(expected+(HERE/'limits.hia.inc').read_bytes()==text,'unrelated source change')
    core = asm.assemble_program(text)
    before = asm.assemble_program(base).as_dict()['functions']
    fns = core.as_dict()['functions']
    additions = {f['name']:f for f in fns[len(before):]}
    need([a['name'] for a,b in zip(before,fns[:len(before)],strict=True) if a!=b]==['f2','f3','f4','f5']
         and len(additions)==5, 'unexpected Core edits')
    need(digest((SHARED/'prove.py').read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c',
         'symbolic operator definitions')
    # The caller passes the block ordinal and its function's entry ordinal as independent fields.
    schema,tag,ordinal,entry,i,typ,selector,number = z.BitVecs('schema tag ordinal entry i typ selector number',64)
    w = object()
    queries = []

    def solve(label, formula, status=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(formula)
        actual = solver.check()
        need(actual==status,label+' '+str(actual))
        queries.append(dict(label=label,status=str(actual)))

    def call(name,args):
        if name in ('f37','f39'):
            need(args[0] is w,'expected workspace')
            offset = z.simplify(args[1]).as_long()
            if name=='f39':
                need(offset==96,'block field')
                return z.ZeroExt(56,z.Extract(7,0,ordinal))
            return {1048568:schema,1032:tag,4096+264:entry}[offset]
        return interpret(name,args)

    def interpret(name,args,block='start',depth=0):
        need(depth<6,'unexpected control flow')
        b, = [b for b in additions[name]['blocks'] if b['id']==block]
        env = {p['name']:a for p,a in zip(b['params'],args,strict=True)}
        for op in b['ops']:
            if op['op']=='compare.gt':
                a,c = op['args']
                env[op['out'][0]['name']] = z.UGT(env[a],env[c])
            elif op['op']=='int.sub.wrap':
                a,c = op['args']
                env[op['out'][0]['name']] = env[a]-env[c]
            elif op['op']=='int.div.checked':
                a,c = op['args']
                need(z.is_true(z.simplify(env[c]==320)), 'nonzero fixed stride')
                env[op['out'][0]['name']] = z.UDiv(env[a],env[c])
            else:
                evaluate(op,env,call)
        term = b['term']
        if term['op']=='ret':
            v, = term['values']
            return env[v]
        need(term['op']=='branch','terminator')
        def branch(edge):
            return interpret(name,[env[k] for k in edge['args']],edge['target'],depth+1)
        return z.If(env[term['cond']],branch(term['then']),branch(term['else']))

    valid = z.And(z.Or(i==16,i==17), z.Or(typ==1,typ==5), schema==9, tag==0)
    normal = z.ULT(i,16)
    param = interpret('parameter_limit',[w,selector,i,typ,word(4096)])
    argument = interpret('argument_limit',[w,selector,i,typ])
    allowed = z.Or(normal,z.And(valid,selector==0,ordinal!=entry))
    edge = z.Or(normal,z.And(valid,selector==1))
    solve('parameter guard',z.And(z.ULT(ordinal,256),z.ULT(entry,256),param!=z.Not(allowed)))
    solve('edge guard',argument!=z.Not(edge))
    solve('nonempty extended profile',z.And(i==17,selector==1,z.Not(argument)),z.sat)
    solve('graph prefix',interpret('graph_count',[i])!=z.If(normal,i,word(16)))
    record = 1048576+320*number
    address = interpret('slot_address',[record,i])
    domain = z.And(z.ULT(number,3072),z.ULT(i,18))
    exact = z.If(normal,record+32+16*i,65536+32*number+16*(i-16))
    solve('slot equation',z.And(domain,address!=exact))
    solve('metadata bounds',z.And(domain,z.If(normal,
          z.Or(z.ULT(address,record+32),z.UGT(address+16,record+288)),
          z.Or(z.ULT(address,65536),z.UGT(address+16,163840)))))
    solve('stack staging before results',z.And(domain,z.UGT(16*i+16,512)))
    # Check every address of both words and disjointness from all existing wide allocations.
    addresses = {65536+32*b+16*k+j for b in range(3072) for k in range(2) for j in (0,8)}
    need(len(addresses)==12288 and min(addresses)==4096+192*320 and max(addresses)+8==163840
         and max(addresses)+8<=569344 and 1048576+3072*320==2031616,'layout overlap')
    return dict(schema='hepta.hia.blocks-local-queries.v1',source_sha256=digest(text), core=core.sha256,
                functions=len(fns), blocks=sum(len(f['blocks']) for f in fns),
                operations=sum(len(b['ops']) for f in fns for b in f['blocks']),
                unique_tail_words=len(addresses), interval=[min(addresses),max(addresses)+8],
                solver=z.get_version_string(),queries=queries,translation_proved=False,
                driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
