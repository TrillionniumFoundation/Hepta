hia-asm.v1 hepta.hia.program.v8 selfhost_exec
fn encode(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,o:mutbuf,w:mutbuf)
  status:u32 = call(s,o,w) {"function":"f0"}
  ok:u32 = const() {"value":0}
  valid:bool = compare.eq(status,ok)
  branch valid b1(o) b3()
block b1(out:mutbuf)
  zero:u64 = const() {"value":0}
  length:u64 = call(out,zero) {"function":"f13"}
  max:u64 = const() {"value":63}
  bounded:bool = compare.le(length,max)
  branch bounded b2(length) b3()
block b2(size:u64)
  header:u64 = const() {"value":8}
  result:u64 = int.add.wrap(size,header)
  n:u32 = int.cast(result) {"mode":"wrap"}
  ret(n)
block b3()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
