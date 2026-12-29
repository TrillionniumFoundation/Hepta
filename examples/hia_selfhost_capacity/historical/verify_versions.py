"""Prove local schema selection and one scan step under the decoded-JSON record interface."""
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0,str(SHARED))
from prove import evaluate,word
from regress import need,digest,asm
from hepta.hia_opcodes import OPCODES


def source(build):
    old = (build/'borrowed.render.hepta').read_bytes()
    new = (build/'borrowed.upgrade.hepta').read_bytes()
    need(digest(old)=='8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366'
         and digest(new)=='7bdd1e05c3a7e1415e5363dc39fb120ce7a0bd8b2cb3020bdf79c3f5e7717ab7','source')
    begin = old.index(b'  v147:u64 = const() {"value":20}')
    end = old.index(b'  v262:u64 = const() {"value":32}',begin)
    before = old[:begin].replace(b'196608',b'147456',1).replace(b'14336',b'15360',1)
    expected = before+(HERE/'gate.hia.inc').read_bytes()+old[end:]
    expected += (HERE/'profile.hia.inc').read_bytes()+(HERE/'versions.hia.inc').read_bytes()
    need(new==expected,'source splice')
    prior = asm.assemble_program(old).as_dict()['functions']
    core = asm.assemble_program(new)
    functions = core.as_dict()['functions']
    need([p['name'] for p,q in zip(prior,functions[:-3],strict=True) if p!=q]==['render','f0']
         and [p['name'] for p in functions[-3:]]==['historical_version','prior_features','opcode_floor'],
         'function changes')
    return core.sha256,{p['name']:p for p in functions}


def verify(build):
    identity,functions = source(build)
    need(digest((SHARED/'prove.py').read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c',
         'operator model')
    mem = object()
    kind,size,revision,index,total,parent,key,parent_key = z.BitVecs(
        'kind size revision index total parent key parent_key',64)
    text = z.BitVec('decoded_prefix',192)
    queries = []
    def matches(raw):
        n = len(raw)
        need(1<=n<=24,'literal size')
        return z.And(kind==4,size==n,z.Extract(n*8-1,0,text)==int.from_bytes(raw,'little'))

    def solve(label,query,expected=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(query)
        status = solver.check()
        need(status==expected,label+' '+str(status))
        queries.append(dict(label=label,status=str(status)))

    def read(name,args):
        need(args[0] is mem,'decoded state')
        if name=='f15':
            need(args[1].eq(index),'node compare')
            n,a,b,c = [v.as_long() for v in args[2:]]
            literal = b''.join(v.to_bytes(8,'little') for v in (a,b,c))[:n]
            need(len(literal)==n,'text comparison')
            return z.If(matches(literal),word(1),word(0))
        if name=='f18':
            need(args[1].eq(index) or args[1].eq(parent),'key lookup')
            return key if args[1].eq(index) else parent_key
        if name=='f38':
            if z.is_true(z.simplify(args[1]==8)):
                return total
            need(z.is_true(z.simplify(args[1]==72+56*index)),'parent field')
            return parent
        need(name=='opcode_floor' and args[1].eq(index),'opcode lookup')
        return run(name,args)

    def run(fn,args,block='start',depth=0):
        need(depth<12,'unexpected path')
        if fn=='prior_features' and block=='scan' and depth:
            need(args[0] is mem and args[1].eq(revision) and args[3].eq(total),'loop variables')
            return args[2]
        b, = [r for r in functions[fn]['blocks'] if r['id']==block]
        env = {p['name']:v for p,v in zip(b['params'],args,strict=True)}
        for op in b['ops']:
            if op['op'] in ('int.mul.checked','int.add.checked'):
                # Overflow is excluded separately over the decoder's bounded domain.
                a,c = (env[v] for v in op['args'])
                env[op['out'][0]['name']] = a*c if op['op']=='int.mul.checked' else a+c
            else:
                evaluate(op,env,read)
        term = b['term']
        if term['op']=='ret':
            result = env[term['values'][0]]
            # The one-step transition uses zero for done and all ones for refusal.
            return z.If(result,word(0),word(-1)) if fn=='prior_features' else result
        def edge(dest):
            return run(fn,[env[k] for k in dest['args']],dest['target'],depth+1)
        if term['op']=='jump':
            return edge(term)
        need(term['op']=='branch','unexpected terminator')
        return z.If(env[term['cond']],edge(term['then']),edge(term['else']))

    expected = word(0)
    for v in (1,3,4,5):
        expected = z.If(matches(f'hepta.hia.program.v{v}'.encode()),word(v),expected)
    solve('exact old schemas',run('historical_version',[mem,index])!=expected)
    floor = word(1)
    for name,spec in OPCODES.items():
        if spec.since>1:
            floor = z.If(matches(name.encode()),word(spec.since),floor)
    solve('version differences against the opcode catalog',run('opcode_floor',[mem,index])!=floor)
    initial = run('prior_features',[mem,revision])
    solve('start with first non-root record',initial!=z.If(revision==0,word(-1),word(1)))
    legal = z.Or(*[revision==v for v in (1,3,4,5)])
    domain = z.And(legal,z.UGE(index,1),z.ULT(index,total),z.ULE(total,15360),z.ULT(parent,index))
    forbidden = z.Or(key==1024,z.And(key==16384,z.ULT(revision,floor)),
                     z.And(key!=16384,matches(b'chain'),z.Or(key==16777216,parent_key==64)))
    transition = run('prior_features',[mem,revision,index,total],'scan')
    solve('one record',z.And(domain,transition!=z.If(forbidden,word(-1),index+1)))
    solve('scan stop',z.And(index==total,transition!=0))
    solve('progress and record field bounds',z.And(domain,z.Or(
          z.ULE(index+1,index),z.UGT(index+1,total),z.ULT(72+56*index,64),
          z.UGT(80+56*index,64+56*total),z.UGT(64+56*total+147456,1048576))))
    solve('last slot is reachable',z.And(domain,index==15359,transition==15360),z.sat)
    need(15360*56+147456+64==1007680 and 32768*8<=1048576 and 128+48*129<=1048576,'arena bounds')
    return dict(schema='hepta.hia.selfhost-capacity.historical-queries.v1',core=identity,
                catalog_size=len(OPCODES),solver=z.get_version_string(),queries=queries,
                translation_proved=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
