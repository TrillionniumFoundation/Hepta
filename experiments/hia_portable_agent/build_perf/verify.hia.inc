fn agent_test_verify(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  n:usize = buffer.len(s)
  none:usize = const() {"value":0}
  some:bool = compare.gt(n,none)
  branch some seed(s,o,n,none) reject()
block seed(input:readbuf,output:mutbuf,length:usize,zero:usize)
  _ = buffer.copy(output,input,length)
  tag:u8 = buffer.load(input,zero)
  count:u32 = int.cast(length) {"mode":"wrap"}
  index:usize = int.cast(tag) {"mode":"wrap"}
  inside:bool = compare.lt(index,length)
  branch inside change(input,output,count,index) compare(input,output,count,tag)
block change(raw:readbuf,saved:mutbuf,bytes:u32,offset:usize)
  value:u8 = buffer.load(raw,offset)
  one:u8 = const() {"value":1}
  changed:u8 = int.add.wrap(value,one)
  _ = buffer.store(saved,offset,changed)
  later:bool = const() {"value":false}
  status:u32 = call(raw,saved,later,bytes,bytes) {"function":"agent_verify"}
  ret(status)
block compare(src:readbuf,dst:mutbuf,written:u32,byte:u8)
  special:u8 = const() {"value":254}
  skew:bool = compare.eq(byte,special)
  step:u32 = const() {"value":1}
  larger:u32 = int.add.wrap(written,step)
  expected:u32 = select(skew,larger,written)
  other:bool = const() {"value":false}
  code:u32 = call(src,dst,other,expected,written) {"function":"agent_verify"}
  ret(code)
block reject()
  error:u32 = const() {"value":4294967295}
  ret(error)
end
