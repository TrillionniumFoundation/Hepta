  version:u64 = call(v138,v146) {"function":"historical_version"}
  allowed:bool = call(v138,version) {"function":"prior_features"}
  branch allowed b28(v136,v137,v138,v141) b24()
block b24()
  v230:u64 = const() {"value":4294967291}
  v231:u32 = int.cast(v230) {"mode":"wrap"}
  ret(v231)
block b28(v246:readbuf,v247:mutbuf,v248:mutbuf,v251:u64)
  v253:u64 = const() {"value":0}
  v254:u64 = const() {"value":2}
  v255:u64 = call(v248,v253,v254) {"function":"f12"}
  v256:u64 = const() {"value":11}
  v257:u64 = const() {"value":3345456959416527208}
  v258:u64 = const() {"value":2109814}
  v259:u64 = call(v247,v248,v256,v257,v258,v253) {"function":"f16"}
  v260:u64 = const() {"value":1}
  length:u64 = const() {"value":20}
  prefix:u64 = const() {"value":7595371767660569960}
  middle:u64 = const() {"value":7021788497383009889}
  target:u64 = const() {"value":913714797}
  v261:u64 = call(v247,v248,length,prefix,middle,target) {"function":"f16"}
