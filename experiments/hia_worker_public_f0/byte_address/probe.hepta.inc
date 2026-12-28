hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  width:usize = const() {"value":32}
  zero:usize = const() {"value":0}
  residue:usize = int.rem.checked(n,width)
  valid:bool = compare.eq(residue,zero)
  nonempty:bool = compare.ge(n,width)
  ok:bool = bool.and(nonempty,valid)
  init:u64 = const() {"value":0}
  _ = buffer.store.u64.le(tmp,zero,init)
  branch ok loop(src,dst,tmp,zero,n) reject()
block reject()
  error:u32 = const() {"value":4294967295}
  ret(error)
block loop(data:readbuf,out:mutbuf,work:mutbuf,i:usize,endpos:usize)
  stride:usize = const() {"value":8}
  j:usize = int.add.wrap(i,stride)
  k:usize = int.add.wrap(j,stride)
  m:usize = int.add.wrap(k,stride)
  next:usize = int.add.wrap(m,stride)
  opcode:u64 = buffer.load.u64.le(data,i)
  reg:u64 = buffer.load.u64.le(data,j)
  base:u64 = buffer.load.u64.le(data,k)
  displacement:u64 = buffer.load.u64.le(data,m)
  encoded:u64 = call(out,work,opcode,reg,base,displacement) {"function":"f1"}
  more:bool = compare.lt(next,endpos)
  branch more loop(data,out,work,next,endpos) finish(work)
block finish(state:mutbuf)
  start:usize = const() {"value":0}
  size:u64 = buffer.load.u64.le(state,start)
  total:u32 = int.cast(size) {"mode":"wrap"}
  ret(total)
end
