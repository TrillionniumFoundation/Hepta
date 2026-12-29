  v17:bool = compare.eq(v15,v16)
  required:u64 = const() {"value":8}
  admission:u64 = call(v1,v17,required) {"function":"check_version"}
