fn uunpack(p:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,w:mutbuf)
  end:usize = buffer.len(p)
  c_1_:usize = const() {"value":81}
  fits:bool = compare.ge(end,c_1_)
  branch fits header(p,o,w,end) reject()
block header(p1:readbuf,o1:mutbuf,w1:mutbuf,end1:usize)
  c_1_1:usize = const() {"value":0}
  mode1:u8 = buffer.load(p1,c_1_1)
  c_2_1:u8 = const() {"value":70}
  function1:bool = compare.eq(mode1,c_2_1)
  c_3_1:u8 = const() {"value":80}
  program1:bool = compare.eq(mode1,c_3_1)
  choice1:bool = bool.or(function1,program1)
  c_4_1:usize = const() {"value":1}
  word1:u64 = buffer.load.u64.le(p1,c_4_1)
  c_5_1:u64 = const() {"value":3544424446725015880}
  magic1:bool = compare.eq(word1,c_5_1)
  valid1:bool = bool.and(choice1,magic1)
  c_6_1:usize = const() {"value":16384}
  c_7_1:u64 = const() {"value":0}
  _ = buffer.store.u64.le(w1,c_6_1,c_7_1)
  c_8_1:usize = const() {"value":16392}
  _ = buffer.store.u64.le(w1,c_8_1,c_7_1)
  c_9_1:usize = const() {"value":16400}
  _ = buffer.store.u64.le(w1,c_9_1,c_7_1)
  c_10_1:usize = const() {"value":16408}
  c_11_1:u64 = const() {"value":65536}
  _ = buffer.store.u64.le(w1,c_10_1,c_11_1)
  begin1:usize = const() {"value":9}
  branch valid1 step(p1,o1,w1,begin1,end1,program1) reject()
block step(p2:readbuf,o2:mutbuf,w2:mutbuf,i2:usize,end2:usize,program2:bool)
  c_1_2:usize = const() {"value":8}
  at2:usize = int.add.checked(i2,c_1_2)
  header2:bool = compare.le(at2,end2)
  branch header2 measure(p2,o2,w2,i2,at2,end2,program2) reject()
block measure(p3:readbuf,o3:mutbuf,w3:mutbuf,i3:usize,at3:usize,end3:usize,program3:bool)
  extent3:u64 = buffer.load.u64.le(p3,i3)
  size3:usize = int.cast(extent3) {"mode":"wrap"}
  room3:usize = int.sub.checked(end3,at3)
  c_1_3:usize = const() {"value":131072}
  small3:bool = compare.le(size3,c_1_3)
  enough3:bool = compare.le(size3,room3)
  c_2_3:usize = const() {"value":0}
  nonempty3:bool = compare.gt(size3,c_2_3)
  ok_tmp0_3:bool = bool.and(small3,enough3)
  ok3:bool = bool.and(ok_tmp0_3,nonempty3)
  branch ok3 frame(p3,o3,w3,i3,at3,end3,program3,size3) reject()
block frame(p4:readbuf,o4:mutbuf,w4:mutbuf,i4:usize,at4:usize,end4:usize,program4:bool,size4:usize)
  next4:usize = int.add.checked(at4,size4)
  last4:bool = compare.eq(next4,end4)
  branch last4 outer(p4,o4,w4,i4,end4,program4) other(p4,o4,w4,i4,at4,end4,program4,size4,next4)
block other(p5:readbuf,o5:mutbuf,w5:mutbuf,i5:usize,at5:usize,end5:usize,program5:bool,size5:usize,next5:usize)
  c_1_5:usize = const() {"value":64}
  full5:bool = compare.ge(size5,c_1_5)
  branch full5 classify(p5,o5,w5,i5,at5,end5,program5,size5,next5) step(p5,o5,w5,next5,end5,program5)
block classify(p6:readbuf,o6:mutbuf,w6:mutbuf,i6:usize,at6:usize,end6:usize,program6:bool,size6:usize,next6:usize)
  magic6:u64 = buffer.load.u64.le(p6,at6)
  c_1_6:u64 = const() {"value":3544421178322012488}
  helper6:bool = compare.eq(magic6,c_1_6)
  c_2_6:u64 = const() {"value":3544406910205774152}
  function6:bool = compare.eq(magic6,c_2_6)
  c_3_6:usize = const() {"value":8}
  action_at6:usize = int.add.checked(at6,c_3_6)
  action6:u64 = buffer.load.u64.le(p6,action_at6)
  c_4_6:u64 = const() {"value":0}
  final6:bool = compare.eq(action6,c_4_6)
  payload6:bool = bool.or(helper6,function6)
  wanted6:bool = bool.and(final6,payload6)
  branch wanted6 materialize(p6,o6,w6,i6,end6,program6,next6,helper6) step(p6,o6,w6,next6,end6,program6)
block materialize(p7:readbuf,o7:mutbuf,w7:mutbuf,i7:usize,end7:usize,program7:bool,next7:usize,helper7:bool)
  size7:usize = call(p7,o7,w7,i7,next7,helper7) {"function":"umaterialize"}
  c_1_7:usize = const() {"value":0}
  nonempty7:bool = compare.gt(size7,c_1_7)
  branch nonempty7 cache(p7,o7,w7,end7,program7,next7,size7,helper7) reject()
block cache(p8:readbuf,o8:mutbuf,w8:mutbuf,end8:usize,program8:bool,next8:usize,size8:usize,helper8:bool)
  ok8:bool = call(o8,w8,size8,helper8) {"function":"ucache"}
  branch ok8 step(p8,o8,w8,next8,end8,program8) reject()
block outer(p9:readbuf,o9:mutbuf,w9:mutbuf,i9:usize,end9:usize,program9:bool)
  c_1_9:u64 = const() {"value":3544415732219595080}
  first9:usize,last9:usize = call(p9,i9,c_1_9) {"function":"upayload"}
  c_2_9:usize = const() {"value":16384}
  count9:u64 = buffer.load.u64.le(w9,c_2_9)
  c_3_9:usize = const() {"value":16392}
  helpers9:u64 = buffer.load.u64.le(w9,c_3_9)
  c_4_9:usize = const() {"value":56}
  req_at9:usize = int.add.checked(i9,c_4_9)
  request9:u64 = buffer.load.u64.le(p9,req_at9)
  done9:bool = compare.eq(last9,end9)
  complete9:bool = compare.eq(request9,count9)
  c_5_9:u64 = const() {"value":0}
  some9:bool = compare.gt(count9,c_5_9)
  c_6_9:usize = const() {"value":0}
  defined9:bool = compare.gt(first9,c_6_9)
  valid_tmp0_9:bool = bool.and(done9,complete9)
  valid_tmp1_9:bool = bool.and(valid_tmp0_9,some9)
  valid9:bool = bool.and(valid_tmp1_9,defined9)
  total9:u64 = int.add.checked(count9,helpers9)
  branch valid9 decode(p9,o9,w9,first9,last9,program9,total9) reject()
block decode(p10:readbuf,o10:mutbuf,w10:mutbuf,i10:usize,end10:usize,program10:bool,total10:u64)
  mode10:usize = const() {"value":1}
  length10:usize = call(p10,o10,w10,i10,end10,mode10) {"function":"udecode"}
  c_1_10:usize = const() {"value":16400}
  used10:u64 = buffer.load.u64.le(w10,c_1_10)
  c_2_10:usize = const() {"value":0}
  some10:bool = compare.gt(length10,c_2_10)
  c_3_10:usize = const() {"value":65536}
  fits10:bool = compare.le(length10,c_3_10)
  all10:bool = compare.eq(used10,total10)
  ok_tmp0_10:bool = bool.and(some10,fits10)
  ok10:bool = bool.and(ok_tmp0_10,all10)
  branch ok10 choose(o10,w10,program10,length10) reject()
block choose(o11:mutbuf,w11:mutbuf,program11:bool,length11:usize)
  branch program11 done(length11) first(o11,w11)
block first(o12:mutbuf,w12:mutbuf)
  c_1_12:usize = const() {"value":16424}
  bytes12:u64 = buffer.load.u64.le(w12,c_1_12)
  size12:usize = int.cast(bytes12) {"mode":"wrap"}
  raw_w12:readbuf = borrow.read(w12)
  c_2_12:usize = const() {"value":0}
  c_3_12:usize = const() {"value":65536}
  _ = buffer.copy_range(o12,raw_w12,c_2_12,c_3_12,size12)
  _ = loan.end(raw_w12)
  jump done(size12)
block done(i13:usize)
  result13:u32 = int.cast(i13) {"mode":"wrap"}
  ret(result13)
block reject()
  invalid14:u32 = const() {"value":4294967295}
  ret(invalid14)
end
fn umaterialize(p:readbuf,o:mutbuf,w:mutbuf,i:usize,end:usize,helper:bool) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,w:mutbuf,i:usize,end:usize,helper:bool)
  branch helper helper(p,o,i,end) function(p,o,w,i,end)
block function(p1:readbuf,o1:mutbuf,w1:mutbuf,i1:usize,end1:usize)
  c_1_1:u64 = const() {"value":3544406910205774152}
  first1:usize,last1:usize = call(p1,i1,c_1_1) {"function":"upayload"}
  c_2_1:usize = const() {"value":0}
  some1:bool = compare.gt(first1,c_2_1)
  end_ok1:bool = compare.eq(last1,end1)
  valid1:bool = bool.and(some1,end_ok1)
  branch valid1 read(p1,o1,w1,first1,last1) reject()
block read(p2:readbuf,o2:mutbuf,w2:mutbuf,i2:usize,end2:usize)
  zero2:usize = const() {"value":0}
  size2:usize = call(p2,o2,w2,i2,end2,zero2) {"function":"udecode"}
  ret(size2)
block helper(p3:readbuf,o3:mutbuf,i3:usize,end3:usize)
  bytes3:u64 = buffer.load.u64.le(p3,i3)
  c_1_3:u64 = const() {"value":65536}
  fits3:bool = compare.le(bytes3,c_1_3)
  c_2_3:u64 = const() {"value":100}
  valid3:bool = compare.ge(bytes3,c_2_3)
  ok3:bool = bool.and(fits3,valid3)
  branch ok3 check(p3,o3,i3,end3,bytes3) reject()
block check(p4:readbuf,o4:mutbuf,i4:usize,end4:usize,bytes4:u64)
  c_1_4:usize = const() {"value":40}
  payload_at4:usize = int.add.checked(i4,c_1_4)
  length4:u64 = buffer.load.u64.le(p4,payload_at4)
  c_2_4:u64 = const() {"value":64}
  payload4:u64 = int.sub.checked(bytes4,c_2_4)
  extent4:bool = compare.eq(length4,payload4)
  c_3_4:usize = const() {"value":72}
  start_04:usize = int.add.checked(i4,c_3_4)
  word_04:u64 = buffer.load.u64.le(p4,start_04)
  c_4_4:u64 = const() {"value":8243118303831663227}
  is_04:bool = compare.eq(word_04,c_4_4)
  c_5_4:usize = const() {"value":80}
  start_84:usize = int.add.checked(i4,c_5_4)
  word_84:u64 = buffer.load.u64.le(p4,start_84)
  c_6_4:u64 = const() {"value":16777215}
  prefix4:u64 = bit.and(word_84,c_6_4)
  c_7_4:u64 = const() {"value":8075810}
  is_84:bool = compare.eq(prefix4,c_7_4)
  c_8_4:usize = const() {"value":1}
  stop_14:usize = int.sub.checked(end4,c_8_4)
  close_14:u8 = buffer.load(p4,stop_14)
  c_9_4:u8 = const() {"value":125}
  term_14:bool = compare.eq(close_14,c_9_4)
  c_10_4:usize = const() {"value":2}
  stop_24:usize = int.sub.checked(end4,c_10_4)
  close_24:u8 = buffer.load(p4,stop_24)
  term_24:bool = compare.eq(close_24,c_9_4)
  c_11_4:usize = const() {"value":82}
  begin4:usize = int.add.checked(i4,c_11_4)
  size4:usize = int.sub.checked(stop_14,begin4)
  ok_tmp0_4:bool = bool.and(extent4,is_04)
  ok_tmp1_4:bool = bool.and(ok_tmp0_4,is_84)
  ok_tmp2_4:bool = bool.and(ok_tmp1_4,term_14)
  ok4:bool = bool.and(ok_tmp2_4,term_24)
  branch ok4 write(p4,o4,begin4,size4) reject()
block write(p5:readbuf,o5:mutbuf,i5:usize,size5:usize)
  c_1_5:usize = const() {"value":0}
  _ = buffer.copy_range(o5,p5,c_1_5,i5,size5)
  ret(size5)
block reject()
  invalid6:usize = const() {"value":0}
  ret(invalid6)
end
fn ucache(o:mutbuf,w:mutbuf,size:usize,helper:bool) -> (bool) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf,size:usize,helper:bool)
  a1_pos:usize = const() {"value":16392}
  a0_pos:usize = const() {"value":16384}
  at:usize = select(helper,a1_pos,a0_pos)
  index:u64 = buffer.load.u64.le(w,at)
  c_1_:usize = const() {"value":16408}
  start:u64 = buffer.load.u64.le(w,c_1_)
  bytes:u64 = int.cast(size) {"mode":"wrap"}
  end:u64 = int.add.checked(start,bytes)
  c_2_:u64 = const() {"value":64}
  room:bool = compare.lt(index,c_2_)
  c_3_:u64 = const() {"value":131072}
  fits:bool = compare.le(end,c_3_)
  ok:bool = bool.and(room,fits)
  branch ok save(o,w,size,helper,at,index,start,bytes,end) reject()
block save(o1:mutbuf,w1:mutbuf,size1:usize,helper1:bool,at1:usize,index1:u64,start1:u64,bytes1:u64,end1:u64)
  dst1:usize = int.cast(start1) {"mode":"wrap"}
  raw_o1:readbuf = borrow.read(o1)
  c_1_1:usize = const() {"value":0}
  _ = buffer.copy_range(w1,raw_o1,dst1,c_1_1,size1)
  _ = loan.end(raw_o1)
  c_2_1:u64 = const() {"value":1}
  next1:u64 = int.add.checked(index1,c_2_1)
  _ = buffer.store.u64.le(w1,at1,next1)
  c_3_1:usize = const() {"value":16408}
  _ = buffer.store.u64.le(w1,c_3_1,end1)
  c_4_1:u64 = const() {"value":17440}
  c_5_1:u64 = const() {"value":16416}
  base1:u64 = select(helper1,c_4_1,c_5_1)
  c_6_1:u64 = const() {"value":16}
  stride1:u64 = int.mul.checked(index1,c_6_1)
  key1:u64 = int.add.checked(base1,stride1)
  slot1:usize = int.cast(key1) {"mode":"wrap"}
  _ = buffer.store.u64.le(w1,slot1,start1)
  c_7_1:usize = const() {"value":8}
  second1:usize = int.add.checked(slot1,c_7_1)
  _ = buffer.store.u64.le(w1,second1,bytes1)
  c_8_1:bool = const() {"value":true}
  ret(c_8_1)
block reject()
  invalid2:bool = const() {"value":false}
  ret(invalid2)
end
fn uhandle(o:mutbuf,w:mutbuf,j:usize,id:u64,mode:usize) -> (usize) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf,j:usize,id:u64,mode:usize)
  c_1_:usize = const() {"value":16384}
  functions:u64 = buffer.load.u64.le(w,c_1_)
  c_2_:usize = const() {"value":16392}
  helpers:u64 = buffer.load.u64.le(w,c_2_)
  c_3_:usize = const() {"value":16400}
  next:u64 = buffer.load.u64.le(w,c_3_)
  total:u64 = int.add.checked(functions,helpers)
  c_4_:usize = const() {"value":1}
  outer:bool = compare.eq(mode,c_4_)
  available:bool = compare.lt(next,total)
  ok:bool = bool.and(outer,available)
  branch ok pick(o,w,j,id,functions,next) reject()
block pick(o1:mutbuf,w1:mutbuf,j1:usize,id1:u64,functions1:u64,next1:u64)
  user1:bool = compare.lt(next1,functions1)
  branch user1 user(o1,w1,j1,id1,next1) helper(o1,w1,j1,id1,functions1,next1)
block user(o2:mutbuf,w2:mutbuf,j2:usize,id2:u64,next2:u64)
  c_1_2:u64 = const() {"value":9223372036854775808}
  expected2:u64 = int.add.checked(next2,c_1_2)
  c_2_2:u64 = const() {"value":16}
  stride2:u64 = int.mul.checked(next2,c_2_2)
  c_3_2:u64 = const() {"value":16416}
  slot2:u64 = int.add.checked(stride2,c_3_2)
  ok2:bool = compare.eq(id2,expected2)
  branch ok2 load(o2,w2,j2,next2,slot2) reject()
block helper(o3:mutbuf,w3:mutbuf,j3:usize,id3:u64,functions3:u64,next3:u64)
  index3:u64 = int.sub.checked(next3,functions3)
  c_1_3:u64 = const() {"value":9223372036854776832}
  expected3:u64 = int.add.checked(index3,c_1_3)
  c_2_3:u64 = const() {"value":16}
  stride3:u64 = int.mul.checked(index3,c_2_3)
  c_3_3:u64 = const() {"value":17440}
  slot3:u64 = int.add.checked(stride3,c_3_3)
  ok3:bool = compare.eq(id3,expected3)
  branch ok3 load(o3,w3,j3,next3,slot3) reject()
block load(o4:mutbuf,w4:mutbuf,j4:usize,next4:u64,slot4:u64)
  at4:usize = int.cast(slot4) {"mode":"wrap"}
  offset4:u64 = buffer.load.u64.le(w4,at4)
  start4:usize = int.cast(offset4) {"mode":"wrap"}
  c_1_4:usize = const() {"value":8}
  field4:usize = int.add.checked(at4,c_1_4)
  bytes4:u64 = buffer.load.u64.le(w4,field4)
  size4:usize = int.cast(bytes4) {"mode":"wrap"}
  end4:usize = int.add.checked(j4,size4)
  c_2_4:usize = const() {"value":64512}
  fits4:bool = compare.le(end4,c_2_4)
  branch fits4 write(o4,w4,j4,next4,start4,size4,end4) reject()
block write(o5:mutbuf,w5:mutbuf,j5:usize,next5:u64,start5:usize,size5:usize,end5:usize)
  raw_w5:readbuf = borrow.read(w5)
  _ = buffer.copy_range(o5,raw_w5,j5,start5,size5)
  _ = loan.end(raw_w5)
  c_1_5:u64 = const() {"value":1}
  used5:u64 = int.add.checked(next5,c_1_5)
  c_2_5:usize = const() {"value":16400}
  _ = buffer.store.u64.le(w5,c_2_5,used5)
  ret(end5)
block reject()
  invalid6:usize = const() {"value":0}
  ret(invalid6)
end
fn upayload(s:readbuf,start:usize,magic:u64) -> (usize,usize) effects(read,trap) entry(begin)
block begin(s:readbuf,start:usize,magic:u64)
  low:usize = const() {"value":9}
  min:u64 = const() {"value":80}
  ordinary:u64 = const() {"value":65536}
  combined:u64 = const() {"value":131008}
  function_tag:u64 = const() {"value":3544406910205774152}
  function_stream:bool = compare.eq(magic,function_tag)
  max:u64 = select(function_stream,combined,ordinary)
  size:u64 = buffer.load.u64.le(s,start)
  assigned:bool = compare.gt(start,low)
  small:bool = compare.le(size,max)
  enough:bool = compare.ge(size,min)
  range:bool = bool.and(small,enough)
  valid:bool = bool.and(range,assigned)
  branch valid check(s,start,magic,size) reject()
block check(raw:readbuf,at:usize,mark:u64,bytes:u64)
  eight:usize = const() {"value":8}
  sixteen:usize = const() {"value":16}
  head:u64 = const() {"value":64}
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  a:usize = int.add.checked(at,eight)
  b:usize = int.add.checked(a,eight)
  c:usize = int.add.checked(b,eight)
  d:usize = int.add.checked(c,eight)
  f:usize = int.add.checked(d,sixteen)
  g:usize = int.add.checked(f,eight)
  h:usize = int.add.checked(g,eight)
  pos:usize = int.add.checked(h,eight)
  size1:u64 = int.sub.checked(bytes,head)
  size2:usize = int.cast(size1) {"mode":"wrap"}
  end:usize = int.add.checked(pos,size2)
  tag:u64 = buffer.load.u64.le(raw,a)
  action:u64 = buffer.load.u64.le(raw,b)
  sequence:u64 = buffer.load.u64.le(raw,c)
  final:u64 = buffer.load.u64.le(raw,d)
  request:u64 = buffer.load.u64.le(raw,g)
  payload:u64 = buffer.load.u64.le(raw,h)
  ok1:bool = compare.eq(tag,mark)
  ok2:bool = compare.eq(action,zero)
  ok3:bool = compare.eq(sequence,zero)
  ok4:bool = compare.eq(final,one)
  ok5:bool = compare.gt(request,zero)
  ok6:bool = compare.eq(payload,size1)
  pair1:bool = bool.and(ok1,ok2)
  pair2:bool = bool.and(ok3,ok4)
  pair3:bool = bool.and(ok5,ok6)
  both:bool = bool.and(pair1,pair2)
  ok:bool = bool.and(both,pair3)
  branch ok done(pos,end) reject()
block done(left:usize,right:usize)
  ret(left,right)
block reject()
  empty:usize = const() {"value":0}
  ret(empty,empty)
end
fn udecode(s:readbuf,o:mutbuf,w:mutbuf,start:usize,n:usize,object:usize) -> (usize) effects(read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,start:usize,n:usize,object:usize)
  z:usize = const() {"value":0}
  jump step(s,o,w,start,z,z,n,object)
block step(s1:readbuf,o1:mutbuf,w1:mutbuf,i1:usize,j1:usize,a1:usize,n1:usize,v1:usize)
  width1:usize = const() {"value":16}
  cap1:usize = const() {"value":64512}
  end1:usize = int.add.checked(i1,width1)
  fits1:bool = compare.le(end1,n1)
  room1:bool = compare.lt(j1,cap1)
  valid1:bool = bool.and(fits1,room1)
  branch valid1 read(s1,o1,w1,i1,j1,a1,n1,v1,end1) reject()
block read(s2:readbuf,o2:mutbuf,w2:mutbuf,i2:usize,j2:usize,a2:usize,n2:usize,v2:usize,end2:usize)
  eight2:usize = const() {"value":8}
  index2:usize = int.add.checked(i2,eight2)
  tag2:u64 = buffer.load.u64.le(s2,i2)
  val2:u64 = buffer.load.u64.le(s2,index2)
  five2:u64 = const() {"value":5}
  nested2:bool = compare.ge(tag2,five2)
  branch nested2 container(s2,o2,w2,end2,j2,a2,n2,v2,tag2,val2) scalar(s2,o2,w2,end2,j2,a2,n2,v2,tag2,val2)
block scalar(s3:readbuf,o3:mutbuf,w3:mutbuf,i3:usize,j3:usize,a3:usize,n3:usize,v3:usize,tag3:u64,val3:u64)
  next3:usize,after3:usize = call(s3,o3,w3,i3,j3,n3,v3,tag3,val3) {"function":"uscalar"}
  ok3:bool = compare.gt(after3,j3)
  branch ok3 after(s3,o3,w3,next3,after3,a3,n3,v3) reject()
block container(s4:readbuf,o4:mutbuf,w4:mutbuf,i4:usize,j4:usize,a4:usize,n4:usize,v4:usize,tag4:u64,val4:u64)
  six4:u64 = const() {"value":6}
  array4:bool = compare.lt(tag4,six4)
  known4:bool = compare.le(tag4,six4)
  depth4:usize = const() {"value":2048}
  shallow4:bool = compare.lt(a4,depth4)
  limit4:u64 = const() {"value":4096}
  low4:bool = compare.le(val4,limit4)
  range4:bool = bool.and(known4,shallow4)
  ok4:bool = bool.and(range4,low4)
  branch ok4 open(s4,o4,w4,i4,j4,a4,n4,v4,tag4,val4,array4) reject()
block open(s5:readbuf,o5:mutbuf,w5:mutbuf,i5:usize,j5:usize,a5:usize,n5:usize,v5:usize,tag5:u64,val5:u64,list5:bool)
  z5:u64 = const() {"value":0}
  one5:usize = const() {"value":1}
  eight5:usize = const() {"value":8}
  step5:usize = const() {"value":16}
  left5:u8 = const() {"value":91}
  brace5:u8 = const() {"value":123}
  open5:u8 = select(list5,left5,brace5)
  _ = buffer.store(o5,j5,open5)
  double5:u64 = int.add.checked(val5,val5)
  count5:u64 = select(list5,val5,double5)
  at5:usize = int.add.checked(a5,eight5)
  top5:usize = int.add.checked(a5,step5)
  dest5:usize = int.add.checked(j5,one5)
  _ = buffer.store.u64.le(w5,a5,count5)
  _ = buffer.store.u64.le(w5,at5,tag5)
  empty5:bool = compare.eq(count5,z5)
  branch empty5 close(s5,o5,w5,i5,dest5,a5,n5,v5,list5) step(s5,o5,w5,i5,dest5,top5,n5,v5)
block after(s6:readbuf,o6:mutbuf,w6:mutbuf,i6:usize,j6:usize,a6:usize,n6:usize,v6:usize)
  floor6:usize = const() {"value":0}
  final6:bool = compare.eq(a6,floor6)
  branch final6 root(i6,j6,n6) top(s6,o6,w6,i6,j6,a6,n6,v6)
block top(s7:readbuf,o7:mutbuf,w7:mutbuf,i7:usize,j7:usize,a7:usize,n7:usize,v7:usize)
  delta7:usize = const() {"value":16}
  half7:usize = const() {"value":8}
  parent7:usize = int.sub.checked(a7,delta7)
  flag7:usize = int.sub.checked(a7,half7)
  count7:u64 = buffer.load.u64.le(w7,parent7)
  tag7:u64 = buffer.load.u64.le(w7,flag7)
  step7:u64 = const() {"value":1}
  zero7:u64 = const() {"value":0}
  five7:u64 = const() {"value":5}
  list7:bool = compare.eq(tag7,five7)
  left7:u64 = int.sub.checked(count7,step7)
  _ = buffer.store.u64.le(w7,parent7,left7)
  end7:bool = compare.eq(left7,zero7)
  branch end7 close(s7,o7,w7,i7,j7,parent7,n7,v7,list7) next(s7,o7,w7,i7,j7,a7,n7,v7,list7,left7)
block next(s8:readbuf,o8:mutbuf,w8:mutbuf,i8:usize,j8:usize,a8:usize,n8:usize,v8:usize,list8:bool,left8:u64)
  one8:u64 = const() {"value":1}
  colon8:u8 = const() {"value":58}
  comma8:u8 = const() {"value":44}
  parity8:u64 = bit.and(left8,one8)
  odd8:bool = compare.eq(parity8,one8)
  dict8:bool = bool.not(list8)
  key8:bool = bool.and(odd8,dict8)
  char8:u8 = select(key8,colon8,comma8)
  _ = buffer.store(o8,j8,char8)
  inc8:usize = const() {"value":1}
  after8:usize = int.add.checked(j8,inc8)
  jump step(s8,o8,w8,i8,after8,a8,n8,v8)
block close(s9:readbuf,o9:mutbuf,w9:mutbuf,i9:usize,j9:usize,a9:usize,n9:usize,v9:usize,list9:bool)
  right9:u8 = const() {"value":93}
  brace9:u8 = const() {"value":125}
  stop9:u8 = select(list9,right9,brace9)
  _ = buffer.store(o9,j9,stop9)
  inc9:usize = const() {"value":1}
  after9:usize = int.add.checked(j9,inc9)
  jump after(s9,o9,w9,i9,after9,a9,n9,v9)
block root(index:usize,result:usize,bound:usize)
  complete:bool = compare.eq(index,bound)
  branch complete done(result) reject()
block done(length:usize)
  ret(length)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid)
end
fn uscalar(s:readbuf,o:mutbuf,w:mutbuf,i:usize,j:usize,n:usize,obj:usize,tag:u64,value:u64) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,o:mutbuf,w:mutbuf,i:usize,j:usize,n:usize,obj:usize,tag:u64,value:u64)
  zero:u64 = const() {"value":0}
  ref:bool = compare.eq(tag,zero)
  branch ref reference(s,o,w,i,j,obj,value) test(s,o,i,j,n,tag,value)
block reference(s1:readbuf,o1:mutbuf,w1:mutbuf,i1:usize,j1:usize,obj1:usize,v1:u64)
  first:u64 = const() {"value":9223372036854775808}
  issued:bool = compare.ge(v1,first)
  branch issued object(o1,w1,i1,j1,obj1,v1) source(s1,o1,w1,i1,j1,v1,obj1)
block object(o2:mutbuf,w2:mutbuf,i2:usize,j2:usize,obj2:usize,v2:u64)
  after2:usize = call(o2,w2,j2,v2,obj2) {"function":"uhandle"}
  ret(i2,after2)
block source(s3:readbuf,o3:mutbuf,w3:mutbuf,i3:usize,j3:usize,v3:u64,obj3:usize)
  zero3:usize = const() {"value":0}
  outer3:bool = compare.gt(obj3,zero3)
  base:usize,limit:usize = call(s3,outer3) {"function":"usource_range"}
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
  after4:usize = call(s4,o4,w4,begin,j4,stop) {"function":"udefinitions"}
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
  simple:bool = call(s7,i7,next) {"function":"uplain"}
  _ = buffer.store(o7,j7,quote7)
  _ = buffer.copy_range(o7,s7,start7,i7,n7)
  _ = buffer.store(o7,end7,quote7)
  branch simple done(next,after7) reject()
block other(o8:mutbuf,i8:usize,j8:usize,k8:u64,v8:u64)
  two:u64 = const() {"value":2}
  number:bool = compare.eq(k8,two)
  branch number decimal(o8,i8,j8,v8) literal(o8,i8,j8,k8,v8)
block decimal(o9:mutbuf,i9:usize,j9:usize,v9:u64)
  after9:usize = call(o9,j9,v9) {"function":"udecimal"}
  ret(i9,after9)
block literal(o10:mutbuf,i10:usize,j10:usize,k10:u64,v10:u64)
  three10:u64 = const() {"value":3}
  boolean10:bool = compare.eq(k10,three10)
  after10:usize = call(o10,j10,boolean10,v10) {"function":"uliteral"}
  ret(i10,after10)
block done(pos:usize,total:usize)
  ret(pos,total)
block reject()
  invalid:usize = const() {"value":0}
  ret(invalid,invalid)
end
fn uliteral(o:mutbuf,j:usize,boolean:bool,value:u64) -> (usize) effects(read,write,trap) entry(start)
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
fn udecimal(o:mutbuf,at:usize,v:u64) -> (usize) effects(read,write,trap) entry(start)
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
fn usource_scalar(s:readbuf,o:mutbuf,i:usize,j:usize,n:usize,kind:u64) -> (usize) effects(read,write,trap) entry(start)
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
  end1:usize = call(o1,j1,no,v1) {"function":"uliteral"}
  ret(end1)
block check(s2:readbuf,o2:mutbuf,i2:usize,j2:usize,n2:usize,flag2:bool,k2:u64)
  branch flag2 truth(s2,o2,i2,j2) number(s2,o2,i2,j2,n2,k2)
block truth(s3:readbuf,o3:mutbuf,i3:usize,j3:usize)
  yes:bool = const() {"value":true}
  bit:u8 = buffer.load(s3,i3)
  value:u64 = int.cast(bit) {"mode":"wrap"}
  end3:usize = call(o3,j3,yes,value) {"function":"uliteral"}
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
fn usource_range(s:readbuf,outer:bool) -> (usize,usize) effects(read,trap) entry(start)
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
fn udefinitions(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize,n:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize,n:usize)
  base:usize = const() {"value":4096}
  jump visit(s,o,w,start,prefix,base,n)
block visit(s1:readbuf,o1:mutbuf,w1:mutbuf,p1:usize,j1:usize,sp1:usize,end1:usize)
  enough1:bool = compare.le(p1,end1)
  remaining1:usize = int.sub.wrap(end1,p1)
  header1:usize = const() {"value":16}
  room1:bool = compare.ge(remaining1,header1)
  limit1:usize = const() {"value":64512}
  space1:bool = compare.lt(j1,limit1)
  input1:bool = bool.and(enough1,room1)
  valid1:bool = bool.and(input1,space1)
  branch valid1 read(s1,o1,w1,p1,j1,sp1,end1) reject()
block read(s2:readbuf,o2:mutbuf,w2:mutbuf,p2:usize,j2:usize,sp2:usize,end2:usize)
  off2:usize = const() {"value":8}
  h2:usize = const() {"value":16}
  at2:usize = int.add.checked(p2,off2)
  data2:usize = int.add.checked(p2,h2)
  tag2:u64 = buffer.load.u64.le(s2,p2)
  extent2:u64 = buffer.load.u64.le(s2,at2)
  size2:usize = int.cast(extent2) {"mode":"wrap"}
  avail2:usize = int.sub.checked(end2,data2)
  fits2:bool = compare.le(size2,avail2)
  branch fits2 node(s2,o2,w2,data2,j2,sp2,tag2,size2) reject()
block node(s3:readbuf,o3:mutbuf,w3:mutbuf,p3:usize,j3:usize,sp3:usize,tag3:u64,n3:usize)
  str3:u64 = const() {"value":4}
  text3:bool = compare.eq(tag3,str3)
  stop3:usize = int.add.checked(p3,n3)
  branch text3 string(s3,o3,w3,p3,j3,sp3,stop3,n3) classify(s3,o3,w3,p3,j3,sp3,stop3,n3,tag3)
block classify(src:readbuf,out:mutbuf,work:mutbuf,pos:usize,to:usize,top:usize,last:usize,len:usize,kind:u64)
  head:u64 = const() {"value":4}
  simple:bool = compare.lt(kind,head)
  branch simple simple(src,out,work,pos,to,top,last,len,kind) container(src,out,work,pos,to,top,last,len,kind)
block simple(raw:readbuf,dst:mutbuf,mem:mutbuf,at:usize,start_at:usize,depth:usize,stop:usize,bytes:usize,code:u64)
  result_at:usize = call(raw,dst,at,start_at,bytes,code) {"function":"usource_scalar"}
  valid:bool = compare.gt(result_at,start_at)
  branch valid after(raw,dst,mem,stop,result_at,depth) reject()
block string(s4:readbuf,o4:mutbuf,w4:mutbuf,p4:usize,j4:usize,sp4:usize,stop4:usize,n4:usize)
  max4:usize = const() {"value":128}
  small4:bool = compare.le(n4,max4)
  branch small4 copy(s4,o4,w4,p4,j4,sp4,stop4,n4) reject()
block copy(s5:readbuf,o5:mutbuf,w5:mutbuf,p5:usize,j5:usize,sp5:usize,stop5:usize,n5:usize)
  quote5:u8 = const() {"value":34}
  one5:usize = const() {"value":1}
  begin5:usize = int.add.checked(j5,one5)
  last5:usize = int.add.checked(begin5,n5)
  next5:usize = int.add.checked(last5,one5)
  simple5:bool = call(s5,p5,stop5) {"function":"uplain"}
  _ = buffer.store(o5,j5,quote5)
  _ = buffer.copy_range(o5,s5,begin5,p5,n5)
  _ = buffer.store(o5,last5,quote5)
  branch simple5 after(s5,o5,w5,stop5,next5,sp5) reject()
block container(s6:readbuf,o6:mutbuf,w6:mutbuf,p6:usize,j6:usize,sp6:usize,stop6:usize,n6:usize,tag6:u64)
  array6:u64 = const() {"value":5}
  object6:u64 = const() {"value":6}
  list6:bool = compare.eq(tag6,array6)
  map6:bool = compare.eq(tag6,object6)
  known6:bool = bool.or(list6,map6)
  cap6:usize = const() {"value":6144}
  depth6:bool = compare.lt(sp6,cap6)
  h6:usize = const() {"value":8}
  head6:bool = compare.ge(n6,h6)
  bounded6:bool = bool.and(depth6,head6)
  good6:bool = bool.and(known6,bounded6)
  branch good6 push(s6,o6,w6,p6,j6,sp6,stop6,tag6,list6) reject()
block push(s7:readbuf,o7:mutbuf,w7:mutbuf,p7:usize,j7:usize,sp7:usize,stop7:usize,tag7:u64,list7:bool)
  left7:u8 = const() {"value":91}
  brace7:u8 = const() {"value":123}
  open7:u8 = select(list7,left7,brace7)
  one7:usize = const() {"value":1}
  eight7:usize = const() {"value":8}
  step7:usize = const() {"value":16}
  at7:usize = int.add.checked(sp7,eight7)
  next7:usize = int.add.checked(sp7,step7)
  dest7:usize = int.add.checked(j7,one7)
  child7:usize = int.add.checked(p7,eight7)
  end7:u64 = int.cast(stop7) {"mode":"wrap"}
  _ = buffer.store.u64.le(w7,sp7,end7)
  _ = buffer.store.u64.le(w7,at7,tag7)
  _ = buffer.store(o7,j7,open7)
  empty7:bool = compare.eq(child7,stop7)
  branch empty7 close(s7,o7,w7,stop7,dest7,sp7,list7) visit(s7,o7,w7,child7,dest7,next7,stop7)
block after(s8:readbuf,o8:mutbuf,w8:mutbuf,p8:usize,j8:usize,sp8:usize)
  floor8:usize = const() {"value":4096}
  final8:bool = compare.eq(sp8,floor8)
  branch final8 done(j8) top(s8,o8,w8,p8,j8,sp8)
block top(s9:readbuf,o9:mutbuf,w9:mutbuf,p9:usize,j9:usize,sp9:usize)
  step9:usize = const() {"value":16}
  eight9:usize = const() {"value":8}
  before9:usize = int.sub.checked(sp9,step9)
  flag9:usize = int.sub.checked(sp9,eight9)
  bound9:u64 = buffer.load.u64.le(w9,before9)
  stop9:usize = int.cast(bound9) {"mode":"wrap"}
  mode9:u64 = buffer.load.u64.le(w9,flag9)
  end9:bool = compare.eq(stop9,p9)
  array9:u64 = const() {"value":5}
  list9:bool = compare.eq(mode9,array9)
  branch end9 close(s9,o9,w9,p9,j9,before9,list9) next(s9,o9,w9,p9,j9,sp9,stop9,flag9,mode9,list9)
block next(s10:readbuf,o10:mutbuf,w10:mutbuf,p10:usize,j10:usize,sp10:usize,stop10:usize,flag10:usize,mode10:u64,list10:bool)
  colon10:u8 = const() {"value":58}
  comma10:u8 = const() {"value":44}
  key10:u64 = const() {"value":6}
  value10:u64 = const() {"value":7}
  afterkey10:bool = compare.eq(mode10,key10)
  switched10:u64 = select(afterkey10,value10,key10)
  new10:u64 = select(list10,mode10,switched10)
  sep10:u8 = select(afterkey10,colon10,comma10)
  _ = buffer.store.u64.le(w10,flag10,new10)
  _ = buffer.store(o10,j10,sep10)
  one10:usize = const() {"value":1}
  dest10:usize = int.add.checked(j10,one10)
  jump visit(s10,o10,w10,p10,dest10,sp10,stop10)
block close(s11:readbuf,o11:mutbuf,w11:mutbuf,p11:usize,j11:usize,sp11:usize,list11:bool)
  right11:u8 = const() {"value":93}
  brace11:u8 = const() {"value":125}
  char11:u8 = select(list11,right11,brace11)
  _ = buffer.store(o11,j11,char11)
  one11:usize = const() {"value":1}
  dest11:usize = int.add.checked(j11,one11)
  jump after(s11,o11,w11,p11,dest11,sp11)
block done(result:usize)
  ret(result)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn uplain(src:readbuf,first:usize,last:usize) -> (bool) effects(read,write,trap) entry(init)
block init(src:readbuf,first:usize,last:usize)
  jump start(src,first,last)
block start(s:readbuf,at:usize,stop:usize)
  done:bool = compare.eq(at,stop)
  branch done accept() test(s,at,stop)
block test(data:readbuf,pos:usize,end:usize)
  c:u8 = buffer.load(data,pos)
  low:u8 = const() {"value":32}
  high:u8 = const() {"value":126}
  quote:u8 = const() {"value":34}
  slash:u8 = const() {"value":92}
  a:bool = compare.ge(c,low)
  b:bool = compare.le(c,high)
  d:bool = compare.ne(c,quote)
  e:bool = compare.ne(c,slash)
  printable:bool = bool.and(a,b)
  safe:bool = bool.and(d,e)
  ok:bool = bool.and(printable,safe)
  one:usize = const() {"value":1}
  next:usize = int.add.checked(pos,one)
  branch ok start(data,next,end) reject()
block accept()
  yes:bool = const() {"value":true}
  ret(yes)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
fn qorigin_extent(s_0:readbuf,pos_0:usize,limit_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,pos_0:usize,limit_0:usize)
  lower_0:bool = compare.le(pos_0,limit_0)
  remaining_0:usize = int.sub.wrap(limit_0,pos_0)
  literal1_0:usize = const() {"value":16}
  room_0:bool = compare.ge(remaining_0,literal1_0)
  ok_0:bool = bool.and(lower_0,room_0)
  branch ok_0 measure(s_0,pos_0,remaining_0) reject()
block measure(s_1:readbuf,pos_1:usize,left_1:usize)
  literal2_1:usize = const() {"value":8}
  at_1:usize = int.add.checked(pos_1,literal2_1)
  extent_1:u64 = buffer.load.u64.le(s_1,at_1)
  size_1:usize = int.cast(extent_1) {"mode":"wrap"}
  literal3_1:usize = const() {"value":16}
  allowed_1:usize = int.sub.checked(left_1,literal3_1)
  fits_1:bool = compare.le(size_1,allowed_1)
  branch fits_1 done(pos_1,size_1) reject()
block done(pos_2:usize,size_2:usize)
  literal4_2:usize = const() {"value":16}
  start_2:usize = int.add.checked(pos_2,literal4_2)
  stop_2:usize = int.add.checked(start_2,size_2)
  ret(stop_2)
block reject()
  literal5_3:usize = const() {"value":0}
  ret(literal5_3)
end
fn qorigin_find(s_0:readbuf,ref_0:usize) -> (bool,usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,ref_0:usize)
  n_0:usize = buffer.len(s_0)
  end_0:usize = call(s_0,ref_0,n_0) {"function":"qorigin_extent"}
  literal6_0:u64 = const() {"value":6}
  kind_0:u64 = call(s_0,ref_0,literal6_0) {"function":"qlookup"}
  literal7_0:u64 = const() {"value":8}
  minimum_0:bool = compare.ge(kind_0,literal7_0)
  within_0:bool = compare.gt(end_0,ref_0)
  valid_0:bool = bool.and(minimum_0,within_0)
  branch valid_0 begin(s_0,ref_0,end_0) reject()
block begin(s_1:readbuf,ref_1:usize,end_1:usize)
  literal8_1:usize = const() {"value":16}
  at_1:usize = int.add.checked(ref_1,literal8_1)
  count_1:u64 = buffer.load.u64.le(s_1,at_1)
  literal9_1:u64 = const() {"value":6}
  lower_1:bool = compare.ge(count_1,literal9_1)
  literal10_1:u64 = const() {"value":7}
  upper_1:bool = compare.le(count_1,literal10_1)
  valid_1:bool = bool.and(lower_1,upper_1)
  literal11_1:usize = const() {"value":8}
  first_1:usize = int.add.checked(at_1,literal11_1)
  literal12_1:usize = const() {"value":0}
  branch valid_1 loop(s_1,first_1,end_1,count_1,literal12_1) reject()
block loop(s_2:readbuf,i_2:usize,stop_2:usize,left_2:u64,found_2:usize)
  literal13_2:u64 = const() {"value":0}
  done_2:bool = compare.eq(left_2,literal13_2)
  branch done_2 finish(i_2,stop_2,found_2) name(s_2,i_2,stop_2,left_2,found_2)
block name(s_3:readbuf,i_3:usize,stop_3:usize,left_3:u64,found_3:usize)
  field_3:usize = call(s_3,i_3,stop_3) {"function":"qorigin_extent"}
  literal14_3:u64 = const() {"value":4}
  name_3:u64 = call(s_3,i_3,literal14_3) {"function":"qlookup"}
  good_3:bool = compare.gt(field_3,i_3)
  literal15_3:u64 = const() {"value":128}
  small_3:bool = compare.le(name_3,literal15_3)
  ok_3:bool = bool.and(good_3,small_3)
  branch ok_3 entry(s_3,i_3,field_3,stop_3,left_3,found_3,name_3) reject()
block entry(s_4:readbuf,i_4:usize,pos_4:usize,stop_4:usize,left_4:u64,found_4:usize,length_4:u64)
  next_4:usize = call(s_4,pos_4,stop_4) {"function":"qorigin_extent"}
  valid_4:bool = compare.gt(next_4,pos_4)
  branch valid_4 test(s_4,i_4,pos_4,stop_4,left_4,found_4,length_4,next_4) reject()
block test(s_5:readbuf,i_5:usize,pos_5:usize,stop_5:usize,left_5:u64,found_5:usize,length_5:u64,next_5:usize)
  literal16_5:u64 = const() {"value":1}
  rest_5:u64 = int.sub.checked(left_5,literal16_5)
  literal17_5:u64 = const() {"value":12}
  exact_5:bool = compare.eq(length_5,literal17_5)
  branch exact_5 key(s_5,i_5,pos_5,stop_5,rest_5,found_5,next_5) loop(s_5,next_5,stop_5,rest_5,found_5)
block key(s_6:readbuf,i_6:usize,pos_6:usize,stop_6:usize,rest_6:u64,found_6:usize,next_6:usize)
  literal18_6:usize = const() {"value":16}
  begin_6:usize = int.add.checked(i_6,literal18_6)
  literal19_6:usize = const() {"value":20}
  at_6:usize = int.add.checked(i_6,literal19_6)
  head_6:u64 = buffer.load.u64.le(s_6,begin_6)
  tail_6:u64 = buffer.load.u64.le(s_6,at_6)
  literal20_6:u64 = const() {"value":7809081716759618930}
  first_6:bool = compare.eq(head_6,literal20_6)
  literal21_6:u64 = const() {"value":8317692692987342450}
  last_6:bool = compare.eq(tail_6,literal21_6)
  exact_6:bool = bool.and(first_6,last_6)
  literal22_6:usize = const() {"value":0}
  known_6:bool = compare.ne(found_6,literal22_6)
  duplicate_6:bool = bool.and(exact_6,known_6)
  current_6:usize = select(exact_6,pos_6,found_6)
  branch duplicate_6 reject() loop(s_6,next_6,stop_6,rest_6,current_6)
block finish(i_7:usize,stop_7:usize,found_7:usize)
  complete_7:bool = compare.eq(i_7,stop_7)
  ret(complete_7,found_7)
block reject()
  literal23_8:bool = const() {"value":false}
  literal24_8:usize = const() {"value":0}
  ret(literal23_8,literal24_8)
end
fn qorigin_annotation(s_0:readbuf,d_0:mutbuf,stack_0:mutbuf,pos_0:usize,index_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,stack_0:mutbuf,pos_0:usize,index_0:usize)
  n_0:usize = buffer.len(s_0)
  end_0:usize = call(s_0,pos_0,n_0) {"function":"qorigin_extent"}
  literal25_0:u64 = const() {"value":5}
  kind_0:u64 = call(s_0,pos_0,literal25_0) {"function":"qlookup"}
  literal26_0:u64 = const() {"value":8}
  minimum_0:bool = compare.ge(kind_0,literal26_0)
  within_0:bool = compare.gt(end_0,pos_0)
  valid_0:bool = bool.and(minimum_0,within_0)
  branch valid_0 begin(s_0,d_0,stack_0,pos_0,index_0,end_0) reject()
block begin(s_1:readbuf,d_1:mutbuf,stack_1:mutbuf,pos_1:usize,index_1:usize,end_1:usize)
  literal27_1:usize = const() {"value":16}
  at_1:usize = int.add.checked(pos_1,literal27_1)
  count_1:u64 = buffer.load.u64.le(s_1,at_1)
  literal28_1:u64 = const() {"value":64}
  fits_1:bool = compare.le(count_1,literal28_1)
  literal29_1:usize = const() {"value":8}
  first_1:usize = int.add.checked(at_1,literal29_1)
  literal30_1:u64 = const() {"value":7958552634295722540}
  _ = buffer.store.u64.le(d_1,index_1,literal30_1)
  position31_1:usize = int.add.checked(index_1,literal29_1)
  literal32_1:u64 = const() {"value":4189037521326271583}
  _ = buffer.store.u64.le(d_1,position31_1,literal32_1)
  position33_1:usize = int.add.checked(index_1,literal27_1)
  literal34_1:u64 = const() {"value":91}
  _ = buffer.store.u64.le(d_1,position33_1,literal34_1)
  literal35_1:usize = const() {"value":17}
  start_1:usize = int.add.checked(index_1,literal35_1)
  branch fits_1 loop(s_1,d_1,stack_1,first_1,start_1,end_1,count_1) reject()
block loop(s_2:readbuf,d_2:mutbuf,stack_2:mutbuf,i_2:usize,j_2:usize,stop_2:usize,left_2:u64)
  literal36_2:u64 = const() {"value":0}
  done_2:bool = compare.eq(left_2,literal36_2)
  literal37_2:usize = const() {"value":64512}
  room_2:bool = compare.lt(j_2,literal37_2)
  branch room_2 test(s_2,d_2,stack_2,i_2,j_2,stop_2,left_2,done_2) reject()
block test(s_3:readbuf,d_3:mutbuf,stack_3:mutbuf,i_3:usize,j_3:usize,stop_3:usize,left_3:u64,done_3:bool)
  branch done_3 finish(d_3,i_3,j_3,stop_3) probe(s_3,d_3,stack_3,i_3,j_3,stop_3,left_3)
block probe(s_4:readbuf,d_4:mutbuf,stack_4:mutbuf,i_4:usize,j_4:usize,stop_4:usize,left_4:u64)
  next_4:usize = call(s_4,i_4,stop_4) {"function":"qorigin_extent"}
  good_4:bool = compare.gt(next_4,i_4)
  branch good_4 choose(s_4,d_4,stack_4,i_4,j_4,stop_4,left_4,next_4) reject()
block choose(s_5:readbuf,d_5:mutbuf,stack_5:mutbuf,i_5:usize,j_5:usize,stop_5:usize,left_5:u64,next_5:usize)
  kind_5:u64 = buffer.load.u64.le(s_5,i_5)
  literal38_5:u64 = const() {"value":0}
  null_5:bool = compare.eq(kind_5,literal38_5)
  branch null_5 empty(s_5,d_5,stack_5,i_5,j_5,stop_5,left_5,next_5) object(s_5,d_5,stack_5,i_5,j_5,stop_5,left_5,next_5,kind_5)
block empty(s_6:readbuf,d_6:mutbuf,stack_6:mutbuf,i_6:usize,j_6:usize,stop_6:usize,left_6:u64,next_6:usize)
  literal39_6:usize = const() {"value":16}
  exact_6:usize = int.add.checked(i_6,literal39_6)
  simple_6:bool = compare.eq(exact_6,next_6)
  literal40_6:u64 = const() {"value":1819047278}
  _ = buffer.store.u64.le(d_6,j_6,literal40_6)
  literal41_6:usize = const() {"value":4}
  after_6:usize = int.add.checked(j_6,literal41_6)
  branch simple_6 advance(s_6,d_6,stack_6,after_6,stop_6,left_6,next_6) reject()
block object(s_7:readbuf,d_7:mutbuf,stack_7:mutbuf,i_7:usize,j_7:usize,stop_7:usize,left_7:u64,next_7:usize,kind_7:u64)
  literal42_7:u64 = const() {"value":6}
  map_7:bool = compare.eq(kind_7,literal42_7)
  after_7:usize = call(s_7,d_7,stack_7,i_7,j_7) {"function":"qdefinitions"}
  emitted_7:bool = compare.gt(after_7,j_7)
  ok_7:bool = bool.and(emitted_7,map_7)
  branch ok_7 advance(s_7,d_7,stack_7,after_7,stop_7,left_7,next_7) reject()
block advance(s_8:readbuf,d_8:mutbuf,stack_8:mutbuf,after_8:usize,stop_8:usize,left_8:u64,next_8:usize)
  literal43_8:u64 = const() {"value":1}
  rest_8:u64 = int.sub.checked(left_8,literal43_8)
  literal44_8:u64 = const() {"value":0}
  more_8:bool = compare.ne(rest_8,literal44_8)
  literal45_8:u8 = const() {"value":44}
  _ = buffer.store(d_8,after_8,literal45_8)
  literal46_8:usize = const() {"value":1}
  plus_8:usize = int.add.checked(after_8,literal46_8)
  j_8:usize = select(more_8,plus_8,after_8)
  jump loop(s_8,d_8,stack_8,next_8,j_8,stop_8,rest_8)
block finish(d_9:mutbuf,i_9:usize,j_9:usize,stop_9:usize)
  complete_9:bool = compare.eq(i_9,stop_9)
  literal47_9:u64 = const() {"value":32093}
  _ = buffer.store.u64.le(d_9,j_9,literal47_9)
  literal48_9:usize = const() {"value":2}
  end_9:usize = int.add.checked(j_9,literal48_9)
  literal49_9:usize = const() {"value":0}
  result_9:usize = select(complete_9,end_9,literal49_9)
  ret(result_9)
block reject()
  literal50_10:usize = const() {"value":0}
  ret(literal50_10)
end
fn qorigin_request(s_0:readbuf,d_0:mutbuf,t_0:mutbuf,n_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,t_0:mutbuf,n_0:usize)
  literal51_0:usize = const() {"value":96}
  literal52_0:u64 = const() {"value":0}
  source_0:bool,raw_0:u64 = call(d_0,literal51_0,literal52_0) {"function":"qtoken"}
  literal53_0:usize = const() {"value":112}
  literal54_0:u64 = const() {"value":5}
  list_0:bool,size_0:u64 = call(d_0,literal53_0,literal54_0) {"function":"qtoken"}
  ref_0:usize = int.cast(raw_0) {"mode":"wrap"}
  literal55_0:u64 = const() {"value":64}
  few_0:bool = compare.le(size_0,literal55_0)
  pair_0:bool = bool.and(source_0,list_0)
  valid_0:bool = bool.and(pair_0,few_0)
  literal56_0:usize = const() {"value":0}
  literal57_0:u64 = const() {"value":8008027007007793787}
  _ = buffer.store.u64.le(t_0,literal56_0,literal57_0)
  literal59_0:usize = const() {"value":8}
  position58_0:usize = int.add.checked(literal56_0,literal59_0)
  literal60_0:u64 = const() {"value":3180231204928973170}
  _ = buffer.store.u64.le(t_0,position58_0,literal60_0)
  literal62_0:usize = const() {"value":16}
  position61_0:usize = int.add.checked(literal56_0,literal62_0)
  literal63_0:u64 = const() {"value":2482448084909518882}
  _ = buffer.store.u64.le(t_0,position61_0,literal63_0)
  literal65_0:usize = const() {"value":24}
  position64_0:usize = int.add.checked(literal56_0,literal65_0)
  literal66_0:u64 = const() {"value":23354}
  _ = buffer.store.u64.le(t_0,position64_0,literal66_0)
  literal67_0:usize = const() {"value":128}
  literal68_0:usize = const() {"value":26}
  branch valid_0 loop(s_0,d_0,t_0,n_0,ref_0,literal67_0,literal68_0,size_0) reject()
block loop(s_1:readbuf,d_1:mutbuf,t_1:mutbuf,n_1:usize,ref_1:usize,i_1:usize,j_1:usize,left_1:u64)
  literal69_1:u64 = const() {"value":0}
  last_1:bool = compare.eq(left_1,literal69_1)
  branch last_1 returns(s_1,d_1,t_1,n_1,ref_1,i_1,j_1) name(s_1,d_1,t_1,n_1,ref_1,i_1,j_1,left_1)
block name(s_2:readbuf,d_2:mutbuf,t_2:mutbuf,n_2:usize,ref_2:usize,i_2:usize,j_2:usize,left_2:u64)
  literal70_2:usize = const() {"value":16}
  second_2:usize = int.add.checked(i_2,literal70_2)
  literal71_2:usize = const() {"value":32}
  third_2:usize = int.add.checked(i_2,literal71_2)
  literal72_2:usize = const() {"value":48}
  next_2:usize = int.add.checked(i_2,literal72_2)
  literal73_2:u64 = const() {"value":5}
  pair_2:bool,count_2:u64 = call(d_2,i_2,literal73_2) {"function":"qtoken"}
  literal74_2:u64 = const() {"value":0}
  name_2:bool,raw_2:u64 = call(d_2,second_2,literal74_2) {"function":"qtoken"}
  literal75_2:u64 = const() {"value":2}
  number_2:bool,id_2:u64 = call(d_2,third_2,literal75_2) {"function":"qtoken"}
  pos_2:usize = int.cast(raw_2) {"mode":"wrap"}
  literal76_2:u64 = const() {"value":4}
  label_2:u64 = call(s_2,pos_2,literal76_2) {"function":"qlookup"}
  literal77_2:u64 = const() {"value":128}
  small_2:bool = compare.le(label_2,literal77_2)
  arity_2:bool = compare.eq(count_2,literal75_2)
  array_2:bool = bool.and(pair_2,arity_2)
  source_2:bool = bool.and(name_2,small_2)
  both_2:bool = bool.and(array_2,source_2)
  valid_2:bool = bool.and(both_2,number_2)
  branch valid_2 print(s_2,d_2,t_2,n_2,ref_2,next_2,j_2,left_2,pos_2,id_2) reject()
block print(s_3:readbuf,d_3:mutbuf,t_3:mutbuf,n_3:usize,ref_3:usize,i_3:usize,j_3:usize,left_3:u64,pos_3:usize,id_3:u64)
  literal78_3:u8 = const() {"value":91}
  _ = buffer.store(t_3,j_3,literal78_3)
  literal79_3:usize = const() {"value":1}
  begin_3:usize = int.add.checked(j_3,literal79_3)
  stop_3:usize = call(s_3,t_3,d_3,pos_3,begin_3) {"function":"qdefinitions"}
  done_3:bool = compare.gt(stop_3,begin_3)
  branch done_3 decimal(s_3,d_3,t_3,n_3,ref_3,i_3,stop_3,left_3,id_3) reject()
block decimal(s_4:readbuf,d_4:mutbuf,t_4:mutbuf,n_4:usize,ref_4:usize,i_4:usize,j_4:usize,left_4:u64,id_4:u64)
  literal80_4:u8 = const() {"value":44}
  _ = buffer.store(t_4,j_4,literal80_4)
  literal81_4:usize = const() {"value":1}
  begin_4:usize = int.add.checked(j_4,literal81_4)
  stop_4:usize = call(t_4,begin_4,id_4) {"function":"qnumber"}
  done_4:bool = compare.gt(stop_4,begin_4)
  branch done_4 step(s_4,d_4,t_4,n_4,ref_4,i_4,stop_4,left_4) reject()
block step(s_5:readbuf,d_5:mutbuf,t_5:mutbuf,n_5:usize,ref_5:usize,i_5:usize,j_5:usize,left_5:u64)
  literal82_5:u64 = const() {"value":11357}
  _ = buffer.store.u64.le(t_5,j_5,literal82_5)
  literal83_5:usize = const() {"value":1}
  after_5:usize = int.add.checked(j_5,literal83_5)
  literal84_5:usize = const() {"value":2}
  skip_5:usize = int.add.checked(j_5,literal84_5)
  literal85_5:u64 = const() {"value":1}
  rest_5:u64 = int.sub.checked(left_5,literal85_5)
  literal86_5:u64 = const() {"value":0}
  more_5:bool = compare.ne(rest_5,literal86_5)
  next_5:usize = select(more_5,skip_5,after_5)
  jump loop(s_5,d_5,t_5,n_5,ref_5,i_5,next_5,rest_5)
block returns(s_6:readbuf,d_6:mutbuf,t_6:mutbuf,n_6:usize,ref_6:usize,i_6:usize,j_6:usize)
  literal87_6:u64 = const() {"value":8247626271654292573}
  _ = buffer.store.u64.le(t_6,j_6,literal87_6)
  literal89_6:usize = const() {"value":8}
  position88_6:usize = int.add.checked(j_6,literal89_6)
  literal90_6:u64 = const() {"value":975336302}
  _ = buffer.store.u64.le(t_6,position88_6,literal90_6)
  literal91_6:usize = const() {"value":11}
  at_6:usize = int.add.checked(j_6,literal91_6)
  literal92_6:bool = const() {"value":false}
  used_6:usize,stop_6:usize = call(d_6,t_6,i_6,at_6,literal92_6) {"function":"qvector"}
  literal93_6:u8 = const() {"value":58}
  _ = buffer.store(t_6,at_6,literal93_6)
  exact_6:bool = compare.eq(used_6,n_6)
  valid_6:bool = compare.gt(stop_6,at_6)
  ok_6:bool = bool.and(exact_6,valid_6)
  branch ok_6 locate(s_6,d_6,t_6,ref_6,stop_6) reject()
block locate(s_7:readbuf,d_7:mutbuf,t_7:mutbuf,ref_7:usize,j_7:usize)
  valid_7:bool,pos_7:usize = call(s_7,ref_7) {"function":"qorigin_find"}
  branch valid_7 selected(s_7,d_7,t_7,pos_7,j_7) reject()
block selected(s_8:readbuf,d_8:mutbuf,t_8:mutbuf,pos_8:usize,j_8:usize)
  literal94_8:usize = const() {"value":0}
  exists_8:bool = compare.ne(pos_8,literal94_8)
  branch exists_8 load(s_8,t_8,d_8,pos_8,j_8) close(t_8,j_8)
block load(s_9:readbuf,out_9:mutbuf,stack_9:mutbuf,pos_9:usize,j_9:usize)
  written_9:usize = call(s_9,out_9,stack_9,pos_9,j_9) {"function":"qorigin_annotation"}
  ret(written_9)
block close(out_10:mutbuf,j_10:usize)
  literal95_10:u8 = const() {"value":125}
  _ = buffer.store(out_10,j_10,literal95_10)
  literal96_10:usize = const() {"value":1}
  end_10:usize = int.add.checked(j_10,literal96_10)
  ret(end_10)
block reject()
  literal97_11:usize = const() {"value":0}
  ret(literal97_11)
end
fn qorigin_response(src_0:mutbuf,count_0:u32,dst_0:mutbuf,id_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(src_0:mutbuf,count_0:u32,dst_0:mutbuf,id_0:u64)
  n_0:usize = int.cast(count_0) {"mode":"wrap"}
  literal98_0:usize = const() {"value":78}
  above_0:bool = compare.ge(n_0,literal98_0)
  literal99_0:usize = const() {"value":65536}
  below_0:bool = compare.le(n_0,literal99_0)
  fits_0:bool = bool.and(above_0,below_0)
  branch fits_0 header(src_0,n_0,dst_0,id_0) reject()
block header(src_1:mutbuf,n_1:usize,dst_1:mutbuf,id_1:u64)
  literal100_1:usize = const() {"value":0}
  magic_1:u64 = buffer.load.u64.le(src_1,literal100_1)
  literal101_1:usize = const() {"value":8}
  status_1:u64 = buffer.load.u64.le(src_1,literal101_1)
  literal102_1:usize = const() {"value":16}
  items_1:u64 = buffer.load.u64.le(src_1,literal102_1)
  literal103_1:usize = const() {"value":24}
  bytes_1:u64 = buffer.load.u64.le(src_1,literal103_1)
  literal104_1:usize = const() {"value":56}
  reserved_1:u64 = buffer.load.u64.le(src_1,literal104_1)
  literal105_1:usize = const() {"value":64}
  payload_1:usize = int.sub.checked(n_1,literal105_1)
  declared_1:usize = int.cast(bytes_1) {"mode":"wrap"}
  literal106_1:u64 = const() {"value":3544423407275821384}
  is_magic_1:bool = compare.eq(magic_1,literal106_1)
  literal107_1:u64 = const() {"value":0}
  success_1:bool = compare.eq(status_1,literal107_1)
  literal108_1:u64 = const() {"value":64}
  fits_1:bool = compare.le(items_1,literal108_1)
  exact_1:bool = compare.eq(payload_1,declared_1)
  clean_1:bool = compare.eq(reserved_1,literal107_1)
  accepted_1:bool = bool.and(is_magic_1,success_1)
  bounded_1:bool = bool.and(fits_1,exact_1)
  valid_1:bool = bool.and(accepted_1,bounded_1)
  ok_1:bool = bool.and(valid_1,clean_1)
  branch ok_1 start_list(src_1,n_1,dst_1,id_1,items_1) reject()
block start_list(src_2:mutbuf,n_2:usize,dst_2:mutbuf,id_2:u64,items_2:u64)
  literal109_2:usize = const() {"value":64}
  head_2:u64 = buffer.load.u64.le(src_2,literal109_2)
  literal110_2:usize = const() {"value":68}
  tail_2:u64 = buffer.load.u64.le(src_2,literal110_2)
  literal111_2:u64 = const() {"value":7956003919315804795}
  first_2:bool = compare.eq(head_2,literal111_2)
  literal112_2:u64 = const() {"value":6573604485269645161}
  last_2:bool = compare.eq(tail_2,literal112_2)
  prefix_2:bool = bool.and(first_2,last_2)
  literal113_2:usize = const() {"value":2}
  end_2:usize = int.sub.checked(n_2,literal113_2)
  literal114_2:usize = const() {"value":1}
  close_2:usize = int.sub.checked(n_2,literal114_2)
  a_2:u8 = buffer.load(src_2,end_2)
  b_2:u8 = buffer.load(src_2,close_2)
  literal115_2:u8 = const() {"value":93}
  list_2:bool = compare.eq(a_2,literal115_2)
  literal116_2:u8 = const() {"value":125}
  object_2:bool = compare.eq(b_2,literal116_2)
  suffix_2:bool = bool.and(list_2,object_2)
  valid_2:bool = bool.and(prefix_2,suffix_2)
  literal117_2:usize = const() {"value":0}
  literal118_2:u64 = const() {"value":3544421229576407368}
  _ = buffer.store.u64.le(dst_2,literal117_2,literal118_2)
  literal119_2:usize = const() {"value":8}
  _ = buffer.store.u64.le(dst_2,literal119_2,id_2)
  literal120_2:usize = const() {"value":16}
  literal121_2:u64 = const() {"value":4}
  _ = buffer.store.u64.le(dst_2,literal120_2,literal121_2)
  literal122_2:usize = const() {"value":24}
  literal123_2:u64 = const() {"value":0}
  _ = buffer.store.u64.le(dst_2,literal122_2,literal123_2)
  literal124_2:usize = const() {"value":32}
  _ = buffer.store.u64.le(dst_2,literal124_2,items_2)
  literal125_2:usize = const() {"value":48}
  _ = buffer.store.u64.le(dst_2,literal125_2,literal123_2)
  literal126_2:usize = const() {"value":56}
  _ = buffer.store.u64.le(dst_2,literal126_2,literal123_2)
  literal127_2:usize = const() {"value":76}
  branch valid_2 loop(src_2,dst_2,literal127_2,literal109_2,end_2,items_2) reject()
block loop(s_3:mutbuf,d_3:mutbuf,i_3:usize,j_3:usize,stop_3:usize,left_3:u64)
  literal128_3:u64 = const() {"value":0}
  done_3:bool = compare.eq(left_3,literal128_3)
  branch done_3 finish(d_3,i_3,j_3,stop_3) check(s_3,d_3,i_3,j_3,stop_3,left_3)
block check(s_4:mutbuf,d_4:mutbuf,i_4:usize,j_4:usize,stop_4:usize,left_4:u64)
  literal129_4:usize = const() {"value":4}
  minimum_4:usize = int.add.checked(i_4,literal129_4)
  room_4:bool = compare.le(minimum_4,stop_4)
  branch room_4 inspect(s_4,d_4,i_4,j_4,stop_4,left_4) reject()
block inspect(s_5:mutbuf,d_5:mutbuf,i_5:usize,j_5:usize,stop_5:usize,left_5:u64)
  literal130_5:usize = const() {"value":1}
  second_5:usize = int.add.checked(i_5,literal130_5)
  first_5:u8 = buffer.load(s_5,i_5)
  next_5:u8 = buffer.load(s_5,second_5)
  literal131_5:u8 = const() {"value":91}
  open_5:bool = compare.eq(first_5,literal131_5)
  literal132_5:u8 = const() {"value":34}
  quote_5:bool = compare.eq(next_5,literal132_5)
  pair_5:bool = bool.and(open_5,quote_5)
  branch pair_5 origin(s_5,d_5,i_5,j_5,stop_5,left_5) empty(s_5,d_5,i_5,j_5,stop_5,left_5)
block empty(s_6:mutbuf,d_6:mutbuf,i_6:usize,j_6:usize,stop_6:usize,left_6:u64)
  literal133_6:usize = const() {"value":1}
  b_6:usize = int.add.checked(i_6,literal133_6)
  literal134_6:usize = const() {"value":2}
  c_6:usize = int.add.checked(i_6,literal134_6)
  literal135_6:usize = const() {"value":3}
  e_6:usize = int.add.checked(i_6,literal135_6)
  a1_6:u8 = buffer.load(s_6,i_6)
  a2_6:u8 = buffer.load(s_6,b_6)
  a3_6:u8 = buffer.load(s_6,c_6)
  a4_6:u8 = buffer.load(s_6,e_6)
  literal136_6:u8 = const() {"value":110}
  n_6:bool = compare.eq(a1_6,literal136_6)
  literal137_6:u8 = const() {"value":117}
  u_6:bool = compare.eq(a2_6,literal137_6)
  literal138_6:u8 = const() {"value":108}
  l1_6:bool = compare.eq(a3_6,literal138_6)
  l2_6:bool = compare.eq(a4_6,literal138_6)
  nu_6:bool = bool.and(n_6,u_6)
  ll_6:bool = bool.and(l1_6,l2_6)
  null_6:bool = bool.and(nu_6,ll_6)
  literal139_6:usize = const() {"value":4}
  next_6:usize = int.add.checked(i_6,literal139_6)
  literal140_6:usize = const() {"value":8}
  size_6:usize = int.add.checked(j_6,literal140_6)
  literal141_6:usize = const() {"value":16}
  slot_6:usize = int.add.checked(j_6,literal141_6)
  literal142_6:usize = const() {"value":24}
  after_6:usize = int.add.checked(j_6,literal142_6)
  literal143_6:u64 = const() {"value":0}
  _ = buffer.store.u64.le(d_6,j_6,literal143_6)
  _ = buffer.store.u64.le(d_6,size_6,literal143_6)
  _ = buffer.store.u64.le(d_6,slot_6,literal143_6)
  branch null_6 advance(s_6,d_6,next_6,after_6,stop_6,left_6) reject()
block origin(s_7:mutbuf,d_7:mutbuf,i_7:usize,j_7:usize,stop_7:usize,left_7:u64)
  literal144_7:usize = const() {"value":2}
  begin_7:usize = int.add.checked(i_7,literal144_7)
  next_7:usize,after_7:usize = call(s_7,d_7,begin_7,j_7,stop_7) {"function":"qorigin_decode"}
  ok_7:bool = compare.gt(next_7,begin_7)
  branch ok_7 advance(s_7,d_7,next_7,after_7,stop_7,left_7) reject()
block advance(s_8:mutbuf,d_8:mutbuf,i_8:usize,j_8:usize,stop_8:usize,left_8:u64)
  literal145_8:u64 = const() {"value":1}
  rest_8:u64 = int.sub.checked(left_8,literal145_8)
  literal146_8:u64 = const() {"value":0}
  last_8:bool = compare.eq(rest_8,literal146_8)
  branch last_8 finish(d_8,i_8,j_8,stop_8) separate(s_8,d_8,i_8,j_8,stop_8,rest_8)
block separate(s_9:mutbuf,d_9:mutbuf,i_9:usize,j_9:usize,stop_9:usize,rest_9:u64)
  c_9:u8 = buffer.load(s_9,i_9)
  literal147_9:u8 = const() {"value":44}
  comma_9:bool = compare.eq(c_9,literal147_9)
  more_9:bool = compare.lt(i_9,stop_9)
  valid_9:bool = bool.and(more_9,comma_9)
  literal148_9:usize = const() {"value":1}
  next_9:usize = int.add.checked(i_9,literal148_9)
  branch valid_9 loop(s_9,d_9,next_9,j_9,stop_9,rest_9) reject()
block finish(d_10:mutbuf,i_10:usize,j_10:usize,stop_10:usize)
  exact_10:bool = compare.eq(i_10,stop_10)
  literal149_10:usize = const() {"value":64}
  amount_10:usize = int.sub.checked(j_10,literal149_10)
  size_10:u64 = int.cast(amount_10) {"mode":"wrap"}
  literal150_10:usize = const() {"value":40}
  _ = buffer.store.u64.le(d_10,literal150_10,size_10)
  literal151_10:usize = const() {"value":0}
  length_10:usize = select(exact_10,j_10,literal151_10)
  ret(length_10)
block reject()
  literal152_11:usize = const() {"value":0}
  ret(literal152_11)
end
fn qorigin_decode(s_0:mutbuf,d_0:mutbuf,begin_0:usize,j_0:usize,stop_0:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s_0:mutbuf,d_0:mutbuf,begin_0:usize,j_0:usize,stop_0:usize)
  jump loop(s_0,d_0,begin_0,j_0,stop_0,begin_0)
block loop(s_1:mutbuf,d_1:mutbuf,begin_1:usize,j_1:usize,stop_1:usize,i_1:usize)
  literal153_1:usize = const() {"value":4}
  minimum_1:usize = int.add.checked(i_1,literal153_1)
  room_1:bool = compare.le(minimum_1,stop_1)
  length_1:usize = int.sub.checked(i_1,begin_1)
  literal154_1:usize = const() {"value":128}
  fits_1:bool = compare.le(length_1,literal154_1)
  valid_1:bool = bool.and(room_1,fits_1)
  branch valid_1 inspect(s_1,d_1,begin_1,j_1,stop_1,i_1,length_1) reject()
block inspect(s_2:mutbuf,d_2:mutbuf,begin_2:usize,j_2:usize,stop_2:usize,i_2:usize,length_2:usize)
  c_2:u8 = buffer.load(s_2,i_2)
  literal155_2:u8 = const() {"value":34}
  final_2:bool = compare.eq(c_2,literal155_2)
  literal156_2:usize = const() {"value":1}
  next_2:usize = int.add.checked(i_2,literal156_2)
  branch final_2 write(s_2,d_2,begin_2,j_2,stop_2,next_2,length_2) loop(s_2,d_2,begin_2,j_2,stop_2,next_2)
block write(s_3:mutbuf,d_3:mutbuf,begin_3:usize,j_3:usize,stop_3:usize,next_3:usize,length_3:usize)
  c_3:u8 = buffer.load(s_3,next_3)
  literal157_3:u8 = const() {"value":44}
  comma_3:bool = compare.eq(c_3,literal157_3)
  literal158_3:usize = const() {"value":0}
  positive_3:bool = compare.ne(length_3,literal158_3)
  ok_3:bool = bool.and(positive_3,comma_3)
  size_3:u64 = int.cast(length_3) {"mode":"wrap"}
  literal159_3:usize = const() {"value":8}
  position_3:usize = int.add.checked(j_3,literal159_3)
  literal160_3:usize = const() {"value":16}
  slot_3:usize = int.add.checked(j_3,literal160_3)
  literal161_3:usize = const() {"value":24}
  text_3:usize = int.add.checked(j_3,literal161_3)
  after_3:usize = int.add.checked(text_3,length_3)
  literal162_3:u64 = const() {"value":1}
  _ = buffer.store.u64.le(d_3,j_3,literal162_3)
  _ = buffer.store.u64.le(d_3,position_3,size_3)
  raw_3:readbuf = borrow.read(s_3)
  _ = buffer.copy_range(d_3,raw_3,text_3,begin_3,length_3)
  _ = loan.end(raw_3)
  literal163_3:usize = const() {"value":1}
  first_3:usize = int.add.checked(next_3,literal163_3)
  literal164_3:u64 = const() {"value":0}
  branch ok_3 digit(s_3,d_3,first_3,after_3,stop_3,slot_3,literal164_3,literal158_3) reject()
block digit(s_4:mutbuf,d_4:mutbuf,i_4:usize,after_4:usize,stop_4:usize,slot_4:usize,current_4:u64,count_4:usize)
  fits_4:bool = compare.lt(i_4,stop_4)
  branch fits_4 load(s_4,d_4,i_4,after_4,stop_4,slot_4,current_4,count_4) reject()
block load(s_5:mutbuf,d_5:mutbuf,i_5:usize,after_5:usize,stop_5:usize,slot_5:usize,current_5:u64,count_5:usize)
  c_5:u8 = buffer.load(s_5,i_5)
  literal165_5:u8 = const() {"value":93}
  close_5:bool = compare.eq(c_5,literal165_5)
  literal166_5:usize = const() {"value":1}
  next_5:usize = int.add.checked(i_5,literal166_5)
  branch close_5 done(d_5,next_5,after_5,slot_5,current_5,count_5) check(s_5,d_5,next_5,after_5,stop_5,slot_5,current_5,count_5,c_5)
block check(s_6:mutbuf,d_6:mutbuf,i_6:usize,after_6:usize,stop_6:usize,slot_6:usize,current_6:u64,count_6:usize,c_6:u8)
  literal167_6:u8 = const() {"value":48}
  lower_6:bool = compare.ge(c_6,literal167_6)
  literal168_6:u8 = const() {"value":57}
  upper_6:bool = compare.le(c_6,literal168_6)
  valid_6:bool = bool.and(lower_6,upper_6)
  literal169_6:usize = const() {"value":3}
  short_6:bool = compare.lt(count_6,literal169_6)
  literal170_6:usize = const() {"value":0}
  first_6:bool = compare.eq(count_6,literal170_6)
  literal171_6:u64 = const() {"value":0}
  nonzero_6:bool = compare.ne(current_6,literal171_6)
  canonical_6:bool = bool.or(first_6,nonzero_6)
  fits_6:bool = bool.and(short_6,canonical_6)
  ok_6:bool = bool.and(fits_6,valid_6)
  branch ok_6 append(s_6,d_6,i_6,after_6,stop_6,slot_6,current_6,count_6,c_6) reject()
block append(s_7:mutbuf,d_7:mutbuf,i_7:usize,after_7:usize,stop_7:usize,slot_7:usize,current_7:u64,count_7:usize,c_7:u8)
  ch_7:u64 = int.cast(c_7) {"mode":"wrap"}
  literal172_7:u64 = const() {"value":48}
  digit_7:u64 = int.sub.checked(ch_7,literal172_7)
  literal173_7:u64 = const() {"value":10}
  tens_7:u64 = int.mul.checked(current_7,literal173_7)
  value_7:u64 = int.add.checked(tens_7,digit_7)
  literal174_7:usize = const() {"value":1}
  more_7:usize = int.add.checked(count_7,literal174_7)
  jump digit(s_7,d_7,i_7,after_7,stop_7,slot_7,value_7,more_7)
block done(d_8:mutbuf,next_8:usize,after_8:usize,slot_8:usize,current_8:u64,count_8:usize)
  literal175_8:usize = const() {"value":0}
  digits_8:bool = compare.gt(count_8,literal175_8)
  literal176_8:u64 = const() {"value":512}
  bounded_8:bool = compare.lt(current_8,literal176_8)
  valid_8:bool = bool.and(digits_8,bounded_8)
  _ = buffer.store.u64.le(d_8,slot_8,current_8)
  written_8:usize = select(valid_8,after_8,literal175_8)
  consumed_8:usize = select(valid_8,next_8,literal175_8)
  ret(consumed_8,written_8)
block reject()
  literal177_9:usize = const() {"value":0}
  ret(literal177_9,literal177_9)
end
fn qorigin_registry(src_0:readbuf,dst_0:mutbuf,index_0:usize,tail_0:usize,begin_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(src_0:readbuf,dst_0:mutbuf,index_0:usize,tail_0:usize,begin_0:usize)
  literal178_0:usize = const() {"value":113}
  profile_0:usize = int.add.checked(begin_0,literal178_0)
  literal179_0:usize = const() {"value":161}
  entries_0:usize = int.add.checked(begin_0,literal179_0)
  literal180_0:u64 = const() {"value":2}
  version_0:u64 = call(src_0,profile_0,literal180_0) {"function":"qlookup"}
  literal181_0:u64 = const() {"value":5}
  functions_0:u64 = call(src_0,entries_0,literal181_0) {"function":"qlookup"}
  literal182_0:u64 = const() {"value":4}
  v4_0:bool = compare.eq(version_0,literal182_0)
  literal183_0:u64 = const() {"value":0}
  expected_0:u64 = select(v4_0,functions_0,literal183_0)
  count_0:u64 = call(src_0,index_0,literal181_0) {"function":"qlookup"}
  exact_0:bool = compare.eq(count_0,expected_0)
  literal184_0:u64 = const() {"value":64}
  fits_0:bool = compare.le(count_0,literal184_0)
  valid_0:bool = bool.and(exact_0,fits_0)
  start_0:usize = call(dst_0,tail_0,count_0) {"function":"qarray"}
  literal185_0:usize = const() {"value":16}
  first_0:usize = int.add.checked(index_0,literal185_0)
  branch valid_0 loop(src_0,dst_0,first_0,start_0,tail_0,begin_0,count_0) reject()
block loop(s_1:readbuf,d_1:mutbuf,i_1:usize,j_1:usize,tail_1:usize,limit_1:usize,left_1:u64)
  literal186_1:u64 = const() {"value":0}
  done_1:bool = compare.eq(left_1,literal186_1)
  branch done_1 finish(s_1,d_1,i_1,j_1,tail_1) guard(s_1,d_1,i_1,j_1,tail_1,limit_1,left_1)
block guard(s_2:readbuf,d_2:mutbuf,i_2:usize,j_2:usize,tail_2:usize,limit_2:usize,left_2:u64)
  literal187_2:u64 = const() {"value":5}
  tag_2:u64 = call(s_2,i_2,literal187_2) {"function":"qlookup"}
  literal188_2:u64 = const() {"value":2}
  pair_2:bool = compare.eq(tag_2,literal188_2)
  literal189_2:usize = const() {"value":399800}
  space_2:bool = compare.lt(j_2,literal189_2)
  ok_2:bool = bool.and(pair_2,space_2)
  branch ok_2 row(s_2,d_2,i_2,j_2,tail_2,limit_2,left_2) reject()
block row(s_3:readbuf,d_3:mutbuf,i_3:usize,j_3:usize,tail_3:usize,limit_3:usize,left_3:u64)
  literal190_3:usize = const() {"value":16}
  key_3:usize = int.add.checked(i_3,literal190_3)
  literal191_3:usize = const() {"value":32}
  list_3:usize = int.add.checked(i_3,literal191_3)
  literal192_3:usize = const() {"value":48}
  first_3:usize = int.add.checked(i_3,literal192_3)
  literal193_3:u64 = const() {"value":5}
  count_3:u64 = call(s_3,list_3,literal193_3) {"function":"qlookup"}
  literal194_3:u64 = const() {"value":64}
  small_3:bool = compare.le(count_3,literal194_3)
  literal195_3:u64 = const() {"value":2}
  begin_3:usize = call(d_3,j_3,literal195_3) {"function":"qarray"}
  after_3:usize = call(s_3,d_3,key_3,begin_3,limit_3) {"function":"qcopy_name"}
  name_3:bool = compare.gt(after_3,begin_3)
  valid_3:bool = bool.and(small_3,name_3)
  branch valid_3 slots(s_3,d_3,first_3,j_3,tail_3,limit_3,left_3,count_3,after_3) reject()
block slots(s_4:readbuf,d_4:mutbuf,i_4:usize,j_4:usize,tail_4:usize,limit_4:usize,left_4:u64,count_4:u64,after_4:usize)
  start_4:usize = call(d_4,after_4,count_4) {"function":"qarray"}
  jump slot(s_4,d_4,i_4,start_4,j_4,tail_4,limit_4,left_4,count_4,after_4)
block slot(s_5:readbuf,d_5:mutbuf,i_5:usize,j_5:usize,row_5:usize,tail_5:usize,limit_5:usize,left_5:u64,count_5:u64,base_5:usize)
  literal196_5:u64 = const() {"value":0}
  done_5:bool = compare.eq(count_5,literal196_5)
  branch done_5 complete(s_5,d_5,i_5,j_5,row_5,tail_5,limit_5,left_5,base_5) decode(s_5,d_5,i_5,j_5,row_5,tail_5,limit_5,left_5,count_5,base_5)
block decode(s_6:readbuf,d_6:mutbuf,i_6:usize,j_6:usize,row_6:usize,tail_6:usize,limit_6:usize,left_6:u64,count_6:u64,base_6:usize)
  next_6:usize,after_6:usize = call(s_6,d_6,i_6,j_6) {"function":"qorigin_slot"}
  good_6:bool = compare.gt(after_6,j_6)
  literal197_6:u64 = const() {"value":1}
  rest_6:u64 = int.sub.checked(count_6,literal197_6)
  branch good_6 slot(s_6,d_6,next_6,after_6,row_6,tail_6,limit_6,left_6,rest_6,base_6) reject()
block complete(s_7:readbuf,d_7:mutbuf,i_7:usize,j_7:usize,row_7:usize,tail_7:usize,limit_7:usize,left_7:u64,base_7:usize)
  next_7:usize = call(d_7,base_7,j_7) {"function":"qseal"}
  after_7:usize = call(d_7,row_7,next_7) {"function":"qseal"}
  literal198_7:u64 = const() {"value":1}
  rest_7:u64 = int.sub.checked(left_7,literal198_7)
  jump loop(s_7,d_7,i_7,after_7,tail_7,limit_7,rest_7)
block finish(s_8:readbuf,d_8:mutbuf,i_8:usize,j_8:usize,tail_8:usize)
  end_8:usize = buffer.len(s_8)
  exact_8:bool = compare.eq(end_8,i_8)
  sealed_8:usize = call(d_8,tail_8,j_8) {"function":"qseal"}
  literal199_8:usize = const() {"value":0}
  response_8:usize = select(exact_8,tail_8,literal199_8)
  ret(response_8)
block reject()
  literal200_9:usize = const() {"value":0}
  ret(literal200_9)
end
fn qorigin_slot(s_0:readbuf,d_0:mutbuf,i_0:usize,j_0:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s_0:readbuf,d_0:mutbuf,i_0:usize,j_0:usize)
  literal201_0:usize = const() {"value":399800}
  fits_0:bool = compare.lt(j_0,literal201_0)
  branch fits_0 inspect(s_0,d_0,i_0,j_0) reject()
block inspect(s_1:readbuf,d_1:mutbuf,i_1:usize,j_1:usize)
  literal202_1:u64 = const() {"value":4}
  nil_1:u64 = call(s_1,i_1,literal202_1) {"function":"qlookup"}
  literal203_1:u64 = const() {"value":0}
  empty_1:bool = compare.eq(nil_1,literal203_1)
  literal204_1:usize = const() {"value":16}
  next_1:usize = int.add.checked(i_1,literal204_1)
  branch empty_1 null(d_1,j_1,next_1) check(s_1,d_1,i_1,j_1,next_1)
block null(d_2:mutbuf,j_2:usize,next_2:usize)
  literal205_2:usize = const() {"value":8}
  size_2:usize = int.add.checked(j_2,literal205_2)
  literal206_2:usize = const() {"value":16}
  after_2:usize = int.add.checked(j_2,literal206_2)
  literal207_2:u64 = const() {"value":0}
  _ = buffer.store.u64.le(d_2,j_2,literal207_2)
  _ = buffer.store.u64.le(d_2,size_2,literal207_2)
  ret(next_2,after_2)
block check(s_3:readbuf,d_3:mutbuf,i_3:usize,j_3:usize,next_3:usize)
  literal208_3:u64 = const() {"value":5}
  pair_3:u64 = call(s_3,i_3,literal208_3) {"function":"qlookup"}
  literal209_3:u64 = const() {"value":1}
  length_3:u64 = call(s_3,next_3,literal209_3) {"function":"qlookup"}
  literal210_3:u64 = const() {"value":2}
  arity_3:bool = compare.eq(pair_3,literal210_3)
  literal211_3:u64 = const() {"value":0}
  low_3:bool = compare.gt(length_3,literal211_3)
  literal212_3:u64 = const() {"value":128}
  high_3:bool = compare.le(length_3,literal212_3)
  short_3:bool = bool.and(low_3,high_3)
  ok_3:bool = bool.and(arity_3,short_3)
  literal213_3:usize = const() {"value":16}
  first_3:usize = int.add.checked(next_3,literal213_3)
  branch ok_3 position(s_3,d_3,j_3,first_3,length_3) reject()
block position(s_4:readbuf,d_4:mutbuf,j_4:usize,first_4:usize,length_4:u64)
  size_4:usize = int.cast(length_4) {"mode":"wrap"}
  offset_4:usize = int.add.checked(first_4,size_4)
  literal214_4:u64 = const() {"value":2}
  value_4:u64 = call(s_4,offset_4,literal214_4) {"function":"qlookup"}
  literal215_4:u64 = const() {"value":512}
  bounded_4:bool = compare.lt(value_4,literal215_4)
  branch bounded_4 copy(s_4,d_4,j_4,first_4,size_4,offset_4,value_4) reject()
block copy(s_5:readbuf,d_5:mutbuf,j_5:usize,first_5:usize,size_5:usize,offset_5:usize,value_5:u64)
  literal216_5:u64 = const() {"value":2}
  name_5:usize = call(d_5,j_5,literal216_5) {"function":"qarray"}
  literal217_5:usize = const() {"value":16}
  at_5:usize = int.add.checked(name_5,literal217_5)
  end_5:usize = int.add.checked(at_5,size_5)
  literal218_5:u64 = const() {"value":4}
  _ = buffer.store.u64.le(d_5,name_5,literal218_5)
  _ = buffer.copy_range(d_5,s_5,at_5,first_5,size_5)
  slot_5:usize = call(d_5,name_5,end_5) {"function":"qseal"}
  _ = buffer.store.u64.le(d_5,slot_5,literal216_5)
  begin_5:usize = int.add.checked(slot_5,literal217_5)
  after_5:usize = call(d_5,begin_5,value_5) {"function":"qdecimal"}
  stop_5:usize = call(d_5,slot_5,after_5) {"function":"qseal"}
  sealed_5:usize = call(d_5,j_5,stop_5) {"function":"qseal"}
  next_5:usize = int.add.checked(offset_5,literal217_5)
  ret(next_5,sealed_5)
block reject()
  literal219_6:usize = const() {"value":0}
  ret(literal219_6,literal219_6)
end
fn qorigin_send(packet_0:readbuf,tokens_0:mutbuf,output_0:mutbuf,kind_0:u64,size_0:usize) -> (usize) effects(read,write,trap) entry(start)
block start(packet_0:readbuf,tokens_0:mutbuf,output_0:mutbuf,kind_0:u64,size_0:usize)
  literal220_0:u64 = const() {"value":4}
  origin_0:bool = compare.eq(kind_0,literal220_0)
  branch origin_0 prepare(packet_0,tokens_0,output_0,size_0) ordinary(packet_0,tokens_0,output_0,kind_0,size_0)
block prepare(p_1:readbuf,t_1:mutbuf,o_1:mutbuf,n_1:usize)
  written_1:usize = call(p_1,t_1,o_1,n_1) {"function":"qorigin_request"}
  ret(written_1)
block ordinary(p_2:readbuf,t_2:mutbuf,o_2:mutbuf,k_2:u64,n_2:usize)
  written_2:usize = call(p_2,t_2,o_2,k_2,n_2) {"function":"qrequest"}
  ret(written_2)
end
fn qorigin_receive(input_0:mutbuf,size_0:u32,session_0:mutbuf,output_0:mutbuf,id_0:u64,kind_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(input_0:mutbuf,size_0:u32,session_0:mutbuf,output_0:mutbuf,id_0:u64,kind_0:u64)
  literal221_0:u64 = const() {"value":4}
  origin_0:bool = compare.eq(kind_0,literal221_0)
  branch origin_0 prepare(input_0,size_0,output_0,id_0) ordinary(input_0,size_0,session_0,output_0,id_0,kind_0)
block prepare(d_1:mutbuf,n_1:u32,t_1:mutbuf,req_1:u64)
  written_1:usize = call(d_1,n_1,t_1,req_1) {"function":"qorigin_response"}
  ret(written_1)
block ordinary(d_2:mutbuf,n_2:u32,s_2:mutbuf,t_2:mutbuf,req_2:u64,k_2:u64)
  written_2:usize = call(d_2,n_2,s_2,t_2,req_2,k_2) {"function":"qresponse"}
  ret(written_2)
end
fn qfinish_function(o_0:mutbuf,i_0:usize,r_0:mutbuf,n_0:u32,s_0:mutbuf,f_0:mutbuf,a_0:u64,b_0:u64,q_0:u64) -> (usize) effects(read,write,trap) entry(start)
block start(o_0:mutbuf,i_0:usize,r_0:mutbuf,n_0:u32,s_0:mutbuf,f_0:mutbuf,a_0:u64,b_0:u64,q_0:u64)
  literal1_0:usize = const() {"value":24}
  phase_0:u64 = buffer.load.u64.le(r_0,literal1_0)
  literal2_0:u64 = const() {"value":1}
  done_0:bool = compare.eq(phase_0,literal2_0)
  bytes_0:usize = int.cast(n_0) {"mode":"wrap"}
  branch done_0 single(o_0,i_0,r_0,n_0,a_0,b_0,q_0,bytes_0) split(o_0,i_0,r_0,s_0,f_0,a_0,b_0,q_0,bytes_0)
block single(o_1:mutbuf,i_1:usize,r_1:mutbuf,n_1:u32,a_1:u64,b_1:u64,q_1:u64,size_1:usize)
  literal3_1:u64 = const() {"value":3544406910205774152}
  literal4_1:u64 = const() {"value":6}
  literal5_1:u64 = const() {"value":7}
  ok_1:bool = call(r_1,n_1,literal3_1,a_1,b_1,q_1,literal4_1,literal5_1) {"function":"qobject_frame"}
  branch ok_1 save(o_1,i_1,r_1,size_1) reject()
block save(o_2:mutbuf,i_2:usize,r_2:mutbuf,size_2:usize)
  after_2:usize = call(o_2,i_2,r_2,size_2) {"function":"qappend"}
  ret(after_2)
block split(o_3:mutbuf,i_3:usize,r_3:mutbuf,s_3:mutbuf,f_3:mutbuf,a_3:u64,b_3:u64,q_3:u64,size_3:usize)
  literal6_3:usize = const() {"value":65392}
  low_3:bool = compare.gt(size_3,literal6_3)
  literal7_3:usize = const() {"value":65536}
  high_3:bool = compare.le(size_3,literal7_3)
  bounded_3:bool = bool.and(low_3,high_3)
  branch bounded_3 begin(o_3,i_3,r_3,s_3,f_3,a_3,b_3,q_3,size_3) reject()
block begin(o_4:mutbuf,i_4:usize,r_4:mutbuf,s_4:mutbuf,f_4:mutbuf,a_4:u64,b_4:u64,q_4:u64,size_4:usize)
  literal8_4:usize = const() {"value":64}
  body_4:usize = int.sub.checked(size_4,literal8_4)
  payload_4:u64 = int.cast(body_4) {"mode":"wrap"}
  header_4:u32 = int.cast(literal8_4) {"mode":"wrap"}
  literal9_4:u64 = const() {"value":3544406910205774152}
  literal10_4:u64 = const() {"value":0}
  valid_4:bool = call(r_4,header_4,literal9_4,literal10_4,literal10_4,literal10_4,a_4,b_4,q_4,payload_4) {"function":"qmatches"}
  kind_4:u64 = buffer.load.u64.le(r_4,literal8_4)
  literal11_4:usize = const() {"value":72}
  fields_4:u64 = buffer.load.u64.le(r_4,literal11_4)
  literal12_4:u64 = const() {"value":6}
  object_4:bool = compare.eq(kind_4,literal12_4)
  smaller_4:bool = compare.ge(fields_4,literal12_4)
  literal13_4:u64 = const() {"value":7}
  larger_4:bool = compare.le(fields_4,literal13_4)
  range_4:bool = bool.and(smaller_4,larger_4)
  first_4:bool = bool.and(valid_4,object_4)
  correct_4:bool = bool.and(first_4,range_4)
  branch correct_4 next(o_4,i_4,r_4,s_4,f_4,a_4,b_4,q_4,size_4) reject()
block next(o_5:mutbuf,i_5:usize,r_5:mutbuf,s_5:mutbuf,f_5:mutbuf,a_5:u64,b_5:u64,q_5:u64,size_5:usize)
  pos_5:usize = call(o_5,i_5,r_5,size_5) {"function":"qappend"}
  ready_5:bool = compare.gt(pos_5,i_5)
  branch ready_5 resume(o_5,i_5,r_5,s_5,f_5,a_5,b_5,q_5,size_5,pos_5) reject()
block resume(o_6:mutbuf,i_6:usize,r_6:mutbuf,s_6:mutbuf,f_6:mutbuf,a_6:u64,b_6:u64,q_6:u64,size_6:usize,pos_6:usize)
  view_6:readbuf = borrow.read(s_6)
  result_6:u32 = call(view_6,r_6,f_6) {"function":"qy0"}
  _ = loan.end(view_6)
  count_6:usize = int.cast(result_6) {"mode":"wrap"}
  literal14_6:usize = const() {"value":64}
  low_6:bool = compare.ge(count_6,literal14_6)
  literal15_6:usize = const() {"value":65536}
  high_6:bool = compare.le(count_6,literal15_6)
  ok_6:bool = bool.and(low_6,high_6)
  branch ok_6 second(o_6,i_6,r_6,a_6,b_6,q_6,size_6,pos_6,count_6) reject()
block second(o_7:mutbuf,i_7:usize,r_7:mutbuf,a_7:u64,b_7:u64,q_7:u64,size_7:usize,pos_7:usize,count_7:usize)
  literal16_7:usize = const() {"value":64}
  body_7:usize = int.sub.checked(count_7,literal16_7)
  payload_7:u64 = int.cast(body_7) {"mode":"wrap"}
  header_7:u32 = int.cast(literal16_7) {"mode":"wrap"}
  literal17_7:u64 = const() {"value":3544406910205774152}
  literal18_7:u64 = const() {"value":0}
  literal19_7:u64 = const() {"value":1}
  good_7:bool = call(r_7,header_7,literal17_7,literal18_7,literal19_7,literal19_7,a_7,b_7,q_7,payload_7) {"function":"qmatches"}
  total_7:usize = int.add.checked(size_7,body_7)
  literal20_7:usize = const() {"value":131072}
  bounded_7:bool = compare.le(total_7,literal20_7)
  room_7:usize = buffer.len(o_7)
  end_7:usize = int.add.checked(pos_7,body_7)
  fits_7:bool = compare.le(end_7,room_7)
  space_7:bool = bool.and(bounded_7,fits_7)
  valid_7:bool = bool.and(good_7,space_7)
  branch valid_7 join(o_7,i_7,r_7,total_7,pos_7,body_7,end_7) reject()
block join(o_8:mutbuf,i_8:usize,r_8:mutbuf,total_8:usize,pos_8:usize,body_8:usize,end_8:usize)
  src_8:readbuf = borrow.read(r_8)
  literal21_8:usize = const() {"value":64}
  _ = buffer.copy_range(o_8,src_8,pos_8,literal21_8,body_8)
  _ = loan.end(src_8)
  amount_8:usize = int.sub.checked(total_8,literal21_8)
  length_8:u64 = int.cast(total_8) {"mode":"wrap"}
  payload_8:u64 = int.cast(amount_8) {"mode":"wrap"}
  literal22_8:usize = const() {"value":32}
  phase_8:usize = int.add.checked(i_8,literal22_8)
  tail_8:usize = int.add.checked(i_8,literal21_8)
  _ = buffer.store.u64.le(o_8,i_8,length_8)
  literal23_8:u64 = const() {"value":1}
  _ = buffer.store.u64.le(o_8,phase_8,literal23_8)
  _ = buffer.store.u64.le(o_8,tail_8,payload_8)
  ret(end_8)
block reject()
  literal24_9:usize = const() {"value":0}
  ret(literal24_9)
end
