0 13921 198
fn definitions(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize,n:usize) -> (usize) effects(read,write,trap) entry(init)
block init(s:readbuf,o:mutbuf,w:mutbuf,start:usize,prefix:usize,n:usize)
13959 13985 0
15194 15289 698
  branch text3 string(s3,o3,w3,p3,j3,sp3,stop3,n3) classify(s3,o3,w3,p3,j3,sp3,stop3,n3,tag3)
block classify(src:readbuf,out:mutbuf,work:mutbuf,pos:usize,to:usize,top:usize,last:usize,len:usize,kind:u64)
  head:u64 = const() {"value":4}
  simple:bool = compare.lt(kind,head)
  branch simple simple(src,out,work,pos,to,top,last,len,kind) container(src,out,work,pos,to,top,last,len,kind)
block simple(raw:readbuf,dst:mutbuf,mem:mutbuf,at:usize,start_at:usize,depth:usize,stop:usize,bytes:usize,code:u64)
  result_at:usize = call(raw,dst,at,start_at,bytes,code) {"function":"source_scalar"}
  valid:bool = compare.gt(result_at,start_at)
  branch valid after(raw,dst,mem,stop,result_at,depth) reject()
20267 114420 0
