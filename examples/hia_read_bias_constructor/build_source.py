"""Emit a bounded HIA Q48 interval intersection and READ-only F64 constructor.

This emitter describes ordinary straight-line/loop assembly. It neither learns
parameters nor performs the scientific interval normalization.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LINES = ['hia-asm.v1 hepta.hia.program.v8 read_bias_q48_v1']
counter = 0


def name():
    global counter
    counter += 1
    return 'v' + str(counter)


def emit(line):
    LINES.append(line)


def op(kind, code):
    value = name()
    emit('  ' + value + ':' + kind + ' = ' + code)
    return value


def const(kind, value):
    return op(kind, 'const() {"value":' + str(value) + '}')


def block(label, kinds):
    values = [name() for _ in kinds]
    emit('block ' + label + '(' + ','.join(v+':'+k for v,k in zip(values,kinds)) + ')')
    return values


def fn(label, kinds, result, effects):
    values = [name() for _ in kinds]
    emit('fn '+label+'('+','.join(v+':'+k for v,k in zip(values,kinds))+') -> ('+result+') effects('+effects+') entry(entry)')
    emit('block entry('+','.join(v+':'+k for v,k in zip(values,kinds))+')')
    return values


def call(label, values):
    return label+'('+','.join(values)+')'


def jump(label, values):
    emit('  jump ' + call(label,values))


def branch(condition, yes, yes_args, no, no_args):
    emit('  branch '+condition+' '+call(yes,yes_args)+' '+call(no,no_args))


buf, offset = fn('load64le',['readbuf','usize'],'u64','read,trap')
word = const('u64',0)
for i in range(8):
    at = op('usize', 'int.add.checked('+offset+','+const('usize',i)+')')
    byte = op('u8', 'buffer.load('+buf+','+at+')')
    wide = op('u64', 'int.cast('+byte+') {"mode":"wrap"}')
    shifted = op('u64', 'int.shl.checked('+wide+','+const('u64',8*i)+')')
    word = op('u64', 'bit.or('+word+','+shifted+')')
emit('  ret('+word+')'); emit('end')

buf, offset, word = fn('store64le',['mutbuf','usize','u64'],'u32','write,trap')
for i in range(8):
    at = op('usize','int.add.checked('+offset+','+const('usize',i)+')')
    shifted = op('u64','int.shr.checked('+word+','+const('u64',8*i)+')')
    byte = op('u8','int.cast('+shifted+') {"mode":"wrap"}')
    emit('  _ = buffer.store('+buf+','+at+','+byte+')')
emit('  ret('+const('u32',0)+')'); emit('end')

buf, out = fn('program_read_bias',['readbuf','mutbuf'],'u32','read,write,trap')
ilen = op('usize','buffer.len('+buf+')')
olen = op('usize','buffer.len('+out+')')
good_i = op('bool','compare.ge('+ilen+','+const('usize',8)+')')
good_o = op('bool','compare.eq('+olen+','+const('usize',1296)+')')
good = op('bool','bool.and('+good_i+','+good_o+')')
branch(good,'header',[buf,out,ilen],'error10',[])

buf,out,ilen = block('header',['readbuf','mutbuf','usize'])
header = op('u64','call('+buf+','+const('usize',0)+') {"function":"load64le"}')
magic = op('u64','bit.and('+header+','+const('u64',0xffffffff)+')')
is_magic = op('bool','compare.eq('+magic+','+const('u64',int.from_bytes(b'B481','little'))+')')
count64 = op('u64','int.shr.checked('+header+','+const('u64',32)+')')
is_count = op('bool','compare.le('+count64+','+const('u64',256)+')')
good = op('bool','bool.and('+is_magic+','+is_count+')')
branch(good,'extent',[buf,out,ilen,count64],'error10',[])

buf,out,ilen,count64 = block('extent',['readbuf','mutbuf','usize','u64'])
count = op('usize','int.cast('+count64+') {"mode":"wrap"}')
length = op('usize','int.mul.checked('+count+','+const('usize',16)+')')
length = op('usize','int.add.checked('+length+','+const('usize',8)+')')
good = op('bool','compare.eq('+ilen+','+length+')')
initial = [buf,out,count,const('usize',0),const('i64',-(2**48)),const('i64',2**48)]
branch(good,'loop',initial,'error10',[])

buf,out,count,index,lo,hi = block('loop',['readbuf','mutbuf','usize','usize','i64','i64'])
more = op('bool','compare.lt('+index+','+count+')')
branch(more,'row',[buf,out,count,index,lo,hi],'choose',[out,lo,hi])

buf,out,count,index,lo,hi = block('row',['readbuf','mutbuf','usize','usize','i64','i64'])
at = op('usize','int.mul.checked('+index+','+const('usize',16)+')')
at = op('usize','int.add.checked('+at+','+const('usize',8)+')')
rawlo = op('u64','call('+buf+','+at+') {"function":"load64le"}')
at_hi = op('usize','int.add.checked('+at+','+const('usize',8)+')')
rawhi = op('u64','call('+buf+','+at_hi+') {"function":"load64le"}')
newlo = op('i64','int.cast('+rawlo+') {"mode":"wrap"}')
newhi = op('i64','int.cast('+rawhi+') {"mode":"wrap"}')
lower = const('i64',-(2**48)); upper = const('i64',2**48)
checks = [op('bool',f'compare.{operator}({value},{bound})') for operator,value,bound in
          [('ge',newlo,lower),('le',newlo,upper),('ge',newhi,lower),('le',newhi,upper)]]
good = checks[0]
for check in checks[1:]: good=op('bool','bool.and('+good+','+check+')')
branch(good,'intersect',[buf,out,count,index,lo,hi,newlo,newhi],'error11',[])

buf,out,count,index,lo,hi,newlo,newhi = block('intersect',['readbuf','mutbuf','usize','usize','i64','i64','i64','i64'])
grow = op('bool','compare.gt('+newlo+','+lo+')')
lo = op('i64','select('+grow+','+newlo+','+lo+')')
shrink = op('bool','compare.lt('+newhi+','+hi+')')
hi = op('i64','select('+shrink+','+newhi+','+hi+')')
good = op('bool','compare.le('+lo+','+hi+')')
next_index = op('usize','int.add.checked('+index+','+const('usize',1)+')')
branch(good,'loop',[buf,out,count,next_index,lo,hi],'error12',[])

out,lo,hi = block('choose',['mutbuf','i64','i64'])
zero = const('i64',0)
positive = op('bool','compare.gt('+lo+','+zero+')')
negative = op('bool','compare.lt('+hi+','+zero+')')
negative_k = op('i64','select('+negative+','+hi+','+zero+')')
k = op('i64','select('+positive+','+lo+','+negative_k+')')
nonzero = op('bool','compare.ne('+k+','+zero+')')
branch(nonzero,'convert',[out,lo,hi,k],'write',[out,lo,hi,k,const('u64',0)])

out,lo,hi,k = block('convert',['mutbuf','i64','i64','i64'])
is_negative = op('bool','compare.lt('+k+','+const('i64',0)+')')
negated = op('i64','int.sub.checked('+const('i64',0)+','+k+')')
magnitude_i = op('i64','select('+is_negative+','+negated+','+k+')')
magnitude = op('u64','int.cast('+magnitude_i+') {"mode":"wrap"}')
sign = op('u64','select('+is_negative+','+const('u64',2**63)+','+const('u64',0)+')')
jump('exponent',[out,lo,hi,k,magnitude,magnitude,const('u64',0),sign])

out,lo,hi,k,magnitude,scan,p,sign = block('exponent',['mutbuf','i64','i64','i64','u64','u64','u64','u64'])
more = op('bool','compare.gt('+scan+','+const('u64',1)+')')
branch(more,'shift',[out,lo,hi,k,magnitude,scan,p,sign],'assemble',[out,lo,hi,k,magnitude,p,sign])

out,lo,hi,k,magnitude,scan,p,sign = block('shift',['mutbuf','i64','i64','i64','u64','u64','u64','u64'])
scan = op('u64','int.shr.checked('+scan+','+const('u64',1)+')')
p = op('u64','int.add.checked('+p+','+const('u64',1)+')')
jump('exponent',[out,lo,hi,k,magnitude,scan,p,sign])

out,lo,hi,k,magnitude,p,sign = block('assemble',['mutbuf','i64','i64','i64','u64','u64','u64'])
leading = op('u64','int.shl.checked('+const('u64',1)+','+p+')')
fraction = op('u64','int.sub.checked('+magnitude+','+leading+')')
shift = op('u64','int.sub.checked('+const('u64',52)+','+p+')')
fraction = op('u64','int.shl.checked('+fraction+','+shift+')')
exponent = op('u64','int.add.checked('+p+','+const('u64',975)+')')
exponent = op('u64','int.shl.checked('+exponent+','+const('u64',52)+')')
bits = op('u64','bit.or('+sign+','+exponent+')')
bits = op('u64','bit.or('+bits+','+fraction+')')
jump('write',[out,lo,hi,k,bits])

out,lo,hi,k,bits = block('write',['mutbuf','i64','i64','i64','u64'])
emit('  _ = buffer.fill_range('+out+','+const('usize',0)+','+const('usize',1296)+','+const('u8',0)+')')
for index,value in enumerate([k,lo,hi]):
    word=op('u64','int.cast('+value+') {"mode":"wrap"}')
    op('u32','call('+out+','+const('usize',8*index)+','+word+') {"function":"store64le"}')
op('u32','call('+out+','+const('usize',24+101*8)+','+bits+') {"function":"store64le"}')
emit('  ret('+const('u32',0)+')')
for error in (10,11,12):
    block('error'+str(error),[])
    emit('  ret('+const('u32',error)+')')
emit('end')

raw = ('\n'.join(LINES)+'\n').encode()
path = ROOT/'read_bias_q48.hepta'
if path.exists() and path.read_bytes() != raw:
    raise SystemExit('refusing to overwrite a different assembled source')
path.write_bytes(raw)
print(str(path),len(raw))
