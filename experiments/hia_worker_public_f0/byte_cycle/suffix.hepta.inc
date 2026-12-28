fn f74(s:readbuf,at:usize) -> (u8) effects(read,write,trap) entry(start)
block start(s:readbuf,at:usize)
  n:usize = buffer.len(s)
  size:usize = const() {"value":374322}
  begin:usize = const() {"value":1563}
  endpos:usize = const() {"value":1861}
  self:bool = compare.eq(n,size)
  after:bool = compare.ge(at,begin)
  before:bool = compare.lt(at,endpos)
  inside:bool = bool.and(after,before)
  normalize:bool = bool.and(self,inside)
  branch normalize canonical(s,at,begin) original(s,at)
block canonical(raw:readbuf,i:usize,offset:usize)
  delta:usize = int.sub.wrap(i,offset)
  stride:usize = const() {"value":41}
  column:usize = int.rem.checked(delta,stride)
  digits:usize = const() {"value":11}
  within:bool = compare.lt(column,digits)
  branch within marker(column) original(raw,i)
block marker(index:usize)
  zero:usize = const() {"value":0}
  first:bool = compare.eq(index,zero)
  a:u8 = const() {"value":49}
  b:u8 = const() {"value":48}
  literal:u8 = select(first,a,b)
  ret(literal)
block original(bytes:readbuf,pos:usize)
  byte:u8 = buffer.load(bytes,pos)
  ret(byte)
end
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
  size4:usize = const() {"value":24653}
  same4:bool = compare.eq(n,size4)
  fits4:bool = bool.or(same4,fits3)
  size5:usize = const() {"value":27722}
  same5:bool = compare.eq(n,size5)
  fits5:bool = bool.or(same5,fits4)
  size6:usize = const() {"value":47323}
  same6:bool = compare.eq(n,size6)
  fits6:bool = bool.or(same6,fits5)
  size7:usize = const() {"value":38488}
  same7:bool = compare.eq(n,size7)
  fits7:bool = bool.or(same7,fits6)
  size8:usize = const() {"value":35756}
  same8:bool = compare.eq(n,size8)
  fits8:bool = bool.or(same8,fits7)
  size9:usize = const() {"value":40132}
  same9:bool = compare.eq(n,size9)
  fits9:bool = bool.or(same9,fits8)
  size10:usize = const() {"value":14258}
  same10:bool = compare.eq(n,size10)
  fits10:bool = bool.or(same10,fits9)
  size11:usize = const() {"value":39554}
  same11:bool = compare.eq(n,size11)
  fits11:bool = bool.or(same11,fits10)
  size12:usize = const() {"value":371597}
  same12:bool = compare.eq(n,size12)
  fits12:bool = bool.or(same12,fits11)
  size13:usize = const() {"value":168597}
  same13:bool = compare.eq(n,size13)
  fits13:bool = bool.or(same13,fits12)
  branch fits13 verify(src,dst,tmp) legacy(src,dst,tmp)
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
  word4_0:u64 = const() {"value":1130170393855104071}
  word4_1:u64 = const() {"value":5401058852560593103}
  word4_2:u64 = const() {"value":2649686069096843440}
  word4_3:u64 = const() {"value":14840838309813132513}
  equal4:u64 = call(stamp,word4_0,word4_1,word4_2,word4_3) {"function":"f72"}
  some4:u64 = bit.or(equal4,some3)
  word5_0:u64 = const() {"value":8701513949409406481}
  word5_1:u64 = const() {"value":7389881835946031350}
  word5_2:u64 = const() {"value":14783633169330381798}
  word5_3:u64 = const() {"value":12892930440712566177}
  equal5:u64 = call(stamp,word5_0,word5_1,word5_2,word5_3) {"function":"f72"}
  some5:u64 = bit.or(equal5,some4)
  word6_0:u64 = const() {"value":11094886396368263061}
  word6_1:u64 = const() {"value":15591229846553493037}
  word6_2:u64 = const() {"value":18091626903691230770}
  word6_3:u64 = const() {"value":6025069922422227915}
  equal6:u64 = call(stamp,word6_0,word6_1,word6_2,word6_3) {"function":"f72"}
  some6:u64 = bit.or(equal6,some5)
  word7_0:u64 = const() {"value":7053998645902646975}
  word7_1:u64 = const() {"value":13616644572490408711}
  word7_2:u64 = const() {"value":430880063035748513}
  word7_3:u64 = const() {"value":6671835110305452038}
  equal7:u64 = call(stamp,word7_0,word7_1,word7_2,word7_3) {"function":"f72"}
  some7:u64 = bit.or(equal7,some6)
  word8_0:u64 = const() {"value":12131953891874990474}
  word8_1:u64 = const() {"value":7666692848272724316}
  word8_2:u64 = const() {"value":1097577392422982945}
  word8_3:u64 = const() {"value":17345776842384703163}
  equal8:u64 = call(stamp,word8_0,word8_1,word8_2,word8_3) {"function":"f72"}
  some8:u64 = bit.or(equal8,some7)
  word9_0:u64 = const() {"value":17276744851202918954}
  word9_1:u64 = const() {"value":16770138516200852048}
  word9_2:u64 = const() {"value":15645362072743587043}
  word9_3:u64 = const() {"value":6676735359727335020}
  equal9:u64 = call(stamp,word9_0,word9_1,word9_2,word9_3) {"function":"f72"}
  some9:u64 = bit.or(equal9,some8)
  word10_0:u64 = const() {"value":2497775460422672600}
  word10_1:u64 = const() {"value":8303802991383722826}
  word10_2:u64 = const() {"value":17776794199209688144}
  word10_3:u64 = const() {"value":3935884937200171677}
  equal10:u64 = call(stamp,word10_0,word10_1,word10_2,word10_3) {"function":"f72"}
  some10:u64 = bit.or(equal10,some9)
  word11_0:u64 = const() {"value":1566847816975739633}
  word11_1:u64 = const() {"value":5322080883266878993}
  word11_2:u64 = const() {"value":13316828931646620903}
  word11_3:u64 = const() {"value":14077579921060440101}
  equal11:u64 = call(stamp,word11_0,word11_1,word11_2,word11_3) {"function":"f72"}
  some11:u64 = bit.or(equal11,some10)
  word12_0:u64 = const() {"value":6000056584700230028}
  word12_1:u64 = const() {"value":11333275350110793212}
  word12_2:u64 = const() {"value":16775443758546057191}
  word12_3:u64 = const() {"value":310455109549190763}
  equal12:u64 = call(stamp,word12_0,word12_1,word12_2,word12_3) {"function":"f72"}
  some12:u64 = bit.or(equal12,some11)
  word13_0:u64 = const() {"value":8360593421189808399}
  word13_1:u64 = const() {"value":3479380415285729485}
  word13_2:u64 = const() {"value":17662108708116331508}
  word13_3:u64 = const() {"value":18250945592732721017}
  equal13:u64 = call(stamp,word13_0,word13_1,word13_2,word13_3) {"function":"f72"}
  some13:u64 = bit.or(equal13,some12)
  one:u64 = const() {"value":1}
  known:bool = compare.eq(some13,one)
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
