  v184:u64 = call(v179,v163) {"function":"slot_address"}
  v185:u64 = call(v161,v184,v164) {"function":"f36"}
  fieldshift:u64 = const() {"value":8}
  v191:u64 = int.add.wrap(v184,fieldshift)
