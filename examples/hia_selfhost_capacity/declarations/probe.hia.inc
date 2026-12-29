fn declaration_probe(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf)
  state:usize = const() {"value":134217728}
  reply:usize = const() {"value":67108864}
  arena:buffer,ready:bool = buffer.try_new(state)
  image:buffer,space:bool = buffer.try_new(reply)
  both:bool = bool.and(ready,space)
  count:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  present:bool = compare.gt(count,zero)
  valid:bool = bool.and(present,both)
  branch valid run(s,o,arena,image) drop(arena,image)
block run(source:readbuf,target:mutbuf,b:buffer,c:buffer)
  session:mutbuf = borrow.mut(b)
  data:mutbuf = borrow.mut(c)
  result:u32 = call(source,target,session,data) {"function":"declaration_sample"}
  _ = loan.end(data)
  _ = loan.end(session)
  _ = owner.drop(c)
  _ = owner.drop(b)
  ret(result)
block drop(dead1:buffer,dead2:buffer)
  _ = owner.drop(dead2)
  _ = owner.drop(dead1)
  bad:u32 = const() {"value":4294967295}
  ret(bad)
end
fn declaration_sample(src_0:readbuf,out_0:mutbuf,session_0:mutbuf,data_0:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src_0:readbuf,out_0:mutbuf,session_0:mutbuf,data_0:mutbuf)
  literal1_0:usize = const() {"value":0}
  c_0:u8 = buffer.load(src_0,literal1_0)
  literal2_0:u8 = const() {"value":64}
  synthetic_0:bool = compare.eq(c_0,literal2_0)
  branch synthetic_0 input(src_0,out_0,session_0,data_0) actual(src_0,out_0,session_0,data_0)
block actual(src_1:readbuf,out_1:mutbuf,session_1:mutbuf,data_1:mutbuf)
  bytes_1:u32 = call(src_1,data_1,session_1) {"function":"qt0"}
  jump report(out_1,session_1,data_1,bytes_1)
block input(src_2:readbuf,out_2:mutbuf,session_2:mutbuf,data_2:mutbuf)
  length_2:usize = buffer.len(src_2)
  literal3_2:usize = const() {"value":145}
  valid_2:bool = compare.eq(length_2,literal3_2)
  branch valid_2 copy(src_2,out_2,session_2,data_2) reject()
block copy(src_3:readbuf,out_3:mutbuf,session_3:mutbuf,data_3:mutbuf)
  literal4_3:usize = const() {"value":1}
  size_3:u64 = buffer.load.u64.le(src_3,literal4_3)
  bytes_3:u32 = int.cast(size_3) {"mode":"wrap"}
  literal5_3:usize = const() {"value":0}
  literal6_3:usize = const() {"value":9}
  literal7_3:usize = const() {"value":64}
  _ = buffer.copy_range(data_3,src_3,literal5_3,literal6_3,literal7_3)
  literal8_3:usize = const() {"value":100663296}
  literal9_3:usize = const() {"value":73}
  literal10_3:usize = const() {"value":72}
  _ = buffer.copy_range(session_3,src_3,literal8_3,literal9_3,literal10_3)
  jump report(out_3,session_3,data_3,bytes_3)
block report(out_4:mutbuf,session_4:mutbuf,data_4:mutbuf,bytes_4:u32)
  literal11_4:bool = const() {"value":true}
  ok_4:bool = call(data_4,bytes_4,session_4,literal11_4) {"function":"qtyped"}
  literal12_4:u8 = const() {"value":1}
  literal13_4:u8 = const() {"value":0}
  accepted_4:u8 = select(ok_4,literal12_4,literal13_4)
  header_4:readbuf = borrow.read(data_4)
  literal14_4:usize = const() {"value":0}
  literal15_4:usize = const() {"value":64}
  _ = buffer.copy_range(out_4,header_4,literal14_4,literal14_4,literal15_4)
  _ = loan.end(header_4)
  meta_4:readbuf = borrow.read(session_4)
  literal16_4:usize = const() {"value":100663296}
  literal17_4:usize = const() {"value":72}
  _ = buffer.copy_range(out_4,meta_4,literal15_4,literal16_4,literal17_4)
  _ = loan.end(meta_4)
  total_4:u64 = int.cast(bytes_4) {"mode":"wrap"}
  literal18_4:usize = const() {"value":136}
  _ = buffer.store.u64.le(out_4,literal18_4,total_4)
  literal19_4:usize = const() {"value":144}
  _ = buffer.store(out_4,literal19_4,accepted_4)
  literal20_4:usize = const() {"value":145}
  totalbytes_4:u32 = int.cast(literal20_4) {"mode":"wrap"}
  ret(totalbytes_4)
block reject()
  literal21_5:usize = const() {"value":4294967295}
  failed_5:u32 = int.cast(literal21_5) {"mode":"wrap"}
  ret(failed_5)
end
