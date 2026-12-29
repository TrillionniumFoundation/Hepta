# SysV high-pressure extension. The first seven locations are the
# register pool. R10 and R11 stage values. A location over 16 is the
# byte depth of a pushed word plus 16. Location 16 requests a new word.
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
  normal:bool = compare.lt(dest,first)
  scratch:usize = const 10
  scratch_b:usize = const 11
  acc:usize = select(normal,dest,scratch)
  isreg:bool = compare.lt(rhs,first)
  src:usize = select(isreg,rhs,scratch_b)
  pos:usize = call materialize(o,w,t,lhs,acc)
  pos_b:usize = call materialize(o,w,pos,rhs,src)
  next:usize = call arithmetic(o,pos_b,code,acc,src)
  nil:usize = const 0
  valid:bool = compare.ne(next,nil)
  branch valid commit(o,w,slot,dest,next,normal) refused()
block commit(dst:mutbuf,table:mutbuf,i:usize,k:usize,p:usize,reg:bool)
  branch reg simple(table,i,k,p) spill(dst,table,i,k,p)
block simple(m:mutbuf,j:usize,v:usize,q:usize)
  saved:usize = call bind(m,j,v)
  ret(q)
block spill(d:mutbuf,b:mutbuf,u:usize,r:usize,h:usize)
  stored:usize = call write_spill(d,b,u,r,h)
  ret(stored)
block refused()
  no:usize = const 0
  ret(no)
end

fn materialize(o:mutbuf,w:mutbuf,t:usize,src:usize,dst:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  boundary:usize = const 16
  reg:bool = compare.lt(src,boundary)
  branch reg copy_reg(o,t,src,dst) read_stack(o,w,t,src,dst)
block copy_reg(d:mutbuf,i:usize,a:usize,b:usize)
  moved:usize = call move(d,i,a,b)
  ret(moved)
block read_stack(e:mutbuf,f:mutbuf,j:usize,x:usize,y:usize)
  op:u8 = const 139
  endpos:usize = call stack_word(e,f,j,x,y,op)
  ret(endpos)
end

# REX.W with optional R, MOV load or store, ModR/M, RSP-only SIB, disp32.
fn stack_word(o:mutbuf,w:mutbuf,t:usize,slot:usize,reg:usize,op:u8) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  bottom:usize = const 120
  zero:usize = const 0
  base:usize = const 16
  size:usize = call field(w,bottom,zero)
  depth:usize = int.sub.wrap(slot,base)
  disp:usize = int.sub.wrap(size,depth)
  wide:u8 = const 76
  plain:u8 = const 72
  msb:usize = const 8
  high:bool = compare.ge(reg,msb)
  rex:u8 = select(high,wide,plain)
  mod:u8 = const 132
  sib:u8 = const 36
  low:u8 = const 7
  sh:u8 = const 8
  narrowed:u8 = int.cast(reg) {"mode":"wrap"}
  bits:u8 = bit.and(narrowed,low)
  shifted:u8 = int.mul.wrap(bits,sh)
  modrm:u8 = bit.or(mod,shifted)
  one:usize = const 1
  p:usize = int.add.wrap(t,one)
  q:usize = int.add.wrap(p,one)
  r:usize = int.add.wrap(q,one)
  tail:usize = int.add.wrap(r,one)
  _ = buffer.store(o,t,rex)
  _ = buffer.store(o,p,op)
  _ = buffer.store(o,q,modrm)
  _ = buffer.store(o,r,sib)
  next:usize = call put_disp(o,tail,disp)
  ret(next)
end

# The byte depth is at most 65536. Four upper zero bytes are
# overwritten by later instructions or retained as zero alignment.
fn put_disp(o:mutbuf,t:usize,disp:usize) -> (usize) effects(write,trap) entry(init)
block init(*)
  width:usize = const 4
  word:u64 = int.cast(disp) {"mode":"wrap"}
  _ = buffer.store.u64.le(o,t,word)
  next:usize = int.add.wrap(t,width)
  ret(next)
end

fn write_spill(o:mutbuf,w:mutbuf,slot:usize,dest:usize,t:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  base:usize = const 16
  fresh:bool = compare.eq(dest,base)
  branch fresh create(o,w,slot,t) replace(o,w,slot,dest,t)
block create(d:mutbuf,m:mutbuf,i:usize,p:usize)
  zero:usize = const 0
  size:usize = const 120
  prior:usize = call field(m,size,zero)
  eight:usize = const 8
  bias:usize = const 16
  label:usize = const 40
  after:usize = int.add.wrap(prior,eight)
  address:usize = int.add.wrap(after,bias)
  moved:usize = call save(m,size,zero,after)
  bound:usize = call save(m,i,label,address)
  rex:u8 = const 65
  push:u8 = const 82
  one:usize = const 1
  mid:usize = int.add.wrap(p,one)
  endpos:usize = int.add.wrap(mid,one)
  _ = buffer.store(d,p,rex)
  _ = buffer.store(d,mid,push)
  ret(endpos)
block replace(e:mutbuf,b:mutbuf,j:usize,where:usize,q:usize)
  offset:usize = const 40
  kept:usize = call save(b,j,offset,where)
  acc:usize = const 10
  op:u8 = const 137
  written:usize = call stack_word(e,b,q,where,acc,op)
  ret(written)
end

fn unwind(o:mutbuf,w:mutbuf,t:usize,src:usize) -> (usize) effects(read,write,trap) entry(init)
block init(*)
  zero:usize = const 0
  loaded:usize = call materialize(o,w,t,src,zero)
  size:usize = const 120
  used:usize = call field(w,size,zero)
  none:bool = compare.eq(used,zero)
  branch none done(loaded) restore(o,loaded,used)
block restore(d:mutbuf,i:usize,n:usize)
  rex:u8 = const 72
  op:u8 = const 129
  rsp:u8 = const 196
  one:usize = const 1
  j:usize = int.add.wrap(i,one)
  k:usize = int.add.wrap(j,one)
  q:usize = int.add.wrap(k,one)
  _ = buffer.store(d,i,rex)
  _ = buffer.store(d,j,op)
  _ = buffer.store(d,k,rsp)
  next:usize = call put_disp(d,q,n)
  jump done(next)
block done(endpos:usize)
  ret(endpos)
end

