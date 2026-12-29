fn older_schema(s:readbuf,start:u64,stop:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(s:readbuf,start:u64,stop:u64)
  len:u64 = const() {"value":20}
  prefix:u64 = const() {"value":7595371767660569960}
  middle:u64 = const() {"value":7021788497383009889}
  v6:u64 = const() {"value":913714797}
  v7:u64 = const() {"value":930492013}
  sixth:u64 = call(s,start,stop,len,prefix,middle,v6) {"function":"expand16"}
  seventh:u64 = call(s,start,stop,len,prefix,middle,v7) {"function":"expand16"}
  six:u64 = const() {"value":6}
  seven:u64 = const() {"value":7}
  left:u64 = int.mul.wrap(sixth,six)
  right:u64 = int.mul.wrap(seventh,seven)
  version:u64 = int.add.wrap(left,right)
  ret(version)
end
fn read_schema(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  kind_at:u64 = const() {"value":8}
  kind:u64 = call(w,kind_at) {"function":"f39"}
  ordinary:u64 = const() {"value":301}
  current:bool = compare.eq(kind,ordinary)
  branch current complete(s,w,kind_at,ordinary) older(s,w,kind)
block older(src:readbuf,mem:mutbuf,token:u64)
  first:u64 = const() {"value":24}
  last:u64 = const() {"value":0}
  tag:u64 = const() {"value":1032}
  quote:u64 = const() {"value":32}
  start_at:u64 = call(mem,first) {"function":"f39"}
  stop_at:u64 = call(mem,last) {"function":"f39"}
  bounded:u64 = call(mem,tag) {"function":"f37"}
  quoted:u64 = call(mem,quote) {"function":"f39"}
  span:u64 = int.sub.wrap(stop_at,start_at)
  want:u64 = const() {"value":20}
  generic:u64 = const() {"value":261}
  size_ok:bool = compare.eq(span,want)
  untagged:bool = compare.eq(bounded,last)
  unquoted:bool = compare.eq(quoted,last)
  word:bool = compare.eq(token,generic)
  lexical:bool = bool.and(unquoted,word)
  layout:bool = bool.and(untagged,size_ok)
  ready:bool = bool.and(layout,lexical)
  branch ready match(src,mem,start_at,stop_at,token) reject(mem)
block match(source:readbuf,state:mutbuf,at:u64,end_at:u64,id:u64)
  found:u64 = call(source,at,end_at) {"function":"older_schema"}
  zero:u64 = const() {"value":0}
  known:bool = compare.ne(found,zero)
  branch known complete(source,state,found,id) reject(state)
block complete(data:readbuf,work:mutbuf,version:u64,expected:u64)
  slot:u64 = const() {"value":1048568}
  stored:u64 = call(work,slot,version) {"function":"f36"}
  consumed:u64 = call(data,work,expected) {"function":"f27"}
  ret(consumed)
block reject(errors:mutbuf)
  reason:u64 = const() {"value":45}
  failure:u64 = call(errors,reason) {"function":"f35"}
  ret(failure)
end
fn check_version(w:mutbuf,active:bool,minimum:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,active:bool,minimum:u64)
  branch active check(w,minimum) done()
block check(mem:mutbuf,required:u64)
  slot:u64 = const() {"value":1048568}
  actual:u64 = call(mem,slot) {"function":"f37"}
  valid:bool = compare.ge(actual,required)
  branch valid done() reject(mem)
block done()
  ok:u64 = const() {"value":0}
  ret(ok)
block reject(errors:mutbuf)
  reason:u64 = const() {"value":68}
  failure:u64 = call(errors,reason) {"function":"f35"}
  ret(failure)
end
