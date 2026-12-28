hia-asm.v1 hepta.hia.program.v9 static_handoff
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  max:usize = const() {"value":8388608}
  fits:bool = compare.le(n,max)
  branch fits check(src,dst,tmp) reject()
block reject()
  error:u32 = const() {"value":4294967295}
  ret(error)
block check(data:readbuf,buf:mutbuf,scratch:mutbuf)
  hashed:u32 = call(data,buf,scratch) {"function":"f1"}
  need:u32 = const() {"value":32}
  valid:bool = compare.eq(hashed,need)
  branch valid check0(data,buf) reject()
block check0(input0:readbuf,hash0:mutbuf)
  digest0_0:u64 = const() {"value":5312051333813048374}
  digest0_1:u64 = const() {"value":18335330936090244552}
  digest0_2:u64 = const() {"value":4076778002520318772}
  digest0_3:u64 = const() {"value":7319909049884244564}
  digest0_r:u64 = call(hash0,digest0_0,digest0_1,digest0_2,digest0_3) {"function":"f6"}
  one0:u64 = const() {"value":1}
  match0:bool = compare.eq(digest0_r,one0)
  branch match0 capacity0(input0,hash0) reject()
block capacity0(x0:readbuf,y0:mutbuf)
  room0:usize = buffer.len(y0)
  total0:usize = const() {"value":1786987}
  fits0:bool = compare.ge(room0,total0)
  branch fits0 emit0(x0,y0) reject()
block emit0(s0:readbuf,t0:mutbuf)
  offset0_0_0:usize = const() {"value":0}
  word0_0_0:u64 = const() {"value":3616478750935435592}
  _ = buffer.store.u64.le(t0,offset0_0_0,word0_0_0)
  offset0_0_8:usize = const() {"value":8}
  word0_0_8:u64 = const() {"value":416995}
  _ = buffer.store.u64.le(t0,offset0_0_8,word0_0_8)
  offset0_0_16:usize = const() {"value":16}
  word0_0_16:u64 = const() {"value":516444}
  _ = buffer.store.u64.le(t0,offset0_0_16,word0_0_16)
  offset0_0_24:usize = const() {"value":24}
  word0_0_24:u64 = const() {"value":225392}
  _ = buffer.store.u64.le(t0,offset0_0_24,word0_0_24)
  offset0_0_32:usize = const() {"value":32}
  word0_0_32:u64 = const() {"value":628108}
  _ = buffer.store.u64.le(t0,offset0_0_32,word0_0_32)
  offset0_0_40:usize = const() {"value":40}
  word0_0_40:u64 = const() {"value":2}
  _ = buffer.store.u64.le(t0,offset0_0_40,word0_0_40)
  dest0_1:usize = const() {"value":48}
  at0_1:usize = const() {"value":542}
  n0_1:usize = const() {"value":416995}
  _ = buffer.copy_range(t0,s0,dest0_1,at0_1,n0_1)
  dest0_2:usize = const() {"value":417043}
  at0_2:usize = const() {"value":418079}
  n0_2:usize = const() {"value":516444}
  _ = buffer.copy_range(t0,s0,dest0_2,at0_2,n0_2)
  dest0_3:usize = const() {"value":933487}
  at0_3:usize = const() {"value":935065}
  n0_3:usize = const() {"value":225392}
  _ = buffer.copy_range(t0,s0,dest0_3,at0_3,n0_3)
  dest0_4:usize = const() {"value":1158879}
  at0_4:usize = const() {"value":1160999}
  n0_4:usize = const() {"value":628108}
  _ = buffer.copy_range(t0,s0,dest0_4,at0_4,n0_4)
  result0:u32 = const() {"value":1786987}
  ret(result0)
end
