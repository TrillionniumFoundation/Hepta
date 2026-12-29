hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Inspect every physical result on admitted input. No permutation is
# chosen here. For each allowed result, count all earlier destinations
# up to the first intervening fence or definition it requires.
fn moves(source:readbuf,output:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(*)
  size:usize = buffer.len(source)
  minimum:usize = const 8
  room:bool = compare.ge(size,minimum)
  branch room command(source,output,work,size) fail()
block command(cs:readbuf,co:mutbuf,cw:mutbuf,cn:usize)
  start:usize = const 0
  prefix:u64 = buffer.load.u64.le(cs,start)
  mask:u64 = const 281474976710655
  tag:u64 = bit.and(prefix,mask)
  mark:u64 = const 11490739777389
  matched:bool = compare.eq(tag,mark)
  checked:u64 = call f22(cs)
  zero:u64 = const 0
  ok:bool = compare.eq(checked,zero)
  valid:bool = bool.and(matched,ok)
  branch valid parse(cs,co,cw,cn) fail()
block parse(ps:readbuf,po:mutbuf,pw:mutbuf,pn:usize)
  low:usize = const 65536
  high:usize = const 65544
  ptr:usize = const 65552
  doc:usize = const 65560
  area:u64 = const 65568
  file:u64 = const 0
  from:u64 = const 6
  stop:u64 = int.cast(pn) {"mode":"wrap"}
  _ = buffer.store.u64.le(pw,low,from)
  _ = buffer.store.u64.le(pw,high,stop)
  _ = buffer.store.u64.le(pw,ptr,area)
  _ = buffer.store.u64.le(pw,doc,file)
  flag:usize = const 136
  enable:u64 = const 1
  _ = buffer.store.u64.le(pw,flag,enable)
  status:u32 = call f0(ps,po,pw)
  success:u32 = const 0
  parsed:bool = compare.eq(status,success)
  limit:usize = call at(pw,ptr)
  branch parsed bind(ps,po,pw,limit) fail()
block bind(bs:readbuf,bo:mutbuf,bw:mutbuf,bn:usize)
  empty:u8 = const 0
  _ = buffer.fill(bo,empty)
  yes:bool = const true
  no:bool = const false
  labels:bool = call link(bs,bo,bw,bn,yes)
  values:bool = call link(bs,bo,bw,bn,no)
  linked:bool = bool.and(labels,values)
  branch linked init(bs,bo,bw,bn) fail()
block init(xs:readbuf,xo:mutbuf,xw:mutbuf,xn:usize)
  head:usize = const 0
  first:usize = const 65568
  base:usize = const 8
  magic:u64 = const 734463112836630856
  _ = buffer.store.u64.le(xo,head,magic)
  jump scan(xs,xo,xw,first,xn,base,base,head)
block scan(s:readbuf,o:mutbuf,w:mutbuf,i:usize,n:usize,k:usize,run:usize,tail:usize)
  done:bool = compare.eq(i,n)
  branch done finish(k) visit(s,o,w,i,n,k,run,tail)
block visit(vs:readbuf,vo:mutbuf,vw:mutbuf,vi:usize,vn:usize,vk:usize,vr:usize,vt:usize)
  raw:u64 = buffer.load.u64.le(vw,vi)
  path:u64 = call role(raw)
  result:u64 = const 13
  target:bool = compare.eq(path,result)
  stride:usize = const 16
  next:usize = int.add.wrap(vi,stride)
  branch target inspect(vs,vo,vw,vi,vn,vk,vr,vt,raw,next) scan(vs,vo,vw,next,vn,vk,vr,vt)
block inspect(rs:readbuf,ro:mutbuf,rw:mutbuf,ri:usize,rn:usize,rk:usize,rr:usize,rt:usize,word:u64,after:usize)
  firstInRun:usize,left:usize,right:usize = call bounds(rs,rw,ri,rn,rk,rr,rt,word)
  blocked:usize = const 0
  allowed:bool = compare.ne(right,blocked)
  prior:bool = compare.le(left,rk)
  branch prior emit(rs,ro,rw,ri,rn,rk,after,word,allowed,firstInRun,left,right) fail()
block emit(es:readbuf,eo:mutbuf,ew:mutbuf,ei:usize,en:usize,ek:usize,advance:usize,token:u64,good:bool,origin:usize,cut:usize,last:usize)
  # Reuse the line metadata after consuming this instruction's inputs.
  # Each subsequent argument can now find the slot AFTER its definition.
  step:usize = const 8
  pointer:usize = int.add.wrap(ei,step)
  following:usize = int.add.wrap(ek,step)
  distance:usize = int.sub.wrap(ek,cut)
  span:usize = int.sub.wrap(ek,origin)
  packed:u64 = call encode(token,good,distance,span)
  address:u64 = int.cast(following) {"mode":"wrap"}
  _ = buffer.store.u64.le(ew,pointer,address)
  _ = buffer.store.u64.le(eo,ek,packed)
  jump scan(es,eo,ew,advance,en,following,origin,last)
block finish(length:usize)
  count:u32 = int.cast(length) {"mode":"wrap"}
  ret(count)
block fail()
  error:u32 = const 4294967295
  ret(error)
end

# Output 20-bit source offset, 10-bit name length, 16-bit legal
# distance, 16-bit contiguous run distance, allowed bit, zero bit.
fn encode(raw:u64,allowed:bool,legal:usize,prior:usize) -> (u64) effects(trap) entry(begin)
block begin(*)
  base:u64 = const 6
  mask:u64 = const 1073741823
  relative:u64 = int.sub.wrap(raw,base)
  name:u64 = bit.and(relative,mask)
  # Distances are byte differences between 8-byte slots.
  lower:u64 = const 27
  upper:u64 = const 43
  a:u64 = int.cast(legal) {"mode":"wrap"}
  b:u64 = int.cast(prior) {"mode":"wrap"}
  x:u64 = int.shl.checked(a,lower)
  y:u64 = int.shl.checked(b,upper)
  flag:u64 = const 4611686018427387904
  zero:u64 = const 0
  bit:u64 = select(allowed,flag,zero)
  words:u64 = bit.or(x,y)
  state:u64 = bit.or(words,bit)
  cell:u64 = bit.or(name,state)
  ret(cell)
end

fn bounds(src:readbuf,w:mutbuf,i:usize,n:usize,k:usize,base:usize,tail:usize,token:u64) -> (usize,usize,usize) effects(read,trap) entry(begin)
block begin(*)
  start:usize = call left(token)
  isop:bool = const true
  lo:usize,hi:usize = call opcode_span(src,start,isop)
  allowed:bool = call pure(src,lo,hi)
  slot:u64 = call item(token)
  zero:u64 = const 0
  primary:bool = compare.eq(slot,zero)
  permitted:bool = bool.and(allowed,primary)
  branch permitted run(src,w,i,n,k,base,tail,start,hi) barrier(k)
block run(s:readbuf,m:mutbuf,p:usize,end:usize,cursor:usize,first:usize,prior:usize,pos:usize,opEnd:usize)
  row:usize = call beginning(s,pos)
  head:usize = call leading(s,row)
  lf:u8 = const 10
  count:usize = const 1
  last:usize = call following(s,opEnd,lf,count)
  adjacent:bool = compare.eq(prior,head)
  origin:usize = select(adjacent,first,cursor)
  cut:usize = call earliest(m,p,end,origin)
  ret(origin,cut,last)
block barrier(where:usize)
  blank:usize = const 0
  ret(where,where,blank)
end

# One scan of the argument positions on this line. For earlier
# results use the recorded output slot. Formals impose no extra bound.
fn earliest(work:mutbuf,position:usize,end:usize,base:usize) -> (usize) effects(read,trap) entry(begin)
block begin(*)
  number:u64 = call line(work,position)
  stride:usize = const 16
  initial:usize = int.add.wrap(position,stride)
  jump scan(work,initial,end,base,number)
block scan(w:mutbuf,i:usize,n:usize,k:usize,l:u64)
  done:bool = compare.eq(i,n)
  branch done finish(k) read(w,i,n,k,l)
block read(rw:mutbuf,ri:usize,rn:usize,rk:usize,rl:u64)
  raw:u64 = buffer.load.u64.le(rw,ri)
  role:u64 = call role(raw)
  fourteen:u64 = const 14
  arg:bool = compare.eq(role,fourteen)
  row:u64 = call line(rw,ri)
  here:bool = compare.eq(row,rl)
  use:bool = bool.and(arg,here)
  branch use check(rw,ri,rn,rk,rl,raw) finish(rk)
block check(cw:mutbuf,ci:usize,cn:usize,ck:usize,cl:u64,word:u64)
  resolved:usize = call pointer(word)
  offset:usize = const 65552
  twice:usize = int.add.wrap(resolved,resolved)
  found:usize = int.add.wrap(offset,twice)
  decl:u64 = buffer.load.u64.le(cw,found)
  slot:u64 = call role(decl)
  thirteen:u64 = const 13
  instruction:bool = compare.eq(slot,thirteen)
  eight:usize = const 8
  ptr:usize = int.add.wrap(found,eight)
  bound:usize = call at(cw,ptr)
  later:bool = compare.gt(bound,ck)
  update:bool = bool.and(instruction,later)
  next:usize = select(update,bound,ck)
  step:usize = const 16
  after:usize = int.add.wrap(ci,step)
  jump scan(cw,after,cn,next,cl)
block finish(result:usize)
  ret(result)
end

