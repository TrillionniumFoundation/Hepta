"""Check the HIA control predicates against the first-exchange ABI over abstract word reads."""
from pathlib import Path
import json
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from replay import SOURCE,asm,digest,need


def verify(build):
    raw = (build/'borrowed.shared.hepta').read_bytes()
    need(digest(raw)==SOURCE,'shared source')
    core = asm.assemble_program(raw)
    functions = {f['name']:f for f in core.as_dict()['functions']}
    model = HERE.parent/'shared/prove.py'
    need(digest(model.read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','model')
    words = z.Array('aligned_fields',WORD,WORD)
    n = z.ZeroExt(32,z.BitVec('extent',32))
    profile = z.BitVec('profile',64)
    result = []

    def solve(label,query,want=z.unsat):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(query)
        verdict = solver.check()
        need(verdict==want,'query '+label+' returned '+str(verdict))
        result.append(dict(label=label,status=str(verdict)))

    def run(name,parameters,limit):
        block, = functions[name]['blocks']
        env = {p['name']:value for p,value in zip(block['params'],[words,n,*parameters],strict=True)}
        for op in block['ops']:
            values = [env[k] for k in op['args']]
            opcode = op['op']
            key = op['out'][0]['name']
            if opcode=='buffer.load.u64.le':
                array,offset = values
                need(array.eq(words) and offset.as_long()%8==0 and offset.as_long()+8<=limit,'header load')
                env[key] = z.Select(array,offset)
            elif opcode=='int.cast':
                need(values[0].eq(n) and op['out'][0]['type']=='u64' and op['attrs']=={'mode':'wrap'},'cast')
                env[key] = n
            elif opcode=='int.sub.wrap':
                env[key] = values[0]-values[1]
            elif opcode=='int.add.checked':
                need(z.is_true(z.simplify(z.BVAddNoOverflow(*values,False))),'checked addition')
                env[key] = values[0]+values[1]
            elif opcode=='compare.gt':
                env[key] = z.UGT(*values)
            else:
                need(opcode in {'const','compare.eq','compare.le','bool.and'},'unsupported '+opcode)
                evaluate(op,env,None)
        need(block['term']['op']=='ret','control flow')
        return env[block['term']['values'][0]]

    def matches(fields):
        return z.And([z.Select(words,word(8*i))==v for i,v in enumerate(fields)])

    def magic(tag):
        return int.from_bytes(tag.encode('ascii'),'little')

    for label,action,phase,stage,request,kind in [('start',2,10,1,1,1),('ack',0,10,2,1,0),
                                                 ('resume',2,30,3,2,2)]:
        args = [word(action),word(phase),word(stage),profile,word(request),word(kind)]
        actual = run('frame',args,64)
        expected = z.And(n==64,matches([magic('HIACTR01'),action,0,phase,stage,profile,request,kind]))
        solve(label,actual!=expected)
        solve(label+'_reachable',z.And(actual,profile==3),z.sat)

    for kind,fields,payload in [(1,4,80),(2,2,48)]:
        actual = run('message',[word(kind),word(fields),word(payload)],112)
        expected = z.And(n==64+payload,matches([magic('HIACTK01'),kind,0,1,0,0,kind,payload,5,fields,2,kind,0]))
        solve('message_'+str(kind),actual!=expected)
        solve('message_reachable_'+str(kind),actual,z.sat)

    actual = run('typed',[],64)
    expected = z.And(z.UGT(n,64),z.ULE(n,131072),matches([magic('HIATYP01'),0,0,n-64,0,0,0,0]))
    solve('typed',actual!=expected)
    solve('typed_maximum',z.And(actual,n==131072),z.sat)
    return dict(schema='hepta.hia.selfhost-capacity.continuation-frames.v1',source_sha256=SOURCE,
                driver_sha256=digest(Path(__file__).read_bytes()),core_sha256=core.sha256,
                z3=z.get_version_string(),queries=result)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,indent=2))
