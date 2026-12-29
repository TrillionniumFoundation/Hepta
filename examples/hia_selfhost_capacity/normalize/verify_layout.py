"""Check the tuple layout and admission changes under a typed field-read interface."""
import json
from pathlib import Path
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'shared'
sys.path.insert(0,str(SHARED))
from prove import evaluate, word, WORD
from regress import asm, digest, need


def source(build):
    before = (build/'legacy.hepta').read_bytes()
    after = (build/'tuples.hepta').read_bytes()
    need(digest(before)=='4e66b780a57fa19db25609f04877ae7020a6e9cb47d1283754943402c4678986'
         and digest(after)=='49eb80463ae50b284a7da21207dbf2b030018f8532f2f6f63923a6abebd84e8c','sources')
    anchors = {
        'f6':{'v959':512},
        'f68':{'v65':3,'v84':296,'v89':304},
        'f69':{'v29':296,'v34':304},
        'f93':{'v51':3},
        'f94':{'v149':216,'v163':400,'v186':296,'v357':400},
        'f95':{'v97':296,'v102':304,'v289':512,'v320':512},
        'f103':{'v287':216},
        'f106':{'v22':216},
        'shared_signature':{'from0':'int.add.wrap(pos2,eight)'},
        'allow_extra':{'ok':'bool.and(profile,fits)'},
        'slot_address':{'width':'const() {"value":32}\n  distance:u64 = int.mul.wrap(number,width)'},
    }
    edits = (HERE/'edits.hia.inc').read_bytes()
    last,parts = 0,[]
    for fn,fields in anchors.items():
        start = before.index(('\nfn '+fn+'(').encode())
        stop = before.index(b'\nend\n',start)
        for key,old in fields.items():
            text = ('const() {"value":%d}'%old) if type(old) is int else old
            needle = ('  '+key+(':'+'bool' if key=='ok' else ':u64')+' = '+text+'\n').encode()
            header,edits = edits.split(b'\n',1)
            left,right,size = map(int,header.split())
            need(before.count(needle,start,stop)==1 and before.index(needle,start,stop)==left
                 and right==left+len(needle) and last<=left and 0<size<=len(edits),'change location')
            parts.extend([before[last:left],edits[:size]])
            edits,last = edits[size:],right
    need(not edits and b''.join(parts)+before[last:]+(HERE/'tuples.hia.inc').read_bytes()==after,'changes')
    old = asm.assemble_program(before).as_dict()['functions']
    core = asm.assemble_program(after)
    new = core.as_dict()['functions']
    changed = [f['name'] for f,g in zip(old,new[:-3],strict=True) if f!=g]
    need(changed==list(anchors) and [f['name'] for f in new[-3:]]==
         ['tuple_limit','result_prefix','result_stack'],'Core changes')
    return core,changed,{f['name']:f for f in old},{f['name']:f for f in new}


def verify(build):
    core,changed,before,after = source(build)
    need(digest((SHARED/'prove.py').read_bytes())=='4e21be82c9f9f7213a45c151cacbbfe5c3deebc535efb09a94dd6692d766ae0c',
         'symbolic operator definitions')
    schema,tag,exports,mode,i,t,n,selector,ordinal,entry,number = z.BitVecs(
        'schema tag exports mode i t n selector ordinal entry number',64)
    workspace = object()
    queries = []

    def solve(label,query,expected=z.unsat):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(query)
        actual = solver.check()
        need(actual==expected,label+' '+str(actual))
        queries.append(dict(label=label,status=str(actual)))

    def call(name,args):
        if name in ('f37','f39'):
            mem,address = args
            if mem is not workspace:
                need(name=='f37','unexpected read')
                return z.Select(mem,address)
            k = z.simplify(address).as_long()
            return {1048568:schema,1032:tag,640:exports,232:mode,288:n,96:ordinal,4096+264:entry}[k]
        return run(name,args)

    def run(fn,args,block='start',level=0,functions=after):
        need(level<6,'unexpected local control flow')
        b, = [b for b in functions[fn]['blocks'] if b['id']==block]
        env = {p['name']:a for p,a in zip(b['params'],args,strict=True)}
        for op in b['ops']:
            if op['op'] in ('compare.gt','int.sub.wrap','int.div.checked'):
                left,right = [env[name] for name in op['args']]
                if op['op']=='compare.gt':
                    result = z.UGT(left,right)
                elif op['op']=='int.sub.wrap':
                    result = left-right
                else:
                    need(z.is_true(z.simplify(right==320)),'block record stride')
                    result = z.UDiv(left,right)
                env[op['out'][0]['name']] = result
            else:
                evaluate(op,env,call)
        term = b['term']
        if term['op']=='ret':
            return env[term['values'][0]]
        need(term['op']=='branch','unexpected terminator')
        def edge(jump):
            return run(fn,[env[k] for k in jump['args']],jump['target'],level+1,functions)
        return z.If(env[term['cond']],edge(term['then']),edge(term['else']))

    limit = run('tuple_limit',[workspace])
    profile = z.And(exports==1,mode==1,z.Or(schema==6,schema==7))
    solve('result limit',limit!=z.If(profile,word(5),word(3)))
    solve('fourth and fifth results reachable',z.And(schema==7,limit==5),z.sat)
    index = run('result_prefix',[i])+16*i
    solve('output staging',z.And(z.ULT(i,5),index!=z.If(z.ULT(i,3),296+16*i,1120+16*(i-3))))
    stack = run('result_stack',[workspace])
    solve('stack base',stack!=z.If(z.ULE(n,3),word(512),word(496)))
    solve('stack separation',z.And(z.ULE(n,5),z.Or(z.ULT(stack,25*16),z.UGT(stack+n*16,576))))

    normal = z.ULT(i,16)
    existing = z.And(schema==9,z.ULT(i,18),z.Or(t==1,t==5))
    added = z.And(schema==6,exports==1,mode==1,z.ULT(i,25),z.Or(*[t==k for k in (2,3,4,5,13)]))
    extended = z.And(tag==0,z.Or(existing,added))
    param = run('parameter_limit',[workspace,selector,i,t,word(4096)])
    edge = run('argument_limit',[workspace,selector,i,t])
    solve('internal block declarations',param!=z.Not(z.Or(normal,z.And(extended,selector==0,ordinal!=entry))))
    solve('edge arguments',edge!=z.Not(z.Or(normal,z.And(extended,selector==1))))
    solve('25th slot reachable',z.And(i==24,selector==1,z.Not(edge)),z.sat)
    solve('loan graph prefix',run('graph_count',[i])!=z.If(normal,i,word(16)))
    record = 1048576+320*number
    slot = run('slot_address',[record,i])
    domain = z.And(z.ULT(number,3072),z.ULT(i,25))
    exact = z.If(normal,record+32+16*i,65536+144*number+16*(i-16))
    solve('block slot equation',z.And(domain,slot!=exact))
    solve('metadata bounds',z.And(domain,z.If(normal,
          z.Or(z.ULT(slot,record+32),z.UGT(slot+16,record+288)),
          z.Or(z.ULT(slot,65536),z.UGT(slot+16,507904)))))

    # Relate the old and new field layouts without constraining the signature or actual values.
    old = z.Array('old_words',WORD,WORD)
    base = 4096+number*320
    new = old
    for k in range(3):
        new = z.Store(new,base+272+8*k,old[base+216+8*k])
    value,seen = z.BitVecs('actual seen',64)
    prior = run('shared_signature',[old,value,base,n,seen],functions=before)
    fresh = run('shared_signature',[new,value,base,n,seen])
    solve('relocated shared signature',z.And(z.ULT(number,192),prior!=fresh))

    metadata = {65536+144*k+16*j+d for k in range(3072) for j in range(9) for d in (0,8)}
    need(len(metadata)==55296 and min(metadata)==4096+192*320 and max(metadata)+8==507904
         and max(metadata)+8<=569344,'block region')
    need(192+5*8<=240 and 264+8==272 and 272+5*8<=320 and
         1032+8<=1120 and 1120+2*16<=1160 and 1160+5*8<=4096,'result record and scratch')
    return dict(schema='hepta.hia.selfhost-capacity.tuple-queries.v1',core=core.sha256,changed=changed,
                functions=len(after),blocks=sum(len(f['blocks']) for f in after.values()),
                operations=sum(len(b['ops']) for f in after.values() for b in f['blocks']),
                solver=z.get_version_string(),queries=queries,unique_extra_words=len(metadata),
                translation_proved=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
