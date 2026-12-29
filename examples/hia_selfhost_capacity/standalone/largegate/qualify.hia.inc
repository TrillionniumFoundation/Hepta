hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn qualify(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf)
  frame:usize = const() {"value":192}
  minimum:usize = const() {"value":65536}
  olen:usize = buffer.len(o)
  wlen:usize = buffer.len(w)
  out_ok:bool = compare.ge(olen,frame)
  work_ok:bool = compare.ge(wlen,minimum)
  room:bool = bool.and(out_ok,work_ok)
  branch room parse(s,o,w,olen) short()
block short()
  no_room:u32 = const() {"value":4294967293}
  ret(no_room)
block parse(src:readbuf,dst:mutbuf,work:mutbuf,capacity:usize)
  location:usize = const() {"value":136}
  zero:u64 = const() {"value":0}
  _ = buffer.store.u64.le(work,location,zero)
  result:u32 = call(src,dst,work) {"function":"p0"}
  raw:u64 = int.cast(result) {"mode":"wrap"}
  length:usize = int.cast(result) {"mode":"wrap"}
  max_wire:u64 = const() {"value":8388608}
  present:bool = compare.gt(raw,zero)
  valid:bool = compare.le(raw,max_wire)
  fits:bool = compare.le(length,capacity)
  usable:bool = bool.and(present,valid)
  success:bool = bool.and(usable,fits)
  branch success allocate(src,dst,work,length) rejected(src,dst,work,raw)
block rejected(s1:readbuf,o1:mutbuf,w1:mutbuf,error1:u64)
  none:u64 = const() {"value":0}
  detail:u64 = call(s1,o1,w1,none) {"function":"gate_init"}
  reader_stage:u64 = const() {"value":1}
  failed:u32 = call(o1,reader_stage,error1) {"function":"gate_failure"}
  ret(failed)
block allocate(s2:readbuf,o2:mutbuf,w2:mutbuf,n2:usize)
  wire:buffer,ok:bool = buffer.try_new(n2)
  branch ok keep(s2,o2,w2,n2,wire) unowned(s2,o2,w2,n2,wire)
block unowned(s3:readbuf,o3:mutbuf,w3:mutbuf,n3:usize,empty:buffer)
  _ = owner.drop(empty)
  wanted:u64 = int.cast(n3) {"mode":"wrap"}
  note:u64 = call(s3,o3,w3,wanted) {"function":"gate_init"}
  alloc_stage:u64 = const() {"value":2}
  no_memory:u64 = const() {"value":4294967293}
  rejected3:u32 = call(o3,alloc_stage,no_memory) {"function":"gate_failure"}
  ret(rejected3)
block keep(s4:readbuf,o4:mutbuf,w4:mutbuf,n4:usize,owner:buffer)
  incoming:readbuf = borrow.read(o4)
  exact:mutbuf = borrow.mut(owner)
  _ = buffer.copy(exact,incoming,n4)
  _ = loan.end(exact)
  _ = loan.end(incoming)
  total:u64 = int.cast(n4) {"mode":"wrap"}
  initialized:u64 = call(s4,o4,w4,total) {"function":"gate_init"}
  document:readbuf = borrow.read(owner)
  answer:u32 = call(document,o4,total) {"function":"gate_check"}
  _ = loan.end(document)
  _ = owner.drop(owner)
  ret(answer)
end
fn gate_failure(o:mutbuf,stage:u64,code:u64) -> (u32) effects(write,trap) entry(begin)
block begin(o:mutbuf,stage:u64,code:u64)
  at_stage:usize = const() {"value":8}
  at_code:usize = const() {"value":16}
  _ = buffer.store.u64.le(o,at_stage,stage)
  _ = buffer.store.u64.le(o,at_code,code)
  length:u32 = const() {"value":192}
  ret(length)
end
fn gate_init(s:readbuf,o:mutbuf,w:mutbuf,wire:u64) -> (u64) effects(read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,w:mutbuf,wire:u64)
  base:usize = const() {"value":0}
  size:usize = const() {"value":192}
  byte:u8 = const() {"value":0}
  _ = buffer.fill_range(o,base,size,byte)
  magic:u64 = const() {"value":3544386191468087624}
  _ = buffer.store.u64.le(o,base,magic)
  src_len:usize = buffer.len(s)
  raw_len:u64 = int.cast(src_len) {"mode":"wrap"}
  src_at:usize = const() {"value":40}
  _ = buffer.store.u64.le(o,src_at,raw_len)
  scratch:usize = buffer.len(w)
  arena:u64 = int.cast(scratch) {"mode":"wrap"}
  scratch_at:usize = const() {"value":168}
  _ = buffer.store.u64.le(o,scratch_at,arena)
  rows:u64,longest:u64 = call(s) {"function":"gate_lines"}
  at_rows:usize = const() {"value":48}
  at_long:usize = const() {"value":56}
  _ = buffer.store.u64.le(o,at_rows,rows)
  _ = buffer.store.u64.le(o,at_long,longest)
  zero:u64 = const() {"value":0}
  parsed:bool = compare.ne(wire,zero)
  branch parsed measured(o,w,wire) skipped(zero)
block skipped(missing:u64)
  ret(missing)
block measured(o1:mutbuf,w1:mutbuf,total:u64)
  count_fn:usize = const() {"value":24}
  count_block:usize = const() {"value":32}
  count_op:usize = const() {"value":40}
  f:u64 = buffer.load.u64.le(w1,count_fn)
  b:u64 = buffer.load.u64.le(w1,count_block)
  i:u64 = buffer.load.u64.le(w1,count_op)
  fn_at:usize = const() {"value":64}
  block_at:usize = const() {"value":72}
  op_at:usize = const() {"value":80}
  wire_at:usize = const() {"value":88}
  _ = buffer.store.u64.le(o1,fn_at,f)
  _ = buffer.store.u64.le(o1,block_at,b)
  _ = buffer.store.u64.le(o1,op_at,i)
  _ = buffer.store.u64.le(o1,wire_at,total)
  format:usize = const() {"value":16}
  schema:usize = const() {"value":128}
  format_id:u64 = buffer.load.u64.le(w1,format)
  schema_id:u64 = buffer.load.u64.le(w1,schema)
  format_at:usize = const() {"value":176}
  schema_at:usize = const() {"value":184}
  _ = buffer.store.u64.le(o1,format_at,format_id)
  _ = buffer.store.u64.le(o1,schema_at,schema_id)
  ret(total)
end
fn gate_lines(s:readbuf) -> (u64,u64) effects(read,trap) entry(begin)
block begin(s:readbuf)
  n:usize = buffer.len(s)
  first:usize = const() {"value":0}
  rows:u64 = const() {"value":1}
  zero:u64 = const() {"value":0}
  jump scan(s,n,first,rows,zero,zero)
block scan(s1:readbuf,n1:usize,i1:usize,count1:u64,width1:u64,peak1:u64)
  has:bool = compare.lt(i1,n1)
  branch has next(s1,n1,i1,count1,width1,peak1) done(count1,peak1)
block next(s2:readbuf,n2:usize,i2:usize,count2:u64,width2:u64,peak2:u64)
  ch:u8 = buffer.load(s2,i2)
  lf:u8 = const() {"value":10}
  boundary:bool = compare.eq(ch,lf)
  step:u64 = const() {"value":1}
  word0:u64 = const() {"value":0}
  incremented:u64 = int.add.checked(count2,step)
  count:u64 = select(boundary,incremented,count2)
  longer:u64 = int.add.checked(width2,step)
  current:u64 = select(boundary,word0,longer)
  big:bool = compare.gt(current,peak2)
  maximum:u64 = select(big,current,peak2)
  stride:usize = const() {"value":1}
  next_i:usize = int.add.checked(i2,stride)
  jump scan(s2,n2,next_i,count,current,maximum)
block done(lines:u64,max_len:u64)
  ret(lines,max_len)
end
fn gate_nodes(s:readbuf) -> (u64) effects(read,trap) entry(begin)
block begin(s:readbuf)
  n:usize = buffer.len(s)
  start:usize = const() {"value":0}
  root:u64 = const() {"value":1}
  jump scan(s,n,start,root)
block scan(s1:readbuf,n1:usize,i1:usize,count1:u64)
  more:bool = compare.lt(i1,n1)
  branch more next(s1,n1,i1,count1) done(count1)
block next(s2:readbuf,n2:usize,i2:usize,count2:u64)
  ch:u8 = buffer.load(s2,i2)
  step:usize = const() {"value":1}
  after:usize = int.add.checked(i2,step)
  quote:u8 = const() {"value":34}
  string:bool = compare.eq(ch,quote)
  branch string quoted(s2,n2,after,count2) plain(s2,n2,after,count2,ch)
block quoted(s3:readbuf,n3:usize,i3:usize,count3:u64)
  has:bool = compare.lt(i3,n3)
  branch has inside(s3,n3,i3,count3) done(count3)
block inside(s4:readbuf,n4:usize,i4:usize,count4:u64)
  byte:u8 = buffer.load(s4,i4)
  slash:u8 = const() {"value":92}
  escaped:bool = compare.eq(byte,slash)
  one:usize = const() {"value":1}
  two:usize = const() {"value":2}
  stride:usize = select(escaped,two,one)
  later:usize = int.add.checked(i4,stride)
  double_quote:u8 = const() {"value":34}
  ending:bool = compare.eq(byte,double_quote)
  branch ending scan(s4,n4,later,count4) quoted(s4,n4,later,count4)
block plain(s5:readbuf,n5:usize,i5:usize,count5:u64,c5:u8)
  left_array:u8 = const() {"value":91}
  left_object:u8 = const() {"value":123}
  array:bool = compare.eq(c5,left_array)
  object:bool = compare.eq(c5,left_object)
  container:bool = bool.or(array,object)
  look:bool = compare.lt(i5,n5)
  opened:bool = bool.and(container,look)
  branch opened first(s5,n5,i5,count5) between(s5,n5,i5,count5,c5)
block first(s6:readbuf,n6:usize,i6:usize,count6:u64)
  following:u8 = buffer.load(s6,i6)
  right_array:u8 = const() {"value":93}
  right_object:u8 = const() {"value":125}
  nonarray:bool = compare.ne(following,right_array)
  nonobject:bool = compare.ne(following,right_object)
  nonempty:bool = bool.and(nonarray,nonobject)
  jump update(s6,n6,i6,count6,nonempty)
block between(s7:readbuf,n7:usize,i7:usize,count7:u64,c7:u8)
  comma:u8 = const() {"value":44}
  delimiter:bool = compare.eq(c7,comma)
  jump update(s7,n7,i7,count7,delimiter)
block update(s8:readbuf,n8:usize,i8:usize,count8:u64,add8:bool)
  extra:u64 = const() {"value":1}
  increased:u64 = int.add.checked(count8,extra)
  value:u64 = select(add8,increased,count8)
  jump scan(s8,n8,i8,value)
block done(total:u64)
  ret(total)
end
fn gate_table(n:u64) -> (u64) effects(trap) entry(begin)
block begin(n:u64)
  start:u64 = const() {"value":2}
  jump grow(n,start)
block grow(goal:u64,current:u64)
  smaller:bool = compare.lt(current,goal)
  branch smaller twice(goal,current) done(current)
block twice(target:u64,size:u64)
  larger:u64 = int.add.checked(size,size)
  jump grow(target,larger)
block done(result:u64)
  ret(result)
end
fn gate_layout(n:u64,projected:u64) -> (u64,u64) effects(trap) entry(begin)
block begin(n:u64,projected:u64)
  limit:u64 = const() {"value":1048576}
  over:bool = compare.gt(projected,limit)
  count:u64 = select(over,limit,projected)
  four:u64 = const() {"value":4}
  keys:u64 = int.mul.checked(count,four)
  slots:u64 = call(keys) {"function":"gate_table"}
  stride:u64 = const() {"value":24}
  bytes:u64 = int.mul.checked(slots,stride)
  prefix:u64 = const() {"value":163968}
  base:u64 = int.add.checked(prefix,bytes)
  item:u64 = const() {"value":120}
  items:u64 = int.mul.checked(count,item)
  live:u64 = int.add.checked(base,items)
  header:u64 = const() {"value":64}
  record:u64 = const() {"value":56}
  records:u64 = int.mul.checked(count,record)
  at_wire:u64 = int.add.checked(header,records)
  nodes:u64 = int.add.checked(at_wire,n)
  two:u64 = const() {"value":2}
  quarter:u64 = int.shr.checked(n,two)
  one:u64 = const() {"value":1}
  spare:u64 = int.add.checked(quarter,one)
  excessive:bool = compare.gt(spare,limit)
  bounded:u64 = select(excessive,limit,spare)
  target:u64 = int.mul.checked(bounded,two)
  table:u64 = call(target) {"function":"gate_table"}
  width:u64 = const() {"value":8}
  temporary:u64 = int.mul.checked(table,width)
  more:bool = compare.gt(temporary,live)
  cells:u64 = select(more,temporary,live)
  frames:u64 = const() {"value":2208}
  early:bool = compare.gt(frames,nodes)
  tree:u64 = select(early,frames,nodes)
  ret(cells,tree)
end
fn gate_check(s:readbuf,o:mutbuf,n:u64) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,n:u64)
  estimate:u64 = call(s) {"function":"gate_nodes"}
  estimate_at:usize = const() {"value":96}
  _ = buffer.store.u64.le(o,estimate_at,estimate)
  cell_need:u64,node_need:u64 = call(n,estimate) {"function":"gate_layout"}
  partial:u64 = int.add.checked(cell_need,node_need)
  heap:u64 = int.add.checked(n,partial)
  cell_at:usize = const() {"value":136}
  node_at:usize = const() {"value":144}
  heap_at:usize = const() {"value":152}
  _ = buffer.store.u64.le(o,cell_at,cell_need)
  _ = buffer.store.u64.le(o,node_at,node_need)
  _ = buffer.store.u64.le(o,heap_at,heap)
  cap1:usize = int.cast(cell_need) {"mode":"wrap"}
  cells:buffer,ok:bool = buffer.try_new(cap1)
  branch ok allocate(s,o,cells,node_need) failed(o,cells)
block allocate(s1:readbuf,o1:mutbuf,c1:buffer,node_bytes:u64)
  cap2:usize = int.cast(node_bytes) {"mode":"wrap"}
  nodes:buffer,ready:bool = buffer.try_new(cap2)
  branch ready run(s1,o1,c1,nodes) release(o1,c1,nodes)
block release(o2:mutbuf,c2:buffer,d2:buffer)
  _ = owner.drop(d2)
  jump failed(o2,c2)
block failed(o3:mutbuf,empty:buffer)
  _ = owner.drop(empty)
  allocation:u64 = const() {"value":2}
  stopped:u64 = const() {"value":4294967293}
  reply:u32 = call(o3,allocation,stopped) {"function":"gate_failure"}
  ret(reply)
block run(s4:readbuf,o4:mutbuf,c4:buffer,d4:buffer)
  state:mutbuf = borrow.mut(c4)
  tree:mutbuf = borrow.mut(d4)
  status:u32 = call(s4,o4,state,tree) {"function":"gate_qualify"}
  _ = loan.end(tree)
  _ = loan.end(state)
  _ = owner.drop(d4)
  _ = owner.drop(c4)
  ret(status)
end
fn gate_qualify(s:readbuf,o:mutbuf,c:mutbuf,d:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(s:readbuf,o:mutbuf,c:mutbuf,d:mutbuf)
  outside:bool = const() {"value":false}
  check:u32 = call(s,c,d,outside) {"function":"a0"}
  result:u64 = int.cast(check) {"mode":"wrap"}
  zero:u64 = const() {"value":0}
  admitted:bool = compare.eq(result,zero)
  branch admitted inventory(s,o,d) core_failed(o,result)
block core_failed(reply1:mutbuf,code:u64)
  core_stage:u64 = const() {"value":3}
  refused:u32 = call(reply1,core_stage,code) {"function":"gate_failure"}
  ret(refused)
block inventory(s1:readbuf,o1:mutbuf,d1:mutbuf)
  count_at:usize = const() {"value":8}
  node_count:u64 = buffer.load.u64.le(d1,count_at)
  node_at:usize = const() {"value":96}
  estimated:u64 = buffer.load.u64.le(o1,node_at)
  nodes_match:bool = compare.eq(estimated,node_count)
  _ = buffer.store.u64.le(o1,node_at,node_count)
  structure:bool = call(o1,d1) {"function":"gate_agreement"}
  consistent:bool = bool.and(nodes_match,structure)
  branch consistent classify(s1,o1) mismatch(o1)
block mismatch(reply2:mutbuf)
  drift:u64 = const() {"value":4}
  no_code:u64 = const() {"value":0}
  inconsistent:u32 = call(reply2,drift,no_code) {"function":"gate_failure"}
  ret(inconsistent)
block classify(s2:readbuf,o2:mutbuf)
  published:bool = const() {"value":false}
  study:bool = const() {"value":true}
  public_bits:u64 = call(o2,published) {"function":"gate_mask"}
  research_bits:u64 = call(o2,study) {"function":"gate_mask"}
  pub_at:usize = const() {"value":24}
  study_at:usize = const() {"value":32}
  _ = buffer.store.u64.le(o2,pub_at,public_bits)
  _ = buffer.store.u64.le(o2,study_at,research_bits)
  no_bits:u64 = const() {"value":0}
  qualified:bool = compare.eq(research_bits,no_bits)
  branch qualified output(s2,o2) restricted(o2,research_bits)
block restricted(reply3:mutbuf,bits:u64)
  not_in_profile:u64 = const() {"value":5}
  outside3:u32 = call(reply3,not_in_profile,bits) {"function":"gate_failure"}
  ret(outside3)
block output(s3:readbuf,o3:mutbuf)
  length:usize = buffer.len(s3)
  prefix:usize = const() {"value":192}
  total:usize = int.add.checked(prefix,length)
  available:usize = buffer.len(o3)
  fits:bool = compare.le(total,available)
  branch fits emit(s3,o3,length,prefix,total) short(o3)
block short(reply4:mutbuf)
  clipped:u64 = const() {"value":6}
  capacity:u64 = const() {"value":4294967294}
  small:u32 = call(reply4,clipped,capacity) {"function":"gate_failure"}
  ret(small)
block emit(s4:readbuf,o4:mutbuf,len4:usize,head4:usize,total4:usize)
  first:usize = const() {"value":0}
  _ = buffer.copy_range(o4,s4,head4,first,len4)
  payload:u64 = int.cast(len4) {"mode":"wrap"}
  bytes_at:usize = const() {"value":160}
  _ = buffer.store.u64.le(o4,bytes_at,payload)
  bytes:u32 = int.cast(total4) {"mode":"wrap"}
  ret(bytes)
end
fn gate_agreement(o:mutbuf,d:mutbuf) -> (bool) effects(read,write,trap) entry(begin)
block begin(o:mutbuf,d:mutbuf)
  root:u64 = const() {"value":0}
  functions_key:u64 = const() {"value":4}
  functions:u64 = call(d,root,functions_key) {"function":"modulea0_f17"}
  n:u64 = call(d,functions) {"function":"modulea0_f15"}
  head:u64 = call(d,functions) {"function":"modulea0_f16"}
  jump fn_loop(o,d,n,head,root,root,root)
block fn_loop(m1:mutbuf,d1:mutbuf,n1:u64,f1:u64,b1:u64,i1:u64,max1:u64)
  none:u64 = const() {"value":18446744073709551615}
  has_fn:bool = compare.ne(f1,none)
  branch has_fn count_blocks(m1,d1,n1,f1,b1,i1,max1) done(m1,n1,b1,i1,max1)
block count_blocks(m2:mutbuf,d2:mutbuf,n2:u64,f2:u64,b2:u64,i2:u64,max2:u64)
  blocks_key:u64 = const() {"value":512}
  blocks:u64 = call(d2,f2,blocks_key) {"function":"modulea0_f17"}
  quantity:u64 = call(d2,blocks) {"function":"modulea0_f15"}
  total:u64 = int.add.checked(b2,quantity)
  larger:bool = compare.gt(quantity,max2)
  peak:u64 = select(larger,quantity,max2)
  cursor:u64 = call(d2,blocks) {"function":"modulea0_f16"}
  later:u64 = call(d2,f2) {"function":"modulea0_f26"}
  jump blocks_loop(m2,d2,n2,later,total,i2,peak,cursor)
block blocks_loop(m3:mutbuf,d3:mutbuf,n3:u64,f3:u64,b3:u64,i3:u64,max3:u64,k3:u64)
  end_id:u64 = const() {"value":18446744073709551615}
  has_block:bool = compare.ne(k3,end_id)
  branch has_block count_ops(m3,d3,n3,f3,b3,i3,max3,k3) fn_loop(m3,d3,n3,f3,b3,i3,max3)
block count_ops(m4:mutbuf,d4:mutbuf,n4:u64,f4:u64,b4:u64,i4:u64,max4:u64,k4:u64)
  ops_key:u64 = const() {"value":4096}
  ops:u64 = call(d4,k4,ops_key) {"function":"modulea0_f17"}
  length:u64 = call(d4,ops) {"function":"modulea0_f15"}
  sum:u64 = int.add.checked(i4,length)
  next:u64 = call(d4,k4) {"function":"modulea0_f26"}
  jump blocks_loop(m4,d4,n4,f4,b4,sum,max4,next)
block done(r:mutbuf,fn_total:u64,block_total:u64,op_total:u64,largest:u64)
  fn_at:usize = const() {"value":64}
  block_at:usize = const() {"value":72}
  op_at:usize = const() {"value":80}
  text_f:u64 = buffer.load.u64.le(r,fn_at)
  text_b:u64 = buffer.load.u64.le(r,block_at)
  text_i:u64 = buffer.load.u64.le(r,op_at)
  largest_at:usize = const() {"value":104}
  f_at:usize = const() {"value":112}
  b_at:usize = const() {"value":120}
  i_at:usize = const() {"value":128}
  _ = buffer.store.u64.le(r,largest_at,largest)
  _ = buffer.store.u64.le(r,f_at,fn_total)
  _ = buffer.store.u64.le(r,b_at,block_total)
  _ = buffer.store.u64.le(r,i_at,op_total)
  fn_same:bool = compare.eq(text_f,fn_total)
  block_same:bool = compare.eq(text_b,block_total)
  op_same:bool = compare.eq(text_i,op_total)
  first:bool = bool.and(fn_same,block_same)
  agrees:bool = bool.and(first,op_same)
  ret(agrees)
end
fn gate_mask(o:mutbuf,study:bool) -> (u64) effects(read,trap) entry(begin)
block begin(o:mutbuf,study:bool)
  bytes_p:u64 = const() {"value":1048576}
  bytes_s:u64 = const() {"value":4194304}
  rows_p:u64 = const() {"value":16384}
  rows_s:u64 = const() {"value":98304}
  fn_p:u64 = const() {"value":256}
  fn_s:u64 = const() {"value":1024}
  blocks_p:u64 = const() {"value":4096}
  blocks_s:u64 = const() {"value":12288}
  ops_s:u64 = const() {"value":61440}
  nodes_p:u64 = const() {"value":262144}
  bytes_max:u64 = select(study,bytes_s,bytes_p)
  rows_max:u64 = select(study,rows_s,rows_p)
  fn_max:u64 = select(study,fn_s,fn_p)
  blocks_max:u64 = select(study,blocks_s,blocks_p)
  ops_max:u64 = select(study,ops_s,rows_p)
  nodes_max:u64 = select(study,bytes_p,nodes_p)
  wire_max:u64 = const() {"value":8388608}
  at0:usize = const() {"value":40}
  at1:usize = const() {"value":48}
  at2:usize = const() {"value":64}
  at3:usize = const() {"value":72}
  at4:usize = const() {"value":80}
  at5:usize = const() {"value":96}
  at6:usize = const() {"value":56}
  at7:usize = const() {"value":88}
  at8:usize = const() {"value":104}
  source:u64 = buffer.load.u64.le(o,at0)
  rows:u64 = buffer.load.u64.le(o,at1)
  functions:u64 = buffer.load.u64.le(o,at2)
  blocks:u64 = buffer.load.u64.le(o,at3)
  ops:u64 = buffer.load.u64.le(o,at4)
  nodes:u64 = buffer.load.u64.le(o,at5)
  width:u64 = buffer.load.u64.le(o,at6)
  wire:u64 = buffer.load.u64.le(o,at7)
  per_fn:u64 = buffer.load.u64.le(o,at8)
  over0:bool = compare.gt(source,bytes_max)
  over1:bool = compare.gt(rows,rows_max)
  over2:bool = compare.gt(functions,fn_max)
  over3:bool = compare.gt(blocks,blocks_max)
  over4:bool = compare.gt(ops,ops_max)
  over5:bool = compare.gt(nodes,nodes_max)
  over6:bool = compare.gt(width,rows_p)
  over7:bool = compare.gt(wire,wire_max)
  over8:bool = compare.gt(per_fn,blocks_p)
  zero:u64 = const() {"value":0}
  s0:u64 = const() {"value":1}
  s1:u64 = const() {"value":2}
  s2:u64 = const() {"value":4}
  s3:u64 = const() {"value":8}
  s4:u64 = const() {"value":16}
  s5:u64 = const() {"value":32}
  s6:u64 = const() {"value":64}
  s7:u64 = const() {"value":128}
  s8:u64 = const() {"value":256}
  flag0:u64 = select(over0,s0,zero)
  flag1:u64 = select(over1,s1,zero)
  flag2:u64 = select(over2,s2,zero)
  flag3:u64 = select(over3,s3,zero)
  flag4:u64 = select(over4,s4,zero)
  flag5:u64 = select(over5,s5,zero)
  flag6:u64 = select(over6,s6,zero)
  flag7:u64 = select(over7,s7,zero)
  flag8:u64 = select(over8,s8,zero)
  first:u64 = bit.or(flag0,flag1)
  second:u64 = bit.or(flag2,flag3)
  third:u64 = bit.or(flag4,flag5)
  fourth:u64 = bit.or(flag6,flag7)
  left:u64 = bit.or(first,second)
  right:u64 = bit.or(third,fourth)
  subtotal:u64 = bit.or(left,right)
  combined:u64 = bit.or(subtotal,flag8)
  ret(combined)
end
