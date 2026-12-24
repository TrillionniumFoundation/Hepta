"""Independent canonical Core guard-shape admission and packet representation."""
import itertools,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
T={'u8':1,'u32':2,'u64':3,'bool':4};W={'u8':8,'u32':32,'u64':64,'bool':1};MAGIC=int.from_bytes(b'HCFG6409','little');O={'const':1,'compare.ne':6,'compare.lt':7,'int.shl.checked':13,'int.shr.checked':14,'int.div.checked':19,'int.rem.checked':20}
if not __debug__:raise RuntimeError('strict scope requires assertions')
def admit(doc):
    p=verify_program(doc);d=p.as_dict();assert d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1;f=d['functions'][0];assert d['exports']==[f['name']] and f['effects']==['trap'] and len(f['params'])==2 and len(f['returns'])==1 and len(f['blocks'])==3;t=f['returns'][0];assert t in ('u8','u32','u64') and all(x['type']==t for x in f['params'])
    e,g,b=f['blocks'];assert e['id']==f['entry'] and e['params']==f['params'] and len(e['ops'])==2 and len(g['params'])==2 and [x['type'] for x in g['params']]==[t,t] and len(g['ops'])==1 and b['params']==[] and len(b['ops'])==1
    const,compare=e['ops'];safe=g['ops'][0];ref=b['ops'][0];a,n=[x['name'] for x in e['params']];cn=const['out'][0]['name'];condition=compare['out'][0]['name'];ka,kn=[x['name'] for x in g['params']]
    assert safe['op'] in ('int.shl.checked','int.shr.checked','int.div.checked','int.rem.checked') and safe['args']==[ka,kn] and safe['out'][0]['type']==t
    shift=safe['op'] in ('int.shl.checked','int.shr.checked');limit=W[t] if shift else 0
    assert const['op']=='const' and const['out'][0]['type']==t and const['attrs']=={'value':limit} and compare['op']==('compare.lt' if shift else 'compare.ne') and compare['args']==[n,cn] and compare['out'][0]['type']=='bool'
    assert e['term']=={'op':'branch','cond':condition,'then':{'target':g['id'],'args':[a,n]},'else':{'target':b['id'],'args':[]}} and g['term']=={'op':'ret','values':[safe['out'][0]['name']]} and ref['op']=='const' and ref['out'][0]['type']==t and b['term']=={'op':'ret','values':[ref['out'][0]['name']]}
    ty=T[t];raw=bytearray(struct.pack('<4Q',MAGIC,3,2,ty+16));rows=[(2,2,3,3,1,2,2,0,[0,1,0,0],[0]*4,[ty,ty,0,0],[1,0,0,limit,ty,O[compare['op']],1,2,0,4]+[0]*10),(2,1,1,2,0,0,0,0,[0]*4,[0]*4,[ty,ty,0,0],[O[safe['op']],0,1,0,ty]+[0]*15),(0,1,1,0,0,0,0,0,[0]*4,[0]*4,[0]*4,[1,0,0,ref['attrs']['value'],ty]+[0]*15)]
    for row in rows:raw.extend(struct.pack('<40Q',*row[:8],*row[8],*row[9],*row[10],*row[11]));assert len(row[11])==20
    return p,bytes(raw)
def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret,branch,constant
    result=[]
    for name,t,op,sentinel in [('hia_guarded_byte_shl','u8','int.shl.checked',165),('hia_guarded_dword_shr','u32','int.shr.checked',0xdeadbeef),('hia_guarded_word_div','u64','int.div.checked',(1<<64)-1),('hia_guarded_word_rem','u64','int.rem.checked',0)]:
        shift='shl' in op or 'shr' in op;limit=W[t] if shift else 0;args=[('a',t),('n',t)];safe=[('va',t),('vn',t)];f=function(name,args,[t],['trap'],[block('entry',args,[constant('limit',t,limit),operation('compare.lt' if shift else 'compare.ne',['n','limit'],[('ok','bool')])],branch('ok','safe',['a','n'],'refuse',[])),block('safe',safe,[operation(op,['va','vn'],[('result',t)])],ret('result')),block('refuse',[],[constant('sentinel',t,sentinel)],ret('sentinel'))]);doc={'schema':'hepta.hia.program.v8','module':name+'_core','functions':[f],'exports':[name]};mask=(1<<W[t])-1
        if shift:vs=(0,1,2,7,limit-1,limit,limit+1,mask)
        else:vs=(0,1,2,3,7,1<<63,mask-1,mask)
        samples=sorted(set((0,1,3,127,128,mask//2,mask-1,mask)));cases=[]
        for av,n in itertools.product(samples,vs):
            if shift:r=((av<<n)&mask if 'shl' in op else av>>n) if n<limit else sentinel
            else:r=(av//n if 'div' in op else av%n) if n else sentinel
            cases.append({'arguments':[av,n],'expected':r,'semantic_expected':r})
        result.append({'name':name,'type':t,'document':doc,'cases':cases})
    return result
