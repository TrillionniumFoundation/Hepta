  p0:u64 = const() {"value":2}
  p1:bool = compare.eq(v88,p0)
  p2:u64 = const() {"value":15}
  p3:bool = compare.lt(literal,p2)
  p4:bool = bool.or(p1,p3)
