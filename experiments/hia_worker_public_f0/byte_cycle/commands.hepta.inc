hia-asm.v1 hepta.hia.program.v9 static_guardian
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  n:usize = buffer.len(src)
  min:usize = const() {"value":64}
  max:usize = const() {"value":2097152}
  lo:bool = compare.ge(n,min)
  hi:bool = compare.le(n,max)
  valid:bool = bool.and(lo,hi)
  branch valid choose(src,dst,tmp) reject()
block reject()
  failure:u32 = const() {"value":4294967295}
  ret(failure)
block choose(data:readbuf,out:mutbuf,aux:mutbuf)
  at:usize = const() {"value":0}
  op:u64 = buffer.load.u64.le(data,at)
  join:u64 = const() {"value":5}
  joining:bool = compare.eq(op,join)
  branch joining assemble(data,out,aux) dispatch(data,out,aux,op)
block assemble(unit:readbuf,output:mutbuf,work:mutbuf)
  produced:u32 = call(unit,output,work) {"function":"f19"}
  ret(produced)
block dispatch(packetdata:readbuf,response:mutbuf,heap:mutbuf,operation:u64)
  hash:u64 = const() {"value":3}
  hashing:bool = compare.ge(operation,hash)
  branch hashing digest(packetdata,response,heap,operation) command(packetdata,response,operation)
block digest(input:readbuf,hex:mutbuf,state:mutbuf,kind:u64)
  width:u32 = call(input,hex,state,kind) {"function":"f7"}
  ret(width)
block command(doc:readbuf,buffer:mutbuf,tag:u64)
  zero:u64 = const() {"value":0}
  opening:bool = compare.eq(tag,zero)
  branch opening catalog(doc,buffer) selectop(doc,buffer,tag)
block catalog(manifest:readbuf,slots:mutbuf)
  records:u32 = call(manifest,slots) {"function":"f8"}
  ret(records)
block selectop(info:readbuf,answer:mutbuf,number:u64)
  one:u64 = const() {"value":1}
  scheduling:bool = compare.eq(one,number)
  branch scheduling step(info,answer) packet(info,answer)
block step(snapshot:readbuf,decision:mutbuf)
  commandbytes:u32 = call(snapshot,decision) {"function":"f13"}
  ret(commandbytes)
block packet(raw:readbuf,payload:mutbuf)
  requestbytes:u32 = call(raw,payload) {"function":"f16"}
  ret(requestbytes)
end
