hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn unpack(p:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)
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
  size7:usize = call(p7,o7,w7,i7,next7,helper7) {"function":"materialize"}
  c_1_7:usize = const() {"value":0}
  nonempty7:bool = compare.gt(size7,c_1_7)
  branch nonempty7 cache(p7,o7,w7,end7,program7,next7,size7,helper7) reject()
block cache(p8:readbuf,o8:mutbuf,w8:mutbuf,end8:usize,program8:bool,next8:usize,size8:usize,helper8:bool)
  ok8:bool = call(o8,w8,size8,helper8) {"function":"cache"}
  branch ok8 step(p8,o8,w8,next8,end8,program8) reject()
block outer(p9:readbuf,o9:mutbuf,w9:mutbuf,i9:usize,end9:usize,program9:bool)
  c_1_9:u64 = const() {"value":3544415732219595080}
  first9:usize,last9:usize = call(p9,i9,c_1_9) {"function":"payload"}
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
  length10:usize = call(p10,o10,w10,i10,end10,mode10) {"function":"decode"}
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
fn materialize(p:readbuf,o:mutbuf,w:mutbuf,i:usize,end:usize,helper:bool) -> (usize) effects(read,write,trap) entry(start)
block start(p:readbuf,o:mutbuf,w:mutbuf,i:usize,end:usize,helper:bool)
  branch helper helper(p,o,i,end) function(p,o,w,i,end)
block function(p1:readbuf,o1:mutbuf,w1:mutbuf,i1:usize,end1:usize)
  c_1_1:u64 = const() {"value":3544406910205774152}
  first1:usize,last1:usize = call(p1,i1,c_1_1) {"function":"payload"}
  c_2_1:usize = const() {"value":0}
  some1:bool = compare.gt(first1,c_2_1)
  end_ok1:bool = compare.eq(last1,end1)
  valid1:bool = bool.and(some1,end_ok1)
  branch valid1 read(p1,o1,w1,first1,last1) reject()
block read(p2:readbuf,o2:mutbuf,w2:mutbuf,i2:usize,end2:usize)
  zero2:usize = const() {"value":0}
  size2:usize = call(p2,o2,w2,i2,end2,zero2) {"function":"decode"}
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
fn cache(o:mutbuf,w:mutbuf,size:usize,helper:bool) -> (bool) effects(read,write,trap) entry(start)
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
fn handle(o:mutbuf,w:mutbuf,j:usize,id:u64,mode:usize) -> (usize) effects(read,write,trap) entry(start)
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
