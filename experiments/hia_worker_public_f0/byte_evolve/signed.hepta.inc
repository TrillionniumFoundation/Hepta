block wide(bytes:mutbuf,work:mutbuf,dst:u64,bits:u64)
  lower:u64 = const() {"value":18446744071562067968}
  negative:bool = compare.ge(bits,lower)
  lastreg:u64 = const() {"value":7}
  inrange:bool = compare.le(dst,lastreg)
  signed:bool = bool.and(negative,inrange)
  branch signed extend(bytes,work,dst,bits) fullwidth(bytes,work,dst,bits)
block extend(target:mutbuf,memory:mutbuf,number:u64,imm:u64)
  instruction:u64 = const() {"value":51016}
  pair:u64 = const() {"value":2}
  opbytes:u64 = call(target,memory,instruction,pair) {"function":"f45"}
  fixed:u64 = const() {"value":192}
  modrm:u64 = int.add.wrap(fixed,number)
  spec:u64 = call(target,memory,modrm) {"function":"f25"}
  imm32:u64 = call(target,memory,imm) {"function":"f24"}
  result:u64 = const() {"value":0}
  ret(result)
block fullwidth(stream:mutbuf,space:mutbuf,register:u64,data:u64)
  prefix:u64 = const() {"value":47176}
  scale:u64 = const() {"value":256}
  shifted:u64 = int.mul.wrap(register,scale)
  full:u64 = int.add.wrap(prefix,shifted)
  length:u64 = const() {"value":2}
  encoded:u64 = call(stream,space,full,length) {"function":"f45"}
  immediate:u64 = call(stream,space,data) {"function":"f23"}
  complete:u64 = const() {"value":0}
  ret(complete)
