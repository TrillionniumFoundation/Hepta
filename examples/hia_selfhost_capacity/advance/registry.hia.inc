0 1774 0
3682 3735 54
  flag:u64 = call(input,at,one) {"function":"lookup"}
5514 5949 444
  a0:u64 = call(s,at,magic) {"function":"lookup"}
  a1:u64 = call(s,i1,zero) {"function":"lookup"}
  a2:u64 = call(s,i2,zero) {"function":"lookup"}
  a3:u64 = call(s,i3,request) {"function":"lookup"}
  a4:u64 = call(s,i4,five) {"function":"lookup"}
  a5:u64 = call(s,i5,two) {"function":"lookup"}
  a6:u64 = call(s,i6,two) {"function":"lookup"}
  a7:u64 = call(s,i7,three) {"function":"lookup"}
  a8:u64 = call(s,i8,zero) {"function":"lookup"}
6675 6760 86
fn lookup(s:readbuf,at:usize,kind:u64) -> (u64) effects(read,write,trap) entry(start)
7792 7844 53
  count:u64 = call(s,off,list) {"function":"lookup"}
9134 9192 59
  origins:u64 = call(src,index,five) {"function":"lookup"}
9742 9793 52
  fields:u64 = call(s,i,kind) {"function":"lookup"}
10356 10437 82
  end1:usize,next1:usize = call(s1,d1,i1,j1,limit1,names1) {"function":"collect"}
10661 10742 82
  end2:usize,next2:usize = call(s2,d2,i2,j2,limit2,names2) {"function":"collect"}
10996 11051 56
  ref:u64 = call(src,source,zero) {"function":"lookup"}
11095 11150 56
  size:u64 = call(src,pos,object) {"function":"lookup"}
11815 11939 125
fn collect(s:readbuf,d:mutbuf,i:usize,j:usize,limit:usize,names:bool) -> (usize,usize) effects(read,write,trap) entry(start)
12043 12093 51
  count:u64 = call(s,i,list) {"function":"lookup"}
12946 12999 54
  count3:u64 = call(s3,i3,tag3) {"function":"lookup"}
13572 13624 53
  code4:u64 = call(s4,i4,tag4) {"function":"lookup"}
14817 14869 53
  address:u64 = call(s,i,zero) {"function":"lookup"}
14917 14965 49
  n:u64 = call(s,pos,text) {"function":"lookup"}
18655 21641 0
22573 321066 0
