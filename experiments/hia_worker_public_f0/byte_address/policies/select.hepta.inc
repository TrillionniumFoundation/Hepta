  p0:u64 = const() {"value":139}
  p1:u64 = const() {"value":141}
  p2:bool = compare.eq(opcode,p0)
  p3:bool = compare.eq(opcode,p1)
  p4:bool = bool.or(p2,p3)
  p5:u64 = const() {"value":0}
  p6:bool = compare.eq(reg,p5)
  p7:bool = bool.or(p4,p6)
