678 1045 357
fn dispatch(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf)
  size:usize = buffer.len(s)
  first:usize = const() {"value":8}
  ready:bool = compare.ge(size,first)
  branch ready header(s,out,work) reject()
block header(src:readbuf,dst:mutbuf,w:mutbuf)
1080 1641 1821
  key:u64 = buffer.load.u64.le(src,zero)
  expected:u64 = const() {"value":3345456959416527208}
  normal:bool = compare.eq(key,expected)
  branch normal compile(src,dst,w) reject()
block compile(raw:readbuf,dest:mutbuf,ws:mutbuf)
  length:u32 = call(raw,dest,ws) {"function":"f0"}
  extent:usize = int.cast(length) {"mode":"wrap"}
  limit:usize = buffer.len(dest)
  fits:bool = compare.le(extent,limit)
  branch fits profile(dest,ws,length) reject()
block profile(target:mutbuf,mem:mutbuf,bytes:u32)
  version_slot:u64 = const() {"value":1048568}
  version:u64 = call(mem,version_slot) {"function":"f37"}
  nine:u64 = const() {"value":9}
  correct:bool = compare.eq(version,nine)
  format_slot:u64 = const() {"value":232}
  format:u64 = call(mem,format_slot) {"function":"f37"}
  cli:u64 = const() {"value":2}
  command:bool = compare.eq(format,cli)
  export_slot:u64 = const() {"value":640}
  exports:u64 = call(mem,export_slot) {"function":"f37"}
  none:u64 = const() {"value":0}
  single:bool = compare.eq(exports,none)
  slot:u64 = const() {"value":1208}
  extra:u64 = call(mem,slot) {"function":"f37"}
  small:u64 = const() {"value":382271}
  large:u64 = const() {"value":1286583}
  pair:bool = compare.eq(extra,small)
  both:bool = compare.eq(extra,large)
  complete:bool = bool.or(pair,both)
  syntax:bool = bool.and(correct,command)
  shape:bool = bool.and(single,complete)
  valid:bool = bool.and(syntax,shape)
  branch valid finish(target,bytes,extra) reject()
block finish(output:mutbuf,count:u32,additional:u64)
  original:u64 = int.cast(count) {"mode":"wrap"}
  total:u64 = int.add.checked(original,additional)
  filesz:usize = const() {"value":96}
  memsz:usize = const() {"value":104}
  _ = buffer.store.u64.le(output,filesz,total)
  _ = buffer.store.u64.le(output,memsz,total)
  ret(count)
block reject()
1701 2792 0
7423 7423 104
  import_slot:u64 = const() {"value":1208}
  reset:u64 = call(v173,import_slot,v181) {"function":"f36"}
25284 25411 1089
block b15(jump202:readbuf,jump203:mutbuf,jump204:mutbuf,jump205:u64,jump206:u64,jump207:u64,jump208:u64)
  jump210:u64 = call(jump204) {"function":"f29"}
  kind_at:u64 = const() {"value":8}
  kind:u64 = call(jump204,kind_at) {"function":"f39"}
  number:u64 = const() {"value":259}
  imported:bool = compare.eq(kind,number)
  slot:u64 = const() {"value":1208}
  prior:u64 = call(jump204,slot) {"function":"f37"}
  branch imported external(jump202,jump204,jump205,jump206,prior) local(jump202,jump203,jump204,jump205,jump206,jump207,jump208,prior)
block external(src:readbuf,mem:mutbuf,index:u64,record:u64,previous:u64)
  linked:u64 = call(src,mem,index,record,previous) {"function":"bind"}
  ret(linked)
block local(text:readbuf,dst:mutbuf,ws:mutbuf,fi:u64,fb:u64,argc:u64,rt:u64,total:u64)
  empty:u64 = const() {"value":0}
  later:bool = compare.ne(total,empty)
  reason:u64 = const() {"value":69}
  status:u64 = call(later,ws,reason) {"function":"f110"}
  jump ordinary(text,dst,ws,fi,fb,argc,rt)
block ordinary(v202:readbuf,v203:mutbuf,v204:mutbuf,v205:u64,v206:u64,v207:u64,v208:u64)
603932 603932 5951
fn bind(s:readbuf,w:mutbuf,index:u64,record:u64,prior:u64) -> (u64) effects(read,write,trap) entry(start)
block start(s:readbuf,w:mutbuf,index:u64,record:u64,prior:u64)
  numeric:u64 = const() {"value":259}
  length:u64 = call(s,w,numeric) {"function":"f27"}
  lf:u64 = const() {"value":10}
  next:u64 = call(s,w,lf) {"function":"f27"}
  zero:u64 = const() {"value":0}
  later:bool = compare.ne(index,zero)
  pos:u64 = const() {"value":248}
  field:u64 = int.add.checked(record,pos)
  name_size:u64 = call(w,field) {"function":"f37"}
  two:u64 = const() {"value":2}
  short:bool = compare.eq(name_size,two)
  ok:bool = bool.and(later,short)
  branch ok metadata(s,w,record,prior,length) reject(w)
block metadata(raw:readbuf,mem:mutbuf,base:u64,preceding:u64,size:u64)
  name_at:u64 = const() {"value":240}
  name_field:u64 = int.add.checked(base,name_at)
  begin:u64 = call(mem,name_field) {"function":"f37"}
  start_at:usize = int.cast(begin) {"mode":"checked"}
  one:usize = const() {"value":1}
  second:usize = int.add.checked(start_at,one)
  left:u8 = buffer.load(raw,start_at)
  right:u8 = buffer.load(raw,second)
  lo:u64 = int.cast(left) {"mode":"wrap"}
  hi:u64 = int.cast(right) {"mode":"wrap"}
  factor:u64 = const() {"value":256}
  tens:u64 = int.mul.checked(hi,factor)
  name:u64 = int.add.checked(lo,tens)
  effects_slot:u64 = const() {"value":176}
  effects_field:u64 = int.add.checked(base,effects_slot)
  effects:u64 = call(mem,effects_field) {"function":"f37"}
  typed:bool = call(mem,base) {"function":"signature"}
  role:bool = call(name,effects,preceding,size) {"function":"member"}
  valid:bool = bool.and(typed,role)
  branch valid assign(mem,base,preceding,size) reject(mem)
block assign(ws:mutbuf,fb:u64,offset:u64,bytes:u64)
  slot:u64 = const() {"value":1208}
  total:u64 = int.add.checked(offset,bytes)
  saved:u64 = call(ws,slot,total) {"function":"f36"}
  position:u64 = const() {"value":56}
  prefix:u64 = call(ws,position) {"function":"f39"}
  at:u64 = int.add.checked(prefix,offset)
  status:u64 = call(ws,fb,at) {"function":"f36"}
  ret(status)
block reject(work:mutbuf)
  why:u64 = const() {"value":69}
  error:u64 = call(work,why) {"function":"f35"}
  ret(error)
end
fn signature(w:mutbuf,record:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,record:u64)
  slot0:u64 = const() {"value":24}
  field0:u64 = int.add.checked(record,slot0)
  actual0:u64 = call(w,field0) {"function":"f37"}
  expected0:u64 = const() {"value":3}
  match0:bool = compare.eq(actual0,expected0)
  slot1:u64 = const() {"value":32}
  field1:u64 = int.add.checked(record,slot1)
  actual1:u64 = call(w,field1) {"function":"f37"}
  expected1:u64 = const() {"value":3}
  match1:bool = compare.eq(actual1,expected1)
  ok1:bool = bool.and(match0,match1)
  slot2:u64 = const() {"value":48}
  field2:u64 = int.add.checked(record,slot2)
  actual2:u64 = call(w,field2) {"function":"f37"}
  expected2:u64 = const() {"value":6}
  match2:bool = compare.eq(actual2,expected2)
  ok2:bool = bool.and(ok1,match2)
  slot3:u64 = const() {"value":56}
  field3:u64 = int.add.checked(record,slot3)
  actual3:u64 = call(w,field3) {"function":"f37"}
  expected3:u64 = const() {"value":7}
  match3:bool = compare.eq(actual3,expected3)
  ok3:bool = bool.and(ok2,match3)
  slot4:u64 = const() {"value":64}
  field4:u64 = int.add.checked(record,slot4)
  actual4:u64 = call(w,field4) {"function":"f37"}
  expected4:u64 = const() {"value":7}
  match4:bool = compare.eq(actual4,expected4)
  ok4:bool = bool.and(ok3,match4)
  slot5:u64 = const() {"value":184}
  field5:u64 = int.add.checked(record,slot5)
  actual5:u64 = call(w,field5) {"function":"f37"}
  expected5:u64 = const() {"value":1}
  match5:bool = compare.eq(actual5,expected5)
  ok5:bool = bool.and(ok4,match5)
  ret(ok5)
end
fn member(name:u64,effects:u64,previous:u64,size:u64) -> (bool) effects(read,write,trap) entry(start)
block start(name:u64,effects:u64,previous:u64,size:u64)
  name0:u64 = const() {"value":12385}
  name_ok0:bool = compare.eq(name,name0)
  effects0:u64 = const() {"value":14}
  effects_ok0:bool = compare.eq(effects,effects0)
  previous0:u64 = const() {"value":0}
  previous_ok0:bool = compare.eq(previous,previous0)
  size0:u64 = const() {"value":218727}
  size_ok0:bool = compare.eq(size,size0)
  role0:bool = bool.and(name_ok0,effects_ok0)
  span0:bool = bool.and(previous_ok0,size_ok0)
  valid0:bool = bool.and(role0,span0)
  name1:u64 = const() {"value":12386}
  name_ok1:bool = compare.eq(name,name1)
  effects1:u64 = const() {"value":14}
  effects_ok1:bool = compare.eq(effects,effects1)
  previous1:u64 = const() {"value":218727}
  previous_ok1:bool = compare.eq(previous,previous1)
  size1:u64 = const() {"value":163544}
  size_ok1:bool = compare.eq(size,size1)
  role1:bool = bool.and(name_ok1,effects_ok1)
  span1:bool = bool.and(previous_ok1,size_ok1)
  valid1:bool = bool.and(role1,span1)
  ok1:bool = bool.or(valid0,valid1)
  name2:u64 = const() {"value":12397}
  name_ok2:bool = compare.eq(name,name2)
  effects2:u64 = const() {"value":15}
  effects_ok2:bool = compare.eq(effects,effects2)
  previous2:u64 = const() {"value":0}
  previous_ok2:bool = compare.eq(previous,previous2)
  size2:u64 = const() {"value":880007}
  size_ok2:bool = compare.eq(size,size2)
  role2:bool = bool.and(name_ok2,effects_ok2)
  span2:bool = bool.and(previous_ok2,size_ok2)
  valid2:bool = bool.and(role2,span2)
  ok2:bool = bool.or(ok1,valid2)
  name3:u64 = const() {"value":12653}
  name_ok3:bool = compare.eq(name,name3)
  effects3:u64 = const() {"value":15}
  effects_ok3:bool = compare.eq(effects,effects3)
  previous3:u64 = const() {"value":880007}
  previous_ok3:bool = compare.eq(previous,previous3)
  size3:u64 = const() {"value":406576}
  size_ok3:bool = compare.eq(size,size3)
  role3:bool = bool.and(name_ok3,effects_ok3)
  span3:bool = bool.and(previous_ok3,size_ok3)
  valid3:bool = bool.and(role3,span3)
  ok3:bool = bool.or(ok2,valid3)
  ret(ok3)
end
