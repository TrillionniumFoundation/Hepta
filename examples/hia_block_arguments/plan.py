"""Check an explicit v9 block argument plan before applying it."""
from collections import defaultdict
from copy import deepcopy


def need(ok, why):
    if not ok:
        raise ValueError(why)


def edges(t):
    if t['op']=='jump':
        return [t]
    if t['op']=='branch':
        return [t['then'],t['else']]
    need(t['op']=='ret','unsupported terminator')
    return []


def facts(fn):
    defs, incoming = {}, defaultdict(list)
    for b in fn['blocks']:
        for op in b['ops']:
            for v in op['out']:
                defs[v['name']]=op
        for e in edges(b['term']):
            incoming[e['target']].append(e['args'])
    loc={v['name']:(b['id'],i) for b in fn['blocks'] for i,v in enumerate(b['params'])}
    return defs,incoming,loc


def require_sum(fn, pairs, offset):
    """Prove a relational invariant by following both operands down the same edge."""
    defs,incoming,loc=facts(fn)
    agenda,seen,roots=list(pairs),set(),0
    while agenda:
        a,b=agenda.pop()
        if (a,b) in seen:
            continue
        seen.add((a,b))
        if a in defs:
            op=defs[a]
            need(op['op']=='int.add.wrap' and op['args'][0]==b,'sum base')
            c=defs.get(op['args'][1])
            need(c and c['op']=='const' and c['attrs']=={'value':offset},'sum constant')
            roots+=1
        else:
            block,i=loc[a]
            dest,j=loc[b]
            need(block==dest and block!=fn['entry'] and incoming[block],'unproved pair')
            agenda.extend((args[i],args[j]) for args in incoming[block])
    need(roots,'no establishing edge')
    return dict(pairs=len(seen),definitions=roots)


def require_range(fn, names, limit):
    """Prove a finite range over phi and select cycles including every initial edge."""
    defs,incoming,loc=facts(fn)
    pending,seen,roots=list(names),set(),set()
    while pending:
        x=pending.pop()
        if x in seen:
            continue
        seen.add(x)
        if x in defs:
            op=defs[x]
            if op['op']=='select':
                pending.extend(op['args'][1:])
            else:
                need(op['op']=='const' and 0<=op['attrs']['value']<=limit,'range')
                roots.add(op['attrs']['value'])
        else:
            block,i=loc[x]
            need(block!=fn['entry'] and incoming[block],'unbounded input')
            pending.extend(args[i] for args in incoming[block])
    need(roots,'no initial values')
    return dict(variables=len(seen),constants=sorted(roots))


def u64(name):
    return dict(name=name,type='u64')


def inst(out,op,*args,**attrs):
    return dict(op=op,out=[u64(out)],args=list(args),attrs=attrs)


def proposal(document, plan):
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import render_assembly, assemble_program
    original=verify_program(document)
    need(original.sha256==plan['core'] and type(plan['offset']) is int and
         0<=plan['offset']<2**64,'scope')
    doc=deepcopy(original.as_dict())
    need(doc['schema']=='hepta.hia.program.v9','schema')
    fn,=[f for f in doc['functions'] if f['name']==plan['function']]
    bs={b['id']:b for b in fn['blocks']}
    drop,base=plan['drop'],plan['base']
    high,low=plan['high'],plan['low']
    targets,pack=set(plan['blocks']),set(plan['pack'])
    need(pack<=targets<=bs.keys() and fn['entry'] not in targets and targets,'blocks')
    need(len({drop,base,high,low})==4 and all(type(i) is int and i>=0
         for i in (drop,base,high,low)), 'slots')

    def value(k,i):
        p=bs[k]['params'][i]
        need(p['type']=='u64','expected scalar word')
        return p['name']

    proof={'sum':require_sum(fn,[(value(k,drop),value(k,base)) for k in targets],plan['offset'])}
    if pack:
        proof['state']=require_range(fn,[value(k,high) for k in pack],3)
        proof['flag']=require_range(fn,[value(k,low) for k in pack],1)
    defs,_,loc=facts(fn)
    names=set(loc)|set(defs)
    cursor=0

    def fresh():
        nonlocal cursor
        while 'aux'+str(cursor) in names:
            cursor+=1
        tag='aux'+str(cursor)
        names.add(tag)
        return tag

    counts=dict(incoming=0,packed=0,rebuilt=len(targets),decoded=len(pack))
    for b in fn['blocks']:
        for e in edges(b['term']):
            k=e['target']
            if k not in targets:
                continue
            counts['incoming']+=1
            remove={drop}
            if k in pack:
                counts['packed']+=1
                h,l=e['args'][high],e['args'][low]
                x,y=fresh(),fresh()
                b['ops'].extend([inst(x,'int.add.wrap',h,h),inst(y,'bit.or',x,l)])
                e['args'][high]=y
                remove.add(low)
            e['args']=[a for i,a in enumerate(e['args']) if i not in remove]
    for b in fn['blocks']:
        k=b['id']
        if k not in targets:
            continue
        remove={drop}
        c=fresh()
        prefix=[inst(c,'const',value=plan['offset']),
                inst(value(k,drop),'int.add.wrap',value(k,base),c)]
        if k in pack:
            remove.add(low)
            pair,one=fresh(),fresh()
            prefix.extend([inst(one,'const',value=1),
                           inst(value(k,high),'int.shr.checked',pair,one),
                           inst(value(k,low),'bit.and',pair,one)])
            b['params'][high]=u64(pair)
        b['params']=[p for i,p in enumerate(b['params']) if i not in remove]
        need(len(b['params'])<=16,'still wide')
        b['ops'][:0]=prefix
    checked=verify_program(doc)
    source=render_assembly(checked).encode()
    need(assemble_program(source).canonical_bytes==checked.canonical_bytes,'assembly')
    return checked,source,proof,counts
