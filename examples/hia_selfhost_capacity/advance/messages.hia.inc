fn matches(s:mutbuf,n:u32,magic:u64,action:u64,error:u64,phase:u64,serial:u64,slots:u64,request:u64,tail:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,magic:u64,action:u64,error:u64,phase:u64,serial:u64,slots:u64,request:u64,tail:u64)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  d:usize = const() {"value":24}
  e:usize = const() {"value":32}
  f:usize = const() {"value":40}
  g:usize = const() {"value":48}
  h:usize = const() {"value":56}
  word1:u64 = buffer.load.u64.le(s,a)
  word2:u64 = buffer.load.u64.le(s,b)
  word3:u64 = buffer.load.u64.le(s,c)
  word4:u64 = buffer.load.u64.le(s,d)
  word5:u64 = buffer.load.u64.le(s,e)
  word6:u64 = buffer.load.u64.le(s,f)
  word7:u64 = buffer.load.u64.le(s,g)
  word8:u64 = buffer.load.u64.le(s,h)
  valid1:bool = compare.eq(word1,magic)
  valid2:bool = compare.eq(word2,action)
  valid3:bool = compare.eq(word3,error)
  valid4:bool = compare.eq(word4,phase)
  valid5:bool = compare.eq(word5,serial)
  valid6:bool = compare.eq(word6,slots)
  valid7:bool = compare.eq(word7,request)
  valid8:bool = compare.eq(word8,tail)
  pair1:bool = bool.and(valid1,valid2)
  pair2:bool = bool.and(valid3,valid4)
  pair3:bool = bool.and(valid5,valid6)
  pair4:bool = bool.and(valid7,valid8)
  upper:bool = bool.and(pair1,pair2)
  lower:bool = bool.and(pair3,pair4)
  ok:bool = bool.and(upper,lower)
  width:u32 = const() {"value":64}
  exact:bool = compare.eq(n,width)
  full:bool = bool.and(ok,exact)
  ret(full)
end
fn stream(s:mutbuf,n:u32,marker:u64,kind:u64,serial:u64,slots:u64,id:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,marker:u64,kind:u64,serial:u64,slots:u64,id:u64)
  width:u32 = const() {"value":112}
  head:u32 = const() {"value":64}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  bytes:u64 = const() {"value":48}
  fields:bool = call(s,head,marker,kind,zero,one,serial,slots,id,bytes) {"function":"matches"}
  exact:bool = compare.eq(n,width)
  valid:bool = bool.and(fields,exact)
  at1:usize = const() {"value":64}
  at2:usize = const() {"value":80}
  at3:usize = const() {"value":96}
  list:u64 = const() {"value":5}
  num:u64 = const() {"value":2}
  ok1:bool,items:u64 = call(s,at1,list) {"function":"token"}
  ok2:bool,code:u64 = call(s,at2,num) {"function":"token"}
  ok3:bool,address:u64 = call(s,at3,zero) {"function":"token"}
  two:bool = compare.eq(items,num)
  same:bool = compare.eq(code,kind)
  lower:bool = compare.ge(address,bytes)
  pair:bool = bool.and(ok1,two)
  command:bool = bool.and(ok2,same)
  ref:bool = bool.and(ok3,lower)
  first:bool = bool.and(valid,pair)
  last:bool = bool.and(command,ref)
  ok:bool = bool.and(first,last)
  ret(ok)
end
fn select_name(p:readbuf,t:mutbuf,r:mutbuf) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,t:mutbuf,r:mutbuf)
  offset:usize = const() {"value":104}
  reference:u64 = buffer.load.u64.le(r,offset)
  index:usize = int.cast(reference) {"mode":"wrap"}
  object:u64 = const() {"value":6}
  bytes:u64 = call(p,index,object) {"function":"lookup"}
  capacity:usize = buffer.len(p)
  header:usize = const() {"value":16}
  body:usize = int.add.wrap(index,header)
  left:usize = int.sub.wrap(capacity,body)
  size:usize = int.cast(bytes) {"mode":"wrap"}
  small:bool = compare.le(size,left)
  step:usize = const() {"value":8}
  large:bool = compare.ge(size,step)
  both:bool = bool.and(small,large)
  index_ok:bool = compare.le(index,capacity)
  body_ok:bool = compare.le(body,capacity)
  inside:bool = bool.and(index_ok,body_ok)
  valid:bool = bool.and(inside,both)
  branch valid begin(p,t,body,size,step) reject()
block begin(raw:readbuf,dst:mutbuf,at:usize,width:usize,skip:usize)
  first:usize = int.add.checked(at,skip)
  stop:usize = int.add.checked(at,width)
  jump key(raw,dst,first,stop)
block key(s1:readbuf,t1:mutbuf,i1:usize,end1:usize)
  avail1:usize = int.sub.checked(end1,i1)
  min1:usize = const() {"value":32}
  room:bool = compare.ge(avail1,min1)
  branch room field(s1,t1,i1,end1,avail1) reject()
block field(s2:readbuf,t2:mutbuf,i2:usize,end2:usize,avail2:usize)
  text:u64 = const() {"value":4}
  len:u64 = call(s2,i2,text) {"function":"lookup"}
  count2:usize = int.cast(len) {"mode":"wrap"}
  pair2:usize = const() {"value":32}
  limit2:usize = int.sub.checked(avail2,pair2)
  safe:bool = compare.le(count2,limit2)
  delta:usize = const() {"value":16}
  key_at:usize = int.add.checked(i2,delta)
  branch safe value(s2,t2,key_at,count2,end2) reject()
block value(s3:readbuf,t3:mutbuf,i3:usize,n3:usize,end3:usize)
  width3:usize = const() {"value":4}
  mask:u64 = const() {"value":4294967295}
  name:u64 = const() {"value":1701667182}
  key_word:u64 = buffer.load.u64.le(s3,i3)
  chars:u64 = bit.and(key_word,mask)
  match1:bool = compare.eq(chars,name)
  match2:bool = compare.eq(n3,width3)
  selected:bool = bool.and(match1,match2)
  item:usize = int.add.checked(i3,n3)
  eight:usize = const() {"value":8}
  head:usize = const() {"value":16}
  len_at:usize = int.add.checked(item,eight)
  value_at:usize = int.add.checked(item,head)
  length:u64 = buffer.load.u64.le(s3,len_at)
  span:usize = int.cast(length) {"mode":"wrap"}
  available:usize = int.sub.checked(end3,value_at)
  fits:bool = compare.le(span,available)
  branch fits advance(s3,t3,item,value_at,span,end3,selected) reject()
block advance(s4:readbuf,t4:mutbuf,i4:usize,pos4:usize,n4:usize,end4:usize,found4:bool)
  next4:usize = int.add.checked(pos4,n4)
  branch found4 check(s4,t4,i4,pos4,n4) key(s4,t4,next4,end4)
block check(s5:readbuf,t5:mutbuf,i5:usize,pos5:usize,n5:usize)
  four5:u64 = const() {"value":4}
  tag:u64 = buffer.load.u64.le(s5,i5)
  string:bool = compare.eq(tag,four5)
  cap5:usize = const() {"value":128}
  zero5:usize = const() {"value":0}
  ok5:bool = compare.le(n5,cap5)
  positive:bool = compare.gt(n5,zero5)
  range5:bool = bool.and(ok5,positive)
  allowed:bool = bool.and(string,range5)
  branch allowed write(s5,t5,pos5,n5) reject()
block write(src:readbuf,message:mutbuf,pos:usize,n:usize)
  z:usize = const() {"value":0}
  a:usize = const() {"value":8}
  b:usize = const() {"value":16}
  magic:u64 = const() {"value":3544429999949957448}
  digits:u64 = int.cast(n) {"mode":"wrap"}
  _ = buffer.store.u64.le(message,z,magic)
  _ = buffer.store.u64.le(message,a,digits)
  _ = buffer.copy_range(message,src,b,pos,n)
  total:usize = int.add.checked(n,b)
  ret(total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
