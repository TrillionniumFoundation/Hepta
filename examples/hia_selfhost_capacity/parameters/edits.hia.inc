2807 2878 119
  zero64:u64 = const() {"value":0}
  good:bool = call(tmp,bytes,id,id,fields,payload,id,zero64) {"function":"message"}
3259 3468 233
  branch valid start(s,d,a,b,e,version,length) reject()
block start(packet:readbuf,out:mutbuf,temp:mutbuf,arena:mutbuf,unused:readbuf,pf:u64,sz:usize)
  status:u32 = call(packet,out,temp,arena,unused,pf,sz) {"function":"initialize"}
3557 8917 0
10545 10708 221
fn message(s:mutbuf,n:u32,id:u64,request:u64,fields:u64,payload:u64,item:u64,tag:u64) -> (bool) effects(read,write,trap) entry(start)
block start(s:mutbuf,n:u32,id:u64,request:u64,fields:u64,payload:u64,item:u64,tag:u64)
11651 11687 41
  ok48:bool = compare.eq(word48,request)
12240 12276 38
  ok88:bool = compare.eq(word88,item)
12356 12392 37
  ok96:bool = compare.eq(word96,tag)
16913 16978 112
  prefix0:usize = const() {"value":27}
  stop:usize = call(src,out,stack,at,prefix0) {"function":"definitions"}
18914 19070 182
fn definitions(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize)
19134 19172 0
