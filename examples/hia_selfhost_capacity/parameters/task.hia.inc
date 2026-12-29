fn task_command(p:readbuf,d:mutbuf,t:mutbuf,n:usize) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,d:mutbuf,t:mutbuf,n:usize)
  idpos:usize = const() {"value":104}
  offset:usize = const() {"value":112}
  cap:usize = const() {"value":4096}
  minimum:usize = const() {"value":128}
  id:u64 = buffer.load.u64.le(d,idpos)
  five:u64 = const() {"value":5}
  list:bool,count:u64 = call(d,offset,five) {"function":"token"}
  limit:u64 = const() {"value":64}
  rows:bool = compare.le(count,limit)
  lower:bool = compare.ge(n,minimum)
  upper:bool = compare.le(n,cap)
  range:bool = bool.and(lower,upper)
  functions:bool = bool.and(list,rows)
  allowed:bool = bool.and(functions,range)
  branch allowed prefix(p,d,t,n,id,count) reject()
block prefix(src:readbuf,stream:mutbuf,output:mutbuf,size:usize,task:u64,entries:u64)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  start1:usize = const() {"value":29}
  part1:u64 = const() {"value":8368314977197433467}
  part2:u64 = const() {"value":8390050457777304417}
  part3:u64 = const() {"value":8368299583967552367}
  part4:u64 = const() {"value":249685570401}
  _ = buffer.store.u64.le(output,a,part1)
  _ = buffer.store.u64.le(output,b,part2)
  _ = buffer.store.u64.le(output,c,part3)
  _ = buffer.store.u64.le(output,e,part4)
  cursor:usize = call(output,start1,task) {"function":"number"}
  valid:bool = compare.gt(cursor,a)
  branch valid header(src,stream,output,size,entries,cursor) reject()
block header(s:readbuf,r:mutbuf,out:mutbuf,bound:usize,left:u64,pos:usize)
  word:usize = const() {"value":8}
  extent:usize = const() {"value":14}
  next:usize = int.add.checked(pos,word)
  start2:usize = int.add.checked(pos,extent)
  begin:usize = const() {"value":128}
  first:u64 = const() {"value":7598807797348049452}
  second:u64 = const() {"value":100305244221039}
  _ = buffer.store.u64.le(out,pos,first)
  _ = buffer.store.u64.le(out,next,second)
  jump row(s,r,out,bound,left,start2,begin)
block row(p3:readbuf,d3:mutbuf,t3:mutbuf,n3:usize,left3:u64,j3:usize,i3:usize)
  zero3:u64 = const() {"value":0}
  done3:bool = compare.eq(left3,zero3)
  branch done3 end(t3,n3,j3,i3) read(p3,d3,t3,n3,left3,j3,i3)
block read(p4:readbuf,d4:mutbuf,t4:mutbuf,n4:usize,left4:u64,j4:usize,i4:usize)
  five4:u64 = const() {"value":5}
  four4:u64 = const() {"value":4}
  zero4:u64 = const() {"value":0}
  step4:usize = const() {"value":16}
  name4:usize = int.add.checked(i4,step4)
  args4:usize = int.add.checked(name4,step4)
  list4:bool,fields4:u64 = call(d4,i4,five4) {"function":"token"}
  text4:bool,ref4:u64 = call(d4,name4,zero4) {"function":"token"}
  address4:usize = int.cast(ref4) {"mode":"wrap"}
  full4:bool = compare.eq(fields4,four4)
  tags4:bool = bool.and(list4,text4)
  ok4:bool = bool.and(tags4,full4)
  branch ok4 name(p4,d4,t4,n4,left4,j4,args4,address4) reject()
block name(p5:readbuf,d5:mutbuf,t5:mutbuf,n5:usize,left5:u64,j5:usize,i5:usize,ref5:usize)
  one5:usize = const() {"value":1}
  zero5:usize = const() {"value":0}
  open5:u8 = const() {"value":91}
  _ = buffer.store(t5,j5,open5)
  start5:usize = int.add.checked(j5,one5)
  stop5:usize = call(p5,t5,d5,ref5,start5) {"function":"definitions"}
  length5:usize = int.sub.wrap(stop5,start5)
  limit5:usize = const() {"value":130}
  small5:bool = compare.le(length5,limit5)
  nonempty5:bool = compare.gt(stop5,zero5)
  good5:bool = bool.and(small5,nonempty5)
  branch good5 params(p5,d5,t5,n5,left5,stop5,i5) reject()
block params(p6:readbuf,d6:mutbuf,t6:mutbuf,n6:usize,left6:u64,j6:usize,i6:usize)
  names6:bool = const() {"value":true}
  a6:usize,b6:usize = call(d6,t6,i6,j6,names6) {"function":"vector"}
  z6:usize = const() {"value":0}
  ok6:bool = compare.gt(a6,z6)
  branch ok6 returns(p6,d6,t6,n6,left6,b6,a6) reject()
block returns(p7:readbuf,d7:mutbuf,t7:mutbuf,n7:usize,left7:u64,j7:usize,i7:usize)
  names7:bool = const() {"value":false}
  a7:usize,b7:usize = call(d7,t7,i7,j7,names7) {"function":"vector"}
  z7:usize = const() {"value":0}
  ref7:u64 = const() {"value":0}
  source7:bool,ignored7:u64 = call(d7,a7,ref7) {"function":"token"}
  valid7:bool = compare.gt(a7,z7)
  ok7:bool = bool.and(valid7,source7)
  branch ok7 close(p7,d7,t7,n7,left7,b7,a7) reject()
block close(p8:readbuf,d8:mutbuf,t8:mutbuf,n8:usize,left8:u64,j8:usize,i8:usize)
  bracket8:u8 = const() {"value":93}
  comma8:u8 = const() {"value":44}
  one8:u64 = const() {"value":1}
  inc8:usize = const() {"value":1}
  double8:usize = const() {"value":2}
  token8:usize = const() {"value":16}
  last8:bool = compare.eq(left8,one8)
  advance8:usize = select(last8,inc8,double8)
  sep8:usize = int.add.checked(j8,inc8)
  _ = buffer.store(t8,j8,bracket8)
  _ = buffer.store(t8,sep8,comma8)
  next8:usize = int.add.checked(j8,advance8)
  following8:usize = int.add.checked(i8,token8)
  rest8:u64 = int.sub.checked(left8,one8)
  jump row(p8,d8,t8,n8,rest8,next8,following8)
block end(dst:mutbuf,total:usize,at:usize,used:usize)
  exact:bool = compare.eq(used,total)
  branch exact finish(dst,at) reject()
block finish(target:mutbuf,stop:usize)
  bracket:u8 = const() {"value":93}
  brace:u8 = const() {"value":125}
  inc:usize = const() {"value":1}
  last:usize = int.add.checked(stop,inc)
  _ = buffer.store(target,stop,bracket)
  _ = buffer.store(target,last,brace)
  length:usize = int.add.checked(last,inc)
  ret(length)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn vector(d:mutbuf,t:mutbuf,i:usize,j:usize,names:bool) -> (usize,usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,t:mutbuf,i:usize,j:usize,names:bool)
  list:u64 = const() {"value":5}
  max:u64 = const() {"value":64}
  tag:bool,count:u64 = call(d,i,list) {"function":"token"}
  small:bool = compare.le(count,max)
  valid:bool = bool.and(tag,small)
  inc:usize = const() {"value":1}
  step:usize = const() {"value":16}
  begin:usize = int.add.checked(j,inc)
  first:usize = int.add.checked(begin,inc)
  item:usize = int.add.checked(i,step)
  comma:u8 = const() {"value":44}
  open:u8 = const() {"value":91}
  _ = buffer.store(t,j,comma)
  _ = buffer.store(t,begin,open)
  branch valid loop(d,t,item,first,names,count) reject()
block loop(d1:mutbuf,t1:mutbuf,i1:usize,j1:usize,n1:bool,left1:u64)
  zero1:u64 = const() {"value":0}
  end1:bool = compare.eq(left1,zero1)
  branch end1 finish(t1,i1,j1) next(d1,t1,i1,j1,n1,left1)
block next(d2:mutbuf,t2:mutbuf,i2:usize,j2:usize,n2:bool,left2:u64)
  branch n2 named(d2,t2,i2,j2,n2,left2) id(d2,t2,i2,j2,n2,left2)
block named(d3:mutbuf,t3:mutbuf,i3:usize,j3:usize,n3:bool,left3:u64)
  list3:u64 = const() {"value":5}
  pair3:u64 = const() {"value":2}
  src3:u64 = const() {"value":0}
  step3:usize = const() {"value":16}
  second3:usize = int.add.checked(i3,step3)
  third3:usize = int.add.checked(second3,step3)
  arr3:bool,arity3:u64 = call(d3,i3,list3) {"function":"token"}
  ref3:bool,value3:u64 = call(d3,second3,src3) {"function":"token"}
  exact3:bool = compare.eq(arity3,pair3)
  shape3:bool = bool.and(arr3,exact3)
  ok3:bool = bool.and(ref3,shape3)
  branch ok3 id(d3,t3,third3,j3,n3,left3) reject()
block id(d4:mutbuf,t4:mutbuf,i4:usize,j4:usize,n4:bool,left4:u64)
  int4:u64 = const() {"value":2}
  valid4:bool,number4:u64 = call(d4,i4,int4) {"function":"token"}
  stop4:usize = call(t4,j4,number4) {"function":"number"}
  z4:usize = const() {"value":0}
  positive4:bool = compare.gt(stop4,z4)
  good4:bool = bool.and(valid4,positive4)
  branch good4 advance(d4,t4,i4,stop4,n4,left4) reject()
block advance(d5:mutbuf,t5:mutbuf,i5:usize,j5:usize,n5:bool,left5:u64)
  comma5:u8 = const() {"value":44}
  _ = buffer.store(t5,j5,comma5)
  one5:u64 = const() {"value":1}
  inc5:usize = const() {"value":1}
  step5:usize = const() {"value":16}
  last5:bool = compare.eq(left5,one5)
  after5:usize = int.add.checked(j5,inc5)
  next5:usize = select(last5,j5,after5)
  item5:usize = int.add.checked(i5,step5)
  rest5:u64 = int.sub.checked(left5,one5)
  jump loop(d5,t5,item5,next5,n5,rest5)
block finish(dst:mutbuf,used:usize,at:usize)
  close:u8 = const() {"value":93}
  one:usize = const() {"value":1}
  _ = buffer.store(dst,at,close)
  end:usize = int.add.checked(at,one)
  ret(used,end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn token(s:mutbuf,at:usize,kind:u64) -> (bool,u64) effects(read,write,trap) entry(start)
block start(s:mutbuf,at:usize,kind:u64)
  eight:usize = const() {"value":8}
  pos:usize = int.add.checked(at,eight)
  tag:u64 = buffer.load.u64.le(s,at)
  value:u64 = buffer.load.u64.le(s,pos)
  control:usize = const() {"value":56}
  count:u64 = buffer.load.u64.le(s,control)
  base:u64 = const() {"value":64}
  cap:u64 = int.add.checked(count,base)
  end:usize = int.add.checked(pos,eight)
  used:u64 = int.cast(end) {"mode":"wrap"}
  matches:bool = compare.eq(tag,kind)
  fits:bool = compare.le(used,cap)
  ok:bool = bool.and(matches,fits)
  ret(ok,value)
end
fn number(out:mutbuf,at:usize,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(out:mutbuf,at:usize,id:u64)
  none:u64 = const() {"value":0}
  limit:u64 = const() {"value":144}
  low:bool = compare.gt(id,none)
  high:bool = compare.le(id,limit)
  ok:bool = bool.and(low,high)
  branch ok emit(out,at,id) reject()
block emit(dst:mutbuf,pos:usize,n:u64)
  full:u64 = const() {"value":100}
  ten:u64 = const() {"value":10}
  ascii:u64 = const() {"value":48}
  one:usize = const() {"value":1}
  z:usize = const() {"value":0}
  a:u64 = int.div.checked(n,full)
  b:u64 = int.div.checked(n,ten)
  c:u64 = int.rem.checked(b,ten)
  d:u64 = int.rem.checked(n,ten)
  h:u64 = int.add.checked(ascii,a)
  t:u64 = int.add.checked(ascii,c)
  u:u64 = int.add.checked(ascii,d)
  byte1:u8 = int.cast(h) {"mode":"wrap"}
  byte2:u8 = int.cast(t) {"mode":"wrap"}
  byte3:u8 = int.cast(u) {"mode":"wrap"}
  three:bool = compare.ge(n,full)
  two:bool = compare.ge(n,ten)
  step1:usize = select(three,one,z)
  step2:usize = select(two,one,z)
  next1:usize = int.add.checked(pos,step1)
  next2:usize = int.add.checked(next1,step2)
  next3:usize = int.add.checked(next2,one)
  _ = buffer.store(dst,pos,byte1)
  _ = buffer.store(dst,next1,byte2)
  _ = buffer.store(dst,next2,byte3)
  ret(next3)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
