"""Independent mixed unsigned Core admission and strict HCFG6408 wire oracle."""
import itertools,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from hepta.hia_program import verify_program
if not __debug__:raise RuntimeError('strict source admission requires assertions')
MAGIC=int.from_bytes(b'HCFG6408','little');T={'u8':1,'u32':2,'u64':3,'bool':4,'i8':5,'i32':6,'i64':7};W={'u8':8,'u32':32,'u64':64,'bool':1,'i8':8,'i32':32,'i64':64};O={'const':1,'int.add.wrap':2,'int.sub.wrap':3,'int.mul.wrap':4,'compare.eq':5,'compare.ne':6,'compare.lt':7,'int.cast':8,'bit.and':9,'bit.or':10,'bit.xor':11,'bit.not':12,'int.shl.checked':13,'int.shr.checked':14,'select':15,'bool.not':16,'bool.and':17,'bool.or':18}
def admit(doc):
    p=verify_program(doc);d=p.as_dict();assert d['schema']=='hepta.hia.program.v8' and len(d['functions'])==1;f=d['functions'][0];bs=f['blocks'];assert d['exports']==[f['name']] and f['entry']==bs[0]['id'] and f['params']==bs[0]['params'] and len(f['params'])<=4 and all(x['type'] in ('u8','u32','u64','i8','i32','i64') for x in f['params']) and len(f['returns'])==1 and f['returns'][0] in ('u8','u32','u64','i8','i32','i64') and f['effects'] in ([],['trap']) and 1<=len(bs)<=8
    raw=bytearray(struct.pack('<4Q',MAGIC,len(bs),len(f['params']),T[f['returns'][0]]+16*len(f['effects'])));ids={b['id']:i for i,b in enumerate(bs)}
    for b in bs:
        params=b['params'];ops=b['ops'];assert len(params)<=4 and len(ops)<=4 and all(x['type'] in T for x in params);slots={x['name']:(i,x['type']) for i,x in enumerate(params)};types=[T[x['type']] for x in params]+[0]*(4-len(params));records=[]
        for i,op in enumerate(ops):
            k=O[op['op']];assert len(op['out'])==1;v=op['out'][0];typ=v['type'];assert typ in T and v['name'] not in slots;args=[slots[a] for a in op['args']];x=y=imm=0
            if k==1:
                assert typ!='bool' and args==[] and set(op['attrs'])=={'value'};imm=op['attrs']['value'];assert type(imm) is int and (-(1<<(W[typ]-1))<=imm<(1<<(W[typ]-1)) if typ.startswith('i') else 0<=imm<1<<W[typ]);imm&=(1<<64)-1
            elif k==8:
                assert typ!='bool' and len(args)==1 and args[0][1]!='bool' and op['attrs']=={'mode':'wrap'};x=args[0][0]
            elif k in (12,16):
                assert len(args)==1 and args[0][1]==typ and op['attrs']=={} and (typ=='bool')==(k==16);x=args[0][0]
            elif k==15:
                assert len(args)==3 and args[0][1]=='bool' and args[1][1]==args[2][1]==typ and op['attrs']=={};x,y,imm=[a[0] for a in args]
            elif k in (17,18):
                assert len(args)==2 and args[0][1]==args[1][1]==typ=='bool' and op['attrs']=={};x,y=[a[0] for a in args]
            else:
                assert len(args)==2 and args[0][1]==args[1][1] and args[0][1]!='bool' and op['attrs']=={} and typ==('bool' if 5<=k<=7 else args[0][1]);x,y=[a[0] for a in args]
                if k in (13,14):
                    assert f['effects']==['trap'] and len(params)<=y<len(params)+i;prior=ops[y-len(params)];assert prior['op']=='const' and prior['out'][0]['type']==typ and 0<=prior['attrs']['value']<W[typ]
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
    raw=[('a','u8'),('b','u8'),('c','u32')];combine=[('m','u8'),('x','u8'),('not_equal','bool')];choose=[('n','u8'),('d','u8'),('both','bool'),('lt','bool')]
    f=function('hia_bits_select',raw,['u8'],[],[block('entry',raw,[ar('bit.and',['a','b'],'andv','u8'),ar('bit.xor',['a','b'],'xorv','u8'),ar('compare.eq',['andv','xorv'],'equal','bool'),ar('bool.not',['equal'],'ne','bool')],jump('combine','andv','xorv','ne')),block('combine',combine,[ar('bit.or',['m','x'],'orv','u8'),ar('bit.not',['orv'],'inv','u8'),ar('compare.lt',['m','x'],'less','bool'),ar('bool.and',['not_equal','less'],'bothv','bool')],jump('choose','inv','x','bothv','less')),block('choose',choose,[ar('bool.or',['both','lt'],'cond','bool'),ar('select',['cond','both','lt'],'selected_bool','bool'),ar('select',['selected_bool','n','d'],'out','u8')],ret('out'))])
    a=[('a','i32'),('b','u32'),('c','i8')];finish=[('r','i32'),('l','i32')]
    g=function('hia_bits_signed_shift',a,['i32'],['trap'],[block('entry',a,[constant('k','i32',31),ar('int.shr.checked',['a','k'],'right','i32'),constant('one','i32',1),ar('int.shl.checked',['a','one'],'left','i32')],jump('finish','right','left')),block('finish',finish,[ar('bit.xor',['r','l'],'value','i32')],ret('value'))])
    a=[('a','u8'),('b','u8'),('c','u64')];h=function('hia_bits_byte_shift',a,['u8'],['trap'],[block('entry',a,[constant('k','u8',7),ar('int.shl.checked',['a','k'],'l','u8'),ar('int.shr.checked',['b','k'],'r','u8'),ar('bit.or',['l','r'],'out','u8')],ret('out'))])
    a=[('a','u64'),('b','u64'),('c','u8')];j=function('hia_bits_word_shift',a,['u64'],['trap'],[block('entry',a,[constant('k','u64',63),ar('int.shl.checked',['a','k'],'l','u64'),ar('int.shr.checked',['b','k'],'r','u64'),ar('bit.xor',['l','r'],'out','u64')],ret('out'))])
    a=[('a','i64'),('b','u32'),('c','i8')];k=function('hia_bits_signed_word_shift',a,['i64'],['trap'],[block('entry',a,[constant('k','i64',63),ar('int.shr.checked',['a','k'],'r','i64'),constant('one','i64',1),ar('int.shl.checked',['a','one'],'l','i64')],jump('finish','r','l')),block('finish',[('fr','i64'),('fl','i64')],[ar('bit.xor',['fr','fl'],'out','i64')],ret('out'))])
    def doc(f):return {'schema':'hepta.hia.program.v8','module':f['name']+'_core','functions':[f],'exports':[f['name']]}
    mask=(1<<64)-1
    def row(args,result):return {'arguments':list(args),'semantic_expected':result,'expected':result&mask}
    c1=[];c2=[];c3=[];c4=[];c5=[]
    for a,b,c in itertools.product((0,1,7,127,128,255),(0,1,7,127,128,255),(0,1,0xffffffff)):
        m=a&b;x=a^b;cond=m<x;v=(~(m|x)&255) if cond else x;c1.append(row((a,b,c),v))
    for a,b,c in itertools.product((-(1<<31),-(1<<31)+1,-1,0,1,(1<<31)-2,(1<<31)-1),(0,1,0xffffffff),(-128,0,127)):c2.append(row((a,b,c),wrap((a>>31) ^ wrap(a<<1,32),32)))
    for a,b,c in itertools.product((0,1,7,127,128,255),(0,1,7,127,128,255),(0,1,mask)):c3.append(row((a,b,c),((a<<7)&255)|(b>>7)))
    for a,b,c in itertools.product((0,1,2,1<<63,mask-1,mask),(0,1,2,1<<63,mask-1,mask),(0,1,255)):c4.append(row((a,b,c),((a<<63)&mask)^(b>>63)))
    for a,b,c in itertools.product((-(1<<63),-(1<<63)+1,-1,0,1,(1<<63)-2,(1<<63)-1),(0,1,0xffffffff),(-128,0,127)):c5.append(row((a,b,c),wrap((a>>63)^wrap(a<<1,64),64)))
    return [{'name':v['name'],'type':v['returns'][0],'document':doc(v),'cases':rows} for v,rows in ((f,c1),(g,c2),(h,c3),(j,c4),(k,c5))]
