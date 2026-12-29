fn decode(s:readbuf,o:mutbuf,w:mutbuf,start:usize,n:usize,object:usize) -> (usize) effects(read,write,trap) entry(begin)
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
  next3:usize,after3:usize = call(s3,o3,w3,i3,j3,n3,v3,tag3,val3) {"function":"scalar"}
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
