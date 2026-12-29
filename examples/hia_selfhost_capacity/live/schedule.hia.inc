hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# Input is count, then count original instruction ordinals (u64 LE),
# then the admitted ordered pure v8 Core. Preserve the complete suffix.
fn schedule(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  zero:usize = const 0
  cap:usize = const 8193
  raw:u64 = buffer.load.u64.le(s,zero)
  n:usize = int.cast(raw) {"mode":"wrap"}
  positive:bool = compare.ne(n,zero)
  fits:bool = compare.lt(n,cap)
  ok:bool = bool.and(positive,fits)
  branch ok admit(s,o,w,n) refuse()
block admit(r:readbuf,d:mutbuf,m:mutbuf,count:usize)
  eight:usize = const 8
  span:usize = int.mul.wrap(count,eight)
  core:usize = int.add.wrap(span,eight)
  param:u64 = const 6573604485252346465
  ops:u64 = const 6573604485303575084
  term:u64 = const 2480764749816671325
  pos:usize = call find(r,core,param)
  first:usize = int.add.wrap(pos,eight)
  available:usize = call params(r,m,first)
  body:usize = call find(r,first,ops)
  begin:usize = int.add.wrap(body,eight)
  end:usize = call find(r,begin,term)
  limit:usize = call collect(r,m,begin,end,available)
  stride:usize = const 48
  expected:usize = int.mul.wrap(count,stride)
  actual:usize = int.sub.wrap(limit,available)
  same:bool = compare.eq(actual,expected)
  branch same prepare(r,d,m,count,core,begin,end,available,limit) refuse()
block prepare(p:readbuf,q:mutbuf,t:mutbuf,len:usize,base:usize,lo:usize,hi:usize,initial:usize,stop:usize)
  marked:usize = call index_rows(p,t,lo,initial,stop)
  empty:usize = const 0
  prefix:usize = call copy(p,q,base,lo,empty)
  jump scan(p,q,t,len,hi,initial,empty,prefix)
block scan(src:readbuf,dst:mutbuf,tmp:mutbuf,size:usize,tail:usize,offset:usize,i:usize,used:usize)
  width:usize = const 8
  shift:usize = int.mul.wrap(i,width)
  ptr:usize = int.add.wrap(shift,width)
  v:u64 = buffer.load.u64.le(src,ptr)
  index:usize = int.cast(v) {"mode":"wrap"}
  valid:bool = compare.lt(index,size)
  branch valid check(src,dst,tmp,size,tail,offset,i,used,index) refuse()
block check(cr:readbuf,co:mutbuf,cw:mutbuf,cn:usize,ce:usize,cf:usize,ci:usize,ct:usize,cid:usize)
  step:usize = const 48
  delta:usize = int.mul.wrap(cid,step)
  row:usize = int.add.wrap(cf,delta)
  allowed:bool = call eligible(cw,row,cf)
  branch allowed send(cr,co,cw,cn,ce,cf,ci,ct,row) refuse()
block send(sr:readbuf,so:mutbuf,sw:mutbuf,sn:usize,se:usize,sf:usize,si:usize,st:usize,j:usize)
  start_at:usize = const 8
  end_at:usize = const 32
  flag:usize = const 40
  one:usize = const 1
  start_row:usize = call field(sw,j,start_at)
  end_row:usize = call field(sw,j,end_at)
  head:usize = call separator(so,st,si)
  written:usize = call copy(sr,so,start_row,end_row,head)
  mark:usize = call save(sw,j,flag,one)
  next:usize = int.add.wrap(si,one)
  done:bool = compare.eq(next,sn)
  branch done finish(sr,so,se,written) scan(sr,so,sw,sn,se,sf,next,written)
block finish(fs:readbuf,fo:mutbuf,endpos:usize,upto:usize)
  length:usize = buffer.len(fs)
  whole:usize = call copy(fs,fo,endpos,length,upto)
  result:u32 = int.cast(whole) {"mode":"wrap"}
  ret(result)
block refuse()
  fail:u32 = const 4294967295
  ret(fail)
end

# Reuse the opcode and last-use words for the exact source interval.
fn index_rows(s:readbuf,w:mutbuf,begin:usize,first:usize,last:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  jump scan(s,w,begin,first,last)
block scan(r:readbuf,m:mutbuf,p:usize,i:usize,n:usize)
  zero:usize = const 0
  l:usize = const 8
  h:usize = const 32
  flag:usize = const 40
  brace:u8 = const 125
  suffix:usize = const 14
  name:usize = call field(m,i,zero)
  tag:usize = call seek(r,name,brace)
  finish:usize = int.add.wrap(tag,suffix)
  a:usize = call save(m,i,l,p)
  b:usize = call save(m,i,h,finish)
  c:usize = call save(m,i,flag,zero)
  step:usize = const 48
  j:usize = int.add.wrap(i,step)
  one:usize = const 1
  q:usize = int.add.wrap(finish,one)
  done:bool = compare.eq(j,n)
  branch done end_loop(j) scan(r,m,q,j,n)
block end_loop(next:usize)
  ret(next)
end

fn eligible(w:mutbuf,row:usize,first:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  left:usize = const 16
  right:usize = const 24
  flag:usize = const 40
  zero:usize = const 0
  a:usize = call field(w,row,left)
  b:usize = call field(w,row,right)
  state:usize = call field(w,row,flag)
  fresh:bool = compare.eq(state,zero)
  x:bool = call ready(w,a,first)
  y:bool = call ready(w,b,first)
  both:bool = bool.and(x,y)
  ok:bool = bool.and(fresh,both)
  ret(ok)
end

fn ready(w:mutbuf,target:usize,first:usize) -> (bool) effects(read,trap) entry(start)
block start(*)
  parameter:bool = compare.lt(target,first)
  branch parameter done(parameter) inspect(w,target)
block inspect(m:mutbuf,i:usize)
  flag:usize = const 40
  zero:usize = const 0
  state:usize = call field(m,i,flag)
  seen:bool = compare.ne(state,zero)
  jump done(seen)
block done(result:bool)
  ret(result)
end

