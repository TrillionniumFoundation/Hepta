hia-asm.v1 hepta.hia.program.v9 json_filter
fn f0(src:readbuf,dst:mutbuf,scratch:mutbuf) -> (u32) effects(read,write,trap) entry(begin)
block begin(src:readbuf,dst:mutbuf,scratch:mutbuf)
  actual:usize = buffer.len(scratch)
  required:usize = const() {"value":128}
  ok:bool = compare.ge(actual,required)
  branch ok setup(src,dst,scratch) refuse()
block setup(wire:readbuf,output:mutbuf,arena:mutbuf)
  count:usize = const() {"value":48}
  depth:usize = const() {"value":56}
  nodes:u64 = const() {"value":1048576}
  levels:u64 = const() {"value":128}
  _ = buffer.store.u64.le(arena,count,nodes)
  _ = buffer.store.u64.le(arena,depth,levels)
  result:u32 = call(wire,output,arena) {"function":"f1"}
  ret(result)
block refuse()
  failure:u32 = const() {"value":4294967293}
  ret(failure)
end
