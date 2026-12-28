  p0:u64 = const() {"value":5}
  p1:bool = compare.eq(base,p0)
  p2:u64 = const() {"value":64}
  p3:bool = compare.le(magnitude,p2)
  p4:bool = bool.and(p1,p3)
