fn registry(s:readbuf,d:mutbuf,n:usize,start:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,d:mutbuf,n:usize,start:usize)
  first:usize = const() {"value":144}
  width:usize = const() {"value":16}
  off:usize = int.add.checked(n,first)
  rows:usize = int.add.checked(off,width)
  list:u64 = const() {"value":5}
  count:u64 = call(s,off,list) {"function":"token"}
  none:u64 = const() {"value":0}
  max:u64 = const() {"value":64}
  low:bool = compare.gt(count,none)
  high:bool = compare.le(count,max)
  valid:bool = bool.and(low,high)
  at:usize = call(d,start,count) {"function":"array"}
  branch valid step(s,d,rows,start,at,count) reject()
block step(s1:readbuf,d1:mutbuf,i1:usize,base1:usize,j1:usize,left1:u64)
  zero1:u64 = const() {"value":0}
  done1:bool = compare.eq(left1,zero1)
  branch done1 finish(s1,d1,i1,base1,j1) guard(s1,d1,i1,base1,j1,left1)
block guard(s2:readbuf,d2:mutbuf,i2:usize,base2:usize,j2:usize,left2:u64)
  limit:usize = const() {"value":384000}
  fits:bool = compare.lt(j2,limit)
  branch fits row(s2,d2,i2,base2,j2,left2) reject()
block row(s3:readbuf,d3:mutbuf,i3:usize,base3:usize,j3:usize,left3:u64)
  next3:usize,stop3:usize = call(s3,d3,i3,j3,base3) {"function":"signature"}
  one3:u64 = const() {"value":1}
  remaining3:u64 = int.sub.checked(left3,one3)
  ok3:bool = compare.gt(stop3,j3)
  branch ok3 step(s3,d3,next3,base3,stop3,remaining3) reject()
block finish(src:readbuf,out:mutbuf,index:usize,begin:usize,stop:usize)
  total:usize = buffer.len(src)
  tokenbytes:usize = const() {"value":16}
  end:usize = int.add.checked(index,tokenbytes)
  exact:bool = compare.eq(total,end)
  five:u64 = const() {"value":5}
  origins:u64 = call(src,index,five) {"function":"token"}
  zero:u64 = const() {"value":0}
  empty:bool = compare.eq(origins,zero)
  complete:bool = bool.and(empty,exact)
  tail:usize = call(out,begin,stop) {"function":"seal"}
  branch complete done(tail) reject()
block done(value:usize)
  ret(value)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn signature(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize)
  kind:u64 = const() {"value":5}
  four:u64 = const() {"value":4}
  fields:u64 = call(s,i,kind) {"function":"token"}
  correct:bool = compare.eq(fields,four)
  three:u64 = const() {"value":3}
  begin:usize = call(d,j,three) {"function":"array"}
  step:usize = const() {"value":16}
  name:usize = int.add.checked(i,step)
  args:usize = int.add.checked(name,step)
  stop:usize = call(s,d,name,begin,limit) {"function":"copy_name"}
  known:bool = compare.gt(stop,begin)
  valid:bool = bool.and(correct,known)
  branch valid params(s,d,args,j,stop,limit) reject()
block params(s1:readbuf,d1:mutbuf,i1:usize,initial1:usize,j1:usize,limit1:usize)
  names1:bool = const() {"value":true}
  end1:usize,next1:usize = call(s1,d1,i1,j1,limit1,names1) {"function":"vector"}
  okay1:bool = compare.gt(next1,j1)
  branch okay1 returns(s1,d1,end1,initial1,next1,limit1) reject()
block returns(s2:readbuf,d2:mutbuf,i2:usize,initial2:usize,j2:usize,limit2:usize)
  names2:bool = const() {"value":false}
  end2:usize,next2:usize = call(s2,d2,i2,j2,limit2,names2) {"function":"vector"}
  okay2:bool = compare.gt(next2,j2)
  branch okay2 reference(s2,d2,end2,initial2,next2,limit2) reject()
block reference(src:readbuf,dst:mutbuf,source:usize,base:usize,end:usize,n:usize)
  zero:u64 = const() {"value":0}
  object:u64 = const() {"value":6}
  ref:u64 = call(src,source,zero) {"function":"token"}
  pos:usize = int.cast(ref) {"mode":"wrap"}
  size:u64 = call(src,pos,object) {"function":"token"}
  extent:usize = int.cast(size) {"mode":"wrap"}
  header:usize = const() {"value":16}
  doc:usize = const() {"value":24}
  room:usize = int.sub.checked(n,header)
  lower:bool = compare.ge(pos,doc)
  upper:bool = compare.le(pos,room)
  left:usize = int.sub.wrap(room,pos)
  fits:bool = compare.le(extent,left)
  within:bool = bool.and(lower,upper)
  accepted:bool = bool.and(within,fits)
  after:usize = int.add.checked(source,header)
  done:usize = call(dst,base,end) {"function":"seal"}
  branch accepted complete(after,done) reject()
block complete(used:usize,written:usize)
  ret(used,written)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn vector(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize,names:bool) -> (usize,usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize,names:bool)
  list:u64 = const() {"value":5}
  count:u64 = call(s,i,list) {"function":"token"}
  maximum:u64 = const() {"value":64}
  fits:bool = compare.le(count,maximum)
  begin:usize = call(d,j,count) {"function":"array"}
  step:usize = const() {"value":16}
  first:usize = int.add.checked(i,step)
  branch fits loop(s,d,first,j,begin,limit,names,count) reject()
block loop(s1:readbuf,d1:mutbuf,i1:usize,base1:usize,j1:usize,end1:usize,n1:bool,left1:u64)
  z1:u64 = const() {"value":0}
  stop1:bool = compare.eq(left1,z1)
  branch stop1 finish(d1,i1,base1,j1) dispatch(s1,d1,i1,base1,j1,end1,n1,left1)
block dispatch(s2:readbuf,d2:mutbuf,i2:usize,base2:usize,j2:usize,end2:usize,n2:bool,left2:u64)
  branch n2 pair(s2,d2,i2,base2,j2,end2,n2,left2) id(s2,d2,i2,base2,j2,j2,end2,n2,left2)
block pair(s3:readbuf,d3:mutbuf,i3:usize,base3:usize,j3:usize,end3:usize,n3:bool,left3:u64)
  tag3:u64 = const() {"value":5}
  two3:u64 = const() {"value":2}
  count3:u64 = call(s3,i3,tag3) {"function":"token"}
  correct3:bool = compare.eq(count3,two3)
  start3:usize = call(d3,j3,two3) {"function":"array"}
  inc3:usize = const() {"value":16}
  ref3:usize = int.add.checked(i3,inc3)
  next3:usize = int.add.checked(ref3,inc3)
  name3:usize = call(s3,d3,ref3,start3,end3) {"function":"copy_name"}
  good3:bool = compare.gt(name3,start3)
  valid3:bool = bool.and(good3,correct3)
  branch valid3 id(s3,d3,next3,base3,j3,name3,end3,n3,left3) reject()
block id(s4:readbuf,d4:mutbuf,i4:usize,base4:usize,start4:usize,j4:usize,end4:usize,n4:bool,left4:u64)
  tag4:u64 = const() {"value":2}
  code4:u64 = call(s4,i4,tag4) {"function":"token"}
  header4:usize = const() {"value":16}
  begin4:usize = int.add.checked(j4,header4)
  _ = buffer.store.u64.le(d4,j4,tag4)
  finish4:usize = call(d4,begin4,code4) {"function":"number"}
  valid4:bool = compare.gt(finish4,begin4)
  branch valid4 pack(s4,d4,i4,base4,start4,j4,finish4,end4,n4,left4) reject()
block pack(s5:readbuf,d5:mutbuf,i5:usize,base5:usize,start5:usize,j5:usize,stop5:usize,end5:usize,n5:bool,left5:u64)
  sealed5:usize = call(d5,j5,stop5) {"function":"seal"}
  next5:usize = call(d5,start5,sealed5) {"function":"seal"}
  step5:usize = const() {"value":16}
  pos5:usize = int.add.checked(i5,step5)
  one5:u64 = const() {"value":1}
  rest5:u64 = int.sub.checked(left5,one5)
  jump loop(s5,d5,pos5,base5,next5,end5,n5,rest5)
block finish(out:mutbuf,offset:usize,initial:usize,length:usize)
  sealed:usize = call(out,initial,length) {"function":"seal"}
  ret(offset,sealed)
block reject()
  bad:usize = const() {"value":0}
  ret(bad,bad)
end
fn copy_name(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize)
  zero:u64 = const() {"value":0}
  text:u64 = const() {"value":4}
  address:u64 = call(s,i,zero) {"function":"token"}
  pos:usize = int.cast(address) {"mode":"wrap"}
  n:u64 = call(s,pos,text) {"function":"token"}
  length:usize = int.cast(n) {"mode":"wrap"}
  max:u64 = const() {"value":128}
  nonempty:bool = compare.gt(n,zero)
  bounded:bool = compare.le(n,max)
  valid:bool = bool.and(nonempty,bounded)
  h:usize = const() {"value":16}
  first:usize = const() {"value":24}
  bytes:usize = int.add.wrap(length,h)
  left:usize = int.sub.wrap(limit,pos)
  lower:bool = compare.ge(pos,first)
  upper:bool = compare.le(pos,limit)
  room:bool = compare.ge(left,bytes)
  inside:bool = bool.and(lower,upper)
  complete:bool = bool.and(inside,room)
  ok:bool = bool.and(valid,complete)
  branch ok copy(s,d,pos,j,bytes) reject()
block copy(src:readbuf,dst:mutbuf,offset:usize,at:usize,count:usize)
  _ = buffer.copy_range(dst,src,at,offset,count)
  end:usize = int.add.checked(at,count)
  ret(end)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn array(d:mutbuf,at:usize,count:u64) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,count:u64)
  list:u64 = const() {"value":5}
  eight:u64 = const() {"value":8}
  step:usize = const() {"value":8}
  size:usize = int.add.checked(at,step)
  payload:usize = int.add.checked(size,step)
  body:usize = int.add.checked(payload,step)
  _ = buffer.store.u64.le(d,at,list)
  _ = buffer.store.u64.le(d,size,eight)
  _ = buffer.store.u64.le(d,payload,count)
  ret(body)
end
fn seal(d:mutbuf,begin:usize,stop:usize) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,begin:usize,stop:usize)
  eight:usize = const() {"value":8}
  at:usize = int.add.checked(begin,eight)
  data:usize = int.add.checked(at,eight)
  bytes:usize = int.sub.checked(stop,data)
  size:u64 = int.cast(bytes) {"mode":"wrap"}
  _ = buffer.store.u64.le(d,at,size)
  ret(stop)
end
