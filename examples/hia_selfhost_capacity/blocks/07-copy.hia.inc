  v266:u64 = const() {"value":16}
  v267:u64 = int.mul.wrap(v249,v266)
  v268:u64 = call(v247,v249) {"function":"slot_address"}
  v269:u64 = call(v242,v268) {"function":"f37"}
  delta:u64 = const() {"value":8}
  v272:u64 = int.add.wrap(v268,delta)
