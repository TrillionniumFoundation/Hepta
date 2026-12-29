hia-asm.v2 hepta.hia.program.v9 selfhost_exec
# The verified pure v8 body is in definition order. Mark predecessors
# in reverse order and copy live operations in their original order.
fn prune(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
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
  limit:usize = call collect(s,w,begin,end,available)
  add:usize = const 32
  value:usize = int.add.wrap(end,add)
  final:usize = call lookup(s,w,limit,value)
  visited:usize = call mark(w,available,limit,final)
  copied:usize = call copy(s,o,zero,begin,zero)
  jump scan(s,o,w,available,limit,begin,copied,zero)
block scan(r:readbuf,d:mutbuf,m:mutbuf,i:usize,last:usize,p:usize,t:usize,count:usize)
  key:usize = const 0
  offset:usize = const 40
  brace:u8 = const 125
  suffix:usize = const 14
  name:usize = call field(m,i,key)
  tag:usize = call seek(r,name,brace)
  finish:usize = int.add.wrap(tag,suffix)
  flag:usize = call field(m,i,offset)
  keep:bool = compare.ne(flag,key)
  branch keep send(r,d,m,i,last,p,finish,t,count) advance(r,d,m,i,last,finish,t,count)
block send(a:readbuf,b:mutbuf,c:mutbuf,j:usize,n:usize,l:usize,h:usize,q:usize,prior:usize)
  head:usize = call separator(b,q,prior)
  tail:usize = call copy(a,b,l,h,head)
  one:usize = const 1
  total:usize = int.add.wrap(prior,one)
  jump advance(a,b,c,j,n,h,tail,total)
block advance(asrc:readbuf,adst:mutbuf,tmp:mutbuf,slot:usize,stop:usize,at:usize,used:usize,retained:usize)
  stride:usize = const 48
  next:usize = int.add.wrap(slot,stride)
  inc:usize = const 1
  more:usize = int.add.wrap(at,inc)
  ready:bool = compare.eq(next,stop)
  branch ready done(asrc,adst,at,used) scan(asrc,adst,tmp,next,stop,more,used,retained)
block done(src:readbuf,dst:mutbuf,where:usize,written:usize)
  length:usize = buffer.len(src)
  whole:usize = call copy(src,dst,where,length,written)
  size:u32 = int.cast(whole) {"mode":"wrap"}
  ret(size)
end

fn mark(w:mutbuf,begin:usize,end:usize,result:usize) -> (usize) effects(read,write,trap) entry(start)
block start(*)
  jump reset(w,begin,end,result,begin)
block reset(m:mutbuf,l:usize,h:usize,r:usize,i:usize)
  offset:usize = const 40
  zero:usize = const 0
  init:usize = call save(m,i,offset,zero)
  stride:usize = const 48
  next:usize = int.add.wrap(i,stride)
  ready:bool = compare.eq(next,h)
  branch ready first(m,l,h,r) reset(m,l,h,r,next)
block first(a:mutbuf,b:usize,c:usize,d:usize)
  one:usize = const 1
  pos:usize = const 40
  root:usize = call save(a,d,pos,one)
  jump backwards(a,b,c)
block backwards(x:mutbuf,lo:usize,n:usize)
  width:usize = const 48
  j:usize = int.sub.wrap(n,width)
  flag:usize = const 40
  now:usize = call field(x,j,flag)
  nil:usize = const 0
  live:bool = compare.ne(now,nil)
  branch live expand(x,lo,j) check(x,lo,j)
block expand(y:mutbuf,low:usize,k:usize)
  left:usize = const 16
  right:usize = const 24
  live_offset:usize = const 40
  set:usize = const 1
  lhs:usize = call field(y,k,left)
  rhs:usize = call field(y,k,right)
  a1:usize = call save(y,lhs,live_offset,set)
  a2:usize = call save(y,rhs,live_offset,set)
  jump check(y,low,k)
block check(z:mutbuf,base:usize,idx:usize)
  final:bool = compare.eq(base,idx)
  branch final done(base) backwards(z,base,idx)
block done(starting:usize)
  ret(starting)
end

