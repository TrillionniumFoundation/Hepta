"""Check a proposed pair structurally, with local bit-vector lemmas.

The consumer parses the candidate. It neither calls the proposer nor recompiles
its input. The small source-invariant routines are shared with the proposer.
"""
from copy import deepcopy

import z3

from plan import edges, need, require_range, require_sum


def lemmas():
    h,l=z3.BitVecs('h l',64)
    z=(h+h)|l
    goals={
        'state':z3.Implies(z3.And(z3.ULE(h,3),z3.ULE(l,1)),z3.LShR(z,1)==h),
        'flag':z3.Implies(z3.And(z3.ULE(h,3),z3.ULE(l,1)),(z&1)==l),
    }
    for name,term in goals.items():
        solver=z3.Solver()
        solver.set(timeout=3000)
        solver.add(z3.Not(term))
        need(solver.check()==z3.unsat,name)
    return sorted(goals)


def check(original,candidate,p):
    from hepta.hia_program import verify_program
    orig=verify_program(original)
    old=orig.as_dict()
    new=deepcopy(verify_program(candidate).as_dict())
    need(orig.sha256==p['core'] and old['schema']=='hepta.hia.program.v9','source')
    index,=[i for i,fn in enumerate(old['functions']) if fn['name']==p['function']]
    fn=old['functions'][index]
    changed=new['functions'][index]
    original_blocks={b['id']:b for b in fn['blocks']}
    selected,packed=set(p['blocks']),set(p['pack'])
    need(packed<=selected<=original_blocks.keys() and fn['entry'] not in selected and selected,
         'block selection')
    a,d,h,l=[p[k] for k in ('base','drop','high','low')]
    need(len({a,d,h,l})==4 and all(type(i) is int and i>=0 for i in [a,d,h,l])
         and type(p['offset']) is int and 0<=p['offset']<2**64,'plan fields')

    def arg(k,i):
        v=original_blocks[k]['params'][i]
        need(v['type']=='u64','field type')
        return v['name']

    require_sum(fn,[(arg(k,d),arg(k,a)) for k in selected],p['offset'])
    if packed:
        require_range(fn,[arg(k,h) for k in packed],3)
        require_range(fn,[arg(k,l) for k in packed],1)

    def read(op,kind,args,attrs=None):
        need(op['op']==kind and op['args']==args and op['attrs']==(attrs or {})
             and len(op['out'])==1 and op['out'][0]['type']=='u64','added instruction')
        return op['out'][0]['name']

    # Only erase recognized, total scalar instructions. All original fields,
    # edges, effects, operations and operand order must then compare exactly.
    for b in changed['blocks']:
        k=b['id']
        before=original_blocks[k]
        need(len(b['params'])<=16,'backend width')
        if k in selected:
            x=read(b['ops'].pop(0),'const',[],{'value':p['offset']})
            need(read(b['ops'].pop(0),'int.add.wrap',[arg(k,a),x])==arg(k,d),'sum')
            pair=None
            if k in packed:
                slot=h-int(d<h)-int(l<h)
                pair=b['params'][slot]['name']
                one=read(b['ops'].pop(0),'const',[],{'value':1})
                need(read(b['ops'].pop(0),'int.shr.checked',[pair,one])==arg(k,h),'state')
                need(read(b['ops'].pop(0),'bit.and',[pair,one])==arg(k,l),'flag')
            expect=[]
            for i,v in enumerate(before['params']):
                if i==d or (k in packed and i==l):
                    continue
                expect.append(dict(name=pair,type='u64') if i==h and k in packed else v)
            need(b['params']==expect,'argument list')
            b['params']=deepcopy(before['params'])
        for e,old_edge in reversed(list(zip(edges(b['term']),edges(before['term']),strict=True))):
            target=e['target']
            need(target==old_edge['target'],'edge target')
            if target not in selected:
                continue
            old_args=old_edge['args']
            if target in packed:
                merge=b['ops'].pop()
                doubled=read(b['ops'].pop(),'int.add.wrap',[old_args[h],old_args[h]])
                tag=read(merge,'bit.or',[doubled,old_args[l]])
            expected=[tag if i==h and target in packed else x for i,x in enumerate(old_args)
                      if i!=d and not (target in packed and i==l)]
            need(e['args']==expected,'edge projection')
            e['args']=list(old_args)
    need(old==new,'original program differs')
    return lemmas() if packed else []
