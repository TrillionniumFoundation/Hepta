"""HIA author for a closed twelve-profile typed fixed-pair ABI wrapper table."""
import struct,hashlib
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';MAX=(1<<64)-1
PROFILES=[(a,w,n) for a in (0,1) for w in (32,64) for n in (1,2,3)]
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def layout(t,w,n):
 require((t,w,n) in PROFILES,'explicit target/width/arity')
 # Packed 2S uses one raw word; split 2D uses one word/lane.
 if t==0:
  regs=[7,6,2,1,8,9];units=[]
  for i in range(n):
   j=i if w==32 else 2*i
   r=regs[j];units += [0x66,0x48|(r>>3),0x0f,0x7e,0xc0|(i<<3)|(r&7)]
   if w==64:
    r=regs[j+1];units += [0x66,0x0f,0x73,0xd8|i,8,0x66,0x48|(r>>3),0x0f,0x7e,0xc0|(i<<3)|(r&7)]
  frame=8 if w==32 else 56;units += [0x48,0x83,0xec,frame]
  if w==64:
   for j,r in enumerate(regs[:2*n]):units += [0x48|((r>>3)<<2),0x89,0x44|((r&7)<<3),0x24,8*j]
  units += [0xe8,0,0,0,0]
  if w==64:
   units += [0x48,0x89,0x44,0x24,48]
   for j,r in enumerate(regs[:2*n]):units += [0x48|((r>>3)<<2),0x8b,0x44|((r&7)<<3),0x24,8*j]
   units += [0xe8,0,0,0,0,0x48,0x8b,0x54,0x24,48,0x66,0x48,0x0f,0x6e,0xc2,0x66,0x48,0x0f,0x6e,0xc8,0x66,0x0f,0x6c,0xc1]
  else:units += [0x66,0x48,0x0f,0x6e,0xc0]
  return units+[0x48,0x83,0xc4,frame,0xc3]
 if w==32:return [0xa9bf7bfd,0x910003fd]+[0x9e660000+33*i for i in range(n)]+[0x94000000,0x9e670000,0xa8c17bfd,0xd65f03c0]
 units=[0xd10143ff,0xa9007bfd,0x910003fd]
 for i in range(n):units += [0x9e660000+(i<<5)+2*i,0x4e183c00+(i<<5)+2*i+1]
 for j in range(n*2):units += [0xf90003e0+((2+j)<<10)+j]
 units += [0x94000000,0xf90023e0]
 for j in range(n*2):units += [0xf94003e0+((2+j)<<10)+j]
 return units+[0x94000000,0xf94023e9,0x9e670120,0x4e181c00,0xa9407bfd,0x910143ff,0xd65f03c0]
def source():
 lines=['hia-asm.v1 hepta.hia.program.v8 typed_pair_abi_packet','exports(packet_units,packet_unit)']
 # Exact closed selection, no invocation authority or arbitrary code input.
 lines+=['fn profile(t:u64,w:u64,n:u64) -> (u64) effects() entry(start)','block start(t:u64,w:u64,n:u64)','  max:u64 = const() {"value":18446744073709551615}','  one:u64 = const() {"value":1}','  two:u64 = const() {"value":2}','  three:u64 = const() {"value":3}','  six:u64 = const() {"value":6}','  w32:u64 = const() {"value":32}','  w64:u64 = const() {"value":64}','  zero:u64 = const() {"value":0}','  okt:bool = compare.le(t,one)','  low:bool = compare.ge(n,one)','  high:bool = compare.le(n,three)','  validn:bool = bool.and(low,high)','  is32:bool = compare.eq(w,w32)','  is64:bool = compare.eq(w,w64)','  validw:bool = bool.or(is32,is64)','  v0:bool = bool.and(okt,validn)','  valid:bool = bool.and(v0,validw)','  off:u64 = select(is64,three,zero)','  arch:u64 = int.mul.wrap(t,six)','  base:u64 = int.add.wrap(arch,off)','  n0:u64 = int.sub.wrap(n,one)','  idx:u64 = int.add.wrap(base,n0)','  r:u64 = select(valid,idx,max)','  ret(r)','end']
 lines+=['fn packet_units(t:u64,w:u64,n:u64) -> (u64) effects() entry(start)','block start(t:u64,w:u64,n:u64)','  p:u64 = call(t,w,n) {"function":"profile"}','  zero:u64 = const() {"value":0}'];last='zero'
 for i,prof in enumerate(PROFILES):
  lines += [f'  k{i}:u64 = const() {{"value":{i}}}',f'  n{i}:u64 = const() {{"value":{len(layout(*prof))}}}',f'  m{i}:bool = compare.eq(p,k{i})',f'  r{i}:u64 = select(m{i},n{i},{last})'];last=f'r{i}'
 lines+=['  ret('+last+')','end','fn packet_unit(t:u64,w:u64,n:u64,i:u64) -> (u64) effects() entry(start)','block start(t:u64,w:u64,n:u64,i:u64)','  p:u64 = call(t,w,n) {"function":"profile"}','  jump c0(p,i)']
 for k,prof in enumerate(PROFILES):
  last=f'c{k+1}' if k+1<len(PROFILES) else 'bad';lines += [f'block c{k}(p{k}:u64,i{k}:u64)',f'  id{k}:u64 = const() {{"value":{k}}}',f'  match{k}:bool = compare.eq(p{k},id{k})',f'  branch match{k} hit{k}(i{k}) {last}(p{k},i{k})',f'block hit{k}(hi{k}:u64)',f'  hitv{k}:u64 = call(hi{k}) {{"function":"table{k}"}}',f'  ret(hitv{k})']
 lines+=['block bad(bp:u64,bi:u64)','  sentinel:u64 = const() {"value":18446744073709551615}','  ret(sentinel)','end']
 for k,prof in enumerate(PROFILES):
  lines += [f'fn table{k}(i:u64) -> (u64) effects() entry(start)','block start(i:u64)','  none:u64 = const() {"value":18446744073709551615}'];last='none'
  for j,v in enumerate(layout(*prof)):
   lines += [f'  ix{j}:u64 = const() {{"value":{j}}}',f'  v{j}:u64 = const() {{"value":{v}}}',f'  eq{j}:bool = compare.eq(i,ix{j})',f'  r{j}:u64 = select(eq{j},v{j},{last})'];last=f'r{j}'
  lines += ['  ret('+last+')','end']
 return ('\n'.join(lines)+'\n').encode()
def bytes_for(t,units):return bytes(units) if t==0 else struct.pack('<'+'I'*len(units),*units)
