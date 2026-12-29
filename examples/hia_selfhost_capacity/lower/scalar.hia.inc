fn scalar(s:readbuf,o:mutbuf,w:mutbuf,i:usize,j:usize,n:usize,obj:usize,tag:u64,value:u64) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,i:usize,j:usize,n:usize,obj:usize,tag:u64,value:u64)
  zero:u64 = const() {"value":0}
  ref:bool = compare.eq(tag,zero)
  branch ref reference(s,o,w,i,j,obj,value) test(s,o,i,j,n,tag,value)
block reference(s1:readbuf,o1:mutbuf,w1:mutbuf,i1:usize,j1:usize,obj1:usize,v1:u64)
  first:u64 = const() {"value":9223372036854775808}
  issued:bool = compare.eq(v1,first)
  branch issued object(o1,w1,i1,j1,obj1) source(s1,o1,w1,i1,j1,v1,obj1)
block object(o2:mutbuf,w2:mutbuf,i2:usize,j2:usize,obj2:usize)
  at2:usize = const() {"value":65536}
  data:readbuf = borrow.read(w2)
  _ = buffer.copy_range(o2,data,j2,at2,obj2)
  _ = loan.end(data)
  after2:usize = int.add.checked(j2,obj2)
  ret(i2,after2)
block source(s3:readbuf,o3:mutbuf,w3:mutbuf,i3:usize,j3:usize,v3:u64,obj3:usize)
  zero3:usize = const() {"value":0}
  outer3:bool = compare.gt(obj3,zero3)
  base:usize,limit:usize = call(s3,outer3) {"function":"source_range"}
  low:u64 = const() {"value":24}
  cap:u64 = const() {"value":131072}
  minimum:bool = compare.ge(v3,low)
  maximum:bool = compare.le(v3,cap)
  assigned:bool = compare.gt(base,zero3)
  valid:bool = bool.and(minimum,maximum)
  known:bool = bool.and(assigned,valid)
  branch known materialize(s3,o3,w3,i3,j3,v3,base,limit) reject()
block materialize(s4:readbuf,o4:mutbuf,w4:mutbuf,i4:usize,j4:usize,v4:u64,body:usize,stop:usize)
  rel:usize = int.cast(v4) {"mode":"wrap"}
  begin:usize = int.add.checked(body,rel)
  after4:usize = call(s4,o4,w4,begin,j4,stop) {"function":"definitions"}
  ret(i4,after4)
block test(s5:readbuf,o5:mutbuf,i5:usize,j5:usize,n5:usize,k5:u64,v5:u64)
  one5:u64 = const() {"value":1}
  text5:bool = compare.eq(k5,one5)
  branch text5 string(s5,o5,i5,j5,n5,v5) other(o5,i5,j5,k5,v5)
block string(s6:readbuf,o6:mutbuf,i6:usize,j6:usize,n6:usize,v6:u64)
  cap6:usize = const() {"value":128}
  width6:usize = int.cast(v6) {"mode":"wrap"}
  left6:usize = int.sub.checked(n6,i6)
  short6:bool = compare.le(width6,cap6)
  good6:bool = compare.le(width6,left6)
  ok6:bool = bool.and(short6,good6)
  branch ok6 copy(s6,o6,i6,j6,width6) reject()
block copy(s7:readbuf,o7:mutbuf,i7:usize,j7:usize,n7:usize)
  quote7:u8 = const() {"value":34}
  one7:usize = const() {"value":1}
  next:usize = int.add.checked(i7,n7)
  start7:usize = int.add.checked(j7,one7)
  end7:usize = int.add.checked(start7,n7)
  after7:usize = int.add.checked(end7,one7)
  simple:bool = call(s7,i7,next) {"function":"plain"}
  _ = buffer.store(o7,j7,quote7)
  _ = buffer.copy_range(o7,s7,start7,i7,n7)
  _ = buffer.store(o7,end7,quote7)
  branch simple done(next,after7) reject()
block other(o8:mutbuf,i8:usize,j8:usize,k8:u64,v8:u64)
  two:u64 = const() {"value":2}
  number:bool = compare.eq(k8,two)
  branch number decimal(o8,i8,j8,v8) literal(o8,i8,j8,k8,v8)
block decimal(o9:mutbuf,i9:usize,j9:usize,v9:u64)
  after9:usize = call(o9,j9,v9) {"function":"decimal"}
  ret(i9,after9)
block literal(o10:mutbuf,i10:usize,j10:usize,k10:u64,v10:u64)
  three10:u64 = const() {"value":3}
  boolean10:bool = compare.eq(k10,three10)
  after10:usize = call(o10,j10,boolean10,v10) {"function":"literal"}
  ret(i10,after10)
block done(pos:usize,total:usize)
  ret(pos,total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid,invalid)
end
fn literal(o:mutbuf,j:usize,boolean:bool,value:u64) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,j:usize,boolean:bool,value:u64)
  yes:u64 = const() {"value":1702195828}
  no:u64 = const() {"value":435728179558}
  empty:u64 = const() {"value":1819047278}
  one:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  four:usize = const() {"value":4}
  five:usize = const() {"value":5}
  false_value:bool = compare.eq(value,zero)
  true_value:bool = compare.eq(value,one)
  positive:bool = bool.and(boolean,true_value)
  valid:bool = bool.or(false_value,positive)
  choice:u64 = select(true_value,yes,no)
  word:u64 = select(boolean,choice,empty)
  long:bool = bool.and(boolean,false_value)
  bytes:usize = select(long,five,four)
  _ = buffer.store.u64.le(o,j,word)
  after:usize = int.add.checked(j,bytes)
  fail:usize = const() {"value":0}
  size:usize = select(valid,after,fail)
  ret(size)
end
fn decimal(o:mutbuf,at:usize,v:u64) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,at:usize,v:u64)
  jump measure(o,at,v,v)
block measure(o1:mutbuf,i1:usize,q1:u64,n1:u64)
  ten1:u64 = const() {"value":10}
  one1:usize = const() {"value":1}
  after1:usize = int.add.checked(i1,one1)
  next1:u64 = int.div.checked(q1,ten1)
  more1:bool = compare.ge(q1,ten1)
  branch more1 measure(o1,after1,next1,n1) emit(o1,after1,after1,n1)
block emit(o2:mutbuf,i2:usize,end2:usize,n2:u64)
  ten2:u64 = const() {"value":10}
  one2:usize = const() {"value":1}
  base2:u64 = const() {"value":48}
  position:usize = int.sub.checked(i2,one2)
  digit:u64 = int.rem.checked(n2,ten2)
  code:u64 = int.add.checked(base2,digit)
  byte:u8 = int.cast(code) {"mode":"wrap"}
  _ = buffer.store(o2,position,byte)
  next2:u64 = int.div.checked(n2,ten2)
  more2:bool = compare.ge(n2,ten2)
  branch more2 emit(o2,position,end2,next2) done(end2)
block done(length:usize)
  ret(length)
end
fn source_scalar(s:readbuf,o:mutbuf,i:usize,j:usize,n:usize,kind:u64) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,i:usize,j:usize,n:usize,kind:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  empty:usize = const() {"value":0}
  single:usize = const() {"value":1}
  null:bool = compare.eq(kind,zero)
  boolean:bool = compare.eq(kind,one)
  none:bool = compare.eq(n,empty)
  once:bool = compare.eq(n,single)
  literal:bool = bool.and(null,none)
  flag:bool = bool.and(boolean,once)
  branch literal absent(o,j,zero) check(s,o,i,j,n,flag,kind)
block absent(o1:mutbuf,j1:usize,v1:u64)
  no:bool = const() {"value":false}
  end1:usize = call(o1,j1,no,v1) {"function":"literal"}
  ret(end1)
block check(s2:readbuf,o2:mutbuf,i2:usize,j2:usize,n2:usize,flag2:bool,k2:u64)
  branch flag2 truth(s2,o2,i2,j2) number(s2,o2,i2,j2,n2,k2)
block truth(s3:readbuf,o3:mutbuf,i3:usize,j3:usize)
  yes:bool = const() {"value":true}
  bit:u8 = buffer.load(s3,i3)
  value:u64 = int.cast(bit) {"mode":"wrap"}
  end3:usize = call(o3,j3,yes,value) {"function":"literal"}
  ret(end3)
block number(s4:readbuf,o4:mutbuf,i4:usize,j4:usize,n4:usize,k4:u64)
  two4:u64 = const() {"value":2}
  min4:usize = const() {"value":1}
  max4:usize = const() {"value":20}
  integer:bool = compare.eq(k4,two4)
  present:bool = compare.ge(n4,min4)
  short:bool = compare.le(n4,max4)
  extent:bool = bool.and(present,short)
  valid:bool = bool.and(integer,extent)
  bound:usize = int.add.checked(i4,n4)
  branch valid digits(s4,o4,i4,j4,bound) reject()
block digits(s5:readbuf,o5:mutbuf,i5:usize,j5:usize,end5:usize)
  c:u8 = buffer.load(s5,i5)
  first:u8 = const() {"value":48}
  last:u8 = const() {"value":57}
  low:bool = compare.ge(c,first)
  high:bool = compare.le(c,last)
  ok:bool = bool.and(low,high)
  _ = buffer.store(o5,j5,c)
  inc:usize = const() {"value":1}
  pos:usize = int.add.checked(i5,inc)
  dest:usize = int.add.checked(j5,inc)
  branch ok step(s5,o5,pos,dest,end5) reject()
block step(s6:readbuf,o6:mutbuf,i6:usize,j6:usize,end6:usize)
  done:bool = compare.eq(i6,end6)
  branch done finish(j6) digits(s6,o6,i6,j6,end6)
block finish(length:usize)
  ret(length)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn source_range(s:readbuf,outer:bool) -> (usize,usize) effects(read,trap) entry(start)
block start(s:readbuf,outer:bool)
  at:usize = const() {"value":9}
  first:usize = const() {"value":17}
  size:u64 = buffer.load.u64.le(s,at)
  limit:u64 = const() {"value":131072}
  n:usize = buffer.len(s)
  valid:bool = compare.le(size,limit)
  branch valid choose(s,outer,n,first,size) reject()
block choose(s1:readbuf,mode1:bool,n1:usize,base1:usize,size1:u64)
  length1:usize = int.cast(size1) {"mode":"wrap"}
  after1:usize = int.add.checked(base1,length1)
  jump1:usize = const() {"value":80}
  next1:usize = int.add.checked(after1,jump1)
  enough:bool = compare.le(next1,n1)
  branch enough check(s1,mode1,n1,base1,after1,next1) reject()
block check(s2:readbuf,mode2:bool,n2:usize,base2:usize,end2:usize,next2:usize)
  width:u64 = const() {"value":64}
  tag:u64 = buffer.load.u64.le(s2,end2)
  eight:usize = const() {"value":8}
  off:usize = int.sub.checked(next2,eight)
  bytes:u64 = buffer.load.u64.le(s2,off)
  bound:u64 = const() {"value":131072}
  small:bool = compare.le(bytes,bound)
  exact:bool = compare.eq(tag,width)
  ok:bool = bool.and(small,exact)
  branch ok compute(mode2,n2,base2,end2,next2,bytes) reject()
block compute(mode3:bool,n3:usize,base3:usize,end3:usize,next3:usize,size3:u64)
  length3:usize = int.cast(size3) {"mode":"wrap"}
  after3:usize = int.add.checked(next3,length3)
  available:bool = compare.le(after3,n3)
  pos:usize = select(mode3,next3,base3)
  stop:usize = select(mode3,after3,end3)
  branch available finish(pos,stop) reject()
block finish(origin:usize,last:usize)
  ret(origin,last)
block reject()
  zero:usize = const() {"value":0}
  ret(zero,zero)
end
