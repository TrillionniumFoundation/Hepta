  v28:u64 = call(v12,v27) {"function":"f39"}
  first_chain:u64 = const() {"value":382}
  last_chain:u64 = const() {"value":387}
  required:u64 = const() {"value":7}
  lower:bool = compare.ge(v28,first_chain)
  upper:bool = compare.le(v28,last_chain)
  chain_op:bool = bool.and(lower,upper)
  admission:u64 = call(v12,chain_op,required) {"function":"check_version"}
