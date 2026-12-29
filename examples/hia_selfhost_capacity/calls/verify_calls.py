"""Local Core checks for the sealed signature and component table."""
from pathlib import Path
import json
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from audit_calls import LINK,asm,digest,need


def verify(build):
    data = (build/'borrowed.link.hepta').read_bytes()
    need(digest(data)==LINK and digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','source')
    core = asm.assemble_program(data)
    functions = {f['name']:f for f in core.as_dict()['functions']}
    memory = z.Array('words',WORD,WORD)
    name,mask,offset,size,idx = z.BitVecs('name mask offset size index',64)
    results = []

    def solve(label,test,expected=z.unsat):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(test)
        status = solver.check()
        need(status==expected,label+' '+str(status))
        results.append(dict(label=label,status=str(status)))

    def read(key,args):
        source,field = args
        need(key=='f37' and source.eq(memory),'unexpected external call')
        return z.Select(source,field)

    def run(key,values):
        block, = functions[key]['blocks']
        env = {p['name']:v for p,v in zip(block['params'],values,strict=True)}
        for op in block['ops']:
            if op['op']=='int.add.checked':
                a,b = [env[k] for k in op['args']]
                solve('field_'+str(b.as_long()),z.And(z.ULT(idx,192),z.Not(z.BVAddNoOverflow(a,b,False))))
                env[op['out'][0]['name']] = a+b
            else:
                need(op['op'] in {'const','call','compare.eq','bool.or','bool.and'},'unexpected op')
                evaluate(op,env,read)
        need(block['term']['op']=='ret','unexpected terminator')
        result, = block['term']['values']
        return env[result]

    base = word(4096)+idx*word(320)
    signature = run('signature',[memory,base])
    fields = [(24,3),(32,3),(48,6),(56,7),(64,7),(184,1)]
    wanted = z.And(*[z.Select(memory,base+slot)==value for slot,value in fields])
    solve('three_buffers_u32',z.And(z.ULT(idx,192),signature!=wanted))

    rules = []
    for alias,file,skip,effects,previous in [
        ('a0','composite_function_admit.hepta.flat',78,14,None),
        ('b0','composite_outer_owner.hepta.flat',78,14,'composite_function_admit.hepta.flat'),
        ('m0','envelope',620,15,None),
        ('m1','admission',620,15,'envelope'),
    ]:
        begin = (build/previous).stat().st_size-skip if previous else 0
        span = (build/file).stat().st_size-skip
        rules.append(z.And(name==int.from_bytes(alias.encode(),'little'),mask==effects,offset==begin,size==span))
    accepts = run('member',[name,mask,offset,size])
    solve('role_effects_and_extent',accepts!=z.Or(*rules))
    for key,test in zip(['a0','b0','m0','m1'],rules,strict=True):
        solve('accepted_'+key,z.And(test,accepts,idx==191,signature),z.sat)
    pc,prefix = z.BitVecs('next_instruction prefix_bytes',64)
    valid = z.And(accepts,z.ULE(pc,prefix),z.ULE(prefix,1048576))
    displacement = prefix+offset-pc
    solve('rel32_and_image_bound',z.And(valid,z.Or(z.UGT(displacement,2147483647),
                                                  z.UGT(prefix+offset+size,1048576+1286583))))
    return dict(schema='hepta.hia.selfhost-capacity.bound-signatures.v1',core_sha256=core.sha256,
                driver_sha256=digest(Path(__file__).read_bytes()),z3=z.get_version_string(),queries=results)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,indent=2))
