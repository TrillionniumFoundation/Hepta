block b10(v86:mutbuf,v87:mutbuf,v88:u64,v89:u64)
  base:u64 = const() {"value":1022128}
  stride:u64 = const() {"value":8}
  offset:u64 = int.mul.wrap(v89,stride)
  position:u64 = int.add.wrap(base,offset)
  literal:u64 = call(v87,position) {"function":"f37"}
  limit:u64 = const() {"value":4294967295}
  small:bool = compare.le(literal,limit)
  last:u64 = const() {"value":7}
  low:bool = compare.le(v88,last)
  compact:bool = bool.and(small,low)
  branch compact narrow(v86,v87,v88,literal) wide(v86,v87,v88,literal)
block narrow(out:mutbuf,state:mutbuf,reg:u64,value:u64)
  opcode:u64 = const() {"value":184}
  mov:u64 = int.add.wrap(opcode,reg)
  first:u64 = call(out,state,mov) {"function":"f25"}
  second:u64 = call(out,state,value) {"function":"f24"}
  ok:u64 = const() {"value":0}
  ret(ok)
block wide(bytes:mutbuf,work:mutbuf,dst:u64,bits:u64)
  prefix:u64 = const() {"value":47176}
  scale:u64 = const() {"value":256}
  shifted:u64 = int.mul.wrap(dst,scale)
  full:u64 = int.add.wrap(prefix,shifted)
  length:u64 = const() {"value":2}
  encoded:u64 = call(bytes,work,full,length) {"function":"f45"}
  immediate:u64 = call(bytes,work,bits) {"function":"f23"}
  complete:u64 = const() {"value":0}
  ret(complete)
