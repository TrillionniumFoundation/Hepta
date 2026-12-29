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
