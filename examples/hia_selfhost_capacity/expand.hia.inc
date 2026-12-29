fn frontend(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(b0)
block b0(s:readbuf,out:mutbuf,stage:mutbuf,work:mutbuf)
  count:u32 = call(s,stage,work) {"function":"expand0"}
  n:usize = int.cast(count) {"mode":"wrap"}
  limit:usize = buffer.len(stage)
  fits:bool = compare.le(n,limit)
  branch fits b1(out,stage,work,n) b2(count)
block b1(target:mutbuf,canonical:mutbuf,workspace:mutbuf,size:usize)
  exact:buffer,ok:bool = buffer.try_new(size)
  branch ok b3(target,canonical,workspace,size,exact) b4(exact)
block b2(code:u32)
  ret(code)
block b3(output:mutbuf,full:mutbuf,state:mutbuf,length:usize,owner:buffer)
  original:readbuf = borrow.read(full)
  dest:mutbuf = borrow.mut(owner)
  _ = buffer.copy(dest,original,length)
  _ = loan.end(dest)
  _ = loan.end(original)
  source:readbuf = borrow.read(owner)
  status:u32 = call(source,output,state) {"function":"f0"}
  _ = loan.end(source)
  _ = owner.drop(owner)
  ret(status)
block b4(empty:buffer)
  _ = owner.drop(empty)
  failure:u32 = const() {"value":4294967294}
  ret(failure)
end
