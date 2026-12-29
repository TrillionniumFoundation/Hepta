fn partial(r:mutbuf,n:u32,t:mutbuf,serial:u64,slots:u64,id:u64) -> (usize) effects(read,write,trap) entry(start)
block start(r:mutbuf,n:u32,t:mutbuf,serial:u64,slots:u64,id:u64)
  bytes:u64 = int.cast(n) {"mode":"wrap"}
  min:u64 = const() {"value":128}
  max:u64 = const() {"value":16384}
  lower:bool = compare.ge(bytes,min)
  upper:bool = compare.le(bytes,max)
  range:bool = bool.and(lower,upper)
  branch range header(r,t,serial,slots,id,bytes) reject()
block header(s1:mutbuf,t1:mutbuf,a1:u64,b1:u64,q1:u64,n1:u64)
  mark:u64 = const() {"value":3544406910205774152}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  four:u64 = const() {"value":4}
  head:u32 = const() {"value":64}
  width:u64 = const() {"value":64}
  payload:u64 = int.sub.checked(n1,width)
  h1:bool = call(s1,head,mark,four,zero,one,a1,b1,q1,payload) {"function":"matches"}
  branch h1 fields(s1,t1,n1) reject()
block fields(s2:mutbuf,t2:mutbuf,n2:u64)
  p1:usize = const() {"value":64}
  p2:usize = const() {"value":80}
  p3:usize = const() {"value":96}
  p4:usize = const() {"value":112}
  list:u64 = const() {"value":5}
  num:u64 = const() {"value":2}
  tag1:bool,count1:u64 = call(s2,p1,list) {"function":"token"}
  tag2:bool,value2:u64 = call(s2,p2,num) {"function":"token"}
  tag3:bool,base:u64 = call(s2,p3,num) {"function":"token"}
  tag4:bool,count4:u64 = call(s2,p4,list) {"function":"token"}
  three:u64 = const() {"value":3}
  kind:u64 = const() {"value":4}
  limit:u64 = const() {"value":64}
  shape:bool = compare.eq(count1,three)
  mode:bool = compare.eq(value2,kind)
  bounded:bool = compare.le(count4,limit)
  list_ok:bool = bool.and(tag1,shape)
  code_ok:bool = bool.and(tag2,mode)
  prefix_ok:bool = bool.and(list_ok,code_ok)
  keys_ok:bool = bool.and(tag4,bounded)
  tail_ok:bool = bool.and(tag3,keys_ok)
  valid:bool = bool.and(prefix_ok,tail_ok)
  branch valid prefix(s2,t2,n2,base,count4) reject()
block prefix(s3:mutbuf,t3:mutbuf,n3:u64,base3:u64,k3:u64)
  off1:usize = const() {"value":0}
  off2:usize = const() {"value":8}
  off3:usize = const() {"value":16}
  prefix1:u64 = const() {"value":8080084601045721723}
  prefix2:u64 = const() {"value":3180223452513858145}
  prefix3:u64 = const() {"value":16363367772021282}
  _ = buffer.store.u64.le(t3,off1,prefix1)
  _ = buffer.store.u64.le(t3,off2,prefix2)
  _ = buffer.store.u64.le(t3,off3,prefix3)
  position:usize = const() {"value":23}
  end:usize = call(t3,position,base3) {"function":"number"}
  issued:bool = compare.gt(end,off1)
  branch issued keys(s3,t3,n3,k3,end) reject()
block keys(s4:mutbuf,t4:mutbuf,n4:u64,k4:u64,pos4:usize)
  part1:u64 = const() {"value":7019269490406400556}
  part2:u64 = const() {"value":6573604420695255404}
  eight:usize = const() {"value":8}
  mid:usize = int.add.checked(pos4,eight)
  after:usize = int.add.checked(mid,eight)
  _ = buffer.store.u64.le(t4,pos4,part1)
  _ = buffer.store.u64.le(t4,mid,part2)
  begin:usize = const() {"value":128}
  extent:usize = int.cast(n4) {"mode":"wrap"}
  first:bool = const() {"value":true}
  raw:readbuf = borrow.read(s4)
  result:usize = call(raw,t4,begin,after,k4,extent,first) {"function":"field_names"}
  _ = loan.end(raw)
  ret(result)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn field_names(s:readbuf,t:mutbuf,i:usize,j:usize,n:u64,bound:usize,new:bool) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,t:mutbuf,i:usize,j:usize,n:u64,bound:usize,new:bool)
  jump step(s,t,i,j,n,bound,new)
block step(s1:readbuf,t1:mutbuf,i1:usize,j1:usize,n1:u64,b1:usize,first1:bool)
  z1:u64 = const() {"value":0}
  done1:bool = compare.eq(n1,z1)
  branch done1 end(t1,j1,i1,b1) read(s1,t1,i1,j1,n1,b1,first1)
block read(s2:readbuf,t2:mutbuf,i2:usize,j2:usize,n2:u64,b2:usize,first2:bool)
  h:usize = const() {"value":16}
  start2:usize = int.add.checked(i2,h)
  valid:bool = compare.le(start2,b2)
  branch valid key(s2,t2,i2,j2,n2,b2,first2,start2) reject()
block key(s3:readbuf,t3:mutbuf,i3:usize,j3:usize,n3:u64,b3:usize,first3:bool,start3:usize)
  text:u64 = const() {"value":1}
  count:u64 = call(s3,i3,text) {"function":"lookup"}
  size:usize = int.cast(count) {"mode":"wrap"}
  room:usize = int.sub.checked(b3,start3)
  max:usize = const() {"value":128}
  zero:usize = const() {"value":0}
  low:bool = compare.gt(size,zero)
  high:bool = compare.le(size,max)
  fits:bool = compare.le(size,room)
  range:bool = bool.and(low,high)
  ok:bool = bool.and(range,fits)
  branch ok check(s3,t3,start3,j3,n3,b3,first3,size) reject()
block check(s4:readbuf,t4:mutbuf,i4:usize,j4:usize,n4:u64,b4:usize,first4:bool,size4:usize)
  next4:usize = int.add.checked(i4,size4)
  pass:bool = call(s4,i4,next4) {"function":"plain"}
  branch pass write(s4,t4,i4,j4,n4,b4,first4,size4,next4) reject()
block write(s5:readbuf,t5:mutbuf,i5:usize,j5:usize,n5:u64,b5:usize,first5:bool,size5:usize,next5:usize)
  quote:u8 = const() {"value":34}
  comma:u8 = const() {"value":44}
  empty:usize = const() {"value":0}
  inc:usize = const() {"value":1}
  step:usize = select(first5,empty,inc)
  left:usize = int.add.checked(j5,step)
  pos:usize = int.add.checked(left,inc)
  right:usize = int.add.checked(pos,size5)
  after:usize = int.add.checked(right,inc)
  _ = buffer.store(t5,j5,comma)
  _ = buffer.store(t5,left,quote)
  _ = buffer.copy_range(t5,s5,pos,i5,size5)
  _ = buffer.store(t5,right,quote)
  one:u64 = const() {"value":1}
  no:bool = const() {"value":false}
  rest:u64 = int.sub.checked(n5,one)
  jump step(s5,t5,next5,after,rest,b5,no)
block end(out:mutbuf,at:usize,stop:usize,len:usize)
  exact:bool = compare.eq(stop,len)
  branch exact finish(out,at) reject()
block finish(dst:mutbuf,index:usize)
  close:u64 = const() {"value":32093}
  _ = buffer.store.u64.le(dst,index,close)
  two:usize = const() {"value":2}
  total:usize = int.add.checked(index,two)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
