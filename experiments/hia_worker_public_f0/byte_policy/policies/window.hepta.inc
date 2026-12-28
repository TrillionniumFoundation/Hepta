  p0:u64 = const() {"value":1}
  p1:u64 = const() {"value":65535}
  p2:bool = compare.ge(literal,p0)
  p3:bool = compare.le(literal,p1)
  p4:bool = bool.and(p2,p3)
