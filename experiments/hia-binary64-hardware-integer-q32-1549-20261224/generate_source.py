"""Deterministic HIA packet source. Fixed, explicitly selected unary integer conversions."""
import struct
NAMES=('u64','i64','u64_q32','i64_q32')
# Byte values directly authored; no external assembler/codegen generates packets.
XHEAD='4883ec10 0fae1c24 c7442404801f0000 0fae542404'
XUNSIGNED='89f8 48c1ef20 f2480f2ac7 48ba000000000000f041 66480f6eca f20f59c1 f2480f2ac8 f20f58c1'
XSIGNED='f2480f2ac7'
XSCALE='48ba000000000000f03d 66480f6eca f20f59c1'
XTAIL='66480f7ec0 0fae1424 4883c410 c3'
AHEAD=(0xd53b4409,0xd53b442a,0xd51b441f,0xd5033fdf)
AT=(0x9e660000,0xd51b442a,0xd51b4409,0xd5033fdf,0xd65f03c0)
ACONV=(0x9e630000,0x9e620000,0x9e438000,0x9e428000)
def packets():
 return [[bytes.fromhex(XHEAD+' '+(XSIGNED if i&1 else XUNSIGNED)+' '+(XSCALE if i&2 else '')+' '+XTAIL) for i in range(4)],[struct.pack('<10I',*AHEAD,ACONV[i],*AT) for i in range(4)]]
def generate():
 allp=packets();lines=['hia-asm.v1 hepta.hia.program.v8 binary64_hw_integer_packets','exports(packet_units,packet_unit)']
 def add(*ss):lines.extend(ss)
 def c(n,v): add(f'  {n}:u64 = const() {{"value":{v}}}')
 for t,rows in enumerate(allp):
  for op,raw in enumerate(rows):
   add(f'fn p{t}_{op}(idx:u64) -> (u64) effects(trap) entry(start)','block start(idx:u64)')
   c('zero',0);c('mask',255 if not t else 0xffffffff);c('three',3);c('seven',7)
   if t:
    units=list(struct.unpack('<10I',raw));add('  shift:u64 = bit.and(zero,zero)')
   else:
    units=[int.from_bytes(raw[i:i+8],'little') for i in range(0,len(raw),8)]
    add('  chunk:u64 = int.shr.checked(idx,three)','  off:u64 = bit.and(idx,seven)','  shift:u64 = int.shl.checked(off,three)')
   prev='zero'
   for j,v in enumerate(units):
    c(f'i{j}',j);c(f'v{j}',v);add(f'  e{j}:bool = compare.eq({"idx" if t else "chunk"},i{j})',f'  q{j}:u64 = select(e{j},v{j},{prev})');prev=f'q{j}'
   add(f'  shifted:u64 = int.shr.checked({prev},shift)','  val:u64 = bit.and(shifted,mask)','  ret(val)','end')
 add('fn packet_units(target:u64,op:u64) -> (u64) effects() entry(start)','block start(target:u64,op:u64)')
 c('zero',0);c('one',1);prev='zero'
 for t,rows in enumerate(allp):
  for op,raw in enumerate(rows):
   s=f'{t}_{op}';c('op'+s,op);c('len'+s,len(raw)//(4 if t else 1));add(f'  t{s}:bool = compare.eq(target,{"one" if t else "zero"})',f'  o{s}:bool = compare.eq(op,op{s})',f'  b{s}:bool = bool.and(t{s},o{s})',f'  q{s}:u64 = select(b{s},len{s},{prev})');prev='q'+s
 add(f'  ret({prev})','end','fn packet_unit(target:u64,op:u64,idx:u64) -> (u64) effects(trap) entry(start)','block start(target:u64,op:u64,idx:u64)')
 c('zero',0);c('one',1);c('bad',2**64-1);add('  n:u64 = call(target,op) {"function":"packet_units"}','  inside:bool = compare.lt(idx,n)')
 prev='bad'
 for t,rows in enumerate(allp):
  for op,raw in enumerate(rows):
   s=f'{t}_{op}';c('op'+s,op);add(f'  t{s}:bool = compare.eq(target,{"one" if t else "zero"})',f'  o{s}:bool = compare.eq(op,op{s})',f'  b{s}:bool = bool.and(t{s},o{s})',f'  v{s}:u64 = call(idx) {{"function":"p{s}"}}',f'  q{s}:u64 = select(b{s},v{s},{prev})');prev='q'+s
 add(f'  result:u64 = select(inside,{prev},bad)','  ret(result)','end')
 return '\n'.join(lines)+'\n'
if __name__=='__main__':print(generate(),end='')
