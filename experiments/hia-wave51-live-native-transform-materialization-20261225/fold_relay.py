"""Exact proven standalone fold decoder 99096521f498787703e860e45f0dafe7d7d2e905116e86a60729a3e7e13fd7c3; constants/neutral framing e565df3a27712c0a813a441076e6f22f8291b1d2131e273a8437600fb45ddb4c f4b177992feec271f6697ae2f4f90016434ea1ef2fc11cc800e1ce4e31423b93."""
import struct
from copy import deepcopy
MAGIC=int.from_bytes(b'HIAFMR01','little');OUT=int.from_bytes(b'HIAFMO01','little');FOLD=int.from_bytes(b'HIAFOLD1','little')
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
TYPE_NAMES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
CLOSED_OPS=('bit.and','bit.or','bit.xor','bool.and','bool.or','buffer.fill_range','buffer.len','buffer.load','buffer.load.u64.le','buffer.store','buffer.store.u64.le','call','compare.eq','compare.ge','compare.gt','compare.le','compare.lt','compare.ne','const','int.add.wrap','int.cast','int.mul.wrap','int.shl.checked','int.shr.checked','int.sub.wrap','select')
Q=lambda *v:struct.pack("<"+"Q"*len(v),*v)

def unpack(x,p,n):return struct.unpack_from('<'+'Q'*n,x,p)

def slotname(n,t,types):
    assert n>0 and 1<=t<=len(TYPE_NAMES);name='v'+str(n-1);assert types[name]==TYPE_NAMES[t-1];return name

def decode(x,b,fn,bl):
    magic,version,f,z,nr,no,nt,zero=unpack(x,0,8);assert (magic,version,f,z,nr,zero)==(OUT,1,fn,bl,len(b['ops']),0)
    types={v['name']:v['type'] for v in b['params']+[v for o in b['ops'] for v in o['out']]}
    p=64;ops=[];previous=0
    for _ in range(no):
        old,op,n,t,na,k,kind,value=unpack(x,p,8);p+=64
        assert previous<old<=nr and 1<=op<=len(OP_NAMES);previous=old
        out=[] if n==t==0 else [{'name':slotname(n,t,types),'type':TYPE_NAMES[t-1]}]
        if k==kind==value==0:a={}
        elif (k,kind)==(2,1):a={'value':value}
        elif (k,kind,value)==(1,3,1):a={'mode':'wrap'}
        elif (k,kind)==(3,3):a={'function':'f'+str(value)}
        else:raise ValueError('invalid selected attr')
        args=[]
        for _ in range(na):
            args.append(slotname(*unpack(x,p,2),types));p+=16
        ops.append(dict(op=OP_NAMES[op-1],out=out,args=args,attrs=a))
    refs=[]
    for _ in range(nt):
        refs.append(slotname(*unpack(x,p,2),types));p+=16
    assert p==len(x)
    result=deepcopy(b);result['ops']=ops;t=result['term']
    if t['op']=='ret':assert len(refs)==len(t['values']);t['values']=refs
    elif t['op']=='jump':assert len(refs)==len(t['args']);t['args']=refs
    elif t['op']=='branch':
        n=len(t['then']['args']);m=len(t['else']['args']);assert len(refs)==1+n+m
        t['cond']=refs[0];t['then']['args']=refs[1:1+n];t['else']['args']=refs[1+n:]
    else:assert t['op']=='trap' and not refs
    return result

def tcode(x):return TYPE_NAMES.index(x)+1

def label(s):assert s[0]=='v' and str(int(s[1:]))==s[1:];return int(s[1:])+1

def slot(o):return (label(o['name']),tcode(o['type']))

def attrs(o):
 a=o['attrs']
 if not a:return (0,0,0)
 if set(a)=={'value'}:
  assert type(a['value']) is int and 0<=a['value']<2**64
  return (2,1,a['value'])
 if a=={'mode':'wrap'}:return (1,3,1)
 assert set(a)=={'function'} and 1<=int(a['function'][1:])<=125 and a['function']=='f'+str(int(a['function'][1:]))
 return (3,3,int(a['function'][1:]))

def termrefs(b):
 t=b['term'];k=t['op']
 if k=='ret':return t['values']
 if k=='jump':return t['args']
 if k=='branch':return [t['cond']]+t['then']['args']+t['else']['args']
 assert k=='trap';return []
def packet(fn,b,f,r):
    from hepta.hia_author_constant_fold_frame import frame
    fresh,names,oldrows=frame(b);assert f==fresh
    _,np,nr,ns,nrefs,nt,z0,z1=struct.unpack_from('<8Q',f);assert z0==z1==0
    assert struct.unpack_from('<4Q',r)==(FOLD,nr,ns,nt)
    assert struct.unpack_from('<'+'Q'*(ns+1),r,32+16*nr)==tuple(range(ns+1))
    slots=b['params']+[v for o in b['ops'] for v in o['out']];assert [v['name']for v in slots]==names
    assert all(o['op']in CLOSED_OPS for o in b['ops'])
    metadata=b''.join(Q(*slot(v))for v in slots)+b''.join(Q(OP_NAMES.index(o['op'])+1,*attrs(o))for o in b['ops'])
    return Q(MAGIC,1,int(fn[1:])+1,int(b['id'][1:])+1,len(f),len(r),nr,ns)+f+r+metadata
