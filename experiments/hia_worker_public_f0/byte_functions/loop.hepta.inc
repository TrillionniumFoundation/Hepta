hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(*)
  n:usize = buffer.len(src)
  limit:usize = const() {"value":256}
  exact:bool = compare.eq(n,limit)
  room:usize = buffer.len(dst)
  enough:bool = compare.ge(room,limit)
  ok:bool = bool.and(exact,enough)
  zero:usize = const() {"value":0}
  branch ok next(src,dst,zero,limit) reject()
block next(input:readbuf,output:mutbuf,i:usize,endpos:usize)
  more:bool = compare.lt(i,endpos)
  branch more map(input,output,i,endpos) done()
block map(source:readbuf,result:mutbuf,at:usize,extent:usize)
  x:u8 = buffer.load(source,at)
  answer:u8 = call(x) {"function":"transform"}
  _ = buffer.store(result,at,answer)
  step:usize = const() {"value":1}
  following:usize = int.add.wrap(at,step)
  jump next(source,result,following,extent)
block reject()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block done()
  length:u32 = const() {"value":256}
  ret(length)
end
