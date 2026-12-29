hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Single-function homogeneous pure v8 after admission by the driver.
# Input is ordered Core, with no register numbers or instruction bytes.
fn registers(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  eight:usize = const 8
  param:u64 = const 6573604485252346465
  ops:u64 = const 6573604485303575084
  term:u64 = const 2480764749816671325
  pos:usize = call find(s,zero,param)
  first:usize = int.add.wrap(pos,eight)
  available:usize = call params(s,w,first)
  body:usize = call find(s,first,ops)
  begin:usize = int.add.wrap(body,eight)
  end:usize = call find(s,begin,term)
  last:usize = call collect(s,w,begin,end,available)
  add:usize = const 32
  value:usize = int.add.wrap(end,add)
  final:usize = call lookup(s,w,last,value)
  code:usize = const 64
  wiped:u64 = call clear_header(o)
  init:usize = call place_arguments(w,available)
  jump emit(s,o,w,available,last,final,code)
block emit(es:readbuf,eo:mutbuf,ew:mutbuf,slot:usize,limit:usize,result:usize,used:usize)
  completed:bool = compare.eq(slot,limit)
  branch completed finish(es,eo,ew,result,used) lower(es,eo,ew,slot,limit,result,used)
block lower(ls:readbuf,lo:mutbuf,lw:mutbuf,lp:usize,lh:usize,lr:usize,lt:usize)
  emitted:usize = call binary(lo,lw,lp,lt)
  step:usize = const 48
  next:usize = int.add.wrap(lp,step)
  nil:usize = const 0
  ok:bool = compare.ne(emitted,nil)
  branch ok emit(ls,lo,lw,next,lh,lr,emitted) refuse()
block finish(fs:readbuf,fo:mutbuf,fw:mutbuf,fp:usize,ft:usize)
  register_offset:usize = const 40
  source:usize = call field(fw,fp,register_offset)
  extended:usize = call return_value(fs,fo,source,ft)
  final_size:u32 = call pack_object(fs,fo,extended)
  ret(final_size)
block refuse()
  fail:u32 = const 4294967295
  ret(fail)
end

fn clear_header(o:mutbuf) -> (u64) effects(read,write,trap) entry(init)
block init(*)
  zero:u64 = const 0
  header:u64 = const 64
  a:u64 = call clear(o,zero,header)
  ret(a)
end

fn pack_object(s:readbuf,o:mutbuf,n:usize) -> (u32) effects(read,write,trap) entry(init)
block init(*)
  zero:usize = const 0
  nine:usize = const 9
  prefix:u64 = const 6573604485370900336
  at:usize = call find(s,zero,prefix)
  name:usize = int.add.wrap(at,nine)
  quote:u8 = const 34
  endpos:usize = call seek(s,name,quote)
  length:usize = int.sub.wrap(endpos,name)
  text_end:u64 = int.cast(n) {"mode":"wrap"}
  size:u64 = int.cast(length) {"mode":"wrap"}
  start_at:u64 = int.cast(name) {"mode":"wrap"}
  final:u64 = call object(s,o,text_end,size,start_at)
  bytes:u32 = int.cast(final) {"mode":"wrap"}
  ret(bytes)
end

# Each row is six little-endian words. Offsets 0, 8, 16, 24, 32,
# and 40 hold name, operation, lhs, rhs, last use, and physical register.
fn field(w:mutbuf,row:usize,offset:usize) -> (usize) effects(read,trap) entry(init)
block init(*)
  addr:usize = int.add.wrap(row,offset)
  raw:u64 = buffer.load.u64.le(w,addr)
  val:usize = int.cast(raw) {"mode":"wrap"}
  ret(val)
end

fn save(w:mutbuf,row:usize,offset:usize,val:usize) -> (usize) effects(write,trap) entry(init)
block init(*)
  addr:usize = int.add.wrap(row,offset)
  raw:u64 = int.cast(val) {"mode":"wrap"}
  _ = buffer.store.u64.le(w,addr,raw)
  ret(row)
end

fn params(s:readbuf,w:mutbuf,p:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  first:usize = const 128
  zero:usize = const 0
  value:u8 = const 0
  _ = buffer.fill_range(w,zero,first,value)
  jump scan(s,w,p,first)
block scan(r:readbuf,m:mutbuf,i:usize,slot:usize)
  nine:usize = const 9
  at:usize = int.add.wrap(i,nine)
  key:usize = const 0
  use:usize = const 32
  a:usize = call save(m,slot,key,at)
  b:usize = call save(m,slot,use,key)
  brace:u8 = const 125
  end:usize = call seek(r,at,brace)
  one:usize = const 1
  suffix:usize = int.add.wrap(end,one)
  next:usize = int.add.wrap(suffix,one)
  token:u8 = buffer.load(r,suffix)
  bracket:u8 = const 93
  last:bool = compare.eq(token,bracket)
  stride:usize = const 48
  step:usize = int.add.wrap(slot,stride)
  branch last done(step) scan(r,m,next,step)
block done(total:usize)
  ret(total)
end

fn lookup(s:readbuf,w:mutbuf,limit:usize,key:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  jump loop(s,w,limit,key,limit)
block loop(r:readbuf,m:mutbuf,n:usize,name:usize,i:usize)
  stride:usize = const 48
  zero:usize = const 0
  prev:usize = int.sub.wrap(i,stride)
  def:usize = call field(m,prev,zero)
  match:bool = call equal(r,def,name)
  branch match found(m,prev,n) loop(r,m,n,name,prev)
block found(buf:mutbuf,pos:usize,upto:usize)
  last:usize = const 32
  result:usize = call save(buf,pos,last,upto)
  ret(result)
end

fn collect(s:readbuf,w:mutbuf,lo:usize,hi:usize,slot:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  jump scan(s,w,lo,hi,slot)
block scan(r:readbuf,m:mutbuf,p:usize,end:usize,i:usize)
  quote:u8 = const 34
  brace:u8 = const 125
  a:usize = const 7
  b:usize = const 11
  c:usize = const 3
  d:usize = const 19
  e:usize = const 14
  code:usize = int.add.wrap(p,a)
  endop:usize = call seek(r,code,quote)
  x:usize = int.add.wrap(endop,b)
  endx:usize = call seek(r,x,quote)
  y:usize = int.add.wrap(endx,c)
  endy:usize = call seek(r,y,quote)
  z:usize = int.add.wrap(endy,d)
  tag:usize = call seek(r,z,brace)
  finish:usize = int.add.wrap(tag,e)
  left:usize = call lookup(r,m,i,x)
  right:usize = call lookup(r,m,i,y)
  zero:usize = const 0
  op:usize = const 8
  lhs:usize = const 16
  rhs:usize = const 24
  use:usize = const 32
  name:usize = call save(m,i,zero,z)
  operation:u64 = buffer.load.u64.le(r,code)
  position:usize = int.add.wrap(i,op)
  _ = buffer.store.u64.le(m,position,operation)
  l:usize = call save(m,i,lhs,left)
  t:usize = call save(m,i,rhs,right)
  u:usize = call save(m,i,use,zero)
  one:usize = const 1
  next:usize = int.add.wrap(finish,one)
  step:usize = const 48
  forward:usize = int.add.wrap(i,step)
  final:bool = compare.eq(finish,end)
  branch final done(forward) scan(r,m,next,end,forward)
block done(total:usize)
  ret(total)
end

# SysV argument registers and the caller-saved integer register pool.
fn place_arguments(w:mutbuf,limit:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  pool:usize = const 96
  extra:usize = const 104
  args:usize = const 112
  allocation:u64 = const 723118041428263168
  high:u8 = const 11
  inputs:u64 = const 9929981298183
  _ = buffer.store.u64.le(w,pool,allocation)
  _ = buffer.store(w,extra,high)
  _ = buffer.store.u64.le(w,args,inputs)
  start:usize = const 128
  jump loop(w,limit,start,args)
block loop(m:mutbuf,n:usize,i:usize,j:usize)
  raw:u8 = buffer.load(m,j)
  reg:usize = int.cast(raw) {"mode":"wrap"}
  placed:usize = call bind(m,i,reg)
  stride:usize = const 48
  one:usize = const 1
  next:usize = int.add.wrap(i,stride)
  pos:usize = int.add.wrap(j,one)
  ready:bool = compare.eq(next,n)
  branch ready done(n) loop(m,n,next,pos)
block done(count:usize)
  ret(count)
end

fn bind(w:mutbuf,i:usize,reg:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  eight:usize = const 8
  zero:usize = const 0
  last:usize = const 32
  dst:usize = const 40
  until:usize = call field(w,i,last)
  location:usize = int.mul.wrap(reg,eight)
  stored:usize = call save(w,location,zero,until)
  final:usize = call save(w,i,dst,reg)
  ret(final)
end

fn allocate(w:mutbuf,now:usize,first:usize) -> (usize) effects(read,trap) entry(start)
block start(*)
  last:usize = const 32
  lifetime:usize = call field(w,first,last)
  reusable:bool = compare.eq(lifetime,now)
  pool:usize = const 96
  branch reusable inplace(w,first) find_reg(w,now,pool)
block inplace(a:mutbuf,index:usize)
  dst:usize = const 40
  value:usize = call field(a,index,dst)
  jump chosen(value)
block find_reg(m:mutbuf,n:usize,p:usize)
  b:u8 = buffer.load(m,p)
  r:usize = int.cast(b) {"mode":"wrap"}
  step:usize = const 8
  table:usize = const 0
  pos:usize = int.mul.wrap(r,step)
  end:usize = call field(m,table,pos)
  free:bool = compare.lt(end,n)
  branch free chosen(r) more(m,n,p)
block more(c:mutbuf,t:usize,q:usize)
  inc:usize = const 1
  limit:usize = const 104
  valid:bool = compare.lt(q,limit)
  next:usize = int.add.wrap(q,inc)
  branch valid find_reg(c,t,next) failed()
block failed()
  spill:usize = const 16
  ret(spill)
block chosen(reg:usize)
  ret(reg)
end

# The destination reuses the left input on its last read. Otherwise
# choose a register that is dead on entry to this operation.
fn binary(o:mutbuf,w:mutbuf,slot:usize,t:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  first:usize = const 16
  second:usize = const 24
  loc:usize = const 40
  op:usize = const 8
  code:usize = call field(w,slot,op)
  x:usize = call field(w,slot,first)
  y:usize = call field(w,slot,second)
  lhs:usize = call field(w,x,loc)
  rhs:usize = call field(w,y,loc)
  dest:usize = call allocate(w,slot,x)
  limit:usize = const 12
  fits:bool = compare.lt(dest,limit)
  branch fits emit(o,w,slot,t,lhs,rhs,code,dest) refuse()
block emit(d:mutbuf,m:mutbuf,i:usize,j:usize,l:usize,r:usize,k:usize,a:usize)
  stored:usize = call bind(m,i,a)
  pos:usize = call move(d,j,l,a)
  out:usize = call arithmetic(d,pos,k,a,r)
  ret(out)
block refuse()
  nil:usize = const 0
  ret(nil)
end

fn move(o:mutbuf,p:usize,src:usize,dst:usize) -> (usize) effects(write,trap) entry(init)
block init(*)
  same:bool = compare.eq(src,dst)
  branch same done(p) put(o,p,src,dst)
block put(m:mutbuf,i:usize,x:usize,y:usize)
  op:u8 = const 137
  short_form:u8 = const 0
  next:usize = call instruction(m,i,op,x,y,short_form)
  jump done(next)
block done(total:usize)
  ret(total)
end

fn arithmetic(o:mutbuf,p:usize,op:usize,dst:usize,src:usize) -> (usize) effects(write,trap) entry(init)
block init(*)
  add:usize = const 3342907191969738345
  sub:usize = const 3342363011023400553
  mul:usize = const 3345177735020703337
  band:usize = const 2478227058630879586
  bor:usize = const 3180230108723308898
  bxor:usize = const 2482168906600704354
  a:bool = compare.eq(op,add)
  b:bool = compare.eq(op,sub)
  c:bool = compare.eq(op,mul)
  d:bool = compare.eq(op,band)
  e:bool = compare.eq(op,bor)
  f:bool = compare.eq(op,bxor)
  addop:u8 = const 1
  subop:u8 = const 41
  mulop:u8 = const 175
  andop:u8 = const 33
  orop:u8 = const 9
  xorop:u8 = const 49
  none:u8 = const 0
  p1:u8 = select(a,addop,none)
  p2:u8 = select(b,subop,p1)
  p3:u8 = select(c,mulop,p2)
  p4:u8 = select(d,andop,p3)
  p5:u8 = select(e,orop,p4)
  p6:u8 = select(f,xorop,p5)
  valid:bool = compare.ne(p6,none)
  x:usize = select(c,dst,src)
  y:usize = select(c,src,dst)
  tag:u8 = select(c,addop,none)
  branch valid emit(o,p,p6,x,y,tag) refuse()
block emit(m:mutbuf,i:usize,k:u8,g:usize,h:usize,t:u8)
  next:usize = call instruction(m,i,k,g,h,t)
  ret(next)
block refuse()
  nil:usize = const 0
  ret(nil)
end

# Register-direct instructions only. REX.W, optional 0F, opcode, ModR/M.
fn instruction(o:mutbuf,p:usize,op:u8,r:usize,m:usize,two:u8) -> (usize) effects(write,trap) entry(init)
block init(*)
  a:u8 = int.cast(r) {"mode":"wrap"}
  b:u8 = int.cast(m) {"mode":"wrap"}
  eight:u8 = const 8
  seven:u8 = const 7
  low_r:u8 = bit.and(a,seven)
  low_m:u8 = bit.and(b,seven)
  shifted:u8 = int.mul.wrap(low_r,eight)
  direct:u8 = const 192
  combined:u8 = bit.or(shifted,low_m)
  modrm:u8 = bit.or(direct,combined)
  high_r:bool = compare.ge(a,eight)
  high_m:bool = compare.ge(b,eight)
  clear:u8 = const 0
  set_r:u8 = const 4
  set_m:u8 = const 1
  rbit:u8 = select(high_r,set_r,clear)
  mbit:u8 = select(high_m,set_m,clear)
  flags:u8 = bit.or(rbit,mbit)
  word:u8 = const 72
  rex:u8 = bit.or(word,flags)
  _ = buffer.store(o,p,rex)
  one:usize = const 1
  next:usize = int.add.wrap(p,one)
  long:bool = compare.ne(two,clear)
  branch long escape(o,next,op,modrm) end_insn(o,next,op,modrm)
block escape(x:mutbuf,i:usize,y:u8,z:u8)
  tag:u8 = const 15
  _ = buffer.store(x,i,tag)
  step:usize = const 1
  after:usize = int.add.wrap(i,step)
  jump end_insn(x,after,y,z)
block end_insn(d:mutbuf,j:usize,k:u8,data:u8)
  width:usize = const 1
  final:usize = int.add.wrap(j,width)
  size:usize = int.add.wrap(final,width)
  _ = buffer.store(d,j,k)
  _ = buffer.store(d,final,data)
  ret(size)
end

# Arithmetic commutes with low-bit projection in this restricted fragment.
# Zero-extend only at the public return.
fn return_value(s:readbuf,o:mutbuf,src:usize,t:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  zero:usize = const 0
  tail:usize = call move(o,t,src,zero)
  typeword:u64 = const 2466321565012816930
  at:usize = call find(s,zero,typeword)
  nine:usize = const 9
  pos:usize = int.add.wrap(at,nine)
  tag:u8 = buffer.load(s,pos)
  byte:u8 = const 56
  u32tag:u8 = const 51
  small:bool = compare.eq(tag,byte)
  middle:bool = compare.eq(tag,u32tag)
  branch small extend(o,tail) test(o,tail,middle)
block test(d:mutbuf,i:usize,flag:bool)
  branch flag half(d,i) finish(d,i)
block extend(x:mutbuf,p:usize)
  a:u8 = const 15
  b:u8 = const 182
  c:u8 = const 192
  step:usize = const 1
  q:usize = int.add.wrap(p,step)
  r:usize = int.add.wrap(q,step)
  u:usize = int.add.wrap(r,step)
  _ = buffer.store(x,p,a)
  _ = buffer.store(x,q,b)
  _ = buffer.store(x,r,c)
  jump finish(x,u)
block half(h:mutbuf,n:usize)
  mov:u8 = const 137
  rr:u8 = const 192
  one:usize = const 1
  j:usize = int.add.wrap(n,one)
  k:usize = int.add.wrap(j,one)
  _ = buffer.store(h,n,mov)
  _ = buffer.store(h,j,rr)
  jump finish(h,k)
block finish(v:mutbuf,end:usize)
  retop:u8 = const 195
  _ = buffer.store(v,end,retop)
  inc:usize = const 1
  result:usize = int.add.wrap(end,inc)
  ret(result)
end

