fn command(s:readbuf,d:mutbuf,t:mutbuf,v:u64) -> (usize) effects(read,write,trap) entry(start)
block start(s:readbuf,d:mutbuf,t:mutbuf,v:u64)
  ref:usize = const() {"value":104}
  id:u64 = buffer.load.u64.le(d,ref)
  p1:usize = const() {"value":112}
  p2:usize = const() {"value":120}
  p3:usize = const() {"value":128}
  p4:usize = const() {"value":136}
  word1:u64 = buffer.load.u64.le(d,p1)
  flag1:u64 = buffer.load.u64.le(d,p2)
  word2:u64 = buffer.load.u64.le(d,p3)
  flag2:u64 = buffer.load.u64.le(d,p4)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  valid1:bool = compare.eq(word1,three)
  valid2:bool = compare.eq(word2,three)
  chain:bool = compare.ge(v,two)
  partial:bool = compare.eq(v,three)
  want1:u64 = select(chain,one,zero)
  want2:u64 = select(partial,one,zero)
  good1:bool = compare.eq(flag1,want1)
  good2:bool = compare.eq(flag2,want2)
  first:bool = bool.and(valid1,good1)
  second:bool = bool.and(valid2,good2)
  both:bool = bool.and(first,second)
  original:usize = buffer.len(s)
  index:usize = int.cast(id) {"mode":"wrap"}
  header:usize = const() {"value":24}
  room:usize = int.sub.wrap(original,header)
  inside:bool = compare.le(index,room)
  ok:bool = bool.and(both,inside)
  branch ok check(s,d,t,index,chain,partial) reject()
block check(data:readbuf,buf:mutbuf,work:mutbuf,offset:usize,recursive:bool,records:bool)
  kind:u64 = buffer.load.u64.le(data,offset)
  list:u64 = const() {"value":5}
  array:bool = compare.eq(kind,list)
  branch array write(data,buf,work,offset,recursive,records) reject()
block write(src:readbuf,out:mutbuf,stack:mutbuf,at:usize,allow:bool,advanced:bool)
  a:usize = const() {"value":0}
  b:usize = const() {"value":8}
  c:usize = const() {"value":16}
  e:usize = const() {"value":24}
  val1:u64 = const() {"value":7575681442780226171}
  val2:u64 = const() {"value":7306002068453747054}
  val3:u64 = const() {"value":7957695015292922214}
  val4:u64 = const() {"value":3809907}
  _ = buffer.store.u64.le(out,a,val1)
  _ = buffer.store.u64.le(out,b,val2)
  _ = buffer.store.u64.le(out,c,val3)
  _ = buffer.store.u64.le(out,e,val4)
  stop:usize = call(src,out,stack,at) {"function":"definitions"}
  got:bool = compare.gt(stop,a)
  branch got finish(out,stop,allow,advanced) reject()
block finish(target:mutbuf,pos:usize,x:bool,y:bool)
  next:usize = call(target,pos,x,y) {"function":"trailer"}
  ret(next)
block reject()
  bad:usize = const() {"value":0}
  ret(bad)
end
fn trailer(d:mutbuf,at:usize,x:bool,y:bool) -> (usize) effects(read,write,trap) entry(start)
block start(d:mutbuf,at:usize,x:bool,y:bool)
  eight:usize = const() {"value":8}
  sixteen:usize = const() {"value":16}
  size:usize = const() {"value":19}
  four:usize = const() {"value":4}
  five:usize = const() {"value":5}
  one:usize = const() {"value":1}
  val1:u64 = const() {"value":8318840531470918188}
  val2:u64 = const() {"value":7593465222734902889}
  val3:u64 = const() {"value":3809902}
  val4:u64 = const() {"value":7019269528843461164}
  val5:u64 = const() {"value":7237970023832248172}
  val6:u64 = const() {"value":3809907}
  yes:u64 = const() {"value":1702195828}
  no:u64 = const() {"value":435728179558}
  close:u8 = const() {"value":125}
  chain:u64 = select(x,yes,no)
  chain_len:usize = select(x,four,five)
  partial:u64 = select(y,yes,no)
  partial_len:usize = select(y,four,five)
  pos2:usize = int.add.checked(at,eight)
  pos3:usize = int.add.checked(at,sixteen)
  pos4:usize = int.add.checked(at,size)
  _ = buffer.store.u64.le(d,at,val1)
  _ = buffer.store.u64.le(d,pos2,val2)
  _ = buffer.store.u64.le(d,pos3,val3)
  _ = buffer.store.u64.le(d,pos4,chain)
  start2:usize = int.add.checked(pos4,chain_len)
  pos6:usize = int.add.checked(start2,eight)
  pos7:usize = int.add.checked(start2,sixteen)
  pos8:usize = int.add.checked(start2,size)
  _ = buffer.store.u64.le(d,start2,val4)
  _ = buffer.store.u64.le(d,pos6,val5)
  _ = buffer.store.u64.le(d,pos7,val6)
  _ = buffer.store.u64.le(d,pos8,partial)
  last:usize = int.add.checked(pos8,partial_len)
  _ = buffer.store(d,last,close)
  done:usize = int.add.checked(last,one)
  ret(done)
end
fn definitions(s:readbuf,o:mutbuf,w:mutbuf,start:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,w:mutbuf,start:usize)
  base:usize = const() {"value":4096}
  n:usize = buffer.len(s)
  prefix:usize = const() {"value":27}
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
  branch text3 string(s3,o3,w3,p3,j3,sp3,stop3,n3) container(s3,o3,w3,p3,j3,sp3,stop3,n3,tag3)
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
  simple5:bool = call(s5,p5,stop5) {"function":"plain"}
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
fn plain(src:readbuf,first:usize,last:usize) -> (bool) effects(read,write,trap) entry(init)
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
