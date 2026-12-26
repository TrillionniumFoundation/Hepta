"""Emit a Q53-envelope optimizer; the chosen Q48 weight is computed in HIA.

The host supplies a concave envelope, a closed integer domain and a proved
rounding-gap bound. The native program refuses ambiguous or nonpositive edits.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LINES = ['hia-asm.v1 hepta.hia.program.v8 maxmargin_q53_v1']
counter = 0

def emit(s): LINES.append(s)
def name():
    global counter
    counter += 1
    return 'v'+str(counter)
def op(t,s):
    v=name();emit('  '+v+':'+t+' = '+s);return v
def const(t,n): return op(t,'const() {"value":'+str(n)+'}')
def block(label,types):
    vs=[name() for _ in types]
    emit('block '+label+'('+','.join(v+':'+t for v,t in zip(vs,types))+')')
    return vs
def fn(label,types,result,effects):
    vs=[name() for _ in types];args=','.join(v+':'+t for v,t in zip(vs,types))
    emit('fn '+label+'('+args+') -> ('+result+') effects('+effects+') entry(entry)')
    emit('block entry('+args+')');return vs
def branch(c,y,ya,n,na):emit('  branch '+c+' '+y+'('+','.join(ya)+') '+n+'('+','.join(na)+')')
def jump(label,args):emit('  jump '+label+'('+','.join(args)+')')
def ret(v):emit('  ret('+v+')')
def cast(t,v):return op(t,'int.cast('+v+') {"mode":"wrap"}')
def calc(t,operation,*vs):return op(t,operation+'('+','.join(vs)+')')
def call(t,label,*vs):return op(t,'call('+','.join(vs)+') {"function":"'+label+'"}')
def choose(t,c,a,b):return calc(t,'select',c,a,b)
def minimum(a,b):return choose('i64',calc('bool','compare.lt',a,b),a,b)
def maximum(a,b):return choose('i64',calc('bool','compare.gt',a,b),a,b)
def conjunction(checks):
    value=checks[0]
    for check in checks[1:]:value=calc('bool','bool.and',value,check)
    return value

buf,offset=fn('load64le',['readbuf','usize'],'u64','read,trap')
word=const('u64',0)
for i in range(8):
    at=calc('usize','int.add.checked',offset,const('usize',i))
    byte=calc('u8','buffer.load',buf,at)
    shifted=calc('u64','int.shl.checked',cast('u64',byte),const('u64',8*i))
    word=calc('u64','bit.or',word,shifted)
ret(word);emit('end')

buf,offset,word=fn('store64le',['mutbuf','usize','u64'],'u32','write,trap')
for i in range(8):
    at=calc('usize','int.add.checked',offset,const('usize',i))
    byte=cast('u8',calc('u64','int.shr.checked',word,const('u64',8*i)))
    emit('  _ = buffer.store('+','.join([buf,at,byte])+')')
ret(const('u32',0));emit('end')

l,u,c,k=fn('envelope',['i64']*4,'i64','trap')
scaled=calc('i64','int.mul.checked',k,const('i64',32))
ret(minimum(minimum(calc('i64','int.add.checked',l,scaled),calc('i64','int.sub.checked',u,scaled)),c))
emit('end')
k,lo,hi=fn('clamp',['i64']*3,'i64','trap')
ret(minimum(maximum(k,lo),hi));emit('end')

k,=fn('encode_q48',['i64'],'u64','trap')
branch(calc('bool','compare.ne',k,const('i64',0)),'nonzero',[k],'zero',[])
block('zero',[]);ret(const('u64',0))
k,=block('nonzero',['i64'])
negative=calc('bool','compare.lt',k,const('i64',0))
mag=cast('u64',choose('i64',negative,calc('i64','int.sub.checked',const('i64',0),k),k))
sign=choose('u64',negative,const('u64',2**63),const('u64',0))
jump('exponent',[mag,mag,const('u64',0),sign])
mag,scan,p,sign=block('exponent',['u64']*4)
branch(calc('bool','compare.gt',scan,const('u64',1)),'shift',[mag,scan,p,sign],'assemble',[mag,p,sign])
mag,scan,p,sign=block('shift',['u64']*4)
jump('exponent',[mag,calc('u64','int.shr.checked',scan,const('u64',1)),calc('u64','int.add.checked',p,const('u64',1)),sign])
mag,p,sign=block('assemble',['u64']*3)
leading=calc('u64','int.shl.checked',const('u64',1),p)
fraction=calc('u64','int.sub.checked',mag,leading)
fraction=calc('u64','int.shl.checked',fraction,calc('u64','int.sub.checked',const('u64',52),p))
exponent=calc('u64','int.shl.checked',calc('u64','int.add.checked',p,const('u64',975)),const('u64',52))
ret(calc('u64','bit.or',calc('u64','bit.or',sign,exponent),fraction));emit('end')

buf,out=fn('program_maxmargin',['readbuf','mutbuf'],'u32','read,write,trap')
good=conjunction([calc('bool','compare.eq',calc('usize','buffer.len',buf),const('usize',56)),
                  calc('bool','compare.eq',calc('usize','buffer.len',out),const('usize',1336))])
branch(good,'header',[buf,out],'error10',[])
buf,out=block('header',['readbuf','mutbuf'])
header=call('u64','load64le',buf,const('usize',0))
branch(calc('bool','compare.eq',header,const('u64',int.from_bytes(b'M531'+bytes(4),'little'))),'read',[buf,out],'error10',[])
buf,out=block('read',['readbuf','mutbuf'])
fields=[cast('i64',call('u64','load64le',buf,const('usize',8+8*i))) for i in range(6)]
l,u,c,lo,hi,e=fields
checks=[]
for value,lower,upper in [(l,-2**60,2**60),(u,-2**60,2**60),(c,-2**60,2**60),
                           (lo,-2**48,2**48),(hi,-2**48,2**48),(e,0,2**60)]:
    checks += [calc('bool','compare.ge',value,const('i64',lower)),calc('bool','compare.le',value,const('i64',upper))]
branch(conjunction(checks),'domain',[out]+fields,'error11',[])
out,l,u,c,lo,hi,e=block('domain',['mutbuf']+['i64']*6)
branch(calc('bool','compare.le',lo,hi),'crossing',[out,l,u,c,lo,hi,e],'error12',[])
out,l,u,c,lo,hi,e=block('crossing',['mutbuf']+['i64']*6)
diff=calc('i64','int.sub.checked',u,l)
negative=calc('bool','compare.lt',diff,const('i64',0))
mag=cast('u64',choose('i64',negative,calc('i64','int.sub.checked',const('i64',0),diff),diff))
q=cast('i64',calc('u64','int.shr.checked',mag,const('u64',6)))
has_rem=calc('bool','compare.ne',calc('u64','bit.and',mag,const('u64',63)),const('u64',0))
adjust=choose('i64',has_rem,const('i64',1),const('i64',0))
neg_floor=calc('i64','int.sub.checked',calc('i64','int.sub.checked',const('i64',0),q),adjust)
floor=choose('i64',negative,neg_floor,q)
ka=call('i64','clamp',floor,lo,hi)
kb=call('i64','clamp',calc('i64','int.add.checked',floor,const('i64',1)),lo,hi)
ma=call('i64','envelope',l,u,c,ka);mb=call('i64','envelope',l,u,c,kb)
second_better=calc('bool','compare.gt',mb,ma)
k=choose('i64',second_better,kb,ka);best=choose('i64',second_better,mb,ma)
lower=calc('i64','int.sub.checked',best,e)
branch(calc('bool','compare.gt',lower,const('i64',0)),'neighbors',[out,l,u,c,lo,hi,e,k,best,lower],'error14',[])
out,l,u,c,lo,hi,e,k,best,lower=block('neighbors',['mutbuf']+['i64']*9)
km=calc('i64','int.sub.checked',k,const('i64',1));kp=calc('i64','int.add.checked',k,const('i64',1))
mm=call('i64','envelope',l,u,c,km);mp=call('i64','envelope',l,u,c,kp)
sentinel=const('i64',-(2**62))
mm=choose('i64',calc('bool','compare.gt',k,lo),mm,sentinel)
mp=choose('i64',calc('bool','compare.lt',k,hi),mp,sentinel)
competitor=maximum(mm,mp)
branch(calc('bool','compare.gt',lower,competitor),'write',[out,k,best,lower,competitor,l,u,c,e],'error13',[])
out,k,best,lower,competitor,l,u,c,e=block('write',['mutbuf']+['i64']*8)
bits=call('u64','encode_q48',k)
emit('  _ = buffer.fill_range('+','.join([out,const('usize',0),const('usize',1336),const('u8',0)])+')')
for i,value in enumerate([k,best,lower,competitor,l,u,c,e]):
    call('u32','store64le',out,const('usize',8*i),cast('u64',value))
call('u32','store64le',out,const('usize',64+101*8),bits)
ret(const('u32',0))
for error in (10,11,12,13,14):
    block('error'+str(error),[]);ret(const('u32',error))
emit('end')

raw=('\n'.join(LINES)+'\n').encode();path=ROOT/'maxmargin_q53.hepta'
if path.exists() and path.read_bytes()!=raw:raise SystemExit('refusing to replace different generated source')
path.write_bytes(raw)
print(str(path),len(raw))
