fn historical_version(w:mutbuf,node:u64) -> (u64) effects(read,write,trap) entry(start)
block start(w:mutbuf,node:u64)
  length:u64 = const() {"value":20}
  first:u64 = const() {"value":7595371767660569960}
  second:u64 = const() {"value":7021788497383009889}
  code1:u64 = const() {"value":829828717}
  code3:u64 = const() {"value":863383149}
  code4:u64 = const() {"value":880160365}
  code5:u64 = const() {"value":896937581}
  v1:u64 = call(w,node,length,first,second,code1) {"function":"f15"}
  v3:u64 = call(w,node,length,first,second,code3) {"function":"f15"}
  v4:u64 = call(w,node,length,first,second,code4) {"function":"f15"}
  v5:u64 = call(w,node,length,first,second,code5) {"function":"f15"}
  zero:u64 = const() {"value":0}
  three:u64 = const() {"value":3}
  four:u64 = const() {"value":4}
  five:u64 = const() {"value":5}
  is3:bool = compare.ne(v3,zero)
  is4:bool = compare.ne(v4,zero)
  is5:bool = compare.ne(v5,zero)
  first_pair:u64 = select(is3,three,v1)
  lower:u64 = select(is4,four,first_pair)
  version:u64 = select(is5,five,lower)
  ret(version)
end
fn prior_features(w:mutbuf,version:u64) -> (bool) effects(read,write,trap) entry(start)
block start(w:mutbuf,version:u64)
  zero:u64 = const() {"value":0}
  one:u64 = const() {"value":1}
  count_at:u64 = const() {"value":8}
  count:u64 = call(w,count_at) {"function":"f38"}
  allowed:bool = compare.ne(version,zero)
  branch allowed scan(w,version,one,count) reject()
block scan(mem:mutbuf,schema:u64,i:u64,n:u64)
  more:bool = compare.lt(i,n)
  branch more row(mem,schema,i,n) done()
block row(data:mutbuf,revision:u64,index:u64,end_at:u64)
  key:u64 = call(data,index) {"function":"f18"}
  loan_field:u64 = const() {"value":1024}
  loan:bool = compare.eq(key,loan_field)
  branch loan reject() dispatch(data,revision,index,end_at,key)
block dispatch(record:mutbuf,v:u64,current:u64,total:u64,tag:u64)
  op_field:u64 = const() {"value":16384}
  opcode:bool = compare.eq(tag,op_field)
  branch opcode instruction(record,v,current,total) other(record,v,current,total,tag)
block instruction(table:mutbuf,level:u64,number:u64,maximum:u64)
  required:u64 = call(table,number) {"function":"opcode_floor"}
  valid:bool = compare.ge(level,required)
  branch valid advance(table,level,number,maximum) reject()
block other(src:mutbuf,ver:u64,node:u64,bound:u64,field:u64)
  size:u64 = const() {"value":5}
  chain:u64 = const() {"value":474214393955}
  pad:u64 = const() {"value":0}
  equal:u64 = call(src,node,size,chain,pad,pad) {"function":"f15"}
  is_chain:bool = compare.ne(equal,pad)
  branch is_chain context(src,ver,node,bound,field) advance(src,ver,node,bound)
block context(store:mutbuf,prior:u64,item:u64,limit:u64,k:u64)
  type_field:u64 = const() {"value":16777216}
  returns_field:u64 = const() {"value":64}
  base:u64 = const() {"value":72}
  stride:u64 = const() {"value":56}
  offset:u64 = int.mul.checked(item,stride)
  parent_at:u64 = int.add.checked(base,offset)
  parent:u64 = call(store,parent_at) {"function":"f38"}
  parent_key:u64 = call(store,parent) {"function":"f18"}
  result:bool = compare.eq(parent_key,returns_field)
  parameter:bool = compare.eq(k,type_field)
  resource:bool = bool.or(result,parameter)
  branch resource reject() advance(store,prior,item,limit)
block advance(arena:mutbuf,rev:u64,pos:u64,length:u64)
  step:u64 = const() {"value":1}
  next:u64 = int.add.checked(pos,step)
  jump scan(arena,rev,next,length)
block done()
  ok:bool = const() {"value":true}
  ret(ok)
block reject()
  no:bool = const() {"value":false}
  ret(no)
end
