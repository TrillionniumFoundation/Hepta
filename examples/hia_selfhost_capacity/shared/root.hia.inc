  sameroot:bool = compare.eq(v125,v128)
  sameview:bool = compare.eq(v111,v112)
  kind:u64 = call(v107,v111) {"function":"f9"}
  writable:u64 = const() {"value":7}
  mutable:bool = compare.eq(kind,writable)
  defer:bool = bool.and(sameview,mutable)
  eager:bool = bool.not(defer)
  v129:bool = bool.and(sameroot,eager)
