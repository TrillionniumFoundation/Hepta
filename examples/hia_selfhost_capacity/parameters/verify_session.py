"""Interpret the actual HIA routing predicates and compare to the constructor ABI."""
import json
from pathlib import Path
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'shared')]
from prove import evaluate,word,WORD
from audit_session import SOURCE,asm,digest,need


def verify(build):
    raw = (build/'borrowed.session.hepta').read_bytes()
    need(digest(raw)==SOURCE and
         digest((HERE.parent/'shared/prove.py').read_bytes())==
         '4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c','pinned sources')
    core = asm.assemble_program(raw)
    funcs = {fn['name']:fn for fn in core.as_dict()['functions']}
    w = z.Array('fields',WORD,WORD)
    n = z.ZeroExt(32,z.BitVec('returned_bytes',32))
    phase,kind,index,v = z.BitVecs('phase kind request profile',64)
    cursor,size,cap = z.BitVecs('cursor size capacity',64)
    result = []

    def solve(label,query,want=z.unsat):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(query)
        actual = solver.check()
        need(actual==want,label+' '+str(actual))
        result.append(dict(label=label,status=str(actual)))

    def run(name,args):
        block = funcs[name]['blocks'][0]
        env = {param['name']:arg for param,arg in zip(block['params'],args,strict=True)}
        for op in block['ops']:
            key = op['out'][0]['name']
            values = [env[k] for k in op['args']]
            code = op['op']
            if code=='buffer.load.u64.le':
                source,offset = values
                need(source.eq(w) and offset.as_long()%8==0 and offset.as_long()<=136,'word load')
                env[key] = z.Select(source,offset)
            elif code=='buffer.len':
                need(name=='append' and values[0].eq(w),'destination bound')
                env[key] = cap
            elif code=='int.cast':
                need(values[0].eq(n) and op['attrs']=={'mode':'wrap'} and op['out'][0]['type']=='u64','cast')
                env[key] = n
            elif code=='int.sub.wrap':
                env[key] = values[0]-values[1]
            elif code=='int.add.checked':
                solve('checked_add_no_overflow',z.Not(z.BVAddNoOverflow(*values,False)))
                env[key] = values[0]+values[1]
            elif code=='compare.gt':
                env[key] = z.UGT(*values)
            elif code=='call':
                need(name=='tokens' and op['attrs']['function']=='message','callee')
                env[key] = run('message',values)
            else:
                need(code in {'compare.eq','compare.le','compare.ge','const','int.add.wrap','select',
                              'bool.not','bool.or','bool.and'},'unsupported '+code)
                evaluate(op,env,None)
        term = block['term']
        if name=='append':
            need(term['op']=='branch' and term['then']['target']=='write' and
                 term['else']['target']=='reject','append guard')
            return env[term['cond']]
        need(term['op']=='ret','control flow')
        return env[term['values'][0]]

    permitted = {30:2,41:3,81:3,82:5,2000:0}
    allowed = z.And(z.ULE(index,256),
                    z.Or([z.And(phase==p,kind==k) for p,k in permitted.items()]))
    solve('phase',run('phase',[phase,kind,index])!=allowed)
    guard = run('append',[w,cursor,w,size])
    extend = lambda x:z.ZeroExt(2,x)
    in_range = z.And(cursor!=0,z.ULE(size,131072),z.ULE(extend(cursor)+extend(size)+8,extend(cap)))
    solve('append_in_range',guard!=in_range)
    solve('append_final_byte',z.And(guard,cursor==1048567,cap==1048576,size==1),z.sat)

    def fields(words):
        return z.And([z.Select(w,word(8*i))==item for i,item in enumerate(words)])

    actual = run('tokens',[w,n,index,kind,v])
    for k in [0,2,3,5]:
        words = [int.from_bytes(b'HIACTK01','little'),k,0,1,0,0,index,n-64,5]
        if k==0:
            words += [6,2,3,2,v,3,0,0,24]
            extent = z.And(z.UGE(n,160),z.ULE(n,65536))
        elif k==5:
            words += [3,2,5,2]
            extent = z.And(z.UGE(n,112),z.ULE(n,65536))
        else:
            words += [2,2,k,0]
            extent = n==112
        expected = z.And(extent,fields(words))
        solve('tokens_'+str(k),z.And(kind==k,actual!=expected))
        solve('tokens_reachable_'+str(k),z.And(kind==k,index==256,v==3,actual),z.sat)
    return dict(schema='hepta.hia.selfhost-capacity.constructor-frames.v1',source_sha256=SOURCE,
                core_sha256=core.sha256,driver_sha256=digest(Path(__file__).read_bytes()),
                z3=z.get_version_string(),queries=result)


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,indent=2))
