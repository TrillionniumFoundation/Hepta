hia-asm.v1 hepta.hia.program.v9 measure
fn measure(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,o:mutbuf,w:mutbuf)
  count:u64 = const() {"value":2048}
  jump b1(s,o,w,count)
block b1(input:readbuf,output:mutbuf,state:mutbuf,left:u64)
  status:u32 = call(input,output,state) {"function":"f0"}
  zero:u32 = const() {"value":0}
  active:bool = compare.eq(status,zero)
  one:u64 = const() {"value":1}
  more:bool = compare.gt(left,one)
  next:u64 = int.sub.wrap(left,one)
  repeat:bool = bool.and(active,more)
  branch repeat b1(input,output,state,next) b2(status)
block b2(result:u32)
  ret(result)
end
