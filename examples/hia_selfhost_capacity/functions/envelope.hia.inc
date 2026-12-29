650227 650304 88
  branch end5 done(p5,d5,o5,size5) prepare(p5,o5,t5,w5,e5,v5,d5,s5,at5,id5,k5,h5,size5)
650662 650686 548
block done(packet:readbuf,tokens:mutbuf,dst:mutbuf,bytes:usize)
  plen:usize = buffer.len(packet)
  cap:usize = const() {"value":196608}
  fits:bool = compare.le(plen,cap)
  branch fits write(packet,tokens,dst,bytes,plen) reject()
block write(source:readbuf,message:mutbuf,target:mutbuf,count:usize,offset:usize)
  zero:usize = const() {"value":0}
  _ = buffer.copy(target,source,offset)
  view:readbuf = borrow.read(message)
  _ = buffer.copy_range(target,view,offset,zero,count)
  _ = loan.end(view)
  total:usize = int.add.checked(offset,count)
