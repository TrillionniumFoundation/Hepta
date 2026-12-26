"""Emit a checked two-phase native F32 parameter patch primitive."""
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LINES=['hia-asm.v1 hepta.hia.program.v8 checked_f32_patch_v1']
counter=0
def emit(s):LINES.append(s)
def name():
    global counter
    counter+=1;return 'v'+str(counter)
def op(t,s):
    v=name();emit('  '+v+':'+t+' = '+s);return v
def const(t,n):return op(t,'const() {"value":'+str(n)+'}')
def calc(t,operation,*vs):return op(t,operation+'('+','.join(vs)+')')
def cast(t,v):return op(t,'int.cast('+v+') {"mode":"wrap"}')
def call(t,label,*vs):return op(t,'call('+','.join(vs)+') {"function":"'+label+'"}')
def block(label,types):
    vs=[name() for _ in types];emit('block '+label+'('+','.join(v+':'+t for v,t in zip(vs,types))+')');return vs
def fn(label,types,result,effects):
    vs=[name() for _ in types];args=','.join(v+':'+t for v,t in zip(vs,types))
    emit('fn '+label+'('+args+') -> ('+result+') effects('+effects+') entry(entry)');emit('block entry('+args+')');return vs
def branch(c,y,ya,n,na):emit('  branch '+c+' '+y+'('+','.join(ya)+') '+n+'('+','.join(na)+')')
def jump(label,args):emit('  jump '+label+'('+','.join(args)+')')
def ret(v):emit('  ret('+v+')')
def and_all(checks):
    v=checks[0]
    for c in checks[1:]:v=calc('bool','bool.and',v,c)
    return v
def finite(word):return calc('bool','compare.ne',calc('u32','bit.and',word,const('u32',0x7f800000)),const('u32',0x7f800000))

for label,kind in [('load32ro','readbuf'),('load32rw','mutbuf')]:
    buf,offset=fn(label,[kind,'usize'],'u32','read,trap');word=const('u32',0)
    for i in range(4):
        at=calc('usize','int.add.checked',offset,const('usize',i))
        byte=calc('u8','buffer.load',buf,at)
        shifted=calc('u32','int.shl.checked',cast('u32',byte),const('u32',8*i))
        word=calc('u32','bit.or',word,shifted)
    ret(word);emit('end')
buf,offset,word=fn('store32',['mutbuf','usize','u32'],'u32','write,trap')
for i in range(4):
    at=calc('usize','int.add.checked',offset,const('usize',i))
    byte=cast('u8',calc('u32','int.shr.checked',word,const('u32',8*i)))
    emit('  _ = buffer.store('+','.join([buf,at,byte])+')')
ret(const('u32',0));emit('end')

patch,payload=fn('patch_f32',['readbuf','mutbuf'],'u32','read,write,trap')
ilen=calc('usize','buffer.len',patch)
branch(calc('bool','compare.ge',ilen,const('usize',12)),'header',[patch,payload,ilen],'error10',[])
patch,payload,ilen=block('header',['readbuf','mutbuf','usize'])
magic=call('u32','load32ro',patch,const('usize',0))
count32=call('u32','load32ro',patch,const('usize',4));words32=call('u32','load32ro',patch,const('usize',8))
good=and_all([calc('bool','compare.eq',magic,const('u32',int.from_bytes(b'P321','little'))),
              calc('bool','compare.ge',words32,const('u32',1)),calc('bool','compare.le',words32,const('u32',4096)),
              calc('bool','compare.le',count32,words32)])
branch(good,'extent',[patch,payload,ilen,cast('usize',count32),cast('usize',words32)],'error10',[])
patch,payload,ilen,count,words=block('extent',['readbuf','mutbuf']+['usize']*3)
expected=calc('usize','int.add.checked',const('usize',12),calc('usize','int.mul.checked',count,const('usize',12)))
olen=calc('usize','buffer.len',payload)
good=and_all([calc('bool','compare.eq',ilen,expected),calc('bool','compare.eq',olen,calc('usize','int.mul.checked',words,const('usize',4)))])
branch(good,'finite_loop',[patch,payload,count,words,const('usize',0)],'error10',[])

patch,payload,count,words,index=block('finite_loop',['readbuf','mutbuf']+['usize']*3)
branch(calc('bool','compare.lt',index,words),'finite_word',[patch,payload,count,words,index],
       'record_loop',[patch,payload,count,words,const('usize',0),const('usize',0)])
patch,payload,count,words,index=block('finite_word',['readbuf','mutbuf']+['usize']*3)
word=call('u32','load32rw',payload,calc('usize','int.mul.checked',index,const('usize',4)))
branch(finite(word),'finite_loop',[patch,payload,count,words,calc('usize','int.add.checked',index,const('usize',1))],'error11',[])

patch,payload,count,words,record,previous=block('record_loop',['readbuf','mutbuf']+['usize']*4)
branch(calc('bool','compare.lt',record,count),'record',[patch,payload,count,words,record,previous],
       'apply_loop',[patch,payload,count,const('usize',0)])
patch,payload,count,words,record,previous=block('record',['readbuf','mutbuf']+['usize']*4)
at=calc('usize','int.add.checked',const('usize',12),calc('usize','int.mul.checked',record,const('usize',12)))
index=cast('usize',call('u32','load32ro',patch,at))
first=calc('bool','compare.eq',record,const('usize',0))
ordered=calc('bool','bool.or',first,calc('bool','compare.gt',index,previous))
good=and_all([ordered,calc('bool','compare.lt',index,words)])
branch(good,'values',[patch,payload,count,words,record,index,at],'error12',[])
patch,payload,count,words,record,index,at=block('values',['readbuf','mutbuf']+['usize']*5)
old=call('u32','load32ro',patch,calc('usize','int.add.checked',at,const('usize',4)))
new=call('u32','load32ro',patch,calc('usize','int.add.checked',at,const('usize',8)))
actual=call('u32','load32rw',payload,calc('usize','int.mul.checked',index,const('usize',4)))
branch(calc('bool','compare.eq',old,actual),'new_value',[patch,payload,count,words,record,index,new],'error13',[])
patch,payload,count,words,record,index,new=block('new_value',['readbuf','mutbuf']+['usize']*4+['u32'])
branch(finite(new),'record_loop',[patch,payload,count,words,calc('usize','int.add.checked',record,const('usize',1)),index],'error11',[])

patch,payload,count,record=block('apply_loop',['readbuf','mutbuf','usize','usize'])
branch(calc('bool','compare.lt',record,count),'apply_record',[patch,payload,count,record],'success',[])
patch,payload,count,record=block('apply_record',['readbuf','mutbuf','usize','usize'])
at=calc('usize','int.add.checked',const('usize',12),calc('usize','int.mul.checked',record,const('usize',12)))
index=cast('usize',call('u32','load32ro',patch,at))
new=call('u32','load32ro',patch,calc('usize','int.add.checked',at,const('usize',8)))
call('u32','store32',payload,calc('usize','int.mul.checked',index,const('usize',4)),new)
jump('apply_loop',[patch,payload,count,calc('usize','int.add.checked',record,const('usize',1))])
block('success',[]);ret(const('u32',0))
for e in (10,11,12,13):block('error'+str(e),[]);ret(const('u32',e))
emit('end')
raw=('\n'.join(LINES)+'\n').encode();out=ROOT/'patch_f32.hepta'
if out.exists() and out.read_bytes()!=raw:raise SystemExit('refusing to overwrite different generated source')
out.write_bytes(raw);print(str(out),len(raw))
