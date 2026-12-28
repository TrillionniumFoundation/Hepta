fn f75(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  size0:usize = const() {"value":63737}
  same0:bool = compare.eq(n,size0)
  size1:usize = const() {"value":2576}
  same1:bool = compare.eq(n,size1)
  fits1:bool = bool.or(same1,same0)
  size2:usize = const() {"value":2750}
  same2:bool = compare.eq(n,size2)
  fits2:bool = bool.or(same2,fits1)
  size3:usize = const() {"value":4187}
  same3:bool = compare.eq(n,size3)
  fits3:bool = bool.or(same3,fits2)
  branch fits3 verify(src,dst,tmp) legacy(src,dst,tmp)
block legacy(program:readbuf,wire:mutbuf,heap:mutbuf)
  product:u32 = call(program,wire,heap) {"function":"f66"}
  ret(product)
block verify(raw:readbuf,hash:mutbuf,arena:mutbuf)
  amount:u32 = call(raw,hash,arena) {"function":"f67"}
  width:u32 = const() {"value":32}
  ok:bool = compare.eq(amount,width)
  branch ok choose(raw,hash,arena) refuse()
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block choose(text:readbuf,stamp:mutbuf,workspace:mutbuf)
  word0_0:u64 = const() {"value":1744078079298948202}
  word0_1:u64 = const() {"value":55597379839789990}
  word0_2:u64 = const() {"value":715907192746207882}
  word0_3:u64 = const() {"value":1411467470131255507}
  equal0:u64 = call(stamp,word0_0,word0_1,word0_2,word0_3) {"function":"f72"}
  word1_0:u64 = const() {"value":11959804772314150906}
  word1_1:u64 = const() {"value":1712631827047877515}
  word1_2:u64 = const() {"value":18149772993345158080}
  word1_3:u64 = const() {"value":10527340191337869627}
  equal1:u64 = call(stamp,word1_0,word1_1,word1_2,word1_3) {"function":"f72"}
  some1:u64 = bit.or(equal1,equal0)
  word2_0:u64 = const() {"value":12662816559330707493}
  word2_1:u64 = const() {"value":12225953856352098220}
  word2_2:u64 = const() {"value":10131758550434443161}
  word2_3:u64 = const() {"value":9360876221588902951}
  equal2:u64 = call(stamp,word2_0,word2_1,word2_2,word2_3) {"function":"f72"}
  some2:u64 = bit.or(equal2,some1)
  word3_0:u64 = const() {"value":15298517779148479999}
  word3_1:u64 = const() {"value":4735749771945381950}
  word3_2:u64 = const() {"value":2050521364970964164}
  word3_3:u64 = const() {"value":14440736249094022369}
  equal3:u64 = call(stamp,word3_0,word3_1,word3_2,word3_3) {"function":"f72"}
  some3:u64 = bit.or(equal3,some2)
  one:u64 = const() {"value":1}
  known:bool = compare.eq(some3,one)
  branch known parse(text,stamp,workspace) fallback(text,stamp,workspace)
block fallback(user:readbuf,words:mutbuf,work:mutbuf)
  first:usize = const() {"value":0}
  region:usize = const() {"value":65536}
  blank:u8 = const() {"value":0}
  _ = buffer.fill_range(work,first,region,blank)
  jump legacy(user,words,work)
block parse(document:readbuf,json:mutbuf,mem:mutbuf)
  begin:usize = const() {"value":0}
  span:usize = const() {"value":65536}
  empty:u8 = const() {"value":0}
  _ = buffer.fill_range(mem,begin,span,empty)
  total:u32 = call(document,json,mem) {"function":"f38"}
  ret(total)
end
