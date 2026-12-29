hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn probe(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(s:readbuf,o:mutbuf,w:mutbuf)
  guard:u8 = const() {"value":165}
  _ = buffer.fill(o,guard)
  count:u32 = call(s,w,o) {"function":"f0"}
  expected:u32 = const() {"value":5536}
  correct:bool = compare.eq(count,expected)
  full:u32 = const() {"value":1048576}
  error:u32 = const() {"value":4294967295}
  size:u32 = select(correct,full,error)
  ret(size)
end
