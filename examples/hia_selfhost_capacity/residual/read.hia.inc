fn through(data:readbuf,out:mutbuf,parameters:mutbuf) -> (u32) effects(read,trap) entry(start)
block start(data:readbuf,out:mutbuf,parameters:mutbuf)
  view:readbuf = borrow.read(parameters)
  index:usize = call(view) {"function":"decode"}
  _ = loan.end(view)
  code:u32 = call(data,index) {"function":"read_byte"}
  ret(code)
end
