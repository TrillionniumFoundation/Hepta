"""HIA author for a closed twelve-profile typed fixed-pair ABI wrapper table."""
import struct,hashlib
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';MAX=(1<<64)-1
from fixtures import SIGNATURES
PROFILES=[(a,k,0) for a in (0,1) for k in range(len(SIGNATURES))]
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,y):
 if not x:raise ValueError(y)
def layout(t,k,reserved):
 require((t,k,reserved) in PROFILES,'explicit target/signature/zero reserved');_,args,results=SIGNATURES[k];r=results[0];f=g=0;units=[]
 # Disjoint temporary input staging before raw ABI register assignment.
 if t==0:
  temps=[10,11];gps=[7,6]
  for v,d in zip(args,temps):
   if v in (32,64):
    units += [0x66,0x40|(8 if v==64 else 0)|(d>>3),0x0f,0x7e,0xc0|(f<<3)|(d&7)];f+=1
   else:
    s=gps[g];g+=1;units += [0x48|(d>>3),0x89,0xc0|(s<<3)|(d&7)]
  for s,d in zip(temps,gps): 
   if d not in gps[:len(args)]:break
   units += [0x48|((s>>3)<<2),0x89,0xc0|((s&7)<<3)|d]
  units += [0x48,0x83,0xec,24]
  for j,d in enumerate(gps[:len(args)]):units += [0x48,0x89,0x44|(d<<3),0x24,8*j]
  units += [0xe8,0,0,0,0,0x48,0x89,0x44,0x24,16]
  for j,d in enumerate(gps[:len(args)]):units += [0x48,0x8b,0x44|(d<<3),0x24,8*j]
  units += [0xe8,0,0,0,0]
  if r in (32,64):
   units += [0x48,0x8b,0x54,0x24,16,0x66]+([0x48] if r==64 else [])+[0x0f,0x6e,0xc2]
  else:units += [0x48,0x89,0xc2,0x48,0x8b,0x44,0x24,16]
  return units+[0x48,0x83,0xc4,24,0xc3]
 units=[0xd100c3ff,0xa9007bfd,0x910003fd]
 for i,v in enumerate(args):
  d=9+i
  if v in (32,64):units += [(0x1e260000 if v==32 else 0x9e660000)+(f<<5)+d];f+=1
  else:units += [0xaa0003e0+(g<<16)+d];g+=1
 for i in range(len(args)):units += [0xaa0003e0+((9+i)<<16)+i,0xf90003e0+((2+i)<<10)+i]
 units += [0x94000000,0xf90013e0]
 for i in range(len(args)):units += [0xf94003e0+((2+i)<<10)+i]
 return units+[0x94000000,0xaa0003e1,0xf94013e0,0xa9407bfd,0x9100c3ff,0xd65f03c0]
def source():
 lines=['hia-asm.v1 hepta.hia.program.v8 typed_aggregate_abi_packet','exports(packet_units,packet_unit)']
 # Exact closed selection, no invocation authority or arbitrary code input.
 lines+=['fn profile(t:u64,k:u64,n:u64) -> (u64) effects() entry(start)','block start(t:u64,k:u64,n:u64)','  max:u64 = const() {"value":18446744073709551615}','  one:u64 = const() {"value":1}','  zero:u64 = const() {"value":0}',f'  limit:u64 = const() {{"value":{len(SIGNATURES)}}}','  okt:bool = compare.le(t,one)','  okk:bool = compare.lt(k,limit)','  okn:bool = compare.eq(n,zero)','  both:bool = bool.and(okt,okk)','  valid:bool = bool.and(both,okn)','  arch:u64 = int.mul.wrap(t,limit)','  idx:u64 = int.add.wrap(arch,k)','  r:u64 = select(valid,idx,max)','  ret(r)','end']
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
