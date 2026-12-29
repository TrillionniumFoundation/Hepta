fn actual_type(w:mutbuf,v:u64,fnbase:u64,n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,v:u64,fnbase:u64,n:u64)
  actual:u64 = call(w,v) {"function":"f9"}
  mut:u64 = const() {"value":7}
  writable:bool = compare.eq(actual,mut)
  zero:u64 = const() {"value":0}
  branch writable loop(w,v,fnbase,n,zero,zero) ordinary(actual)
block ordinary(value:u64)
  ret(value)
block loop(state:mutbuf,source:u64,target:u64,length:u64,i:u64,hits:u64)
  more:bool = compare.lt(i,length)
  branch more count(state,source,target,length,i,hits) inspect(state,source,target,length,hits)
block count(data:mutbuf,s:u64,b:u64,size:u64,j:u64,total:u64)
  first:u64 = const() {"value":569344}
  width:u64 = const() {"value":8}
  stride:u64 = int.mul.wrap(j,width)
  offset:u64 = int.add.wrap(first,stride)
  arg:u64 = call(data,offset) {"function":"f37"}
  same:bool = compare.eq(s,arg)
  one:u64 = const() {"value":1}
  plus:u64 = int.add.wrap(total,one)
  found:u64 = select(same,plus,total)
  next:u64 = int.add.wrap(j,one)
  jump loop(data,s,b,size,next,found)
block inspect(ws:mutbuf,ref:u64,base:u64,arity:u64,seen:u64)
  unique:u64 = const() {"value":1}
  single:bool = compare.eq(seen,unique)
  kind:u64 = const() {"value":7}
  branch single ordinary(kind) pair(ws,ref,base,arity,seen)
block pair(mem:mutbuf,view:u64,record:u64,argc:u64,match:u64)
  allowed:bool = call(mem,view,record,argc,match) {"function":"shared_signature"}
  read:u64 = const() {"value":6}
  branch allowed ordinary(read) refuse(mem)
block refuse(errors:mutbuf)
  duplicate:u64 = const() {"value":16}
  failure:u64 = call(errors,duplicate) {"function":"f35"}
  ret(failure)
end
fn shared_signature(w:mutbuf,v:u64,base:u64,n:u64,seen:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,v:u64,base:u64,n:u64,seen:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  six:u64 = const() {"value":6}
  eight:u64 = const() {"value":8}
  sixteen:u64 = const() {"value":16}
  exportfield:u64 = const() {"value":640}
  tailfield:u64 = const() {"value":256}
  hbrfield:u64 = const() {"value":1032}
  exported:u64 = call(w,exportfield) {"function":"f37"}
  tail:u64 = call(w,tailfield) {"function":"f37"}
  hbr:u64 = call(w,hbrfield) {"function":"f37"}
  scalar:bool = compare.eq(exported,one)
  untagged:bool = compare.eq(hbr,zero)
  ordinary:bool = compare.eq(tail,zero)
  exactly:bool = compare.eq(seen,two)
  at_least:bool = compare.ge(n,two)
  at_most:bool = compare.le(n,four)
  three_or_more:bool = compare.ge(n,three)
  prefix:bool = compare.eq(n,four)
  a:bool = bool.and(scalar,untagged)
  b:bool = bool.and(ordinary,exactly)
  c:bool = bool.and(at_least,at_most)
  d:bool = bool.and(a,b)
  profile:bool = bool.and(c,d)
  args:u64 = const() {"value":569344}
  skip:u64 = select(prefix,eight,zero)
  left:u64 = int.add.wrap(args,skip)
  right:u64 = int.add.wrap(left,eight)
  actual0:u64 = call(w,left) {"function":"f37"}
  actual1:u64 = call(w,right) {"function":"f37"}
  first:bool = compare.eq(actual0,v)
  second:bool = compare.eq(actual1,v)
  both:bool = bool.and(first,second)
  argbase:u64 = const() {"value":48}
  typebase:u64 = int.add.wrap(base,argbase)
  lefttype:u64 = int.add.wrap(typebase,skip)
  righttype:u64 = int.add.wrap(lefttype,eight)
  following:u64 = int.add.wrap(lefttype,sixteen)
  declared0:u64 = call(w,lefttype) {"function":"f37"}
  declared1:u64 = call(w,righttype) {"function":"f37"}
  before:u64 = call(w,typebase) {"function":"f37"}
  after:u64 = call(w,following) {"function":"f37"}
  shared0:bool = compare.eq(declared0,six)
  shared1:bool = compare.eq(declared1,six)
  usize0:bool = compare.eq(before,two)
  usize1:bool = compare.eq(after,two)
  yes:bool = const() {"value":true}
  firstok:bool = select(prefix,usize0,yes)
  lastok:bool = select(three_or_more,usize1,yes)
  pair:bool = bool.and(shared0,shared1)
  side:bool = bool.and(firstok,lastok)
  signature:bool = bool.and(pair,side)
  field:u64 = const() {"value":184}
  length:u64 = int.add.wrap(base,field)
  pos0:u64 = int.add.wrap(length,eight)
  pos1:u64 = int.add.wrap(pos0,eight)
  pos2:u64 = int.add.wrap(pos1,eight)
  from0:u64 = int.add.wrap(pos2,eight)
  from1:u64 = int.add.wrap(from0,eight)
  count:u64 = call(w,length) {"function":"f37"}
  result0:u64 = call(w,pos0) {"function":"f37"}
  result1:u64 = call(w,pos1) {"function":"f37"}
  result2:u64 = call(w,pos2) {"function":"f37"}
  origin0:u64 = call(w,from0) {"function":"f37"}
  origin1:u64 = call(w,from1) {"function":"f37"}
  slots2:bool = compare.eq(count,two)
  slots3:bool = compare.eq(count,three)
  byte:bool = compare.eq(result2,four)
  extra:bool = bool.and(slots3,byte)
  width:bool = bool.or(slots2,extra)
  read0:bool = compare.eq(result0,six)
  read1:bool = compare.eq(result1,six)
  views:bool = bool.and(read0,read1)
  bound0:u64 = select(prefix,two,one)
  bound1:u64 = int.add.wrap(bound0,one)
  same0:bool = compare.eq(origin0,bound0)
  same1:bool = compare.eq(origin1,bound1)
  origins:bool = bool.and(same0,same1)
  body:bool = bool.and(views,width)
  results:bool = bool.and(body,origins)
  eligible:bool = bool.and(profile,both)
  params:bool = bool.and(eligible,signature)
  ok:bool = bool.and(params,results)
  ret(ok)
end
