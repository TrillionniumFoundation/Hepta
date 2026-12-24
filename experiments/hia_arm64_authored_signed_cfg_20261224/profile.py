"""Independent mixed unsigned Core admission and strict HCFG6407 wire oracle."""
import itertools,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
if not __debug__:raise RuntimeError('strict source admission requires assertions')
MAGIC=int.from_bytes(b'HCFG6407','little');T={'u8':1,'u32':2,'u64':3,'bool':4,'i8':5,'i32':6,'i64':7};W={'u8':8,'u32':32,'u64':64,'bool':1,'i8':8,'i32':32,'i64':64};O={'const':1,'int.add.wrap':2,'int.sub.wrap':3,'int.mul.wrap':4,'compare.eq':5,'compare.ne':6,'compare.lt':7,'int.cast':8}
def admit(doc):
    p=verify_program(doc);d=p.as_dict();assert d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1;f=d['functions'][0];bs=f['blocks'];assert d['exports']==[f['name']] and f['entry']==bs[0]['id'] and f['params']==bs[0]['params'] and len(f['params'])<=4 and all(x['type'] in ('u8','u32','u64','i8','i32','i64') for x in f['params']) and len(f['returns'])==1 and f['returns'][0] in ('u8','u32','u64','i8','i32','i64') and f['effects']==[] and 1<=len(bs)<=8
    raw=bytearray(struct.pack('<4Q',MAGIC,len(bs),len(f['params']),T[f['returns'][0]]));ids={b['id']:i for i,b in enumerate(bs)}
    for b in bs:
        params=b['params'];ops=b['ops'];assert len(params)<=4 and len(ops)<=4 and all(x['type'] in T for x in params);slots={x['name']:(i,x['type']) for i,x in enumerate(params)};types=[T[x['type']] for x in params]+[0]*(4-len(params));records=[]
        for i,op in enumerate(ops):
            k=O[op['op']];assert len(op['out'])==1;v=op['out'][0];typ=v['type'];assert typ in T and v['name'] not in slots;args=[slots[a] for a in op['args']];x=y=imm=0
            if k==1:
                assert typ!='bool' and args==[] and set(op['attrs'])=={'value'};imm=op['attrs']['value'];assert type(imm) is int and (-(1<<(W[typ]-1))<=imm<(1<<(W[typ]-1)) if typ.startswith('i') else 0<=imm<1<<W[typ]);imm&=(1<<64)-1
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
def wrap(v,bits):
    v&=(1<<bits)-1;return v-(1<<bits) if v>>(bits-1) else v

def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret,branch,jump,constant
    def ar(op,args,out,t):return operation(op,args,[(out,t)])
    def cast(v,out,t):return operation('int.cast',[v],[(out,t)],mode='wrap')
    a=[('a','i8'),('b','i32'),('c','u64')];choice=[('s','i8'),('wb','i32'),('wc','u64'),('flag','bool')];small=[('v','i8'),('n','i32'),('w','u64')];large=[('x','i8'),('y','i32'),('z','u64')]
    f=function('hia_signed_branch',a,['i32'],[],[block('entry',a,[cast('b','b8','i8'),ar('int.add.wrap',['a','b8'],'sum','i8'),ar('compare.lt',['sum','a'],'less','bool')],jump('choice','sum','b','c','less')),block('choice',choice,[],branch('flag','small',['s','wb','wc'],'large',['s','wb','wc'])),block('small',small,[cast('v','v32','i32'),constant('neg','i32',-2147483648),ar('int.add.wrap',['n','neg'],'p','i32'),ar('int.add.wrap',['v32','p'],'r','i32')],ret('r')),block('large',large,[cast('x','x32','i32'),cast('z','z32','i32'),ar('int.sub.wrap',['x32','z32'],'sub','i32')],ret('sub'))])
    a=[('n','u8'),('a','i8'),('seed','i64')];test=[('qn','u8'),('qa','i8'),('acc','i64')];body=[('bn','u8'),('ba','i8'),('bx','i64')];done=[('final','i64')]
    g=function('hia_signed_loop',a,['i64'],[],[block('entry',a,[constant('min','i64',-9223372036854775808),ar('int.add.wrap',['seed','min'],'start','i64')],jump('test','n','a','start')),block('test',test,[constant('zero','u8',0),ar('compare.ne',['qn','zero'],'more','bool')],branch('more','body',['qn','qa','acc'],'done',['acc'])),block('body',body,[cast('ba','wide','i64'),ar('int.add.wrap',['bx','wide'],'sum','i64'),constant('one','u8',1),ar('int.sub.wrap',['bn','one'],'next','u8')],jump('test','next','ba','sum')),block('done',done,[],ret('final'))])
    a=[('a','i8'),('b','u32'),('c','i32')]
    h=function('hia_signed_cast',a,['u64'],[],[block('entry',a,[cast('a','ua','u64'),cast('b','sb','i64'),cast('sb','ub','u64'),ar('int.add.wrap',['ua','ub'],'sum','u64')],ret('sum'))])
    def doc(f):return {'schema':'hepta.hia.program.v8','module':f['name']+'_core','functions':[f],'exports':[f['name']]}
    c1=[];c2=[];c3=[];mask=(1<<64)-1
    def row(args,result):return {'arguments':list(args),'semantic_expected':result,'expected':result&mask}
    for a,b,c in itertools.product((-128,-127,-1,0,1,127),(-2147483648,-129,-1,0,128,2147483647),(0,1,255,1<<63,mask)):
        s=wrap(a+b,8);r=wrap(s+b-(1<<31),32) if s<a else wrap(s-c,32);c1.append(row((a,b,c),r))
    for n,a,seed in itertools.product((0,1,2,3,7,17),(-128,-1,1,127),(-(1<<63),-1,0,1,(1<<63)-1)):
        c2.append(row((n,a,seed),wrap(seed-(1<<63)+n*a,64)))
    for a,b,c in itertools.product((-128,-1,0,127),(0,1,(1<<31),0xffffffff),(-2147483648,0,2147483647)):
        c3.append(row((a,b,c),(a+b)&mask))
    return [{'name':f['name'],'type':'i32','document':doc(f),'cases':c1},{'name':g['name'],'type':'i64','document':doc(g),'cases':c2},{'name':h['name'],'type':'u64','document':doc(h),'cases':c3}]
