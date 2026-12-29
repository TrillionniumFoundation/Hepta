  callmode:u64 = const() {"value":2}
  mutable:u64 = const() {"value":7}
  callsite:bool = compare.eq(v111,callmode)
  candidate:bool = compare.eq(v114,mutable)
  defer:bool = bool.and(callsite,candidate)
  eager:bool = bool.not(defer)
  invalid:bool = bool.and(v116,eager)
  v129:u64 = call(invalid,v110,v128) {"function":"f110"}
