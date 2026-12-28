fn f20(out:mutbuf,state:mutbuf,opcode:u64,reg:u64,base:u64,disp:u64) -> (u64) effects(read,write,trap) entry(start)
block start(out:mutbuf,state:mutbuf,opcode:u64,reg:u64,base:u64,disp:u64)
  rex:u64 = const() {"value":72}
  word0:u64 = call(out,state,rex) {"function":"f25"}
  word1:u64 = call(out,state,opcode) {"function":"f25"}
  scale:u64 = const() {"value":8}
  column:u64 = int.mul.wrap(reg,scale)
  rm:u64 = int.add.wrap(column,base)
  limit:u64 = const() {"value":7}
  lowbase:bool = compare.le(base,limit)
  lowreg:bool = compare.le(reg,limit)
  registers:bool = bool.and(lowbase,lowreg)
  stack:u64 = const() {"value":4}
  simple:bool = compare.ne(base,stack)
  direct:bool = bool.and(registers,simple)
  write:u64 = const() {"value":137}
  read:u64 = const() {"value":139}
  addr:u64 = const() {"value":141}
  store:bool = compare.eq(opcode,write)
  load:bool = compare.eq(opcode,read)
  lea:bool = compare.eq(opcode,addr)
  access:bool = bool.or(store,load)
  known:bool = bool.or(access,lea)
  form:bool = bool.and(known,direct)
  high:u64 = const() {"value":127}
  low:u64 = const() {"value":18446744073709551488}
  positive:bool = compare.le(disp,high)
  negative:bool = compare.ge(disp,low)
  fits:bool = bool.or(positive,negative)
  zero:u64 = const() {"value":0}
  inverted:u64 = int.sub.wrap(zero,disp)
  magnitude:u64 = select(negative,inverted,disp)
  compact:bool = bool.and(form,fits)
  branch compact narrow(out,state,rm,base,disp) wide(out,state,rm,disp)
block narrow(target:mutbuf,work:mutbuf,code:u64,origin:u64,delta:u64)
  rbp:u64 = const() {"value":5}
  natural:bool = compare.ne(origin,rbp)
  nil:u64 = const() {"value":0}
  none:bool = compare.eq(delta,nil)
  omit:bool = bool.and(natural,none)
  branch omit directbase(target,work,code) signedbyte(target,work,code,delta)
block directbase(bytes:mutbuf,context:mutbuf,index:u64)
  encoded:u64 = call(bytes,context,index) {"function":"f25"}
  success:u64 = const() {"value":0}
  ret(success)
block signedbyte(stream:mutbuf,area:mutbuf,bits:u64,value:u64)
  prefix:u64 = const() {"value":64}
  modrm:u64 = int.add.wrap(prefix,bits)
  part0:u64 = call(stream,area,modrm) {"function":"f25"}
  part1:u64 = call(stream,area,value) {"function":"f25"}
  done:u64 = const() {"value":0}
  ret(done)
block wide(buffer:mutbuf,scratch:mutbuf,slot:u64,offset:u64)
  flag:u64 = const() {"value":128}
  full:u64 = int.add.wrap(flag,slot)
  byte0:u64 = call(buffer,scratch,full) {"function":"f25"}
  byte1:u64 = call(buffer,scratch,offset) {"function":"f24"}
  complete:u64 = const() {"value":0}
  ret(complete)
end
