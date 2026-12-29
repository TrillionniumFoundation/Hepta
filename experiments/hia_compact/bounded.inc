487609 487711 451
  copied:u64 = call(v210,v211,v212,from,v216) {"function":"expand18"}
  specific:u64 = const() {"value":4}
  tagged:bool = compare.eq(v216,specific)
  branch tagged rewrite(v210,v211,v212,v216) b27(v210,v211,v212,v216)
block rewrite(signed:readbuf,output:mutbuf,arena:mutbuf,offset:u64)
  prefix_byte:usize = const() {"value":3}
  version:u8 = const() {"value":49}
  _ = buffer.store(output,prefix_byte,version)
  jump b27(signed,output,arena,offset)
582952 583049 784
fn module_start(text:readbuf) -> (u64) effects(read,write,trap) entry(probe)
block probe(text:readbuf)
  length:usize = buffer.len(text)
  sixteen:usize = const() {"value":16}
  present:bool = compare.ge(length,sixteen)
  branch present check(text) start(text)
block check(input:readbuf)
  begin:usize = const() {"value":0}
  eight:usize = const() {"value":8}
  left:u64 = buffer.load.u64.le(input,begin)
  right:u64 = buffer.load.u64.le(input,eight)
  header:u64 = const() {"value":3270010700689457736}
  suffix:u64 = const() {"value":7503052462365700961}
  prefix:bool = compare.eq(left,header)
  compact:bool = compare.eq(right,suffix)
  explicit:bool = bool.and(prefix,compact)
  four:usize = const() {"value":4}
  branch explicit finish(four) start(input)
block start(s:readbuf)
