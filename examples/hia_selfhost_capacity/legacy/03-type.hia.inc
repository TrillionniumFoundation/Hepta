  v4:u64 = call(v0,v1) {"function":"f30"}
  chain_token:u64 = const() {"value":328}
  required:u64 = const() {"value":7}
  recursive:bool = compare.eq(v3,chain_token)
  admission:u64 = call(v1,recursive,required) {"function":"check_version"}
