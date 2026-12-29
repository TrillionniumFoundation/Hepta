fn expand16(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64,v2:u64,v3:u64,v4:u64,v5:u64,v6:u64)
  v7:bool = compare.gt(v1,v2)
  v8:u64 = int.sub.wrap(v2,v1)
  v9:bool = compare.lt(v8,v3)
  v10:bool = bool.or(v7,v9)
  branch v10 b1(v0) b2(v0,v1,v3,v4,v5,v6)
block b1(v11:readbuf)
  v25:u64 = const() {"value":0}
  ret(v25)
block b2(v18:readbuf,v19:u64,v21:u64,v22:u64,v23:u64,v24:u64)
  v26:u64 = const() {"value":0}
  jump b3(v18,v19,v21,v22,v23,v24,v26)
block b3(v27:readbuf,v28:u64,v30:u64,v31:u64,v32:u64,v33:u64,v34:u64)
  v35:bool = compare.lt(v34,v30)
  branch v35 b4(v27,v28,v30,v31,v32,v33,v34) b5(v27)
block b4(v36:readbuf,v37:u64,v39:u64,v40:u64,v41:u64,v42:u64,v43:u64)
  v52:u64 = const() {"value":8}
  v53:u64 = int.mul.wrap(v43,v52)
  v54:bool = compare.ge(v43,v52)
  branch v54 b6(v36,v37,v39,v40,v41,v42,v43) b8(v36,v37,v39,v40,v41,v42,v43,v40,v53)
block b5(v44:readbuf)
  v155:u64 = const() {"value":1}
  ret(v155)
block b6(v55:readbuf,v56:u64,v58:u64,v59:u64,v60:u64,v61:u64,v62:u64)
  v75:u64 = const() {"value":8}
  v76:u64 = int.sub.wrap(v62,v75)
  v77:u64 = int.mul.wrap(v76,v75)
  jump b8(v55,v56,v58,v59,v60,v61,v62,v60,v77)
block b8(v78:readbuf,v79:u64,v81:u64,v82:u64,v83:u64,v84:u64,v85:u64,v86:u64,v87:u64)
  v88:u64 = const() {"value":16}
  v89:bool = compare.ge(v85,v88)
  branch v89 b9(v78,v79,v81,v82,v83,v84,v85) b11(v78,v79,v81,v82,v83,v84,v85,v86,v87)
block b9(v90:readbuf,v91:u64,v93:u64,v94:u64,v95:u64,v96:u64,v97:u64)
  v110:u64 = const() {"value":16}
  v111:u64 = int.sub.wrap(v97,v110)
  v112:u64 = const() {"value":8}
  v113:u64 = int.mul.wrap(v111,v112)
  jump b11(v90,v91,v93,v94,v95,v96,v97,v96,v113)
block b11(v114:readbuf,v115:u64,v117:u64,v118:u64,v119:u64,v120:u64,v121:u64,v122:u64,v123:u64)
  v124:u64 = int.add.wrap(v115,v121)
  v125:usize = int.cast(v124) {"mode":"wrap"}
  v126:u8 = buffer.load(v114,v125)
  v127:u64 = int.cast(v126) {"mode":"wrap"}
  v128:u64 = int.shr.checked(v122,v123)
  v129:u64 = const() {"value":255}
  v130:u64 = bit.and(v128,v129)
  v131:bool = compare.ne(v127,v130)
  branch v131 b12(v114) b13(v114,v115,v117,v118,v119,v120,v121)
block b12(v132:readbuf)
  v152:u64 = const() {"value":0}
  ret(v152)
block b13(v142:readbuf,v143:u64,v145:u64,v146:u64,v147:u64,v148:u64,v149:u64)
  v153:u64 = const() {"value":1}
  v154:u64 = int.add.wrap(v149,v153)
  jump b3(v142,v143,v145,v146,v147,v148,v154)
end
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
  origins_at:u64 = const() {"value":272}
  from0:u64 = int.add.wrap(base,origins_at)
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
fn allow_extra(w:mutbuf,i:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,i:u64,t:u64)
  last:u64 = const() {"value":18}
  inrange:bool = compare.lt(i,last)
  word:u64 = const() {"value":1}
  flag:u64 = const() {"value":5}
  integer:bool = compare.eq(t,word)
  boolean:bool = compare.eq(t,flag)
  scalar:bool = bool.or(integer,boolean)
  fits:bool = bool.and(inrange,scalar)
  schema:u64 = const() {"value":1048568}
  revision:u64 = call(w,schema) {"function":"f37"}
  v9:u64 = const() {"value":9}
  current:bool = compare.eq(revision,v9)
  abi:u64 = const() {"value":1032}
  tag:u64 = call(w,abi) {"function":"f37"}
  zero:u64 = const() {"value":0}
  untagged:bool = compare.eq(tag,zero)
  profile:bool = bool.and(current,untagged)
  release:bool = bool.and(profile,fits)
  selected:u64 = call(w) {"function":"tuple_limit"}
  enabled:bool = compare.eq(selected,flag)
  six:u64 = const() {"value":6}
  legacy:bool = compare.eq(revision,six)
  earlier:bool = bool.and(enabled,legacy)
  mode:bool = bool.and(earlier,untagged)
  low:u64 = const() {"value":2}
  extra:u64 = const() {"value":13}
  limit:u64 = const() {"value":25}
  tail:bool = compare.lt(i,limit)
  start_type:bool = compare.ge(t,low)
  end_type:bool = compare.le(t,flag)
  small:bool = bool.and(start_type,end_type)
  signed:bool = compare.eq(t,extra)
  pure:bool = bool.or(small,signed)
  valid:bool = bool.and(tail,pure)
  admitted:bool = bool.and(mode,valid)
  ok:bool = bool.or(release,admitted)
  ret(ok)
end
fn parameter_limit(w:mutbuf,signature:u64,i:u64,t:u64,record:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,signature:u64,i:u64,t:u64,record:u64)
  old:u64 = const() {"value":16}
  extra:bool = compare.ge(i,old)
  branch extra check(w,signature,i,t,record) normal()
block normal()
  valid:bool = const() {"value":false}
  ret(valid)
block check(data:mutbuf,mode:u64,index:u64,kind:u64,fnbase:u64)
  zero:u64 = const() {"value":0}
  blockmode:bool = compare.eq(mode,zero)
  current:u64 = const() {"value":96}
  ordinal:u64 = call(data,current) {"function":"f39"}
  offset:u64 = const() {"value":264}
  field:u64 = int.add.wrap(fnbase,offset)
  entryid:u64 = call(data,field) {"function":"f37"}
  internal:bool = compare.ne(ordinal,entryid)
  allowed:bool = call(data,index,kind) {"function":"allow_extra"}
  slot:bool = bool.and(blockmode,internal)
  fits:bool = bool.and(slot,allowed)
  one:u64 = const() {"value":1}
  header:bool = compare.eq(mode,one)
  use:bool = bool.or(header,blockmode)
  candidate:bool = call(data,index,kind) {"function":"extra_param"}
  extended:bool = bool.and(use,candidate)
  accept:bool = bool.or(fits,extended)
  reject:bool = bool.not(accept)
  ret(reject)
end
fn param_type_at(base:u64,i:u64) -> (u64) effects(read,write,trap) entry(start)
block start(base:u64,i:u64)
  width:u64 = const() {"value":8}
  sixteen:u64 = const() {"value":16}
  first:bool = compare.lt(i,sixteen)
  branch first inline(base,i,width) overflow(base,i,width,sixteen)
block inline(row:u64,index:u64,step:u64)
  at:u64 = const() {"value":48}
  start_at:u64 = int.add.checked(row,at)
  distance:u64 = int.mul.checked(index,step)
  slot:u64 = int.add.checked(start_at,distance)
  ret(slot)
block overflow(record:u64,n:u64,size:u64,skip:u64)
  first_row:u64 = const() {"value":4096}
  stride:u64 = const() {"value":320}
  distance_to_row:u64 = int.sub.checked(record,first_row)
  ordinal:u64 = int.div.checked(distance_to_row,stride)
  slots:u64 = const() {"value":9}
  start_slot:u64 = int.mul.checked(ordinal,slots)
  extra:u64 = int.sub.checked(n,skip)
  number:u64 = int.add.checked(start_slot,extra)
  offset:u64 = int.mul.checked(number,size)
  table:u64 = const() {"value":507904}
  address:u64 = int.add.checked(table,offset)
  ret(address)
end
fn extra_param(w:mutbuf,index:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,index:u64,t:u64)
  limit:u64 = const() {"value":25}
  six:u64 = const() {"value":6}
  one:u64 = const() {"value":1}
  mode:u64 = call(w) {"function":"tuple_limit"}
  ordinary:bool = compare.eq(mode,six)
  fits:bool = compare.lt(index,limit)
  kind:u64 = call(t) {"function":"f98"}
  scalar:bool = compare.eq(kind,one)
  suitable:bool = bool.and(scalar,fits)
  permit:bool = bool.and(ordinary,suitable)
  ret(permit)
end
fn argument_limit(w:mutbuf,mode:u64,i:u64,t:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,mode:u64,i:u64,t:u64)
  old:u64 = const() {"value":16}
  extra:bool = compare.ge(i,old)
  branch extra check(w,mode,i,t) normal()
block normal()
  valid:bool = const() {"value":false}
  ret(valid)
block check(data:mutbuf,selector:u64,index:u64,kind:u64)
  one:u64 = const() {"value":1}
  edge:bool = compare.eq(selector,one)
  allowed:bool = call(data,index,kind) {"function":"allow_extra"}
  fits:bool = bool.and(edge,allowed)
  two:u64 = const() {"value":2}
  invoke:bool = compare.eq(selector,two)
  use:bool = bool.or(edge,invoke)
  candidate:bool = call(data,index,kind) {"function":"extra_param"}
  extended:bool = bool.and(use,candidate)
  accept:bool = bool.or(fits,extended)
  reject:bool = bool.not(accept)
  ret(reject)
end
fn graph_count(n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(n:u64)
  limit:u64 = const() {"value":16}
  wide:bool = compare.gt(n,limit)
  count:u64 = select(wide,limit,n)
  ret(count)
end
fn slot_address(base:u64,i:u64) -> (u64) effects(read,write,trap) entry(start)
block start(base:u64,i:u64)
  sixteen:u64 = const() {"value":16}
  offset:u64 = int.mul.wrap(i,sixteen)
  extra:bool = compare.ge(i,sixteen)
  branch extra tail(base,offset) ordinary(base,offset)
block ordinary(record:u64,inrow:u64)
  first:u64 = const() {"value":32}
  data:u64 = int.add.wrap(record,first)
  address:u64 = int.add.wrap(data,inrow)
  ret(address)
block tail(row:u64,full:u64)
  blocks:u64 = const() {"value":1048576}
  stride:u64 = const() {"value":320}
  delta:u64 = int.sub.wrap(row,blocks)
  number:u64 = int.div.checked(delta,stride)
  startaddr:u64 = const() {"value":65536}
  width:u64 = const() {"value":144}
  distance:u64 = int.mul.wrap(number,width)
  extra_start:u64 = int.add.wrap(startaddr,distance)
  old:u64 = const() {"value":256}
  within:u64 = int.sub.wrap(full,old)
  location:u64 = int.add.wrap(extra_start,within)
  ret(location)
end
fn has_selection(s:readbuf) -> (bool) effects(read,write,trap) entry(start)
block start(s:readbuf)
  n:usize = buffer.len(s)
  width:usize = const() {"value":8}
  enough:bool = compare.ge(n,width)
  branch enough inspect(s) absent()
block inspect(data:readbuf)
  zero:usize = const() {"value":0}
  marker:u64 = const() {"value":2914801418683578469}
  first:u64 = buffer.load.u64.le(data,zero)
  explicit:bool = compare.eq(first,marker)
  profile:u64 = call(data) {"function":"borrowed_mode"}
  absent_mode:u64 = const() {"value":0}
  bridge:bool = compare.ne(profile,absent_mode)
  selected:bool = bool.or(explicit,bridge)
  ret(selected)
block absent()
  missing:bool = const() {"value":false}
  ret(missing)
end
fn module_start(s:readbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf)
  selected:bool = call(s) {"function":"has_selection"}
  n:usize = buffer.len(s)
  zero:usize = const() {"value":0}
  first:usize = const() {"value":8}
  branch selected scan(s,n,first) finish(zero)
block scan(data:readbuf,size:usize,i:usize)
  more:bool = compare.lt(i,size)
  branch more byte(data,size,i) finish(i)
block byte(src:readbuf,count:usize,at:usize)
  ch:u8 = buffer.load(src,at)
  lf:u8 = const() {"value":10}
  found:bool = compare.eq(ch,lf)
  one:usize = const() {"value":1}
  next:usize = int.add.wrap(at,one)
  branch found finish(next) scan(src,count,next)
block finish(pos:usize)
  result:u64 = int.cast(pos) {"mode":"wrap"}
  ret(result)
end
fn begin_header(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  token:u64 = call(s,w) {"function":"f30"}
  prepared:u64 = call(s,w) {"function":"begin_borrow"}
  selected:bool = call(s) {"function":"has_selection"}
  branch selected read(s,w) normal(token)
block normal(first:u64)
  ret(first)
block read(source:readbuf,state:mutbuf)
  exports:u64 = call(source,state) {"function":"f120"}
  ret(exports)
end
fn end_header(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  selected:bool = call(s) {"function":"has_selection"}
  branch selected verify(w) normal(s,w)
block normal(source:readbuf,state:mutbuf)
  exports:u64 = call(source,state) {"function":"f120"}
  ret(exports)
block verify(data:mutbuf)
  mark:u64 = const() {"value":640}
  mode:u64 = const() {"value":232}
  token:u64 = const() {"value":8}
  active:u64 = call(data,mark) {"function":"f37"}
  target:u64 = call(data,mode) {"function":"f39"}
  next:u64 = call(data,token) {"function":"f39"}
  enabled:u64 = const() {"value":1}
  declaration:u64 = const() {"value":397}
  present:bool = compare.eq(active,enabled)
  elf:bool = compare.eq(target,enabled)
  single:bool = compare.ne(next,declaration)
  allowed:bool = bool.and(present,elf)
  permitted:bool = bool.and(allowed,single)
  branch permitted success(data) fail(data)
block success(state2:mutbuf)
  ok:u64 = call(state2) {"function":"finish_borrow"}
  ret(ok)
block fail(errors:mutbuf)
  reason:u64 = const() {"value":68}
  rejected:u64 = call(errors,reason) {"function":"f35"}
  ret(rejected)
end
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
fn tuple_limit(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  schema:u64 = const() {"value":1048568}
  mark:u64 = const() {"value":640}
  target:u64 = const() {"value":232}
  version:u64 = call(w,schema) {"function":"f37"}
  explicit:u64 = call(w,mark) {"function":"f37"}
  format:u64 = call(w,target) {"function":"f39"}
  six:u64 = const() {"value":6}
  seven:u64 = const() {"value":7}
  one:u64 = const() {"value":1}
  early:bool = compare.eq(version,six)
  later:bool = compare.eq(version,seven)
  admitted:bool = bool.or(early,later)
  selected:bool = compare.eq(explicit,one)
  elf:bool = compare.eq(format,one)
  restricted:bool = bool.and(selected,elf)
  old_profile:bool = bool.and(admitted,restricted)
  current:u64 = const() {"value":9}
  none:u64 = const() {"value":0}
  local_schema:bool = compare.eq(version,current)
  exec_format:u64 = const() {"value":2}
  executable:bool = compare.eq(format,exec_format)
  local_target:bool = bool.and(local_schema,executable)
  tag_at:u64 = const() {"value":1032}
  tag:u64 = call(w,tag_at) {"function":"f37"}
  untagged:bool = compare.eq(tag,none)
  local:bool = bool.and(local_target,untagged)
  expanded:bool = bool.or(old_profile,local)
  ordinary:u64 = const() {"value":3}
  extended:u64 = const() {"value":5}
  limit:u64 = select(expanded,extended,ordinary)
  size:u64 = select(local,six,limit)
  ret(size)
end
fn six_scalar(w:mutbuf,base:u64,n:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,base:u64,n:u64)
  six:u64 = const() {"value":6}
  check:bool = compare.eq(n,six)
  first:u64 = const() {"value":192}
  last:u64 = const() {"value":240}
  branch check scan(w,base,first,last) done()
block scan(m:mutbuf,b:u64,i:u64,stop:u64)
  p:u64 = int.add.wrap(b,i)
  t:u64 = call(m,p) {"function":"f37"}
  valid:u64 = call(t) {"function":"f98"}
  one:u64 = const() {"value":1}
  scalar:bool = compare.eq(valid,one)
  branch scalar advance(m,b,i,stop) reject(m)
block advance(d:mutbuf,row:u64,index:u64,limit:u64)
  eight:u64 = const() {"value":8}
  next:u64 = int.add.wrap(index,eight)
  more:bool = compare.lt(next,limit)
  branch more scan(d,row,next,limit) done()
block reject(state:mutbuf)
  code:u64 = const() {"value":3}
  refused:u64 = call(state,code) {"function":"f35"}
  ret(refused)
block done()
  zero:u64 = const() {"value":0}
  ret(zero)
end
fn result_prefix(index:u64) -> (u64) effects(read,write,trap) entry(start)
block start(index:u64)
  three:u64 = const() {"value":3}
  wide:bool = compare.ge(index,three)
  normal:u64 = const() {"value":296}
  extra:u64 = const() {"value":1072}
  prefix:u64 = select(wide,extra,normal)
  ret(prefix)
end
fn result_stack(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  slot:u64 = const() {"value":288}
  count:u64 = call(w,slot) {"function":"f37"}
  three:u64 = const() {"value":3}
  wide:bool = compare.gt(count,three)
  normal:u64 = const() {"value":512}
  extra:u64 = const() {"value":496}
  at:u64 = select(wide,extra,normal)
  six:u64 = const() {"value":6}
  larger:bool = compare.eq(count,six)
  begin:u64 = const() {"value":480}
  offset:u64 = select(larger,begin,at)
  ret(offset)
end
fn borrowed_mode(s:readbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf)
  len:usize = buffer.len(s)
  eight:usize = const() {"value":8}
  enough:bool = compare.ge(len,eight)
  branch enough inspect(s) empty()
block empty()
  absent:u64 = const() {"value":0}
  ret(absent)
block inspect(src:readbuf)
  zero:usize = const() {"value":0}
  head:u64 = buffer.load.u64.le(src,zero)
  bufread:u64 = const() {"value":2910558347527091554}
  bufpair:u64 = const() {"value":2914507776080639330}
  bufseed:u64 = const() {"value":2910562745590379874}
  bufat64:u64 = const() {"value":2897000333784282466}
  bufedit:u64 = const() {"value":2915070738734413154}
  bufword:u64 = const() {"value":2910577082258322786}
  read_mode:bool = compare.eq(head,bufread)
  pair_mode:bool = compare.eq(head,bufpair)
  seed_mode:bool = compare.eq(head,bufseed)
  index_mode:bool = compare.eq(head,bufat64)
  edit_mode:bool = compare.eq(head,bufedit)
  word_mode:bool = compare.eq(head,bufword)
  none:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  a:u64 = select(read_mode,one,none)
  b:u64 = select(pair_mode,two,a)
  c:u64 = select(seed_mode,three,b)
  d:u64 = select(index_mode,four,c)
  e:u64 = select(edit_mode,five,d)
  selected:u64 = select(word_mode,six,e)
  ret(selected)
end
fn begin_borrow(s:readbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf)
  mode:u64 = call(s) {"function":"borrowed_mode"}
  slot:u64 = const() {"value":1200}
  none:u64 = const() {"value":0}
  stored:u64 = call(w,slot,mode) {"function":"f36"}
  chosen:bool = compare.ne(mode,none)
  branch chosen list(w) ordinary()
block list(state:mutbuf)
  token:u64 = const() {"value":8}
  exports:u64 = const() {"value":397}
  consumed:u64 = call(state,token,exports) {"function":"f38"}
  ret(consumed)
block ordinary()
  ok:u64 = const() {"value":0}
  ret(ok)
end
fn finish_borrow(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  slot:u64 = const() {"value":1200}
  mode:u64 = call(w,slot) {"function":"f37"}
  none:u64 = const() {"value":0}
  selected:bool = compare.ne(mode,none)
  branch selected check(w,mode) ordinary()
block ordinary()
  ok:u64 = const() {"value":0}
  ret(ok)
block check(state:mutbuf,kind:u64)
  schema:u64 = const() {"value":1048568}
  count_at:u64 = const() {"value":648}
  version:u64 = call(state,schema) {"function":"f37"}
  count:u64 = call(state,count_at) {"function":"f37"}
  one:u64 = const() {"value":1}
  three:u64 = const() {"value":3}
  eight:u64 = const() {"value":8}
  nine:u64 = const() {"value":9}
  single:bool = compare.eq(count,one)
  older:bool = compare.eq(version,eight)
  current:bool = compare.eq(version,nine)
  simple:bool = compare.ne(kind,three)
  prior:bool = bool.and(older,simple)
  valid:bool = bool.or(prior,current)
  admitted:bool = bool.and(single,valid)
  branch admitted set(state) reject(state)
block set(data:mutbuf)
  mark:u64 = const() {"value":640}
  borrowed:u64 = const() {"value":2}
  applied:u64 = call(data,mark,borrowed) {"function":"f36"}
  ret(applied)
block reject(errors:mutbuf)
  reason:u64 = const() {"value":68}
  failed:u64 = call(errors,reason) {"function":"f35"}
  ret(failed)
end
fn borrow_destination(w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf)
  field:u64 = const() {"value":1200}
  phase_at:u64 = const() {"value":48}
  mode:u64 = call(w,field) {"function":"f37"}
  phase:u64 = call(w,phase_at) {"function":"f39"}
  zero:u64 = const() {"value":0}
  chosen:bool = compare.ne(mode,zero)
  ready:bool = compare.ne(phase,zero)
  target:bool = bool.and(chosen,ready)
  branch target resolve(w) first(zero)
block resolve(state:mutbuf)
  address:u64 = const() {"value":1010472}
  index:u64 = call(state,address) {"function":"f37"}
  ret(index)
block first(default_entry:u64)
  ret(default_entry)
end
fn borrow_signature(w:mutbuf,base:u64,kind:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,base:u64,kind:u64)
  one:u64 = const() {"value":1}
  two:u64 = const() {"value":2}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  seven:u64 = const() {"value":7}
  ten:u64 = const() {"value":10}
  fourteen:u64 = const() {"value":14}
  lo:bool = compare.ge(kind,one)
  hi:bool = compare.le(kind,six)
  known:bool = bool.and(lo,hi)
  read_mode:bool = compare.eq(kind,one)
  pair_mode:bool = compare.eq(kind,two)
  seed_mode:bool = compare.eq(kind,three)
  index_mode:bool = compare.eq(kind,four)
  edit_mode:bool = compare.eq(kind,five)
  word_mode:bool = compare.eq(kind,six)
  read_only:bool = bool.or(read_mode,index_mode)
  mutable:bool = bool.or(edit_mode,word_mode)
  pair:bool = bool.or(pair_mode,index_mode)
  small:u64 = select(pair,two,one)
  medium:u64 = select(seed_mode,three,small)
  expected_count:u64 = select(edit_mode,four,medium)
  expected_first:u64 = select(mutable,seven,six)
  index_second:bool = bool.or(index_mode,edit_mode)
  required_second:u64 = select(index_second,two,seven)
  expected_third:u64 = select(seed_mode,three,four)
  expected_return:u64 = select(word_mode,one,three)
  expected_effects:u64 = select(read_only,ten,fourteen)
  count_field:u64 = const() {"value":24}
  return_field:u64 = const() {"value":32}
  first_field:u64 = const() {"value":48}
  second_field:u64 = const() {"value":56}
  third_field:u64 = const() {"value":64}
  fourth_field:u64 = const() {"value":72}
  effects_field:u64 = const() {"value":176}
  length_field:u64 = const() {"value":184}
  count_at:u64 = int.add.wrap(base,count_field)
  return_at:u64 = int.add.wrap(base,return_field)
  first_at:u64 = int.add.wrap(base,first_field)
  second_at:u64 = int.add.wrap(base,second_field)
  third_at:u64 = int.add.wrap(base,third_field)
  fourth_at:u64 = int.add.wrap(base,fourth_field)
  effects_at:u64 = int.add.wrap(base,effects_field)
  length_at:u64 = int.add.wrap(base,length_field)
  count:u64 = call(w,count_at) {"function":"f37"}
  value:u64 = call(w,return_at) {"function":"f37"}
  first:u64 = call(w,first_at) {"function":"f37"}
  second:u64 = call(w,second_at) {"function":"f37"}
  third:u64 = call(w,third_at) {"function":"f37"}
  fourth:u64 = call(w,fourth_at) {"function":"f37"}
  effects:u64 = call(w,effects_at) {"function":"f37"}
  results:u64 = call(w,length_at) {"function":"f37"}
  arity:bool = compare.eq(count,expected_count)
  only:bool = compare.eq(results,one)
  scalar:bool = compare.eq(value,expected_return)
  allowed:bool = compare.eq(effects,expected_effects)
  a:bool = compare.eq(first,expected_first)
  second_equal:bool = compare.eq(second,required_second)
  third_equal:bool = compare.eq(third,expected_third)
  fourth_equal:bool = compare.eq(fourth,five)
  skip_b:bool = compare.lt(count,two)
  skip_c:bool = compare.lt(count,three)
  skip_d:bool = compare.lt(count,four)
  b:bool = bool.or(skip_b,second_equal)
  c:bool = bool.or(skip_c,third_equal)
  d:bool = bool.or(skip_d,fourth_equal)
  left:bool = bool.and(a,b)
  right:bool = bool.and(c,d)
  args:bool = bool.and(left,right)
  output:bool = bool.and(scalar,only)
  requested:bool = bool.and(known,allowed)
  inputs:bool = bool.and(args,arity)
  shape:bool = bool.and(inputs,output)
  accepted:bool = bool.and(shape,requested)
  ret(accepted)
end
fn borrow_arguments(o:mutbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf)
  field:u64 = const() {"value":1200}
  mode:u64 = call(w,field) {"function":"f37"}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  seed:bool = compare.eq(mode,three)
  index:bool = compare.eq(mode,four)
  parameters:bool = bool.or(seed,index)
  branch parameters packed(o,w,seed) remaining(o,w,mode)
block packed(dst:mutbuf,state:mutbuf,low:bool)
  check_parameters:u64 = const() {"value":796858352162931529}
  check_parameters_length:u64 = const() {"value":8}
  check_parameters_written:u64 = call(dst,state,check_parameters,check_parameters_length) {"function":"f45"}
  read_parameters:u64 = const() {"value":35657}
  read_parameters_length:u64 = const() {"value":3}
  read_parameters_written:u64 = call(dst,state,read_parameters,read_parameters_length) {"function":"f45"}
  branch low seeded(dst,state) indexed(dst,state)
block seeded(sink:mutbuf,scratch:mutbuf)
  seed_low_word:u64 = const() {"value":49289}
  seed_low_word_length:u64 = const() {"value":2}
  seed_low_word_written:u64 = call(sink,scratch,seed_low_word,seed_low_word_length) {"function":"f45"}
  store_seed:u64 = const() {"value":3762653512}
  store_seed_length:u64 = const() {"value":4}
  store_seed_written:u64 = call(sink,scratch,store_seed,store_seed_length) {"function":"f45"}
  jump done()
block indexed(target:mutbuf,aux:mutbuf)
  store_position:u64 = const() {"value":3494218056}
  store_position_length:u64 = const() {"value":4}
  store_position_written:u64 = call(target,aux,store_position,store_position_length) {"function":"f45"}
  jump done()
block remaining(buffer:mutbuf,data:mutbuf,kind:u64)
  five:u64 = const() {"value":5}
  six:u64 = const() {"value":6}
  edit:bool = compare.eq(kind,five)
  word:bool = compare.eq(kind,six)
  branch edit update(buffer,data) other(buffer,data,word)
block update(output:mutbuf,budget:mutbuf)
  check_packet:u64 = const() {"value":796858352196813640}
  check_packet_length:u64 = const() {"value":8}
  check_packet_written:u64 = call(output,budget,check_packet,check_packet_length) {"function":"f45"}
  read_flag:u64 = const() {"value":155694607}
  read_flag_length:u64 = const() {"value":4}
  read_flag_written:u64 = call(output,budget,read_flag,read_flag_length) {"function":"f45"}
  validate_flag:u64 = const() {"value":125174076}
  validate_flag_length:u64 = const() {"value":4}
  validate_flag_written:u64 = call(output,budget,validate_flag,validate_flag_length) {"function":"f45"}
  invalid_packet:u64 = const() {"value":55109721807388600}
  invalid_packet_length:u64 = const() {"value":7}
  invalid_packet_written:u64 = call(output,budget,invalid_packet,invalid_packet_length) {"function":"f45"}
  store_flag:u64 = const() {"value":4031088968}
  store_flag_length:u64 = const() {"value":4}
  store_flag_written:u64 = call(output,budget,store_flag,store_flag_length) {"function":"f45"}
  read_delta:u64 = const() {"value":138917391}
  read_delta_length:u64 = const() {"value":4}
  read_delta_written:u64 = call(output,budget,read_delta,read_delta_length) {"function":"f45"}
  store_delta:u64 = const() {"value":3762653512}
  store_delta_length:u64 = const() {"value":4}
  store_delta_written:u64 = call(output,budget,store_delta,store_delta_length) {"function":"f45"}
  read_offset:u64 = const() {"value":494408}
  read_offset_length:u64 = const() {"value":3}
  read_offset_written:u64 = call(output,budget,read_offset,read_offset_length) {"function":"f45"}
  store_offset:u64 = const() {"value":3494218056}
  store_offset_length:u64 = const() {"value":4}
  store_offset_written:u64 = call(output,budget,store_offset,store_offset_length) {"function":"f45"}
  jump mutable(output,budget)
block other(image:mutbuf,work:mutbuf,mutable_first:bool)
  branch mutable_first mutable(image,work) done()
block mutable(code:mutbuf,record:mutbuf)
  input_pointer:u64 = const() {"value":3226831176}
  input_pointer_length:u64 = const() {"value":4}
  input_pointer_written:u64 = call(code,record,input_pointer,input_pointer_length) {"function":"f45"}
  input_size:u64 = const() {"value":3360524616}
  input_size_length:u64 = const() {"value":4}
  input_size_written:u64 = call(code,record,input_size,input_size_length) {"function":"f45"}
  jump done()
block done()
  ok:u64 = const() {"value":0}
  ret(ok)
end
fn borrow_result(o:mutbuf,w:mutbuf) -> (u64) effects(read,write,trap) entry(start)
block start(o:mutbuf,w:mutbuf)
  field:u64 = const() {"value":1200}
  kind:u64 = call(w,field) {"function":"f37"}
  six:u64 = const() {"value":6}
  word:bool = compare.eq(kind,six)
  branch word emit(o,w) done()
block emit(dst:mutbuf,state:mutbuf)
  load_pointer:u64 = const() {"value":3763702600}
  load_pointer_length:u64 = const() {"value":4}
  load_pointer_written:u64 = call(dst,state,load_pointer,load_pointer_length) {"function":"f45"}
  load_length:u64 = const() {"value":3897396040}
  load_length_length:u64 = const() {"value":4}
  load_length_written:u64 = call(dst,state,load_length,load_length_length) {"function":"f45"}
  clear_index:u64 = const() {"value":63025}
  clear_index_length:u64 = const() {"value":2}
  clear_index_written:u64 = call(dst,state,clear_index,clear_index_length) {"function":"f45"}
  check_byte:u64 = const() {"value":3112727934286152}
  check_byte_length:u64 = const() {"value":7}
  check_byte_written:u64 = call(dst,state,check_byte,check_byte_length) {"function":"f45"}
  write_byte:u64 = const() {"value":3277960}
  write_byte_length:u64 = const() {"value":3}
  write_byte_written:u64 = call(dst,state,write_byte,write_byte_length) {"function":"f45"}
  consume_byte:u64 = const() {"value":149471560}
  consume_byte_length:u64 = const() {"value":4}
  consume_byte_written:u64 = call(dst,state,consume_byte,consume_byte_length) {"function":"f45"}
  advance:u64 = const() {"value":13041480}
  advance_length:u64 = const() {"value":3}
  advance_written:u64 = call(dst,state,advance,advance_length) {"function":"f45"}
  next_byte:u64 = const() {"value":256675986441032}
  next_byte_length:u64 = const() {"value":6}
  next_byte_written:u64 = call(dst,state,next_byte,next_byte_length) {"function":"f45"}
  written:u64 = const() {"value":2232}
  written_length:u64 = const() {"value":5}
  written_written:u64 = call(dst,state,written,written_length) {"function":"f45"}
  jump done()
block done()
  ok:u64 = const() {"value":0}
  ret(ok)
end
fn s0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":44}
  v6:bool = compare.lt(v4,v5)
  branch v6 b2(v0,v1,v2,v6) b1(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v15:usize = buffer.len(v7)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":1048576}
  v18:bool = compare.gt(v16,v17)
  jump b2(v7,v8,v9,v18)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf,v14:bool)
  branch v14 b4(v11,v12,v13,v14) b3(v11,v12,v13)
block b3(v19:readbuf,v20:mutbuf,v21:mutbuf)
  v27:usize = buffer.len(v20)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":1048576}
  v30:bool = compare.lt(v28,v29)
  jump b4(v19,v20,v21,v30)
block b4(v23:readbuf,v24:mutbuf,v25:mutbuf,v26:bool)
  branch v26 b5(v23,v24,v25) b6(v23,v24,v25)
block b5(v31:readbuf,v32:mutbuf,v33:mutbuf)
  v38:u32 = const() {"value":4294967295}
  ret(v38)
block b6(v34:readbuf,v35:mutbuf,v36:mutbuf)
  v40:usize = const() {"value":0}
  v41:u8 = buffer.load(v34,v40)
  v42:u64 = int.cast(v41) {"mode":"wrap"}
  v43:u64 = const() {"value":102}
  v44:bool = compare.ne(v42,v43)
  v45:u64 = const() {"value":111}
  v46:bool = compare.ne(v42,v45)
  v47:bool = bool.and(v44,v46)
  v48:u64 = const() {"value":70}
  v49:bool = compare.ne(v42,v48)
  v50:bool = bool.and(v47,v49)
  v51:u64 = const() {"value":79}
  v52:bool = compare.ne(v42,v51)
  v53:bool = bool.and(v50,v52)
  branch v53 b7(v34,v35,v36) b8(v34,v35,v36,v42)
block b7(v54:readbuf,v55:mutbuf,v56:mutbuf)
  v63:u32 = const() {"value":4294967295}
  ret(v63)
block b8(v58:readbuf,v59:mutbuf,v60:mutbuf,v61:u64)
  v64:u64 = const() {"value":1}
  v65:u64 = call(v58,v64) {"function":"modules0_f1"}
  v66:u64 = const() {"value":0}
  v67:bool = compare.eq(v65,v66)
  branch v67 b10(v58,v59,v60,v61,v67) b9(v58,v59,v60,v61)
block b9(v68:readbuf,v69:mutbuf,v70:mutbuf,v71:u64)
  v78:u64 = const() {"value":32}
  v79:usize = const() {"value":32}
  v80:u8 = buffer.load(v68,v79)
  v81:u64 = int.cast(v80) {"mode":"wrap"}
  v82:bool = compare.ne(v81,v78)
  jump b10(v68,v69,v70,v71,v82)
block b10(v73:readbuf,v74:mutbuf,v75:mutbuf,v76:u64,v77:bool)
  branch v77 b12(v73,v74,v75,v76,v77) b11(v73,v74,v75,v76)
block b11(v83:readbuf,v84:mutbuf,v85:mutbuf,v86:u64)
  v93:usize = buffer.len(v83)
  v94:u64 = int.cast(v93) {"mode":"wrap"}
  v95:u64 = const() {"value":1}
  v96:u64 = int.sub.wrap(v94,v95)
  v97:usize = int.cast(v96) {"mode":"wrap"}
  v98:u8 = buffer.load(v83,v97)
  v99:u64 = int.cast(v98) {"mode":"wrap"}
  v100:u64 = const() {"value":10}
  v101:bool = compare.ne(v99,v100)
  jump b12(v83,v84,v85,v86,v101)
block b12(v88:readbuf,v89:mutbuf,v90:mutbuf,v91:u64,v92:bool)
  branch v92 b13(v88,v89,v90) b14(v88,v89,v90,v91)
block b13(v102:readbuf,v103:mutbuf,v104:mutbuf)
  v111:u32 = const() {"value":4294967295}
  ret(v111)
block b14(v106:readbuf,v107:mutbuf,v108:mutbuf,v109:u64)
  v113:usize = const() {"value":31}
  v114:u8 = buffer.load(v106,v113)
  v115:u64 = int.cast(v114) {"mode":"wrap"}
  v116:u64 = const() {"value":56}
  v117:bool = compare.ne(v115,v116)
  branch v117 b15(v106,v107,v108,v109) b16(v106,v107,v108,v109,v117)
block b15(v118:readbuf,v119:mutbuf,v120:mutbuf,v121:u64)
  v129:usize = const() {"value":31}
  v130:u8 = buffer.load(v118,v129)
  v131:u64 = int.cast(v130) {"mode":"wrap"}
  v132:u64 = const() {"value":57}
  v133:bool = compare.ne(v131,v132)
  jump b16(v118,v119,v120,v121,v133)
block b16(v123:readbuf,v124:mutbuf,v125:mutbuf,v126:u64,v127:bool)
  branch v127 b17(v123,v124,v125) b18(v123,v124,v125,v126)
block b17(v134:readbuf,v135:mutbuf,v136:mutbuf)
  v143:u32 = const() {"value":4294967295}
  ret(v143)
block b18(v138:readbuf,v139:mutbuf,v140:mutbuf,v141:u64)
  v144:u64 = const() {"value":33}
  jump b19(v138,v139,v140,v141,v144)
block b19(v145:readbuf,v146:mutbuf,v147:mutbuf,v148:u64,v149:u64)
  v150:usize = buffer.len(v145)
  v151:u64 = int.cast(v150) {"mode":"wrap"}
  v152:bool = compare.lt(v149,v151)
  branch v152 b20(v145,v146,v147,v148,v149) b21(v145,v146,v147,v148,v149,v152)
block b20(v153:readbuf,v154:mutbuf,v155:mutbuf,v156:u64,v157:u64)
  v165:usize = int.cast(v157) {"mode":"wrap"}
  v166:u8 = buffer.load(v153,v165)
  v167:u64 = int.cast(v166) {"mode":"wrap"}
  v168:u64 = const() {"value":10}
  v169:bool = compare.ne(v167,v168)
  jump b21(v153,v154,v155,v156,v157,v169)
block b21(v159:readbuf,v160:mutbuf,v161:mutbuf,v162:u64,v163:u64,v164:bool)
  branch v164 b22(v159,v160,v161,v162,v163) b23(v159,v160,v161,v162,v163)
block b22(v170:readbuf,v171:mutbuf,v172:mutbuf,v173:u64,v174:u64)
  v180:usize = int.cast(v174) {"mode":"wrap"}
  v181:u8 = buffer.load(v170,v180)
  v182:u64 = int.cast(v181) {"mode":"wrap"}
  v183:u64 = const() {"value":97}
  v184:bool = compare.ge(v174,v183)
  v185:u64 = const() {"value":95}
  v186:bool = compare.ne(v182,v185)
  v187:bool = compare.lt(v182,v183)
  v188:u64 = const() {"value":122}
  v189:bool = compare.gt(v182,v188)
  v190:bool = bool.or(v187,v189)
  v191:bool = bool.and(v186,v190)
  v192:u64 = const() {"value":48}
  v193:bool = compare.lt(v182,v192)
  v194:u64 = const() {"value":57}
  v195:bool = compare.gt(v182,v194)
  v196:bool = bool.or(v193,v195)
  v197:bool = bool.and(v191,v196)
  v198:bool = bool.or(v184,v197)
  branch v198 b24(v170,v171,v172) b25(v170,v171,v172,v173,v174)
block b23(v175:readbuf,v176:mutbuf,v177:mutbuf,v178:u64,v179:u64)
  v215:u64 = const() {"value":33}
  v216:bool = compare.eq(v179,v215)
  branch v216 b27(v175,v176,v177,v178,v179,v216) b26(v175,v176,v177,v178,v179)
block b24(v199:readbuf,v200:mutbuf,v201:mutbuf)
  v212:u32 = const() {"value":4294967295}
  ret(v212)
block b25(v205:readbuf,v206:mutbuf,v207:mutbuf,v208:u64,v209:u64)
  v213:u64 = const() {"value":1}
  v214:u64 = int.add.wrap(v209,v213)
  jump b19(v205,v206,v207,v208,v214)
block b26(v217:readbuf,v218:mutbuf,v219:mutbuf,v220:u64,v221:u64)
  v229:u64 = const() {"value":1}
  v230:u64 = int.add.wrap(v221,v229)
  v231:u64 = call(v217,v230) {"function":"modules0_f2"}
  v232:u64 = const() {"value":0}
  v233:bool = compare.eq(v231,v232)
  jump b27(v217,v218,v219,v220,v221,v233)
block b27(v223:readbuf,v224:mutbuf,v225:mutbuf,v226:u64,v227:u64,v228:bool)
  branch v228 b28(v223,v224,v225) b29(v223,v224,v225,v226,v227)
block b28(v234:readbuf,v235:mutbuf,v236:mutbuf)
  v245:u32 = const() {"value":4294967295}
  ret(v245)
block b29(v239:readbuf,v240:mutbuf,v241:mutbuf,v242:u64,v243:u64)
  v246:u64 = const() {"value":0}
  v247:u64 = const() {"value":70}
  v248:bool = compare.eq(v242,v247)
  v249:u64 = const() {"value":79}
  v250:bool = compare.eq(v242,v249)
  v251:bool = bool.or(v248,v250)
  branch v251 b30(v239,v240,v241,v242,v243) b32(v239,v240,v241,v242,v243,v246)
block b30(v252:readbuf,v253:mutbuf,v254:mutbuf,v255:u64,v256:u64)
  v266:usize = const() {"value":0}
  v267:u8 = const() {"value":72}
  _ = buffer.store(v253,v266,v267)
  v270:usize = const() {"value":1}
  v271:u8 = const() {"value":66}
  _ = buffer.store(v253,v270,v271)
  v274:usize = const() {"value":2}
  v275:u8 = const() {"value":82}
  _ = buffer.store(v253,v274,v275)
  v278:usize = const() {"value":3}
  v279:u8 = const() {"value":49}
  _ = buffer.store(v253,v278,v279)
  v280:u64 = const() {"value":4}
  jump b32(v252,v253,v254,v255,v256,v280)
block b32(v281:readbuf,v282:mutbuf,v283:mutbuf,v284:u64,v285:u64,v286:u64)
  v287:u64 = const() {"value":1}
  v288:u64 = const() {"value":79}
  v289:bool = compare.eq(v284,v288)
  v290:u64 = const() {"value":111}
  v291:bool = compare.eq(v284,v290)
  v292:bool = bool.or(v289,v291)
  branch v292 b35(v281,v282,v283,v285,v286,v287) b38(v281,v282,v283,v286,v287)
block b35(v307:readbuf,v308:mutbuf,v309:mutbuf,v311:u64,v312:u64,v313:u64)
  v314:u64 = const() {"value":33}
  v315:bool = compare.lt(v313,v314)
  branch v315 b36(v307,v308,v309,v311,v312,v313) b37(v307,v308,v309,v311,v312)
block b36(v316:readbuf,v317:mutbuf,v318:mutbuf,v320:u64,v321:u64,v322:u64)
  v330:usize = int.cast(v322) {"mode":"wrap"}
  v331:u8 = buffer.load(v316,v330)
  v332:u64 = int.cast(v331) {"mode":"wrap"}
  v333:usize = int.cast(v321) {"mode":"wrap"}
  v334:u8 = int.cast(v332) {"mode":"wrap"}
  _ = buffer.store(v317,v333,v334)
  v335:u64 = const() {"value":1}
  v336:u64 = int.add.wrap(v322,v335)
  v337:u64 = int.add.wrap(v321,v335)
  jump b35(v316,v317,v318,v320,v337,v336)
block b37(v323:readbuf,v324:mutbuf,v325:mutbuf,v327:u64,v328:u64)
  v338:u64 = const() {"value":0}
  v339:u64 = int.add.wrap(v328,v338)
  v341:usize = int.cast(v339) {"mode":"wrap"}
  v342:u8 = const() {"value":115}
  _ = buffer.store(v324,v341,v342)
  v343:u64 = const() {"value":1}
  v344:u64 = int.add.wrap(v328,v343)
  v346:usize = int.cast(v344) {"mode":"wrap"}
  v347:u8 = const() {"value":101}
  _ = buffer.store(v324,v346,v347)
  v348:u64 = const() {"value":2}
  v349:u64 = int.add.wrap(v328,v348)
  v351:usize = int.cast(v349) {"mode":"wrap"}
  v352:u8 = const() {"value":108}
  _ = buffer.store(v324,v351,v352)
  v353:u64 = const() {"value":3}
  v354:u64 = int.add.wrap(v328,v353)
  v356:usize = int.cast(v354) {"mode":"wrap"}
  v357:u8 = const() {"value":102}
  _ = buffer.store(v324,v356,v357)
  v358:u64 = const() {"value":4}
  v359:u64 = int.add.wrap(v328,v358)
  v361:usize = int.cast(v359) {"mode":"wrap"}
  v362:u8 = const() {"value":104}
  _ = buffer.store(v324,v361,v362)
  v363:u64 = const() {"value":5}
  v364:u64 = int.add.wrap(v328,v363)
  v366:usize = int.cast(v364) {"mode":"wrap"}
  v367:u8 = const() {"value":111}
  _ = buffer.store(v324,v366,v367)
  v368:u64 = const() {"value":6}
  v369:u64 = int.add.wrap(v328,v368)
  v370:usize = int.cast(v369) {"mode":"wrap"}
  _ = buffer.store(v324,v370,v342)
  v371:u64 = const() {"value":7}
  v372:u64 = int.add.wrap(v328,v371)
  v374:usize = int.cast(v372) {"mode":"wrap"}
  v375:u8 = const() {"value":116}
  _ = buffer.store(v324,v374,v375)
  v376:u64 = const() {"value":8}
  v377:u64 = int.add.wrap(v328,v376)
  v379:usize = int.cast(v377) {"mode":"wrap"}
  v380:u8 = const() {"value":95}
  _ = buffer.store(v324,v379,v380)
  v381:u64 = const() {"value":9}
  v382:u64 = int.add.wrap(v328,v381)
  v383:usize = int.cast(v382) {"mode":"wrap"}
  _ = buffer.store(v324,v383,v347)
  v384:u64 = const() {"value":10}
  v385:u64 = int.add.wrap(v328,v384)
  v386:usize = int.cast(v385) {"mode":"wrap"}
  _ = buffer.store(v324,v386,v352)
  v387:u64 = const() {"value":11}
  v388:u64 = int.add.wrap(v328,v387)
  v389:usize = int.cast(v388) {"mode":"wrap"}
  _ = buffer.store(v324,v389,v357)
  v390:u64 = const() {"value":12}
  v391:u64 = int.add.wrap(v328,v390)
  jump b38(v323,v324,v325,v391,v327)
block b38(v392:readbuf,v393:mutbuf,v394:mutbuf,v397:u64,v398:u64)
  v399:usize = buffer.len(v392)
  v400:u64 = int.cast(v399) {"mode":"wrap"}
  v401:u64 = int.add.wrap(v397,v400)
  v402:u64 = int.sub.wrap(v401,v398)
  v403:usize = buffer.len(v393)
  v404:u64 = int.cast(v403) {"mode":"wrap"}
  v405:bool = compare.gt(v402,v404)
  branch v405 b39(v392,v393,v394) b41(v392,v393,v394,v397,v398)
block b39(v406:readbuf,v407:mutbuf,v408:mutbuf)
  v421:u32 = const() {"value":4294967295}
  ret(v421)
block b41(v422:readbuf,v423:mutbuf,v424:mutbuf,v427:u64,v428:u64)
  v429:usize = buffer.len(v422)
  v430:u64 = int.cast(v429) {"mode":"wrap"}
  v431:bool = compare.lt(v428,v430)
  branch v431 b42(v422,v423,v424,v427,v428) b43(v422,v423,v424,v427)
block b42(v432:readbuf,v433:mutbuf,v434:mutbuf,v437:u64,v438:u64)
  v446:usize = int.cast(v438) {"mode":"wrap"}
  v447:u8 = buffer.load(v432,v446)
  v448:u64 = int.cast(v447) {"mode":"wrap"}
  v449:usize = int.cast(v437) {"mode":"wrap"}
  v450:u8 = int.cast(v448) {"mode":"wrap"}
  _ = buffer.store(v433,v449,v450)
  v451:u64 = const() {"value":1}
  v452:u64 = int.add.wrap(v438,v451)
  v453:u64 = int.add.wrap(v437,v451)
  jump b41(v432,v433,v434,v453,v452)
block b43(v439:readbuf,v440:mutbuf,v441:mutbuf,v444:u64)
  v454:u32 = int.cast(v444) {"mode":"wrap"}
  ret(v454)
end
fn modules0_f1(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":30}
  v3:u64 = int.add.wrap(v1,v2)
  v4:usize = buffer.len(v0)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.gt(v3,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":0}
  v13:u64 = int.add.wrap(v10,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u64 = buffer.load.u64.le(v9,v14)
  v16:u64 = const() {"value":3345456959416527208}
  v17:bool = compare.ne(v15,v16)
  branch v17 b3(v9) b4(v9,v10)
block b3(v18:readbuf)
  v22:u64 = const() {"value":0}
  ret(v22)
block b4(v20:readbuf,v21:u64)
  v23:u64 = const() {"value":8}
  v24:u64 = int.add.wrap(v21,v23)
  v25:usize = int.cast(v24) {"mode":"wrap"}
  v26:u64 = buffer.load.u64.le(v20,v25)
  v27:u64 = const() {"value":7022361299818393974}
  v28:bool = compare.ne(v26,v27)
  branch v28 b5(v20) b6(v20,v21)
block b5(v29:readbuf)
  v33:u64 = const() {"value":0}
  ret(v33)
block b6(v31:readbuf,v32:u64)
  v34:u64 = const() {"value":16}
  v35:u64 = int.add.wrap(v32,v34)
  v36:usize = int.cast(v35) {"mode":"wrap"}
  v37:u64 = buffer.load.u64.le(v31,v36)
  v38:u64 = const() {"value":8030604430060120110}
  v39:bool = compare.ne(v37,v38)
  branch v39 b7(v31) b8(v31,v32)
block b7(v40:readbuf)
  v44:u64 = const() {"value":0}
  ret(v44)
block b8(v42:readbuf,v43:u64)
  v45:u64 = const() {"value":24}
  v46:u64 = int.add.wrap(v43,v45)
  v47:usize = int.cast(v46) {"mode":"wrap"}
  v48:u8 = buffer.load(v42,v47)
  v49:u64 = int.cast(v48) {"mode":"wrap"}
  v50:u64 = const() {"value":103}
  v51:bool = compare.ne(v49,v50)
  branch v51 b9(v42) b10(v42,v43)
block b9(v52:readbuf)
  v56:u64 = const() {"value":0}
  ret(v56)
block b10(v54:readbuf,v55:u64)
  v57:u64 = const() {"value":25}
  v58:u64 = int.add.wrap(v55,v57)
  v59:usize = int.cast(v58) {"mode":"wrap"}
  v60:u8 = buffer.load(v54,v59)
  v61:u64 = int.cast(v60) {"mode":"wrap"}
  v62:u64 = const() {"value":114}
  v63:bool = compare.ne(v61,v62)
  branch v63 b11(v54) b12(v54,v55)
block b11(v64:readbuf)
  v68:u64 = const() {"value":0}
  ret(v68)
block b12(v66:readbuf,v67:u64)
  v69:u64 = const() {"value":26}
  v70:u64 = int.add.wrap(v67,v69)
  v71:usize = int.cast(v70) {"mode":"wrap"}
  v72:u8 = buffer.load(v66,v71)
  v73:u64 = int.cast(v72) {"mode":"wrap"}
  v74:u64 = const() {"value":97}
  v75:bool = compare.ne(v73,v74)
  branch v75 b13(v66) b14(v66,v67)
block b13(v76:readbuf)
  v80:u64 = const() {"value":0}
  ret(v80)
block b14(v78:readbuf,v79:u64)
  v81:u64 = const() {"value":27}
  v82:u64 = int.add.wrap(v79,v81)
  v83:usize = int.cast(v82) {"mode":"wrap"}
  v84:u8 = buffer.load(v78,v83)
  v85:u64 = int.cast(v84) {"mode":"wrap"}
  v86:u64 = const() {"value":109}
  v87:bool = compare.ne(v85,v86)
  branch v87 b15(v78) b16(v78,v79)
block b15(v88:readbuf)
  v92:u64 = const() {"value":0}
  ret(v92)
block b16(v90:readbuf,v91:u64)
  v93:u64 = const() {"value":28}
  v94:u64 = int.add.wrap(v91,v93)
  v95:usize = int.cast(v94) {"mode":"wrap"}
  v96:u8 = buffer.load(v90,v95)
  v97:u64 = int.cast(v96) {"mode":"wrap"}
  v98:u64 = const() {"value":46}
  v99:bool = compare.ne(v97,v98)
  branch v99 b17(v90) b18(v90,v91)
block b17(v100:readbuf)
  v104:u64 = const() {"value":0}
  ret(v104)
block b18(v102:readbuf,v103:u64)
  v105:u64 = const() {"value":29}
  v106:u64 = int.add.wrap(v103,v105)
  v107:usize = int.cast(v106) {"mode":"wrap"}
  v108:u8 = buffer.load(v102,v107)
  v109:u64 = int.cast(v108) {"mode":"wrap"}
  v110:u64 = const() {"value":118}
  v111:bool = compare.ne(v109,v110)
  v112:u64 = const() {"value":0}
  v113:u64 = const() {"value":1}
  v114:u64 = select(v111,v112,v113)
  ret(v114)
end
fn modules0_f2(v0:readbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:u64)
  v2:u64 = const() {"value":4}
  v3:u64 = int.add.wrap(v1,v2)
  v4:usize = buffer.len(v0)
  v5:u64 = int.cast(v4) {"mode":"wrap"}
  v6:bool = compare.gt(v3,v5)
  branch v6 b1(v0) b2(v0,v1)
block b1(v7:readbuf)
  v11:u64 = const() {"value":0}
  ret(v11)
block b2(v9:readbuf,v10:u64)
  v12:u64 = const() {"value":0}
  v13:u64 = int.add.wrap(v10,v12)
  v14:usize = int.cast(v13) {"mode":"wrap"}
  v15:u8 = buffer.load(v9,v14)
  v16:u64 = int.cast(v15) {"mode":"wrap"}
  v17:u64 = const() {"value":102}
  v18:bool = compare.ne(v16,v17)
  branch v18 b3(v9) b4(v9,v10)
block b3(v19:readbuf)
  v23:u64 = const() {"value":0}
  ret(v23)
block b4(v21:readbuf,v22:u64)
  v24:u64 = const() {"value":1}
  v25:u64 = int.add.wrap(v22,v24)
  v26:usize = int.cast(v25) {"mode":"wrap"}
  v27:u8 = buffer.load(v21,v26)
  v28:u64 = int.cast(v27) {"mode":"wrap"}
  v29:u64 = const() {"value":110}
  v30:bool = compare.ne(v28,v29)
  branch v30 b5(v21) b6(v21,v22)
block b5(v31:readbuf)
  v35:u64 = const() {"value":0}
  ret(v35)
block b6(v33:readbuf,v34:u64)
  v36:u64 = const() {"value":2}
  v37:u64 = int.add.wrap(v34,v36)
  v38:usize = int.cast(v37) {"mode":"wrap"}
  v39:u8 = buffer.load(v33,v38)
  v40:u64 = int.cast(v39) {"mode":"wrap"}
  v41:u64 = const() {"value":32}
  v42:bool = compare.ne(v40,v41)
  branch v42 b7(v33) b8(v33,v34)
block b7(v43:readbuf)
  v47:u64 = const() {"value":0}
  ret(v47)
block b8(v45:readbuf,v46:u64)
  v48:u64 = const() {"value":3}
  v49:u64 = int.add.wrap(v46,v48)
  v50:usize = int.cast(v49) {"mode":"wrap"}
  v51:u8 = buffer.load(v45,v50)
  v52:u64 = int.cast(v51) {"mode":"wrap"}
  v53:u64 = const() {"value":102}
  v54:bool = compare.ne(v52,v53)
  v55:u64 = const() {"value":0}
  v56:u64 = const() {"value":1}
  v57:u64 = select(v54,v55,v56)
  ret(v57)
end
