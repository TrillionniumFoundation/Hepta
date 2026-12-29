"""Independent mixed unsigned Core admission and strict HCFG6406 wire oracle."""
import itertools,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
if not __debug__:raise RuntimeError('strict source admission requires assertions')
MAGIC=int.from_bytes(b'HCFG6406','little');T={'u8':1,'u32':2,'u64':3,'bool':4};W={'u8':8,'u32':32,'u64':64,'bool':1};O={'const':1,'int.add.wrap':2,'int.sub.wrap':3,'int.mul.wrap':4,'compare.eq':5,'compare.ne':6,'compare.lt':7,'int.cast':8}
def admit(doc):
    p=verify_program(doc);d=p.as_dict();assert d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1;f=d['functions'][0];bs=f['blocks'];assert d['exports']==[f['name']] and f['entry']==bs[0]['id'] and f['params']==bs[0]['params'] and len(f['params'])<=4 and all(x['type'] in ('u8','u32','u64') for x in f['params']) and len(f['returns'])==1 and f['returns'][0] in ('u8','u32','u64') and f['effects']==[] and 1<=len(bs)<=8
    raw=bytearray(struct.pack('<4Q',MAGIC,len(bs),len(f['params']),T[f['returns'][0]]));ids={b['id']:i for i,b in enumerate(bs)}
    for b in bs:
        params=b['params'];ops=b['ops'];assert len(params)<=4 and len(ops)<=4 and all(x['type'] in T for x in params);slots={x['name']:(i,x['type']) for i,x in enumerate(params)};types=[T[x['type']] for x in params]+[0]*(4-len(params));records=[]
        for i,op in enumerate(ops):
            k=O[op['op']];assert len(op['out'])==1;v=op['out'][0];typ=v['type'];assert typ in T and v['name'] not in slots;args=[slots[a] for a in op['args']];x=y=imm=0
            if k==1:
                assert typ!='bool' and args==[] and set(op['attrs'])=={'value'};imm=op['attrs']['value'];assert type(imm) is int and 0<=imm<1<<W[typ]
            elif k==8:
                assert typ!='bool' and len(args)==1 and args[0][1]!='bool' and op['attrs']=={'mode':'wrap'};x=args[0][0]
            else:
                assert len(args)==2 and args[0][1]==args[1][1] and args[0][1]!='bool' and op['attrs']=={} and typ==('bool' if k>=5 else args[0][1]);x,y=[a[0] for a in args]
            slots[v['name']]=(len(params)+i,typ);records.extend((k,x,y,imm,T[typ]))
        def edge(e):
            i=ids[e['target']];args=[slots[a] for a in e['args']];assert [t for _,t in args]==[x['type'] for x in bs[i]['params']];return i,len(args),[v for v,_ in args]+[0]*(4-len(args))
        term=b['term'];cond=t0=a0=t1=a1=0;e0=e1=[0]*4
        if term['op']=='ret':
            kind=1;assert len(term['values'])==1;cond,typ=slots[term['values'][0]];assert typ==f['returns'][0]
        elif term['op']=='jump':kind=2;t0,a0,e0=edge(term)
        else:
            assert term['op']=='branch';kind=3;cond,typ=slots[term['cond']];assert typ=='bool';t0,a0,e0=edge(term['then']);t1,a1,e1=edge(term['else'])
        records+=[0]*(20-len(records));raw.extend(struct.pack('<40Q',len(params),len(ops),kind,cond,t0,a0,t1,a1,*e0,*e1,*types,*records))
    return p,bytes(raw)
def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret,branch,jump,constant
    def ar(op,args,out,t):return operation(op,args,[(out,t)])
    def cast(v,out,t):return operation('int.cast',[v],[(out,t)],mode='wrap')
    a=[('a','u8'),('b','u32'),('c','u64')];choice=[('s','u8'),('wb','u32'),('wc','u64'),('flag','bool')];small=[('v','u8'),('n','u32'),('w','u64')];large=[('x','u8'),('y','u32'),('z','u64')]
    f=function('hia_mixed_branch',a,['u8'],[],[block('entry',a,[cast('b','b8','u8'),ar('int.add.wrap',['a','b8'],'sum','u8'),ar('compare.lt',['sum','a'],'overflow','bool')],jump('choice','sum','b','c','overflow')),block('choice',choice,[],branch('flag','small',['s','wb','wc'],'large',['s','wb','wc'])),block('small',small,[cast('w','w8','u8'),ar('int.mul.wrap',['v','w8'],'mul','u8')],ret('mul')),block('large',large,[cast('z','z8','u8'),ar('int.sub.wrap',['x','z8'],'sub','u8')],ret('sub'))])
    a=[('n','u32'),('a','u8'),('seed','u64')];test=[('qn','u32'),('qa','u8'),('acc','u32')];body=[('bn','u32'),('ba','u8'),('bx','u32')];done=[('final','u32')]
    g=function('hia_mixed_counter',a,['u32'],[],[block('entry',a,[cast('seed','start','u32')],jump('test','n','a','start')),block('test',test,[constant('zero','u32',0),ar('compare.ne',['qn','zero'],'more','bool')],branch('more','body',['qn','qa','acc'],'done',['acc'])),block('body',body,[cast('ba','wide','u32'),ar('int.add.wrap',['bx','wide'],'sum','u32'),constant('one','u32',1),ar('int.sub.wrap',['bn','one'],'next','u32')],jump('test','next','ba','sum')),block('done',done,[],ret('final'))])
    def doc(f):return {'schema':'hepta.hia.program.v8','module':f['name']+'_core','functions':[f],'exports':[f['name']]}
    c1=[];c2=[]
    for a,b,c in itertools.product((0,1,17,127,254,255),(0,1,255,256,1<<31,(1<<32)-1),(0,1,255,1<<63,(1<<64)-1)):
        s=(a+b)&255;r=(s*(c&255) if s<a else s-(c&255))&255;c1.append({'arguments':[a,b,c],'expected':r})
    for n,a,seed in itertools.product((0,1,2,3,7,17),(0,1,127,255),(0,1,(1<<32)-1,1<<63,(1<<64)-1)):
        c2.append({'arguments':[n,a,seed],'expected':(seed+n*a)&0xffffffff})
    return [{'name':f['name'],'type':'u8','document':doc(f),'cases':c1},{'name':g['name'],'type':'u32','document':doc(g),'cases':c2}]
